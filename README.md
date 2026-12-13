# ChessMind Arena

ChessMind Arena is a web chess game where a human plays White against an AI.
The AI policy network ranks legal moves, then a Groq-hosted language model
chooses from the top candidates and provides a brief, player-facing explanation.

## Architecture

1. The FastAPI backend validates the human move.
2. The policy model from
   [`Mridul-Dixit/chessmind-arena-policy-model`](https://huggingface.co/Mridul-Dixit/chessmind-arena-policy-model)
   ranks the legal moves and supplies up to five candidates.
3. Groq (default model `openai/gpt-oss-20b`) selects one of those candidates and
   returns a short explanation. The backend validates the selection before
   committing either move.
4. The frontend displays the move, concise commentary, game status, and move
   history.

The runtime policy implementation lives in `ml/src/chessmind_policy`. Its model
architecture and encodings must remain compatible with the uploaded checkpoint.
The training notebooks are retained under `ml/notebooks`.

## Configuration

Copy `.env.example` to `.env` and set `GROQ_API_KEY`. `HF_TOKEN` is optional for
the public policy model, but can be used to authenticate Hugging Face downloads.
`GROQ_MODEL` and `CHESS_POLICY_MODEL_REPO` can be overridden in `.env`.

## Run locally

In PowerShell, from the repository root. The command keeps any existing `.env`
file intact; add your `GROQ_API_KEY` to it:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
Set-Location backend
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

In a second terminal:

```powershell
Set-Location frontend
npm ci
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). Set
`NEXT_PUBLIC_API_URL` in `frontend/.env.local` if the backend is not at
`http://127.0.0.1:8000`.

## Tests

```powershell
Set-Location backend
python -m pytest
```

The backend tests use fake policy and move-selection components and do not call
Hugging Face or Groq. For frontend checks, run `npm run lint` and `npm run build`
from `frontend`.
