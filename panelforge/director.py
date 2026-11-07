"""Multi-Agent Comic Scriptwriter, Live Gemini AI Director & Storyboard Engine for PanelForge."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import random
import urllib.request
import uuid
from typing import Any

import httpx

from panelforge.catalog import (
    ACTION_POSES,
    CAMERA_ANGLES,
    CHARACTER_ARCHETYPES,
    EMOTION_EXPRESSIONS,
    LAYOUT_TEMPLATES,
    LIGHTING_MOODS,
    PANEL_SETTINGS,
    SFX_PRESETS,
    STYLE_CATALOG,
)
from panelforge.config import StudioSettings, load_settings
from panelforge.models import (
    BubbleItem,
    CharacterProfile,
    ComicIssue,
    ComicPage,
    ComicPanel,
    GenerateIssueRequest,
    SfxStamp,
)


def _now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _pick_setting_sequence(premise: str, style_id: str, rng: random.Random) -> list[str]:
    all_settings = [s["id"] for s in PANEL_SETTINGS]
    low = premise.lower()
    if any(k in low for k in ("forest", "spirit", "kodama", "shrine", "tree", "temple", "rune")):
        base = ["spirit_forest", "temple_ruins", "sky_island", "star_train", "clockwork_town", "ramen_night"]
    elif any(k in low for k in ("train", "star", "ocean", "midnight", "express", "lantern")):
        base = ["star_train", "clockwork_town", "ramen_night", "sky_island", "spirit_forest", "temple_ruins"]
    elif any(k in low for k in ("harbor", "clockwork", "town", "alley", "rain", "rooftop", "noir")):
        base = ["clockwork_town", "rooftop_sunset", "ramen_night", "airship_clouds", "sky_island", "star_train"]
    elif style_id == "shonen_manga":
        base = ["temple_ruins", "spirit_forest", "airship_clouds", "rooftop_sunset", "sky_island", "star_train"]
    elif style_id == "cyberpunk_noir":
        base = ["ramen_night", "rooftop_sunset", "clockwork_town", "star_train", "airship_clouds", "temple_ruins"]
    else:
        base = ["sky_island", "airship_clouds", "clockwork_town", "temple_ruins", "rooftop_sunset", "star_train"]

    extra = [s for s in all_settings if s not in base]
    rng.shuffle(extra)
    seq = base + extra
    offset = rng.randint(0, max(0, len(seq) - 1))
    return seq[offset:] + seq[:offset]


def _default_ai_art_spec(rng: random.Random, panel_number: int) -> dict[str, Any]:
    sky_palettes = [
        ["#1d3557", "#457b9d", "#f4a261"],
        ["#240046", "#5a189a", "#ff9e00"],
        ["#0f4c5c", "#38a3a5", "#ffd166"],
        ["#3d405b", "#e07a5f", "#f2cc8f"],
        ["#10002b", "#3c096c", "#72efdd"],
        ["#003049", "#d62828", "#fcbf49"],
    ]
    terrain_palettes = [
        ["#2d6a4f", "#40916c", "#74c69d"],
        ["#3a5a40", "#588157", "#a3b18a"],
        ["#264653", "#2a9d8f", "#e9c46a"],
        ["#4a4e69", "#9a8c98", "#c9ada7"],
        ["#1d3557", "#457b9d", "#a8dadc"],
    ]
    celestials = ["golden_sun", "crescent_moon", "aurora", "twin_moons", "shooting_stars", "rainbow"]
    weathers = ["fireflies", "starlight", "petals", "snowflakes", "sunbeams", "sparks"]
    return {
        "sky_colors": rng.choice(sky_palettes),
        "terrain_colors": rng.choice(terrain_palettes),
        "celestial": celestials[(rng.randint(0, 99) + panel_number) % len(celestials)],
        "weather": weathers[(rng.randint(0, 99) + panel_number * 2) % len(weathers)],
        "hue_shift": rng.choice([-22, -16, -10, 10, 16, 22]),
    }


def _build_procedural_panel(
    panel_number: int,
    slot_idx: int,
    total_panels_on_page: int,
    page_number: int,
    premise: str,
    style_id: str,
    cast: list[CharacterProfile],
    rng: random.Random,
) -> ComicPanel:
    style = STYLE_CATALOG.get(style_id, STYLE_CATALOG["ghibli_anime"])
    hero = cast[0] if cast else CHARACTER_ARCHETYPES["aria_sky_pirate"]
    ally = cast[1] if len(cast) > 1 else CHARACTER_ARCHETYPES["milo_alchemist"]
    mystic = cast[2] if len(cast) > 2 else CHARACTER_ARCHETYPES["sylvan_spirit"]
    villain = cast[-1] if len(cast) > 1 else CHARACTER_ARCHETYPES["kael_knight"]

    seq = _pick_setting_sequence(premise, style_id, rng)
    setting = seq[(panel_number - 1) % len(seq)]

    hero_short = hero.name.split(" (")[0]
    ally_short = ally.name.split(" (")[0]
    villain_short = villain.name.split(" (")[0]

    if slot_idx == 0:
        camera = "aerial_city" if page_number == 1 else "wide_clash"
        pose = "heroic_stance"
        expr = "determined"
        primary_id = hero.id
        secondary_id = ally.id
        mood = "sunset_gold" if style_id == "ghibli_anime" else "dramatic_rim"
        sfx_key = "whoosh"
        beat = f"Establishing wide shot over {setting.replace('_', ' ')}: {hero.name} surveys the horizon — {premise[:100]}"
        bubbles = [
            BubbleItem(
                id=f"bub-{uuid.uuid4().hex[:6]}",
                type="caption",
                speaker="NARRATOR",
                text=f"{premise[:92].rstrip('.')}...",
                x=27.0,
                y=15.0,
                tail_dir="none",
            ),
            BubbleItem(
                id=f"bub-{uuid.uuid4().hex[:6]}",
                type="speech",
                speaker=hero_short,
                text=f"Steady on the helm, {ally_short}! Look through the clouds ahead!",
                x=68.0,
                y=78.0,
                tail_dir="left",
            ),
        ]
    elif slot_idx == 1:
        camera = "extreme_closeup"
        pose = "tactical_scan"
        expr = "focused"
        primary_id = ally.id
        secondary_id = hero.id
        mood = "solar_flare"
        sfx_key = "zap"
        beat = f"Character portrait cut-in on {ally.name} reading the ancient compass: {premise[:75]}"
        bubbles = [
            BubbleItem(
                id=f"bub-{uuid.uuid4().hex[:6]}",
                type="speech",
                speaker=ally_short,
                text="The aether readings are resonating! The ancient core is waking up!",
                x=46.0,
                y=78.0,
                tail_dir="bottom",
            )
        ]
    elif slot_idx == total_panels_on_page - 1:
        camera = "wide_clash"
        pose = "clashing_blades"
        expr = "furious"
        primary_id = hero.id
        secondary_id = villain.id
        mood = "sunset_gold" if style_id == "ghibli_anime" else "crimson_alert"
        sfx_key = "krakoom" if page_number == 1 else "boom"
        beat = f"Climactic sky-high confrontation! {hero.name} and {ally.name} face the tempest: {premise[:80]}"
        bubbles = [
            BubbleItem(
                id=f"bub-{uuid.uuid4().hex[:6]}",
                type="scream",
                speaker=hero_short,
                text="HOLD FAST TO THE WIND — WE FLY THROUGH THE EYE OF THE STORM!",
                x=32.0,
                y=20.0,
                tail_dir="bottom",
            ),
            BubbleItem(
                id=f"bub-{uuid.uuid4().hex[:6]}",
                type="speech",
                speaker=villain_short,
                text="The ancient sky-citadel answers only to those who dare!",
                x=72.0,
                y=78.0,
                tail_dir="left",
            ),
        ]
    else:
        camera = "over_shoulder" if slot_idx == 2 else rng.choice(["low_hero", "dutch_tilt"])
        pose = rng.choice(["charging_attack", "shocked_recoil", "hovering_aura"])
        expr = rng.choice(["smirking", "shocked", "determined"])
        spk_profile = mystic if slot_idx == 2 else (villain if slot_idx % 2 == 0 else hero)
        primary_id = spk_profile.id
        secondary_id = hero.id if primary_id != hero.id else ally.id
        mood = rng.choice([m["id"] for m in LIGHTING_MOODS])
        sfx_key = rng.choice(["clang", "menacing", "pow", "thwip"])
        beat = f"Dynamic beat: {spk_profile.name} moves across {setting.replace('_', ' ')} ({pose.replace('_', ' ')}) — {premise[:70]}"
        bubbles = [
            BubbleItem(
                id=f"bub-{uuid.uuid4().hex[:6]}",
                type="thought" if expr == "focused" else "speech",
                speaker=spk_profile.name.split(" (")[0],
                text=spk_profile.tagline,
                x=36.0,
                y=22.0,
                tail_dir="bottom",
            )
        ]

    preset = SFX_PRESETS[sfx_key]
    sfx_list = [
        SfxStamp(
            id=f"sfx-{uuid.uuid4().hex[:6]}",
            text=preset["text"],
            color=preset["color"],
            stroke=preset["stroke"],
            angle=preset["angle"],
            scale=preset["scale"],
            x=74.0,
            y=22.0,
        )
    ]

    return ComicPanel(
        panel_number=panel_number,
        layout_slot=slot_idx,
        camera_angle=camera,
        setting=setting,
        lighting_mood=mood,
        primary_character=primary_id,
        secondary_character=secondary_id,
        pose=pose,
        expression=expr,
        speed_lines=bool(style.get("speed_lines_default", False) or slot_idx == total_panels_on_page - 1),
        halftone_intensity=float(style.get("halftone_default", 0.15)),
        scene_description=beat,
        art_seed=rng.randint(1000, 99999999),
        ai_art_spec=_default_ai_art_spec(rng, panel_number),
        bubbles=bubbles,
        sfx_stamps=sfx_list,
    )


def _try_gemini_script_and_art_enrichment(
    issue: ComicIssue,
    settings: StudioSettings,
) -> bool:
    """Calls live Gemini AI (`gemini-flash-lite-latest` / `gemini-2.5-flash`) to write custom panel dialogue, captions, and visual art specs."""
    gem_key = settings.effective_gemini_key()
    if not gem_key:
        return False

    total_panels = sum(len(p.panels) for p in issue.pages)
    cast_names = ", ".join(c.name.split(" (")[0] for c in issue.cast)
    prompt = (
        "You are a master Comic Book & Studio Ghibli Manga Writer and Art Director.\n"
        f"Comic Title: {issue.title}\n"
        f"Story Premise: {issue.premise}\n"
        f"Art Style: {issue.style_id}\n"
        f"Starring Cast: {cast_names}\n"
        f"Total Panels across {len(issue.pages)} pages: {total_panels}\n\n"
        "Return ONLY valid JSON with a 'panels' array of length "
        f"{total_panels}. Each item in 'panels' must have:\n"
        "{\n"
        '  "scene_description": "vivid visual art prompt for this comic panel",\n'
        '  "caption": "optional short narrator box text (or empty string)",\n'
        '  "speaker": "character name speaking",\n'
        '  "dialogue": "punchy comic dialogue line (max 16 words)",\n'
        '  "sky_colors": ["#hex1", "#hex2", "#hex3"],\n'
        '  "terrain_colors": ["#hex4", "#hex5", "#hex6"],\n'
        '  "celestial": "golden_sun|crescent_moon|aurora|twin_moons|shooting_stars|rainbow",\n'
        '  "weather": "fireflies|starlight|petals|snowflakes|sunbeams|sparks"\n'
        "}"
    )

    for model_name in [settings.effective_model(), "gemini-flash-lite-latest", "gemini-2.5-flash"]:
        if not model_name:
            continue
        try:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model_name}:generateContent?key={gem_key}"
            )
            payload = json.dumps(
                {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {
                        "temperature": 0.92,
                        "responseMimeType": "application/json",
                    },
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=14) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
                parsed = json.loads(raw_text)
                ai_panels = parsed.get("panels") if isinstance(parsed, dict) else None
                if not isinstance(ai_panels, list) or not ai_panels:
                    continue

                idx = 0
                for page in issue.pages:
                    for pan in page.panels:
                        if idx < len(ai_panels) and isinstance(ai_panels[idx], dict):
                            item = ai_panels[idx]
                            if item.get("scene_description"):
                                pan.scene_description = str(item["scene_description"])[:220]
                            if isinstance(item.get("sky_colors"), list) and len(item["sky_colors"]) >= 2:
                                pan.ai_art_spec["sky_colors"] = item["sky_colors"][:3]
                            if isinstance(item.get("terrain_colors"), list) and len(item["terrain_colors"]) >= 2:
                                pan.ai_art_spec["terrain_colors"] = item["terrain_colors"][:3]
                            if item.get("celestial"):
                                pan.ai_art_spec["celestial"] = str(item["celestial"])
                            if item.get("weather"):
                                pan.ai_art_spec["weather"] = str(item["weather"])

                            dialogue = str(item.get("dialogue") or "").strip()
                            speaker = str(item.get("speaker") or "").strip()
                            caption = str(item.get("caption") or "").strip()
                            if dialogue and pan.bubbles:
                                speech_bub = next((b for b in pan.bubbles if b.type != "caption"), pan.bubbles[-1])
                                speech_bub.text = dialogue[:125]
                                if speaker:
                                    speech_bub.speaker = speaker[:24]
                            if caption and pan.bubbles:
                                cap_bub = next((b for b in pan.bubbles if b.type == "caption"), None)
                                if cap_bub:
                                    cap_bub.text = caption[:115]
                        idx += 1
                issue.engine_used = f"gemini:{model_name}"
                return True
        except Exception:
            continue
    return False


def _try_ollama_script_enrichment(
    issue: ComicIssue,
    ollama_url: str,
    ollama_model: str,
) -> bool:
    """Optionally enriches dialogue lines via local Ollama if reachable."""
    try:
        prompt = (
            f"Write snappy Studio Ghibli / comic book dialogue JSON for '{issue.title}'. "
            f"Premise: {issue.premise}. Return a JSON object with a 'lines' array of 4 short punchy quotes (max 14 words each)."
        )
        r = httpx.post(
            f"{ollama_url.rstrip('/')}/api/generate",
            json={"model": ollama_model, "prompt": prompt, "stream": False, "format": "json"},
            timeout=3.5,
        )
        if r.status_code != 200:
            return False
        raw = r.json().get("response", "{}")
        parsed = json.loads(raw)
        lines = parsed.get("lines", [])
        if isinstance(lines, list) and lines:
            idx = 0
            for page in issue.pages:
                for pan in page.panels:
                    for bub in pan.bubbles:
                        if bub.type == "speech" and idx < len(lines) and isinstance(lines[idx], str):
                            bub.text = lines[idx][:110]
                            idx += 1
            return True
    except Exception:
        pass
    return False


def generate_comic_issue(req: GenerateIssueRequest) -> ComicIssue:
    settings = load_settings()
    eff_provider = settings.effective_provider()
    eff_model = settings.effective_model()

    style_id = req.style_id if req.style_id in STYLE_CATALOG else "ghibli_anime"
    layout_id = req.layout_template if req.layout_template in LAYOUT_TEMPLATES else "grid_4"

    cast: list[CharacterProfile] = []
    for cid in req.cast_ids:
        if cid in CHARACTER_ARCHETYPES:
            cast.append(CHARACTER_ARCHETYPES[cid])
    if not cast:
        cast = [
            CHARACTER_ARCHETYPES["aria_sky_pirate"],
            CHARACTER_ARCHETYPES["milo_alchemist"],
            CHARACTER_ARCHETYPES["sylvan_spirit"],
            CHARACTER_ARCHETYPES["kael_knight"],
        ]

    # Include fresh uuid4 entropy so no two generated comic books ever look the same
    unique_entropy = uuid.uuid4().hex
    seed_int = int(
        hashlib.sha256(f"{req.title}:{req.premise}:{style_id}:{layout_id}:{unique_entropy}".encode("utf-8")).hexdigest()[:8],
        16,
    )
    rng = random.Random(seed_int)

    issue_id = f"issue-{uuid.uuid4().hex[:8]}"
    auto_title = req.title.strip() or f"CHRONICLES OF {cast[0].name.split(' (')[0].upper()}"

    pages: list[ComicPage] = []
    global_panel_num = 1
    for p_idx in range(1, req.page_count + 1):
        page_layout = layout_id if p_idx == 1 else ("action_6" if layout_id == "grid_4" and p_idx % 2 == 0 else layout_id)
        panel_count = LAYOUT_TEMPLATES[page_layout]["panel_count"]
        panels: list[ComicPanel] = []
        for s_idx in range(panel_count):
            pan = _build_procedural_panel(
                panel_number=global_panel_num,
                slot_idx=s_idx,
                total_panels_on_page=panel_count,
                page_number=p_idx,
                premise=req.premise,
                style_id=style_id,
                cast=cast,
                rng=rng,
            )
            panels.append(pan)
            global_panel_num += 1
        pages.append(
            ComicPage(
                page_number=p_idx,
                title=f"Page {p_idx}: {'Opening Act' if p_idx == 1 else f'Act {p_idx} — Into the Storm'}",
                layout_template=page_layout,
                panels=panels,
            )
        )

    now = _now_iso()
    issue = ComicIssue(
        id=issue_id,
        title=auto_title,
        subtitle=STYLE_CATALOG[style_id]["name"],
        issue_number=rng.randint(1, 99),
        series_name="PANELFORGE STUDIO PRESENTS",
        style_id=style_id,
        premise=req.premise,
        cast=cast,
        pages=pages,
        created_at=now,
        updated_at=now,
        engine_used=f"{eff_provider}:{eff_model}",
        cover_badge=STYLE_CATALOG[style_id]["badge"],
    )

    if eff_provider == "gemini":
        _try_gemini_script_and_art_enrichment(issue, settings)
    elif eff_provider == "ollama":
        _try_ollama_script_enrichment(issue, settings.ollama_url, settings.ollama_model)

    return issue


def reroll_panel_beat(issue: ComicIssue, page_number: int, panel_number: int) -> ComicPanel:
    """Re-rolls a single panel's AI art seed, camera angle, pose, setting, SFX, and dialogue beat."""
    rng = random.Random(int(uuid.uuid4().hex[:8], 16))
    hero = issue.cast[0] if issue.cast else CHARACTER_ARCHETYPES["aria_sky_pirate"]
    villain = issue.cast[-1] if len(issue.cast) > 1 else CHARACTER_ARCHETYPES["kael_knight"]

    target_panel: ComicPanel | None = None
    for page in issue.pages:
        if page.page_number == page_number:
            for pan in page.panels:
                if pan.panel_number == panel_number:
                    target_panel = pan
                    break
    if not target_panel:
        raise ValueError(f"Panel {panel_number} on page {page_number} not found")

    target_panel.camera_angle = rng.choice([c["id"] for c in CAMERA_ANGLES])
    target_panel.setting = rng.choice([s["id"] for s in PANEL_SETTINGS])
    target_panel.pose = rng.choice([p["id"] for p in ACTION_POSES])
    target_panel.expression = rng.choice([e["id"] for e in EMOTION_EXPRESSIONS])
    target_panel.lighting_mood = rng.choice([m["id"] for m in LIGHTING_MOODS])
    target_panel.art_seed = rng.randint(1000, 99999999)
    target_panel.ai_art_spec = _default_ai_art_spec(rng, panel_number)

    fresh_lines = [
        "Look! The wind currents are parting around the floating island!",
        "The clockwork compass is spinning wild — hold onto the rigging!",
        "Listen... the Kodama forest spirits are showing us the hidden path!",
        "Igniting the golden rune circle — stand back, everyone!",
        "The Starlight Express is arriving across the midnight sea!",
    ]
    if target_panel.bubbles:
        target_panel.bubbles[0].text = rng.choice(fresh_lines)
    else:
        target_panel.bubbles.append(
            BubbleItem(
                id=f"bub-{uuid.uuid4().hex[:6]}",
                type="speech",
                speaker=hero.name.split(" (")[0],
                text=rng.choice(fresh_lines),
                x=32.0,
                y=24.0,
                tail_dir="bottom",
            )
        )
    target_panel.scene_description = (
        f"Director Cut Re-Roll (AI Panel Art Synthesis #{target_panel.art_seed % 10000}): {hero.name} & {villain.name} in "
        f"{target_panel.setting.replace('_', ' ')} ({target_panel.camera_angle.replace('_', ' ')} / {target_panel.pose.replace('_', ' ')})."
    )
    return target_panel
