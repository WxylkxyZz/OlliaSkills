# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

This repo contains two independent Anthropic Agent Skills. Each is a self-contained folder that can be dropped into an agent's `skills/` directory (SKILL.md frontmatter is auto-recognized):

- **`ds-vision-skill/`** — a "vision gateway" that converts images/PDFs/OCR into text or structured JSON for text-only LLMs. The main engine, with a test suite.
- **`gen-image/`** — a minimal image-generation script calling an OpenAI-compatible `/v1/images/generations` API.

There is no shared code between the two; treat them as separate projects.

## Commands

All Python requires `Python 3.9+`. `gen-image` uses only stdlib (`urllib`); `ds-vision` additionally needs `requests`.

```bash
# ds-vision: run the test suite (from ds-vision-skill/)
python -m pytest scripts/tests -q            # full suite
python -m pytest scripts/tests/test_router.py -q   # single file
python -m pytest scripts/tests/test_router.py::test_... -q   # single test

# ds-vision: manual smoke test (skills detect config via .env or env vars)
python scripts/run.py --status               # preflight channel availability
python scripts/run.py <file> --prompt "分析" --json   # auto-routed

# gen-image: generate an image (env vars must be set — see below)
python scripts/gen_image.py "A red apple on a wooden table" [--out DIR] [--prefix NAME] [--n 2]
```

There is no build step or linter configured.

## Configuration model (both skills)

Secrets are never hardcoded — they come from environment variables, or a `.env` file at the skill root (loaded by `load_dotenv`, which does **not** override already-set env vars). `.env` is gitignored.

- **gen-image**: `GEN_IMAGE_BASE_URL`, `GEN_IMAGE_KEY`, `GEN_IMAGE_MODEL` (all required; already set on the current Windows machine). The script must send a browser-like `User-Agent` or Cloudflare returns HTTP 403.
- **ds-vision**: `GLM_API_KEY`, `BAIDU_API_KEY`+`BAIDU_SECRET_KEY` (OCR), `MINERU_TOKEN` (documents), `VISION_CUSTOM_*` (fallback). Model/URL overrides: `GLM_FAST_MODEL`, `GLM_THINKING_MODEL`, `GLM_BASE_URL`. Full table in `ds-vision-skill/references/channels.md`.

## ds-vision architecture (the "big picture")

The core idea: **it is not a vision model — it's a router/failover gateway.** It picks a cloud channel by task, runs a degradation chain until one succeeds, and returns a uniform Envelope for the main model to read.

Data flow: `run.py` (argparse entry) → `router.route()` → builds a `Chain` of channels → each channel's `attempt()` → `Envelope` JSON.

Key pieces to understand when modifying:

- **`router.py`** — decides intent (`auto`/`reason`/`ocr`/`document`) from file extension + prompt keywords, then constructs the appropriate degradation chain. Cross-chain fallbacks (e.g. document→OCR, OCR→VLM) merge `attempts` metadata here.
- **`channels/base.py`** — the contract. `BaseChannel.attempt(path, *, prompt, cfg, cache, no_cache, **kwargs) -> (Envelope, int)`; `Chain` runs channels in order, treats `code==EXIT_OK && result` as success, otherwise records the attempt and moves on. **Do not retry** a channel on 401/403/429 — that's the caller's (Chain's) job.
- **`channels/vlm.py`** — one class backs all three visual channels (`glm`, `glm-thinking`, `custom`); `channel_name` selects model + endpoint. Sends image as base64 data URL to an OpenAI-compatible chat/completions endpoint.
- **`channels/document.py`** — MinerU v4: the `mode`→`model_version` mapping (`MODE_TO_MODEL_VERSION`) drives which pipeline the API runs. `.html`/`.htm` files are **forced** to `MinerU-HTML` regardless of mode. `.md`/`.txt` short-circuit to local read (no cloud).
- **`channels/ocr.py`** — Baidu OCR with cached access token.
- **`envelope.py`** — the uniform output contract + shared exit codes (`EXIT_OK`/`_AUTH`/`_RATE_LIMIT`/`_NETWORK`/`_REJECTED`/`_GENERIC`). The main model reads only `result`; `metadata` is for debugging.
- **`config.py`** — `Config` is an immutable snapshot parsed once at entry and injected explicitly into channels (don't re-read env inside channels).
- **`cache.py`** — request-fingerprint JSON cache (VLM: image SHA+prompt+channel+model; documents: content SHA+mode). `--no-cache` bypasses.

Degradation chains (documented in SKILL.md and channels.md):
- Vision: `glm → glm-thinking → custom`
- Complex vision: `glm-thinking → custom`
- Documents: `mineru vlm → mineru pipeline` (`.html` → `MinerU-HTML`)
- OCR: `baidu-ocr → GLM vision`

## Conventions

- Python source stays readable; Chinese text is passed through as parameters (CLI args, prompts), not hardcoded logic.
- When adding a channel: register it in the degradation chain in `router.py` first, then update `references/channels.md`. Prefer building the chain via `Chain` in `base.py` rather than hand-writing for-loops.
- The `MinerU-HTML` pipeline requirement and the `MODE_TO_MODEL_VERSION` values were verified against MinerU's official docs — do not change them without re-checking.