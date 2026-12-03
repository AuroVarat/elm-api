# ELM API Reference

Complete reference for the University of Edinburgh **ELM (Edinburgh Language Models)** OpenAI-compatible API gateway.

## Base URL & Headers

- **Base URL:** `https://elm.edina.ac.uk/api/v1`
- **Authentication:** Bearer token in the `Authorization` header:
  ```http
  Authorization: Bearer elm-xxxxxxxx-xxxxxxxxxxxxxxxx
  Content-Type: application/json
  ```
- **Environment variables:**
  - `ELM_API_KEY` (primary)
  - `ELM_API_KEY_STAFF` (fallback for staff accounts)
  - `ELM_BASE_URL` (optional override; defaults to `https://elm.edina.ac.uk/api/v1`)

---

## Endpoints

### 1. Health Check — `GET /health`

Verifies that the ELM gateway is reachable and healthy.

```bash
curl -i https://elm.edina.ac.uk/api/v1/health
```

- **Success:** `200 OK`

---

### 2. List Models — `GET /models`

Returns all models currently enabled for your API key in standard OpenAI format.

```bash
curl -sS https://elm.edina.ac.uk/api/v1/models \
  -H "Authorization: Bearer $ELM_API_KEY"
```

**Response shape:**
```json
{
  "object": "list",
  "data": [
    {
      "id": "Qwen/Qwen3.5-397B-A17B-FP8",
      "object": "model",
      "created": 1700000000,
      "owned_by": "elm"
    }
  ]
}
```

---

### 3. Chat Completions — `POST /chat/completions`

Creates a model response for a list of chat messages.

#### Request Body Fields

| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `model` | `string` | Yes | Exact model ID from `GET /models` |
| `messages` | `array` | Yes | List of `{ "role": "system" \| "user" \| "assistant", "content": "..." }` objects |
| `temperature` | `number` | No | Sampling temperature (`0.0` to `2.0`). Lower = more deterministic |
| `top_p` | `number` | No | Nucleus sampling probability mass (`0.0` to `1.0`) |
| `max_tokens` | `integer` | No | Maximum tokens to generate in the completion |
| `stream` | `boolean` | No | If `true`, streams Server-Sent Events (`data: {...}\n\n`, ending with `data: [DONE]`) |
| `stop` | `string \| array` | No | Stop sequence(s) where generation halts |
| `seed` | `integer` | No | Best-effort deterministic sampling seed (model-dependent) |
| `response_format` | `object` | No | Structured output hint, e.g., `{"type": "json_object"}` (model-dependent) |
| `tools` | `array` | No | OpenAI-format tool/function definitions (model-dependent) |
| `tool_choice` | `string \| object` | No | `"auto"`, `"none"`, or specific tool object |
| `reasoning_effort` | `string` | No | ELM/vLLM extension for reasoning models (`"none"` or `"high"`). In the OpenAI Python SDK, pass via `extra_body={"reasoning_effort": "none"}`. |

#### Standard Response Shape

```json
{
  "id": "chatcmpl-...",
  "object": "chat.completion",
  "created": 1700000000,
  "model": "Qwen/Qwen3.5-397B-A17B-FP8",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "Response text here."
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 24,
    "completion_tokens": 12,
    "total_tokens": 36
  }
}
```

---

## Reasoning & `<think>` Tag Handling

Reasoning-capable models (such as Qwen 3.5 and Mistral Small 4) may emit `<think>...</think>` reasoning traces in `message.content` when reasoning is enabled.

- **Disable reasoning** for fast responses or strict JSON output:
  ```python
  extra_body={"reasoning_effort": "none"}
  ```
- **Enable deep reasoning** for complex math, coding, or analysis:
  ```python
  extra_body={"reasoning_effort": "high"}
  ```
- **Sanitizing output before JSON parsing**:
  ```python
  import re

  def strip_think_tags(text: str) -> str:
      return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
  ```

---

## Streaming Example (Python)

```python
import os
from openai import OpenAI

client = OpenAI(
    base_url="https://elm.edina.ac.uk/api/v1",
    api_key=os.environ["ELM_API_KEY"],
)

stream = client.chat.completions.create(
    model="Qwen/Qwen3.5-397B-A17B-FP8",
    messages=[{"role": "user", "content": "Write a haiku about Edinburgh."}],
    stream=True,
)

for chunk in stream:
    delta = chunk.choices[0].delta.content
    if delta:
        print(delta, end="", flush=True)
print()
```

