---
name: elm-api
description: >-
  Set up, configure, and call the University of Edinburgh ELM (Edinburgh Language
  Models) OpenAI-compatible API gateway (https://elm.edina.ac.uk/api/v1). Use when
  configuring ELM API keys, discovering hosted models via GET /models, sending chat
  completions (sync, async, or streaming), toggling reasoning_effort for Qwen or
  Mistral models, handling 429 rate limits, or integrating ELM into Python,
  JavaScript/TypeScript, or curl workflows.
license: MIT
compatibility: >-
  Works with Python 3.9+ (zero external dependencies via urllib fallback; optional
  `openai` SDK), curl, or any OpenAI-compatible client library.
---

# Edinburgh Language Models (ELM) API Skill

Use this skill whenever setting up or integrating the **ELM (Edinburgh Language Models)** gateway (`https://elm.edina.ac.uk/api/v1`), an OpenAI-compatible API hosted by EDINA at the University of Edinburgh.

## 1. Getting & Saving Your ELM API Key

ELM uses standard Bearer token authentication. Never hardcode or commit API keys.

### Obtaining a Key
1. **Eligibility:** University of Edinburgh staff and students with active MyEd/EASE credentials.
2. **Portal:** Log in at [https://elm.edina.ac.uk/elm](https://elm.edina.ac.uk/elm) with your university credentials.
3. **Generate / Rotate:** Open your account/API settings in the ELM portal to generate a key (keys typically look like `elm-...`). If API access is not enabled for your account, contact Information Services via EdHelp / IS Helpline.

### Recommended Ways to Save the Key
Choose the option that fits your environment (ordered from most convenient to most secure):

1. **Project-local `.env` file (best for project repos):**
   Create a `.env` file in your project root and ensure `.env` is in `.gitignore`:
   ```dotenv
   ELM_API_KEY="elm-xxxxxxxx-xxxxxxxxxxxxxxxx"
   ```
   *(Client helpers automatically load `.env` and check `ELM_API_KEY`, then `ELM_API_KEY_STAFF`.)*
2. **Dedicated shell file sourced by `~/.zshrc` / `~/.bashrc` (best for personal machines):**
   ```bash
   echo 'export ELM_API_KEY="elm-xxxxxxxx-xxxxxxxxxxxxxxxx"' > ~/.elm_env
   chmod 600 ~/.elm_env
   echo '[ -f ~/.elm_env ] && source ~/.elm_env' >> ~/.zshrc
   ```
3. **macOS Keychain (no plaintext file on disk):**
   ```bash
   # Save once
   security add-generic-password -a "$USER" -s "elm-api-key" -w "elm-xxxxxxxx-xxxxxxxxxxxxxxxx" -U
   # Load in ~/.zshrc
   export ELM_API_KEY="$(security find-generic-password -a "$USER" -s "elm-api-key" -w 2>/dev/null)"
   ```
4. **Remote clusters / CI / Kubernetes:** Store as a Kubernetes `Secret` or CI secret and inject as `ELM_API_KEY` at runtime. Never bake keys into container images or git history.

If a key is ever accidentally committed or exposed, revoke/regenerate it immediately in the ELM portal.

## 2. Core Endpoints

Base URL: `https://elm.edina.ac.uk/api/v1`

| Method | Path | Purpose |
| :--- | :--- | :--- |
| `GET` | `/health` | Check gateway availability (`200 OK`) |
| `GET` | `/models` | List all models enabled for your API key |
| `POST` | `/chat/completions` | Standard OpenAI-compatible chat completions (sync & streaming) |

For full request/response schemas, streaming, tool calling, and error handling, read [references/api-reference.md](./references/api-reference.md).

## 3. Discovering & Selecting Models

Model availability can change over time and varies by institutional key. **Always verify available models with `GET /models`** when troubleshooting a `404` or unknown model error.

Common ELM-hosted open-weight models:

| Alias | Model ID | Context | `reasoning_effort` |
| :--- | :--- | ---: | :--- |
| `qwen` | `Qwen/Qwen3.5-397B-A17B-FP8` | 262,144 | Supported (`none`, `high`) |
| `mistral` | `mistralai/Mistral-Small-4-119B-2603` | 262,144 | Supported (`none`, `high`) |
| `llama` | `meta-llama/Llama-3.3-70B-Instruct` | 128,000 | No |
| `eurollm` | `utter-project/EuroLLM-22B-Instruct-2512` | 32,768 | No |

See [references/models.md](./references/models.md) for model selection guidance and live discovery commands.

## 4. Quick Usage Patterns

### Python (`openai` SDK)
```python
import os
from openai import OpenAI

client = OpenAI(
    base_url="https://elm.edina.ac.uk/api/v1",
    api_key=os.environ["ELM_API_KEY"],
)

response = client.chat.completions.create(
    model="Qwen/Qwen3.5-397B-A17B-FP8",
    messages=[
        {"role": "system", "content": "You are a concise assistant."},
        {"role": "user", "content": "Summarize the differences between L1 and L2 regularization."},
    ],
    temperature=0.2,
    max_tokens=512,
    extra_body={"reasoning_effort": "none"},  # Optional: "none" or "high" for Qwen/Mistral
)
print(response.choices[0].message.content)
```

### curl
```bash
curl -sS https://elm.edina.ac.uk/api/v1/chat/completions \
  -H "Authorization: Bearer $ELM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "Qwen/Qwen3.5-397B-A17B-FP8",
    "messages": [{"role": "user", "content": "Hello from ELM!"}],
    "temperature": 0.2
  }'
```

### Reusable Client & CLI Scripts

This skill bundles zero-dependency Python helpers (which automatically use the `openai` SDK when installed and fall back to `urllib` otherwise):

- [scripts/elm_client.py](./scripts/elm_client.py) — Drop-in sync & async client (`ELMClient`, `AsyncELMClient`) with `asyncio.Semaphore` concurrency throttling, exponential backoff on `429`/transient errors, `reasoning_effort` support, and `<think>` tag stripping.
- [scripts/elm_cli.py](./scripts/elm_cli.py) — Command-line utility for health checks, listing models, and running quick prompts.

## 5. Checking Usage, Quotas & Governance

- **Account Quota / Budget:** Log into [https://elm.edina.ac.uk/elm](https://elm.edina.ac.uk/elm) and open your account/API settings to view your institutional quota and key status.
- **Per-Request Token Usage:** Every `POST /chat/completions` response includes a `usage` object (`prompt_tokens`, `completion_tokens`, `total_tokens`). For streaming calls, pass `stream_options={"include_usage": True}`.
- **Cumulative Local Tracking:** Both `ELMClient` and `AsyncELMClient` in [scripts/elm_client.py](./scripts/elm_client.py) automatically track `client.last_usage` and `client.total_usage`. Use `--show-usage` in `scripts/elm_cli.py chat` to print token counts to `stderr`.
- **Hosted vs. Commercial Models:** Locally hosted open-weight models (`qwen`, `mistral`, `llama`, `eurollm`) run on University of Edinburgh infrastructure; commercial models (when enabled) draw from institutional enterprise allocations under zero-data-retention agreements.

## 6. ELM-Specific Best Practices

1. **Reasoning models (`Qwen`, `Mistral`)**:
   - Pass `extra_body={"reasoning_effort": "none"}` (OpenAI SDK) or top-level `"reasoning_effort": "none"` (raw HTTP) for fast, low-latency, structured outputs.
   - Use `"high"` when deeper chain-of-thought reasoning is needed.
   - When parsing JSON or structured output, always strip `<think>...</think>` blocks first.
2. **Concurrency & Rate Limits (`429`)**:
   - Bound parallel async calls with an `asyncio.Semaphore` (start with `5`–`10` concurrent requests).
   - Retry `429` and transient `5xx` errors with exponential backoff and random jitter.
3. **Zero-Dependency Portability**:
   - In restricted or HPC environments where `openai` is not installed, use `urllib.request` or import [scripts/elm_client.py](./scripts/elm_client.py) directly.

## 7. Verification Steps

After setting up `ELM_API_KEY`, verify connectivity and model access:

```bash
# 1. Check gateway health (no key required)
python3 scripts/elm_cli.py health

# 2. Verify authentication and list enabled models
python3 scripts/elm_cli.py models

# 3. Run a smoke-test completion and print token usage
python3 scripts/elm_cli.py chat --model qwen --show-usage "Reply with OK only."
```
