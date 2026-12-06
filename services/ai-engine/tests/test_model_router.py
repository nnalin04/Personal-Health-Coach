"""
Tests for the multi-model routing layer.

All tests use unittest.mock — no real API calls are made.
Groq SDK stub are injected into sys.modules at module load time
so tests work even when that package is not installed (CI / local dev).
"""
import sys
import types
import unittest
from unittest.mock import MagicMock, patch

# ── SDK stubs (inject before any app imports) ─────────────────────────────────

def _stub_module(name: str) -> types.ModuleType:
    mod = types.ModuleType(name)
    sys.modules[name] = mod
    return mod

if "groq" not in sys.modules:
    _groq_mod = _stub_module("groq")
    _groq_mod.Groq = MagicMock  # type: ignore
    _groq_mod.APIError = Exception  # type: ignore

# ── helpers ───────────────────────────────────────────────────────────────────

def _groq_response(content: str) -> MagicMock:
    msg   = MagicMock(); msg.content = content
    ch    = MagicMock(); ch.message  = msg
    resp  = MagicMock(); resp.choices = [ch]
    return resp


# ═══════════════════════════════════════════════════════════════════════════════
# GroqClient tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestGroqClientMissingKey(unittest.TestCase):
    def setUp(self):
        import app.ai.model_router as mr; mr._reset_singletons()

    def test_raises_value_error_when_key_missing(self):
        with patch.dict("os.environ", {"GROQ_API_KEY": ""}, clear=False):
            from app.ai.groq_client import GroqClient
            with self.assertRaises(ValueError):
                GroqClient()


class TestGroqClientGenerateJson(unittest.TestCase):
    def setUp(self):
        import app.ai.model_router as mr; mr._reset_singletons()
        # Clear cached module so __init__ picks up fresh mock
        sys.modules.pop("app.ai.groq_client", None)

    def _make_client(self, mock_instance):
        """Create a GroqClient with mock SDK injected."""
        mock_groq_class = MagicMock(return_value=mock_instance)
        sys.modules["groq"].Groq = mock_groq_class  # type: ignore
        with patch.dict("os.environ", {"GROQ_API_KEY": "test-key"}, clear=False):
            from app.ai.groq_client import GroqClient
            return GroqClient()

    def test_returns_parsed_dict(self):
        mock_sdk = MagicMock()
        mock_sdk.chat.completions.create.return_value = _groq_response('{"result": "ok"}')
        client = self._make_client(mock_sdk)
        result = client.generate_json("sys", "usr")
        self.assertEqual(result, {"result": "ok"})

    def test_strips_markdown_fences(self):
        mock_sdk = MagicMock()
        mock_sdk.chat.completions.create.return_value = _groq_response(
            "```json\n{\"value\": 42}\n```"
        )
        client = self._make_client(mock_sdk)
        result = client.generate_json("sys", "usr")
        self.assertEqual(result, {"value": 42})

    def test_raises_ai_error_on_invalid_json(self):
        from app.ai.base_client import AIError
        mock_sdk = MagicMock()
        mock_sdk.chat.completions.create.return_value = _groq_response("not json at all")
        client = self._make_client(mock_sdk)
        with self.assertRaises(AIError):
            client.generate_json("sys", "usr")

    def test_generate_text_returns_string(self):
        mock_sdk = MagicMock()
        mock_sdk.chat.completions.create.return_value = _groq_response("hello world")
        client = self._make_client(mock_sdk)
        result = client.generate_text("sys", "usr")
        self.assertEqual(result, "hello world")

    def test_vision_json_encodes_image_as_base64(self):
        mock_sdk = MagicMock()
        mock_sdk.chat.completions.create.return_value = _groq_response('{"foods": []}')
        client = self._make_client(mock_sdk)
        result = client.generate_vision_json("sys", "describe food", b"\xff\xd8\xff", "image/jpeg")
        self.assertEqual(result, {"foods": []})
        # Check that image_url was in the call args
        call_args = mock_sdk.chat.completions.create.call_args
        messages = call_args[1]["messages"] if call_args[1] else call_args[0][0]
        # The user message content should be a list with image_url
        user_msg = next(m for m in messages if m.get("role") == "user")
        content = user_msg["content"]
        self.assertIsInstance(content, list)
        types_seen = {c["type"] for c in content}
        self.assertIn("image_url", types_seen)


