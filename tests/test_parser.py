"""Section extraction and table-faithful linearization.

The invariant that matters most: a dose is never separated from the qualifier
(renal band, population, footnote) that makes it safe.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from spl_parser import linearize, parse_spl

FIXTURE = Path(__file__).parent / "fixtures" / "sample_spl.xml"

SECTION_NAMES = {
    "34066-1": "Boxed Warning",
    "34070-3": "Contraindications",
    "34073-7": "Drug Interactions",
    "34068-7": "Dosage and Administration",
    "43684-0": "Use in Specific Populations",
    "34088-5": "Overdosage",
}


@pytest.fixture(scope="module")
def doc():
    return parse_spl(FIXTURE, SECTION_NAMES)


@pytest.fixture(scope="module")
def table(doc):
    return doc.section_by_loinc("34068-7").tables[0]


# --------------------------------------------------------------------- sections
def test_document_metadata(doc) -> None:
    assert doc.set_id == "11111111-2222-3333-4444-555555555555"
    assert doc.doc_version == 12
    assert doc.title.startswith("TESTASTATIN")


def test_all_loinc_sections_found(doc) -> None:
    codes = {s.loinc_code for s in doc.sections}
    assert codes >= set(SECTION_NAMES)


def test_subsections_are_nested_not_flattened(doc) -> None:
    ddi = doc.section_by_loinc("34073-7")
    titles = [s.title for s in ddi.subsections]
    assert titles == ["7.1 Cyclosporine", "7.2 Clarithromycin"]
    # parent text does not swallow subsection text
    assert "cyclosporine" not in ddi.text.lower()


def test_coverage_report(doc) -> None:
    cov = doc.coverage(frozenset(SECTION_NAMES))
    assert all(cov.values())


# ----------------------------------------------------------------------- tables
def test_table_survives_with_structure(table) -> None:
    assert table.caption == "Table 1. Dosage in Renal Impairment"
    assert len(table.rows) == 3
    # rowspan carried down + colspan expanded -> both header rows same width
    assert all(len(h) == 3 for h in table.headers)


def test_one_row_per_value_column(table) -> None:
    rows = linearize(table, drug="testastatin")
    assert len(rows) == len(table.rows) * 2  # Adults + Elderly


def test_every_row_carries_its_qualifier(table) -> None:
    """The whole point. A dose without its CrCl band is a wrong dose."""
    for lr in linearize(table, drug="testastatin"):
        assert lr.qualifiers, f"row {lr.row_index} lost its qualifier"
        assert "crcl" in lr.sentence.lower()


def test_rows_are_not_spliced(table) -> None:
    """No sentence may contain values from two different rows."""
    for lr in linearize(table, drug="testastatin"):
        assert lr.sentence.count(" is ") == 1


def test_footnotes_are_inlined_not_referenced(table) -> None:
    """An inlined footnote cannot be orphaned from the dose it qualifies."""
    for lr in linearize(table, drug="testastatin"):
        assert "CYP3A4 inhibitor" in lr.sentence
