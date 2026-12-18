"""Print the model IDs each of your keys can use (does not count as a router call).
Use it on Day 1, or whenever a model name in config.py stops working."""
import requests
from llm import _key

LISTS = {
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/models", "GEMINI_API_KEY"),
    "groq": ("https://api.groq.com/openai/v1/models", "GROQ_API_KEY"),
    "openrouter": ("https://openrouter.ai/api/v1/models", "OPENROUTER_API_KEY"),
}
for name, (url, env) in LISTS.items():
    try:
        r = requests.get(url, headers={"Authorization": f"Bearer {_key(env)}"}, timeout=30)
        ids = sorted(m["id"] for m in r.json().get("data", []))
        if name == "openrouter":
            ids = [i for i in ids if i.endswith(":free")]
        print(f"\n{name} ({len(ids)} models)\n  " + "\n  ".join(ids[:60]))
    except Exception as e:
        print(f"\n{name}: skipped ({e})")
