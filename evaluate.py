"""
evaluate.py — Fixed evaluation harness. DO NOT MODIFY.

Runs benchmark.py against available frontier models, computes the composite
benchmark_score, and prints a structured summary to stdout.

Usage:
    uv run evaluate.py > run.log 2>&1

Env vars:
    ANTHROPIC_API_KEY   — enables Claude claude-sonnet-4-20250514
    OPENAI_API_KEY      — enables GPT-4o
    GOOGLE_API_KEY      — enables Gemini 1.5 Pro
    SKIP_RELIABILITY    — set to "1" to skip the second-seed reliability run (saves ~50% cost)
    N_TASKS             — override task count (default 50)
"""

import os
import sys
import re
import json
import time
import statistics
from typing import Callable, Optional

# ── Model API calls ────────────────────────────────────────────────────────────


def call_claude(prompt: str) -> tuple[str, int, int]:
    import anthropic
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    msg = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )
    return msg.content[0].text, msg.usage.input_tokens, msg.usage.output_tokens


def call_gpt4o(prompt: str) -> tuple[str, int, int]:
    import openai
    client = openai.OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    r = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=1024,
    )
    return r.choices[0].message.content, r.usage.prompt_tokens, r.usage.completion_tokens


def call_gemini(prompt: str) -> tuple[str, int, int]:
    import google.generativeai as genai
    genai.configure(api_key=os.environ["GOOGLE_API_KEY"])
    m = genai.GenerativeModel("gemini-1.5-pro")
    r = m.generate_content(prompt)
    # Gemini doesn't always expose token counts; estimate from word count
    in_tok = int(len(prompt.split()) * 1.4)
    out_tok = int(len(r.text.split()) * 1.4)
    return r.text, in_tok, out_tok


MODEL_CALL_FNS: dict[str, Callable] = {
    "claude": call_claude,
    "gpt4o": call_gpt4o,
    "gemini": call_gemini,
}

# ── Judge LLM ─────────────────────────────────────────────────────────────────

_JUDGE_PROMPT = """\
You are a rigorous evaluator for an AI cognitive benchmark.

SCORING RUBRIC:
{rubric}

MODEL RESPONSE TO EVALUATE:
{response}

Evaluate the response strictly against the rubric above.
Output ONLY valid JSON (no prose before or after):
{{"score": <float between 0.0 and 1.0>, "reasoning": "<one concise sentence>"}}"""


def make_judge_fn(available: list[str]) -> Callable[[str, str], float]:
    """Returns a judge function that uses the best available model."""
    judge_model = available[0]

    def judge(response: str, rubric: str) -> float:
        prompt = _JUDGE_PROMPT.format(rubric=rubric, response=response)
        try:
            text, _, _ = MODEL_CALL_FNS[judge_model](prompt)
            match = re.search(r'\{[^{}]+\}', text, re.DOTALL)
            if match:
                data = json.loads(match.group())
                return max(0.0, min(1.0, float(data["score"])))
        except Exception as e:
            print(f"  [judge error] {e}", file=sys.stderr)
        return 0.5  # neutral fallback

    return judge


# ── Metric computation ────────────────────────────────────────────────────────


def compute_discriminability(model_scores: dict[str, list[float]]) -> float:
    """
    Variance of per-model mean scores, normalised to [0, 1].

    High = models score differently (good discrimination).
    Low  = ceiling / floor effect.

    Theoretical max variance for means in [0,1]: 0.25 (scores of 0 and 1).
    """
    means = [statistics.mean(s) for s in model_scores.values() if s]
    if len(means) < 2:
        return 0.0
    var = statistics.variance(means)
    return min(1.0, var * 4.0)


def compute_construct_validity(model_scores: dict[str, list[float]]) -> float:
    """
    Cronbach's alpha across models as raters (inter-rater agreement per task).

    High alpha = tasks consistently elicit different performance levels,
    indicating they measure a coherent underlying construct.
    Maps alpha from [-inf, 1] to [0, 1] via: (alpha + 0.2) / 1.2.
    """
    try:
        import numpy as np
        mat = np.array([s for s in model_scores.values() if s])
        if mat.shape[0] < 2 or mat.shape[1] < 2:
            return 0.5
        k = mat.shape[1]
        item_vars = np.var(mat, axis=0, ddof=1)
        total_var = np.var(mat.sum(axis=0), ddof=1)
        if total_var == 0:
            return 0.5
        alpha = (k / (k - 1)) * (1.0 - item_vars.sum() / total_var)
        return max(0.0, min(1.0, (float(alpha) + 0.2) / 1.2))
    except Exception as e:
        print(f"  [construct_validity error] {e}", file=sys.stderr)
        return 0.5


def compute_novelty(tasks: list[dict]) -> float:
    """
    Fraction of tasks that use fabricated / novel content as an
    anti-contamination proxy (items models cannot recall from training data).
    """
    if not tasks:
        return 0.5
    return sum(1 for t in tasks if t.get("is_fabricated", True)) / len(tasks)


