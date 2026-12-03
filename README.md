# ELM API Skill (`elm-api`)

A ready-to-use skill that teaches AI assistants (**Claude Code**, **OpenAI Codex**, and **Antigravity**) how to set up, use, and troubleshoot your University of Edinburgh **ELM (Edinburgh Language Models)** API key — so you don't have to look up documentation or edit config files by hand.

---

## What You Can Do With It

Once installed, just ask your AI assistant in plain English (or type a `/elm-api` command):

- **Get and safely save your API key:** *"Help me set up my ELM API key"* or `/elm-api setup key`
- **Check your spending and remaining budget:** *"How much of my ELM budget have I used?"* or `/elm-api usage`
- **Connect ELM to your favourite tools:** *"Set up ELM in Codex / Noteable / VS Code / PyCharm / OpenCode"* or `/elm-api setup noteable`
- **See which AI models you can use:** *"Which ELM models do I have access to?"* or `/elm-api models`
- **Search the web through ELM:** *"Search the web via ELM for..."* or `/elm-api search <question>`
- **Fix connection issues automatically:** *"My ELM key isn't working, can you check it?"* or `/elm-api doctor`

---

## How to Install (2 Steps)

### Step 1: Install the skill
Open your terminal and run this single command (works for Claude Code, Codex, Antigravity, Cursor, and other compatible AI tools):

```bash
npx skills add AuroVarat/elm-api
```

<details>
<summary>Manual install (if you don't have <code>npx</code>)</summary>

Clone or download this repository, then copy the `skills/elm-api` folder into your AI tool's skills folder:

- **Claude Code:**
  ```bash
  mkdir -p ~/.claude/skills && cp -r skills/elm-api ~/.claude/skills/elm-api
  ```
- **OpenAI Codex:**
  ```bash
  mkdir -p ~/.codex/skills && cp -r skills/elm-api ~/.codex/skills/elm-api
  ```
- **Antigravity:**
  ```bash
  mkdir -p ~/.gemini/config/skills && cp -r skills/elm-api ~/.gemini/config/skills/elm-api
  ```

</details>

### Step 2: Get your ELM API key
1. Go to [https://elm.edina.ac.uk/elm](https://elm.edina.ac.uk/elm) and sign in with your University of Edinburgh login (MyEd / EASE).
2. Open your account / API settings and generate an API key (it starts with `elm-`).
3. Ask your AI assistant **`/elm-api setup key`** — it will walk you through saving the key safely (never commit or share your key).

Once saved, run **`/elm-api doctor`** to confirm everything is working.

---

## All `/elm-api` Commands

| Command | What it does |
| :--- | :--- |
| `/elm-api usage` | Shows your current GBP spend, budget limit, and remaining balance |
| `/elm-api models` | Lists all University-hosted and OpenAI models enabled for your key |
| `/elm-api doctor` | Runs a quick health check on your key, budget, and model access |
| `/elm-api setup key` | Walks you through getting and safely saving your ELM API key |
| `/elm-api setup <tool>` | Configures `codex`, `chatgpt-desktop`, `vscode`, `intellij`, `pycharm`, `noteable`, `opencode`, `pi`, or `openai` |
| `/elm-api search <query>` | Searches the web via ELM's LinkUp integration with sourced links |
| `/elm-api chat <prompt>` | Sends a prompt to an ELM model and shows token usage |
| `/elm-api embed <text>` | Generates text embeddings via ELM |
| `/elm-api help` | Shows all available commands |

---

## For Developers (Direct CLI & Repo Layout)

The skill also includes a zero-dependency Python 3.9+ client and CLI (no `pip install` required; uses the `openai` SDK automatically if installed):

```bash
export ELM_API_KEY="elm-xxxxxxxx-xxxxxxxxxxxxxxxx"

python3 skills/elm-api/scripts/elm_cli.py doctor
python3 skills/elm-api/scripts/elm_cli.py usage
python3 skills/elm-api/scripts/elm_cli.py models
python3 skills/elm-api/scripts/elm_cli.py chat --model qwen --show-usage "Say hello in one sentence."
python3 skills/elm-api/scripts/elm_cli.py search "Latest developments in offshore wind energy in Scotland"
```

<details>
<summary>Repository structure</summary>

```text
elm-api/
├── README.md
├── LICENSE
└── skills/
    └── elm-api/
        ├── SKILL.md                   # Core skill instructions & /elm-api command router
        ├── references/
        │   ├── api-reference.md       # Full ELM Proxy API reference (/chat, /responses, /decisions, /search, /costs, etc.)
        │   ├── models.md              # University-hosted vLLM, embeddings, safety, & OpenAI models
        │   └── tools-and-ides.md      # Setup guides for Codex, ChatGPT Desktop, VS Code, IntelliJ, Noteable, OpenCode, Pi
        └── scripts/
            ├── elm_client.py          # Reusable sync/async Python client (OpenAI SDK + urllib fallback)
            └── elm_cli.py             # Zero-dependency CLI (doctor, usage/costs, models, chat, search, embed)
```

</details>

## License

MIT — see [LICENSE](./LICENSE).