---

## JavaScript / TypeScript Example (`openai` npm package)

```ts
import OpenAI from "openai";

const client = new OpenAI({
  baseURL: "https://elm.edina.ac.uk/api/v1",
  apiKey: process.env.ELM_API_KEY,
});

const completion = await client.chat.completions.create({
  model: "Qwen/Qwen3.5-397B-A17B-FP8",
  messages: [{ role: "user", content: "Hello from TypeScript!" }],
  temperature: 0.2,
});

console.log(completion.choices[0].message.content);
```

---

## Error Codes & Retry Strategy

| HTTP Status | Meaning | Recommended Handling |
| :--- | :--- | :--- |
| `400 Bad Request` | Invalid payload, unsupported parameter, or context length exceeded | Fix request payload; check `max_tokens` + prompt length against model context window |
| `401 Unauthorized` | Missing, expired, or invalid `ELM_API_KEY` | Verify `ELM_API_KEY` is exported and has no extra quotes/whitespace |
| `403 Forbidden` | Key lacks permission for the requested model or endpoint | Run `GET /models` to check permitted models |
| `404 Not Found` | Unknown model ID or wrong base URL | Ensure base URL ends with `/api/v1` and verify model ID via `GET /models` |
| `429 Too Many Requests` | Rate limit or concurrency quota hit | Retry with exponential backoff + jitter; reduce `max_concurrency` |
| `500` / `502` / `503` / `504` | Transient gateway or backend worker error | Retry with exponential backoff + jitter |

### Recommended Backoff Formula
```python
delay = base_delay * (2 ** attempt) + random.uniform(0, 0.5)
```
Use `max_retries = 5`, `base_delay = 1.5`, and an `asyncio.Semaphore(max_concurrency)` (default `8`) for batch workloads.

---

## Tracking Token Usage & Quotas

### 1. Portal Quota & Key Management
- Log in to [https://elm.edina.ac.uk/elm](https://elm.edina.ac.uk/elm) with your University of Edinburgh MyEd/EASE credentials to create, inspect, or rotate API keys and review your account quota/budget.
- If you hit quota limits or need higher research allocations, submit a request via EdHelp / Information Services Helpline.

### 2. Per-Request Token Accounting
Every non-streaming `POST /chat/completions` response includes a `usage` object:

```json
"usage": {
  "prompt_tokens": 24,
  "completion_tokens": 12,
  "total_tokens": 36
}
```

For streaming requests, include `stream_options` so the final SSE chunk reports token counts:

```python
stream = client.chat.completions.create(
    model="Qwen/Qwen3.5-397B-A17B-FP8",
    messages=[{"role": "user", "content": "Hello"}],
    stream=True,
    stream_options={"include_usage": True},
)
for chunk in stream:
    if chunk.usage:
        print("Usage:", chunk.usage)
```

### 3. Local Cumulative Tracking
Using `scripts/elm_client.py`, every call updates `client.last_usage` and accumulates into `client.total_usage`:

```python
from elm_client import ELMClient

client = ELMClient()
reply = client.chat([{"role": "user", "content": "Hello"}], model="qwen")
print("Last call:", client.last_usage)
print("Session total:", client.total_usage)
```

---

## Key Storage Best Practices

| Environment | Recommended Method | Notes |
| :--- | :--- | :--- |
| **Project repo** | `.env` file (listed in `.gitignore`) | Commit a `.env.example` with placeholder `ELM_API_KEY=your-key-here` |
| **Personal macOS / Linux** | `~/.elm_env` (`chmod 600`) sourced from `~/.zshrc` / `~/.bashrc` | Keeps secrets out of your main shell rc file |
| **High-security macOS** | macOS Keychain (`security add-generic-password` / `find-generic-password`) | Avoids storing the key in plaintext on disk |
| **Kubernetes / EIDF / CI** | K8s `Secret` or CI secret injected as `ELM_API_KEY` | Never hardcode in YAML manifests, notebooks, or container images |
