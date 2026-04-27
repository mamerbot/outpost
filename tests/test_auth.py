"""Tests for the auth module."""


class TestAuth:
    """Tests for auth module."""

    def test_auth_imports(self):
        """Auth-related items should be importable."""
        from outpost.auth import __all__

        assert isinstance(__all__, list)
