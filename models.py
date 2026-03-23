"""
models.py — Fixed model API reference. DO NOT MODIFY.
Used by evaluate.py. Import this if you need to call models in benchmark.py utilities.
"""

import os


SUPPORTED_MODELS = {
    "claude": "claude-sonnet-4-20250514",
    "gpt4o": "gpt-4o",
    "gemini": "gemini-1.5-pro",
}

PRICING_PER_M_TOKENS = {
    "claude-sonnet-4-20250514": {"input": 3.0, "output": 15.0},
    "gpt-4o": {"input": 5.0, "output": 15.0},
    "gemini-1.5-pro": {"input": 3.5, "output": 10.5},
}


def get_available_models() -> list[str]:
    """Returns list of model names for which API keys are configured."""
    available = []
    if os.environ.get("ANTHROPIC_API_KEY"):
        available.append("claude")
    if os.environ.get("OPENAI_API_KEY"):
        available.append("gpt4o")
    if os.environ.get("GOOGLE_API_KEY"):
        available.append("gemini")
    return available
