"""spl-parser — HL7 SPL (FDA Structured Product Labeling) XML extraction.

No mature open-source SPL parser exists, so this is written from scratch:
LOINC-coded section extraction with nested subsections, tables lifted out
intact (colspan/rowspan expanded, footnotes captured), and deterministic
table-row linearization that never separates a dose from its qualifier.

Extracted from the PharmaRAG project (ADR-010); ADR-nnn references in
docstrings point to PharmaRAG's architecture decision log.
"""

from spl_parser.models import Section, SPLDocument, Table
from spl_parser.sections import parse_spl
from spl_parser.tables import LinearizedRow, linearize, linearize_all

__all__ = [
    "LinearizedRow",
    "SPLDocument",
    "Section",
    "Table",
    "linearize",
    "linearize_all",
    "parse_spl",
]
__version__ = "0.1.0"
