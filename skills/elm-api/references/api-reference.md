# ELM Proxy API Reference

Complete reference for the University of Edinburgh **ELM (Edinburgh Language Models)** Proxy API gateway.

- **Base URL:** `https://elm.edina.ac.uk/api/v1`
- **Interactive Swagger UI:** `https://elm.edina.ac.uk/swagger-ui/index.html`
- **Official Proxy Docs:** `https://elm.edina.ac.uk/elm/help/proxy-api`
- **Authentication:** `Authorization: Bearer <ELM_API_KEY>` (format `elm-xxxxxxxx-xxxxxxxxxxxxxxxx`)

---

## Complete Supported Endpoints Table

*Local Models* = endpoint can route to institution-hosted vLLM models as well as OpenAI models.

| Endpoint | Methods | Streaming | Multipart | Local Models |
| :--- | :--- | :---: | :---: | :---: |
| `/chat/completions` | `POST` | ✓ | | ✓ |
| `/completions` | `POST` | ✓ | | |
| `/responses` | `POST` | ✓ | | |
| `/decisions` | `POST` | | | |
| `/embeddings` | `POST` | | | ✓ |
| `/moderations` | `POST` | | | ✓ |
| `/models` | `GET` | | | |
| `/models/{model_id}` | `GET` | | | |
| `/images/generations` | `POST` | | | |
| `/audio/transcriptions` | `POST` | | ✓ | |
| `/audio/translations` | `POST` | | ✓ | |
| `/audio/speech` | `POST` | | | |
| `/files` | `GET, POST` | | | |
| `/files/{file_id}` | `GET, DELETE` | | | |
| `/conversations` | `POST` | | | |
| `/conversations/{conversation_id}` | `GET, POST, DELETE` | | | |
| `/conversations/{conversation_id}/items` | `GET, POST` | | | |
| `/conversations/{conversation_id}/items/{item_id}` | `GET, DELETE` | | | |
| `/evals` & `/evals/{eval_id}` | `GET, POST` | | | |
| `/evals/{eval_id}/runs` & `/runs/{run_id}` | `GET, POST` | | | |
| `/evals/{eval_id}/runs/{run_id}/cancel` | `POST` | | | |
| `/evals/{eval_id}/runs/{run_id}/output_items[/{output_item_id}]` | `GET` | | | |
| `/fine_tuning/jobs[/{job_id}[/events\|/checkpoints]]` | `GET, POST` | | | |
| `/fine_tuning/jobs/{job_id}/cancel\|/pause\|/resume` | `POST` | | | |
| `/fine_tuning/checkpoints/{checkpoint_id}/permissions[/{permission_id}]` | `GET, POST, DELETE` | | | |
| `/fine_tuning/alpha/graders/run\|/validate` | `POST` | | | |
| `/search` *(ELM-specific: LinkUp web search)* | `POST` | | | |
| `/costs` *(ELM-specific: GBP spend & limit)* | `GET` | | | |

---

## Key Endpoint Examples

### 1. Check API Key Spend & Limit — `GET /costs`

Returns your API key's current GBP spend and configured budget limit (`asOf` shows when usage was last synced).

```bash
curl -sS https://elm.edina.ac.uk/api/v1/costs \
  -H "Authorization: Bearer $ELM_API_KEY"
```

```json
{
  "usage": 1.23456,
  "limit": 50.00000,
  "currency": "GBP",
  "asOf": "2024-03-27T10:30:00Z"
}
```

### 2. Web Search (LinkUp) — `POST /search`

Proxies directly to LinkUp (`https://api.linkup.so/v1/search`) using ELM's credentials — no LinkUp API key or `model` parameter required.

| Field | Description |
| :--- | :--- |
| `q` | Search query or question string |
| `depth` | `"standard"` (£0.00435/request) or `"deep"` (£0.0435/request) |
| `outputType` | `"sourcedAnswer"` (returns `answer` + `sources` with `name`, `url`, `snippet`) |
| `maxResults` | Optional integer limit (e.g. `5`) |

```bash
curl -sS https://elm.edina.ac.uk/api/v1/search \
  -H "Authorization: Bearer $ELM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "q": "What are the latest developments in offshore wind energy in Scotland?",
    "depth": "standard",
    "outputType": "sourcedAnswer",
    "maxResults": 5
  }'
```

*Billing:* Charged per successful (`2xx`) request against your ELM key/subscription budget; non-`2xx` responses are not charged.

### 3. Chat Completions — `POST /chat/completions`

Primary endpoint for both OpenAI-hosted and locally-hosted vLLM models.

