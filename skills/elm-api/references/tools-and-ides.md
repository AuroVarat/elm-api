# Using ELM API Keys in Codex, Noteable, IDEs & Other Tools

Official setup patterns for configuring ELM (`https://elm.edina.ac.uk/api/v1`) across AI coding agents, IDEs, notebooks, and OpenAI-compatible SDKs.

Source: `https://elm.edina.ac.uk/documentation/docs/using-the-api-key-in-codex-noteable-and-other-tools/`

---

## 1. Drop-In OpenAI Environment Config (SDKs, LangChain, LiteLLM)

Any tool or library that honors standard OpenAI environment variables can use ELM with zero code changes:

```dotenv
OPENAI_BASE_URL="https://elm.edina.ac.uk/api/v1"
OPENAI_API_KEY="elm-xxxxxxxx-xxxxxxxxxxxxxxxx"
```

```python
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI()  # Automatically reads OPENAI_BASE_URL and OPENAI_API_KEY
```

---

## 2. ChatGPT Desktop (formerly Codex Desktop)

1. Export `ELM_API_KEY` in your OS environment.
2. Add the following to `~/.codex/config.toml`:

```toml
model_provider = "elm"
model = "Qwen/Qwen3.5-397B-A17B-FP8"
model_reasoning_effort = "none"

[model_providers.elm]
name = "ELM"
base_url = "https://elm.edina.ac.uk/api/v1"
env_key = "ELM_API_KEY"
wire_api = "responses"
requires_openai_auth = true
```

---

## 3. Codex CLI

1. Add the following to `~/.codex/config.toml` (note `requires_openai_auth = false` for CLI):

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

2. Set `ELM_API_KEY` in your environment.
3. Clear any previous OpenAI session:
   ```bash
   codex logout
   ```
4. *(Recommended)* Add a shell alias to enforce the ELM gateway and model:
   ```bash
   alias codex='codex -c model_provider="elm" -c model="Qwen/Qwen3.5-397B-A17B-FP8"'
   ```

*(Note: ELM accepts `reasoning_effort` values `"none"`, `"minimal"` (alias for `none` for Codex compatibility), and `"high"` on Qwen 3.5 and Mistral Small 4.)*

---

## 4. Visual Studio Code — Codex Extension

1. Install **"Codex – OpenAI's coding agent"** from the VS Code Extensions marketplace.
2. Configure `~/.codex/config.toml` and `ELM_API_KEY` using the Codex CLI steps above.
3. Log out and log back into the extension to reload settings, selecting **API key** login with your ELM key.

---

## 5. IntelliJ IDEA & PyCharm

1. Open **Tools → AI Assistant → Providers and API Keys**.
2. Choose **OpenAI-compatible** provider.
3. Set Base URL to `https://elm.edina.ac.uk/api/v1` and enter your `ELM_API_KEY`.
4. Click **Test Connection** to verify.

---

## 6. Jupyter Notebooks (via Noteable)

1. Open a Jupyter Notebook and open the AI chat panel on the left navigation bar.
2. Click the gear icon (Settings) at the top right.
3. Under **Language Model**, select an `OpenAI :: <Model>` entry.
4. Set **Base URL** to:
   ```text
   https://elm.edina.ac.uk/api/v1/
   ```
5. Under **API Keys**, paste your ELM API key, click the checkmark to save, then click **Save Settings**.

---

## 7. OpenCode

### OpenCode V2 (2.3 or later)

Install the University-hosted ELM models plugin (and optional ELM web-search plugin):

```bash
opencode plugin add opencode-elm-models
opencode plugin add opencode-elm-websearch   # optional: LinkUp web search via ELM
```

Restart OpenCode, then authenticate:

```bash
opencode auth login elm
```

Choose **ELM API key** and paste your key (or run `/connect` inside OpenCode and select **University of Edinburgh ELM**). Then run `/models` to select `Qwen 3.5 397B` or `Mistral 4 Small 119B`.

Or configure `~/.config/opencode/opencode.jsonc` (or project `opencode.jsonc`) directly:

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "plugins": ["opencode-elm-models", "opencode-elm-websearch"],
  "websearch": { "provider": "elm" }
}
```

### OpenCode V1 (Legacy)

```bash
opencode plugin opencode-elm-models@0.3.1 --global
opencode providers login --provider elm --method "ELM API key"
opencode providers login --provider openai --method "Manually enter API key"

# Optional web search for V1:
opencode plugin opencode-elm-websearch@0.1.0 --global
npx opencode-elm-websearch@0.1.0
```

*(Use the same ELM API key for both provider logins.)*

For manual V1 config in `~/.config/opencode/opencode.json`, University-hosted models use `@ai-sdk/openai-compatible` while OpenAI models use `@ai-sdk/openai` — both pointing to `baseURL: "https://elm.edina.ac.uk/api/v1"` with `apiKey: "{env:ELM_API_KEY}"`.

---

## 8. Pi Coding Agent

```bash
# Install ELM models (and optional web search)
pi install npm:pi-elm-models
pi install npm:pi-elm-websearch@0.1.0

# Start Pi and run /login -> Sign in with an API key -> University of Edinburgh ELM
pi
```

Or pass via environment variable:
```bash
export ELM_API_KEY="elm-xxxxxxxx-xxxxxxxxxxxxxxxx"
pi
```

Update later with:
```bash
pi update npm:pi-elm-models
```

---

## 9. Other OpenAI-Compatible Clients

- Select **OpenAI Compatible** and override the Base URL to `https://elm.edina.ac.uk/api/v1`.
- **Responses vs. Chat Completions:**
  - For **OpenAI models**, prefer the **Responses API** (`/responses`) when supported, as it enables more features than `/chat/completions`.
  - For **University-hosted models**, either `/chat/completions` or `/responses` works depending on the client.
