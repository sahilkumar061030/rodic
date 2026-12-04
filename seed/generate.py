"""Deterministic PDF corpus generator.

Every document is built from `corpus_spec`, so the facts the eval asks about
are the facts the PDFs contain. Two pages are rendered as images (no text
layer) to exercise OCR, and the quality manual carries real ruled tables so
PyMuPDF's table detection has something to find.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

from seed import corpus_spec as S

MX = 20 * mm
RIGHT = A4[0] - MX
TOP = A4[1] - 25 * mm
BOTTOM = 20 * mm

FILLER = [
    "The Contractor shall maintain registers, test reports and measurement records in the format approved by the Engineer, and shall make them available for inspection at all reasonable times.",
    "All materials shall be procured from sources approved in writing by the Engineer before delivery to site, and each consignment shall be accompanied by a test certificate.",
    "The Engineer may inspect the works at any stage. Work covered without inspection may be opened up at the Contractor's cost if the Engineer so directs.",
    "Where the Specification refers to an Indian Standard, the latest revision in force on the date of the notice to proceed shall apply unless otherwise stated.",
    "The Contractor shall submit a quality plan for each activity not less than seven days before the activity is scheduled to begin.",
    "Tolerances on line and level shall be verified by the Contractor's survey team and recorded on the approved checklist before the following layer is placed.",
    "Any deviation from the approved method statement requires a revised method statement and the Engineer's written acceptance before the work continues.",
    "The Contractor shall ensure that all personnel on site hold valid identity cards and, where required, safety training certification.",
    "Records of all calibration certificates for testing equipment shall be maintained and renewed before expiry.",
    "The Employer shall respond to a written request for information within fourteen days of receipt.",
]


@dataclass
class GeneratedDoc:
    path: Path
    title: str
    doc_type: str
    pages: int
    package_code: str | None
    issue_date: str
    effective_date: str
    clause_index: dict[str, str] = field(default_factory=dict)


def _wrap(text: str, font: str, size: float, width: float) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if stringWidth(candidate, font, size) <= width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or [""]


class Doc:
    def __init__(self, path: Path, title: str) -> None:
        self.path = path
        self.title = title
        self.c = canvas.Canvas(str(path), pagesize=A4)
        self.c.setTitle(title)
        self.c.setAuthor(S.PROJECT)
        self.page = 0
        self.y = 0.0
        self.clause_index: dict[str, str] = {}
        self._new_page()

    # -- page furniture ---------------------------------------------------
    def _new_page(self) -> None:
        if self.page:
            self.c.showPage()
        self.page += 1
        self.y = TOP
        self.c.setFont("Helvetica-Bold", 8)
        self.c.drawString(MX, A4[1] - 16 * mm, self.title)
        self.c.setFont("Helvetica", 7)
        self.c.drawRightString(RIGHT, A4[1] - 16 * mm, S.PROJECT)
        self.c.setLineWidth(0.4)
        self.c.line(MX, A4[1] - 18 * mm, RIGHT, A4[1] - 18 * mm)
        self.c.setFont("Helvetica", 7)
        self.c.drawCentredString(A4[0] / 2, 12 * mm, f"Page {self.page}")

    def _need(self, height: float) -> None:
        if self.y - height < BOTTOM:
            self._new_page()

    # -- content ----------------------------------------------------------
    def heading(self, text: str) -> None:
        self._need(22)
        self.c.setFont("Helvetica-Bold", 12)
        self.c.drawString(MX, self.y, text)
        self.y -= 18

    def para(self, text: str, *, indent: float = 0, size: float = 9, bold: bool = False) -> None:
        font = "Helvetica-Bold" if bold else "Helvetica"
        leading = size + 3.5
        lines = _wrap(text, font, size, RIGHT - MX - indent)
        self._need(len(lines) * leading + 4)
        self.c.setFont(font, size)
        for line in lines:
            self.c.drawString(MX + indent, self.y, line)
            self.y -= leading
        self.y -= 4

    def clause(self, number: str, heading: str, body: str) -> None:
        self._need(24)
        self.c.setFont("Helvetica-Bold", 9)
        self.c.drawString(MX, self.y, f"{number}   {heading}")
        self.y -= 13
        self.clause_index[number] = heading
        self.para(body, indent=14)

    def table(self, headers: list[str], rows: list[list[str]], caption: str = "") -> None:
        width = RIGHT - MX
        cols = len(headers)
        weights = [1.6, 2.0, 1.4, 1.6] if cols == 4 else [1] * cols
        total = sum(weights)
        widths = [width * w / total for w in weights]
        row_h = 15
        height = row_h * (len(rows) + 1) + (14 if caption else 0) + 10
        self._need(height)

        if caption:
            self.c.setFont("Helvetica-Bold", 8.5)
            self.c.drawString(MX, self.y, caption)
            self.y -= 12

        x = MX
        self.c.setFont("Helvetica-Bold", 7.5)
        self.c.setLineWidth(0.5)
        for index, header in enumerate(headers):
            self.c.rect(x, self.y - row_h, widths[index], row_h)
            self.c.drawString(x + 3, self.y - row_h + 5, header[:34])
            x += widths[index]
        self.y -= row_h

        self.c.setFont("Helvetica", 7.5)
        for row in rows:
            x = MX
            for index, cell in enumerate(row):
                self.c.rect(x, self.y - row_h, widths[index], row_h)
                self.c.drawString(x + 3, self.y - row_h + 5, str(cell)[:34])
                x += widths[index]
            self.y -= row_h

        self.y -= 10

    def image_page(self, image_path: Path) -> None:
        if self.page:
            self.c.showPage()
        self.page += 1
        self.c.drawImage(
            str(image_path), 0, 0, width=A4[0], height=A4[1], preserveAspectRatio=False
        )
        self.c.setFont("Helvetica", 7)
        self.c.drawCentredString(A4[0] / 2, 12 * mm, f"Page {self.page}")

    def fill_to(self, target_pages: int, prefix: str = "9") -> None:
        counter = 0
        while self.page < target_pages:
            counter += 1
            number = f"{prefix}.{counter}"
            self.clause(
                number,
                "General provisions" if counter % 2 else "Records and reporting",
                FILLER[counter % len(FILLER)],
            )

    def save(self) -> int:
        self.c.save()
        return self.page


def _scanned_image(path: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (1240, 1754), "white")
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 34)
        heading = ImageFont.truetype("DejaVuSans-Bold.ttf", 42)
    except OSError:  # pragma: no cover - font bundle missing
        font = ImageFont.load_default()
        heading = font

    lines = S.SCANNED_TEXT.split("\n")
    y = 160
    for index, line in enumerate(lines):
        draw.text((110, y), line, fill="black", font=heading if index == 0 else font)
        y += 62 if index == 0 else 52
    image.save(path, "PNG")


def _contract(out: Path) -> GeneratedDoc:
    doc = Doc(out, "Contract Conditions")
    doc.heading("Conditions of Contract")
    doc.para(
        "These Conditions form part of the Contract between the Employer and the "
        "Contractor for the construction of the NH-XX four-laning project."
    )
    doc.clause("1.1", "Definitions", "In this Contract, 'Engineer' means the authority appointed by the Employer to administer the Contract.")
    doc.clause("1.2", "Notices", "Any notice shall be in writing and delivered to the address stated in the Contract Data.")
    doc.clause("2.1", "Contractor's obligations", "The Contractor shall execute the Works in accordance with the Specification and the Drawings.")
    doc.clause("4.12.1", "Delay", "If the Contractor fails to complete the Works within the Time for Completion, the provisions of this Clause apply.")
    doc.clause("4.12.2", "Rate of damages", "Liquidated damages are calculated on the contract value remaining incomplete at the date of delay.")
    doc.clause("4.12.3", "Liquidated damages", S.CONTRACT_LD)
    doc.clause("13.2", "Reference to the Engineer", "A claim for an extension of time shall be referred to the Engineer with supporting records.")
    doc.clause("13.3", "Engineer's decision", S.CONTRACT_DECISION)
    doc.clause("20.1", "Notice of dispute", S.CONTRACT_DISPUTE)
    doc.clause("20.4", "Arbitration", "Any dispute not settled amicably shall be referred to arbitration under the Arbitration and Conciliation Act, 1996.")
    doc.fill_to(60, prefix="6")
    pages = doc.save()
    return GeneratedDoc(
        path=out,
        title="Contract Conditions",
        doc_type="contract",
        pages=pages,
        package_code=None,
        issue_date="2024-01-15",
        effective_date="2024-02-01",
        clause_index=doc.clause_index,
    )


def _specification(out: Path) -> GeneratedDoc:
    doc = Doc(out, "Technical Specification")
    doc.heading("Technical Specification for Pavement Works")

    doc.heading("Section 400  Embankment")
    doc.clause("4.5.1", "Compaction of embankment", S.SPEC_EMBANKMENT_95)
    doc.clause("4.5.2", "Layer thickness", "Each embankment layer shall not exceed 200 mm compacted thickness.")

    doc.heading("Section 500  Subgrade")
    doc.clause("5.2.1", "Compaction of subgrade", S.SPEC_SUBGRADE_97)

    doc.heading("Section 600  Granular Sub-Base")
    doc.clause("6.2.2", "Compaction of GSB", S.SPEC_GSB_98)

    doc.heading("Section 700  Wet Mix Macadam")
    doc.clause("7.3.1", "Compaction of WMM", S.SPEC_WMM_97)
    doc.clause("7.3.2", "Surface regularity", "The finished surface shall not show undulations exceeding 12 mm under a 3 m straight edge.")

    doc.heading("Section 800  Dense Bituminous Macadam")
    doc.clause("8.4.1", "Mixing temperature", "The mix shall be discharged from the plant at a temperature between 150 and 165 degrees Celsius.")
    doc.clause("8.4.2", "Compaction of DBM", S.SPEC_DBM_98)
    doc.clause("8.4.3", "Joints", "Longitudinal joints shall be offset by at least 150 mm from those in the layer below.")

    doc.heading("Section 900  Bituminous Concrete")
    doc.clause("9.1.3", "Compaction of BC", S.SPEC_BC_98)

    doc.fill_to(160, prefix="8")
    pages = doc.save()
    return GeneratedDoc(
        path=out,
        title="Technical Specification",
        doc_type="specification",
        pages=pages,
        package_code=None,
        issue_date="2024-01-15",
        effective_date="2024-02-01",
        clause_index=doc.clause_index,
    )


def _quality_manual(out: Path) -> GeneratedDoc:
    doc = Doc(out, "Quality Manual")
    doc.heading("Quality Manual — Field Testing")
    doc.para(
        "This manual defines the minimum testing frequency and acceptance criteria "
        "for each pavement layer. Where a circular issued after the effective date "
        "of this manual changes a value, the circular governs."
    )
    doc.clause("4.1", "Purpose", "To specify the tests, frequencies and acceptance criteria to be applied during construction.")
    doc.clause("4.2", "Test frequency", "The minimum frequency of testing for each layer is given in Table 4.2.")
    doc.table(
        S.QUALITY_TABLE_HEADERS, S.QUALITY_TABLE_ROWS, caption="Table 4.2  Test frequency per layer"
    )
    doc.clause("4.3", "Reporting", "Results shall be recorded in the format at Annexure A and submitted within 24 hours.")
    doc.clause("5.1", "Acceptance limits", "Thickness tolerances for each bound layer are given in Table 5.1.")
    doc.table(
        ["Layer", "Nominal thickness", "Tolerance", "Reference"],
        [
            ["GSB", "150 mm", "plus or minus 10 mm", "MoRTH 401"],
            ["WMM", "250 mm", "plus or minus 10 mm", "MoRTH 406"],
            ["DBM", "50 mm", "plus or minus 3 mm", "MoRTH 507"],
            ["BC", "40 mm", "plus or minus 2 mm", "MoRTH 509"],
        ],
        caption="Table 5.1  Acceptance limits for layer thickness",
    )
    doc.fill_to(90, prefix="7")
    pages = doc.save()
    return GeneratedDoc(
        path=out,
        title="Quality Manual",
        doc_type="quality_manual",
        pages=pages,
        package_code=None,
        issue_date="2024-01-20",
        effective_date="2024-02-01",
        clause_index=doc.clause_index,
    )


def _circular(out: Path, spec, number: str, title: str, effective: str, body: str) -> GeneratedDoc:
    doc = Doc(out, title)
    doc.heading(f"Circular No. {number}")
    doc.para(f"Subject: {spec.summary}")
    doc.para(
        "The following amendment is issued under the powers delegated to the "
        "Chief Engineer and takes effect from the date stated below."
    )
    doc.clause("1", "Amendment", body)
    doc.clause("2", "Effective date", f"This circular is effective from {effective}.")
    doc.clause("3", "Application", "This circular applies to all packages of the NH-XX four-laning project.")
    doc.save()
    return GeneratedDoc(
        path=out,
        title=title,
        doc_type="circular",
        pages=doc.page,
        package_code=None,
        issue_date=effective,
        effective_date=effective,
        clause_index=doc.clause_index,
    )


def _minutes(out: Path, title: str, number: str, date: str, body: str, package: str | None) -> GeneratedDoc:
    doc = Doc(out, title)
    doc.heading(f"Minutes of the {number} Site Coordination Meeting")
    doc.para(f"Date of meeting: {date}. Project: {S.PROJECT}.")
    doc.clause("1", "Attendance", "The meeting was attended by the Employer's representative, the Engineer and the Contractor's project manager.")
    doc.clause("2", "Decision", body)
    doc.clause("3", "Action", "The Contractor shall confirm compliance in writing within seven days.")
    doc.fill_to(6, prefix="4")
    doc.save()
    return GeneratedDoc(
        path=out,
        title=title,
        doc_type="minutes",
        pages=doc.page,
        package_code=package,
        issue_date=date,
        effective_date=date,
        clause_index=doc.clause_index,
    )


def _generic(out: Path, title: str, doc_type: str, pages: int, issue_date: str, effective_date: str, intro: str) -> GeneratedDoc:
    doc = Doc(out, title)
    doc.heading(title)
    doc.para(intro)
    doc.fill_to(pages, prefix="1")
    doc.save()
    return GeneratedDoc(
        path=out,
        title=title,
        doc_type=doc_type,
        pages=doc.page,
        package_code=None,
        issue_date=issue_date,
        effective_date=effective_date,
        clause_index=doc.clause_index,
    )


def generate_corpus(target: Path) -> list[GeneratedDoc]:
    target.mkdir(parents=True, exist_ok=True)
    random.seed(20260101)
    docs: list[GeneratedDoc] = []

    docs.append(_contract(target / "contract_conditions.pdf"))
    docs.append(_specification(target / "technical_specification.pdf"))
    docs.append(_quality_manual(target / "quality_manual.pdf"))

    circular_bodies = {
        "C-01/2025": (
            "Clause 8.4.2 of the Technical Specification shall be read as follows: "
            "the DBM layer shall be compacted to a minimum of 97% of the maximum dry "
            "density. All other provisions of Clause 8.4.2 remain unchanged."
        ),
        "C-02/2025": (
            "Clause 4.12.3 of the Contract Conditions shall be read as follows: "
            "liquidated damages shall be levied at the rate of 0.075% of the contract "
            "value per day of delay."
        ),
        "C-03/2025": (
            "Table 4.2 of the Quality Manual shall be read as follows: the minimum "
            "test frequency for DBM density shall be 1 per 150 m3."
        ),
        "C-04/2025": (
            "Clause 13.3 of the Contract Conditions shall be read as follows: the "
            "Engineer shall give his decision in writing within 21 days."
        ),
        "C-05/2025": (
            "Clause 7.3.1 of the Technical Specification shall be read as follows: "
            "the WMM layer shall be compacted to a minimum of 98% of the maximum dry density."
        ),
        "C-06/2025": (
            "Clause 4.12.3 of the Contract Conditions is further amended: the total "
            "liquidated damages shall not exceed 8% of the contract value. This "
            "supersedes Circular C-02/2025 to the extent of the cap only."
        ),
    }
    for index, amendment in enumerate(S.AMENDMENTS, start=1):
        number = f"C-0{index}/2025"
        docs.append(
            _circular(
                target / f"circular_0{index}.pdf",
                amendment,
                number,
                f"Circular {number}",
                amendment.effective,
                circular_bodies[number],
            )
        )

    all_minutes = [
        ("M-01", "2025-03-10", "The Contractor shall submit the revised programme within fourteen days.", None),
        ("M-02", "2025-04-14", "Traffic diversion for Package 1 shall be implemented as per the approved plan.", None),
        ("M-03", "2025-05-12", "The GSB stockpile at chainage 22+000 was accepted after re-testing.", None),
        ("M-04", "2025-06-16", "The Engineer directed that all density tests be witnessed by the quality cell.", None),
        ("M-05", "2025-07-21", S.CONFLICT_A, None),
        ("M-06", "2025-07-21", S.CONFLICT_B, None),
        ("M-07", "2025-08-11", S.PKG2_EXCLUSIVE, "PKG-2"),
        ("M-08", "2025-09-15", "Package 2 shall submit the revised joint layout drawing before 30 September.", "PKG-2"),
    ]
    for number, date, body, package in all_minutes:
        suffix = "_pkg2" if package else ""
        docs.append(
            _minutes(
                target / f"minutes_{number[-2:]}{suffix}.pdf",
                f"Site Minutes {number}" + (" (Package 2)" if package else ""),
                number,
                date,
                body,
                package,
            )
        )

    docs.append(
        _generic(
            target / "geotechnical_report.pdf",
            "Geotechnical Investigation Report",
            "specification",
            40,
            "2023-11-01",
            "2024-02-01",
            "This report presents the results of the geotechnical investigation carried out along the alignment, including borehole logs and subgrade CBR values.",
        )
    )
    docs.append(
        _generic(
            target / "environmental_plan.pdf",
            "Environmental Management Plan",
            "specification",
            40,
            "2024-01-10",
            "2024-02-01",
            "This plan sets out the environmental mitigation measures to be implemented during construction.",
        )
    )
    docs.append(
        _generic(
            target / "safety_manual.pdf",
            "Safety Manual",
            "quality_manual",
            30,
            "2024-01-10",
            "2024-02-01",
            "This manual specifies the minimum safety requirements for all personnel on site.",
        )
    )
    docs.append(
        _generic(
            target / "traffic_plan.pdf",
            "Traffic Management Plan",
            "specification",
            25,
            "2024-02-10",
            "2024-03-01",
            "This plan describes the traffic diversion and safety arrangements during construction.",
        )
    )
    docs.append(
        _generic(
            target / "dispute_board.pdf",
            "Dispute Board Procedures",
            "contract",
            20,
            "2024-02-15",
            "2024-03-01",
            "These procedures govern the constitution and operation of the Dispute Board.",
        )
    )
    docs.append(
        _generic(
            target / "measurement_book.pdf",
            "Measurement and Payment Book",
            "contract",
            20,
            "2024-02-20",
            "2024-03-01",
            "This book defines the measurement basis for each item of work and the corresponding payment.",
        )
    )

    # Site instructions: 18 text pages plus 2 image-only pages (OCR exercise)
    instructions = Doc(target / "site_instructions.pdf", "Site Instructions SI-01 to SI-12")
    instructions.heading("Site Instructions")
    instructions.para("This register records instructions issued by the Engineer to the Contractor.")
    instructions.clause("1", "Register", "Instructions SI-01 to SI-06 are recorded in this document.")
    instructions.fill_to(6, prefix="2")
    scanned = target / "scanned_page.png"
    _scanned_image(scanned)
    instructions.image_page(scanned)
    instructions.image_page(scanned)
    instructions._need(24)
    instructions.clause("7", "Records", "Instructions SI-07 and SI-08 are reproduced from the scanned register.")
    instructions.fill_to(20, prefix="3")
    instructions.save()
    docs.append(
        GeneratedDoc(
            path=target / "site_instructions.pdf",
            title="Site Instructions SI-01 to SI-12",
            doc_type="minutes",
            pages=instructions.page,
            package_code=None,
            issue_date="2025-01-15",
            effective_date="2025-01-15",
            clause_index=instructions.clause_index,
        )
    )

    docs.append(
        _generic(
            target / "handover_protocol.pdf",
            "Completion and Handover Protocol",
            "quality_manual",
            20,
            "2024-03-01",
            "2024-03-15",
            "This protocol defines the tests and documents required before a package is taken over.",
        )
    )

    addendum = Doc(target / "quality_addendum.pdf", "Quality Manual Addendum QA-01")
    addendum.heading("Addendum QA-01")
    addendum.clause("1", "Tolerance", S.ADDENDUM_V1)
    addendum.clause("2", "Application", "This addendum supplements the Quality Manual and applies to all bound layers.")
    addendum.fill_to(6, prefix="3")
    addendum.save()
    docs.append(
        GeneratedDoc(
            path=target / "quality_addendum.pdf",
            title="Quality Manual Addendum QA-01",
            doc_type="quality_manual",
            pages=addendum.page,
            package_code=None,
            issue_date="2025-02-01",
            effective_date="2025-02-01",
            clause_index=addendum.clause_index,
        )
    )

    corrected = Doc(target / "quality_addendum_v2.pdf", "Quality Manual Addendum QA-01 (rev 1)")
    corrected.heading("Addendum QA-01 — Revision 1")
    corrected.clause("1", "Tolerance", S.ADDENDUM_V2)
    corrected.clause("2", "Application", "This addendum supplements the Quality Manual and applies to all bound layers.")
    corrected.fill_to(6, prefix="3")
    corrected.save()

    return docs


def main() -> None:
    target = Path("seed_out")
    docs = generate_corpus(target)
    total = sum(d.pages for d in docs)
    for doc in docs:
        print(f"{doc.path.name:32s} {doc.pages:4d} pp  {doc.doc_type}")
    print(f"— {len(docs)} documents, {total} pages")


if __name__ == "__main__":
    main()
