import pandas as pd

def test_csv_dataset_has_expected_quality_signals():
    frame = pd.DataFrame({"id": [1, 1, 3], "amount": [10.0, None, -2.0]})
    assert int(frame.isna().sum().sum()) == 1
    assert int(frame.duplicated().sum()) == 0
    assert int(frame["id"].duplicated(keep=False).sum()) == 2
    assert int((frame["amount"] < 0).sum()) == 1

def test_excel_and_csv_supported_dependencies_are_declared():
    from pathlib import Path
    requirements = Path("requirements.txt").read_text().lower()
    assert "openpyxl" in requirements
    assert "xlrd" in requirements
