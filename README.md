## Receipt Insights

Backend FastAPI do analizy zdjęć paragonów i zwracania danych w ustrukturyzowanym JSON-ie. Aplikacja korzysta z modeli OpenAI przez LangChain, obsługuje przesyłanie jednego lub wielu zdjęć paragonu i przygotowuje dane pod dalszą analizę zakupów.

## Requirements

- Python `>=3.11`
- `uv`
- Klucz API OpenAI

## Installation

Zainstaluj zależności:

```bash
uv sync
```

## Configuration

Utwórz lokalny plik środowiskowy na podstawie przykładu:

```bash
cp .env.example .env
```

Uzupełnij wymagany klucz OpenAI:

```env
OPENAI_API_KEY='your_openai_api_key'
```

Opcjonalnie skonfiguruj LangSmith do tracingu i ewaluacji działania modeli:

```env
LANGSMITH_API_KEY='your_langsmith_api_key'
LANGSMITH_TRACING=true
LANGSMITH_PROJECT="Receipt JSON Extractor"
LANGSMITH_ENDPOINT=https://eu.api.smith.langchain.com
```

## Run

Uruchom serwer:

```bash
uv run uvicorn app.main:app --reload
```

API będzie dostępne pod adresem:

```text
http://localhost:8000
```

Health check:

```text
GET /
```

## Docker with SplitTrack

The service is included in SplitTrack's Compose stack. Ensure
`receipt-insights/.env` contains `OPENAI_API_KEY`, then start the complete
stack from the SplitTrack directory:

```bash
docker compose up -d --build
```

The API is exposed on `http://localhost:8000` by default and is also available
to the SplitTrack backend at `http://receipt-insights:8000`. Docker will show
the container as `receipt-insights-splittrack-api` and its image as
`receipt-insights:splittrack-api`.

## Analyze Receipt

Endpoint:

```text
POST /receipt/analyze
```

Parametry:

- `files` - jedno lub wiele zdjęć paragonu wysyłanych jako `multipart/form-data`
- `llm_type` - opcjonalny query parameter: `light` albo `heavy`

