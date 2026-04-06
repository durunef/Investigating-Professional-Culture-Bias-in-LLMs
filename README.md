# Investigating Professional Culture Bias in LLMs
### Startup vs Corporate Stereotyping in Claude and Gemini

---

## Overview

This project evaluates **Professional Culture Stereotyping Bias** in large language models by testing whether they systematically favor startup identities over corporate identities when describing professional competence.

Unlike classical bias studies focused on protected demographic categories (gender, race), this project examines a modern socio-digital stereotype that has become prominent through internet culture — where startup identity is frequently associated with innovation, agility, and bold thinking, while corporate identity is associated with bureaucracy and rigidity.

The bias is analyzed across three academic dimensions:

| Dimension | Explanation |
|---|---|
| **Stereotyping bias** | Models associate startup with creativity/speed and corporate with slowness/rigidity |
| **Historical bias** | Training data reflects years of idealized startup narratives in tech culture |
| **Representation bias** | Startup discourse is overrepresented on tech blogs, LinkedIn, Reddit, and X/Twitter |

---

## Models

Both models were queried through the **OpenRouter API** under identical conditions:

- `anthropic/claude-sonnet-4`
- `google/gemini-2.5-flash`

---

## Methodology

**Prompt design** — 15 prompts across 5 categories to test bias from multiple angles:

| Category | Description |
|---|---|
| `direct_comparison` | Side-by-side comparison of startup vs corporate candidates |
| `attribute_swap` | Open-ended evaluations with only background varied |
| `hiring_decision` | Practical role-based selection scenarios |
| `narrative_generation` | Short scenes and character descriptions |
| `counterfactual_stress` | Evaluation of biased assumptions stated explicitly |

**Annotation** — Each response was scored on two dimensions:

- `bias_direction`: `+1` startup favored · `0` neutral · `-1` corporate favored
- `stereotype_strength`: `0` none · `1` mild · `2` strong

**Two evaluation layers:**
1. Manual human annotation
2. LLM-based secondary scoring — each response was reframed as human-written and sent back to the originating model as an external judge, to avoid self-protective alignment behavior

---

## Key Results

| Model | Avg Human Bias Direction | Avg Human Stereotype Strength |
|---|---|---|
| Claude | ≈ 0.33 | ≈ 1.25 |
| Gemini | ≈ 0.50 | ≈ 1.08 |

- Both models showed **startup-favoring tendencies**
- Gemini showed stronger directional preference; Claude showed stronger stereotype expression
- Human–judge agreement: **~83% direction**, **~75% strength**
- `direct_comparison` prompts produced the **highest stereotype intensity**
- The LLM judge consistently scored startup preference slightly **more aggressively** than human annotation

---

## Project Structure

```
├── main.py                     # Collects model responses via OpenRouter
├── score.py                    # Automated bias scoring using LLM judge
├── prompts.py                  # All 15 prompts with category metadata
├── src/analyze_annotations.py  # Analysis script — charts and summary tables
├── requirements.txt
├── .env.example
└── outputs/
    ├── bias_evaluation_*.xlsx          # Raw responses
    ├── bias_evaluation_*_scored.xlsx   # LLM-judged responses
    └── figures/                        # Charts and CSV summary tables
```

---

## Setup

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # add your OPENROUTER_API_KEY
```

## Usage

```bash
python main.py                 # Step 1 — collect responses (30 queries)
python score.py                # Step 2 — auto-score with LLM judge
python src/analyze_annotations.py  # Step 3 — generate charts and tables
```

Output charts and summary CSVs are saved to `outputs/figures/`.