```bash
curl -sS https://elm.edina.ac.uk/api/v1/chat/completions \
  -H "Authorization: Bearer $ELM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "Qwen/Qwen3.5-397B-A17B-FP8",
    "messages": [
      {"role": "system", "content": "You are a helpful assistant."},
      {"role": "user", "content": "Hello!"}
    ],
    "reasoning_effort": "none"
  }'
```

*Streaming note:* The ELM proxy **automatically injects `stream_options`** so token usage is included in the final streaming chunk.

### 4. Responses API — `POST /responses`

Preferred for OpenAI models and Codex (`wire_api = "responses"`). Supports text/image inputs and Conversations containers (`/conversations`).

```bash
curl -sS https://elm.edina.ac.uk/api/v1/responses \
  -H "Authorization: Bearer $ELM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4o-mini",
    "input": "Tell me a three sentence bedtime story about a unicorn."
  }'
```

### 5. Decisions API — `POST /decisions`

Evaluates text, images, and JSON to return typed answers (~10x faster than `/responses`).

```bash
curl -sS https://elm.edina.ac.uk/api/v1/decisions \
  -H "Authorization: Bearer $ELM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-6-luna",
    "input": "I was charged twice for my order.",
    "questions": [{
      "type": "choice",
      "name": "department",
      "instructions": "Which department should handle this complaint?",
      "choices": [
        {"value": "billing", "description": "Payments, invoices, and refunds."},
        {"value": "technical", "description": "Problems using the product."},
        {"value": "other", "description": "Other requests."}
      ]
    }]
  }'
```

### 6. Embeddings — `POST /embeddings`

Works with both OpenAI (`text-embedding-ada-002`, etc.) and locally-hosted models (`Snowflake/snowflake-arctic-embed-l-v2.0`).

```bash
curl -sS https://elm.edina.ac.uk/api/v1/embeddings \
  -H "Authorization: Bearer $ELM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "Snowflake/snowflake-arctic-embed-l-v2.0",
    "input": "The food was delicious."
  }'
```

### 7. Moderations & Content Safety

- **OpenAI models:** `POST /moderations` with `{"input": "..."}`.
- **Locally-hosted Nemotron (`nvidia/Nemotron-3.5-Content-Safety`):** Call `POST /chat/completions` (not `/moderations`) — returns `"User Safety: safe"` or `"User Safety: unsafe"` plus violated policy categories.

### 8. Images, Audio & Files

- **Images:** `POST /images/generations` (`model: "dall-e-3"`, `prompt`, `n`, `size`)
- **Audio transcription/translation:** `POST /audio/transcriptions` or `/audio/translations` (`multipart/form-data`, `file=@audio.mp3`, `model="whisper-1"`)
- **Text-to-speech:** `POST /audio/speech` (`model: "tts-1"`, `input`, `voice: "alloy"`)
- **Files:** `GET/POST /files`, `GET/DELETE /files/{file_id}`

---

## Reasoning with Locally-Hosted Models

`Qwen/Qwen3.5-397B-A17B-FP8` and `mistralai/Mistral-Small-4-119B-2603` accept `reasoning_effort`:
- `"high"` — enables chain-of-thought reasoning
- `"none"` or `"minimal"` — disables reasoning (`minimal` is an alias for `none` to support clients like Codex)

In the OpenAI Python SDK, pass via `extra_body={"reasoning_effort": "none"}`. When reasoning is enabled, strip `<think>...</think>` blocks before parsing JSON.

---

## Error Codes, Limits & Retry Strategy

| HTTP Status | Meaning | Recommended Handling |
| :--- | :--- | :--- |
| `400` | Invalid parameters or malformed request | Fix payload; verify context length |
| `401` | Invalid or missing API key | Verify `ELM_API_KEY` |
| `404` | Model or resource not found | Check exact case-sensitive ID via `GET /models` |
| `413` | Request body exceeds **10 MiB** limit | Reduce payload/image size or chunk input |
| `429` | User/subscription quota or rate limit exceeded (includes `Retry-After` header) | Check `GET /costs`; retry with exponential backoff + jitter |
| `500` | Unexpected server error | Retry transient errors with exponential backoff |

---

## Key Storage Best Practices

| Environment | Recommended Method | Notes |
| :--- | :--- | :--- |
| **Project repo** | `.env` file (listed in `.gitignore`) | Commit `.env.example` with placeholder |
| **Personal macOS / Linux** | `~/.elm_env` (`chmod 600`) sourced from `~/.zshrc` / `~/.bashrc` | Keeps secrets out of your main shell rc file |
| **High-security macOS** | macOS Keychain (`security add-generic-password` / `find-generic-password`) | No plaintext key on disk |
| **Kubernetes / EIDF / CI** | K8s `Secret` or CI secret injected as `ELM_API_KEY` | Never hardcode in manifests or images |
