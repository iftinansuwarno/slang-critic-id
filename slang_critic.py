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


class SlangCritique(BaseModel):
    cultural_slang_fidelity: int = Field(ge=0, le=5)
    contextual_grounding: int = Field(ge=0, le=5)
    subtitle_register_fit: int = Field(ge=0, le=5)
    overall_score: int = Field(ge=0, le=100)
    verdict: Literal["faithful", "needs_polish", "mistranslation", "strategy_mismatch"]
    failure_mode: str
    diagnostic_evidence: str
    suggested_localization_id: str


def evaluate_item(item: dict) -> dict:
    prompt = f"""
    You are SlangCritic-ID, a diagnostic localization evaluator for Australian English (AU) slang
    translated into Indonesian (ID), inspired by human-calibrated evaluation frameworks.

    Item:
    - ID: {item['id']} ({item.get('timestamp', item['id'].split('/')[-1])})
    - Slang term: {item.get('slang_term', item.get('sl_term', ''))} ({item.get('slang_type', item.get('chapman_type', ''))})
    - Source text (EN): {item.get('source_sl', item.get('sl_text', ''))}
    - Scene context: {item.get('context', item.get('scene_context', ''))}
    - Reference translation (ID): {item.get('target_tl', item.get('tl_reference', ''))}
    - Original Garnida tag: {item.get('strategy', item.get('garnida_tag_original', ''))}
    - Thesis audit note: {item.get('audit_note', '')}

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
            return {"id": item["id"], "sl_term": item["sl_term"], **parsed}
        except APIError as e:
            if attempt == 3:
                return {
                    "id": item["id"],
                    "sl_term": item["sl_term"],
                    "error": str(e),
                }
            time.sleep(attempt * 8)


def main():
    with open("data/dataset_slang_au_id.json", "r", encoding="utf-8") as f:
        items = json.load(f)

    results = [evaluate_item(item) for item in items]
    os.makedirs("outputs", exist_ok=True)

    with open("outputs/critique_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    valid = [r for r in results if "overall_score" in r]
    avg_score = sum(r["overall_score"] for r in valid) / len(valid) if valid else 0
    stamp = datetime.now().strftime("%Y-%m-%d")

    lines = [
        f"# SlangCritic-ID Report ({stamp})",
        f"- Evaluated items: **{len(valid)}/{len(results)}**",
        f"- Average score: **{avg_score:.1f}/100**\n",
        "| ID | Term | Score | Verdict | Failure Mode | Suggested ID |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in results:
        if "overall_score" in r:
            lines.append(
                f"| {r['id']} | {r['sl_term']} | {r['overall_score']} | {r['verdict']} | "
                f"`{r['failure_mode']}` | {r['suggested_localization_id']} |"
            )
        else:
            lines.append(f"| {r['id']} | {r['sl_term']} | ERR | error | `api_error` | - |")

    with open("outputs/report.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"Done. Avg score: {avg_score:.1f}/100")


if __name__ == "__main__":
    main()
