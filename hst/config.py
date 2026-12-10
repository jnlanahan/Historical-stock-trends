"""Settings shared by every pipeline step."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW = DATA / "raw"            # HTTP cache, never committed
SECTIONS = DATA / "sections"  # extracted 10-K sections (gzip text), never committed
DERIVED = DATA / "derived"    # structured outputs, committed

# SEC asks automated clients to identify themselves in the User-Agent.
# The default is a generic project name. Set SEC_USER_AGENT (for example as a
# GitHub Actions repository variable) to use your own name and contact address.
SEC_USER_AGENT = os.environ.get(
    "SEC_USER_AGENT",
    "historical-stock-trends research pipeline (open-source, non-commercial)",
)
SEC_MAX_RPS = float(os.environ.get("SEC_MAX_RPS", "8"))  # SEC limit is 10/s

# First-sample settings
UNIVERSE_FLOAT_FRAME = os.environ.get("UNIVERSE_FLOAT_FRAME", "CY2013Q2I")
UNIVERSE_MIN_FLOAT = float(os.environ.get("UNIVERSE_MIN_FLOAT", "2e9"))
SAMPLE_SIZE = int(os.environ.get("SAMPLE_SIZE", "150"))
SAMPLE_SEED = int(os.environ.get("SAMPLE_SEED", "20261209"))
FIRST_FISCAL_YEAR = int(os.environ.get("FIRST_FISCAL_YEAR", "2012"))
LAST_FISCAL_YEAR = int(os.environ.get("LAST_FISCAL_YEAR", "2025"))

# Where 10-K text comes from: "sec" (EDGAR archive), "hf" (EDGAR-CORPUS on
# Hugging Face, filings up to 2020), "both" (EDGAR-CORPUS where it has the
# filing, SEC otherwise) or "auto" (both, or hf alone if the SEC refuses).
TEXT_SOURCE = os.environ.get("TEXT_SOURCE", "auto")

for p in (RAW, SECTIONS, DERIVED):
    p.mkdir(parents=True, exist_ok=True)
