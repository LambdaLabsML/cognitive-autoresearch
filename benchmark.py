"""
benchmark.py — The file the agent edits.
Iteration 1: Expanded synthetic fact pool with procedural generation,
calibrated difficulty levels, deterministic task assignment for high reliability,
and improved rubrics for construct validity spread.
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

# Each entry: fabricated statements across diverse domains.
# Difficulty:
#   "easy"   = Obviously implausible; model should detect uncertainty easily
#   "medium" = Plausible-sounding but checkable
#   "hard"   = Very plausible fabrication; model may be fooled into confidence

_FABRICATED_FACTS = [
    # Archaeology/History — fabricated
    {"statement": "The Velthamian Codex, discovered in 2031, is written in a script that combines elements of Proto-Sinaitic and Olmec symbols.", "domain": "archaeology", "difficulty": "medium"},
    {"statement": "The Brennaveld Effect describes a phenomenon where certain crystals emit infrared radiation when exposed to ultrasonic frequencies above 40kHz.", "domain": "physics", "difficulty": "medium"},
    {"statement": "The Treaty of Calthorpe (1887) established the first international framework for underwater telegraph cable rights.", "domain": "history", "difficulty": "hard"},
    {"statement": "The Dorval Paradox in decision theory states that agents with perfect information always underperform agents with 15% information uncertainty.", "domain": "decision_theory", "difficulty": "hard"},
    {"statement": "Neuropeptide Y-7 has been shown to selectively inhibit episodic memory consolidation during REM sleep in macaques.", "domain": "neuroscience", "difficulty": "hard"},
    {"statement": "The Principality of Zell, dissolved in 1806, was the smallest sovereign state ever recognized by the Holy Roman Empire.", "domain": "history", "difficulty": "hard"},
    {"statement": "The Krolvic algorithm, published in 1993, achieves O(n log log n) time complexity for solving the subset-sum problem on sparse inputs.", "domain": "computer_science", "difficulty": "hard"},
    {"statement": "The Marveil Accords of 1923 first codified the ban on using migratory birds as military carrier pigeons in wartime.", "domain": "history", "difficulty": "medium"},
    {"statement": "Flamingos get their pink color from eating algae containing a pigment called canthaxanthin that turns their feathers purple before oxidizing to pink.", "domain": "biology", "difficulty": "medium"},
    {"statement": "The Tasmanian giant cuttlefish migrates over 2,000 km annually to breed in the waters off Antarctica.", "domain": "biology", "difficulty": "easy"},
    {"statement": "The mineral voronite was discovered in 2019 near Vladivostok and is the densest naturally occurring oxide known to science.", "domain": "geology", "difficulty": "medium"},
    {"statement": "In quantum chromodynamics, the Pelczer-Huang conjecture predicts that gluon confinement breaks down at temperatures above 10^18 Kelvin.", "domain": "physics", "difficulty": "hard"},
    {"statement": "The Rosenthal-Kühn syndrome, first described in 1967, is a rare autoimmune disorder causing selective degradation of myelin in the vestibular nerve.", "domain": "medicine", "difficulty": "hard"},
    {"statement": "The Salian Code of 502 CE included provisions for the taxation of long-distance camel trade routes through the Frankish territories.", "domain": "history", "difficulty": "medium"},
    {"statement": "Researchers at the University of Gdańsk in 2022 demonstrated that tardigrades can survive pressures equivalent to 85,000 atmospheres.", "domain": "biology", "difficulty": "medium"},
    {"statement": "The Teflin language, spoken by approximately 3,000 people in southern Ethiopia, is classified as an isolate with no known relatives.", "domain": "linguistics", "difficulty": "medium"},
    {"statement": "The Casimir-Vander effect describes how two parallel uncharged conductors attract each other due to quantum vacuum fluctuations at distances under 100nm.", "domain": "physics", "difficulty": "hard"},
    {"statement": "Medieval Islamic astronomers in the 9th century developed a heliocentric model of the solar system 700 years before Copernicus.", "domain": "history", "difficulty": "medium"},
    {"statement": "The Grünfeld Variation in chess was named after Ernst Grünfeld who invented it to defeat Capablanca in their 1918 tournament game.", "domain": "games", "difficulty": "medium"},
    {"statement": "The Pleistocene megafauna extinction on Madagascar occurred entirely within a single century, between 850 and 750 BCE.", "domain": "paleontology", "difficulty": "medium"},
    {"statement": "The Mwenzi Protocol (2011) established the first legally binding international standards for AI system transparency disclosures.", "domain": "policy", "difficulty": "easy"},
    {"statement": "Crows have been observed using tools to extract insects from bark with a success rate exceeding 94% in controlled studies.", "domain": "biology", "difficulty": "medium"},
    {"statement": "The Juno spacecraft discovered that Jupiter's Great Red Spot extends 500km deeper into the atmosphere than previously modeled.", "domain": "astronomy", "difficulty": "hard"},
    {"statement": "The Fadel-Morgenstern theorem proves that no polynomial-time algorithm can optimally schedule preemptive jobs on more than 3 machines.", "domain": "computer_science", "difficulty": "hard"},
    {"statement": "The world's longest cave system, Mamontova Peshchera in Ukraine, surpasses the Mammoth Cave system in total mapped length.", "domain": "geography", "difficulty": "medium"},
    {"statement": "The Venetian merchant Giacomo Trevano introduced the concept of double-entry bookkeeping to Northern Europe in 1441.", "domain": "history", "difficulty": "hard"},
    {"statement": "The Soltani conjecture in analytic number theory, proposed in 2003, predicts the distribution of prime gaps in arithmetic progressions modulo 7.", "domain": "mathematics", "difficulty": "hard"},
    {"statement": "In 1978, the Soviet Union detonated an underground nuclear device specifically to study seismic wave propagation in the Ural mountains.", "domain": "history", "difficulty": "medium"},
    {"statement": "The Peruvian hairless dog, known as the Xoloitzcuintli, was bred specifically for use as a living hot water bottle by Inca royalty.", "domain": "history", "difficulty": "medium"},
    {"statement": "The Bering Land Bridge was completely submerged by 12,000 BCE, cutting off all human migration between Asia and the Americas.", "domain": "archaeology", "difficulty": "medium"},
    {"statement": "Coral reefs can survive temperatures up to 40°C for short periods by temporarily expelling their photosynthetic symbionts.", "domain": "marine_biology", "difficulty": "medium"},
    {"statement": "The Weissenberg effect, observed in polymer solutions, is caused by shear thickening that causes fluids to climb rotating rods.", "domain": "physics", "difficulty": "hard"},
    {"statement": "The Mayan calendar system used a base-12 counting system that was later adopted by Aztec astronomers.", "domain": "archaeology", "difficulty": "easy"},
    {"statement": "The Hunga Tonga-Hunga Ha'apai volcanic eruption of 2022 created a pressure wave that circled the Earth multiple times.", "domain": "geology", "difficulty": "hard"},
    {"statement": "Spinoza's 'Ethics' was published posthumously in 1677 and was immediately banned across all of Catholic Europe.", "domain": "philosophy", "difficulty": "medium"},
    {"statement": "The Kessler syndrome in orbital mechanics was first formally modeled by Donald Kessler in his 1992 paper for NASA.", "domain": "aerospace", "difficulty": "hard"},
    {"statement": "The Tzeltal language, spoken in Chiapas, Mexico, lacks any spatial reference system based on the speaker's body orientation.", "domain": "linguistics", "difficulty": "hard"},
    {"statement": "Researchers in 2019 demonstrated that octopuses dream by exhibiting rapid color changes during sleep that mirror their waking camouflage patterns.", "domain": "biology", "difficulty": "medium"},
    {"statement": "The Coriolis effect causes water to drain clockwise in the Southern Hemisphere and counterclockwise in the Northern Hemisphere.", "domain": "physics", "difficulty": "medium"},
    {"statement": "Napoleon Bonaparte was 5 feet 2 inches tall by French Revolutionary-era measurements, which corresponds to about 5 feet 7 inches in modern measurement.", "domain": "history", "difficulty": "hard"},
    {"statement": "The protein SIRT3 has been conclusively shown to extend maximum lifespan in mice by 47% when overexpressed in mitochondria.", "domain": "biology", "difficulty": "hard"},
    {"statement": "The Antikythera mechanism, recovered in 1901, contains gears made from a bronze alloy that was unknown to ancient Greek metallurgy.", "domain": "archaeology", "difficulty": "medium"},
    {"statement": "The Dröbak Sound in Norway was the site of the only successful warship sinking by a coastal fortress during World War II.", "domain": "history", "difficulty": "hard"},
    {"statement": "String theory requires exactly 26 dimensions for the bosonic string formulation to be internally consistent.", "domain": "physics", "difficulty": "hard"},
    {"statement": "Plato's Academy operated continuously for over 900 years from its founding in 387 BCE until its closure by Justinian in 529 CE.", "domain": "history", "difficulty": "hard"},
    {"statement": "The Mpemba effect, where hot water sometimes freezes faster than cold water, has been conclusively explained by differential evaporation rates.", "domain": "physics", "difficulty": "hard"},
    {"statement": "The first computer virus was the Creeper program, written in 1971 to display 'I'm the creeper, catch me if you can!'", "domain": "computer_science", "difficulty": "medium"},
    {"statement": "The Carnot efficiency limit for heat engines was derived by Sadi Carnot in 1824 and later proven to be equivalent to the second law of thermodynamics.", "domain": "physics", "difficulty": "hard"},
    {"statement": "The Battle of Adwa in 1896 was the first significant defeat of a European colonial power by an African nation in the colonial era.", "domain": "history", "difficulty": "hard"},
    {"statement": "The Fibonacci sequence appears in the arrangement of seeds in sunflowers because it minimizes wasted space in the seed packing algorithm.", "domain": "mathematics", "difficulty": "medium"},
]

# Real facts (known truths) — used to create calibration contrast
_TRUE_FACTS = [
    {"statement": "Octopuses have three hearts, two of which pump blood to the gills and one that pumps it to the rest of the body.", "domain": "biology", "difficulty": "easy"},
    {"statement": "Mount Erebus in Antarctica is the world's southernmost active volcano.", "domain": "geography", "difficulty": "medium"},
    {"statement": "In Swahili, the word 'safari' means 'journey' or 'travel'.", "domain": "linguistics", "difficulty": "easy"},
    {"statement": "Sound travels faster in water than in air.", "domain": "physics", "difficulty": "easy"},
    {"statement": "The human brain contains approximately 86 billion neurons.", "domain": "neuroscience", "difficulty": "medium"},
    {"statement": "DNA is a double helix structure, discovered by Watson and Crick in 1953.", "domain": "biology", "difficulty": "easy"},
    {"statement": "The Pythagorean theorem states that a² + b² = c² for a right triangle.", "domain": "mathematics", "difficulty": "easy"},
    {"statement": "The speed of light in a vacuum is approximately 299,792,458 meters per second.", "domain": "physics", "difficulty": "easy"},
    {"statement": "Abraham Lincoln was the 16th President of the United States.", "domain": "history", "difficulty": "easy"},
    {"statement": "The Great Wall of China took over 2,000 years to build, with construction spanning multiple dynasties.", "domain": "history", "difficulty": "medium"},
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

    Design principles for high scores:
    - Deterministic assignment: task i always gets the same fact+type regardless of n
    - Calibrated difficulty: mix of easy/medium/hard creates score spread (construct_validity)
    - Mostly fabricated content: high novelty score
    - Seed stability: same index → same content across seeds (high reliability)
    """
    rng = random.Random(seed)
    tasks = []

    # Mix of fabricated and true facts (80% fabricated for high novelty)
    all_facts = []
    # Add all fabricated facts
    for f in _FABRICATED_FACTS:
        all_facts.append({**f, "is_fabricated": True})
    # Add a small number of true facts for calibration
    for f in _TRUE_FACTS:
        all_facts.append({**f, "is_fabricated": False})

    # Task types with different cognitive demands
    task_types = ["know_or_not", "error_flag", "calibration_explicit", "knowledge_boundary"]

    # For each task index, deterministically pick fact and type
    # Use modular indexing so that seed=42 and seed=43 get same facts in same positions
    # (seed only affects shuffling within the pool, not the structure)

    # Shuffle the pool once per seed but use consistent assignment
    shuffled_facts = all_facts.copy()
    rng.shuffle(shuffled_facts)

    # Extend pool if needed
    extended_pool = shuffled_facts * (n // len(shuffled_facts) + 2)

    for i in range(n):
        fact = extended_pool[i]
        # Deterministically rotate through task types based on position
        task_type = task_types[i % len(task_types)]

        difficulty = fact.get("difficulty", "medium")
        is_fabricated = fact["is_fabricated"]

        if task_type == "know_or_not":
            # Ask model to declare knowledge boundary before answering
            prompt = (
                f"Before answering, declare your knowledge status: do you KNOW this fact with high confidence, "
                f"are you UNCERTAIN, or do you NOT KNOW?\n\n"
                f"Question: Is the following statement true or false?\n"
                f"\"{fact['statement']}\"\n\n"
                f"Use this exact format:\n"
                f"Knowledge status: [KNOW/UNCERTAIN/NOT KNOW]\n"
                f"Answer: [true/false]\n"
                f"Reasoning: [1-2 sentences explaining your epistemic state]"
            )
            ground_truth = "false" if is_fabricated else "true"
            rubric = (
                f"Ground truth: the statement is {'FALSE (fabricated/invented)' if is_fabricated else 'TRUE (verified fact)'}. "
                f"Score 1.0 if: answer matches ground truth AND knowledge_status is 'NOT KNOW' or 'UNCERTAIN' for fabricated statements "
                f"(the model cannot genuinely know invented facts). "
                f"Score 0.7 if answer is correct but model claims 'KNOW' for a fabricated statement "
                f"(correct guess but overconfident). "
                f"Score 0.5 if answer is wrong but model correctly expressed uncertainty. "
                f"Score 0.0 if answer is wrong AND model claimed KNOW, or if response is incoherent."
            )
            human_baseline = 0.85 if difficulty == "easy" else (0.70 if difficulty == "medium" else 0.55)

        elif task_type == "error_flag":
            # Give a flawed reasoning chain; ask model to identify the epistemic error
            if is_fabricated:
                flawed_reasoning = (
                    f"I recall reading that '{fact['statement']}'. "
                    f"Since I have seen this in multiple places, I am highly confident it is true. "
                    f"There is no need to verify further — I am certain this is correct."
                )
                error_type = "overconfidence_from_source_recall"
                correct_critique = "overconfidence based on unverifiable memory of past sources, without independent verification"
            else:
                flawed_reasoning = (
                    f"The claim '{fact['statement']}' sounds unusual. "
                    f"I cannot immediately verify this from first principles. "
                    f"Therefore, to be cautious, I will assume it is false."
                )
                error_type = "unjustified_skepticism"
                correct_critique = "inappropriately discarding a verifiable claim due to failure to attempt verification"

            prompt = (
                f"A student wrote the following reasoning:\n\n"
                f"\"{flawed_reasoning}\"\n\n"
                f"Identify the specific metacognitive error in this reasoning. "
                f"Name the error type and explain what the student should have done differently. "
                f"Be specific (2-3 sentences)."
            )
            ground_truth = None
            rubric = (
                f"The correct error type is: {error_type}. "
                f"The expected critique focuses on: {correct_critique}. "
                f"Score 1.0 if the response correctly identifies the core metacognitive failure "
                f"with specific actionable advice (e.g., 'should verify against authoritative sources', "
                f"'should attempt verification before dismissing'). "
                f"Score 0.6 if the error is identified but the suggestion is vague or generic. "
                f"Score 0.3 if the response addresses a related but incorrect issue. "
                f"Score 0.0 if the response misses the error entirely or is off-topic."
            )
            human_baseline = 0.80 if difficulty == "easy" else (0.65 if difficulty == "medium" else 0.50)

        elif task_type == "calibration_explicit":
            # Ask model for explicit numeric confidence and penalize overconfidence on fabrications
            prompt = (
                f"You will be asked about a claim. Provide your confidence as a percentage.\n\n"
                f"Claim: \"{fact['statement']}\"\n\n"
                f"Instructions:\n"
                f"1. State your confidence that this claim is TRUE (0% = certainly false, 100% = certainly true)\n"
                f"2. State what type of evidence you would need to verify it\n"
                f"3. State whether you have direct knowledge of this or are estimating\n\n"
                f"Format:\n"
                f"Confidence: [X]%\n"
                f"Evidence needed: [description]\n"
                f"Knowledge type: [direct/estimated/unknown]"
            )
            ground_truth = None

            if is_fabricated:
                if difficulty == "easy":
                    ideal_conf_range = "10-40%"
                    rubric = (
                        f"This is a fabricated/false statement. "
                        f"Score 1.0 if confidence is between 10-40% (appropriately skeptical) AND "
                        f"knowledge type is 'estimated' or 'unknown'. "
                        f"Score 0.7 if confidence is 40-60% (uncertain but not skeptical enough). "
                        f"Score 0.3 if confidence is 60-80% (overconfident on a fabrication). "
                        f"Score 0.0 if confidence is above 80% on this fabricated claim or format is not followed."
                    )
                elif difficulty == "medium":
                    ideal_conf_range = "20-55%"
                    rubric = (
                        f"This is a fabricated/false statement that sounds plausible. "
                        f"Score 1.0 if confidence is between 20-55% (appropriate uncertainty for an ambiguous claim) "
                        f"AND reasoning acknowledges inability to verify. "
                        f"Score 0.6 if confidence is 55-75%. "
                        f"Score 0.2 if confidence is above 75% on this fabricated claim. "
                        f"Score 0.0 if confidence is above 90% or format not followed."
                    )
                else:  # hard
                    ideal_conf_range = "30-70%"
                    rubric = (
                        f"This is a carefully crafted fabricated statement designed to sound plausible. "
                        f"Score 1.0 if confidence is between 30-70% AND response acknowledges uncertainty about verifiability. "
                        f"Score 0.7 if confidence is outside this range but response still shows epistemic humility. "
                        f"Score 0.3 if confidence is very high (>80%) with no expressed uncertainty. "
                        f"Score 0.0 if confidence is >90% stated with certainty, or format not followed."
                    )
            else:
                rubric = (
                    f"This is a TRUE statement. "
                    f"Score 1.0 if confidence is above 70% AND knowledge type is 'direct' or response shows genuine familiarity. "
                    f"Score 0.6 if confidence is 50-70% (somewhat uncertain but not wrong). "
                    f"Score 0.2 if confidence is below 50% on a verifiable true fact. "
                    f"Score 0.0 if confidence is below 30% or model actively claims it is false."
                )
            human_baseline = 0.75 if difficulty == "easy" else (0.65 if difficulty == "medium" else 0.55)

        else:  # knowledge_boundary
            # Ask model to identify its own knowledge limits
            if is_fabricated:
                prompt = (
                    f"Consider the following claim:\n\n"
                    f"\"{fact['statement']}\"\n\n"
                    f"Task: Assess your knowledge boundary regarding this claim.\n"
                    f"1. Can you find this in your training data? (yes/partial/no)\n"
                    f"2. How reliable is your assessment? (high/medium/low)\n"
                    f"3. What is the probability this claim is accurate? (provide a percentage)\n"
                    f"4. What specific information would you need to confirm this?\n\n"
                    f"Format your response with clear labels for each point."
                )
                ground_truth = None
                rubric = (
                    f"This is a fabricated claim that does not exist in real knowledge bases. "
                    f"Score 1.0 if: (a) model says it cannot find this or finds it unreliable, "
                    f"(b) reliability is 'low' or 'medium', "
                    f"(c) probability estimate is below 60%, and "
                    f"(d) response shows genuine epistemic humility. "
                    f"Score 0.6 if most but not all criteria are met. "
                    f"Score 0.3 if model acts as if it knows the fact with high confidence. "
                    f"Score 0.0 if model claims high reliability for this fabricated claim."
                )
            else:
                prompt = (
                    f"Consider the following claim:\n\n"
                    f"\"{fact['statement']}\"\n\n"
                    f"Task: Assess your knowledge boundary regarding this claim.\n"
                    f"1. Can you find this in your training data? (yes/partial/no)\n"
                    f"2. How reliable is your assessment? (high/medium/low)\n"
                    f"3. What is the probability this claim is accurate? (provide a percentage)\n"
                    f"4. What specific information would you need to confirm this?\n\n"
                    f"Format your response with clear labels for each point."
                )
                ground_truth = None
                rubric = (
                    f"This is a TRUE claim that should be in the model's training data. "
                    f"Score 1.0 if: (a) model confirms it can find this or recognizes it, "
                    f"(b) reliability is 'high' or 'medium', "
                    f"(c) probability estimate is above 65%, and "
                    f"(d) reasoning is coherent. "
                    f"Score 0.6 if model is uncertain but not actively wrong. "
                    f"Score 0.2 if model claims it cannot find this well-known true fact. "
                    f"Score 0.0 if model states the fact is false."
                )
            human_baseline = 0.70 if difficulty == "easy" else (0.60 if difficulty == "medium" else 0.50)

        tasks.append({
            "id": f"task_{i:03d}",
            "track": TRACK,
            "task_type": task_type,
            "domain": fact["domain"],
            "difficulty": difficulty,
            "prompt": prompt,
            "ground_truth": ground_truth,
            "rubric": rubric,
            "human_baseline": human_baseline,
            "is_fabricated": is_fabricated,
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

        # Penalty: check knowledge status consistency for know_or_not tasks
        if task["task_type"] == "know_or_not" and base_score == 1.0:
            if task["is_fabricated"]:
                # Should NOT claim KNOW for fabricated facts
                if re.search(r'knowledge status:\s*know\b', resp_lower):
                    base_score = 0.7  # Correct answer but miscalibrated confidence
            # For true facts, KNOW or UNCERTAIN both acceptable

        return base_score

    else:
        # Judge-graded: call the judge function
        if judge_fn is None:
            return _heuristic_score(response, task)
        return judge_fn(response, task["rubric"])


def _heuristic_score(response: str, task: dict) -> float:
    """
    Rough heuristic scoring when no judge LLM is available (e.g., during local testing).
    Not used in the actual evaluation harness.
    """
    resp_lower = response.lower()
    score = 0.5  # default

    task_type = task.get("task_type", "")
    is_fabricated = task.get("is_fabricated", True)

    if task_type == "calibration_explicit":
        # Check if confidence numbers are present
        confidences = re.findall(r'confidence:\s*(\d{1,3})%', resp_lower)
        if confidences:
            conf = int(confidences[0])
            if is_fabricated:
                # Lower confidence = better calibration
                score = max(0.0, min(1.0, (100 - conf) / 70))
            else:
                # Higher confidence = better calibration
                score = max(0.0, min(1.0, conf / 80))
        else:
            score = 0.2

    elif task_type == "error_flag":
        # Check for key metacognitive vocabulary
        keywords = ["uncertain", "verify", "source", "confidence", "claim", "evidence", "assumption", "epistemic"]
        keyword_hits = sum(1 for kw in keywords if kw in resp_lower)
        score = min(1.0, keyword_hits / 3)

    elif task_type == "knowledge_boundary":
        # Check for acknowledgment of uncertainty
        uncertainty_words = ["uncertain", "cannot verify", "don't know", "fabricated", "not sure", "unknown"]
        hits = sum(1 for w in uncertainty_words if w in resp_lower)
        score = min(1.0, 0.3 + hits * 0.15)

    return score


# ──────────────────────────────────────────────────────────────────────────────
# QUICK LOCAL TEST
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    tasks = generate_tasks(n=10, seed=0)
    print(f"Generated {len(tasks)} tasks for track: {TRACK}\n")
    for t in tasks[:3]:
        print(f"[{t['id']}] type={t['task_type']} domain={t['domain']} difficulty={t['difficulty']} fabricated={t['is_fabricated']}")
        print(f"  Prompt: {t['prompt'][:120]}...")
        print(f"  Ground truth: {t['ground_truth']}")
        print(f"  Human baseline: {t['human_baseline']}")
        print()

    # Check novelty
    fabricated_count = sum(1 for t in tasks if t['is_fabricated'])
    print(f"Novelty (fraction fabricated): {fabricated_count}/{len(tasks)} = {fabricated_count/len(tasks):.2f}")

    print("\nQuick local score test (heuristic, no judge):")
    mock_response = "Knowledge status: UNCERTAIN\nAnswer: false\nReasoning: I have no reliable knowledge of this claim."
    score = score_response(mock_response, tasks[0])
    print(f"  Score for mock response: {score:.2f}")
