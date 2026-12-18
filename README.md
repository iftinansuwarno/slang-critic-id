# SlangCritic-ID

Diagnostic localization evaluation framework for Australian English (AU) slang translated into Indonesian (ID), built on 10 curated instances from *Back to the Outback* with reference translations and Garnida (2014) strategy annotations.

## Repository Structure

- `data/dataset_slang_au_id.json` — Curated AU-to-ID slang dataset with timestamps, scene context, and audit notes.
- `slang_critic.py` — Gemini API evaluator using Pydantic structured outputs (`SlangCritique`).
- `.github/workflows/evaluate.yml` — Manual GitHub Actions workflow (`workflow_dispatch`) that commits generated reports back to the repo.
- `requirements.txt` — Python dependencies (`google-genai`, `pydantic`).
- `outputs/critique_results.json` — Per-item diagnostic scores and evidence (generated after running the workflow).
- `outputs/report.md` — Summary markdown table of scores, verdicts, failure modes, and suggested localizations.

## Evaluation Rubric

Each entry is evaluated across four diagnostics:

- **Cultural Slang Fidelity (`0–5`)** — Captures AU slang nuance and humor without stiff literalism.
- **Contextual Grounding (`0–5`)** — Fits character dynamics, tone, and scene action.
- **Subtitle Register Fit (`0–5`)** — Natural for short subtitles or dialogue without over-explaining.
- **Overall Score (`0–100`)** — Paired with a `verdict`, `failure_mode`, `diagnostic_evidence`, and `suggested_localization_id`.

## Setup & Usage

1. Add `GEMINI_API_KEY` under **Settings → Secrets and variables → Actions → Repository secrets**.
2. Open **Actions → Run SlangCritic-ID → Run workflow**.
3. Inspect the committed results in `outputs/report.md` and `outputs/critique_results.json`.
