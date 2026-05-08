"""
LLM Client — Groq with exponential-backoff retry.

Design decisions
────────────────
• Single class, no global state — injected via DI.
• Retries on transient errors (rate limits, network blips); returns None
  on permanent failure so agents can fall back gracefully.
• JSON parsing is a first-class method: strips markdown fences,
  validates JSON, returns None on parse error.
• Temperature / max_tokens are defaults; individual calls can override.
"""
import json
import time
from typing import Any, Dict, List, Optional

from groq import Groq, RateLimitError

from app.core.exceptions import LLMError, LLMRateLimitError
from app.core.logging import get_logger

logger = get_logger(__name__)


class LLMClient:
    """
    Thread-safe Groq LLM client.

    Instantiated once per process (via DI / get_llm_client()),
    shared across all agents.
    """

    def __init__(
        self,
        api_key: str,
        model: str,
        temperature: float = 0.3,
        max_tokens: int = 4096,
        max_retries: int = 3,
    ) -> None:
        self._client      = Groq(api_key=api_key)
        self._model       = model
        self._temperature = temperature
        self._max_tokens  = max_tokens
        self._max_retries = max_retries
        logger.info(f"LLMClient ready | model={model} temp={temperature}")

    # ── Public API ────────────────────────────────────────────────────────────

    def complete(
        self,
        messages: List[Dict[str, str]],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> Optional[str]:
        """
        Call the LLM with automatic retry (exponential back-off).

        Returns the raw string response, or None if all retries are exhausted.
        Does NOT raise — agents must treat None as an unavailable signal.
        """
        tokens = max_tokens  or self._max_tokens
        temp   = temperature if temperature is not None else self._temperature
        last_exc: Optional[Exception] = None

        for attempt in range(self._max_retries):
            try:
                resp = self._client.chat.completions.create(
                    model=self._model,
                    messages=messages,
                    temperature=temp,
                    max_tokens=tokens,
                )
                return resp.choices[0].message.content.strip()

            except RateLimitError as exc:
                last_exc = exc
                delay = 2.0 ** attempt          # 1s, 2s, 4s …
                logger.warning(
                    f"LLM rate-limited (attempt {attempt + 1}/{self._max_retries}) "
                    f"— retrying in {delay:.0f}s"
                )
                time.sleep(delay)

            except Exception as exc:
                last_exc = exc
                delay = 1.0 * (2 ** attempt)
                logger.warning(
                    f"LLM error: {exc!r} (attempt {attempt + 1}/{self._max_retries}) "
                    f"— retrying in {delay:.0f}s"
                )
                time.sleep(delay)

        logger.error(
            f"LLM call failed after {self._max_retries} attempts: {last_exc!r}"
        )
        return None  # caller decides how to handle unavailability

    def complete_json(
        self,
        messages: List[Dict[str, str]],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Call LLM and parse the response as JSON.

        Handles:
        • markdown fences (```json … ```)
        • leading/trailing whitespace
        • Invalid JSON → returns None (logged as warning)
        """
        raw = self.complete(messages, max_tokens, temperature)
        if raw is None:
            return None
        return self._parse_json(raw)

    # ── Private helpers ───────────────────────────────────────────────────────

    @staticmethod
    def _parse_json(raw: str) -> Optional[Dict[str, Any]]:
        """Strip markdown fences and parse JSON. Returns None on failure."""
        text = raw.strip()

        # Strip ```json ... ``` or ``` ... ```
        if text.startswith("```"):
            lines = text.split("\n")
            # Remove first line (```json or ```) and last line (```)
            inner = lines[1:-1] if lines[-1].strip() == "```" else lines[1:]
            text = "\n".join(inner).strip()

        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            logger.warning(f"LLM returned non-JSON: {exc} | preview={text[:120]!r}")
            return None
