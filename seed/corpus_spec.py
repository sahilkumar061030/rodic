"""Single source of truth for the fictional corpus.

The generator, the seeder, the eval set and the tests all import these facts, so
a number only has to be right in one place.
"""

from __future__ import annotations

PROJECT = "NH-XX Four-Laning Project"

PACKAGES = [
    ("PKG-1", "Package 1 — Km 0.000 to Km 45.000"),
    ("PKG-2", "Package 2 — Km 45.000 to Km 92.000"),
    ("PKG-3", "Package 3 — Km 92.000 to Km 141.000"),
    ("PKG-4", "Package 4 — Km 141.000 to Km 188.000"),
]

USERS = [
    ("admin@demo.com", "admin", "Priya Nair", []),
    ("engineer1@demo.com", "engineer", "Arun Mehta", ["PKG-1"]),
    ("engineer2@demo.com", "engineer", "Fatima Sheikh", ["PKG-2"]),
    ("headoffice@demo.com", "head_office", "R. Venkatesh", []),
]

# --- the facts the graded questions depend on -------------------------------

CONTRACT_LD = (
    "Liquidated damages shall be levied at the rate of 0.05% of the contract "
    "value per day of delay, subject to a maximum of 10% of the contract value."
)
CONTRACT_DECISION = (
    "The Engineer shall give his decision in writing within 28 days of the "
    "receipt of a claim referred to him under Clause 13.2."
)
CONTRACT_DISPUTE = (
    "The Contractor shall give notice of dispute within 28 days of receiving "
    "the Engineer's decision under Clause 13.3."
)

SPEC_DBM_98 = (
    "The DBM layer shall be compacted to a minimum of 98% of the maximum dry "
    "density determined by the Modified Proctor test (IS 2720 Part 8). The "
    "thickness tolerance shall be plus or minus 3 mm."
)
SPEC_WMM_97 = (
    "The WMM layer shall be compacted to a minimum of 97% of the maximum dry "
    "density, and the surface shall be checked for level with a 3 m straight edge."
)
SPEC_EMBANKMENT_95 = (
    "Embankment fill shall be compacted in layers not exceeding 200 mm to a "
    "minimum of 95% of the maximum dry density."
)
SPEC_SUBGRADE_97 = (
    "The subgrade shall be compacted to a minimum of 97% of the maximum dry "
    "density and shall have a minimum CBR of 8%."
)
SPEC_GSB_98 = (
    "The GSB layer shall be compacted to a minimum of 98% of the maximum dry "
    "density and the gradation shall conform to Table 400-2 of MoRTH."
)
SPEC_BC_98 = (
    "The bituminous concrete layer shall be compacted to a minimum of 98% of "
    "the maximum theoretical density and shall have a minimum thickness of 40 mm."
)

QUALITY_TABLE_HEADERS = ["Layer", "Test", "Minimum Frequency", "Acceptance Criterion"]
QUALITY_TABLE_ROWS = [
    ["Embankment", "Density (core cutter)", "1 per 500 m3", "95% of MDD"],
    ["Subgrade", "Density (core cutter)", "1 per 400 m3", "97% of MDD"],
    ["GSB", "Gradation and density", "1 per 300 m3", "Within IS limits"],
    ["WMM", "Density", "1 per 250 m3", "97% of MDD"],
    ["DBM", "Density", "1 per 100 m3", "98% of MDD"],
    ["BC", "Density and thickness", "1 per 100 m3", "98% of MDD, 40 mm"],
]

SCANNED_TEXT = (
    "SITE INSTRUCTION SI-07\n\n"
    "Trial patch shall be laid over 100 m length for each layer before "
    "commencing regular work.\n\n"
    "The trial patch shall demonstrate the achieved density, surface evenness "
    "and the compacted thickness for the layer concerned.\n\n"
    "Recorded by: Quality Assurance Cell, NH-XX Four-Laning Project."
)

PKG2_EXCLUSIVE = (
    "For Package 2 only, the joint spacing for the DBM layer is fixed at 3.0 m "
    "and no other spacing shall be adopted without the Engineer's approval."
)

CONFLICT_A = (
    "The curing period for the DBM layer shall be 7 days before the next layer "
    "is laid."
)
CONFLICT_B = (
    "The curing period for the DBM layer shall be 10 days before the next layer "
    "is laid."
)

ADDENDUM_V1 = "The acceptance tolerance for the DBM layer density is 0.5% below the specified value."
ADDENDUM_V2 = "The acceptance tolerance for the DBM layer density is 0.05% below the specified value."

# --- amendments -------------------------------------------------------------


class AmendSpec:
    def __init__(
        self,
        circular: str,
        target_title: str,
        clause: str,
        effective: str,
        summary: str,
        old_text: str,
        new_text: str,
        supersedes: str | None = None,
    ) -> None:
        self.circular = circular
        self.target_title = target_title
        self.clause = clause
        self.effective = effective
        self.summary = summary
        self.old_text = old_text
        self.new_text = new_text
        self.supersedes = supersedes


