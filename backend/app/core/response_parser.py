"""
HTTP response parser for ban detection and CAPTCHA recognition.
"""

import re
import logging
from typing import Dict, List, Tuple, Optional, Set
from urllib.parse import urlparse
import json


logger = logging.getLogger(__name__)


class ResponseParser:
    """
    Advanced HTTP response parser for detecting bans, CAPTCHAs, and other blocking mechanisms.
    
    Features:
    - Multi-layered ban detection using content, headers, and status codes
    - CAPTCHA service recognition (Cloudflare, reCAPTCHA, hCaptcha, etc.)
    - Rate limiting detection
    - Geolocation blocking detection
    - Customizable detection rules
    """
    
    def __init__(self):
        """Initialize the response parser with detection rules."""
        
        # Ban detection keywords in response content
        self.ban_keywords = {
            'blocked', 'banned', 'access denied', 'forbidden', 'not authorized',
            'ip blocked', 'ip banned', 'temporarily unavailable', 'service unavailable',
            'too many requests', 'rate limit', 'rate exceeded', 'quota exceeded',
            'suspicious activity', 'unusual traffic', 'automated requests',
            'bot detected', 'robot detected', 'crawler blocked'
        }
        
        # CAPTCHA service indicators
        self.captcha_indicators = {
            'cloudflare': [
                'cloudflare', 'cf-ray', 'checking your browser', 'ddos protection',
                'security check', 'cf-browser-verification'
            ],
            'recaptcha': [
                'recaptcha', 'google.com/recaptcha', 'g-recaptcha', 'grecaptcha'
            ],
            'hcaptcha': [
                'hcaptcha', 'h-captcha', 'hcaptcha.com'
            ],
            'funcaptcha': [
                'funcaptcha', 'arkoselabs', 'enforcement.arkoselabs.com'
            ],
            'generic': [
                'captcha', 'prove you are human', 'verify you are human',
                'human verification', 'anti-robot'
            ]
        }
        
        # Suspicious HTTP status codes
        self.suspicious_status_codes = {
            403,  # Forbidden
            429,  # Too Many Requests
            503,  # Service Unavailable
            520,  # Cloudflare: Unknown Error
            521,  # Cloudflare: Web Server Is Down
            522,  # Cloudflare: Connection Timed Out
            523,  # Cloudflare: Origin Is Unreachable
            524,  # Cloudflare: A Timeout Occurred
        }
        
        # Suspicious response headers
        self.suspicious_headers = {
            'cf-ray',           # Cloudflare
            'x-rate-limit',     # Rate limiting
            'retry-after',      # Rate limiting
            'x-blocked-by',     # Generic blocking
            'x-firewall',       # Firewall blocking
        }
        
        # Geolocation blocking indicators
        self.geo_block_keywords = {
            'not available in your country', 'not available in your region',
            'geographic restriction', 'geo-blocked', 'location restricted',
            'country blocked', 'region blocked'
        }
        
        # Compiled regex patterns for performance
        self._compile_patterns()
    
    def _compile_patterns(self):
        """Compile regex patterns for efficient matching."""
        # Create case-insensitive patterns for ban keywords
        ban_pattern = '|'.join(re.escape(keyword) for keyword in self.ban_keywords)
        self.ban_regex = re.compile(ban_pattern, re.IGNORECASE)
        
        # Create patterns for CAPTCHA detection
        self.captcha_patterns = {}
        for service, keywords in self.captcha_indicators.items():
            pattern = '|'.join(re.escape(keyword) for keyword in keywords)
            self.captcha_patterns[service] = re.compile(pattern, re.IGNORECASE)
        
        # Geo-blocking pattern
        geo_pattern = '|'.join(re.escape(keyword) for keyword in self.geo_block_keywords)
        self.geo_block_regex = re.compile(geo_pattern, re.IGNORECASE)
        
        # JavaScript challenge patterns (common in anti-bot systems)
        self.js_challenge_patterns = [
            re.compile(r'window\._cf_chl_opt', re.IGNORECASE),  # Cloudflare challenge
            re.compile(r'jschl_vc', re.IGNORECASE),             # JS challenge verification
            re.compile(r'setTimeout.*submit', re.IGNORECASE),    # Delayed form submission
            re.compile(r'please enable javascript', re.IGNORECASE)
        ]
    
    def detect_ban(
        self, 
        content: str, 
        headers: Dict[str, str], 
        status_code: int
    ) -> bool:
        """
        Comprehensive ban detection analysis.
        
        Args:
            content: HTTP response content
            headers: HTTP response headers
            status_code: HTTP status code
            
        Returns:
            bool: True if ban/blocking is detected
        """
        ban_score = 0.0
        detection_reasons = []
        
        # 1. Status code analysis (weight: 0.3)
        if status_code in self.suspicious_status_codes:
            ban_score += 0.3
            detection_reasons.append(f"suspicious_status_{status_code}")
        
        # 2. Header analysis (weight: 0.2)
        header_score = self._analyze_headers(headers)
        ban_score += header_score * 0.2
        if header_score > 0:
            detection_reasons.append("suspicious_headers")
        
        # 3. Content analysis (weight: 0.5)
        content_score = self._analyze_content(content)
        ban_score += content_score * 0.5
        if content_score > 0:
            detection_reasons.append("suspicious_content")
        
        # Log detection details if ban is likely
        is_banned = ban_score >= 0.5
        if is_banned:
            logger.warning(
                f"Ban detected with score {ban_score:.2f}. "
                f"Reasons: {', '.join(detection_reasons)}"
            )
        
        return is_banned
    
    def _analyze_headers(self, headers: Dict[str, str]) -> float:
        """
        Analyze HTTP headers for blocking indicators.
        
        Returns:
            float: Suspicion score (0.0 to 1.0)
        """
        score = 0.0
        header_lower = {k.lower(): v for k, v in headers.items()}
        
        # Check for suspicious header names
        for suspicious_header in self.suspicious_headers:
            if suspicious_header in header_lower:
                score += 0.3
        
        # Check for rate limiting headers
        if 'x-ratelimit-remaining' in header_lower:
            try:
                remaining = int(header_lower['x-ratelimit-remaining'])
                if remaining == 0:
                    score += 0.5
            except (ValueError, KeyError):
                pass
        
        # Check for Cloudflare security headers
        if 'cf-ray' in header_lower and 'server' in header_lower:
            if 'cloudflare' in header_lower['server'].lower():
                score += 0.2
        
        # Check for retry-after header (rate limiting)
        if 'retry-after' in header_lower:
            score += 0.4
        
        return min(1.0, score)
    
    def _analyze_content(self, content: str) -> float:
        """
        Analyze response content for blocking indicators.
        
        Returns:
            float: Suspicion score (0.0 to 1.0)
        """
        if not content:
            return 0.0
        
        score = 0.0
        content_lower = content.lower()
        
        # 1. Direct ban keyword detection
        if self.ban_regex.search(content_lower):
            score += 0.6
        
        # 2. CAPTCHA detection
        captcha_detected = self.detect_captcha(content)
        if captcha_detected:
            score += 0.8  # CAPTCHAs are strong indicators of blocking
        
        # 3. Geolocation blocking
        if self.geo_block_regex.search(content_lower):
            score += 0.7
        
        # 4. JavaScript challenge detection
        for pattern in self.js_challenge_patterns:
            if pattern.search(content):
                score += 0.5
                break
        
        # 5. Short response length (possible error page)
        if len(content) < 500 and any(keyword in content_lower for keyword in ['error', 'blocked', 'denied']):
            score += 0.3
        
        # 6. HTML title analysis
        title_match = re.search(r'<title>(.*?)</title>', content_lower)
        if title_match:
            title = title_match.group(1)
            if any(keyword in title for keyword in ['blocked', 'error', 'denied', 'forbidden']):
                score += 0.4
        
        return min(1.0, score)
    
    def detect_captcha(self, content: str) -> Optional[str]:
        """
        Detect CAPTCHA services in response content.
        
        Args:
            content: HTTP response content
            
        Returns:
            Optional[str]: CAPTCHA service name if detected, None otherwise
        """
        content_lower = content.lower()
        
        # Check each CAPTCHA service
        for service, pattern in self.captcha_patterns.items():
            if pattern.search(content_lower):
                logger.info(f"CAPTCHA detected: {service}")
                return service
        
        return None
    
    def analyze_response_structure(self, content: str) -> Dict[str, any]:
        """
        Analyze the structure of the response for additional insights.
        
        Returns:
            Dict containing analysis results
        """
        analysis = {
            'content_length': len(content),
            'is_html': False,
            'is_json': False,
            'has_forms': False,
            'external_scripts': [],
            'meta_tags': {},
            'suspicious_elements': []
        }
        
        if not content:
            return analysis
        
        content_lower = content.lower()
        
        # Detect content type
        if content_lower.strip().startswith('<!doctype html') or '<html' in content_lower:
            analysis['is_html'] = True
        
        try:
            json.loads(content)
            analysis['is_json'] = True
        except (json.JSONDecodeError, ValueError):
            pass
        
        if analysis['is_html']:
            # Check for forms (potential CAPTCHA forms)
            form_matches = re.findall(r'<form[^>]*>', content_lower)
            analysis['has_forms'] = len(form_matches) > 0
            
            # Extract external script sources
            script_matches = re.findall(r'<script[^>]*src=["\']([^"\']*)["\']', content_lower)
            analysis['external_scripts'] = script_matches
            
            # Extract meta tags
            meta_matches = re.findall(r'<meta[^>]*name=["\']([^"\']*)["\'][^>]*content=["\']([^"\']*)["\']', content)
            analysis['meta_tags'] = dict(meta_matches)
            
            # Check for suspicious elements
            if 'challenge' in content_lower:
                analysis['suspicious_elements'].append('challenge_form')
            if 'verification' in content_lower:
                analysis['suspicious_elements'].append('verification_required')
            if 'cloudflare' in content_lower:
                analysis['suspicious_elements'].append('cloudflare_protection')
        
        return analysis
    
    def get_ban_confidence(
        self, 
        content: str, 
        headers: Dict[str, str], 
        status_code: int
    ) -> Tuple[float, List[str]]:
        """
        Get detailed ban confidence score and reasoning.
        
        Returns:
            Tuple[float, List[str]]: (confidence_score, detection_reasons)
        """
        reasons = []
        total_score = 0.0
        
        # Status code analysis
        if status_code in self.suspicious_status_codes:
            total_score += 30
            reasons.append(f"HTTP {status_code}")
        
        # Header analysis
        header_score = self._analyze_headers(headers) * 20
        if header_score > 0:
            total_score += header_score
            reasons.append("Suspicious headers")
        
        # Content analysis
        content_score = self._analyze_content(content) * 50
        if content_score > 0:
            total_score += content_score
            reasons.append("Suspicious content")
        
        # CAPTCHA detection
        captcha_service = self.detect_captcha(content)
        if captcha_service:
            total_score += 40
            reasons.append(f"CAPTCHA ({captcha_service})")
        
        # Normalize score to 0-1 range
        confidence = min(1.0, total_score / 100.0)
        
        return confidence, reasons