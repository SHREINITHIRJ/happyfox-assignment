import run_tests
import pytest # type: ignore
import runpy

def test_run_tests_success(monkeypatch):
    """Test when pytest.main() returns success code 0."""
    monkeypatch.setattr(pytest, "main", lambda args: 0)
    assert run_tests.main() == 0

def test_run_tests_failure(monkeypatch):
    """Test when pytest.main() returns failure code 1."""
    monkeypatch.setattr(pytest, "main", lambda args: 1)
    assert run_tests.main() == 1

def test_run_tests_main_block(monkeypatch):
    """Test running run_tests.py as a script."""
    monkeypatch.setattr(pytest, "main", lambda args: 0)
    # Catch SystemExit so pytest doesn't treat it as a failure
    with pytest.raises(SystemExit) as exc:
        runpy.run_module("run_tests", run_name="__main__")
    assert exc.value.code == 0
