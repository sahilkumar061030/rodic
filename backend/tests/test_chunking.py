from app.domain.text import detect_clause_number
from app.ingestion.chunk import build_chunks
from app.ingestion.extract import PageBlock

TABLE = {
    "headers": ["Layer", "Test", "Minimum Frequency"],
    "rows": [["WMM", "Density", "1 per 250 m3"], ["DBM", "Density", "1 per 100 m3"]],
    "n_rows": 2,
    "n_cols": 3,
}


def block(page: int, text: str, clause: str | None = None, kind: str = "text", table=None):
    return PageBlock(page=page, kind=kind, text=text, clause_no=clause, table=table)


def test_clause_number_is_detected_only_at_line_start():
    assert detect_clause_number("4.12.3  Liquidated damages") == "4.12.3"
    assert detect_clause_number("13.3") == "13.3"
    assert detect_clause_number("The rate stated in 4.12.3 applies") is None


def test_table_is_one_chunk_and_never_split():
    drafts = build_chunks(
        [
            block(11, "4.2 Test frequency", clause="4.2"),
            block(11, "| Layer | Test |", kind="table", table=TABLE),
            block(12, "4.3 Reporting follows.", clause="4.3"),
        ]
    )
    tables = [d for d in drafts if d.chunk_type == "table"]
    assert len(tables) == 1
    assert tables[0].table_json is not None
    assert tables[0].table_json["rows"][1][0] == "DBM"
    assert tables[0].page_start == 11 and tables[0].page_end == 11


def test_table_flushes_the_text_buffer_before_it():
    drafts = build_chunks(
        [
            block(5, "Some clause text about compaction.", clause="5.1"),
            block(5, "| a | b |", kind="table", table=TABLE),
        ]
    )
    assert [d.chunk_type for d in drafts] == ["text", "table"]


def test_page_numbers_are_preserved_on_every_chunk():
    drafts = build_chunks(
        [block(1, "Page one text."), block(2, "Page two text."), block(3, "Page three text.")]
    )
    assert all(1 <= d.page_start <= d.page_end <= 3 for d in drafts)


def test_clause_spanning_two_pages_keeps_both_page_numbers():
    drafts = build_chunks(
        [
            block(
                7,
                "4.12.3 Liquidated damages shall be levied at the rate stated",
                clause="4.12.3",
            ),
            block(8, "in the Contract Data and shall not exceed the cap."),
        ]
    )
    assert len(drafts) == 1
    assert drafts[0].page_start == 7
    assert drafts[0].page_end == 8
    assert drafts[0].clause_no == "4.12.3"


def test_a_new_clause_starts_a_new_chunk():
    drafts = build_chunks(
        [
            block(3, "4.1 First clause body text.", clause="4.1"),
            block(3, "4.2 Second clause body text.", clause="4.2"),
        ]
    )
    assert [d.clause_no for d in drafts] == ["4.1", "4.2"]


def test_ocr_blocks_are_tagged():
    drafts = build_chunks([block(9, "Trial patch shall be laid over 100 m length.", kind="ocr")])
    assert drafts[0].chunk_type == "ocr"
