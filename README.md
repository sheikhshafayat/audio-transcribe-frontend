# Audio Transcribe

A tiny, local tool to turn an mp4 (or audio) file into text using OpenAI. It has a simple, elegant UI, a Finder file picker, and a minimal Python backend.

> Heads‑up: this is vibe‑coded. It’s a small personal utility, not a product. No guarantees, no support, and not intended for professional or production use. I made it because I had to transcribe a lot of text for something and having an interface for OpenAI whispr made sense. 

## Features
- Drag‑and‑drop or Finder file picker for mp4/audio
- One‑click “Transcribe”, with status and copy to clipboard
- “Clear” button to reset the transcript
- Minimal backend you can inspect in a single file

## What’s Inside
- Backend: `server.py` (Python `http.server`), endpoint `POST /transcribe` (multipart field `audio`).
- OpenAI wrapper: `lib.py` reads `OPENAI_API_KEY` from your environment.
- Frontend: `index.html` (static file) with a lightweight, classy look.
- macOS launcher: `start.command` (double‑click to start the server and open the UI).
- Optional config via `.env`: `OPENAI_API_KEY`, `PORT`, `OPENAI_TRANSCRIBE_MODEL`, `PYTHON_BIN`.

## Quick Start
1. Install Python 3.
2. Install deps:
   - `python3 -m pip install -r requirements.txt`
3. Provide your OpenAI API key:
   - Shell: `export OPENAI_API_KEY=sk-...`
   - Or create a `.env` file next to these files:
     - `OPENAI_API_KEY=sk-...`
4. Launch on macOS:
   - Double‑click `start.command` (or run `bash start.command`).
   - Backend listens on `http://127.0.0.1:8001` and opens `index.html`.

Alternative (manual):
- Run `PORT=8001 python3 server.py`, then open `index.html` in your browser.
- If opened via `file://`, the UI points to `http://localhost:8001/transcribe` by default.

## Model Choice (Optional)
- Default is `whisper-1`.
- To use a different transcription model that exists on your account, set:
  - `OPENAI_TRANSCRIBE_MODEL=your-model-id`
- If you’re integrating elsewhere, you can also pass a `model` argument to `transcribe_file()` in `lib.py`.

## How It Works
1. Pick or drop a file in the UI.
2. The browser uploads it to `/transcribe` as `multipart/form-data`.
3. The server writes to a temp file, calls OpenAI transcription, and returns plain text (or JSON if you send `Accept: application/json`).

## Limitations (please read)
- Not production‑grade: no auth, rate‑limit, streaming UI, retries, or observability.
- Privacy: your audio is sent to OpenAI for transcription. Evaluate if that’s acceptable for your content.
- Large files: uploaded to a temp file and deleted after processing; memory usage kept modest, but not optimized for very large media.
- CORS: wide‑open for localhost convenience. Tighten `cors_headers()` if you deploy elsewhere.

## Troubleshooting
- “Please set the OPENAI_API_KEY environment variable”: export your key in the shell or add it to `.env`.
- “HTTP 4xx/5xx” during transcribe: check your key, model availability, and server logs at `/tmp/transcribe_server.log` (via `start.command`).
- Can’t launch: ensure `python3` is available, or set `PYTHON_BIN` in `.env`.

---

This project is intentionally small, humble, and built for personal use. Feel free to tweak it for your workflow.
