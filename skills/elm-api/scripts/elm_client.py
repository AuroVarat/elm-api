"""
Reusable sync and async client for the University of Edinburgh ELM
(Edinburgh Language Models) OpenAI-compatible API gateway.

Features:
- Uses `openai` SDK when installed, with automatic zero-dependency `urllib` fallback
- Loads `ELM_API_KEY` (or `ELM_API_KEY_STAFF`) from environment or local `.env`
- Resolves short model aliases (`qwen`, `mistral`, `llama`, `eurollm`) or raw model IDs
- Supports `reasoning_effort` (`none` | `high`) on reasoning-capable models
- Strips `<think>...</think>` tags for clean structured/JSON output
- Bounds concurrent async calls with `asyncio.Semaphore` and retries `429`/5xx with jitter
"""

from __future__ import annotations

import asyncio
import json
import os
import random
import re
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Sequence

try:
    from openai import AsyncOpenAI, OpenAI

    HAS_OPENAI_SDK = True
except ImportError:
    AsyncOpenAI = None  # type: ignore[assignment]
    OpenAI = None  # type: ignore[assignment]
    HAS_OPENAI_SDK = False

ELM_BASE_URL = os.environ.get("ELM_BASE_URL", "https://elm.edina.ac.uk/api/v1").rstrip("/")

ELM_MODELS: Dict[str, Dict[str, Any]] = {
    "qwen": {
        "id": "Qwen/Qwen3.5-397B-A17B-FP8",
        "max_context": 262144,
        "supports_reasoning": True,
    },
    "mistral": {
        "id": "mistralai/Mistral-Small-4-119B-2603",
        "max_context": 262144,
        "supports_reasoning": True,
    },
    "llama": {
        "id": "meta-llama/Llama-3.3-70B-Instruct",
        "max_context": 128000,
        "supports_reasoning": False,
    },
    "eurollm": {
        "id": "utter-project/EuroLLM-22B-Instruct-2512",
        "max_context": 32768,
        "supports_reasoning": False,
    },
}


def load_dotenv(env_path: Optional[str] = None) -> None:
    """Loads key=value pairs from a `.env` file into `os.environ` without overriding existing vars."""
    candidates = [env_path] if env_path else [os.path.join(os.getcwd(), ".env")]
    for path in candidates:
        if not path or not os.path.isfile(path):
            continue
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                if k.startswith("export "):
                    k = k[len("export ") :].strip()
                v = v.strip().strip("'").strip('"')
                if k and k not in os.environ:
                    os.environ[k] = v


def get_api_key(api_key: Optional[str] = None) -> str:
    """Resolves the ELM API key from argument, environment, or `.env`."""
    if api_key:
        return api_key
    load_dotenv()
    key = os.environ.get("ELM_API_KEY") or os.environ.get("ELM_API_KEY_STAFF")
    if not key:
        raise ValueError(
            "ELM API key not found. Export ELM_API_KEY (or ELM_API_KEY_STAFF) "
            "or pass api_key explicitly."
        )
    return key


def resolve_model(model: str) -> tuple[str, bool]:
    """Resolves a short alias or raw model ID to `(model_id, supports_reasoning)`."""
    spec = ELM_MODELS.get(model.lower())
    if spec:
        return spec["id"], bool(spec["supports_reasoning"])
    # Check if raw model ID matches a known reasoning-capable model
    for entry in ELM_MODELS.values():
        if entry["id"] == model:
            return model, bool(entry["supports_reasoning"])
    return model, False


def strip_think_tags(text: str) -> str:
    """Removes `<think>...</think>` blocks emitted by reasoning models."""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


def extract_json(text: str) -> Any:
    """Strips `<think>` blocks and markdown fences, then parses the first JSON object/array."""
    cleaned = strip_think_tags(text)
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"(\{.*\}|\[.*\])", cleaned, flags=re.DOTALL)
        if not match:
            raise
        return json.loads(match.group(1))


def _is_retryable(exc: Exception) -> bool:
    if isinstance(exc, urllib.error.HTTPError):
        return exc.code in (429, 500, 502, 503, 504)
    msg = str(exc)
    name = type(exc).__name__
    return (
        "429" in msg
        or "RateLimit" in name
        or "InternalServerError" in name
        or "APITimeoutError" in name
        or "APIConnectionError" in name
        or any(code in msg for code in ("500", "502", "503", "504"))
    )


