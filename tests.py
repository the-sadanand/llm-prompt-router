"""
tests.py — Unit and integration tests for the prompt router.

Run with:
    python -m pytest tests.py -v          # requires pytest
    python tests.py                        # plain unittest runner
"""

from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

# Ensure the project root is on the path when run directly
sys.path.insert(0, str(Path(__file__).parent))

from prompts import SYSTEM_PROMPTS, CLASSIFIER_PROMPT
import router as router_module
from router import classify_intent, route_and_respond, handle_message, log_request


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_mock_chat(return_value: str):
    """Return a patcher that replaces _chat_completion with a fixed return."""
    return patch.object(router_module, "_chat_completion", return_value=return_value)


# ── Prompt configuration tests ────────────────────────────────────────────────

class TestSystemPrompts(unittest.TestCase):
    def test_at_least_four_prompts(self):
        real_intents = {k for k in SYSTEM_PROMPTS if k != "unclear"}
        self.assertGreaterEqual(len(real_intents), 4, "Need ≥4 expert prompts")

    def test_required_intents_present(self):
        for label in ("code", "data", "writing", "career", "unclear"):
            self.assertIn(label, SYSTEM_PROMPTS, f"Missing intent: {label}")

    def test_prompts_are_non_empty_strings(self):
        for k, v in SYSTEM_PROMPTS.items():
            self.assertIsInstance(v, str)
            self.assertGreater(len(v.strip()), 20, f"Prompt '{k}' is too short")

    def test_classifier_prompt_contains_all_labels(self):
        for label in ("code", "data", "writing", "career", "unclear"):
            self.assertIn(label, CLASSIFIER_PROMPT)


# ── classify_intent tests ─────────────────────────────────────────────────────

class TestClassifyIntent(unittest.TestCase):

    def test_valid_code_intent(self):
        with _make_mock_chat('{"intent": "code", "confidence": 0.95}'):
            result = classify_intent("how do I sort a list in Python?")
        self.assertEqual(result["intent"], "code")
        self.assertAlmostEqual(result["confidence"], 0.95)

    def test_valid_data_intent(self):
        with _make_mock_chat('{"intent": "data", "confidence": 0.88}'):
            result = classify_intent("what is the average of 10, 20, 30?")
        self.assertEqual(result["intent"], "data")

    def test_valid_writing_intent(self):
        with _make_mock_chat('{"intent": "writing", "confidence": 0.80}'):
            result = classify_intent("my paragraph sounds awkward")
        self.assertEqual(result["intent"], "writing")

    def test_valid_career_intent(self):
        with _make_mock_chat('{"intent": "career", "confidence": 0.82}'):
            result = classify_intent("how do I prepare for a job interview?")
        self.assertEqual(result["intent"], "career")

    def test_unclear_intent(self):
        with _make_mock_chat('{"intent": "unclear", "confidence": 0.4}'):
            result = classify_intent("hey")
        self.assertEqual(result["intent"], "unclear")

    def test_malformed_json_defaults_to_unclear(self):
        with _make_mock_chat("this is not json at all"):
            result = classify_intent("some message")
        self.assertEqual(result["intent"], "unclear")
        self.assertEqual(result["confidence"], 0.0)

    def test_empty_response_defaults_to_unclear(self):
        with _make_mock_chat(""):
            result = classify_intent("some message")
        self.assertEqual(result["intent"], "unclear")

    def test_unknown_intent_label_defaults_to_unclear(self):
        with _make_mock_chat('{"intent": "cooking", "confidence": 0.9}'):
            result = classify_intent("how do I make pasta?")
        self.assertEqual(result["intent"], "unclear")

    def test_low_confidence_overridden_to_unclear(self):
        # confidence 0.5 is below default threshold 0.7
        with _make_mock_chat('{"intent": "code", "confidence": 0.5}'):
            result = classify_intent("hmm maybe fix the thing?")
        self.assertEqual(result["intent"], "unclear")

    def test_markdown_fenced_json_still_parsed(self):
        fenced = '```json\n{"intent": "code", "confidence": 0.91}\n```'
        with _make_mock_chat(fenced):
            result = classify_intent("debug my script")
        self.assertEqual(result["intent"], "code")

    def test_http_error_defaults_to_unclear(self):
        import httpx
        with patch.object(
            router_module,
            "_chat_completion",
            side_effect=httpx.HTTPStatusError("err", request=MagicMock(), response=MagicMock()),
        ):
            result = classify_intent("test message")
        self.assertEqual(result["intent"], "unclear")
        self.assertEqual(result["confidence"], 0.0)

    # Manual override
    def test_manual_override_code(self):
        result = classify_intent("@code fix this bug: for i in range(10) print(i)")
        self.assertEqual(result["intent"], "code")
        self.assertEqual(result["confidence"], 1.0)

    def test_manual_override_career(self):
        result = classify_intent("@career how do I get promoted?")
        self.assertEqual(result["intent"], "career")

    def test_manual_override_invalid_falls_through_to_llm(self):
        with _make_mock_chat('{"intent": "data", "confidence": 0.85}'):
            result = classify_intent("@unknown something")
        # "@unknown" is not a valid intent, so the LLM is called normally
        self.assertEqual(result["intent"], "data")


