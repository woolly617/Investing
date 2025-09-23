# Investing - Live Stock Analysis API

This project provides a FastAPI-based service that serves live stock market data and insights using the Yahoo Finance API via the [`yfinance`](https://github.com/ranaroussi/yfinance) package.

## Features

- Health check endpoint for monitoring deployments.
- Live quote endpoint that returns last price, day range, market cap, and more.
- Historical pricing endpoint with configurable period and interval.
- Chart endpoint returning OHLCV candles enriched with SMA, EMA, and RSI data for live charting experiences.
- Options chain endpoint with activity highlights, supporting expiration filtering.
- Analyst price target endpoint that surfaces consensus high, low, mean, and median forecasts.
- Trading ideas endpoint that surfaces entry/exit signals, RSI guidance, and trend detection.
- Insight endpoint with moving averages, annualized volatility, and average volume computed from recent data.
- Ready for deployment using Uvicorn or Docker.

## Getting Started

### 1. Create and activate a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows use `.venv\\Scripts\\activate`
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the API locally

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://127.0.0.1:8000`. Visit `http://127.0.0.1:8000/docs` for interactive documentation.

### 4. Run the test suite

```bash
pytest
```

## Deployment

### Docker

A Dockerfile is provided for containerized deployments.

```bash
docker build -t investing-api .
docker run -p 8000:8000 investing-api
```

### Manual (production)

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

## Environment Variables

No API keys are required for Yahoo Finance. Network access is required for live data.

## API Overview

| Endpoint | Description |
| --- | --- |
| `GET /health` | Service health check. |
| `GET /stock/{symbol}` | Live quote summary including last price, day range, and market cap. |
| `GET /stock/{symbol}/history` | Historical OHLCV data with configurable period and interval. |
| `GET /stock/{symbol}/insights` | Moving averages, volatility, and average volume insights. |
| `GET /stock/{symbol}/chart` | Live chart data enriched with SMA, EMA, and RSI series. |
| `GET /stock/{symbol}/options` | Options chain for the nearest or requested expiration with highlights. |
| `GET /stock/{symbol}/analyst-price-targets` | Analyst price target consensus metrics. |
| `GET /stock/{symbol}/ideas` | Trading ideas including entry/exit signals, RSI message, and trend. |

## License

MIT
