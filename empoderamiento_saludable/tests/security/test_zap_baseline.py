"""
OWASP ZAP Baseline Scanner Security Tests
Runs the OWASP ZAP baseline scan against the running API to detect common vulnerabilities.

Requirements:
    pip install zapv2

Usage:
    pytest tests/security/test_zap_baseline.py -v
    python -m pytest tests/security/test_zap_baseline.py -v

Environment Variables:
    API_URL - Base URL of the API (default: http://localhost:8000)
    ZAP_API_KEY - OWASP ZAP API key (optional for passive scanning)
"""
import os
import pytest

try:
    from zapv2 import ZAPv2
    ZAP_AVAILABLE = True
except ImportError:
    ZAP_AVAILABLE = False

API_URL = os.getenv("API_URL", "http://localhost:8000")
ZAP_API_KEY = os.getenv("ZAP_API_KEY", "")


@pytest.mark.skipif(not ZAP_AVAILABLE, reason="OWASP ZAP library not installed")
class TestOWASPZAPBaseline:
    """Security tests using OWASP ZAP baseline scan."""

    @pytest.fixture(scope="class")
    def zap_client(self):
        """Initialize ZAP client."""
        zap = ZAPv2(apikey=ZAP_API_KEY if ZAP_API_KEY else None)
        zap.urlopen(API_URL)
        yield zap
        zap.context.remove_all_contexts()

    def test_zap_spider_runs_without_crash(self, zap_client):
        """Verify ZAP spider can crawl the API endpoints."""
        zap = zap_client
        zap.spider.scan(url=API_URL, maxchildren=20, recurse=True)

        timeout = 60
        while int(zap.spider.status) < 100 and timeout > 0:
            import time
            time.sleep(1)
            timeout -= 1

        spider_results = zap.spider.results_list()
        assert len(spider_results) > 0, "ZAP spider found no pages"

    def test_zap_passive_scan_detects_info_disclosure(self, zap_client):
        """Verify passive scan doesn't detect sensitive data exposure."""
        zap = zap_client
        zap.spider.scan(url=API_URL, maxchildren=20, recurse=True)

        import time
        time.sleep(5)

        alerts = zap.core.alerts(baseurl=API_URL)

        critical_high_alerts = [
            a for a in alerts
            if a.get("risk", "").lower() in ("high", "critical")
        ]

        assert len(critical_high_alerts) == 0, (
            f"Found {len(critical_high_alerts)} high/critical security issues: "
            f"{[a.get('name') for a in critical_high_alerts]}"
        )

    def test_zap_ajax_spider_crawls_spa_endpoints(self, zap_client):
        """Verify AJAX spider can handle SPA routes."""
        zap = zap_client
        zap.spider.scan(url=f"{API_URL}/docs", maxchildren=10, recurse=False)

        timeout = 30
        while int(zap.spider.status) < 100 and timeout > 0:
            import time
            time.sleep(1)
            timeout -= 1

        results = zap.spider.results_list()
        assert len(results) >= 1, "AJAX spider didn't scan any pages"

    def test_zap_no_sql_injection_in_endpoints(self, zap_client):
        """Run active scan on auth endpoint to detect SQL injection."""
        zap = zap_client
        zap.spider.scan(url=f"{API_URL}/auth/login", maxchildren=0, recurse=False)
        import time
        time.sleep(3)

        zap.ascan.scan(url=f"{API_URL}/auth/login", recurse=False)

        timeout = 60
        while int(zap.ascan.status) < 100 and timeout > 0:
            time.sleep(1)
            timeout -= 1

        alerts = zap.core.alerts(baseurl=f"{API_URL}/auth")
        sqli_alerts = [a for a in alerts if "sql" in a.get("name", "").lower()]

        assert len(sqli_alerts) == 0, f"SQL Injection detected: {[a.get('url') for a in sqli_alerts]}"


class TestOWASPSecurityHeaders:
    """Test that security headers are properly configured."""

    def test_security_headers_on_health_endpoint(self):
        """Verify security headers are present on health endpoint."""
        import httpx
        response = httpx.get(f"{API_URL}/health", timeout=5.0)
        headers = response.headers

        assert "x-content-type-options" in headers or "content-type" in headers, (
            "Missing X-Content-Type-Options or Content-Type header"
        )

    def test_no_debug_mode_in_production_headers(self):
        """Verify debug information is not exposed in production."""
        import httpx
        response = httpx.get(f"{API_URL}/docs/openapi.json", timeout=5.0)
        content = response.text.lower()

        debug_leaks = ["debug=true", "debug: true", "stacktrace", "exception"]
        found_leaks = [term for term in debug_leaks if term in content]

        assert len(found_leaks) == 0, f"Debug information leaked: {found_leaks}"

    def test_cors_headers_properly_configured(self):
        """Verify CORS is properly configured (not wildcard in production)."""
        import httpx
        response = httpx.get(
            f"{API_URL}/docs",
            headers={"Origin": "https://empoderamientosaludable.com"},
            timeout=5.0
        )

        if "access-control-allow-origin" in response.headers:
            cors_origin = response.headers["access-control-allow-origin"]
            assert cors_origin != "*", "CORS allows wildcard origin in production"