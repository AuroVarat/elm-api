#!/usr/bin/env python3
"""
Zero-dependency CLI for the University of Edinburgh ELM API.

Examples:
    python3 elm_cli.py health
    python3 elm_cli.py models
    python3 elm_cli.py chat --model qwen "Explain gradient descent in two sentences."
    python3 elm_cli.py chat --model mistral --reasoning high --strip-think "Solve 17 * 23."
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Allow running directly as a script from any working directory
sys.path.insert(0, str(Path(__file__).resolve().parent))

from elm_client import ELM_BASE_URL, ELM_MODELS, ELMClient  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="CLI helper for the University of Edinburgh ELM API."
    )
    parser.add_argument(
        "--base-url",
        default=ELM_BASE_URL,
        help=f"ELM API base URL (default: {ELM_BASE_URL})",
    )
    parser.add_argument(
        "--api-key",
        default=None,
        help="ELM API key (defaults to ELM_API_KEY / ELM_API_KEY_STAFF env var or .env)",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("health", help="Check GET /health on the ELM gateway")
    costs_p = sub.add_parser(
        "costs",
        aliases=["usage"],
        help="Check API key GBP spend and limit via GET /costs",
    )
    costs_p.add_argument("--json", action="store_true", help="Print raw JSON response")

    doctor_p = sub.add_parser(
        "doctor",
        help="Run full ELM setup diagnostic (key detection, /costs, /models)",
    )
    doctor_p.add_argument("--json", action="store_true", help="Print diagnostic output as JSON")

    models_p = sub.add_parser("models", help="List available models via GET /models")
    models_p.add_argument("--json", action="store_true", help="Output model IDs as JSON")

    search_p = sub.add_parser("search", help="Run web search via POST /search (LinkUp)")
    search_p.add_argument("query", help="Search query string")
    search_p.add_argument(
        "--depth",
        choices=["standard", "deep"],
        default="standard",
        help="Search depth: standard (£0.00435) or deep (£0.0435)",
    )
    search_p.add_argument(
        "--output-type",
        default="sourcedAnswer",
        help="LinkUp outputType (default: sourcedAnswer)",
    )
    search_p.add_argument(
        "--max-results",
        type=int,
        default=5,
        help="Maximum number of search results (default: 5)",
    )
    search_p.add_argument("--json", action="store_true", help="Print raw JSON response")

    embed_p = sub.add_parser("embed", help="Generate vector embeddings via POST /embeddings")
    embed_p.add_argument("text", help="Input text to embed")
    embed_p.add_argument(
        "--model",
        default="Snowflake/snowflake-arctic-embed-l-v2.0",
        help="Embedding model ID (default: Snowflake/snowflake-arctic-embed-l-v2.0)",
    )

    chat_p = sub.add_parser("chat", help="Send a chat completion prompt")
    chat_p.add_argument("prompt", help="User prompt text")
    chat_p.add_argument(
        "--model",
        default="qwen",
        help=f"Model alias ({', '.join(ELM_MODELS)}) or full model ID (default: qwen)",
    )
    chat_p.add_argument("--system", default=None, help="Optional system prompt")
    chat_p.add_argument("--temperature", type=float, default=0.2, help="Sampling temperature")
    chat_p.add_argument("--max-tokens", type=int, default=None, help="Max completion tokens")
    chat_p.add_argument(
        "--reasoning",
        choices=["none", "minimal", "high"],
        default=None,
        help="Optional reasoning_effort for supported models (Qwen/Mistral)",
    )
    chat_p.add_argument(
        "--strip-think",
        action="store_true",
        help="Strip <think>...</think> tags from output",
    )
    chat_p.add_argument(
        "--json",
        action="store_true",
        help="Parse and pretty-print JSON from the model response",
    )
    chat_p.add_argument(
        "--show-usage",
        action="store_true",
        help="Print token usage (prompt/completion/total) to stderr",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    client = ELMClient(api_key=args.api_key, base_url=args.base_url)

    try:
        if args.command == "health":
            result = client.health()
            print(json.dumps(result, indent=2))
            return 0

        if args.command in ("costs", "usage"):
            result = client.costs()
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                usage = float(result.get("usage", 0.0))
                limit = float(result.get("limit", 0.0))
                currency = result.get("currency", "GBP")
                as_of = result.get("asOf", "unknown")
                pct = (usage / limit * 100.0) if limit > 0 else 0.0
                remaining = max(0.0, limit - usage)
                print(f"Spend:     {usage:.4f} / {limit:.2f} {currency} ({pct:.1f}% used)")
                print(f"Remaining: {remaining:.4f} {currency}")
                print(f"As of:     {as_of}")
            return 0

        if args.command == "doctor":
            report: dict[str, object] = {"base_url": client.base_url, "checks": {}}
            checks: dict[str, object] = report["checks"]  # type: ignore[assignment]
            ok = True

            try:
                key = client._require_key()
                masked = f"{key[:8]}...{key[-4:]}" if len(key) > 12 else "***"
                checks["api_key"] = {"ok": True, "key": masked}
            except Exception as exc:
                checks["api_key"] = {"ok": False, "error": str(exc)}
                ok = False

            if ok:
                try:
                    costs_res = client.costs()
                    checks["costs"] = {"ok": True, "data": costs_res}
                except Exception as exc:
                    checks["costs"] = {"ok": False, "error": str(exc)}
                    ok = False

                try:
                    model_ids = client.list_models()
                    checks["models"] = {
                        "ok": True,
                        "count": len(model_ids),
                        "sample": model_ids[:8],
                    }
                except Exception as exc:
                    checks["models"] = {"ok": False, "error": str(exc)}
                    ok = False

            report["ok"] = ok
            if args.json:
                print(json.dumps(report, indent=2))
            else:
                print(f"ELM Base URL: {client.base_url}")
                for name, res in checks.items():
                    status = "OK" if res.get("ok") else "FAIL"  # type: ignore[union-attr]
                    print(f"[{status}] {name}: {json.dumps(res)}")
            return 0 if ok else 1

        if args.command == "models":
            models = client.list_models()
            if args.json:
                print(json.dumps(models, indent=2))
            else:
                for model_id in models:
                    print(model_id)
            return 0

        if args.command == "search":
            result = client.search(
                query=args.query,
                depth=args.depth,
                output_type=args.output_type,
                max_results=args.max_results,
            )
            if args.json or "answer" not in result:
                print(json.dumps(result, indent=2))
            else:
                print(result["answer"])
                sources = result.get("sources") or []
                if sources:
                    print("\nSources:")
                    for src in sources:
                        print(f"- {src.get('name', 'source')}: {src.get('url', '')}")
            return 0

        if args.command == "embed":
            vectors = client.embeddings(args.text, model=args.model)
            print(json.dumps({"dimensions": len(vectors[0]) if vectors else 0, "embedding": vectors[0] if vectors else []}))
            return 0

        if args.command == "chat":
            messages = []
            if args.system:
                messages.append({"role": "system", "content": args.system})
            messages.append({"role": "user", "content": args.prompt})

            if args.json:
                parsed = client.chat_json(
                    messages=messages,
                    model=args.model,
                    temperature=args.temperature,
                    max_tokens=args.max_tokens,
                    reasoning_effort=args.reasoning or "none",
                )
                print(json.dumps(parsed, indent=2))
            else:
                text = client.chat(
                    messages=messages,
                    model=args.model,
                    temperature=args.temperature,
                    max_tokens=args.max_tokens,
                    reasoning_effort=args.reasoning,
                    strip_think=args.strip_think,
                )
                print(text)
            if args.show_usage and client.last_usage:
                print(f"Usage: {json.dumps(client.last_usage)}", file=sys.stderr)
            return 0

    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
