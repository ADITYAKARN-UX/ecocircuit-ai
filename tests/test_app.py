"""
Application-level tests: verify all 13 page files exist, compile cleanly,
and key query/export helpers work against PostgreSQL.
"""
from pathlib import Path
import py_compile
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]

EXPECTED_PAGES = [
    "streamlit_app.py",
    "api/index.py",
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


def test_vercel_handler_routes():
    from http.server import HTTPServer
    import json
    import threading
    import urllib.request
    import urllib.error
    from api.index import handler

    server = HTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/") as resp:
            assert resp.status == 200
            html = resp.read().decode("utf-8")
            assert "EcoCircuit AI" in html

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/queries") as resp:
            assert resp.status == 200
            queries = json.loads(resp.read().decode("utf-8"))
            assert len(queries) >= 30

        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/sql",
            data=json.dumps({"sql": "DROP TABLE core.products;"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with pytest.raises(urllib.error.HTTPError) as exc_info:
            urllib.request.urlopen(req)
        assert exc_info.value.code == 400
    finally:
        server.shutdown()
        server.server_close()
