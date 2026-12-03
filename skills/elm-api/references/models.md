# ELM Models Reference

ELM hosts open-weight models on University of Edinburgh infrastructure and may also expose institutional commercial models depending on your account tier.

## Live Model Discovery

Because the model catalog updates over time, always check the live list for your key:

```bash
curl -sS https://elm.edina.ac.uk/api/v1/models \
  -H "Authorization: Bearer $ELM_API_KEY" | python3 -m json.tool
```

Or via the bundled CLI:

```bash
python3 scripts/elm_cli.py models
```

---

## Known ELM-Hosted Open-Weight Models

| Short Alias | Full Model ID | Max Context | Reasoning Effort | Best For |
| :--- | :--- | ---: | :--- | :--- |
| `qwen` | `Qwen/Qwen3.5-397B-A17B-FP8` | 262,144 | `none` / `high` | Default flagship open model; strong reasoning, coding, and structured JSON output |
| `mistral` | `mistralai/Mistral-Small-4-119B-2603` | 262,144 | `none` / `high` | Fast, capable general-purpose model with optional high-effort reasoning |
| `llama` | `meta-llama/Llama-3.3-70B-Instruct` | 128,000 | Not supported | Reliable general instruction following without reasoning overhead |
| `eurollm` | `utter-project/EuroLLM-22B-Instruct-2512` | 32,768 | Not supported | Lightweight, fast, strong European multilingual coverage |

## Selection Notes

- **Do not pass `reasoning_effort`** to models that do not support it (such as `llama` or `eurollm`); some backends reject unrecognized parameters.
- **Large batch / parallel jobs:** Start with `eurollm`, `llama`, or `qwen` with `reasoning_effort="none"` to maximize throughput and keep latency low.
- **Long-context tasks:** Prefer `qwen` or `mistral` (262k context window).
- **Exact model IDs:** Always pass the full model ID (e.g., `Qwen/Qwen3.5-397B-A17B-FP8`) to raw API calls. The short aliases above are convenience shortcuts resolved by `scripts/elm_client.py` and `scripts/elm_cli.py`.
