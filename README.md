# elm-api

A cross-agent **Agent Skill** for setting up and using the University of Edinburgh **ELM (Edinburgh Language Models)** OpenAI-compatible API (`https://elm.edina.ac.uk/api/v1`).

Compatible with **Claude Code**, **OpenAI Codex**, **Antigravity**, and any tool supporting the open [Agent Skills](https://agentskills.io) standard.

---

## Repository Contents

```text
elm-api/
├── README.md
├── LICENSE
└── skills/
    └── elm-api/
        ├── SKILL.md                   # Core skill instructions & workflows
        ├── references/
        │   ├── api-reference.md       # Full Proxy API reference (/chat, /responses, /decisions, /search, /costs, etc.)
        │   ├── models.md              # University-hosted vLLM, embeddings, safety, & OpenAI models
        │   └── tools-and-ides.md      # Official setup for Codex, ChatGPT Desktop, VS Code, IntelliJ, Noteable, OpenCode, Pi
        └── scripts/
            ├── elm_client.py          # Reusable sync/async client (chat, costs, search, embeddings, OpenAI SDK + urllib fallback)
            └── elm_cli.py             # Zero-dependency CLI (health, costs, models, chat, search, embed)
```

---

## Installation

### Universal (`npx skills`)
If you use the Skills CLI (supports Claude Code, Codex, Cursor, Antigravity, etc.):

```bash
npx skills add AuroVarat/elm-api
```

### Claude Code
**Global (all projects):**
```bash
mkdir -p ~/.claude/skills
cp -r skills/elm-api ~/.claude/skills/elm-api
```
**Project-local:**
```bash
mkdir -p .claude/skills
cp -r skills/elm-api .claude/skills/elm-api
```

### OpenAI Codex
**Global (all projects):**
```bash
mkdir -p ~/.codex/skills
cp -r skills/elm-api ~/.codex/skills/elm-api
```
**Project-local:**
```bash
mkdir -p .agents/skills
cp -r skills/elm-api .agents/skills/elm-api
```

### Antigravity
**Global (all projects):**
```bash
mkdir -p ~/.gemini/config/skills
cp -r skills/elm-api ~/.gemini/config/skills/elm-api
```
**Project-local:**
```bash
mkdir -p .agents/skills
cp -r skills/elm-api .agents/skills/elm-api
```

---

## Slash Commands (Claude Code, Codex, Antigravity)

Once installed, you can invoke the skill directly with subcommands:

| Command | Description |
| :--- | :--- |
| `/elm-api usage` | Check your API key's GBP spend, budget limit, and remaining balance (`GET /costs`) |
| `/elm-api models` | List all University-hosted and OpenAI models enabled for your key (`GET /models`) |
| `/elm-api doctor` | Run a full diagnostic check (API key detection, `/costs`, `/models`) |
| `/elm-api setup key` | Guide getting an ELM key and saving it safely (`.env`, `~/.elm_env`, macOS Keychain, CI/K8s) |
| `/elm-api setup <tool>` | Configure `codex`, `chatgpt-desktop`, `vscode`, `intellij`, `pycharm`, `noteable`, `opencode`, `pi`, or `openai` |
| `/elm-api search <query>` | Run ELM LinkUp web search (`standard` or `deep`) with sourced links |
| `/elm-api chat <prompt>` | Send a prompt to an ELM model and display token usage |
| `/elm-api embed <text>` | Generate embeddings via `POST /embeddings` |
| `/elm-api help` | List all available commands |

---

## Quickstart

1. Generate an API key at [https://elm.edina.ac.uk/elm](https://elm.edina.ac.uk/elm) (University of Edinburgh MyEd/EASE login) and save it in a gitignored `.env` file, `~/.elm_env` (`chmod 600`), or macOS Keychain:
   ```bash
   export ELM_API_KEY="elm-xxxxxxxx-xxxxxxxxxxxxxxxx"
   ```

2. Check your API key GBP spend/limit and list models enabled for your key (requires only Python 3.9+ standard library):
   ```bash
   python3 skills/elm-api/scripts/elm_cli.py costs
   python3 skills/elm-api/scripts/elm_cli.py models
   ```

3. Run a test prompt or ELM LinkUp web search:
   ```bash
   python3 skills/elm-api/scripts/elm_cli.py chat --model qwen --show-usage "Say hello in one sentence."
   python3 skills/elm-api/scripts/elm_cli.py search "Latest developments in offshore wind energy in Scotland"
   ```

## License

MIT — see [LICENSE](./LICENSE).
