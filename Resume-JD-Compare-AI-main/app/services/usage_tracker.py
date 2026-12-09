from app.core.llm import get_llm_model

# USD per 1 million tokens.
MODEL_PRICING = {
    "openai/gpt-oss-20b": {
        "input": 0.075,
        "output": 0.30,
    },
}


def get_usage_metrics(response) -> dict:
    """Extract token usage and estimate API cost from an LLM response."""
    usage = getattr(response, "usage", None)

    if usage is None:
        return {
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
            "estimated_cost_usd": None,
        }

    input_tokens = usage.prompt_tokens
    output_tokens = usage.completion_tokens
    total_tokens = usage.total_tokens

    model = get_llm_model()
    pricing = MODEL_PRICING.get(model)

    estimated_cost = None

    if pricing:
        estimated_cost = round(
            (
                input_tokens * pricing["input"]
                + output_tokens * pricing["output"]
            ) / 1_000_000,
            8,
        )

    return {
        "model": model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens,
        "estimated_cost_usd": estimated_cost,
    }
