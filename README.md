# Trading Assistant Platform

This project provides a foundation for building a quantitative trading co-pilot. It couples a Yahoo Finance ingestion layer with technical indicator utilities and a GPT-based agent for generating rich trading insights.

## Features

- **Yahoo Finance Client** – robust wrapper with retry/throttling that exposes quotes, historical candles, options chains, and key statistics.
- **Technical Analysis Toolkit** – compute SMA, EMA, RSI, MACD, and assemble indicator dashboards ready for downstream analytics.
- **Trading GPT Agent** – structured prompt builder designed to feed curated market data into an LLM for institutional-grade commentary and trade ideas.
- **Test Coverage** – pytest suite demonstrating the behaviour of each component without requiring network calls.

## Getting Started

### Prerequisites

- Python 3.10+
- [uv](https://docs.astral.sh/uv/), `pip`, or another modern package manager
- Yahoo Finance data is fetched via the `yfinance` package (no API key required). To use the GPT agent you will need access to an OpenAI-compatible API key.

### Installation

```bash
# Create a virtual environment
python -m venv .venv
source .venv/bin/activate

# Install the project and development dependencies
pip install -e .[dev]
```

Alternatively, install from the `pyproject.toml` manually:

```bash
pip install pandas numpy yfinance
pip install pytest pytest-mock
```

### Running Tests

```bash
pytest
```

### Usage

1. **Fetch Market Data**

   ```python
   from src.data.yahoo_client import YahooFinanceClient

   client = YahooFinanceClient()
   quote = client.fetch_equity_quote("AAPL")
   candles = client.fetch_historical_data("AAPL", period="6mo", interval="1d")
   options = client.fetch_options_chain("AAPL")
   stats = client.fetch_key_statistics("AAPL")
   ```

2. **Compute Indicators**

   ```python
   from src.analysis.technical import compile_indicators

   enriched = compile_indicators(candles)
   ```

3. **Generate GPT Insights**

   ```python
   import openai
   from src.agents.trading_gpt import TradingGPTAgent

   openai_client = openai.OpenAI()  # or any client exposing create_chat_completion
   agent = TradingGPTAgent(openai_client)

   market_snapshot = {
       "price": quote.price,
       "changePercent": quote.change_percent,
       "marketCap": quote.market_cap,
       "keyStats": stats,
   }

   analysis = agent.generate_analysis(
       symbol="AAPL",
       market_snapshot=market_snapshot,
       indicators=enriched.tail(1).to_dict(orient="records")[0],
       options_data={
           "expiration": options["expiration"],
           "calls": options["calls"].head(5).to_dict(orient="records"),
           "puts": options["puts"].head(5).to_dict(orient="records"),
       },
       risk_profile="moderate",
   )
   print(analysis["analysis"]["tradeIdeas"])
   ```

### Operational Notes

- **Rate Limits** – the client throttles requests by default; adjust `throttle_interval` if you process large watch lists.
- **LLM Costs** – prompt payloads include structured market data; monitor token usage to control inference costs.
- **Validation** – model outputs are not investment advice. Validate strategies independently before execution.

### Roadmap

- Portfolio management primitives and risk analytics
- Enhanced prompt templates for different trading styles
- Streaming data ingestion and alerting

## License

Distributed under the MIT License.
