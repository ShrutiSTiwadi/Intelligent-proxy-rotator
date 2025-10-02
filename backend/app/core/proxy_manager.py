"""
Advanced proxy manager with intelligent scoring and selection algorithms.
"""

import asyncio
import logging
import random
from typing import List, Optional, Dict, Callable, Tuple
from datetime import datetime, timedelta
from collections import defaultdict, deque
import heapq
import statistics

from ..models.proxy import Proxy, ProxyStatus, ProxyPoolStats
from .health_checker import ProxyHealthChecker


logger = logging.getLogger(__name__)


class ProxyScorer:
    """
    Advanced proxy scoring system with multiple algorithms and adaptive weighting.
    """
    
    def __init__(self):
        """Initialize the proxy scorer."""
        self.historical_scores = defaultdict(lambda: deque(maxlen=100))  # Keep last 100 scores
        self.performance_trends = defaultdict(list)
        
    def calculate_base_score(self, proxy: Proxy) -> float:
        """
        Calculate base score using the proxy's built-in scoring method.
        This provides the foundation score based on core metrics.
        """
        return proxy.score
    
    def calculate_advanced_score(self, proxy: Proxy, context: Dict = None) -> float:
        """
        Calculate advanced score with additional context-aware factors.
        
        Args:
            proxy: Proxy to score
            context: Optional context for scoring (e.g., target domain, request type)
            
        Returns:
            float: Advanced score (0.0 to 1.0)
        """
        base_score = self.calculate_base_score(proxy)
        
        # Apply context-aware adjustments
        context_multiplier = self._get_context_multiplier(proxy, context or {})
        
        # Apply trend-based adjustments
        trend_multiplier = self._get_trend_multiplier(proxy)
        
        # Apply diversity bonus (encourage proxy rotation)
        diversity_bonus = self._get_diversity_bonus(proxy)
        
        # Combine all factors
        advanced_score = base_score * context_multiplier * trend_multiplier + diversity_bonus
        
        # Store score for trend analysis
        self.historical_scores[proxy.id].append(advanced_score)
        
        return min(1.0, max(0.0, advanced_score))
    
    def _get_context_multiplier(self, proxy: Proxy, context: Dict) -> float:
        """
        Calculate context-aware multiplier based on request requirements.
        """
        multiplier = 1.0
        
        # Domain-specific performance
        target_domain = context.get('domain')
        if target_domain and hasattr(proxy, 'domain_performance'):
            domain_perf = proxy.domain_performance.get(target_domain, {})
            if domain_perf.get('success_rate', 0) > 0.8:
                multiplier *= 1.1  # 10% bonus for good domain performance
            elif domain_perf.get('success_rate', 1) < 0.5:
                multiplier *= 0.8  # 20% penalty for poor domain performance
        
        # Request type optimization
        request_type = context.get('request_type', 'GET')
        if request_type in ['POST', 'PUT', 'DELETE'] and proxy.metrics.success_rate < 0.9:
            multiplier *= 0.9  # Prefer more reliable proxies for write operations
        
        # Geographic requirements
        required_country = context.get('country')
        if required_country and hasattr(proxy, 'country'):
            if proxy.country == required_country:
                multiplier *= 1.2  # 20% bonus for matching geography
            elif proxy.country and proxy.country != required_country:
                multiplier *= 0.7  # Penalty for wrong geography
        
        # SSL/TLS requirements
        if context.get('require_ssl', False) and proxy.protocol.value.startswith('https'):
            multiplier *= 1.05  # Small bonus for SSL support
        
        return multiplier
    
    def _get_trend_multiplier(self, proxy: Proxy) -> float:
        """
        Calculate trend-based multiplier from historical performance.
        """
        scores = list(self.historical_scores[proxy.id])
        if len(scores) < 3:
            return 1.0  # Not enough data for trend analysis
        
        # Calculate trend over recent scores
        recent_scores = scores[-10:]  # Last 10 scores
        if len(recent_scores) >= 3:
            # Simple linear trend calculation
            x_vals = list(range(len(recent_scores)))
            y_vals = recent_scores
            
            # Calculate slope (trend)
            n = len(recent_scores)
            sum_x = sum(x_vals)
            sum_y = sum(y_vals)
            sum_xy = sum(x * y for x, y in zip(x_vals, y_vals))
            sum_x2 = sum(x * x for x in x_vals)
            
            slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x)
            
            # Convert slope to multiplier
            if slope > 0.01:  # Improving trend
                return min(1.2, 1.0 + slope * 2)  # Up to 20% bonus
            elif slope < -0.01:  # Declining trend
                return max(0.8, 1.0 + slope * 2)  # Up to 20% penalty
        
        return 1.0
    
    def _get_diversity_bonus(self, proxy: Proxy) -> float:
        """
        Calculate diversity bonus to encourage proxy rotation.
        """
        # Check how recently this proxy was used
        last_used = getattr(proxy, 'last_used', None)
        if not last_used:
            return 0.05  # Small bonus for unused proxies
        
        time_since_use = (datetime.utcnow() - last_used).total_seconds()
        
        # Bonus increases with time since last use (up to 1 hour)
        if time_since_use > 3600:  # More than 1 hour
            return 0.05
        elif time_since_use > 1800:  # More than 30 minutes
            return 0.03
        elif time_since_use > 600:  # More than 10 minutes
            return 0.01
        
        return 0.0


