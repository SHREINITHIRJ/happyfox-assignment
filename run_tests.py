import pytest  # type: ignore
import sys

def main():
    """Run all tests with coverage and HTML report."""
    return pytest.main([
        "--cov=.",
        "--cov-report=term-missing",
        "--cov-report=html",
        "tests"
    ])

if __name__ == "__main__":
    sys.exit(main())
