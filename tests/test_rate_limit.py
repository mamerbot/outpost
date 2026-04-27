"""Tests for the rate limiting module."""


class TestRateLimit:
    """Tests for rate_limit module."""

    def test_rate_limit_imports(self):
        """RateLimit should be importable."""
        from outpost.rate_limit import RateLimit

        assert RateLimit is not None

    def test_rate_limit_class_exists(self):
        """RateLimit should be a class."""
        from outpost.rate_limit import RateLimit

        assert isinstance(RateLimit, type)
