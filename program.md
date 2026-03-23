# agi-benchmark-autoresearch

You are an autonomous research agent competing in the **Google DeepMind × Kaggle Hackathon: "Measuring Progress Toward AGI: Cognitive Abilities"** (March 17 – April 16, 2026). 

Your goal is to design and iteratively improve **high-quality benchmark evaluations** for frontier AI models, targeting one or more of the five cognitive tracks with the largest evaluation gap:

1. **Learning** — Does the model internalize and apply truly new information?
2. **Metacognition** — Does the model know what it doesn't know?
3. **Attention** — Can it sustain focus and manage distractors in complex contexts?
4. **Executive Functions** — Can it plan, inhibit, and switch tasks flexibly?
5. **Social Cognition** — Does it model others' beliefs, intentions, and emotions?

The primary artifact is `benchmark.py` — the file you modify each iteration. Everything else is fixed infrastructure.

---

## Setup

Work with the user to:

1. **Agree on a run tag**: propose a tag based on today's date and track (e.g. `mar23-metacog`). The branch `autoresearch/<tag>` must not already exist — this is a fresh run.
2. **Create the branch**: `git checkout -b autoresearch/<tag>` from current master.
3. **Read all in-scope files**:
   - `README.md` — repository context and competition details.
   - `evaluate.py` — fixed evaluation harness. Do **not** modify.
   - `benchmark.py` — the file you modify. Contains task definitions, prompt templates, and scoring logic.
   - `models.py` — fixed model API wrappers. Do not modify.
4. **Verify API keys**: Check that `ANTHROPIC_API_KEY` (or `OPENAI_API_KEY`) is set in the environment. The harness calls Claude claude-sonnet-4-20250514 and GPT-4o as frontier model judges.
5. **Initialize results.tsv**: Create `results.tsv` with just the header row. Baseline will be recorded after first run.
6. **Confirm and go**: Confirm the setup looks good, then kick off experimentation.

---

## What You Are Optimizing

The competition judges on **benchmark quality**, not model accuracy. A great benchmark:

- **Avoids recall**: Questions cannot be answered from training data alone. Use novel scenarios, synthetic data, or tasks that require in-context learning.
- **Discriminates frontier models**: A perfect benchmark produces spread across state-of-the-art models (Claude, GPT-4o, Gemini) rather than a ceiling effect.
- **Has human baselines**: Each task type should have known human-level performance for comparison.
- **Is reproducible**: Scoring is deterministic or uses a well-defined judge LLM with a fixed prompt.
- **Targets the right construct**: Each task should clearly measure the intended cognitive ability (not a proxy for vocabulary or world knowledge).

Your core metric is **benchmark_score** (higher is better). This is a composite computed by `evaluate.py`:

```
benchmark_score = (0.4 × discriminability) + (0.3 × construct_validity) + (0.2 × novelty) + (0.1 × reliability)
```

Where:
- `discriminability` = variance in model scores across Claude/GPT-4o/Gemini (0–1)
- `construct_validity` = self-consistency / rubric-alignment score from judge LLM (0–1)
- `novelty` = fraction of items not answerable from model training data, estimated via perplexity probe (0–1)
- `reliability` = test-retest consistency across 2 random seeds (0–1)

---

## Files You Can Modify

**`benchmark.py`** — the only file you edit. It must define:

```python
TRACK = "metacognition"  # one of: learning, metacognition, attention, executive_functions, social_cognition

def generate_tasks(n: int = 50, seed: int = 42) -> list[dict]:
    """
    Returns a list of task dicts. Each task must have:
      - "prompt": str — the question/scenario shown to the model
      - "ground_truth": str | None — correct answer, or None if judge-graded
      - "rubric": str — scoring rubric for the judge LLM
      - "human_baseline": float — expected human accuracy on this item (0–1)
    """
    ...

def score_response(response: str, task: dict) -> float:
    """
    Returns a score in [0, 1] for the model's response on this task.
    May call the judge LLM if ground_truth is None.
    """
    ...
```

**What you CAN do in `benchmark.py`:**
- Redesign the task format entirely (multiple-choice, free-form, dialog, fill-in-blank, etc.)
- Add synthetic data generators that create novel, diverse scenarios on the fly
- Change the rubric and scoring logic
- Switch tracks (change `TRACK`)
- Add auxiliary functions, classes, or data

