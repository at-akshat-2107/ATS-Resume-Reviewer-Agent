"""
BaseAgent — abstract base class for all pipeline agents.

Design principles
─────────────────
• Constructor injection: every agent receives an LLMClient; no module-level
  globals, no hidden state — makes unit testing trivial (inject a mock).
• run() is the single public entry point; signature is agent-specific and
  enforced by the Protocol in pipeline/orchestrator.py.
• Shared helpers (_call_llm, _call_llm_json) avoid copy-paste between agents.
• logger is named after the concrete subclass module, not "base".
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from app.core.logging import get_logger
from app.infrastructure.llm.client import LLMClient


class BaseAgent(ABC):
    """
    Abstract base for all 6 pipeline agents.

    Subclasses must implement run().
    They may call self._call_llm() or self._call_llm_json() for LLM access.
    """

    def __init__(self, llm: LLMClient) -> None:
        self.llm    = llm
        self.logger = get_logger(self.__class__.__module__)

    # ── Contract ──────────────────────────────────────────────────────────────

    @abstractmethod
    def run(self, *args: Any, **kwargs: Any) -> Any:
        """Execute the agent's core logic. Return a typed Pydantic model."""
        ...

    # ── Shared LLM helpers ────────────────────────────────────────────────────

    def _call_llm(
        self,
        system: str,
        user: str,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> Optional[str]:
        """
        Build the two-message payload and call the LLM.
        Returns raw string or None on failure.
        """
        messages = [
            {"role": "system", "content": system},
            {"role": "user",   "content": user},
        ]
        return self.llm.complete(messages, max_tokens=max_tokens, temperature=temperature)

    def _call_llm_json(
        self,
        system: str,
        user: str,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Build the two-message payload, call the LLM, and parse JSON.
        Returns parsed dict or None on LLM failure or JSON parse error.
        """
        messages = [
            {"role": "system", "content": system},
            {"role": "user",   "content": user},
        ]
        return self.llm.complete_json(messages, max_tokens=max_tokens, temperature=temperature)

    @property
    def name(self) -> str:
        return self.__class__.__name__
