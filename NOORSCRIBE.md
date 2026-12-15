# NoorScribe — TurboScribe-style local transcription

Local clone of the **TurboScribe.ai** workflow for the Islam dawah stack.

## What TurboScribe uses (and what we mirrored)

| TurboScribe | NoorScribe |
|---|---|
| OpenAI Whisper on GPU | `faster-whisper` (same model family) |
| Modes: Cheetah / Dolphin / Whale | `tiny` / `small` / `medium` (env-overridable) |
| Upload audio/video + YouTube | File upload + YouTube URL |
| Speaker recognition | Gap-based speaker labels (lightweight) |
| Transcribe to English | Whisper `task=translate` |
| Export TXT / DOCX / SRT / VTT | Same |
| Summary | Built-in extractive summary |

## Run locally

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open http://127.0.0.1:8000

### Optional env

```text
WHISPER_DEVICE=cpu          # or cuda
WHISPER_COMPUTE_TYPE=int8
MODE_CHEETAH=tiny
MODE_DOLPHIN=small
MODE_WHALE=medium           # use large-v3 if you have GPU
YOUTUBE_COOKIES_FILE=...
```

## Notes

- Whale accuracy needs GPU for speed; on CPU `medium` is the practical default.
- True neural diarization (pyannote) can be added later; current speaker labels are heuristic.
- YouTube on cloud hosts may still need cookies / Cobalt (existing `audio_fetch` fallbacks).
