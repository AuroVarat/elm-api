---
name: elm-api
description: >-
  Set up, configure, and call the University of Edinburgh ELM (Edinburgh Language
  Models) OpenAI-compatible Proxy API (https://elm.edina.ac.uk/api/v1). Supports
  subcommands: /elm-api usage, /elm-api models, /elm-api doctor, /elm-api setup <tool>,
  /elm-api search <query>, /elm-api chat <prompt>, /elm-api embed <text>, and
  /elm-api help. Use when obtaining or saving an ELM API key, checking GBP spend/quotas
  via GET /costs, running LinkUp web search via POST /search, discovering hosted models,
  sending chat/responses/decisions/embeddings/audio/image requests, configuring Codex,
  Noteable, VS Code, IntelliJ/PyCharm, OpenCode, Pi, or OpenAI SDKs to use ELM,
  toggling reasoning_effort (none/minimal/high), or handling 429 rate limits.
argument-hint: "[usage|models|doctor|setup <tool>|search <query>|chat <prompt>|embed <text>|help]"
license: MIT
compatibility: >-
  Works with Python 3.9+ (zero external dependencies via urllib fallback; optional
  `openai` SDK), curl, or any OpenAI-compatible client library or coding agent.
---

# Edinburgh Language Models (ELM) API Skill

Use this skill whenever setting up, querying, or integrating the **ELM (Edinburgh Language Models)** Proxy API (`https://elm.edina.ac.uk/api/v1`), hosted by EDINA at the University of Edinburgh.

- **Base URL:** `https://elm.edina.ac.uk/api/v1`
- **Swagger UI:** `https://elm.edina.ac.uk/swagger-ui/index.html`
- **Official Docs:** `https://elm.edina.ac.uk/elm/help/proxy-api`

## Command Router (`/elm-api <subcommand>`)

When invoked with a subcommand (e.g. `/elm-api usage` or `/elm-api setup codex`), execute the matching action directly rather than dumping general docs:

| Subcommand | Action to Execute |
| :--- | :--- |
| `usage` \| `costs` | Run `python3 scripts/elm_cli.py usage` and report GBP spend, budget limit, remaining balance, and `asOf` sync timestamp. |
| `models` | Run `python3 scripts/elm_cli.py models` and present enabled models grouped by University-hosted vs. OpenAI-hosted. |
| `doctor` | Run `python3 scripts/elm_cli.py doctor` to verify API key detection, `/costs`, and `/models`; if a check fails, guide the fix. |
| `setup key` | Guide obtaining a key at `https://elm.edina.ac.uk/elm` and saving it safely (`.env`, `chmod 600 ~/.elm_env`, macOS Keychain, or K8s/CI). |
| `setup <tool>` | Read [references/tools-and-ides.md](./references/tools-and-ides.md) and configure `<tool>` (`codex`, `chatgpt-desktop`, `vscode`, `intellij`, `pycharm`, `noteable`, `opencode`, `pi`, or `openai`). |
| `search <query>` | Run `python3 scripts/elm_cli.py search "<query>"` (add `--depth deep` if user asks for deep search) and return the sourced answer + links. |
| `chat <prompt>` | Run `python3 scripts/elm_cli.py chat --show-usage "<prompt>"` (pass `--model`, `--reasoning`, or `--json` if requested). |
| `embed <text>` | Run `python3 scripts/elm_cli.py embed "<text>"` (default `Snowflake/snowflake-arctic-embed-l-v2.0`). |
| `help` *(or no args)* | Display this subcommand table and ask which action the user wants to run. |

*(Resolve `scripts/elm_cli.py` relative to this skill's directory.)*

## 1. Getting & Saving Your ELM API Key

ELM uses Bearer token authentication (`Authorization: Bearer elm-xxxxxxxx-xxxxxxxxxxxxxxxx`). Never hardcode or commit API keys.

### Obtaining a Key
1. **Eligibility:** University of Edinburgh staff and students with active MyEd/EASE credentials.
2. **Portal:** Log in at [https://elm.edina.ac.uk/elm](https://elm.edina.ac.uk/elm) and open your account/API settings to generate or rotate a key.
3. If API access is not enabled on your account, contact Information Services via EdHelp / IS Helpline.

### Recommended Ways to Save the Key
1. **Project-local `.env` file (best for project repos — ensure `.env` is in `.gitignore`):**
   ```dotenv
   ELM_API_KEY="elm-xxxxxxxx-xxxxxxxxxxxxxxxx"
   # Optional drop-in OpenAI SDK / LangChain / LiteLLM compatibility:
   OPENAI_BASE_URL="https://elm.edina.ac.uk/api/v1"
   OPENAI_API_KEY="elm-xxxxxxxx-xxxxxxxxxxxxxxxx"
   ```
2. **Dedicated shell file sourced by `~/.zshrc` / `~/.bashrc` (personal machines):**
   ```bash
   echo 'export ELM_API_KEY="elm-xxxxxxxx-xxxxxxxxxxxxxxxx"' > ~/.elm_env
   chmod 600 ~/.elm_env
   echo '[ -f ~/.elm_env ] && source ~/.elm_env' >> ~/.zshrc
   ```
3. **macOS Keychain (no plaintext file on disk):**
   ```bash
   security add-generic-password -a "$USER" -s "elm-api-key" -w "elm-xxxxxxxx-xxxxxxxxxxxxxxxx" -U
   # In ~/.zshrc:
   export ELM_API_KEY="$(security find-generic-password -a "$USER" -s "elm-api-key" -w 2>/dev/null)"
   ```
4. **Kubernetes / EIDF / CI:** Inject as a Kubernetes `Secret` or CI secret at runtime. Rotate immediately in the ELM portal if ever exposed.

## 2. Core Endpoints

| Method | Path | Purpose |
| :--- | :--- | :--- |
| `GET` | `/costs` | **Check API key GBP spend, budget limit, and `asOf` sync timestamp** |
| `GET` | `/models` & `/models/{id}` | List enabled OpenAI and University-hosted vLLM models |
| `POST` | `/chat/completions` | Chat completions (streaming supported; OpenAI + local vLLM) |
| `POST` | `/responses` | OpenAI Responses API (preferred for OpenAI models & Codex `wire_api = "responses"`) |
| `POST` | `/decisions` | Typed Decisions API (~10x faster than `/responses`) |
| `POST` | `/embeddings` | Vector embeddings (OpenAI + local `Snowflake/snowflake-arctic-embed-l-v2.0`) |
| `POST` | `/search` | **ELM LinkUp web search** (`standard` £0.00435 / `deep` £0.0435, no LinkUp key needed) |
| `POST` | `/moderations`, `/images/generations`, `/audio/*`, `/files`, `/conversations`, `/evals`, `/fine_tuning/*` | Full OpenAI-compatible proxy endpoints |

Read [references/api-reference.md](./references/api-reference.md) for the complete endpoint table, payloads, LinkUp search options, and error codes (including the `413` 10 MiB body limit).

## 3. Configuring Codex, Noteable, IDEs & Other Tools

For complete step-by-step configs for **Codex CLI**, **ChatGPT Desktop**, **VS Code Codex Extension**, **IntelliJ/PyCharm**, **Jupyter/Noteable**, **OpenCode (V2 & V1)**, **Pi**, and drop-in OpenAI SDKs, read [references/tools-and-ides.md](./references/tools-and-ides.md).

Quick Codex CLI config (`~/.codex/config.toml`):
```toml
model_provider = "elm"
model = "Qwen/Qwen3.5-397B-A17B-FP8"

[model_providers.elm]
name = "ELM"
base_url = "https://elm.edina.ac.uk/api/v1"
env_key = "ELM_API_KEY"
wire_api = "responses"
requires_openai_auth = false
```
Then run `codex logout` and export `ELM_API_KEY`.

## 4. University-Hosted Models

Model IDs are **case-sensitive**. Verify live availability with `GET /models`.

| Alias | Model ID | Max Context | Inputs | `reasoning_effort` |
| :--- | :--- | ---: | :--- | :--- |
| `qwen` | `Qwen/Qwen3.5-397B-A17B-FP8` | 262,144 | Text & images | `none`, `minimal`, `high` |
| `mistral` | `mistralai/Mistral-Small-4-119B-2603` | 262,144 | Text & images | `none`, `minimal`, `high` |
| `llama` | `meta-llama/Llama-3.3-70B-Instruct` | 128,000 | Text | Not available |
| `eurollm` | `utter-project/EuroLLM-22B-Instruct-2512` | 32,768 | Text | Not available |

See [references/models.md](./references/models.md) for embeddings (`Snowflake/snowflake-arctic-embed-l-v2.0`), content safety (`nvidia/Nemotron-3.5-Content-Safety`), and OpenAI-hosted models.

## 5. Checking Usage & Spend

- **API Key GBP Spend & Budget Limit (programmatic):**
  ```bash
  curl -sS https://elm.edina.ac.uk/api/v1/costs -H "Authorization: Bearer $ELM_API_KEY"
  # Or via bundled CLI:
  python3 scripts/elm_cli.py costs
  ```
- **Per-Request Token Usage:** Returned in `usage` (`prompt_tokens`, `completion_tokens`, `total_tokens`). For streaming, ELM **automatically injects `stream_options`** so usage appears in the final chunk.
- **Session Tracking:** [scripts/elm_client.py](./scripts/elm_client.py) tracks `client.last_usage` and cumulative `client.total_usage`; pass `--show-usage` to `scripts/elm_cli.py chat`.

## 6. Bundled Reusable Scripts

- [scripts/elm_client.py](./scripts/elm_client.py) — Drop-in sync & async client (`ELMClient`, `AsyncELMClient`) with `openai` SDK + zero-dependency `urllib` fallback, `costs()`, `search()`, `embeddings()`, `chat()`, `chat_json()`, semaphore concurrency limiting, `429`/5xx backoff, and `<think>` stripping.
- [scripts/elm_cli.py](./scripts/elm_cli.py) — Zero-dependency CLI (`health`, `costs`, `models`, `chat`, `search`, `embed`).

## 7. ELM-Specific Best Practices

1. **Reasoning models (`qwen`, `mistral`)**: Pass `extra_body={"reasoning_effort": "none"}` (or `"minimal"`) for fast structured outputs, or `"high"` for deep reasoning. Always strip `<think>...</think>` blocks before parsing JSON.
2. **Nemotron moderation**: Call `POST /chat/completions` (not `/moderations`) with `nvidia/Nemotron-3.5-Content-Safety`.
3. **Concurrency & Rate Limits (`429`)**: Bound async calls with `asyncio.Semaphore` and retry `429` (respecting `Retry-After`) with exponential backoff + jitter.

## 8. Verification Steps

```bash
# 1. Check API key spend & budget limit
python3 scripts/elm_cli.py costs

# 2. List enabled models
python3 scripts/elm_cli.py models

# 3. Smoke-test chat completion with token usage
python3 scripts/elm_cli.py chat --model qwen --show-usage "Reply with OK only."

# 4. Optional: test ELM LinkUp web search
python3 scripts/elm_cli.py search "University of Edinburgh ELM"
```
