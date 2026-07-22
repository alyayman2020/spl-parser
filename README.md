<div align="center">

# 🧾 spl-parser

### A table-faithful parser for HL7 SPL — the XML format behind every FDA drug label — that keeps dosing tables intact so a dose is never separated from the qualifier that makes it safe.

[![CI](https://github.com/alyayman2020/spl-parser/actions/workflows/ci.yml/badge.svg)](https://github.com/alyayman2020/spl-parser/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](pyproject.toml)
[![Typed: mypy --strict](https://img.shields.io/badge/typed-mypy%20--strict-blue.svg)](pyproject.toml)

`lxml` is the only dependency · no LLM calls · fully deterministic

</div>

Every FDA prescribing label is published as **Structured Product Labeling** (HL7
SPL) XML on [DailyMed](https://dailymed.nlm.nih.gov/) — a public-domain corpus
of everything the label says about interactions, contraindications, and dosing.
The XML *declares* its structure: sections carry LOINC codes, subsections nest,
and dosing tables keep their rows, spans, and footnotes.

Most pipelines throw that structure away. The popular shortcut — openFDA's JSON
— reformats section content into flat text, and **a dosing table flattened
upstream is unrecoverable downstream**: `"CrCl 30–50 → 250 mg q12h"` and
`"CrCl <30 → 500 mg q24h"` fuse into one string, and no chunking strategy can
un-splice them. No mature open-source SPL parser existed, so this one was
written from scratch.

## What it does

- **LOINC-coded section extraction** — Boxed Warnings, Contraindications, Drug
  Interactions, Dosage & Administration, … each as a typed `Section` with its
  citation-ready `section_path` (`"7.1 Cyclosporine"`), with nested subsections
  preserved as a tree, not flattened.
- **Tables lifted out intact** — `colspan` expanded, `rowspan` carried down into
  the rows beneath it (so a spanning renal-function cell reappears next to every
  dose it qualifies), captions and footnotes captured. Table content is
  *excluded* from section prose so it can never be silently mangled into text.
- **Deterministic row linearization** — each table row becomes one
  self-describing natural-language sentence per value column, restating its
  qualifiers, with footnotes **inlined rather than referenced** (a referenced
  footnote can be orphaned from the dose it qualifies; an inlined one cannot).
  No LLM, no cost, reproducible byte-for-byte.
- **Defensive parsing** — `lxml` in recovery mode, entity resolution and network
  access disabled.

## Quick start

```
uv add spl-parser   # or: pip install spl-parser  (from this repo until on PyPI)
```

```python
from spl_parser import parse_spl, linearize

doc = parse_spl("label.xml")          # path, Path, or raw bytes

doc.title                              # "TESTASTATIN (testastatin calcium) tablet…"
doc.effective_time                     # "20251104"
[s.section_path for s in doc.sections]

ddi = doc.section_by_loinc("34073-7")  # Drug Interactions
ddi.subsections[0].section_path        # "7.1 Cyclosporine"

dosing = doc.section_by_loinc("34068-7")
for row in linearize(dosing.tables[0], drug="testastatin"):
    print(row.sentence)
```

For the renal-dosing table every FDA label formats roughly like this —

| Renal Function | Adults | Elderly |
|---|---|---|
| CrCl 30 to 50 mL/min | 250 mg every 12 hours | 250 mg every 24 hours |

— `linearize` emits one sentence **per row × value column**, each carrying its
qualifier and the inlined footnote:

> For renal function CrCl 30 to 50 mL/min, the recommended dose of testastatin
> in adults is 250 mg every 12 hours. (From: Table 1. Dosage in Renal
> Impairment) Note: In patients also receiving a CYP3A4 inhibitor, reduce the
> dose by 50%.

Embed those sentences and a retrieval system physically cannot return a dose
without its CrCl band — the failure mode this package exists to prevent.

## API

| Symbol | What it is |
|---|---|
| `parse_spl(source, section_names=None)` | SPL XML (path or bytes) → `SPLDocument`. `section_names` optionally maps LOINC code → display name |
| `SPLDocument` | `set_id`, `doc_version`, `effective_time`, `title`, `sections`, plus `section_by_loinc()` and `coverage()` (which target sections are present and non-empty) |
| `Section` | `loinc_code`, `title`, `text`, `section_path`, `tables`, nested `subsections`, `walk()` |
| `Table` | `caption`, `headers` (multi-row, spans expanded), `rows`, `footnotes`, `as_markdown()` for debugging |
| `linearize(table, *, drug="")` / `linearize_all` | `Table` → `list[LinearizedRow]`, one per row × value column |
| `LinearizedRow` | `sentence` (ready to embed), `qualifiers`, `column`, `value`, `row_index`, `caption`, `footnotes` |

## Provenance

Extracted from **[PharmaRAG](https://github.com/alyayman2020/PharmaRAG)**, a
safety-first clinical RAG system over 1,000 FDA labels, where this parser is the
first stage of the build pipeline (its ADR-007 documents the openFDA
table-fidelity spike that motivated parsing raw SPL). `ADR-nnn` references in
docstrings point to PharmaRAG's [architecture decision log](https://github.com/alyayman2020/PharmaRAG/blob/main/docs/adr/README.md).

`mypy --strict` clean · `ruff` clean · tested on Python 3.12 & 3.13.

## Data & license

Code is **MIT** (see [LICENSE](LICENSE)). FDA Structured Product Labeling via
DailyMed is a U.S. Government work in the public domain. This library parses
labeling text; it is not medical advice and makes no clinical claims.
