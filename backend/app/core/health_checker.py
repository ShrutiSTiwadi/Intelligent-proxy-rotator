"""
Async proxy health checker with concurrency control and intelligent monitoring.
"""

import asyncio
import aiohttp
import time
import logging
from typing import List, Optional, Dict, Callable, Set
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
import random

from ..models.proxy import Proxy, ProxyStatus
from .response_parser import ResponseParser


logger = logging.getLogger(__name__)


class ProxyHealthChecker:
    """
    Asynchronous proxy health checker with concurrency control and advanced monitoring.
    
    Features:
    - Concurrent health checks with configurable limits
    - Multiple test URLs for comprehensive validation
    - Ban detection and CAPTCHA recognition
    - Adaptive check intervals based on proxy performance
    - Circuit breaker pattern for failed proxies
    """
    
    def __init__(
        self,
        max_concurrent_checks: int = 10,
        timeout_seconds: int = 10,
        check_interval: int = 30,
        test_urls: Optional[List[str]] = None,
        user_agents: Optional[List[str]] = None
    ):
        """
        Initialize the health checker.
        
        Args:
            max_concurrent_checks: Maximum number of concurrent health checks
            timeout_seconds: Request timeout for health checks
            check_interval: Default interval between health checks (seconds)
            test_urls: List of URLs to test proxies against
            user_agents: List of user agents to rotate through
        """
        self.max_concurrent_checks = max_concurrent_checks
        self.timeout_seconds = timeout_seconds
        self.check_interval = check_interval
        self.response_parser = ResponseParser()
        
        # Default test URLs for different types of content
        self.test_urls = test_urls or [
            "https://httpbin.org/ip",           # IP detection
            "https://httpbin.org/headers",      # Header analysis
            "https://www.google.com",           # Popular site
            "https://api.github.com",           # API endpoint
            "https://httpbin.org/status/200"    # Status validation
        ]
        
        # Rotate user agents to avoid detection
        self.user_agents = user_agents or [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0"
        ]
        
        # Internal state
        self._semaphore = asyncio.Semaphore(max_concurrent_checks)
        self._checking_proxies: Set[str] = set()
        self._last_check_times: Dict[str, datetime] = {}
        self._check_intervals: Dict[str, int] = {}  # Adaptive intervals per proxy
        self._circuit_breakers: Dict[str, int] = {}  # Failure counts for circuit breaker
        
        logger.info(f"Initialized ProxyHealthChecker with {max_concurrent_checks} max concurrent checks")
    
    async def check_proxy_health(self, proxy: Proxy, test_url: Optional[str] = None) -> bool:
        """
        Check the health of a single proxy.
        
        Args:
            proxy: Proxy instance to check
            test_url: Optional specific URL to test against
            
        Returns:
            bool: True if proxy is healthy, False otherwise
        """
        if proxy.id in self._checking_proxies:
            logger.debug(f"Proxy {proxy.id} already being checked, skipping")
            return proxy.status == ProxyStatus.ACTIVE
        
        async with self._semaphore:
            self._checking_proxies.add(proxy.id)
            proxy.status = ProxyStatus.CHECKING
            
            try:
                start_time = time.time()
                test_url = test_url or random.choice(self.test_urls)
                user_agent = random.choice(self.user_agents)
                
                # Create proxy configuration for aiohttp
                proxy_url = proxy.url
                headers = {"User-Agent": user_agent}
                
                # Perform the health check
                success, ban_detected = await self._perform_request(
                    test_url, proxy_url, headers
                )
                
                # Calculate latency
                latency_ms = (time.time() - start_time) * 1000
                
                # Update proxy metrics
                proxy.update_metrics(success, latency_ms, ban_detected)
                proxy.metrics.last_check = datetime.utcnow()
                
                # Update circuit breaker state
                if success:
                    self._circuit_breakers[proxy.id] = 0
                else:
                    self._circuit_breakers[proxy.id] = self._circuit_breakers.get(proxy.id, 0) + 1
                
                # Update adaptive check interval
                self._update_check_interval(proxy)
                
                logger.debug(
                    f"Health check for proxy {proxy.id}: "
                    f"success={success}, latency={latency_ms:.1f}ms, "
                    f"ban_detected={ban_detected}, score={proxy.score:.2f}"
                )
                
                return success
                
            except Exception as e:
                logger.error(f"Health check failed for proxy {proxy.id}: {str(e)}")
                proxy.update_metrics(False, self.timeout_seconds * 1000)
                proxy.status = ProxyStatus.INACTIVE
                return False
            finally:
                self._checking_proxies.discard(proxy.id)
                self._last_check_times[proxy.id] = datetime.utcnow()
    
    async def _perform_request(
        self, 
        url: str, 
        proxy_url: str, 
        headers: Dict[str, str]
    ) -> tuple[bool, bool]:
        """
        Perform HTTP request through proxy and analyze response.
        
        Returns:
            tuple: (success, ban_detected)
        """
        timeout = aiohttp.ClientTimeout(total=self.timeout_seconds)
        
        try:
            async with aiohttp.ClientSession(
                timeout=timeout,
                headers=headers
            ) as session:
                async with session.get(
                    url,
                    proxy=proxy_url,
                    ssl=False  # Allow self-signed certificates
                ) as response:
                    # Check if request was successful
                    if response.status != 200:
                        return False, False
                    
                    # Get response content for ban detection
                    content = await response.text()
                    
                    # Parse response for ban indicators
                    ban_detected = self.response_parser.detect_ban(
                        content, 
                        response.headers,
                        response.status
                    )
                    
                    return True, ban_detected
                    
        except asyncio.TimeoutError:
            logger.debug(f"Timeout for proxy request to {url}")
            return False, False
        except aiohttp.ClientError as e:
            logger.debug(f"Client error for proxy request: {str(e)}")
            return False, False
        except Exception as e:
            logger.error(f"Unexpected error in proxy request: {str(e)}")
            return False, False
    
    def _update_check_interval(self, proxy: Proxy):
        """
        Update adaptive check interval based on proxy performance.
        Better performing proxies are checked less frequently.
        """
        base_interval = self.check_interval
        
        if proxy.score >= 0.9:
            # Excellent proxies: check every 2x base interval
            interval = base_interval * 2
        elif proxy.score >= 0.7:
            # Good proxies: check at base interval
            interval = base_interval
        elif proxy.score >= 0.5:
            # Average proxies: check at 0.5x base interval
            interval = int(base_interval * 0.5)
        else:
            # Poor proxies: check at 0.25x base interval
            interval = int(base_interval * 0.25)
        
        self._check_intervals[proxy.id] = max(10, interval)  # Minimum 10 seconds
    
    def should_check_proxy(self, proxy: Proxy) -> bool:
        """
        Determine if a proxy should be checked based on adaptive intervals.
        """
        proxy_id = proxy.id
        
        # Check circuit breaker
        if self._circuit_breakers.get(proxy_id, 0) >= 10:
            # Circuit breaker open: check every 5 minutes
            last_check = self._last_check_times.get(proxy_id)
            if last_check and datetime.utcnow() - last_check < timedelta(minutes=5):
                return False
        
        # Check adaptive interval
        last_check = self._last_check_times.get(proxy_id)
        if not last_check:
            return True  # Never checked before
        
        check_interval = self._check_intervals.get(proxy_id, self.check_interval)
        time_since_check = (datetime.utcnow() - last_check).total_seconds()
        
        return time_since_check >= check_interval
    
    async def check_proxies_batch(
        self, 
        proxies: List[Proxy],
        callback: Optional[Callable[[Proxy, bool], None]] = None
    ) -> Dict[str, bool]:
        """
        Check health of multiple proxies concurrently.
        
        Args:
            proxies: List of proxies to check
            callback: Optional callback function called after each check
            
        Returns:
            Dict mapping proxy IDs to health check results
        """
        # Filter proxies that need checking
        proxies_to_check = [p for p in proxies if self.should_check_proxy(p)]
        
        if not proxies_to_check:
            logger.debug("No proxies need health checking at this time")
            return {}
        
        logger.info(f"Starting health check for {len(proxies_to_check)} proxies")
        
        # Create tasks for concurrent execution
        tasks = []
        for proxy in proxies_to_check:
            task = asyncio.create_task(
                self._check_with_callback(proxy, callback)
            )
            tasks.append((proxy.id, task))
        
        # Wait for all tasks to complete
        results = {}
        for proxy_id, task in tasks:
            try:
                result = await task
                results[proxy_id] = result
            except Exception as e:
                logger.error(f"Error checking proxy {proxy_id}: {str(e)}")
                results[proxy_id] = False
        
        logger.info(f"Completed health check batch: {len(results)} proxies checked")
        return results
    
    async def _check_with_callback(
        self, 
        proxy: Proxy, 
        callback: Optional[Callable[[Proxy, bool], None]]
    ) -> bool:
        """Helper method to check proxy and call callback."""
        result = await self.check_proxy_health(proxy)
        if callback:
            try:
                callback(proxy, result)
            except Exception as e:
                logger.error(f"Error in health check callback: {str(e)}")
        return result
    
    async def continuous_monitoring(
        self,
        proxies: List[Proxy],
        callback: Optional[Callable[[Proxy, bool], None]] = None,
        stop_event: Optional[asyncio.Event] = None
    ):
        """
        Continuously monitor proxy health in the background.
        
        Args:
            proxies: List of proxies to monitor
            callback: Optional callback for health check results
            stop_event: Event to signal monitoring should stop
        """
        logger.info("Starting continuous proxy health monitoring")
        
        while not (stop_event and stop_event.is_set()):
            try:
                await self.check_proxies_batch(proxies, callback)
                
                # Wait before next batch check
                await asyncio.sleep(5)  # Check every 5 seconds for proxies that need it
                
            except Exception as e:
                logger.error(f"Error in continuous monitoring: {str(e)}")
                await asyncio.sleep(10)  # Wait longer on error
        
        logger.info("Stopped continuous proxy health monitoring")
    
    def get_stats(self) -> Dict[str, any]:
        """Get health checker statistics."""
        return {
            "max_concurrent_checks": self.max_concurrent_checks,
            "currently_checking": len(self._checking_proxies),
            "total_proxies_tracked": len(self._last_check_times),
            "circuit_breakers_open": sum(1 for count in self._circuit_breakers.values() if count >= 10),
            "test_urls_count": len(self.test_urls),
            "user_agents_count": len(self.user_agents)
        }