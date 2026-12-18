"""Minimal LLM client shared by every LLM task.

* One OpenAI-compatible HTTP call per request, no SDK needed.
* Every call (including retries and failures) is appended to llm_logs/calls.jsonl and counted
  against CALL_CAP, so the call budget in the brief can be shown exactly.
* Answers are cached by (provider, model, messages): re-running a script never spends a call twice.
"""
import hashlib, json, os, time
from pathlib import Path
import requests
import config

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "llm_logs" / "calls.jsonl"
CACHE = ROOT / "llm_logs" / "cache.jsonl"
LOG.parent.mkdir(exist_ok=True)


def _key(env):
    val = os.environ.get(env)
    if not val:
        try:                                   # Colab secrets panel
            from google.colab import userdata
            val = userdata.get(env)
        except Exception:
            pass
    if not val:
        raise RuntimeError(f"Set {env} as an environment variable or Colab secret.")
    return val


def _load_cache():
    cache = {}
    if CACHE.exists():
        for line in CACHE.read_text().splitlines():
            r = json.loads(line)
            cache[r["hash"]] = r["response"]
    return cache


_cache = _load_cache()


def calls_used():
    return sum(1 for _ in LOG.open()) if LOG.exists() else 0


def chat(messages, provider=None, model=None, task="", max_tokens=None, retries=2):
    provider = provider or config.ROUTER_PROVIDER
    model = model or config.ROUTER_MODEL
    h = hashlib.sha256(json.dumps([provider, model, messages], sort_keys=True).encode()).hexdigest()
    if h in _cache:
        return _cache[h]

    url, env = config.ENDPOINTS[provider]
    body = {"model": model, "messages": messages, "temperature": config.TEMPERATURE,
            "max_tokens": max_tokens or config.MAX_TOKENS}
    for attempt in range(retries + 1):
        if calls_used() >= config.CALL_CAP:
            raise RuntimeError(f"Call cap of {config.CALL_CAP} reached. Stop and switch provider tomorrow.")
        t0 = time.time()
        status, text, err = None, None, None
        try:
            r = requests.post(url, headers={"Authorization": f"Bearer {_key(env)}"}, json=body, timeout=60)
            status = r.status_code
            if r.ok:
                text = r.json()["choices"][0]["message"]["content"] or ""
            else:
                err = r.text[:300]
        except requests.RequestException as e:
            err = str(e)[:300]
        with LOG.open("a") as f:
            f.write(json.dumps({"time": time.strftime("%Y-%m-%d %H:%M:%S"), "task": task, "provider": provider,
                                "model": model, "attempt": attempt, "status": status,
                                "seconds": round(time.time() - t0, 2), "error": err}) + "\n")
        if text is not None:
            _cache[h] = text
            with CACHE.open("a") as f:
                f.write(json.dumps({"hash": h, "task": task, "response": text}) + "\n")
            return text
        if status in (401, 403, 404):
            raise RuntimeError(f"{provider} returned {status}: {err}")
        time.sleep(5 * (attempt + 1) if status != 429 else 30)
    raise RuntimeError(f"{provider} failed after {retries + 1} attempts: {err}")
