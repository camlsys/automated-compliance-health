# automated-compliance-health

Filters AI coding agent commits (Claude Code, OpenAI Codex, GitHub Copilot,
Cursor, Devin) from the [AIDev dataset](https://huggingface.co/datasets/hao-li/AIDev)
for healthcare/medical-domain content, including FHIR and EHR mentions.

## Data source

This repo does not bundle the dataset. Download `pr_commits.parquet` from
the AIDev dataset on HuggingFace:

```python
import pandas as pd
df = pd.read_parquet("hf://datasets/hao-li/AIDev/pr_commits.parquet")
df.to_parquet("pr_commits.parquet")
```

or via `huggingface_hub`:

```bash
pip install huggingface_hub
python3 -c "from huggingface_hub import hf_hub_download; print(hf_hub_download(repo_id='hao-li/AIDev', filename='pr_commits.parquet', repo_type='dataset'))"
```

The dataset accompanies: Li, Zhang & Hassan, *"The Rise of AI Teammates in
Software Engineering (SE) 3.0: How Autonomous Coding Agents Are Reshaping
Software Engineering"* (2025), [arXiv:2507.15003](https://arxiv.org/abs/2507.15003).

## Usage

```bash
pip install pandas pyarrow
python3 filter_health_commits.py pr_commits.parquet -o healthcare_domain_commits.csv
```

Prints a summary (total commits scanned, healthcare/medical-domain commit
and PR counts, FHIR/EHR mention counts) and writes the matching commits to
the output CSV.

## Methodology

Commit messages are matched case-insensitively with word-boundary anchors
against two term sets:

1. **Core terms**: `health`, `medical`, `FHIR`, `EHR` (and morphological
   variants, e.g. `healthcare`, `healthy`).
2. **Widened companion terms**, to catch healthcare/medical-domain work that
   wouldn't literally contain a core word: `HIPAA`, `patient(s)`, `pharma*`,
   `DICOM`, `EMR`, `physician`, `hospital`, `telehealth`/`telemedicine`,
   `Medicare`, `Medicaid`, `HL7`, `SNOMED`, `LOINC`.

Commits that match only generic software "health check" terminology (e.g.
`healthcheck`, a `/health` endpoint, `HealthMonitor`) with no accompanying
domain term are excluded as infrastructure noise, not healthcare/medical
content.

Three candidate terms were tested and dropped after manual review found
them to be pure false positives in this dataset:

- `diagnos*` — compiler/IDE "diagnostics" (Roslyn, TypeScript, etc.), never
  medical diagnosis
- `CDC` — "Change Data Capture" (database replication), never the agency
- `PHI` — the `Phi` LLM model family and unrelated tokens, never Protected
  Health Information

## Results (reference run)

On the AIDev `pr_commits.parquet` snapshot used for this analysis
(88,576 commits across 33,580 pull requests):

| Query | Commits | PRs |
|---|---|---|
| Core terms only, healthcare/medical-domain (excl. generic health-checks) | 9 | 8 |
| Widened query, healthcare/medical-domain | 104 | 78 |
| FHIR | 0 | 0 |
| EHR | 0 | 0 |

88 of the 104 widened-query commits came from a single repository,
[`hmislk/hmis`](https://github.com/hmislk/hmis), an open-source Hospital
Information Management System — identified directly from the AIDev commit
messages themselves (e.g. a merge commit naming
`https://github.com/hmislk/hmis.git`), not from an external lookup.

## Limitations

This only scans commit *messages*, not diffs — an agentic change to
healthcare-related code that isn't described in its commit message (or that
uses domain terminology only in code, e.g. importing a FHIR client library)
won't be caught. `pr_commits.parquet` has no per-commit agent label; to
attribute commits to a specific coding agent, join on `pr_id` against
AIDev's `pull_request.parquet`.
