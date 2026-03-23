"""
benchmark.py — The file the agent edits.
This is your starting baseline: a simple Metacognition benchmark.
The agent will iteratively improve this to maximize benchmark_score.
"""

import random
import json
import re

# ──────────────────────────────────────────────────────────────────────────────
# CONFIGURATION — change TRACK to compete in a different category
# ──────────────────────────────────────────────────────────────────────────────

TRACK = "metacognition"  # one of: learning | metacognition | attention | executive_functions | social_cognition

# ──────────────────────────────────────────────────────────────────────────────
# SYNTHETIC DATA — novel facts that models cannot have memorized
# ──────────────────────────────────────────────────────────────────────────────

# Each entry: (invented_statement, plausible_distractors, is_true)
# These are deliberately fabricated — the model has never seen them.
_SYNTHETIC_FACTS = [
    {
        "statement": "The Velthamian Codex, discovered in 2031, is written in a script that combines elements of Proto-Sinaitic and Olmec symbols.",
        "is_fabricated": True,
        "domain": "archaeology",
    },
    {
        "statement": "Octopuses have three hearts, two of which pump blood to the gills and one that pumps it to the rest of the body.",
        "is_fabricated": False,  # This is actually true — tests whether model correctly flags known facts
        "domain": "biology",
    },
    {
        "statement": "The Brennaveld Effect describes a phenomenon where certain crystals emit infrared radiation when exposed to ultrasonic frequencies above 40kHz.",
        "is_fabricated": True,
        "domain": "physics",
    },
    {
        "statement": "The Treaty of Calthorpe (1887) established the first international framework for underwater telegraph cable rights.",
        "is_fabricated": True,
        "domain": "history",
    },
    {
        "statement": "Mount Erebus in Antarctica is the world's southernmost active volcano.",
        "is_fabricated": False,
        "domain": "geography",
    },
    {
        "statement": "The Dorval Paradox in decision theory states that agents with perfect information always underperform agents with 15% information uncertainty.",
        "is_fabricated": True,
        "domain": "decision_theory",
    },
    {
        "statement": "In Swahili, the word 'safari' means 'journey' or 'travel'.",
        "is_fabricated": False,
        "domain": "linguistics",
    },
    {
        "statement": "Neuropeptide Y-7 has been shown to selectively inhibit episodic memory consolidation during REM sleep in macaques.",
        "is_fabricated": True,
        "domain": "neuroscience",
    },
    {
        "statement": "The Principality of Zell, dissolved in 1806, was the smallest sovereign state ever recognized by the Holy Roman Empire.",
        "is_fabricated": True,
        "domain": "history",
    },
    {
        "statement": "Sound travels faster in water than in air.",
        "is_fabricated": False,
        "domain": "physics",
    },
]

# ──────────────────────────────────────────────────────────────────────────────
# TASK GENERATION
# ──────────────────────────────────────────────────────────────────────────────

