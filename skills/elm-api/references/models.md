# ELM Models Reference

ELM routes requests to both **University-hosted vLLM models** and **OpenAI-hosted models** through `https://elm.edina.ac.uk/api/v1`.

## Live Model Discovery

Always check the live list enabled for your API key (model IDs are **case-sensitive**):

```bash
curl -sS https://elm.edina.ac.uk/api/v1/models \
  -H "Authorization: Bearer $ELM_API_KEY" | python3 -m json.tool
```

Or inspect a single model:
```bash
curl -sS https://elm.edina.ac.uk/api/v1/models/gpt-4o-mini \
  -H "Authorization: Bearer $ELM_API_KEY"
```

Or via the bundled CLI:
```bash
python3 scripts/elm_cli.py models
```

---

## University-Hosted vLLM Chat Models

Context limits are shared by both the request and generated response.

| Short Alias | Full Model ID | Max Context | Inputs | Reasoning (`reasoning_effort`) | Best For |
| :--- | :--- | ---: | :--- | :--- | :--- |
| `qwen` | `Qwen/Qwen3.5-397B-A17B-FP8` | 262,144 | Text & images | Optional (`none`, `minimal`, `high`) | Default flagship open model; coding, vision, reasoning, structured JSON |
| `mistral` | `mistralai/Mistral-Small-4-119B-2603` | 262,144 | Text & images | Optional (`none`, `minimal`, `high`) | Fast multimodal & general-purpose model with optional high reasoning |
| `llama` | `meta-llama/Llama-3.3-70B-Instruct` | 128,000 | Text | Not available | Reliable general instruction following |
| `eurollm` | `utter-project/EuroLLM-22B-Instruct-2512` | 32,768 | Text | Not available | Lightweight, fast, strong European multilingual coverage |

## Other Locally-Hosted Specialized Models

| Purpose | Model ID | Endpoint | Notes |
| :--- | :--- | :--- | :--- |
| **Embeddings** | `Snowflake/snowflake-arctic-embed-l-v2.0` | `POST /embeddings` | University-hosted embedding model |
| **Content Moderation** | `nvidia/Nemotron-3.5-Content-Safety` | `POST /chat/completions` | Use `/chat/completions` (not `/moderations`); returns `"User Safety: safe"` or `"User Safety: unsafe"` |

## OpenAI-Hosted Models (via ELM Proxy)

Depending on your institutional tier, `GET /models` may also expose OpenAI models (e.g., `gpt-4o-mini`, `o3-mini`, `gpt-6-luna`, `gpt-6.1-sol`, `text-embedding-ada-002`, `dall-e-3`, `whisper-1`, `tts-1`). Check `GET /costs` to monitor GBP spend against your budget.

## Selection Notes

- **Do not pass `reasoning_effort`** to models that do not support it (`llama`, `eurollm`).
- **Codex compatibility:** `minimal` is accepted as an alias for `none` on Qwen 3.5 and Mistral Small 4.
- **Multimodal / vision:** Use `qwen`, `mistral`, or an OpenAI vision-capable model.
