from __future__ import annotations

from typing import Any, Dict

import pytest

from src.agents.trading_gpt import TradingGPTAgent


class DummyClient:
    def __init__(self, response: Dict[str, Any]):
        self.response = response
        self.calls = []

    def create_chat_completion(self, *, model: str, messages):
        self.calls.append({"model": model, "messages": list(messages)})
        return self.response


def test_build_messages_contains_structured_payload():
    client = DummyClient(
        {
            "choices": [
                {
                    "message": {
                        "content": "{\"technicals\": {}, \"fundamentals\": {}, \"options\": {}, \"tradeIdeas\": [], \"riskManagement\": {}}"
                    }
                }
            ]
        }
    )

    agent = TradingGPTAgent(client)
    result = agent.generate_analysis(
        "AAPL",
        market_snapshot={"price": 190.5},
        indicators={"sma_20": 185.2},
        options_data={"calls": []},
        risk_profile="moderate",
    )

    assert result["symbol"] == "AAPL"
    assert "analysis" in result
    call = client.calls[0]
    assert call["model"] == agent.model
    user_message = call["messages"][1]["content"]
    assert "AAPL" in user_message
    assert "riskProfile" in user_message


def test_invalid_response_raises():
    client = DummyClient({"choices": []})
    agent = TradingGPTAgent(client)

    with pytest.raises(ValueError):
        agent.generate_analysis("AAPL", {}, {})
