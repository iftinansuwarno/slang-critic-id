import argparse
import json
import os
import time
from datetime import datetime
from typing import Literal
from google import genai
from google.genai.errors import APIError
from pydantic import BaseModel, Field

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
client = genai.Client(api_key=GEMINI_API_KEY)

OUTPUT_JSON_PATH = "outputs/critique_results.json"
OUTPUT_REPORT_PATH = "outputs/report.md"


class SlangCritique(BaseModel):
    cultural_slang_fidelity: int = Field(ge=0, le=5)
    contextual_grounding: int = Field(ge=0, le=5)
    subtitle_register_fit: int = Field(ge=0, le=5)
    overall_score: int = Field(ge=0, le=100)
    verdict: Literal["faithful", "needs_polish", "mistranslation", "strategy_mismatch"]
    failure_mode: str
    diagnostic_evidence: str
    suggested_localization_id: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run SlangCritic-ID diagnostic evaluation.")
    parser.add_argument(
        "--max-items",
        type=int,
        default=None,
        help="Maximum number of new/retried items to evaluate in this run (0 or omitted = no limit).",
    )
    return parser.parse_args()


def _get_slang_term(item: dict) -> str:
    return item.get("slang_term") or item.get("sl_term") or ""


def load_existing_results(path: str) -> dict[str, dict]:
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            return {}
        return {str(row["id"]): row for row in data if isinstance(row, dict) and "id" in row}
    except (json.JSONDecodeError, OSError):
        return {}


def save_results_json(path: str, results: list[dict]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)


def evaluate_item(item: dict) -> dict:
    slang_term = _get_slang_term(item)
    slang_type = item.get("slang_type") or item.get("chapman_type") or ""
    source_text = item.get("source_sl") or item.get("sl_text") or ""
    scene_context = item.get("context") or item.get("scene_context") or ""
    reference_tl = item.get("target_tl") or item.get("tl_reference") or ""
    strategy_tag = item.get("strategy") or item.get("garnida_tag_original") or ""
    timestamp_label = item.get("timestamp") or str(item.get("id", "")).split("/")[-1]

    prompt = f"""
    You are SlangCritic-ID, a diagnostic localization evaluator for Australian English (AU) slang
    translated into Indonesian (ID), inspired by human-calibrated evaluation frameworks.

    Item:
- ID: {item.get("id", "")} ({timestamp_label})
- Slang term: {slang_term} ({slang_type})
- Source text (EN): {source_text}
- Scene context: {scene_context}
- Reference translation (ID): {reference_tl}
- Original Garnida tag: {strategy_tag}
- Thesis audit note: {item.get("audit_note", "")}

    Evaluate the reference translation using these 4 diagnostic criteria:
1. cultural_slang_fidelity (0-5): Captures AU slang nuance/humor without stiff literalism.
2. contextual_grounding (0-5): Matches character dynamics, tone, and scene action.
3. subtitle_register_fit (0-5): Natural for short subtitles/dialogue without over-explaining.
4. overall_score (0-100), verdict, failure_mode (short snake_case),
       diagnostic_evidence (1 concise sentence grounded in the scene/text),
       and suggested_localization_id (a sharper Indonesian subtitle alternative).
    """

    for attempt in range(1, 4):
        time.sleep(5)
        try:
            res = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config={
                    "response_mime_type": "application/json",
                    "response_schema": SlangCritique,
                },
            )
            parsed = SlangCritique.model_validate_json(res.text).model_dump()
            return {"id": item.get("id", ""), "sl_term": slang_term, **parsed}
        except APIError as e:
            if attempt == 3:
                return {
                    "id": item.get("id", ""),
                    "sl_term": slang_term,
                    "error": str(e),
                }
            time.sleep(attempt * 8)


def main():
    args = parse_args()
    env_max = os.environ.get("MAX_ITEMS")
    max_items = args.max_items
    if max_items is None and env_max:
        try:
            max_items = int(env_max)
        except ValueError:
            max_items = None
    if max_items is not None and max_items <= 0:
        max_items = None

    with open("data/dataset_slang_au_id.json", "r", encoding="utf-8") as f:
        items = json.load(f)

    existing_by_id = load_existing_results(OUTPUT_JSON_PATH)
    results: list[dict] = []
    skipped = 0
    evaluated = 0
    deferred = 0
    batch_cap_reached = False

    for item in items:
        item_id = str(item.get("id", ""))
        cached = existing_by_id.get(item_id)
        if cached and "overall_score" in cached:
            results.append(cached)
            skipped += 1
            continue

        if max_items is not None and evaluated >= max_items:
            batch_cap_reached = True
            deferred += 1
            if cached:
                results.append(cached)
            continue

        evaluated_row = evaluate_item(item)
        results.append(evaluated_row)
        evaluated += 1
        existing_by_id[item_id] = evaluated_row
        save_results_json(OUTPUT_JSON_PATH, results)

    dataset_ids = {str(item.get("id", "")) for item in items}
    for old_id, old_row in existing_by_id.items():
        if old_id not in dataset_ids:
            results.append(old_row)

    save_results_json(OUTPUT_JSON_PATH, results)

    valid = [r for r in results if "overall_score" in r]
    avg_score = sum(r["overall_score"] for r in valid) / len(valid) if valid else 0
    stamp = datetime.now().strftime("%Y-%m-%d")

    lines = [
        f"# SlangCritic-ID Report ({stamp})",
        (
            f"- Evaluated items: **{len(valid)}/{len(results)}** "
            f"(skipped: {skipped}, new/retried: {evaluated}, remaining/deferred: {deferred})"
        ),
        f"- Average score: **{avg_score:.1f}/100**\n",
        "| ID | Term | Score | Verdict | Failure Mode | Suggested ID |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in results:
        term = str(r.get("sl_term", "")).replace("|", "\\|")
        item_id = str(r.get("id", "")).replace("|", "\\|")
        if "overall_score" in r:
            suggested = str(r.get("suggested_localization_id", "")).replace("|", "\\|")
            failure = str(r.get("failure_mode", "")).replace("|", "\\|")
            lines.append(
                f"| {item_id} | {term} | {r['overall_score']} | {r['verdict']} | "
                f"`{failure}` | {suggested} |"
            )
        else:
            lines.append(f"| {item_id} | {term} | ERR | error | `api_error` | - |")

    os.makedirs(os.path.dirname(OUTPUT_REPORT_PATH), exist_ok=True)
    with open(OUTPUT_REPORT_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    cap_note = " (batch limit reached)" if batch_cap_reached else ""
    print(
        f"Done{cap_note}. Skipped: {skipped}, Evaluated: {evaluated}, "
        f"Remaining/Deferred: {deferred}, Avg score: {avg_score:.1f}/100"
    )


if __name__ == "__main__":
    main()