class TestGroqClientFallbackOnError(unittest.TestCase):
    def setUp(self):
        import app.ai.model_router as mr; mr._reset_singletons()
        sys.modules.pop("app.ai.groq_client", None)

    def test_raises_ai_error_after_retries(self):
        from app.ai.base_client import AIError
        mock_sdk = MagicMock()
        mock_sdk.chat.completions.create.side_effect = Exception("timeout")
        mock_groq_class = MagicMock(return_value=mock_sdk)
        sys.modules["groq"].Groq = mock_groq_class  # type: ignore

        with patch.dict("os.environ", {"GROQ_API_KEY": "test-key"}, clear=False):
            from app.ai.groq_client import GroqClient
            client = GroqClient()

        with patch("app.ai.groq_client.time.sleep"):
            with self.assertRaises(AIError):
                client.generate_json("sys", "usr")


# ═══════════════════════════════════════════════════════════════════════════════
# model_router tests
# ═══════════════════════════════════════════════════════════════════════════════

class TestModelRouterUsesGroqForFood(unittest.TestCase):
    def setUp(self):
        import app.ai.model_router as mr; mr._reset_singletons()
        sys.modules.pop("app.ai.groq_client", None)
        sys.modules["groq"].Groq = MagicMock()  # type: ignore

    def test_returns_groq_client_when_key_present(self):
        env = {"GROQ_API_KEY": "test-key", "GEMINI_API_KEY": "test-gemini"}
        with patch.dict("os.environ", env, clear=False):
            with patch("google.generativeai.configure"), \
                 patch("google.generativeai.GenerativeModel"):
                from app.ai.model_router import get_vision_client, _reset_singletons
                _reset_singletons()
                from app.ai.groq_client import GroqClient
                result = get_vision_client("FOOD")
                self.assertIsInstance(result, GroqClient)


class TestModelRouterFallbackToGeminiWhenGroqMissing(unittest.TestCase):
    def setUp(self):
        import app.ai.model_router as mr; mr._reset_singletons()

    def test_falls_back_to_gemini(self):
        env = {"GROQ_API_KEY": "", "GEMINI_API_KEY": "test-gemini"}
        with patch.dict("os.environ", env, clear=False):
            with patch("google.generativeai.configure"), \
                 patch("google.generativeai.GenerativeModel"):
                from app.ai.model_router import get_vision_client, _reset_singletons
                _reset_singletons()
                from app.ai.gemini_client import GeminiClient
                result = get_vision_client("FOOD")
                self.assertIsInstance(result, GeminiClient)


class TestModelRouterText(unittest.TestCase):
    def setUp(self):
        import app.ai.model_router as mr; mr._reset_singletons()
        sys.modules.pop("app.ai.groq_client", None)
        sys.modules["groq"].Groq = MagicMock()  # type: ignore

    def test_text_uses_groq_when_available(self):
        env = {"GROQ_API_KEY": "test-key", "GEMINI_API_KEY": "test-gemini"}
        with patch.dict("os.environ", env, clear=False):
            with patch("google.generativeai.configure"), \
                 patch("google.generativeai.GenerativeModel"):
                from app.ai.model_router import get_client, _reset_singletons
                _reset_singletons()
                from app.ai.groq_client import GroqClient
                result = get_client("TEXT")
                self.assertIsInstance(result, GroqClient)

    def test_reset_singletons_clears_state(self):
        from app.ai.model_router import _reset_singletons
        import app.ai.model_router as mr
        # Set some state
        mr._groq_init_failed = True
        _reset_singletons()
        self.assertFalse(mr._groq_init_failed)
        self.assertIsNone(mr._groq_client)
        self.assertIsNone(mr._gemini_client)
