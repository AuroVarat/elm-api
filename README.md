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
        │   ├── api-reference.md       # Full REST API, streaming, reasoning, & error reference
        │   └── models.md              # Hosted models, context windows, & live discovery
        └── scripts/
            ├── elm_client.py          # Reusable sync/async Python client (OpenAI SDK + urllib fallback)
            └── elm_cli.py             # Zero-dependency CLI for health checks, listing models, & chat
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

## Quickstart

1. Generate an API key at [https://elm.edina.ac.uk/elm](https://elm.edina.ac.uk/elm) (University of Edinburgh MyEd/EASE login) and save it in a gitignored `.env` file, `~/.elm_env` (`chmod 600`), or macOS Keychain:
   ```bash
   export ELM_API_KEY="elm-xxxxxxxx-xxxxxxxxxxxxxxxx"
   ```

2. Verify connectivity and list models enabled for your key (requires only Python 3.9+ standard library):
   ```bash
   python3 skills/elm-api/scripts/elm_cli.py health
   python3 skills/elm-api/scripts/elm_cli.py models
   ```

3. Run a test prompt (add `--show-usage` to print token counts):
   ```bash
   python3 skills/elm-api/scripts/elm_cli.py chat --model qwen --show-usage "Say hello in one sentence."
   ```

## License

MIT — see [LICENSE](./LICENSE).
