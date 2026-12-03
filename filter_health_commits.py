#!/usr/bin/env python3
"""Filter AIDev commit messages for healthcare/medical-domain content.

Data source: the AIDev dataset (Li, Zhang & Hassan, 2025,
https://arxiv.org/abs/2507.15003), specifically `pr_commits.parquet`
(https://huggingface.co/datasets/hao-li/AIDev). That file is not bundled
here; download it yourself and point this script at it.
"""
import argparse
import re
import sys

import pandas as pd

# Core query terms (plus morphological variants), matched case-insensitively
# with word-boundary anchors.
CORE_TERMS = r"health\w*|medical\w*|fhir|ehr"

# Companion terms that catch healthcare/medical-domain work which would not
# literally contain one of the core words.
DOMAIN_TERMS = (
    r"medical\w*|healthcare|hipaa|patients?|pharma\w*|dicom|emr|fhir|hl7|"
    r"telehealth|telemedicine|physician\w*|hospital\w*|ambulatory|"
    r"prescription\w*|medicare|medicaid|electronic health record\w*|"
    r"electronic medical record\w*|hie\b|snomed|loinc"
)

# Terms that looked promising but were confirmed, on manual review of this
# dataset, to be false positives unrelated to healthcare:
#   - diagnos*: compiler/IDE "diagnostics" (Roslyn, TypeScript, etc.)
#   - CDC: "Change Data Capture" (database replication), not the agency
#   - PHI: the "Phi" LLM model family and unrelated tokens, not Protected
#     Health Information
# They are intentionally excluded from DOMAIN_TERMS above.

CORE_PATTERN = re.compile(rf"\b({CORE_TERMS})\b", re.IGNORECASE)
DOMAIN_PATTERN = re.compile(rf"\b({DOMAIN_TERMS})\b", re.IGNORECASE)
GENERIC_HEALTH_PATTERN = re.compile(r"\bhealth\w*\b", re.IGNORECASE)


def classify(messages: pd.Series) -> pd.DataFrame:
    """Split commit messages into healthcare/medical-domain vs. generic
    "health check" (infrastructure) matches, and report FHIR/EHR hits.
    """
    messages = messages.fillna("")

    domain_mask = messages.apply(lambda m: bool(DOMAIN_PATTERN.search(m)))
    generic_mask = messages.apply(
        lambda m: bool(GENERIC_HEALTH_PATTERN.search(m))
    ) & ~domain_mask

    domain = messages[domain_mask].to_frame("message")
    domain["matched_terms"] = domain["message"].apply(
        lambda m: ", ".join(sorted(set(x.lower() for x in DOMAIN_PATTERN.findall(m))))
    )

    generic = messages[generic_mask].to_frame("message")

    return domain, generic


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "commits_parquet",
        help="Path to AIDev's pr_commits.parquet",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="healthcare_domain_commits.csv",
        help="Where to write the filtered healthcare/medical-domain commits",
    )
    args = parser.parse_args()

    df = pd.read_parquet(args.commits_parquet)
    if "message" not in df.columns:
        sys.exit("expected a 'message' column in the commits parquet file")

    domain_df, generic_df = classify(df["message"])

    fhir_count = df["message"].fillna("").str.contains(r"\bfhir\b", case=False, regex=True).sum()
    ehr_count = df["message"].fillna("").str.contains(r"\behr\b", case=False, regex=True).sum()

    result = df.loc[domain_df.index].copy()
    result["matched_terms"] = domain_df["matched_terms"]
    result.to_csv(args.output, index=False)

    print(f"total commits scanned: {len(df)}")
    print(f"healthcare/medical-domain commits: {len(domain_df)} ({domain_df.index.map(df['pr_id']).nunique()} PRs)")
    print(f"generic infrastructure 'health check' commits (excluded): {len(generic_df)}")
    print(f"FHIR mentions: {fhir_count}")
    print(f"EHR mentions: {ehr_count}")
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
