# Capo Offset (FastAPI)

A small web app that loads (or accepts pasted) chord sheets and lets you change capo position while automatically transposing chords.

## Features
- Paste mode (recommended): paste chord/lyric text directly.
- URL mode: fetch a page and attempt to parse chord sheet text (best-effort; many sites block scraping).
- Capo detection: attempts to detect "Capo: N" in text.
- Live capo selector in UI: transposes chords instantly.

## Local run
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