class ProxySelector:
    """
    Intelligent proxy selection algorithms for different use cases.
    """
    
    def __init__(self, scorer: ProxyScorer):
        """Initialize the proxy selector."""
        self.scorer = scorer
        self.selection_history = deque(maxlen=1000)  # Track recent selections
        
    def select_best_proxy(
        self, 
        proxies: List[Proxy], 
        context: Dict = None,
        exclude_ids: List[str] = None
    ) -> Optional[Proxy]:
        """
        Select the best proxy based on advanced scoring.
        
        Args:
            proxies: List of available proxies
            context: Optional context for selection
            exclude_ids: List of proxy IDs to exclude
            
        Returns:
            Optional[Proxy]: Best proxy or None if no suitable proxy found
        """
        if not proxies:
            return None
        
        exclude_ids = exclude_ids or []
        available_proxies = [p for p in proxies if p.id not in exclude_ids and p.is_healthy]
        
        if not available_proxies:
            # Fallback to any active proxy if no healthy ones available
            available_proxies = [p for p in proxies if p.id not in exclude_ids and p.status == ProxyStatus.ACTIVE]
        
        if not available_proxies:
            return None
        
        # Score all available proxies
        scored_proxies = []
        for proxy in available_proxies:
            score = self.scorer.calculate_advanced_score(proxy, context)
            scored_proxies.append((score, proxy))
        
        # Sort by score (highest first)
        scored_proxies.sort(key=lambda x: x[0], reverse=True)
        
        # Select best proxy
        best_proxy = scored_proxies[0][1]
        
        # Record selection
        self.selection_history.append({
            'proxy_id': best_proxy.id,
            'score': scored_proxies[0][0],
            'timestamp': datetime.utcnow(),
            'context': context
        })
        
        # Update last used timestamp
        best_proxy.last_used = datetime.utcnow()
        
        return best_proxy
    
    def select_weighted_random(
        self, 
        proxies: List[Proxy], 
        context: Dict = None,
        exclude_ids: List[str] = None
    ) -> Optional[Proxy]:
        """
        Select proxy using weighted random selection based on scores.
        This provides more diversity while still favoring better proxies.
        """
        if not proxies:
            return None
        
        exclude_ids = exclude_ids or []
        available_proxies = [p for p in proxies if p.id not in exclude_ids and p.is_healthy]
        
        if not available_proxies:
            return None
        
        # Calculate weights based on scores
        weights = []
        for proxy in available_proxies:
            score = self.scorer.calculate_advanced_score(proxy, context)
            # Use exponential weighting to emphasize better proxies
            weight = score ** 2  # Square the score for more emphasis
            weights.append(weight)
        
        # Weighted random selection
        if sum(weights) == 0:
            selected_proxy = random.choice(available_proxies)
        else:
            selected_proxy = random.choices(available_proxies, weights=weights)[0]
        
        # Record selection
        self.selection_history.append({
            'proxy_id': selected_proxy.id,
            'score': self.scorer.calculate_advanced_score(selected_proxy, context),
            'timestamp': datetime.utcnow(),
            'context': context,
            'method': 'weighted_random'
        })
        
        selected_proxy.last_used = datetime.utcnow()
        return selected_proxy
    
    def select_round_robin_with_scoring(
        self, 
        proxies: List[Proxy], 
        context: Dict = None,
        exclude_ids: List[str] = None
    ) -> Optional[Proxy]:
        """
        Round-robin selection among top-performing proxies.
        """
        if not proxies:
            return None
        
        exclude_ids = exclude_ids or []
        available_proxies = [p for p in proxies if p.id not in exclude_ids and p.is_healthy]
        
        if not available_proxies:
            return None
        
        # Score all proxies and select top 30% or minimum 3
        scored_proxies = []
        for proxy in available_proxies:
            score = self.scorer.calculate_advanced_score(proxy, context)
            scored_proxies.append((score, proxy))
        
        scored_proxies.sort(key=lambda x: x[0], reverse=True)
        
        # Select top performers
        top_count = max(3, len(scored_proxies) // 3)
        top_proxies = [proxy for score, proxy in scored_proxies[:top_count]]
        
        # Round-robin among top proxies
        # Use selection history to determine next in rotation
        recent_selections = [s for s in self.selection_history if s.get('method') == 'round_robin']
        if recent_selections:
            last_selected_id = recent_selections[-1]['proxy_id']
            try:
                last_index = next(i for i, p in enumerate(top_proxies) if p.id == last_selected_id)
                next_index = (last_index + 1) % len(top_proxies)
                selected_proxy = top_proxies[next_index]
            except StopIteration:
                selected_proxy = top_proxies[0]
        else:
            selected_proxy = top_proxies[0]
        
        # Record selection
        self.selection_history.append({
            'proxy_id': selected_proxy.id,
            'score': self.scorer.calculate_advanced_score(selected_proxy, context),
            'timestamp': datetime.utcnow(),
            'context': context,
            'method': 'round_robin'
        })
        
        selected_proxy.last_used = datetime.utcnow()
        return selected_proxy


class ProxyManager:
    """
    Comprehensive proxy management system with health monitoring and intelligent selection.
    """
    
    def __init__(
        self,
        max_concurrent_checks: int = 10,
        health_check_interval: int = 30,
        max_pool_size: int = 1000
    ):
        """Initialize the proxy manager."""
        self.proxies: Dict[str, Proxy] = {}
        self.max_pool_size = max_pool_size
        
        # Initialize components
        self.health_checker = ProxyHealthChecker(
            max_concurrent_checks=max_concurrent_checks,
            check_interval=health_check_interval
        )
        self.scorer = ProxyScorer()
        self.selector = ProxySelector(self.scorer)
        
        # Background tasks
        self._monitoring_task: Optional[asyncio.Task] = None
        self._stop_monitoring = asyncio.Event()
        
        logger.info(f"Initialized ProxyManager with max pool size: {max_pool_size}")
    
    async def add_proxy(self, proxy: Proxy) -> bool:
        """
        Add a proxy to the pool.
        
        Args:
            proxy: Proxy to add
            
        Returns:
            bool: True if proxy was added successfully
        """
        if len(self.proxies) >= self.max_pool_size:
            logger.warning(f"Proxy pool at maximum capacity ({self.max_pool_size})")
            return False
        
        if proxy.id in self.proxies:
            logger.warning(f"Proxy {proxy.id} already exists in pool")
            return False
        
        self.proxies[proxy.id] = proxy
        
        # Perform initial health check
        try:
            await self.health_checker.check_proxy_health(proxy)
            logger.info(f"Added proxy {proxy.id} with initial score: {proxy.score:.2f}")
            return True
        except Exception as e:
            logger.error(f"Failed to add proxy {proxy.id}: {str(e)}")
            del self.proxies[proxy.id]
            return False
    
    async def remove_proxy(self, proxy_id: str) -> bool:
        """Remove a proxy from the pool."""
        if proxy_id in self.proxies:
            del self.proxies[proxy_id]
            logger.info(f"Removed proxy {proxy_id} from pool")
            return True
        return False
    
    def get_proxy(self, proxy_id: str) -> Optional[Proxy]:
        """Get a specific proxy by ID."""
        return self.proxies.get(proxy_id)
    
    def list_proxies(
        self, 
        status_filter: Optional[ProxyStatus] = None,
        min_score: Optional[float] = None
    ) -> List[Proxy]:
        """
        List proxies with optional filtering.
        
        Args:
            status_filter: Optional status to filter by
            min_score: Optional minimum score threshold
            
        Returns:
            List[Proxy]: Filtered list of proxies
        """
        proxies = list(self.proxies.values())
        
        if status_filter:
            proxies = [p for p in proxies if p.status == status_filter]
        
        if min_score is not None:
            proxies = [p for p in proxies if p.score >= min_score]
        
        return proxies
    
    async def select_proxy(
        self,
        method: str = 'best',
        context: Dict = None,
        exclude_ids: List[str] = None
    ) -> Optional[Proxy]:
        """
        Select an optimal proxy using specified method.
        
        Args:
            method: Selection method ('best', 'weighted_random', 'round_robin')
            context: Optional context for selection
            exclude_ids: List of proxy IDs to exclude
            
        Returns:
            Optional[Proxy]: Selected proxy or None
        """
        proxies = list(self.proxies.values())
        
        if method == 'best':
            return self.selector.select_best_proxy(proxies, context, exclude_ids)
        elif method == 'weighted_random':
            return self.selector.select_weighted_random(proxies, context, exclude_ids)
        elif method == 'round_robin':
            return self.selector.select_round_robin_with_scoring(proxies, context, exclude_ids)
        else:
            raise ValueError(f"Unknown selection method: {method}")
    
    async def start_monitoring(self):
        """Start background health monitoring."""
        if self._monitoring_task and not self._monitoring_task.done():
            logger.warning("Monitoring already running")
            return
        
        self._stop_monitoring.clear()
        self._monitoring_task = asyncio.create_task(
            self.health_checker.continuous_monitoring(
                list(self.proxies.values()),
                callback=self._health_check_callback,
                stop_event=self._stop_monitoring
            )
        )
        logger.info("Started proxy health monitoring")
    
    async def stop_monitoring(self):
        """Stop background health monitoring."""
        if self._monitoring_task:
            self._stop_monitoring.set()
            try:
                await asyncio.wait_for(self._monitoring_task, timeout=10.0)
            except asyncio.TimeoutError:
                self._monitoring_task.cancel()
            logger.info("Stopped proxy health monitoring")
    
    def _health_check_callback(self, proxy: Proxy, success: bool):
        """Callback function for health check results."""
        if not success and proxy.metrics.consecutive_failures >= 10:
            logger.warning(f"Proxy {proxy.id} has {proxy.metrics.consecutive_failures} consecutive failures")
        
        # Auto-remove severely degraded proxies
        if proxy.score < 0.1 and proxy.metrics.total_requests > 50:
            logger.info(f"Auto-removing severely degraded proxy {proxy.id}")
            asyncio.create_task(self.remove_proxy(proxy.id))
    
    def get_pool_stats(self) -> ProxyPoolStats:
        """Get comprehensive proxy pool statistics."""
        proxies = list(self.proxies.values())
        
        stats = ProxyPoolStats(
            total_proxies=len(proxies),
            active_proxies=len([p for p in proxies if p.status == ProxyStatus.ACTIVE]),
            inactive_proxies=len([p for p in proxies if p.status == ProxyStatus.INACTIVE]),
            banned_proxies=len([p for p in proxies if p.status == ProxyStatus.BANNED]),
            last_updated=datetime.utcnow()
        )
        
        if proxies:
            # Calculate averages
            latencies = [p.metrics.latency_ms for p in proxies if p.metrics.latency_ms > 0]
            success_rates = [p.metrics.success_rate for p in proxies if p.metrics.total_requests > 0]
            
            stats.average_latency = statistics.mean(latencies) if latencies else 0.0
            stats.average_success_rate = statistics.mean(success_rates) if success_rates else 0.0
            stats.total_requests = sum(p.metrics.total_requests for p in proxies)
        
        return stats
    
    def get_top_proxies(self, count: int = 10, context: Dict = None) -> List[Tuple[Proxy, float]]:
        """
        Get top performing proxies with their scores.
        
        Returns:
            List[Tuple[Proxy, float]]: List of (proxy, score) tuples
        """
        proxies = list(self.proxies.values())
        scored_proxies = []
        
        for proxy in proxies:
            score = self.scorer.calculate_advanced_score(proxy, context)
            scored_proxies.append((proxy, score))
        
        # Sort by score (highest first) and return top count
        scored_proxies.sort(key=lambda x: x[1], reverse=True)
        return scored_proxies[:count]