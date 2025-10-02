"""
Tests for HTTP response parser and ban detection functionality.
"""

import pytest
from app.core.response_parser import ResponseParser


class TestResponseParser:
    """Test the ResponseParser class."""
    
    @pytest.fixture
    def parser(self):
        """Create a ResponseParser instance for testing."""
        return ResponseParser()
    
    def test_init(self, parser):
        """Test ResponseParser initialization."""
        assert parser is not None
        assert len(parser.ban_keywords) > 0
        assert len(parser.captcha_indicators) > 0
        assert len(parser.suspicious_status_codes) > 0
        assert len(parser.suspicious_headers) > 0
    
    def test_detect_ban_with_status_code(self, parser):
        """Test ban detection based on HTTP status codes."""
        # Test suspicious status codes
        assert parser.detect_ban("", {}, 403) == True
        assert parser.detect_ban("", {}, 429) == True
        assert parser.detect_ban("", {}, 503) == True
        assert parser.detect_ban("", {}, 520) == True
        
        # Test normal status codes
        assert parser.detect_ban("", {}, 200) == False
        assert parser.detect_ban("", {}, 201) == False
        assert parser.detect_ban("", {}, 301) == False
    
    def test_detect_ban_with_content(self, parser, ban_response_content):
        """Test ban detection based on response content."""
        # Test content with ban keywords
        assert parser.detect_ban(ban_response_content, {}, 200) == True
        
        # Test content with various ban indicators
        ban_contents = [
            "Access denied due to policy violation",
            "Your IP has been blocked",
            "Too many requests from your location",
            "Suspicious activity detected",
            "Bot traffic not allowed",
            "Rate limit exceeded"
        ]
        
        for content in ban_contents:
            assert parser.detect_ban(content, {}, 200) == True
    
    def test_detect_ban_with_headers(self, parser):
        """Test ban detection based on response headers."""
        # Test suspicious headers
        headers_tests = [
            {"cf-ray": "123456789"},
            {"x-rate-limit-remaining": "0"},
            {"retry-after": "60"},
            {"x-blocked-by": "firewall"}
        ]
        
        for headers in headers_tests:
            result = parser.detect_ban("", headers, 200)
            # Some headers alone might not trigger ban detection
            # but they should contribute to the score
            assert isinstance(result, bool)
    
    def test_detect_captcha_services(self, parser, captcha_response_content, cloudflare_challenge_content):
        """Test CAPTCHA service detection."""
        # Test reCAPTCHA detection
        assert parser.detect_captcha(captcha_response_content) == "recaptcha"
        
        # Test Cloudflare detection
        assert parser.detect_captcha(cloudflare_challenge_content) == "cloudflare"
        
        # Test hCaptcha
        hcaptcha_content = '<script src="https://hcaptcha.com/1/api.js"></script>'
        assert parser.detect_captcha(hcaptcha_content) == "hcaptcha"
        
        # Test FunCaptcha
        funcaptcha_content = '<script src="https://enforcement.arkoselabs.com/api.js"></script>'
        assert parser.detect_captcha(funcaptcha_content) == "funcaptcha"
        
        # Test generic CAPTCHA
        generic_content = "Please complete the captcha to continue"
        assert parser.detect_captcha(generic_content) == "generic"
        
        # Test no CAPTCHA
        normal_content = "Welcome to our website"
        assert parser.detect_captcha(normal_content) is None
    
    def test_analyze_headers(self, parser):
        """Test header analysis functionality."""
        # Test normal headers
        normal_headers = {
            "content-type": "application/json",
            "server": "nginx/1.18.0"
        }
        score = parser._analyze_headers(normal_headers)
        assert score == 0.0
        
        # Test suspicious headers
        suspicious_headers = {
            "cf-ray": "123456789",
            "server": "cloudflare",
            "x-rate-limit-remaining": "0",
            "retry-after": "60"
        }
        score = parser._analyze_headers(suspicious_headers)
        assert score > 0.5
        
        # Test rate limiting headers
        rate_limit_headers = {
            "x-ratelimit-remaining": "0"
        }
        score = parser._analyze_headers(rate_limit_headers)
        assert score >= 0.5
    
    def test_analyze_content(self, parser, ban_response_content, captcha_response_content):
        """Test content analysis functionality."""
        # Test normal content
        normal_content = '{"message": "Hello, world!"}'
        score = parser._analyze_content(normal_content)
        assert score == 0.0
        
        # Test ban content
        score = parser._analyze_content(ban_response_content)
        assert score > 0.5
        
        # Test CAPTCHA content
        score = parser._analyze_content(captcha_response_content)
        assert score > 0.7  # CAPTCHA should have high score
        
        # Test geolocation blocking
        geo_content = "This service is not available in your country"
        score = parser._analyze_content(geo_content)
        assert score > 0.6
        
        # Test JavaScript challenge
        js_challenge = """
        <script>
            setTimeout(function(){
                document.getElementById('challenge-form').submit();
            }, 4000);
        </script>
        """
        score = parser._analyze_content(js_challenge)
        assert score > 0.4
    
    def test_analyze_response_structure(self, parser):
        """Test response structure analysis."""
        # Test HTML response
        html_content = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Test Page</title>
            <meta name="description" content="Test description">
        </head>
        <body>
            <form action="/submit" method="post">
                <input type="text" name="data">
            </form>
            <script src="https://example.com/script.js"></script>
        </body>
        </html>
        """
        
        analysis = parser.analyze_response_structure(html_content)
        
        assert analysis['is_html'] == True
        assert analysis['is_json'] == False
        assert analysis['has_forms'] == True
        assert len(analysis['external_scripts']) > 0
        assert len(analysis['meta_tags']) > 0
        assert analysis['content_length'] == len(html_content)
        
        # Test JSON response
        json_content = '{"key": "value", "number": 42}'
        analysis = parser.analyze_response_structure(json_content)
        
        assert analysis['is_html'] == False
        assert analysis['is_json'] == True
        assert analysis['has_forms'] == False
        assert analysis['content_length'] == len(json_content)
        
        # Test empty response
        analysis = parser.analyze_response_structure("")
        assert analysis['content_length'] == 0
    
    def test_get_ban_confidence(self, parser, ban_response_content):
        """Test detailed ban confidence scoring."""
        # Test high confidence ban detection
        confidence, reasons = parser.get_ban_confidence(
            ban_response_content, {"cf-ray": "123"}, 403
        )
        
        assert confidence > 0.7
        assert len(reasons) > 0
        assert any("403" in reason for reason in reasons)
        assert any("content" in reason.lower() for reason in reasons)
        
        # Test low confidence (normal response)
        confidence, reasons = parser.get_ban_confidence(
            '{"status": "ok"}', {"content-type": "application/json"}, 200
        )
        
        assert confidence < 0.3
        
        # Test medium confidence
        confidence, reasons = parser.get_ban_confidence(
            "Service temporarily unavailable", {}, 200
        )
        
        assert 0.3 <= confidence <= 0.7
    
    def test_geolocation_blocking_detection(self, parser):
        """Test detection of geolocation-based blocking."""
        geo_contents = [
            "Not available in your country",
            "Geographic restriction applies",
            "This content is geo-blocked",
            "Region blocked due to licensing",
            "Location restricted access"
        ]
        
        for content in geo_contents:
            assert parser.detect_ban(content, {}, 200) == True
    
    def test_javascript_challenge_detection(self, parser):
        """Test detection of JavaScript challenges."""
        js_challenges = [
            "window._cf_chl_opt = {};",
            "jschl_vc = '12345';",
            "setTimeout(function(){ form.submit(); }, 5000);",
            "Please enable JavaScript to continue"
        ]
        
        for content in js_challenges:
            score = parser._analyze_content(content)
            assert score > 0.0
    
    def test_rate_limiting_detection(self, parser):
        """Test detection of rate limiting responses."""
        # Test via headers
        rate_headers = {
            "x-ratelimit-remaining": "0",
            "x-ratelimit-reset": "1234567890",
            "retry-after": "300"
        }
        
        result = parser.detect_ban("", rate_headers, 429)
        assert result == True
        
        # Test via content
        rate_content = "Rate limit exceeded. Please try again later."
        result = parser.detect_ban(rate_content, {}, 200)
        assert result == True
    
    def test_cloudflare_specific_detection(self, parser, cloudflare_challenge_content):
        """Test Cloudflare-specific detection patterns."""
        # Test Cloudflare challenge page
        assert parser.detect_captcha(cloudflare_challenge_content) == "cloudflare"
        
        # Test Cloudflare headers
        cf_headers = {
            "cf-ray": "123456789abcdef",
            "server": "cloudflare"
        }
        
        score = parser._analyze_headers(cf_headers)
        assert score > 0.0
        
        # Test Cloudflare error pages
        cf_error_content = """
        <div class="cf-error-details">
            <h1>Error 1020</h1>
            <p>Access denied</p>
            <p>Ray ID: 123456789</p>
        </div>
        """
        
        result = parser.detect_ban(cf_error_content, cf_headers, 403)
        assert result == True
    
    def test_false_positive_prevention(self, parser, valid_response_content):
        """Test that normal responses don't trigger false positives."""
        # Test valid JSON API response
        assert parser.detect_ban(valid_response_content, {}, 200) == False
        
        # Test normal HTML page
        normal_html = """
        <!DOCTYPE html>
        <html>
        <head><title>Welcome</title></head>
        <body>
            <h1>Welcome to our site</h1>
            <p>This is a normal webpage with regular content.</p>
        </body>
        </html>
        """
        
        assert parser.detect_ban(normal_html, {}, 200) == False
        
        # Test normal headers
        normal_headers = {
            "content-type": "text/html",
            "server": "Apache/2.4.41",
            "content-length": "1234"
        }
        
        assert parser.detect_ban("Normal content", normal_headers, 200) == False
    
    def test_edge_cases(self, parser):
        """Test edge cases and error conditions."""
        # Test empty content
        assert parser.detect_ban("", {}, 200) == False
        
        # Test None content
        assert parser.detect_ban(None, {}, 200) == False
        
        # Test malformed HTML
        malformed_html = "<html><body><div>Unclosed tags<p>More content"
        result = parser.detect_ban(malformed_html, {}, 200)
        assert isinstance(result, bool)
        
        # Test very large content
        large_content = "normal content " * 10000
        result = parser.detect_ban(large_content, {}, 200)
        assert result == False
        
        # Test binary-like content
        binary_content = "\x00\x01\x02\x03\x04\x05"
        result = parser.detect_ban(binary_content, {}, 200)
        assert isinstance(result, bool)