# agi-benchmark-autoresearch

> Autoresearch loop for the **Google DeepMind × Kaggle Hackathon: "Measuring Progress Toward AGI: Cognitive Abilities"** (March 17 – April 16, 2026).

Inspired by [karpathy/autoresearch](https://github.com/karpathy/autoresearch) — instead of autonomously optimizing a training run, this repo autonomously iterates on **benchmark design** to maximize a composite quality score judged by frontier models.

---

## Competition Overview

Google DeepMind released a cognitive taxonomy for AGI: 10 cognitive abilities measured across a three-stage human baseline protocol. The Kaggle hackathon asks you to **design evaluations** for 5 of those abilities where the evaluation gap is largest:

| Track | What It Measures |
|---|---|
| `learning` | Can the model internalize and apply truly new information? |
| `metacognition` | Does the model know what it doesn't know? |
| `attention` | Can it sustain focus and manage distractors? |
| `executive_functions` | Can it plan, inhibit, and switch tasks flexibly? |
| `social_cognition` | Does it model others' beliefs and intentions? |

Prize pool: **$200,000** — $10K × 2 per track + $25K × 4 grand prizes.

---

## How It Works

This repo mirrors the autoresearch structure:

| File | Role |
|---|---|
| `benchmark.py` | **The file the agent edits.** Task definitions, prompt templates, scoring logic. |
| `evaluate.py` | Fixed harness. Runs benchmark against Claude/GPT-4o/Gemini, computes score. Do not modify. |
| `models.py` | Fixed model API wrappers. Do not modify. |
| `program.md` | Agent instructions. The human edits this to guide the research direction. |
| `pyproject.toml` | Fixed dependencies. Do not modify. |

The metric is **benchmark_score** (higher is better):
```
benchmark_score = 0.4 × discriminability + 0.3 × construct_validity + 0.2 × novelty + 0.1 × reliability
```

---

## Quick Start

**Requirements:** Python 3.10+, [uv](https://docs.astral.sh/uv/), at least one API key.

```bash
# 1. Install uv (if needed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# 2. Install dependencies
uv sync

# 3. Set API keys
export ANTHROPIC_API_KEY=sk-ant-...
export OPENAI_API_KEY=sk-...        # optional
export GOOGLE_API_KEY=...           # optional

# 4. Verify benchmark generates tasks
uv run benchmark.py

# 5. Run a full evaluation
uv run evaluate.py
```

---

## Running the Agent

Open Claude (or any agentic AI) in this repo directory and prompt:

```
Have a look at program.md and let's kick off a new experiment!
```

The agent will:
1. Create a branch like `autoresearch/mar23-metacog`
2. Read all in-scope files
3. Run a baseline evaluation
4. Iterate on `benchmark.py` overnight, logging to `results.tsv`

---

## Project Structure

```
benchmark.py       ← agent modifies this (benchmark design)
evaluate.py        ← fixed evaluation harness (do not touch)
models.py          ← fixed model API wrappers (do not touch)
program.md         ← agent instructions (human edits to guide strategy)
pyproject.toml     ← fixed dependencies
results.tsv        ← experiment log (untracked by git)
SUBMISSION_NOTES.md ← write this before submitting to Kaggle
```

---

## Submission

Final submissions go to [Kaggle's Community Benchmarks platform](https://www.kaggle.com/competitions/kaggle-measuring-agi).  
Deadline: **April 16, 2026** | Results announced: **June 1, 2026**

---

## License

MIT