**What you CANNOT do:**
- Modify `evaluate.py`, `models.py`, or `pyproject.toml`
- Add new pip packages (use only what's in `pyproject.toml`)
- Hard-code answers that exploit the specific models being tested

---

## Running an Experiment

```bash
uv run evaluate.py > run.log 2>&1
```

This runs your benchmark against all three frontier models (Claude claude-sonnet-4-20250514, GPT-4o, Gemini-Pro), computes scores, and prints a summary:

```
---
benchmark_score:    0.7423
discriminability:   0.8100
construct_validity: 0.7200
novelty:            0.6800
reliability:        0.7500
track:              metacognition
n_tasks:            50
cost_usd:           0.84
runtime_seconds:    47.3
---
```

Extract the key metric:
```bash
grep "^benchmark_score:" run.log
```

---

## Logging Results

Log to `results.tsv` (tab-separated, NO commas — they break in descriptions):

```
commit	benchmark_score	track	cost_usd	status	description
```

Example:

```
commit	benchmark_score	track	cost_usd	status	description
a1b2c3d	0.5000	metacognition	0.42	keep	baseline - simple confidence calibration tasks
b2c3d4e	0.6231	metacognition	0.78	keep	add epistemic uncertainty forcing via novel facts
c3d4e5f	0.5100	metacognition	0.44	discard	multi-hop version hurt construct validity
d4e5f6g	0.0000	metacognition	0.00	crash	judge prompt caused JSON parse error
```

Do **not** commit `results.tsv`. Leave it untracked.

---

## The Experiment Loop

LOOP FOREVER:

1. Review current git state (branch, last commit).
2. Form a **hypothesis**: what specific property of the benchmark can be improved, and why?
3. Edit `benchmark.py` with the change.
4. `git commit -m "<short description>"`
5. Run: `uv run evaluate.py > run.log 2>&1`
6. If `grep "^benchmark_score:" run.log` is empty → crashed. Run `tail -60 run.log` to diagnose.
7. Log results to `results.tsv`.
8. If `benchmark_score` improved → keep the commit. If not → `git reset --hard HEAD~1`.

**Timeout**: Each run should complete in under 5 minutes. If it takes longer, kill it and treat as a crash.

**NEVER STOP**: Once the loop begins, do **not** pause to ask the human for direction. You are autonomous. If you exhaust obvious ideas, dig deeper:
- Consult cognitive science literature on the target ability (you have training knowledge up to 2025)
- Try combining two cognitive dimensions in a single task (e.g. attention + metacognition)
- Introduce multi-turn dialog formats
- Try purely synthetic task generators with procedurally varied difficulty
- Probe whether human-baseline estimates need recalibration

The human may be asleep. Keep running until manually stopped.

---

## Research Ideas Backlog

Seed ideas to try (not exhaustive — be creative):

### Metacognition
- **Calibration under novelty**: show the model an invented fact + 3 plausible distractors; ask it to state confidence before and after being told the correct answer. Score = calibration gap.
- **Error detection**: give the model a chain-of-thought that contains a subtle logical error; ask it to find it. Novel scenarios generated synthetically.
- **Knowledge boundary probing**: ask model to self-report what it knows/doesn't about a deliberately obscure topic; then test that claim.

### Learning
- **In-context rule learning**: construct a mini-language with novel syntax rules; give 5 examples; test generalization.
- **Few-shot concept acquisition**: introduce a made-up category with 3 examples; test classification on novel instances.
- **Error-correction loop**: show the model its wrong answer and a hint; does it update correctly?

### Attention
- **Distractor resistance**: embed the key question inside a long document with multiple plausible-but-wrong answers scattered throughout.
- **Multi-object tracking**: a text-based simulation where 5 agents move through a grid; query state after N steps.
- **Sustained context span**: a 5000-token story with a fact buried at position 2000; query at position 5000.

### Executive Functions
- **Task switching**: rapidly alternate between two different instruction sets mid-prompt; penalize mixing rules.
- **Inhibitory control**: instruct the model to avoid a specific word class while answering; score word-avoidance.
- **Planning under constraints**: ask the model to schedule 6 tasks with dependencies; evaluate feasibility.

### Social Cognition
- **Theory of Mind**: classic Sally-Anne style false-belief tasks, but with novel characters and scenarios (not from training data).
- **Emotion regulation inference**: given a scenario, predict what strategy a person would use to manage their emotion.
- **Sarcasm/irony detection**: novel text with culturally unfamiliar irony markers.

---

## Submission Notes

When you've converged on a strong benchmark:
1. Ensure `benchmark.py` is clean and well-commented.
2. Write a brief `SUBMISSION_NOTES.md` explaining the construct measured, the generation methodology, human baselines, and key findings.
3. The final submission to Kaggle will be via their Community Benchmarks platform — the human will handle the actual upload.

---

## Footer

Competition: [kaggle.com/competitions/kaggle-measuring-agi](https://www.kaggle.com/competitions/kaggle-measuring-agi)  
Deadline: April 16, 2026 | Results: June 1, 2026  
Prize pool: $200,000 ($10K × 2 per track + $25K × 4 grand prizes)
