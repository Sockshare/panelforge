"""Disk persistence, panel render cache, and Pre-Loaded Studio Ghibli Showcase Comic Issues."""

from __future__ import annotations

import datetime as dt
import os
from pathlib import Path
from typing import Any

from panelforge.catalog import CHARACTER_ARCHETYPES, STYLE_CATALOG
from panelforge.models import BubbleItem, ComicIssue, ComicPage, ComicPanel, SfxStamp
from panelforge.renderer import render_panel_png_bytes

ROOT_DIR = Path(__file__).resolve().parent.parent
SHOWCASE_ENGINE_TAG = "panelforge-ghibli-v2"


def data_dir() -> Path:
    override = os.environ.get("PANELFORGE_DATA_DIR")
    p = Path(override) if override else (ROOT_DIR / "data")
    p.mkdir(parents=True, exist_ok=True)
    return p


def issues_dir() -> Path:
    d = data_dir() / "issues"
    d.mkdir(parents=True, exist_ok=True)
    return d


def renders_dir(issue_id: str) -> Path:
    d = data_dir() / "renders" / issue_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def panel_png_path(issue_id: str, page_number: int, panel_number: int) -> Path:
    return renders_dir(issue_id) / f"p{page_number}_pan{panel_number}.png"


def render_and_save_panel(issue_id: str, style_id: str, page_number: int, panel: ComicPanel) -> Path:
    png_bytes = render_panel_png_bytes(panel, style_id=style_id)
    out = panel_png_path(issue_id, page_number, panel.panel_number)
    out.write_bytes(png_bytes)
    panel.image_url = f"/api/issues/{issue_id}/pages/{page_number}/panels/{panel.panel_number}/image.png"
    return out


def save_issue(issue: ComicIssue, render_missing: bool = True) -> ComicIssue:
    issue.updated_at = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if issue.style_id in STYLE_CATALOG:
        issue.subtitle = STYLE_CATALOG[issue.style_id]["name"]
        issue.cover_badge = STYLE_CATALOG[issue.style_id]["badge"]

    for page in issue.pages:
        for pan in page.panels:
            p_path = panel_png_path(issue.id, page.page_number, pan.panel_number)
            if render_missing or not p_path.is_file():
                render_and_save_panel(issue.id, issue.style_id, page.page_number, pan)
            else:
                pan.image_url = f"/api/issues/{issue.id}/pages/{page.page_number}/panels/{pan.panel_number}/image.png"

    out_json = issues_dir() / f"{issue.id}.json"
    out_json.write_text(issue.model_dump_json(indent=2), encoding="utf-8")
    return issue


