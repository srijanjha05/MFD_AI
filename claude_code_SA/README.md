# MFD Competitive Sentiment Analysis

Monitors and compares online sentiment for Compoundexpress
and 4 competitors: JezzMoney, AssetPlus, AdvisorKhoj, Investwell.

This is a standalone build, independent of the main project and of the
Codex sentiment-analysis attempt (`CODEX_SA/`). It runs on its own ports
and its own Supabase tables.

## Entities Monitored
- Compoundexpress (primary)
- JezzMoney
- AssetPlus
- AdvisorKhoj
- Investwell

## Setup

### 1. `.env`
Already populated with values copied from `CODEX_SA/.env`:
- `SUPABASE_URL`, `SUPABASE_KEY`, `GEMINI_API_KEY`
- `SERPER_API_KEY` (serper.dev — 2,500 free/month)
- `NEWSAPI_KEY` (newsapi.org — 100 free req/day)

### 2. Run schema in Supabase SQL Editor
Paste the contents of `backend/db/schema.sql` into the Supabase SQL editor
and run it. This creates `sc_raw_mentions`, `sc_sentiment_records`,
`sc_weekly_summaries`, `sc_collection_runs` (separate from the Codex
version's `sa_*` tables). The anon key used here cannot run DDL, so this
step must be done manually.

### 3. Start backend (port 8002)
```
cd backend
python3 -m venv ../venv      # already created
../venv/bin/pip install -r requirements.txt
../venv/bin/uvicorn main:app --reload --port 8002
```

### 4. Start frontend (port 3002)
```
cd frontend
npm install
npm run dev
```

### 5. First collection
```
curl -X POST http://localhost:8002/api/jobs/run/collect
```
Or click "Collect Now" in the dashboard at http://localhost:3002.

## Notes
- Never modifies any files in the main project or in `CODEX_SA/`.
- Uses `sc_*` tables in Supabase (separate from `sa_*` Codex tables).
- Runs on ports 8002/3002, no conflict with main project (8000/3000) or
  the Codex version (8001/3001).
- Gemini model used is `gemini-2.0-flash` (the `-exp` variant from early
  drafts is retired; this is the current stable equivalent).