def compute_reliability(
    n_tasks: int,
    available: list[str],
    score_fn: Callable,
    judge_fn: Callable,
) -> float:
    """
    Test-retest reliability: regenerate tasks with seed=43, re-score with the
    primary model, correlate per-task scores against the seed=42 run.

    Only the first available model is used to keep the additional cost to ~1×
    (one extra model × one extra seed, not all models).
    """
    try:
        import numpy as np
        import benchmark as bm

        model = available[0]
        call_fn = MODEL_CALL_FNS[model]
        tasks2 = bm.generate_tasks(n=n_tasks, seed=43)

        # Also need seed=42 scores for correlation
        tasks1 = bm.generate_tasks(n=n_tasks, seed=42)

        scores1, scores2 = [], []
        for t1, t2 in zip(tasks1, tasks2):
            try:
                r1, _, _ = call_fn(t1["prompt"])
                r2, _, _ = call_fn(t2["prompt"])
                jf1 = judge_fn if t1.get("ground_truth") is None else None
                jf2 = judge_fn if t2.get("ground_truth") is None else None
                scores1.append(score_fn(r1, t1, jf1))
                scores2.append(score_fn(r2, t2, jf2))
            except Exception as e:
                print(f"  [reliability task error] {e}", file=sys.stderr)
                scores1.append(0.5)
                scores2.append(0.5)

        a1, a2 = np.array(scores1), np.array(scores2)
        if a1.std() < 1e-9 or a2.std() < 1e-9:
            return 0.5
        r = float(np.corrcoef(a1, a2)[0, 1])
        return max(0.0, min(1.0, r))

    except Exception as e:
        print(f"  [reliability error] {e}", file=sys.stderr)
        return 0.5


# ── Main evaluation loop ──────────────────────────────────────────────────────


def main() -> None:
    from models import get_available_models, SUPPORTED_MODELS, PRICING_PER_M_TOKENS
    import benchmark as bm

    available = get_available_models()
    if not available:
        print(
            "ERROR: No API keys configured.\n"
            "  export ANTHROPIC_API_KEY=sk-ant-...\n"
            "  export OPENAI_API_KEY=sk-...\n"
            "  export GOOGLE_API_KEY=...",
            file=sys.stderr,
        )
        sys.exit(1)

    n_tasks = int(os.environ.get("N_TASKS", "50"))
    skip_reliability = os.environ.get("SKIP_RELIABILITY", "0") == "1"

    print(f"Track   : {bm.TRACK}")
    print(f"Models  : {available}")
    print(f"N_tasks : {n_tasks}")
    print(f"Reliability run: {'skipped' if skip_reliability else 'enabled'}")

    tasks = bm.generate_tasks(n=n_tasks, seed=42)
    print(f"Generated {len(tasks)} tasks\n")

    judge_fn = make_judge_fn(available)
    model_scores: dict[str, list[float]] = {}
    total_cost = 0.0
    t0 = time.time()

    for model in available:
        print(f"[{model}]")
        call_fn = MODEL_CALL_FNS[model]
        model_id = SUPPORTED_MODELS[model]
        pricing = PRICING_PER_M_TOKENS.get(model_id, {"input": 5.0, "output": 15.0})
        scores: list[float] = []

        for i, task in enumerate(tasks):
            try:
                response, in_tok, out_tok = call_fn(task["prompt"])
                jf = judge_fn if task.get("ground_truth") is None else None
                score = bm.score_response(response, task, judge_fn=jf)
                scores.append(score)
                total_cost += (
                    in_tok * pricing["input"] + out_tok * pricing["output"]
                ) / 1_000_000
            except Exception as e:
                print(f"  task {i:03d} error: {e}", file=sys.stderr)
                scores.append(0.0)

            if (i + 1) % 10 == 0:
                print(f"  {i+1:3d}/{len(tasks)}  mean={statistics.mean(scores):.3f}")

        model_scores[model] = scores
        print(f"  final mean: {statistics.mean(scores):.3f}\n")

    # ── Reliability ────────────────────────────────────────────────────────────
    if skip_reliability:
        reliability = 0.75  # assumed when skipped
        print("[reliability] skipped (SKIP_RELIABILITY=1), using assumed 0.75")
    else:
        print("[reliability] running second seed...")
        reliability = compute_reliability(n_tasks, available, bm.score_response, judge_fn)
        print(f"[reliability] r = {reliability:.4f}\n")

    # ── Composite score ────────────────────────────────────────────────────────
    discriminability   = compute_discriminability(model_scores)
    construct_validity = compute_construct_validity(model_scores)
    novelty            = compute_novelty(tasks)
    benchmark_score    = (
        0.4 * discriminability
        + 0.3 * construct_validity
        + 0.2 * novelty
        + 0.1 * reliability
    )
    runtime = time.time() - t0

    # ── Summary (grep-friendly format) ────────────────────────────────────────
    print("---")
    print(f"benchmark_score:    {benchmark_score:.4f}")
    print(f"discriminability:   {discriminability:.4f}")
    print(f"construct_validity: {construct_validity:.4f}")
    print(f"novelty:            {novelty:.4f}")
    print(f"reliability:        {reliability:.4f}")
    print(f"track:              {bm.TRACK}")
    print(f"n_tasks:            {len(tasks)}")
    print(f"cost_usd:           {total_cost:.2f}")
    print(f"runtime_seconds:    {runtime:.1f}")
    print("---")


if __name__ == "__main__":
    main()