def _urllib_request(
    url: str,
    method: str = "GET",
    api_key: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = None,
    timeout: float = 120.0,
) -> Any:
    headers: Dict[str, str] = {}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8")
        if not raw.strip():
            return {"status": resp.status}
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {"status": resp.status, "text": raw}


class ELMClient:
    """Synchronous client for the ELM OpenAI-compatible API."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: float = 120.0,
        max_retries: int = 5,
        base_delay: float = 1.5,
        use_sdk: bool = True,
    ) -> None:
        self.base_url = (base_url or ELM_BASE_URL).rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.last_usage: Dict[str, int] = {}
        self.total_usage: Dict[str, int] = {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "requests": 0,
        }
        self._sdk_client = None
        if use_sdk and HAS_OPENAI_SDK and OpenAI is not None:
            try:
                resolved_key = get_api_key(api_key)
                self._sdk_client = OpenAI(
                    base_url=self.base_url,
                    api_key=resolved_key,
                    timeout=timeout,
                )
            except ValueError:
                self._sdk_client = None

    def _record_usage(self, usage_obj: Any) -> None:
        if not usage_obj:
            return
        if isinstance(usage_obj, dict):
            pt = int(usage_obj.get("prompt_tokens") or 0)
            ct = int(usage_obj.get("completion_tokens") or 0)
            tt = int(usage_obj.get("total_tokens") or (pt + ct))
        else:
            pt = int(getattr(usage_obj, "prompt_tokens", 0) or 0)
            ct = int(getattr(usage_obj, "completion_tokens", 0) or 0)
            tt = int(getattr(usage_obj, "total_tokens", 0) or (pt + ct))
        self.last_usage = {
            "prompt_tokens": pt,
            "completion_tokens": ct,
            "total_tokens": tt,
        }
        self.total_usage["prompt_tokens"] += pt
        self.total_usage["completion_tokens"] += ct
        self.total_usage["total_tokens"] += tt
        self.total_usage["requests"] += 1

    def _require_key(self) -> str:
        return get_api_key(self.api_key)

    def health(self) -> Dict[str, Any]:
        """Checks GET /health on the ELM gateway (no API key required)."""
        return _urllib_request(f"{self.base_url}/health", method="GET", timeout=30.0)

    def list_models(self) -> List[str]:
        """Queries GET /models and returns the list of enabled model IDs."""
        if self._sdk_client is not None:
            models = self._sdk_client.models.list()
            return [m.id for m in models.data]
        data = _urllib_request(
            f"{self.base_url}/models",
            method="GET",
            api_key=self._require_key(),
            timeout=60.0,
        )
        return [m["id"] for m in data.get("data", [])]

    def costs(self) -> Dict[str, Any]:
        """Queries GET /costs and returns current GBP spend, limit, currency, and asOf timestamp."""
        return _urllib_request(
            f"{self.base_url}/costs",
            method="GET",
            api_key=self._require_key(),
            timeout=30.0,
        )

    def search(
        self,
        query: str,
        depth: str = "standard",
        output_type: str = "sourcedAnswer",
        max_results: Optional[int] = 5,
        extra_fields: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Queries POST /search (ELM LinkUp web search proxy)."""
        payload: Dict[str, Any] = {
            "q": query,
            "depth": depth,
            "outputType": output_type,
        }
        if max_results is not None:
            payload["maxResults"] = max_results
        if extra_fields:
            payload.update(extra_fields)
        return _urllib_request(
            f"{self.base_url}/search",
            method="POST",
            api_key=self._require_key(),
            payload=payload,
            timeout=self.timeout,
        )

    def embeddings(
        self,
        inputs: str | Sequence[str],
        model: str = "Snowflake/snowflake-arctic-embed-l-v2.0",
    ) -> List[List[float]]:
        """Queries POST /embeddings and returns a list of embedding vectors."""
        payload = {"model": model, "input": inputs if isinstance(inputs, str) else list(inputs)}
        resp = _urllib_request(
            f"{self.base_url}/embeddings",
            method="POST",
            api_key=self._require_key(),
            payload=payload,
            timeout=self.timeout,
        )
        self._record_usage(resp.get("usage"))
        return [item["embedding"] for item in resp.get("data", [])]

    def chat(
        self,
        messages: Sequence[Dict[str, str]],
        model: str = "qwen",
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
        reasoning_effort: Optional[str] = None,
        strip_think: bool = False,
        extra_body: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Sends a chat completion request with automatic retries on transient errors."""
        model_id, supports_reasoning = resolve_model(model)
        body_extras: Dict[str, Any] = dict(extra_body or {})
        if reasoning_effort and supports_reasoning:
            body_extras["reasoning_effort"] = reasoning_effort

        for attempt in range(self.max_retries):
            try:
                if self._sdk_client is not None:
                    kwargs: Dict[str, Any] = {
                        "model": model_id,
                        "messages": list(messages),
                        "temperature": temperature,
                    }
                    if max_tokens is not None:
                        kwargs["max_tokens"] = max_tokens
                    if body_extras:
                        kwargs["extra_body"] = body_extras
                    resp = self._sdk_client.chat.completions.create(**kwargs)
                    self._record_usage(getattr(resp, "usage", None))
                    text = resp.choices[0].message.content or ""
                else:
                    payload: Dict[str, Any] = {
                        "model": model_id,
                        "messages": list(messages),
                        "temperature": temperature,
                    }
                    if max_tokens is not None:
                        payload["max_tokens"] = max_tokens
                    payload.update(body_extras)
                    resp_json = _urllib_request(
                        f"{self.base_url}/chat/completions",
                        method="POST",
                        api_key=self._require_key(),
                        payload=payload,
                        timeout=self.timeout,
                    )
                    self._record_usage(resp_json.get("usage"))
                    text = resp_json["choices"][0]["message"].get("content") or ""

                return strip_think_tags(text) if strip_think else text

            except Exception as exc:
                if attempt == self.max_retries - 1 or not _is_retryable(exc):
                    raise
                delay = self.base_delay * (2**attempt) + random.uniform(0, 0.5)
                time.sleep(delay)

        raise RuntimeError("Max retries exceeded")

    def chat_json(
        self,
        messages: Sequence[Dict[str, str]],
        model: str = "qwen",
        temperature: float = 0.1,
        max_tokens: Optional[int] = None,
        reasoning_effort: Optional[str] = "none",
    ) -> Any:
        """Sends a chat completion request and parses the JSON response."""
        raw = self.chat(
            messages=messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            reasoning_effort=reasoning_effort,
            strip_think=True,
        )
        return extract_json(raw)


class AsyncELMClient:
    """Asynchronous client for ELM with semaphore concurrency throttling and retry backoff."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        max_concurrency: int = 8,
        timeout: float = 120.0,
        max_retries: int = 5,
        base_delay: float = 1.5,
        use_sdk: bool = True,
    ) -> None:
        self.base_url = (base_url or ELM_BASE_URL).rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.semaphore = asyncio.Semaphore(max_concurrency)
        self.last_usage: Dict[str, int] = {}
        self.total_usage: Dict[str, int] = {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "requests": 0,
        }
        self._sdk_client = None
        if use_sdk and HAS_OPENAI_SDK and AsyncOpenAI is not None:
            try:
                resolved_key = get_api_key(api_key)
                self._sdk_client = AsyncOpenAI(
                    base_url=self.base_url,
                    api_key=resolved_key,
                    timeout=timeout,
                )
            except ValueError:
                self._sdk_client = None

    def _record_usage(self, usage_obj: Any) -> None:
        if not usage_obj:
            return
        if isinstance(usage_obj, dict):
            pt = int(usage_obj.get("prompt_tokens") or 0)
            ct = int(usage_obj.get("completion_tokens") or 0)
            tt = int(usage_obj.get("total_tokens") or (pt + ct))
        else:
            pt = int(getattr(usage_obj, "prompt_tokens", 0) or 0)
            ct = int(getattr(usage_obj, "completion_tokens", 0) or 0)
            tt = int(getattr(usage_obj, "total_tokens", 0) or (pt + ct))
        self.last_usage = {
            "prompt_tokens": pt,
            "completion_tokens": ct,
            "total_tokens": tt,
        }
        self.total_usage["prompt_tokens"] += pt
        self.total_usage["completion_tokens"] += ct
        self.total_usage["total_tokens"] += tt
        self.total_usage["requests"] += 1

    def _require_key(self) -> str:
        return get_api_key(self.api_key)

    async def health(self) -> Dict[str, Any]:
        """Checks GET /health on the ELM gateway (no API key required)."""
        return await asyncio.to_thread(
            _urllib_request, f"{self.base_url}/health", "GET", None, None, 30.0
        )

    async def list_models(self) -> List[str]:
        """Queries GET /models and returns the list of enabled model IDs."""
        if self._sdk_client is not None:
            models = await self._sdk_client.models.list()
            return [m.id for m in models.data]
        data = await asyncio.to_thread(
            _urllib_request,
            f"{self.base_url}/models",
            "GET",
            self._require_key(),
            None,
            60.0,
        )
        return [m["id"] for m in data.get("data", [])]

    async def costs(self) -> Dict[str, Any]:
        """Queries GET /costs and returns current GBP spend, limit, currency, and asOf timestamp."""
        return await asyncio.to_thread(
            _urllib_request,
            f"{self.base_url}/costs",
            "GET",
            self._require_key(),
            None,
            30.0,
        )

    async def search(
        self,
        query: str,
        depth: str = "standard",
        output_type: str = "sourcedAnswer",
        max_results: Optional[int] = 5,
        extra_fields: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Queries POST /search (ELM LinkUp web search proxy)."""
        payload: Dict[str, Any] = {
            "q": query,
            "depth": depth,
            "outputType": output_type,
        }
        if max_results is not None:
            payload["maxResults"] = max_results
        if extra_fields:
            payload.update(extra_fields)
        async with self.semaphore:
            return await asyncio.to_thread(
                _urllib_request,
                f"{self.base_url}/search",
                "POST",
                self._require_key(),
                payload,
                self.timeout,
            )

    async def embeddings(
        self,
        inputs: str | Sequence[str],
        model: str = "Snowflake/snowflake-arctic-embed-l-v2.0",
    ) -> List[List[float]]:
        """Queries POST /embeddings and returns a list of embedding vectors."""
        payload = {"model": model, "input": inputs if isinstance(inputs, str) else list(inputs)}
        async with self.semaphore:
            resp = await asyncio.to_thread(
                _urllib_request,
                f"{self.base_url}/embeddings",
                "POST",
                self._require_key(),
                payload,
                self.timeout,
            )
        self._record_usage(resp.get("usage"))
        return [item["embedding"] for item in resp.get("data", [])]

    async def chat(
        self,
        messages: Sequence[Dict[str, str]],
        model: str = "qwen",
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
        reasoning_effort: Optional[str] = None,
        strip_think: bool = False,
        extra_body: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Sends an async chat completion bounded by `self.semaphore` with backoff retries."""
        model_id, supports_reasoning = resolve_model(model)
        body_extras: Dict[str, Any] = dict(extra_body or {})
        if reasoning_effort and supports_reasoning:
            body_extras["reasoning_effort"] = reasoning_effort

        async with self.semaphore:
            for attempt in range(self.max_retries):
                try:
                    if self._sdk_client is not None:
                        kwargs: Dict[str, Any] = {
                            "model": model_id,
                            "messages": list(messages),
                            "temperature": temperature,
                        }
                        if max_tokens is not None:
                            kwargs["max_tokens"] = max_tokens
                        if body_extras:
                            kwargs["extra_body"] = body_extras
                        resp = await self._sdk_client.chat.completions.create(**kwargs)
                        self._record_usage(getattr(resp, "usage", None))
                        text = resp.choices[0].message.content or ""
                    else:
                        payload: Dict[str, Any] = {
                            "model": model_id,
                            "messages": list(messages),
                            "temperature": temperature,
                        }
                        if max_tokens is not None:
                            payload["max_tokens"] = max_tokens
                        payload.update(body_extras)
                        resp_json = await asyncio.to_thread(
                            _urllib_request,
                            f"{self.base_url}/chat/completions",
                            "POST",
                            self._require_key(),
                            payload,
                            self.timeout,
                        )
                        self._record_usage(resp_json.get("usage"))
                        text = resp_json["choices"][0]["message"].get("content") or ""

                    return strip_think_tags(text) if strip_think else text

                except Exception as exc:
                    if attempt == self.max_retries - 1 or not _is_retryable(exc):
                        raise
                    delay = self.base_delay * (2**attempt) + random.uniform(0, 0.5)
                    await asyncio.sleep(delay)

        raise RuntimeError("Max retries exceeded")

    async def chat_json(
        self,
        messages: Sequence[Dict[str, str]],
        model: str = "qwen",
        temperature: float = 0.1,
        max_tokens: Optional[int] = None,
        reasoning_effort: Optional[str] = "none",
    ) -> Any:
        """Sends an async chat completion request and parses the JSON response."""
        raw = await self.chat(
            messages=messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            reasoning_effort=reasoning_effort,
            strip_think=True,
        )
        return extract_json(raw)
