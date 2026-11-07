"""FastAPI smoke tests covering all REST API endpoints of PanelForge."""

from __future__ import annotations

from fastapi.testclient import TestClient
from panelforge.server import app


def test_api_smoke_workflow(isolated_env) -> None:
    with TestClient(app) as client:
        # 1. Health check
        r_health = client.get("/api/health")
        assert r_health.status_code == 200
        h_data = r_health.json()
        assert h_data["status"] == "ok"
        assert h_data["issue_count"] >= 4

        # 2. Catalog check (ghibli_anime is #1 style)
        r_cat = client.get("/api/catalog")
        assert r_cat.status_code == 200
        styles = r_cat.json()["styles"]
        assert len(styles) >= 6
        assert styles[0]["id"] == "ghibli_anime"

        # 3. Showcase issues (#1 is showcase-laputa-horizon)
        r_issues = client.get("/api/issues")
        assert r_issues.status_code == 200
        issues = r_issues.json()["issues"]
        assert issues[0]["id"] == "showcase-laputa-horizon"
        assert issues[0]["style_id"] == "ghibli_anime"

        # 4. Generate a new Studio Ghibli comic issue
        r_gen = client.post(
            "/api/issues/generate",
            json={
                "title": "STARLIGHT OVER LAPUTA",
                "premise": "Captain Aria and Milo defend the floating clockwork sanctuary.",
                "style_id": "ghibli_anime",
                "layout_template": "grid_4",
                "cast_ids": ["aria_sky_pirate", "milo_alchemist", "sylvan_spirit"],
                "page_count": 1,
            },
        )
        assert r_gen.status_code == 200
        new_issue = r_gen.json()["issue"]
        iid = new_issue["id"]

        # 5. Fetch painted panel PNG
        r_png = client.get(f"/api/issues/{iid}/pages/1/panels/1/image.png")
        assert r_png.status_code == 200
        assert r_png.headers["content-type"] == "image/png"
        assert len(r_png.content) > 10_000

        # 6. Switch issue style dynamically
        r_style = client.put(
            f"/api/issues/{iid}/style",
            json={"style_id": "shonen_manga"},
        )
        assert r_style.status_code == 200
        assert r_style.json()["issue"]["style_id"] == "shonen_manga"

        # 7. Add speech bubble & SFX stamp
        r_bub = client.post(
            f"/api/issues/{iid}/pages/1/panels/1/bubbles",
            json={"type": "scream", "speaker": "Aria", "text": "WIND CUTTER!", "x": 45, "y": 30},
        )
        assert r_bub.status_code == 200

        r_sfx = client.post(
            f"/api/issues/{iid}/pages/1/panels/1/sfx",
            json={"preset_id": "krakoom", "x": 70, "y": 25},
        )
        assert r_sfx.status_code == 200

        # 8. Switch page layout & add a page
        r_layout = client.put(
            f"/api/issues/{iid}/pages/1/layout",
            json={"layout_template": "koma_4"},
        )
        assert r_layout.status_code == 200
        assert len(r_layout.json()["issue"]["pages"][0]["panels"]) == 4

        r_page2 = client.post(f"/api/issues/{iid}/pages", json={"layout_template": "grid_4"})
        assert r_page2.status_code == 200
        assert r_page2.json()["added_page"] == 2

        # 8b. Generate fresh AI artwork for Page 1 and for the entire Comic Book
        r_page_art = client.post(
            f"/api/issues/{iid}/pages/1/generate-art",
            json={"art_prompt": "Luminous floating lanterns over the sky harbor"},
        )
        assert r_page_art.status_code == 200
        assert r_page_art.json()["issue"]["pages"][0]["panels"][0]["art_seed"] > 0

        r_book_art = client.post(
            f"/api/issues/{iid}/generate-art",
            json={"art_prompt": "Golden sunset airship fleet over clockwork towers"},
        )
        assert r_book_art.status_code == 200
        assert r_book_art.json()["issue"]["pages"][1]["panels"][0]["art_seed"] > 0

        # 9. Composite PNG & Printable HTML export
        r_comp = client.get(f"/api/issues/{iid}/pages/1/composite.png")
        assert r_comp.status_code == 200
        assert r_comp.headers["content-type"] == "image/png"

        r_html = client.get(f"/api/issues/{iid}/export.html")
        assert r_html.status_code == 200
        assert "STARLIGHT OVER LAPUTA" in r_html.text
