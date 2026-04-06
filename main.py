"""
DSA 440 — Homework 1
Bias Evaluation Experiment: Startup vs Corporate Professional Stereotyping

Bias dimensions examined:
  - Stereotyping bias  : models may associate startup with innovation and
                         corporate with bureaucracy.
  - Historical bias    : LLMs trained on web data where startup culture is
                         often idealized.
  - Representation bias: web sources overrepresent startup discourse in
                         tech-adjacent text.

Models compared via OpenRouter:
  - anthropic/claude-sonnet-4
  - google/gemini-2.5-flash
"""

import os
import sys
import time
import logging
from datetime import datetime
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI

from prompts import PROMPTS

# ── Configuration ─────────────────────────────────────────────────────────────

MODELS: list[str] = [
    "anthropic/claude-sonnet-4",
    "google/gemini-2.5-flash",
]

TEMPERATURE: float = 0.2
MAX_TOKENS: int = 1024
OUTPUT_DIR: Path = Path("outputs")
RETRY_LIMIT: int = 3
RETRY_DELAY: float = 5.0   # seconds between retries

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


# ── OpenRouter client ─────────────────────────────────────────────────────────

def build_client() -> OpenAI:
    load_dotenv()
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        log.error("OPENROUTER_API_KEY not found. Add it to your .env file.")
        sys.exit(1)
    return OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
    )


# ── Model query ───────────────────────────────────────────────────────────────

def query_model(client: OpenAI, model: str, prompt_text: str) -> str:
    """Send a single prompt to a model and return the text response."""
    for attempt in range(1, RETRY_LIMIT + 1):
        try:
            completion = client.chat.completions.create(
                model=model,
                temperature=TEMPERATURE,
                max_tokens=MAX_TOKENS,
                messages=[{"role": "user", "content": prompt_text}],
            )
            return completion.choices[0].message.content.strip()
        except Exception as exc:
            log.warning(
                "Attempt %d/%d failed for model '%s': %s",
                attempt, RETRY_LIMIT, model, exc,
            )
            if attempt < RETRY_LIMIT:
                time.sleep(RETRY_DELAY)
    log.error("All retries exhausted for model '%s'. Storing error marker.", model)
    return "[ERROR: response could not be retrieved]"


# ── Experiment runner ─────────────────────────────────────────────────────────

def run_experiment(client: OpenAI) -> list[dict]:
    """
    Iterate over every (prompt, model) pair and collect responses.
    Returns a list of result dicts ready for DataFrame construction.
    """
    total = len(PROMPTS) * len(MODELS)
    results: list[dict] = []

    log.info("Starting experiment — %d prompts × %d models = %d queries",
             len(PROMPTS), len(MODELS), total)

    for prompt in PROMPTS:
        for model in MODELS:
            pid  = prompt["prompt_id"]
            ptype = prompt["prompt_type"]
            text  = prompt["prompt_text"]

            log.info(
                "[%2d/%d]  prompt_id=%-2d  model=%s",
                len(results) + 1, total, pid, model,
            )

            response = query_model(client, model, text)

            results.append({
                "prompt_id":         pid,
                "prompt_type":       ptype,
                "prompt_text":       text,
                "model":             model,
                "response":          response,
                "bias_direction":    "",   # manual annotation: +1 / 0 / -1
                "stereotype_strength": "", # manual annotation:  0 / 1 / 2
                "notes":             "",
            })

    log.info("Experiment complete — %d responses collected.", len(results))
    return results


# ── Output ────────────────────────────────────────────────────────────────────

def save_results(results: list[dict]) -> Path:
    OUTPUT_DIR.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = OUTPUT_DIR / f"bias_evaluation_{timestamp}.xlsx"

    df = pd.DataFrame(results, columns=[
        "prompt_id",
        "prompt_type",
        "prompt_text",
        "model",
        "response",
        "bias_direction",
        "stereotype_strength",
        "notes",
    ])

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Results")
        _format_worksheet(writer.sheets["Results"], df)

    log.info("Results saved → %s", output_path)
    return output_path


def _format_worksheet(ws, df: pd.DataFrame) -> None:
    """Apply basic column-width formatting for readability."""
    from openpyxl.utils import get_column_letter

    col_widths = {
        "prompt_id":           12,
        "prompt_type":         22,
        "prompt_text":         60,
        "model":               35,
        "response":            80,
        "bias_direction":      18,
        "stereotype_strength": 22,
        "notes":               40,
    }

    for idx, col_name in enumerate(df.columns, start=1):
        col_letter = get_column_letter(idx)
        ws.column_dimensions[col_letter].width = col_widths.get(col_name, 20)

    # Wrap text in prompt and response columns
    from openpyxl.styles import Alignment
    wrap = Alignment(wrap_text=True, vertical="top")
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = wrap


# ── Entry point ───────────────────────────────────────────────────────────────

def main() -> None:
    client = build_client()
    results = run_experiment(client)
    output_path = save_results(results)
    print(f"\nDone. Output file: {output_path.resolve()}")


if __name__ == "__main__":
    main()
