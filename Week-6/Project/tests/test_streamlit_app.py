"""Streamlit AppTest smoke and interaction tests for app.py."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def test_streamlit_app_renders_and_switches_views():
    fake_health = {
        "status": "ok",
        "vector_store_ready": True,
        "indexed_documents": 30,
        "indexed_chunks": 85,
        "embedding_model": "BAAI/bge-small-en-v1.5",
        "llm_model": "gpt-4o-mini",
        "llm_configured": False,
    }
    fake_sources = [
        {
            "source": "vpn_client_guide_v2.md",
            "title": "AegisConnect ZTNA VPN Guide",
            "category": "Network_VPN",
            "version": "v2.0",
            "effective_date": "2026-01-10",
            "access_level": "employee",
            "status": "active",
            "file_format": "md",
            "chunk_count": 3,
        }
    ]

    with (
        patch("requests.get") as mock_get,
    ):
        def _route_get(url, **kwargs):
            resp = type("Resp", (), {"status_code": 200})()
            if url.endswith("/health"):
                resp.json = lambda: fake_health
            elif url.endswith("/sources"):
                resp.json = lambda: fake_sources
            else:
                resp.json = lambda: {"status": "not_run"}
            return resp

        mock_get.side_effect = _route_get

        at = AppTest.from_file(APP_PATH, default_timeout=15).run()
        assert not at.exception
        assert len(at.title) == 1
        assert "AegisTech" in at.title[0].value

        # Switch to Authorized sources view
        at.segmented_control(key="workspace_view").set_value("Authorized sources").run()
        assert not at.exception
        assert len(at.dataframe) == 1
        assert len(at.dataframe[0].value) == 1
