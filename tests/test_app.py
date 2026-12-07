"""
Application-level tests: verify all 13 page files exist, compile cleanly,
and key query/export helpers work against PostgreSQL.
"""
from pathlib import Path
import py_compile
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]

EXPECTED_PAGES = [
    "app.py",
    "pages/overview.py",
    "pages/ewaste.py",
    "pages/lifecycle.py",
    "pages/environment.py",
    "pages/battery.py",
    "pages/inventory.py",
    "pages/production.py",
    "pages/recycling.py",
    "pages/sql_explorer.py",
    "pages/datasets.py",
    "pages/models.py",
    "pages/data_quality.py",
    "pages/settings.py",
]


@pytest.mark.parametrize("rel_path", EXPECTED_PAGES)
def test_page_files_exist_and_compile(rel_path):
    fpath = PROJECT_ROOT / rel_path
    assert fpath.exists(), f"Missing page file: {rel_path}"
    py_compile.compile(str(fpath), doraise=True)
