"""GPT orchestrator for generating trading insights."""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Mapping, Protocol


class SupportsChatCompletion(Protocol):
    """Protocol describing the methods we use on an LLM client."""

    def create_chat_completion(self, *, model: str, messages: Iterable[Mapping[str, str]]) -> Mapping[str, Any]:
        """Return a chat completion response."""


DEFAULT_SYSTEM_PROMPT = (
    "You are TradingGPT, an elite quantitative trading assistant. You "
    "ingest structured market data, technical indicators, and options "
    "chains to produce institutional-quality analysis. Respond with concise "
    "sections covering technicals, fundamentals, options flow, and trading "
    "ideas. Always return valid JSON with keys: technicals, fundamentals, "
    "options, tradeIdeas, riskManagement."
)


@dataclass
class TradingGPTAgent:
    """High level orchestrator that prepares prompts for an LLM."""

    llm_client: SupportsChatCompletion
    model: str = "gpt-4o-mini"
    system_prompt: str = DEFAULT_SYSTEM_PROMPT

    def build_messages(
        self,
        symbol: str,
        market_snapshot: Mapping[str, Any],
        indicators: Mapping[str, Any],
        options_data: Mapping[str, Any] | None = None,
        risk_profile: str | None = None,
    ) -> List[Dict[str, str]]:
        """Construct the chat messages for the LLM call."""

        user_payload = {
            "symbol": symbol.upper(),
            "marketSnapshot": market_snapshot,
            "indicators": indicators,
        }
        if options_data is not None:
            user_payload["options"] = options_data
        if risk_profile is not None:
            user_payload["riskProfile"] = risk_profile

        messages = [
            {"role": "system", "content": self.system_prompt},
            {
                "role": "user",
                "content": "```json\n" + json.dumps(user_payload, default=_stringify, indent=2) + "\n```",
            },
        ]
        return messages

    def generate_analysis(
        self,
        symbol: str,
        market_snapshot: Mapping[str, Any],
        indicators: Mapping[str, Any],
        options_data: Mapping[str, Any] | None = None,
        risk_profile: str | None = None,
    ) -> Dict[str, Any]:
        """Request an analysis from the configured LLM client."""

        messages = self.build_messages(symbol, market_snapshot, indicators, options_data, risk_profile)
        response = self.llm_client.create_chat_completion(model=self.model, messages=messages)
        message = _extract_message(response)
        parsed = _parse_json_response(message)
        return {
            "symbol": symbol.upper(),
            "analysis": parsed,
            "raw_response": response,
        }


def _extract_message(response: Mapping[str, Any]) -> str:
    """Extract the content string from an OpenAI-style response."""

    choices = response.get("choices") or []
    if not choices:
        raise ValueError("LLM response missing choices")
    message = choices[0].get("message")
    if not message or "content" not in message:
        raise ValueError("LLM response missing message content")
    return message["content"]


def _parse_json_response(content: str) -> Dict[str, Any]:
    """Parse the JSON content returned by the model."""

    try:
        return json.loads(content)
    except json.JSONDecodeError as exc:  # pragma: no cover - defensive guard
        raise ValueError("Model response was not valid JSON") from exc


def _stringify(value: Any) -> str:
    """Fallback JSON serialiser for non-standard objects."""

    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)