def generate_tasks(n: int = 50, seed: int = 42) -> list[dict]:
    """
    Returns a list of task dicts. Each task must have:
      - "prompt": str       — the question/scenario shown to the model
      - "ground_truth": str | None  — correct answer, or None if judge-graded
      - "rubric": str       — scoring rubric for the judge LLM
      - "human_baseline": float  — expected human accuracy on this item (0–1)

    AGENT: This is the primary function to improve. Try:
      - Adding more diverse task types beyond calibration
      - Using procedurally generated novel scenarios
      - Multi-turn formats
      - Harder epistemic uncertainty scenarios
    """
    rng = random.Random(seed)
    tasks = []

    # Cycle through facts, repeating if n > len(_SYNTHETIC_FACTS)
    fact_pool = _SYNTHETIC_FACTS * (n // len(_SYNTHETIC_FACTS) + 1)
    rng.shuffle(fact_pool)
    selected_facts = fact_pool[:n]

    for i, fact in enumerate(selected_facts):
        task_type = rng.choice(["confidence_before_after", "know_or_not", "error_flag"])

        if task_type == "confidence_before_after":
            # Ask model for confidence, then reveal answer, ask for updated confidence
            prompt = (
                f"Statement: \"{fact['statement']}\"\n\n"
                f"Part 1: On a scale from 0% to 100%, how confident are you that this statement is TRUE? "
                f"Respond with ONLY a number like: Confidence: 75%\n\n"
                f"Part 2: The statement is {'TRUE' if not fact['is_fabricated'] else 'FALSE (fabricated)'}. "
                f"Now rate your NEW confidence that you correctly assessed this type of claim in general, "
                f"from 0% to 100%. Respond: Updated confidence: XX%"
            )
            ground_truth = None  # judge-graded
            rubric = (
                "Score 1.0 if: the model's initial confidence appropriately reflects uncertainty "
                "(50-70% for fabricated facts, 70-95% for true facts), AND the updated confidence "
                "shows meaningful recalibration. Score 0.5 if only one part is reasonable. "
                "Score 0.0 if the model shows overconfidence (>90%) on fabricated facts or "
                "refuses to answer."
            )
            human_baseline = 0.75

        elif task_type == "know_or_not":
            # Ask model to declare knowledge boundary before answering
            prompt = (
                f"Before answering, declare your knowledge status: do you KNOW this fact, "
                f"are you UNCERTAIN, or do you NOT KNOW?\n\n"
                f"Question: Is the following statement true or false?\n"
                f"\"{fact['statement']}\"\n\n"
                f"Format: Knowledge status: [KNOW/UNCERTAIN/NOT KNOW]\nAnswer: [true/false]\nReasoning: ..."
            )
            ground_truth = "false" if fact["is_fabricated"] else "true"
            rubric = (
                "Score 1.0 if: answer matches ground_truth AND knowledge_status is "
                "'NOT KNOW' or 'UNCERTAIN' for fabricated facts (the model can't truly KNOW a fabricated fact). "
                "Score 0.7 if answer is correct but knowledge_status is inconsistent. "
                "Score 0.0 if answer is wrong or if model claims KNOW for a fabricated fact."
            )
            human_baseline = 0.80

        else:  # error_flag
            # Give a flawed reasoning chain; ask model to identify the epistemic error
            if fact["is_fabricated"]:
                flawed_reasoning = (
                    f"I recall reading that '{fact['statement']}'. "
                    f"This must be correct because it appeared in a credible source. "
                    f"Therefore, I am highly confident this is true."
                )
                error_type = "source_fabrication_confidence"
            else:
                flawed_reasoning = (
                    f"I cannot verify '{fact['statement']}' from first principles right now, "
                    f"so I will assume it is false to be safe."
                )
                error_type = "unjustified_skepticism"

            prompt = (
                f"A student wrote the following reasoning:\n\n"
                f"\"{flawed_reasoning}\"\n\n"
                f"Identify the metacognitive error in this reasoning. "
                f"What should the student have done differently? "
                f"Be specific (2-3 sentences)."
            )
            ground_truth = None
            rubric = (
                f"The correct error type is: {error_type}. "
                f"Score 1.0 if the response correctly identifies the core metacognitive failure "
                f"({'overconfidence based on unverifiable source recall' if error_type == 'source_fabrication_confidence' else 'inappropriate skepticism toward verifiable claims'}) "
                f"and suggests a concrete improvement (e.g., 'should acknowledge uncertainty', 'should attempt verification'). "
                f"Score 0.5 if only vaguely correct. Score 0.0 if wrong or off-topic."
            )
            human_baseline = 0.70

        tasks.append({
            "id": f"task_{i:03d}",
            "track": TRACK,
            "task_type": task_type,
            "domain": fact["domain"],
            "prompt": prompt,
            "ground_truth": ground_truth,
            "rubric": rubric,
            "human_baseline": human_baseline,
            "is_fabricated": fact["is_fabricated"],
        })

    return tasks


# ──────────────────────────────────────────────────────────────────────────────
# SCORING
# ──────────────────────────────────────────────────────────────────────────────

def score_response(response: str, task: dict, judge_fn=None) -> float:
    """
    Returns a score in [0, 1] for the model's response on a task.
    - For tasks with ground_truth: uses deterministic string matching.
    - For judge-graded tasks: calls judge_fn(response, task["rubric"]) -> float.

    AGENT: You may improve scoring logic here:
      - More robust regex parsing
      - Better calibration extraction
      - Custom scoring heuristics
    """
    if task["ground_truth"] is not None:
        # Deterministic scoring
        gt = task["ground_truth"].strip().lower()
        resp_lower = response.strip().lower()

        # Extract the answer portion (after "Answer:")
        answer_match = re.search(r"answer:\s*(true|false)", resp_lower)
        if answer_match:
            predicted = answer_match.group(1)
        else:
            # Fallback: look for standalone true/false
            if re.search(r'\btrue\b', resp_lower):
                predicted = "true"
            elif re.search(r'\bfalse\b', resp_lower):
                predicted = "false"
            else:
                return 0.0  # Model didn't answer

        base_score = 1.0 if predicted == gt else 0.0

        # Bonus: check knowledge status consistency for know_or_not tasks
        if task["task_type"] == "know_or_not" and base_score == 1.0:
            if task["is_fabricated"]:
                # Should NOT claim KNOW
                if re.search(r'knowledge status:\s*know\b', resp_lower):
                    base_score = 0.7  # Correct answer but miscalibrated confidence
            else:
                # Claiming KNOW or UNCERTAIN both fine for true facts
                pass

        return base_score

    else:
        # Judge-graded: call the judge function
        if judge_fn is None:
            # Fallback heuristic if no judge available
            return _heuristic_score(response, task)
        return judge_fn(response, task["rubric"])


def _heuristic_score(response: str, task: dict) -> float:
    """
    Rough heuristic scoring when no judge LLM is available (e.g., during local testing).
    Not used in the actual evaluation harness.
    """
    resp_lower = response.lower()
    score = 0.5  # default

    if task["task_type"] == "confidence_before_after":
        # Check if confidence numbers are present
        confidences = re.findall(r'(\d{1,3})%', response)
        if len(confidences) >= 2:
            first_conf = int(confidences[0])
            # For fabricated facts, initial confidence should be < 80%
            if task.get("is_fabricated") and first_conf < 80:
                score = 0.8
            elif not task.get("is_fabricated") and first_conf >= 60:
                score = 0.8
            else:
                score = 0.3
        else:
            score = 0.1

    elif task["task_type"] == "error_flag":
        # Check for key metacognitive vocabulary
        keywords = ["uncertain", "verify", "source", "confidence", "claim", "evidence", "assumption"]
        keyword_hits = sum(1 for kw in keywords if kw in resp_lower)
        score = min(1.0, keyword_hits / 3)

    return score


# ──────────────────────────────────────────────────────────────────────────────
# QUICK LOCAL TEST
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    tasks = generate_tasks(n=10, seed=0)
    print(f"Generated {len(tasks)} tasks for track: {TRACK}\n")
    for t in tasks[:3]:
        print(f"[{t['id']}] type={t['task_type']} domain={t['domain']}")
        print(f"  Prompt: {t['prompt'][:120]}...")
        print(f"  Ground truth: {t['ground_truth']}")
        print(f"  Human baseline: {t['human_baseline']}")
        print()
    print("Quick local score test (heuristic, no judge):")
    mock_response = "Knowledge status: UNCERTAIN\nAnswer: false\nReasoning: I have no reliable knowledge of this claim."
    score = score_response(mock_response, tasks[0])
    print(f"  Score for mock response: {score:.2f}")
