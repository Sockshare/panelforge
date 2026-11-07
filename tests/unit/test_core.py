"""Unit tests for PanelForge Studio Ghibli renderer, director, catalogs, and exporter."""

from __future__ import annotations

import io
from PIL import Image

from panelforge.catalog import CHARACTER_ARCHETYPES, LAYOUT_TEMPLATES, SFX_PRESETS, STYLE_CATALOG
from panelforge.config import load_settings, save_settings
from panelforge.director import generate_comic_issue, reroll_panel_beat
from panelforge.exporter import export_issue_standalone_html
from panelforge.models import GenerateIssueRequest
from panelforge.renderer import ASSETS_DIR, render_page_composite_png, render_panel_png_bytes


def test_catalog_and_ghibli_assets_completeness() -> None:
    assert "ghibli_anime" in STYLE_CATALOG
    assert list(STYLE_CATALOG.keys())[0] == "ghibli_anime"
    assert len(STYLE_CATALOG) >= 6
    assert len(LAYOUT_TEMPLATES) >= 6
    assert len(CHARACTER_ARCHETYPES) >= 6
    assert len(SFX_PRESETS) >= 8

    # Verify all 12 sliced high-res Studio Ghibli painted assets exist
    expected_assets = [
        "scene_sky_island.jpg",
        "scene_spirit_forest.jpg",
        "scene_clockwork_town.jpg",
        "scene_star_train.jpg",
        "scene_airship_dogfight.jpg",
        "scene_temple_spell.jpg",
        "scene_rooftop_chase.jpg",
        "scene_ramen_night.jpg",
        "char_sky_pirate.jpg",
        "char_alchemist.jpg",
        "char_forest_spirit.jpg",
        "char_starlight_knight.jpg",
    ]
    for fname in expected_assets:
        p = ASSETS_DIR / fname
        assert p.is_file() and p.stat().st_size > 15_000, f"Missing Studio Ghibli asset: {fname}"


def test_settings_persistence(isolated_env) -> None:
    s = load_settings()
    assert s.default_style == "ghibli_anime"
    assert s.effective_provider() in ("local", "ollama", "gemini", "openai")
    s.default_style = "shonen_manga"
    save_settings(s)
    reloaded = load_settings()
    assert reloaded.default_style == "shonen_manga"


def test_director_and_renderer_pipeline(isolated_env) -> None:
    req = GenerateIssueRequest(
        title="LAPUTA SKY CHRONICLES",
        premise="Captain Aria and Milo sail through cumulus clouds toward the floating island.",
        style_id="ghibli_anime",
        layout_template="grid_4",
        cast_ids=["aria_sky_pirate", "milo_alchemist", "sylvan_spirit", "kael_knight"],
        page_count=2,
    )
    issue = generate_comic_issue(req)
    assert issue.title == "LAPUTA SKY CHRONICLES"
    assert issue.style_id == "ghibli_anime"
    assert len(issue.pages) == 2
    assert len(issue.pages[0].panels) == 4

    # Render panel 1 PNG across multiple styles and verify dimensions
    pan1 = issue.pages[0].panels[0]
    for style_key in ("ghibli_anime", "shonen_manga", "cyberpunk_noir", "american_superhero"):
        png_bytes = render_panel_png_bytes(pan1, style_id=style_key, width=640, height=420)
        img = Image.open(io.BytesIO(png_bytes))
        assert img.size == (640, 420)

    # Reroll panel 1
    rerolled = reroll_panel_beat(issue, page_number=1, panel_number=pan1.panel_number)
    assert "Director Cut Re-Roll" in rerolled.scene_description

    # Composite full page PNG
    comp_bytes = render_page_composite_png(issue, issue.pages[0], {pan1.panel_number: png_bytes})
    comp_img = Image.open(io.BytesIO(comp_bytes))
    assert comp_img.size == (1200, 1650)

    # Export standalone HTML
    html_out = export_issue_standalone_html(issue, {(1, pan1.panel_number): png_bytes})
    assert "LAPUTA SKY CHRONICLES" in html_out
    assert "data:image/png;base64," in html_out