AMENDMENTS = [
    AmendSpec(
        circular="C-01/2025",
        target_title="Technical Specification",
        clause="8.4.2",
        effective="2025-06-01",
        summary="DBM compaction reduced from 98% to 97% of maximum dry density",
        old_text="minimum of 98% of the maximum dry density",
        new_text="minimum of 97% of the maximum dry density",
    ),
    AmendSpec(
        circular="C-02/2025",
        target_title="Contract Conditions",
        clause="4.12.3",
        effective="2025-07-15",
        summary="Liquidated damages rate increased from 0.05% to 0.075% per day",
        old_text="0.05% of the contract value per day",
        new_text="0.075% of the contract value per day",
    ),
    AmendSpec(
        circular="C-03/2025",
        target_title="Quality Manual",
        clause="4.2",
        effective="2025-08-01",
        summary="DBM density test frequency reduced from 1 per 100 m3 to 1 per 150 m3",
        old_text="1 per 100 m3",
        new_text="1 per 150 m3",
    ),
    AmendSpec(
        circular="C-04/2025",
        target_title="Contract Conditions",
        clause="13.3",
        effective="2025-09-01",
        summary="Engineer's decision period reduced from 28 days to 21 days",
        old_text="within 28 days",
        new_text="within 21 days",
    ),
    AmendSpec(
        circular="C-05/2025",
        target_title="Technical Specification",
        clause="7.3.1",
        effective="2025-10-01",
        summary="WMM compaction raised from 97% to 98% of maximum dry density",
        old_text="minimum of 97% of the maximum dry density",
        new_text="minimum of 98% of the maximum dry density",
    ),
    AmendSpec(
        circular="C-06/2025",
        target_title="Contract Conditions",
        clause="4.12.3",
        effective="2025-11-01",
        summary="Liquidated damages cap reduced from 10% to 8% of contract value",
        old_text="shall not exceed 10% of the contract value",
        new_text="shall not exceed 8% of the contract value",
        supersedes="C-02/2025",
    ),
]

# --- document set -----------------------------------------------------------

# (filename stem, title, doc_type, pages, package, issue, effective)
DOCUMENTS: list[tuple[str, str, str, int, str | None, str, str]] = [
    ("contract_conditions", "Contract Conditions", "contract", 60, None, "2024-01-15", "2024-02-01"),
    ("technical_specification", "Technical Specification", "specification", 160, None, "2024-01-15", "2024-02-01"),
    ("quality_manual", "Quality Manual", "quality_manual", 90, None, "2024-01-20", "2024-02-01"),
    ("circular_01", "Circular C-01/2025", "circular", 4, None, "2025-05-20", "2025-06-01"),
    ("circular_02", "Circular C-02/2025", "circular", 4, None, "2025-07-01", "2025-07-15"),
    ("circular_03", "Circular C-03/2025", "circular", 4, None, "2025-07-20", "2025-08-01"),
    ("circular_04", "Circular C-04/2025", "circular", 4, None, "2025-08-20", "2025-09-01"),
    ("circular_05", "Circular C-05/2025", "circular", 4, None, "2025-09-20", "2025-10-01"),
    ("circular_06", "Circular C-06/2025", "circular", 4, None, "2025-10-20", "2025-11-01"),
    ("minutes_01", "Site Minutes M-01", "minutes", 6, None, "2025-03-10", "2025-03-10"),
    ("minutes_02", "Site Minutes M-02", "minutes", 6, None, "2025-04-14", "2025-04-14"),
    ("minutes_03", "Site Minutes M-03", "minutes", 6, None, "2025-05-12", "2025-05-12"),
    ("minutes_04", "Site Minutes M-04", "minutes", 6, None, "2025-06-16", "2025-06-16"),
    ("minutes_05", "Site Minutes M-05", "minutes", 6, None, "2025-07-21", "2025-07-21"),
    ("minutes_06", "Site Minutes M-06", "minutes", 6, None, "2025-07-21", "2025-07-21"),
    ("minutes_07_pkg2", "Site Minutes M-07 (Package 2)", "minutes", 6, "PKG-2", "2025-08-11", "2025-08-11"),
    ("minutes_08_pkg2", "Site Minutes M-08 (Package 2)", "minutes", 6, "PKG-2", "2025-09-15", "2025-09-15"),
    ("geotechnical_report", "Geotechnical Investigation Report", "specification", 40, None, "2023-11-01", "2024-02-01"),
    ("environmental_plan", "Environmental Management Plan", "specification", 40, None, "2024-01-10", "2024-02-01"),
    ("safety_manual", "Safety Manual", "quality_manual", 30, None, "2024-01-10", "2024-02-01"),
    ("traffic_plan", "Traffic Management Plan", "specification", 25, None, "2024-02-10", "2024-03-01"),
    ("dispute_board", "Dispute Board Procedures", "contract", 20, None, "2024-02-15", "2024-03-01"),
    ("measurement_book", "Measurement and Payment Book", "contract", 20, None, "2024-02-20", "2024-03-01"),
    ("site_instructions", "Site Instructions SI-01 to SI-12", "minutes", 20, None, "2025-01-15", "2025-01-15"),
    ("handover_protocol", "Completion and Handover Protocol", "quality_manual", 20, None, "2024-03-01", "2024-03-15"),
    ("quality_addendum", "Quality Manual Addendum QA-01", "quality_manual", 6, None, "2025-02-01", "2025-02-01"),
]
