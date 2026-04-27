"""Tests for the sandbox module."""


class TestSandbox:
    """Tests for sandbox module."""

    def test_sandbox_imports(self):
        """Sandbox should be importable."""
        from outpost.sandbox import Sandbox

        assert Sandbox is not None

    def test_sandbox_class_exists(self):
        """Sandbox should be a class."""
        from outpost.sandbox import Sandbox

        assert isinstance(Sandbox, type)
