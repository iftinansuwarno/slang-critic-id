# SlangCritic-ID

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python&logoColor=white)
![Gemini API](https://img.shields.io/badge/Gemini_API-google--genai-orange?logo=google&logoColor=white)
![Pydantic](https://img.shields.io/badge/Schema-Pydantic-e92063)
![GitHub Actions](https://img.shields.io/badge/Automation-GitHub_Actions-2088FF?logo=githubactions&logoColor=white)

**SlangCritic-ID** is a diagnostic localization evaluation framework for Australian English (AU) slang translated into Indonesian (ID) subtitles. Instead of producing a single opaque quality score, it pinpoints *where* a subtitle breaks down and proposes a sharper, scene-grounded Indonesian alternative.

Built on curated undergraduate translation thesis data from *Back to the Outback* (Chapman, 1994; Garnida, 2014), the pipeline uses the **Gemini API** (`google-genai`) with **Pydantic** structured schemas to generate consistent JSON diagnostics and Markdown reports automatically via **GitHub Actions**.

## Dataset Summary

The active benchmark in `data/dataset_slang_au_id.json` contains **39 curated slang instances** extracted from *Back to the Outback*:

| Slang Type (Chapman, 1994) | Count | Share |
| --- | :---: | :---: |
| **Primary Slang** | 33 | 84.6% |
| **Secondary Slang** | 6 | 15.4% |
| **Total** | **39** | **100%** |

Each entry includes the utterance `id` (with movie timestamp), `slang_term`, `slang_type`, scene `context`, source line (`source_sl`), reference Indonesian subtitle (`target_tl`), `meaning_equivalence`, translation `strategy`, and an `audit_note`.

## Evaluation Rubric

Every subtitle is scored across four diagnostic dimensions:
1. **Cultural Slang Fidelity (`0–5`):** Captures AU slang nuance and humor without stiff literalism.
2. **Contextual Grounding (`0–5`):** Matches character dynamics, tone, and scene action.
3. **Subtitle Register Fit (`0–5`):** Reads naturally for concise dialogue/subtitles without over-explaining.
4. **Overall Score (`0–100`) & Diagnostics:** Outputs a `verdict` (`faithful`, `needs_polish`, `mistranslation`, or `strategy_mismatch`), a `failure_mode` tag, scene-grounded `diagnostic_evidence`, and a `suggested_localization_id`.
