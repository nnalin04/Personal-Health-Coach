import pytest
import app.main as main_module


@pytest.fixture(autouse=True)
def force_offline_ai(monkeypatch):
    """Tests must not call external AI providers."""
    monkeypatch.setenv("AI_OFFLINE_MODE", "1")
    monkeypatch.setenv("GEMINI_API_KEY", "dummy-key-for-tests")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.5-flash")


@pytest.fixture(autouse=True)
def reset_rate_limit():
    """Clear the in-memory rate-limit log before every test so tests don't
    bleed request counts into each other."""
    main_module._request_log.clear()
    yield
    main_module._request_log.clear()