# ── route_and_respond tests ───────────────────────────────────────────────────

class TestRouteAndRespond(unittest.TestCase):

    def test_routes_code(self):
        with _make_mock_chat("Here is the fixed code: ..."):
            resp = route_and_respond("fix my bug", {"intent": "code", "confidence": 0.9})
        self.assertIsInstance(resp, str)
        self.assertTrue(len(resp) > 0)

    def test_routes_unclear_returns_question(self):
        with _make_mock_chat("Could you clarify — are you asking about coding, data, writing, or career?"):
            resp = route_and_respond("hey", {"intent": "unclear", "confidence": 0.4})
        self.assertIn("?", resp)

    def test_strips_override_prefix_before_sending(self):
        captured_messages = []

        def capture(system_prompt, user_message, **kwargs):
            captured_messages.append(user_message)
            return "response"

        with patch.object(router_module, "_chat_completion", side_effect=capture):
            route_and_respond("@code fix this bug", {"intent": "code", "confidence": 1.0})

        self.assertEqual(captured_messages[0], "fix this bug")

    def test_generation_http_error_returns_friendly_message(self):
        import httpx
        with patch.object(
            router_module,
            "_chat_completion",
            side_effect=httpx.HTTPStatusError("err", request=MagicMock(), response=MagicMock()),
        ):
            resp = route_and_respond("test", {"intent": "code", "confidence": 0.9})
        self.assertIn("error", resp.lower())


# ── Logging tests ─────────────────────────────────────────────────────────────

class TestLogging(unittest.TestCase):

    def setUp(self):
        self.log_path = Path("_test_route_log.jsonl")
        router_module.LOG_FILE = self.log_path

    def tearDown(self):
        if self.log_path.exists():
            self.log_path.unlink()
        router_module.LOG_FILE = Path("route_log.jsonl")

    def test_log_entry_created(self):
        log_request("hello", {"intent": "unclear", "confidence": 0.0}, "Clarifying question?")
        self.assertTrue(self.log_path.exists())

    def test_log_entry_is_valid_json(self):
        log_request("test msg", {"intent": "code", "confidence": 0.9}, "Here is code")
        line = self.log_path.read_text().strip()
        entry = json.loads(line)
        self.assertEqual(entry["intent"], "code")
        self.assertEqual(entry["user_message"], "test msg")
        self.assertIn("final_response", entry)
        self.assertIn("confidence", entry)
        self.assertIn("timestamp", entry)

    def test_multiple_entries_appended(self):
        for i in range(3):
            log_request(f"msg {i}", {"intent": "data", "confidence": 0.8}, f"response {i}")
        lines = self.log_path.read_text().strip().splitlines()
        self.assertEqual(len(lines), 3)
        for line in lines:
            json.loads(line)  # must not raise


# ── handle_message integration ────────────────────────────────────────────────

class TestHandleMessage(unittest.TestCase):

    def test_returns_expected_keys(self):
        classifier_json = '{"intent": "code", "confidence": 0.93}'
        generation_text = "Here is the fixed code."

        call_count = 0

        def mock_chat(system_prompt, user_message, **kwargs):
            nonlocal call_count
            call_count += 1
            return classifier_json if call_count == 1 else generation_text

        with patch.object(router_module, "_chat_completion", side_effect=mock_chat):
            result = handle_message("fix my Python bug")

        self.assertIn("intent", result)
        self.assertIn("confidence", result)
        self.assertIn("response", result)
        self.assertEqual(result["intent"], "code")
        self.assertEqual(call_count, 2)  # classifier + generator


if __name__ == "__main__":
    unittest.main(verbosity=2)
