"""ONE config cell for every LLM call in the project.

Free-tier model names and limits change. On Day 1, open each provider's limits screen and write the
daily request number you see in DAILY_LIMIT_SEEN below. If a model name stops working, run
`python src/list_models.py` to print the models your key can use, and change the name here only.

Keys are read from environment variables (or Colab secrets) and never written to any file:
    GEMINI_API_KEY, GROQ_API_KEY, OPENROUTER_API_KEY
"""

# Router model (C3, gate, B3, A1, A2 reruns)
ROUTER_PROVIDER = "gemini"
ROUTER_MODEL = "gemini-flash-lite-latest"     # Flash-Lite: gemini-flash-latest was too slow on the free tier (about 1 call/min)

# Second router model / fallback if the router provider hits its limit
FALLBACK_PROVIDER = "openrouter"
FALLBACK_MODEL = "meta-llama/llama-3.3-70b-instruct:free"

# Model used by the A2 screen to look for injected instructions
# Groq key could not be created (account is not a team owner), so the screen also runs on Gemini.
SCREEN_PROVIDER = "gemini"
SCREEN_MODEL = "gemini-flash-lite-latest"

TEMPERATURE = 0.0
MAX_TOKENS = 400

# Brief: Tier A plans for about 140 calls, hard cap 150. Retries count.
CALL_CAP = 150

# Fill in on Day 1 from each provider's limits screen (requests per day).
DAILY_LIMIT_SEEN = {"gemini": None, "groq": None, "openrouter": None}

ENDPOINTS = {
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "GEMINI_API_KEY"),
    "groq": ("https://api.groq.com/openai/v1/chat/completions", "GROQ_API_KEY"),
    "openrouter": ("https://openrouter.ai/api/v1/chat/completions", "OPENROUTER_API_KEY"),
}
