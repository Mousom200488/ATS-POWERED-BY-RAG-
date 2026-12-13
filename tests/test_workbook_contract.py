from pathlib import Path

from openpyxl import load_workbook


WORKBOOK = Path(__file__).resolve().parents[1] / "ATS_24_Candidate_25_Question_Test_Pack.xlsx"


def test_excel_pack_has_candidate_queries_and_expanded_expected_results():
    workbook = load_workbook(WORKBOOK, read_only=True, data_only=True)
    candidates = workbook["Candidate Master"]
    cases = workbook["25 Test Cases"]
    expected = workbook["Expected Results"]

    candidate_ids = {
        row[0]
        for row in candidates.iter_rows(min_row=2, values_only=True)
        if row[0]
    }
    case_ids = {
        row[0]
        for row in cases.iter_rows(min_row=2, values_only=True)
        if row[0]
    }
    expected_rows = [
        row for row in expected.iter_rows(min_row=2, values_only=True)
        if row[0] and row[2]
    ]

    assert len(candidate_ids) == 24
    assert len(case_ids) == 25
    assert len(expected_rows) == 280
    assert {row[2] for row in expected_rows}.issubset(candidate_ids)
    assert {row[0] for row in expected_rows} == case_ids