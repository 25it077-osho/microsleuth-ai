from streamlit.testing.v1 import AppTest
from backend import services
from backend.pdf import make_pdf

def test_all_pages_load(tmp_path, monkeypatch):
    monkeypatch.setenv("MICROSLEUTH_DB", str(tmp_path / "d.db"))
    at = AppTest.from_file("../dashboard/app.py", default_timeout=60).run()
    pages = at.sidebar.radio[0].options
    assert len(pages) == 16
    for p in pages:
        at.sidebar.radio[0].set_value(p).run()
        assert not at.exception, p
    at.sidebar.radio[0].set_value("Investigation Center").run()
    at.button[0].click().run()
    assert not at.exception
    for p in ["Reports", "Incident History"]:
        at.sidebar.radio[0].set_value(p).run()
        assert not at.exception, p

def test_pdf(tmp_path, monkeypatch):
    monkeypatch.setenv("MICROSLEUTH_DB", str(tmp_path / "p.db"))
    e = services.scan()[0]
    assert make_pdf(services.run_investigation(e["event_id"])).startswith(b"%PDF")
