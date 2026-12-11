# ManasXair Audio API

FastAPI service for vocal separation and karaoke backing-track creation using Demucs.

## Run locally
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

## Deploy
The repository includes a Render Blueprint at `/render.yaml`. Connect this GitHub repository to Render and deploy the blueprint. Demucs downloads its model on first use and needs substantial RAM/CPU; use a suitable instance and test with short audio first.

## API
- `GET /health`
- `POST /api/separate` multipart field `file`; returns a ZIP with `vocals.wav` and `no_vocals.wav`.

Only upload recordings you own or are licensed to process. Voice cloning is deliberately not exposed as an active endpoint: it needs a separately selected provider, secure credentials, and documented permission from the voice owner.