def load_issue(issue_id: str) -> ComicIssue | None:
    p = issues_dir() / f"{issue_id}.json"
    if not p.is_file():
        return None
    try:
        return ComicIssue.model_validate_json(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def delete_issue(issue_id: str) -> bool:
    p = issues_dir() / f"{issue_id}.json"
    if p.is_file():
        p.unlink()
        return True
    return False


def list_issues() -> list[dict[str, Any]]:
    ensure_showcase_issues()
    items: list[dict[str, Any]] = []
    for f in sorted(issues_dir().glob("*.json")):
        try:
            iss = ComicIssue.model_validate_json(f.read_text(encoding="utf-8"))
            first_panel_img = ""
            total_panels = sum(len(pg.panels) for pg in iss.pages)
            if iss.pages and iss.pages[0].panels:
                first_panel_img = iss.pages[0].panels[0].image_url
            items.append(
                {
                    "id": iss.id,
                    "title": iss.title,
                    "subtitle": iss.subtitle,
                    "issue_number": iss.issue_number,
                    "style_id": iss.style_id,
                    "premise": iss.premise,
                    "page_count": len(iss.pages),
                    "panel_count": total_panels,
                    "cover_badge": iss.cover_badge,
                    "first_panel_img": first_panel_img,
                    "updated_at": iss.updated_at,
                }
            )
        except Exception:
            continue
    order = {
        "showcase-laputa-horizon": 0,
        "showcase-astral-shrine": 1,
        "showcase-neon-ronin": 2,
        "showcase-solar-citadel": 3,
    }
    items.sort(key=lambda x: (order.get(x["id"], 99), x["title"]))
    return items


def _build_showcase_issues() -> list[ComicIssue]:
    now = "2026-11-07T00:00:00Z"

    # 1. Default #1 Showcase: Studio Ghibli Watercolor Anime ("The Sky Pirates of Laputa's Horizon")
    issue_ghibli = ComicIssue(
        id="showcase-laputa-horizon",
        title="THE SKY PIRATES OF LAPUTA'S HORIZON",
        subtitle="Studio Ghibli Watercolor Anime",
        issue_number=1,
        series_name="STUDIO GHIBLI FANTASY CHRONICLES",
        style_id="ghibli_anime",
        premise="Captain Aria and Milo the Alchemist steer their cloud-corvette through towering cumulus thunderheads to reach a forgotten clockwork sky island before the Iron Fleet claims its ancient forest heart.",
        cast=[
            CHARACTER_ARCHETYPES["aria_sky_pirate"],
            CHARACTER_ARCHETYPES["milo_alchemist"],
            CHARACTER_ARCHETYPES["sylvan_spirit"],
            CHARACTER_ARCHETYPES["kael_knight"],
        ],
        created_at=now,
        updated_at=now,
        engine_used=SHOWCASE_ENGINE_TAG,
        cover_badge="STUDIO GHIBLI GOUACHE",
        pages=[
            ComicPage(
                page_number=1,
                title="Page 1: Beyond the Cumulus Wall",
                layout_template="grid_4",
                panels=[
                    ComicPanel(
                        panel_number=1,
                        layout_slot=0,
                        camera_angle="wide_clash",
                        setting="sky_island",
                        lighting_mood="sunset_gold",
                        primary_character="aria_sky_pirate",
                        secondary_character="milo_alchemist",
                        pose="heroic_stance",
                        expression="determined",
                        speed_lines=False,
                        halftone_intensity=0.10,
                        scene_description="Captain Aria stands at the wooden bow of her cloud-ship as the floating clockwork island emerges through sunlit cumulus clouds.",
                        bubbles=[
                            BubbleItem(
                                id="b-gh-1",
                                type="caption",
                                speaker="NARRATOR",
                                text="ABOVE THE SEA OF CLOUDS, THE WIND WHISPERS OF AN ISLAND TIME FORGOT...",
                                x=38.0,
                                y=15.0,
                                tail_dir="none",
                            ),
                            BubbleItem(
                                id="b-gh-2",
                                type="speech",
                                speaker="Captain Aria",
                                text="Look through the cloud break, Milo! The floating gardens of Laputa are real!",
                                x=66.0,
                                y=80.0,
                                tail_dir="left",
                            ),
                        ],
                        sfx_stamps=[
                            SfxStamp(id="s-gh-1", text="WHOOSH! 風", color="#38bdf8", stroke="#0f172a", angle=-12.0, scale=0.95, x=78.0, y=18.0)
                        ],
                    ),
                    ComicPanel(
                        panel_number=2,
                        layout_slot=1,
                        camera_angle="wide_clash",
                        setting="clockwork_town",
                        lighting_mood="sunset_gold",
                        primary_character="milo_alchemist",
                        secondary_character="aria_sky_pirate",
                        pose="tactical_scan",
                        expression="focused",
                        speed_lines=False,
                        halftone_intensity=0.10,
                        scene_description="Milo and his brass clockwork cat overlook the seaside clocktower harbor as the departure bell rings.",
                        bubbles=[
                            BubbleItem(
                                id="b-gh-3",
                                type="speech",
                                speaker="Milo",
                                text="My grimoire's compass is spinning wild, Calcifer-9! The island's gears are waking up!",
                                x=38.0,
                                y=80.0,
                                tail_dir="right",
                            )
                        ],
                        sfx_stamps=[
                            SfxStamp(id="s-gh-2", text="CLANG! キン", color="#fde047", stroke="#1e1b4b", angle=8.0, scale=0.95, x=76.0, y=20.0)
                        ],
                    ),
                    ComicPanel(
                        panel_number=3,
                        layout_slot=2,
                        camera_angle="wide_clash",
                        setting="airship_clouds",
                        lighting_mood="crimson_alert",
                        primary_character="aria_sky_pirate",
                        secondary_character="kael_knight",
                        pose="clashing_blades",
                        expression="furious",
                        speed_lines=True,
                        halftone_intensity=0.15,
                        scene_description="Red biplane and sky-corvette bank steeply through golden clouds as cannon fire erupts across the sky!",
                        bubbles=[
                            BubbleItem(
                                id="b-gh-4",
                                type="scream",
                                speaker="Captain Aria",
                                text="BANK HARD TO PORT! THE IRON DREADNOUGHT IS ON OUR TAIL!",
                                x=34.0,
                                y=18.0,
                                tail_dir="bottom",
                            )
                        ],
                        sfx_stamps=[
                            SfxStamp(id="s-gh-3", text="DOKOOM! ドーン", color="#f59e0b", stroke="#1e1b4b", angle=-9.0, scale=1.1, x=72.0, y=78.0)
                        ],
                    ),
                    ComicPanel(
                        panel_number=4,
                        layout_slot=3,
                        camera_angle="wide_clash",
                        setting="spirit_forest",
                        lighting_mood="dramatic_rim",
                        primary_character="sylvan_spirit",
                        secondary_character="milo_alchemist",
                        pose="hovering_aura",
                        expression="shocked",
                        speed_lines=False,
                        halftone_intensity=0.10,
                        scene_description="Deep inside the island's sanctuary, glowing Kodama sprites gather around the slumbering Moss Forest Spirit.",
                        bubbles=[
                            BubbleItem(
                                id="b-gh-5",
                                type="speech",
                                speaker="Sylvan",
                                text="Fear not, travelers. The Elder Spirit of the sanctuary welcomes your pure hearts.",
                                x=36.0,
                                y=18.0,
                                tail_dir="bottom",
                            )
                        ],
                        sfx_stamps=[
                            SfxStamp(id="s-gh-4", text="FLUTTER! パタ", color="#34d399", stroke="#064e3b", angle=-10.0, scale=0.95, x=76.0, y=80.0)
                        ],
                    ),
                ],
            ),
            ComicPage(
                page_number=2,
                title="Page 2: The Golden Rune & Starlight Sea",
                layout_template="grid_4",
                panels=[
                    ComicPanel(
                        panel_number=5,
                        layout_slot=0,
                        camera_angle="wide_clash",
                        setting="temple_ruins",
                        lighting_mood="solar_flare",
                        primary_character="milo_alchemist",
                        secondary_character="sylvan_spirit",
                        pose="charging_attack",
                        expression="determined",
                        speed_lines=True,
                        halftone_intensity=0.12,
                        scene_description="Milo kneels in the sunlit forest temple, igniting a brilliant golden alchemy rune circle.",
                        bubbles=[
                            BubbleItem(
                                id="b-gh-6",
                                type="speech",
                                speaker="Milo",
                                text="Ancient seal of wind and root — awaken and shield the sky island!",
                                x=38.0,
                                y=18.0,
                                tail_dir="bottom",
                            )
                        ],
                        sfx_stamps=[
                            SfxStamp(id="s-gh-5", text="SPARK! パチッ", color="#fde047", stroke="#0f172a", angle=10.0, scale=1.0, x=74.0, y=22.0)
                        ],
                    ),
                    ComicPanel(
                        panel_number=6,
                        layout_slot=1,
                        camera_angle="wide_clash",
                        setting="rooftop_sunset",
                        lighting_mood="sunset_gold",
                        primary_character="aria_sky_pirate",
                        secondary_character="kael_knight",
                        pose="shocked_recoil",
                        expression="smirking",
                        speed_lines=False,
                        halftone_intensity=0.10,
                        scene_description="Leaping across sunset terracotta rooftops above the seaside clocktower.",
                        bubbles=[
                            BubbleItem(
                                id="b-gh-7",
                                type="speech",
                                speaker="Captain Aria",
                                text="Catch us if you can! The evening sea breeze belongs to the sky pirates!",
                                x=36.0,
                                y=18.0,
                                tail_dir="bottom",
                            )
                        ],
                        sfx_stamps=[],
                    ),
                    ComicPanel(
                        panel_number=7,
                        layout_slot=2,
                        camera_angle="wide_clash",
                        setting="star_train",
                        lighting_mood="neon_rain",
                        primary_character="kael_knight",
                        secondary_character="aria_sky_pirate",
                        pose="heroic_stance",
                        expression="focused",
                        speed_lines=False,
                        halftone_intensity=0.10,
                        scene_description="The Stardust Express glides across the bioluminescent ocean under a sky of shooting stars.",
                        bubbles=[
                            BubbleItem(
                                id="b-gh-8",
                                type="caption",
                                speaker="NARRATOR",
                                text="AS NIGHT FALLS, THE STARDUST EXPRESS GLIDES ACROSS THE MIRRORED SEA...",
                                x=34.0,
                                y=16.0,
                                tail_dir="none",
                            )
                        ],
                        sfx_stamps=[],
                    ),
                    ComicPanel(
                        panel_number=8,
                        layout_slot=3,
                        camera_angle="wide_clash",
                        setting="ramen_night",
                        lighting_mood="solar_flare",
                        primary_character="aria_sky_pirate",
                        secondary_character="milo_alchemist",
                        pose="heroic_stance",
                        expression="smirking",
                        speed_lines=False,
                        halftone_intensity=0.10,
                        scene_description="Warm lantern-lit ramen shop at night while gentle rain falls outside.",
                        bubbles=[
                            BubbleItem(
                                id="b-gh-9",
                                type="speech",
                                speaker="Milo",
                                text="Nothing beats a steaming bowl of ramen after saving a floating island!",
                                x=42.0,
                                y=80.0,
                                tail_dir="top" if False else "bottom",
                            )
                        ],
                        sfx_stamps=[],
                    ),
                ],
            ),
        ],
    )

    # 2. Shonen Manga High-Contrast Ink Showcase
    issue_manga = ComicIssue(
        id="showcase-astral-shrine",
        title="BLADE OF THE ASTRAL SHRINE",
        subtitle="Shonen Manga (High-Contrast Ink)",
        issue_number=77,
        series_name="WEEKLY ASTRAL JUMP",
        style_id="shonen_manga",
        premise="Beneath a crimson eclipse at the Sacred Forest Temple, Sylvan and Sir Kael unite their ancient runes and starlight blade to seal the Void Gate.",
        cast=[
            CHARACTER_ARCHETYPES["sylvan_spirit"],
            CHARACTER_ARCHETYPES["kael_knight"],
            CHARACTER_ARCHETYPES["milo_alchemist"],
        ],
        created_at=now,
        updated_at=now,
        engine_used=SHOWCASE_ENGINE_TAG,
        cover_badge="SPEED-LINES & SCREENTONE",
        pages=[
            ComicPage(
                page_number=1,
                title="Chapter 77: The Temple Rune Seal",
                layout_template="diagonal_5",
                panels=[
                    ComicPanel(
                        panel_number=1,
                        layout_slot=0,
                        camera_angle="wide_clash",
                        setting="temple_ruins",
                        lighting_mood="noir_shadow",
                        primary_character="milo_alchemist",
                        secondary_character="sylvan_spirit",
                        pose="charging_attack",
                        expression="determined",
                        speed_lines=True,
                        halftone_intensity=0.55,
                        scene_description="Panoramic manga ink shot of the ancient forest temple rune circle.",
                        bubbles=[
                            BubbleItem(
                                id="b-as-1",
                                type="caption",
                                speaker="CHAPTER 77",
                                text="THE ANCIENT SEAL AWAKENS WITHIN THE SACRED FOREST RUINS...",
                                x=28.0,
                                y=18.0,
                                tail_dir="none",
                            ),
                            BubbleItem(
                                id="b-as-2",
                                type="speech",
                                speaker="Milo",
                                text="The Seven Runic Seals are resonating, Sylvan! Stand ready!",
                                x=72.0,
                                y=76.0,
                                tail_dir="left",
                            ),
                        ],
                        sfx_stamps=[
                            SfxStamp(id="s-as-1", text="RUMBLE ゴゴゴ", color="#e11d48", stroke="#090b10", angle=-10.0, scale=1.1, x=74.0, y=22.0)
                        ],
                    ),
                    ComicPanel(
                        panel_number=2,
                        layout_slot=1,
                        camera_angle="extreme_closeup",
                        setting="spirit_forest",
                        lighting_mood="noir_shadow",
                        primary_character="sylvan_spirit",
                        secondary_character="kael_knight",
                        pose="hovering_aura",
                        expression="focused",
                        speed_lines=True,
                        halftone_intensity=0.60,
                        scene_description="Close-up on Sylvan surrounded by glowing forest spirits.",
                        bubbles=[
                            BubbleItem(
                                id="b-as-3",
                                type="speech",
                                speaker="Sylvan",
                                text="Forbidden Art: Kodama Sanctuary Convergence!",
                                x=42.0,
                                y=78.0,
                                tail_dir="bottom",
                            )
                        ],
                        sfx_stamps=[],
                    ),
                    ComicPanel(
                        panel_number=3,
                        layout_slot=2,
                        camera_angle="dutch_tilt",
                        setting="rooftop_sunset",
                        lighting_mood="noir_shadow",
                        primary_character="aria_sky_pirate",
                        secondary_character="kael_knight",
                        pose="shocked_recoil",
                        expression="determined",
                        speed_lines=True,
                        halftone_intensity=0.55,
                        scene_description="High-speed dash across the tiled rooftops.",
                        bubbles=[
                            BubbleItem(
                                id="b-as-4",
                                type="speech",
                                speaker="Aria",
                                text="One hundred wind-steps in a single breath!",
                                x=44.0,
                                y=22.0,
                                tail_dir="bottom",
                            )
                        ],
                        sfx_stamps=[
                            SfxStamp(id="s-as-3", text="WHOOSH! 風", color="#e11d48", stroke="#090b10", angle=-12.0, scale=1.0, x=74.0, y=26.0)
                        ],
                    ),
                    ComicPanel(
                        panel_number=4,
                        layout_slot=3,
                        camera_angle="extreme_closeup",
                        setting="star_train",
                        lighting_mood="crimson_alert",
                        primary_character="kael_knight",
                        secondary_character="sylvan_spirit",
                        pose="heroic_stance",
                        expression="determined",
                        speed_lines=True,
                        halftone_intensity=0.55,
                        scene_description="Sir Kael raises the glowing Sun-Forged Lantern Shield.",
                        bubbles=[
                            BubbleItem(
                                id="b-as-5",
                                type="speech",
                                speaker="Sir Kael",
                                text="By this lantern's oath, the darkness shall not pass!",
                                x=48.0,
                                y=78.0,
                                tail_dir="bottom",
                            )
                        ],
                        sfx_stamps=[],
                    ),
                    ComicPanel(
                        panel_number=5,
                        layout_slot=4,
                        camera_angle="wide_clash",
                        setting="airship_clouds",
                        lighting_mood="crimson_alert",
                        primary_character="aria_sky_pirate",
                        secondary_character="kael_knight",
                        pose="clashing_blades",
                        expression="furious",
                        speed_lines=True,
                        halftone_intensity=0.60,
                        scene_description="Double-wide finishing clash across the thunderclouds!",
                        bubbles=[
                            BubbleItem(
                                id="b-as-6",
                                type="scream",
                                speaker="Aria & Kael",
                                text="SEAL OF THE HORIZON: FINAL RESONANCE!!",
                                x=36.0,
                                y=20.0,
                                tail_dir="bottom",
                            )
                        ],
                        sfx_stamps=[
                            SfxStamp(id="s-as-4", text="DOKOOM! ドーン", color="#e11d48", stroke="#090b10", angle=-8.0, scale=1.2, x=74.0, y=24.0)
                        ],
                    ),
                ],
            )
        ],
    )

    # 3. Cyberpunk Noir Showcase
    issue_noir = ComicIssue(
        id="showcase-neon-ronin",
        title="NEON RONIN: CLOCKWORK ECLIPSE",
        subtitle="Cyberpunk Noir Graphic Novel",
        issue_number=1,
        series_name="NEO-HARBOR CHRONICLES",
        style_id="cyberpunk_noir",
        premise="Above the rain-slicked rooftops of the Clockwork Harbor, Aria and Inspector Kael track a rogue automaton through the midnight neon rain.",
        cast=[
            CHARACTER_ARCHETYPES["aria_sky_pirate"],
            CHARACTER_ARCHETYPES["kael_knight"],
            CHARACTER_ARCHETYPES["milo_alchemist"],
        ],
        created_at=now,
        updated_at=now,
        engine_used=SHOWCASE_ENGINE_TAG,
        cover_badge="NEON RAIN & CHROME",
        pages=[
            ComicPage(
                page_number=1,
                title="Page 1: Rain Over Sector 9",
                layout_template="grid_4",
                panels=[
                    ComicPanel(
                        panel_number=1,
                        layout_slot=0,
                        camera_angle="wide_clash",
                        setting="ramen_night",
                        lighting_mood="neon_rain",
                        primary_character="kael_knight",
                        secondary_character="aria_sky_pirate",
                        pose="tactical_scan",
                        expression="focused",
                        speed_lines=False,
                        halftone_intensity=0.35,
                        scene_description="Rainy midnight lantern alley outside the noodle bar.",
                        bubbles=[
                            BubbleItem(
                                id="b-nr-1",
                                type="caption",
                                speaker="NARRATOR",
                                text="HARBOR SECTOR 9 — 02:14 AM. RAIN HISSES AGAINST WARM LANTERN GLASS...",
                                x=32.0,
                                y=16.0,
                                tail_dir="none",
                            )
                        ],
                        sfx_stamps=[],
                    ),
                    ComicPanel(
                        panel_number=2,
                        layout_slot=1,
                        camera_angle="wide_clash",
                        setting="rooftop_sunset",
                        lighting_mood="neon_rain",
                        primary_character="aria_sky_pirate",
                        secondary_character="kael_knight",
                        pose="shocked_recoil",
                        expression="determined",
                        speed_lines=True,
                        halftone_intensity=0.35,
                        scene_description="Pursuit across the clocktower rooftops.",
                        bubbles=[
                            BubbleItem(
                                id="b-nr-2",
                                type="speech",
                                speaker="Aria",
                                text="Target spotted leaping toward the clocktower spire!",
                                x=42.0,
                                y=20.0,
                                tail_dir="bottom",
                            )
                        ],
                        sfx_stamps=[
                            SfxStamp(id="s-nr-1", text="WHOOSH! 風", color="#00f5d4", stroke="#090b10", angle=-12.0, scale=1.0, x=74.0, y=24.0)
                        ],
                    ),
                    ComicPanel(
                        panel_number=3,
                        layout_slot=2,
                        camera_angle="wide_clash",
                        setting="star_train",
                        lighting_mood="dramatic_rim",
                        primary_character="kael_knight",
                        secondary_character="milo_alchemist",
                        pose="heroic_stance",
                        expression="determined",
                        speed_lines=False,
                        halftone_intensity=0.35,
                        scene_description="The midnight express racing across the flooded tracks.",
                        bubbles=[
                            BubbleItem(
                                id="b-nr-3",
                                type="radio",
                                speaker="Inspector Kael",
                                text="All units: the courier has boarded the Midnight Express!",
                                x=42.0,
                                y=20.0,
                                tail_dir="bottom",
                            )
                        ],
                        sfx_stamps=[],
                    ),
                    ComicPanel(
                        panel_number=4,
                        layout_slot=3,
                        camera_angle="wide_clash",
                        setting="temple_ruins",
                        lighting_mood="neon_rain",
                        primary_character="milo_alchemist",
                        secondary_character="aria_sky_pirate",
                        pose="charging_attack",
                        expression="furious",
                        speed_lines=True,
                        halftone_intensity=0.40,
                        scene_description="Glowing circuit-rune activation in the underground sanctum.",
                        bubbles=[
                            BubbleItem(
                                id="b-nr-4",
                                type="scream",
                                speaker="Milo",
                                text="SYSTEM OVERRIDE: FULL RUNE RESONANCE!",
                                x=40.0,
                                y=18.0,
                                tail_dir="bottom",
                            )
                        ],
                        sfx_stamps=[
                            SfxStamp(id="s-nr-2", text="SPARK! パチッ", color="#00f5d4", stroke="#090b10", angle=10.0, scale=1.05, x=74.0, y=24.0)
                        ],
                    ),
                ],
            )
        ],
    )

    # 4. Classic American Superhero Showcase
    issue_super = ComicIssue(
        id="showcase-solar-citadel",
        title="SOLAR GUARDIANS: SKY CITADEL",
        subtitle="Classic American Superhero",
        issue_number=42,
        series_name="CITADEL COMICS GROUP",
        style_id="american_superhero",
        premise="When the Iron Dreadnought attacks the Floating Citadel, Captain Starlight, Aria, and Milo unite to defend the horizon!",
        cast=[
            CHARACTER_ARCHETYPES["kael_knight"],
            CHARACTER_ARCHETYPES["aria_sky_pirate"],
            CHARACTER_ARCHETYPES["milo_alchemist"],
        ],
        created_at=now,
        updated_at=now,
        engine_used=SHOWCASE_ENGINE_TAG,
        cover_badge="BOLD HALFTONES",
        pages=[
            ComicPage(
                page_number=1,
                title="Page 1: Battle for the Sky Citadel!",
                layout_template="grid_4",
                panels=[
                    ComicPanel(
                        panel_number=1,
                        layout_slot=0,
                        camera_angle="wide_clash",
                        setting="sky_island",
                        lighting_mood="solar_flare",
                        primary_character="kael_knight",
                        secondary_character="aria_sky_pirate",
                        pose="heroic_stance",
                        expression="determined",
                        speed_lines=True,
                        halftone_intensity=0.55,
                        scene_description="Heroic view of the floating island citadel.",
                        bubbles=[
                            BubbleItem(
                                id="b-sc-1",
                                type="caption",
                                speaker="MEANWHILE",
                                text="HIGH ABOVE THE CLOUDS AT THE SOLAR CITADEL...",
                                x=30.0,
                                y=16.0,
                                tail_dir="none",
                            )
                        ],
                        sfx_stamps=[],
                    ),
                    ComicPanel(
                        panel_number=2,
                        layout_slot=1,
                        camera_angle="extreme_closeup",
                        setting="clockwork_town",
                        lighting_mood="dramatic_rim",
                        primary_character="kael_knight",
                        secondary_character="milo_alchemist",
                        pose="heroic_stance",
                        expression="determined",
                        speed_lines=True,
                        halftone_intensity=0.55,
                        scene_description="Sir Kael raises his glowing Starlight Shield.",
                        bubbles=[
                            BubbleItem(
                                id="b-sc-2",
                                type="speech",
                                speaker="Sir Kael",
                                text="Raise the Starlight Shield! Not one cannon shell gets through!",
                                x=44.0,
                                y=78.0,
                                tail_dir="bottom",
                            )
                        ],
                        sfx_stamps=[
                            SfxStamp(id="s-sc-1", text="BAM! バン", color="#ffbe0b", stroke="#d90429", angle=-12.0, scale=1.05, x=75.0, y=22.0)
                        ],
                    ),
                    ComicPanel(
                        panel_number=3,
                        layout_slot=2,
                        camera_angle="wide_clash",
                        setting="airship_clouds",
                        lighting_mood="crimson_alert",
                        primary_character="aria_sky_pirate",
                        secondary_character="kael_knight",
                        pose="clashing_blades",
                        expression="furious",
                        speed_lines=True,
                        halftone_intensity=0.60,
                        scene_description="Airship dogfight in the clouds.",
                        bubbles=[
                            BubbleItem(
                                id="b-sc-3",
                                type="scream",
                                speaker="Captain Aria",
                                text="FULL THROTTLE INTO THE THUNDERHEAD!",
                                x=38.0,
                                y=20.0,
                                tail_dir="bottom",
                            )
                        ],
                        sfx_stamps=[
                            SfxStamp(id="s-sc-2", text="KA-BOOM! 爆", color="#ef4444", stroke="#fef08a", angle=6.0, scale=1.15, x=72.0, y=76.0)
                        ],
                    ),
                    ComicPanel(
                        panel_number=4,
                        layout_slot=3,
                        camera_angle="wide_clash",
                        setting="temple_ruins",
                        lighting_mood="solar_flare",
                        primary_character="milo_alchemist",
                        secondary_character="kael_knight",
                        pose="charging_attack",
                        expression="determined",
                        speed_lines=True,
                        halftone_intensity=0.55,
                        scene_description="Golden rune blast sealing the breach.",
                        bubbles=[
                            BubbleItem(
                                id="b-sc-4",
                                type="scream",
                                speaker="Milo",
                                text="SOLAR RUNE CONVERGENCE — ACTIVATE!",
                                x=38.0,
                                y=20.0,
                                tail_dir="bottom",
                            )
                        ],
                        sfx_stamps=[],
                    ),
                ],
            )
        ],
    )

    return [issue_ghibli, issue_manga, issue_noir, issue_super]


def ensure_showcase_issues() -> None:
    for showcase in _build_showcase_issues():
        target = issues_dir() / f"{showcase.id}.json"
        needs_rebuild = True
        if target.is_file():
            try:
                existing = ComicIssue.model_validate_json(target.read_text(encoding="utf-8"))
                if existing.engine_used == SHOWCASE_ENGINE_TAG:
                    needs_rebuild = False
            except Exception:
                needs_rebuild = True
        if needs_rebuild:
            save_issue(showcase, render_missing=True)
