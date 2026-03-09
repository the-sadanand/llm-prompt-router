"""
router.py — Core logic for the LLM-powered intent router.

Two main public functions:
    classify_intent(message)      → {"intent": str, "confidence": float}
    route_and_respond(message, intent_result) → str
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv

from prompts import CLASSIFIER_PROMPT, SYSTEM_PROMPTS

load_dotenv()

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

API_KEY: str = os.getenv("OPENAI_API_KEY", "ollama")
BASE_URL: str = os.getenv("OPENAI_BASE_URL", "http://localhost:11434/v1")
CLASSIFIER_MODEL: str = os.getenv("CLASSIFIER_MODEL", "llama3.2")
GENERATION_MODEL: str = os.getenv("GENERATION_MODEL", "llama3.2")
CONFIDENCE_THRESHOLD: float = float(os.getenv("CONFIDENCE_THRESHOLD", "0.7"))
LOG_FILE: Path = Path(os.getenv("LOG_FILE", "route_log.jsonl"))

VALID_INTENTS = frozenset(SYSTEM_PROMPTS.keys())

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Low-level API helper
# ---------------------------------------------------------------------------


def _chat_completion(
    system_prompt: str,
    user_message: str,
    model: str,
    temperature: float = 0.2,
    max_tokens: int = 512,
) -> str:
    """
    Make a single chat-completion call and return the assistant's text.
    Raises httpx.HTTPStatusError on non-2xx responses.
    """
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
    }
    with httpx.Client(timeout=60) as client:
        response = client.post(
            f"{BASE_URL}/chat/completions",
            headers=headers,
            json=payload,
        )
        response.raise_for_status()
    data = response.json()
    return data["choices"][0]["message"]["content"].strip()


# ---------------------------------------------------------------------------
# Public functions
# ---------------------------------------------------------------------------


def classify_intent(message: str) -> dict[str, Any]:
    """
    Classify the intent of *message* using a lightweight LLM call.

    Returns a dict conforming to:
        {"intent": str, "confidence": float}

    Never raises; falls back to {"intent": "unclear", "confidence": 0.0}
    on any error or malformed response.
    """
    # --- Manual @<intent> override ----------------------------------------
    override_match = re.match(r"^@(\w+)\s+", message.strip())
    if override_match:
        label = override_match.group(1).lower()
        if label in VALID_INTENTS:
            logger.info("Manual intent override detected: '%s'", label)
            return {"intent": label, "confidence": 1.0, "_override": True}

    # --- LLM classifier call -----------------------------------------------
    fallback: dict[str, Any] = {"intent": "unclear", "confidence": 0.0}
    try:
        raw = _chat_completion(
            system_prompt=CLASSIFIER_PROMPT,
            user_message=message,
            model=CLASSIFIER_MODEL,
            temperature=0.0,
            max_tokens=64,
        )
        logger.debug("Classifier raw response: %s", raw)

        # Strip accidental markdown fences
        clean = re.sub(r"^```[^\n]*\n?|```$", "", raw.strip()).strip()
        parsed: dict = json.loads(clean)

        intent: str = str(parsed.get("intent", "unclear")).lower()
        confidence: float = float(parsed.get("confidence", 0.0))

        if intent not in VALID_INTENTS:
            logger.warning("Unknown intent label '%s'; defaulting to unclear.", intent)
            intent = "unclear"
            confidence = 0.0

        # --- Confidence threshold check ------------------------------------
        if confidence < CONFIDENCE_THRESHOLD and intent != "unclear":
            logger.info(
                "Confidence %.2f below threshold %.2f for intent '%s'; rerouting to unclear.",
                confidence,
                CONFIDENCE_THRESHOLD,
                intent,
            )
            intent = "unclear"

        return {"intent": intent, "confidence": round(confidence, 4)}

    except json.JSONDecodeError as exc:
        logger.error("Failed to parse classifier JSON: %s", exc)
        return fallback
    except httpx.HTTPStatusError as exc:
        logger.error("HTTP error during classification: %s", exc)
        return fallback
    except Exception as exc:  # noqa: BLE001
        logger.error("Unexpected error during classification: %s", exc)
        return fallback


def route_and_respond(message: str, intent_result: dict[str, Any]) -> str:
    """
    Select the appropriate expert system prompt based on *intent_result*
    and generate a response using a second LLM call.

    Returns the final response string.
    """
    intent: str = intent_result.get("intent", "unclear")

    # Strip manual-override prefix before sending to the expert persona
    clean_message = re.sub(r"^@\w+\s+", "", message.strip())

    system_prompt = SYSTEM_PROMPTS.get(intent, SYSTEM_PROMPTS["unclear"])

    logger.info("Routing to persona: '%s'", intent)
    try:
        response = _chat_completion(
            system_prompt=system_prompt,
            user_message=clean_message,
            model=GENERATION_MODEL,
            temperature=0.4,
            max_tokens=1024,
        )
        return response
    except httpx.HTTPStatusError as exc:
        logger.error("HTTP error during generation: %s", exc)
        return "Sorry, I encountered an error generating a response. Please try again."
    except Exception as exc:  # noqa: BLE001
        logger.error("Unexpected error during generation: %s", exc)
        return "Sorry, something went wrong. Please try again."


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------


def log_request(
    user_message: str,
    intent_result: dict[str, Any],
    final_response: str,
) -> None:
    """Append a JSON-Lines log entry for observability."""
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "intent": intent_result.get("intent"),
        "confidence": intent_result.get("confidence"),
        "user_message": user_message,
        "final_response": final_response,
    }
    try:
        with LOG_FILE.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError as exc:
        logger.error("Failed to write log entry: %s", exc)


# ---------------------------------------------------------------------------
# High-level convenience
# ---------------------------------------------------------------------------


def handle_message(message: str) -> dict[str, Any]:
    """
    Full pipeline: classify → route → respond → log.

    Returns:
        {
            "intent": str,
            "confidence": float,
            "response": str,
        }
    """
    start = time.perf_counter()
    intent_result = classify_intent(message)
    response = route_and_respond(message, intent_result)
    elapsed = time.perf_counter() - start

    log_request(message, intent_result, response)

    logger.info(
        "Handled in %.2fs | intent=%s | confidence=%.2f",
        elapsed,
        intent_result["intent"],
        intent_result["confidence"],
    )

    return {
        "intent": intent_result["intent"],
        "confidence": intent_result["confidence"],
        "response": response,
    }
