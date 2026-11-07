"""Studio Ghibli Painted Asset & Multi-Style Comic Panel / Page Renderer (Pillow PNG)."""

from __future__ import annotations

import hashlib
import io
import math
import random
import textwrap
from functools import lru_cache
from pathlib import Path
from typing import Tuple

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from panelforge.catalog import CHARACTER_ARCHETYPES, LAYOUT_TEMPLATES, STYLE_CATALOG
from panelforge.models import CharacterProfile, ComicIssue, ComicPage, ComicPanel

ASSETS_DIR = Path(__file__).resolve().parent / "static" / "assets" / "ghibli"

SCENE_ASSET_MAP: dict[str, str] = {
    "sky_island": "scene_sky_island.jpg",
    "airship_clouds": "scene_airship_dogfight.jpg",
    "spirit_forest": "scene_spirit_forest.jpg",
    "temple_ruins": "scene_temple_spell.jpg",
    "clockwork_town": "scene_clockwork_town.jpg",
    "rooftop_sunset": "scene_rooftop_chase.jpg",
    "star_train": "scene_star_train.jpg",
    "ramen_night": "scene_ramen_night.jpg",
    # Legacy setting compatibility
    "neon_rooftop": "scene_rooftop_chase.jpg",
    "starship_bridge": "scene_sky_island.jpg",
    "cyber_alley": "scene_ramen_night.jpg",
    "ancient_shrine": "scene_spirit_forest.jpg",
    "quantum_lab": "scene_temple_spell.jpg",
    "dimensional_rift": "scene_star_train.jpg",
}

CHARACTER_ASSET_MAP: dict[str, str] = {
    "aria_sky_pirate": "char_sky_pirate.jpg",
    "milo_alchemist": "char_alchemist.jpg",
    "sylvan_spirit": "char_forest_spirit.jpg",
    "kael_knight": "char_starlight_knight.jpg",
    # Legacy character compatibility
    "vanguard": "char_sky_pirate.jpg",
    "astra_bolt": "char_alchemist.jpg",
    "nyx_alchemist": "char_forest_spirit.jpg",
    "detective_kael": "char_starlight_knight.jpg",
    "captain_starlight": "char_starlight_knight.jpg",
    "rex_titan": "char_starlight_knight.jpg",
}

ALL_SCENE_FILES: list[str] = [
    "scene_sky_island.jpg",
    "scene_airship_dogfight.jpg",
    "scene_clockwork_town.jpg",
    "scene_rooftop_chase.jpg",
    "scene_spirit_forest.jpg",
    "scene_temple_spell.jpg",
    "scene_star_train.jpg",
    "scene_ramen_night.jpg",
    "ai_fox_forest.jpg",
    "ai_sky_whale_ship.jpg",
    "ai_underwater_library.jpg",
    "ai_lantern_festival.jpg",
    "ai_sky_island.jpg",
    "ai_spirit_forest.jpg",
    "ai_star_train.jpg",
    "ai_treehouse_bakery.jpg",
    "ai_aurora_observatory.jpg",
    "ai_seaside_harbor.jpg",
    "ai_mushroom_cavern.jpg",
    "ai_sunflower_windmill.jpg",
    "ai_cloud_castle_library.jpg",
    "ai_rainy_countryside.jpg",
    "ai_coral_reef_palace.jpg",
    "ai_starlit_desert_oasis.jpg",
    "ai_cherry_blossom_bridge.jpg",
    "ai_clockwork_toyshop.jpg",
    "ai_highland_dragon_meadow.jpg",
    "ai_midnight_botanical_garden.jpg",
    "ai_canyon_steam_viaduct.jpg",
    "ai_redwood_treetop_village.jpg",
    "ai_cosmic_space_dome.jpg",
    "ai_alpine_winter_carousel.jpg",
    "ai_wisteria_sunken_courtyard.jpg",
    "ai_lavender_bay_biplane.jpg",
    "ai_attic_astronomer_study.jpg",
    "ai_clockwork_town.jpg",
]


def _hex_to_rgb(h: str, default: Tuple[int, int, int] = (245, 158, 11)) -> Tuple[int, int, int]:
    s = str(h or "").strip().lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        return default
    try:
        return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
    except ValueError:
        return default


def _load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ]
    for path in candidates:
        if Path(path).is_file():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


@lru_cache(maxsize=48)
def _load_base_asset(filename: str) -> Image.Image:
    p = ASSETS_DIR / filename
    if p.is_file():
        return Image.open(p).convert("RGB")
    fallback = Image.new("RGB", (768, 768), (56, 142, 214))
    return fallback


def _select_scene_and_char_assets(panel: ComicPanel) -> Tuple[str, str, str]:
    """Selects the painted scene and character portrait filenames for a panel."""
    char_file = CHARACTER_ASSET_MAP.get(panel.primary_character, "char_sky_pirate.jpg")
    sec_char_file = CHARACTER_ASSET_MAP.get(panel.secondary_character, "char_alchemist.jpg")

    existing_scenes = [f for f in ALL_SCENE_FILES if (ASSETS_DIR / f).is_file()]
    if not existing_scenes:
        existing_scenes = ALL_SCENE_FILES[:8]

    # When art_seed > 0, use book/panel unique AI scene selection across all 36 painted plates
    if getattr(panel, "art_seed", 0) > 0:
        desc_low = f"{panel.scene_description} {panel.setting}".lower()
        keyword_hits = [
            f
            for f in existing_scenes
            if any(tok in desc_low for tok in f.replace("ai_", "").replace("scene_", "").replace(".jpg", "").split("_") if len(tok) > 3)
        ]
        pool = keyword_hits if len(keyword_hits) >= 3 else existing_scenes
        idx = (int(panel.art_seed) + panel.panel_number * 7) % len(pool)
        return pool[idx], char_file, sec_char_file

    # Pose-driven scene overrides when user chooses specific action beats
    if panel.pose == "clashing_blades" and panel.setting in ("sky_island", "airship_clouds", "starship_bridge"):
        scene_file = "scene_airship_dogfight.jpg"
    elif panel.pose == "charging_attack" and panel.setting in ("spirit_forest", "temple_ruins", "ancient_shrine", "quantum_lab"):
        scene_file = "scene_temple_spell.jpg"
    elif panel.pose == "shocked_recoil" and panel.setting in ("clockwork_town", "rooftop_sunset", "neon_rooftop"):
        scene_file = "scene_rooftop_chase.jpg"
    elif panel.setting in SCENE_ASSET_MAP:
        scene_file = SCENE_ASSET_MAP[panel.setting]
    else:
        scene_file = existing_scenes[(panel.panel_number - 1) % len(existing_scenes)]

    return scene_file, char_file, sec_char_file


def _crop_and_frame(
    src: Image.Image,
    target_w: int,
    target_h: int,
    focal_x: float = 0.5,
    focal_y: float = 0.5,
    zoom: float = 1.0,
) -> Image.Image:
    """Smart cover-crop with focal point (0..1) and zoom factor (>=1.0)."""
    sw, sh = src.size
    target_aspect = target_w / max(1, target_h)
    src_aspect = sw / max(1, sh)

    if src_aspect > target_aspect:
        base_h = sh
        base_w = int(sh * target_aspect)
    else:
        base_w = sw
        base_h = int(sw / target_aspect)

    crop_w = max(64, int(base_w / max(1.0, zoom)))
    crop_h = max(64, int(base_h / max(1.0, zoom)))

    cx = int(sw * max(0.0, min(1.0, focal_x)))
    cy = int(sh * max(0.0, min(1.0, focal_y)))

    x1 = max(0, min(sw - crop_w, cx - crop_w // 2))
    y1 = max(0, min(sh - crop_h, cy - crop_h // 2))

    cropped = src.crop((x1, y1, x1 + crop_w, y1 + crop_h))
    return cropped.resize((target_w, target_h), Image.Resampling.LANCZOS)


def _camera_framing_params(camera_angle: str, panel_number: int) -> Tuple[float, float, float]:
    """Returns (focal_x, focal_y, zoom) based on camera angle."""
    jitter = ((panel_number * 17) % 11 - 5) * 0.015
    mapping = {
        "wide_clash": (0.50 + jitter, 0.50, 1.02),
        "aerial_city": (0.50, 0.36, 1.05),
        "low_hero": (0.46, 0.62, 1.14),
        "dutch_tilt": (0.55, 0.48, 1.18),
        "over_shoulder": (0.42, 0.52, 1.10),
        "extreme_closeup": (0.50, 0.34, 1.24),
    }
    return mapping.get(camera_angle, (0.50, 0.50, 1.04))


def _composite_character_inset(
    canvas: Image.Image,
    char_img: Image.Image,
    side: str = "right",
    accent_rgb: Tuple[int, int, int] = (245, 158, 11),
) -> None:
    """Draws a crisp manga/comic angled portrait cut-in inset box on the panel."""
    w, h = canvas.size
    inset_w = int(w * 0.34)
    inset_h = int(h * 0.64)
    if inset_w < 90 or inset_h < 90:
        return

    portrait = _crop_and_frame(char_img, inset_w, inset_h, focal_x=0.5, focal_y=0.38, zoom=1.12)

    pad = 12
    ix = w - inset_w - pad if side == "right" else pad
    iy = h - inset_h - pad

    draw = ImageDraw.Draw(canvas)
    # Outer dark shadow + crisp white border + inner ink border
    draw.rectangle([(ix - 5, iy - 5), (ix + inset_w + 5, iy + inset_h + 5)], fill=(12, 14, 20))
    draw.rectangle([(ix - 3, iy - 3), (ix + inset_w + 3, iy + inset_h + 3)], fill=(255, 255, 255))
    canvas.paste(portrait, (ix, iy))
    draw.rectangle([(ix, iy), (ix + inset_w, iy + inset_h)], outline=accent_rgb, width=2)


def _apply_style_filter(
    img: Image.Image,
    style_id: str,
    halftone_intensity: float,
    rng: random.Random,
) -> Image.Image:
    """Applies high-grade artistic post-processing matching the selected comic/manga style."""
    w, h = img.size

    if style_id == "shonen_manga":
        # Authentic Japanese B&W Manga: high-contrast sumi ink + screentone halftone dots
        gray = ImageOps.grayscale(img)
        gray = ImageEnhance.Contrast(gray).enhance(1.55)
        edges = gray.filter(ImageFilter.FIND_EDGES)
        edges_inv = ImageOps.invert(edges)
        edges_Inked = ImageEnhance.Contrast(edges_inv).enhance(2.2)

        blended = ImageChops.multiply(gray, edges_Inked)
        # Convert to warm manga paper RGB
        rgb = ImageOps.colorize(blended, black=(12, 12, 16), white=(250, 248, 243), mid=(145, 142, 138))

        # Overlay authentic manga screentone dots
        tone_alpha = int(85 * max(0.25, halftone_intensity))
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        odraw = ImageDraw.Draw(overlay)
        step = 10
        for y in range(0, h, step):
            offset = (step // 2) if ((y // step) % 2 == 1) else 0
            for x in range(offset, w, step):
                lum = gray.getpixel((min(w - 1, x), min(h - 1, y)))
                if 55 < lum < 205:
                    r = 2 if lum < 130 else 1
                    odraw.ellipse([(x - r, y - r), (x + r, y + r)], fill=(18, 18, 24, tone_alpha))
        return Image.alpha_composite(rgb.convert("RGBA"), overlay).convert("RGB")

    if style_id == "cyberpunk_noir":
        # Neon cyan/magenta duotone shadows & highlights + rain streaks + CRT scanlines
        gray = ImageOps.grayscale(img)
        gray = ImageEnhance.Contrast(gray).enhance(1.35)
        duotone = ImageOps.colorize(gray, black=(8, 11, 28), mid=(92, 24, 115), white=(0, 245, 212))
        blended = Image.blend(img, duotone, alpha=0.58)
        blended = ImageEnhance.Contrast(blended).enhance(1.18)

        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        odraw = ImageDraw.Draw(overlay)
        # Subtle CRT scanlines
        for y in range(0, h, 4):
            odraw.line([(0, y), (w, y)], fill=(6, 10, 22, 34), width=1)
        # Neon rain streaks
        for _ in range(36):
            rx = rng.randint(0, w - 1)
            ry = rng.randint(0, max(1, h - 40))
            odraw.line([(rx, ry), (rx - 12, ry + 32)], fill=(120, 245, 255, 95), width=1)
        return Image.alpha_composite(blended.convert("RGBA"), overlay).convert("RGB")

    if style_id == "american_superhero":
        # Bold four-color superhero ink outlines + saturated primaries + Ben-Day halftone dots
        sat = ImageEnhance.Color(img).enhance(1.42)
        con = ImageEnhance.Contrast(sat).enhance(1.22)
        edges = ImageOps.grayscale(img).filter(ImageFilter.CONTOUR)
        edges_con = ImageEnhance.Contrast(edges).enhance(2.0).convert("RGB")
        inked = ImageChops.multiply(con, edges_con)
        _draw_halftone_dots(inked, max(0.35, halftone_intensity), monochrome=False)
        return inked

    if style_id in ("ligne_claire", "saturday_cartoon"):
        # Clean clear-line contour + luminous flat pop
        sat = ImageEnhance.Color(img).enhance(1.28)
        bright = ImageEnhance.Brightness(sat).enhance(1.05)
        sharp = ImageEnhance.Sharpness(bright).enhance(1.5)
        return sharp

    if style_id in ("watercolor_fable", "indie_watercolor"):
        # Soft storybook watercolor wash + warm parchment tint
        soft = img.filter(ImageFilter.SMOOTH_MORE)
        warm_layer = Image.new("RGB", (w, h), (248, 236, 216))
        blended = Image.blend(soft, warm_layer, alpha=0.14)
        return ImageEnhance.Color(blended).enhance(1.08)

    # Default: "ghibli_anime" — Warm Hayao Miyazaki Gouache & Sunlight Bloom
    sat = ImageEnhance.Color(img).enhance(1.14)
    con = ImageEnhance.Contrast(sat).enhance(1.06)
    # Subtle golden sunlight bloom at top
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    bloom_h = int(h * 0.28)
    for y in range(bloom_h):
        alpha = int(28 * (1.0 - y / max(1, bloom_h)))
        odraw.line([(0, y), (w, y)], fill=(255, 232, 168, alpha))
    res = Image.alpha_composite(con.convert("RGBA"), overlay).convert("RGB")
    if halftone_intensity > 0.22:
        _draw_halftone_dots(res, halftone_intensity * 0.55, monochrome=False)
    return res


def _apply_lighting_mood(img: Image.Image, mood: str) -> Image.Image:
    mood_tints = {
        "sunset_gold": ((255, 180, 72), 0.11),
        "dramatic_rim": ((56, 189, 248), 0.10),
        "solar_flare": ((251, 191, 36), 0.14),
        "neon_rain": ((139, 92, 246), 0.14),
        "noir_shadow": ((15, 23, 42), 0.18),
        "crimson_alert": ((225, 29, 72), 0.15),
    }
    if mood not in mood_tints:
        return img
    rgb, alpha = mood_tints[mood]
    tint = Image.new("RGB", img.size, rgb)
    return Image.blend(img, tint, alpha=alpha)


def _draw_halftone_dots(
    img: Image.Image,
    intensity: float,
    monochrome: bool = False,
) -> None:
    if intensity <= 0.05:
        return
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    spacing = 16
    max_r = max(1, int(3.4 * min(1.0, intensity)))
    dot_alpha = int(58 * min(1.0, intensity))
    dot_rgb = (18, 18, 26, dot_alpha) if monochrome else (255, 224, 130, dot_alpha)

    for y in range(0, h, spacing):
        row_offset = (spacing // 2) if ((y // spacing) % 2 == 1) else 0
        dist_factor = abs(y - h * 0.5) / (h * 0.5)
        r = max(1, int(max_r * (0.35 + 0.65 * dist_factor)))
        for x in range(row_offset, w, spacing):
            odraw.ellipse([(x - r, y - r), (x + r, y + r)], fill=dot_rgb)

    img.paste(Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB"))


def _draw_speed_lines(
    img: Image.Image,
    style_id: str,
    rng: random.Random,
) -> None:
    """Draws crisp comic speed-lines framing the edges while keeping the center painted subject clear."""
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)

    focus_x, focus_y = w // 2, h // 2
    line_count = 60 if style_id == "shonen_manga" else 38
    outer_r = int(math.hypot(w, h) * 0.95)
    inner_r_base = int(min(w, h) * 0.36)

    col_primary = (16, 16, 22, 165) if style_id == "shonen_manga" else (255, 255, 255, 135)
    col_secondary = (0, 245, 212, 145) if style_id == "cyberpunk_noir" else (255, 220, 100, 130)

    for i in range(line_count):
        angle = (2 * math.pi * i) / line_count + rng.uniform(-0.02, 0.02)
        inner_r = inner_r_base + rng.randint(-18, 45)
        x1 = int(focus_x + inner_r * math.cos(angle))
        y1 = int(focus_y + inner_r * math.sin(angle))
        x2 = int(focus_x + outer_r * math.cos(angle))
        y2 = int(focus_y + outer_r * math.sin(angle))
        perp = angle + math.pi / 2
        spread = rng.randint(2, 6)
        x3 = int(x2 + spread * math.cos(perp))
        y3 = int(y2 + spread * math.sin(perp))
        col = col_primary if i % 4 != 0 else col_secondary
        odraw.polygon([(x1, y1), (x2, y2), (x3, y3)], fill=col)

    img.paste(Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB"))


def _shift_image_hue(img: Image.Image, hue_shift_deg: float, sat_boost: float = 1.05) -> Image.Image:
    """Applies a smooth HSV color-world shift so each comic book/panel has a distinct palette."""
    if abs(hue_shift_deg) < 2.0 and abs(sat_boost - 1.0) < 0.02:
        return img
    hsv = img.convert("HSV")
    h_ch, s_ch, v_ch = hsv.split()
    shift_byte = int((hue_shift_deg / 360.0) * 255) % 256
    h_lut = [(i + shift_byte) % 256 for i in range(256)]
    s_lut = [min(255, max(0, int(i * sat_boost))) for i in range(256)]
    h_ch = h_ch.point(h_lut)
    s_ch = s_ch.point(s_lut)
    return Image.merge("HSV", (h_ch, s_ch, v_ch)).convert("RGB")


def _synthesize_ai_atmosphere_particles(
    img: Image.Image,
    panel: ComicPanel,
    accent_rgb: Tuple[int, int, int],
    rng: random.Random,
) -> None:
    """Paints bespoke celestial, weather, and energy particles driven by panel.ai_art_spec and art_seed."""
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)

    spec = getattr(panel, "ai_art_spec", None) or {}
    weather = str(spec.get("weather", "magic_motes")).lower()
    glow_hex = str(spec.get("accent_glow", "")).strip()
    glow_rgb = _hex_to_rgb(glow_hex, accent_rgb) if glow_hex else accent_rgb

    # Soft atmospheric rim light wave
    grad_y = int(h * 0.24)
    for y in range(grad_y):
        alpha = int(26 * (1.0 - y / max(1, grad_y)))
        odraw.line([(0, y), (w, y)], fill=(glow_rgb[0], glow_rgb[1], glow_rgb[2], alpha))

    count = 26 if weather in ("starlight", "sparkles", "magic_motes") else 18
    for _ in range(count):
        px = rng.randint(12, max(13, w - 12))
        py = rng.randint(12, max(13, h - 12))
        r = rng.randint(2, 5)
        if weather == "petals":
            odraw.ellipse([(px - r * 2, py - r), (px + r * 2, py + r)], fill=(255, 192, 218, 155))
        elif weather == "lanterns":
            odraw.rounded_rectangle([(px - r, py - int(r * 1.4)), (px + r, py + int(r * 1.4))], radius=2, fill=(255, 190, 76, 185))
            odraw.ellipse([(px - r * 2, py - r * 2), (px + r * 2, py + r * 2)], outline=(255, 230, 140, 85))
        else:
            odraw.ellipse([(px - r, py - r), (px + r, py + r)], fill=(glow_rgb[0], glow_rgb[1], glow_rgb[2], 145))
            odraw.ellipse([(px - 1, py - 1), (px + 1, py + 1)], fill=(255, 255, 255, 220))

    img.paste(Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB"))


def render_panel_png_bytes(
    panel: ComicPanel,
    style_id: str = "ghibli_anime",
    width: int = 800,
    height: int = 560,
) -> bytes:
    """Renders a high-resolution Studio Ghibli / multi-style comic panel into PNG bytes."""
    art_seed = int(getattr(panel, "art_seed", 0) or 0)
    seed_str = (
        f"{style_id}:{panel.panel_number}:{panel.camera_angle}:{panel.setting}:"
        f"{panel.lighting_mood}:{panel.primary_character}:{panel.secondary_character}:"
        f"{panel.pose}:{panel.expression}:{art_seed}:{panel.scene_description}"
    )
    seed_int = int(hashlib.sha256(seed_str.encode("utf-8")).hexdigest()[:8], 16)
    rng = random.Random(seed_int)

    style = STYLE_CATALOG.get(style_id, STYLE_CATALOG["ghibli_anime"])
    accent_rgb = _hex_to_rgb(style.get("accent_hex", "#f59e0b"))

    scene_file, char_file, sec_char_file = _select_scene_and_char_assets(panel)
    fx, fy, zoom = _camera_framing_params(panel.camera_angle, panel.panel_number)

    if art_seed > 0:
        fx = max(0.18, min(0.82, fx + rng.uniform(-0.14, 0.14)))
        fy = max(0.20, min(0.80, fy + rng.uniform(-0.12, 0.12)))
        zoom = max(1.03, min(1.38, zoom + rng.uniform(0.02, 0.18)))

    if panel.camera_angle == "extreme_closeup":
        # Close-up uses the high-resolution painted character portrait
        char_src = _load_base_asset(char_file)
        if art_seed > 0 and (art_seed + panel.panel_number) % 2 == 1:
            char_src = ImageOps.mirror(char_src)
        img = _crop_and_frame(char_src, width, height, focal_x=fx, focal_y=fy, zoom=zoom)
    else:
        scene_src = _load_base_asset(scene_file)
        if art_seed > 0 and (art_seed + panel.panel_number) % 2 == 1:
            scene_src = ImageOps.mirror(scene_src)
        img = _crop_and_frame(scene_src, width, height, focal_x=fx, focal_y=fy, zoom=zoom)

        # Multi-plane sky/horizon fusion + color-world shift when art_seed > 0 so every panel is 100% unique
        if art_seed > 0:
            existing_scenes = [f for f in ALL_SCENE_FILES if (ASSETS_DIR / f).is_file()]
            if len(existing_scenes) > 2:
                sky_file = existing_scenes[(art_seed * 3 + panel.panel_number * 11) % len(existing_scenes)]
                if sky_file != scene_file:
                    sky_src = _load_base_asset(sky_file)
                    sky_crop = _crop_and_frame(
                        sky_src,
                        width,
                        height,
                        focal_x=rng.uniform(0.25, 0.75),
                        focal_y=0.22,
                        zoom=1.12,
                    )
                    mask = Image.new("L", (width, height), 0)
                    mdraw = ImageDraw.Draw(mask)
                    horizon_y = int(height * rng.uniform(0.30, 0.44))
                    for y in range(horizon_y):
                        t = y / max(1, horizon_y)
                        alpha = int(125 * (1.0 - t * t))
                        mdraw.line([(0, y), (width, y)], fill=alpha)
                    img = Image.composite(sky_crop, img, mask)

            spec = getattr(panel, "ai_art_spec", None) or {}
            hue_shift = float(spec.get("hue_shift", ((art_seed % 9) - 4) * 8.5))
            img = _shift_image_hue(img, hue_shift_deg=hue_shift, sat_boost=1.06)

        # For over_shoulder dual-character interaction beats, add a crisp comic character portrait inset
        if panel.camera_angle == "over_shoulder":
            char_src = _load_base_asset(char_file)
            _composite_character_inset(img, char_src, side="right", accent_rgb=accent_rgb)
        elif art_seed > 0 and panel.camera_angle in ("low_hero", "dutch_tilt") and (art_seed + panel.panel_number) % 3 == 0:
            char_src = _load_base_asset(sec_char_file if panel.panel_number % 2 == 0 else char_file)
            _composite_character_inset(
                img,
                char_src,
                side="left" if panel.panel_number % 2 == 0 else "right",
                accent_rgb=accent_rgb,
            )

    # Apply artistic style filter (Studio Ghibli Gouache, Shonen Manga Ink, Cyberpunk Noir, etc.)
    img = _apply_style_filter(img, style_id, panel.halftone_intensity, rng)

    # Apply lighting mood glaze
    img = _apply_lighting_mood(img, panel.lighting_mood)

    # Synthesize bespoke AI atmospheric particles when art_seed > 0
    if art_seed > 0:
        _synthesize_ai_atmosphere_particles(img, panel, accent_rgb, rng)

    # Optional comic speed-lines around periphery
    if panel.speed_lines:
        _draw_speed_lines(img, style_id, rng)

    # Crisp hand-inked comic book panel frame
    draw = ImageDraw.Draw(img)
    bw = int(style.get("border_width", 4))
    ink_rgb = tuple(style.get("ink_color", (24, 20, 18)))
    draw.rectangle([(0, 0), (width - 1, height - 1)], outline=ink_rgb, width=bw + 2)
    draw.rectangle([(bw, bw), (width - 1 - bw, height - 1 - bw)], outline=(255, 252, 245), width=2)

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def _draw_bubble_on_image(
    draw: ImageDraw.ImageDraw,
    panel_box: Tuple[int, int, int, int],
    bubble_type: str,
    speaker: str,
    text: str,
    x_pct: float,
    y_pct: float,
    tail_dir: str,
) -> None:
    px1, py1, px2, py2 = panel_box
    pw = max(100, px2 - px1)
    ph = max(100, py2 - py1)

    font_body = _load_font(15, bold=True)
    font_spk = _load_font(12, bold=True)

    wrapped = textwrap.wrap(text.strip() or "...", width=24)[:4]
    line_h = 19
    box_w = min(pw - 24, max(150, max(len(line) for line in wrapped) * 9 + 28))
    box_h = len(wrapped) * line_h + (28 if speaker else 16)

    cx = px1 + int((x_pct / 100.0) * pw)
    cy = py1 + int((y_pct / 100.0) * ph)
    bx1 = max(px1 + 8, min(px2 - box_w - 8, cx - box_w // 2))
    by1 = max(py1 + 8, min(py2 - box_h - 14, cy - box_h // 2))
    bx2 = bx1 + box_w
    by2 = by1 + box_h

    if bubble_type == "caption":
        draw.rectangle([(bx1, by1), (bx2, by2)], fill=(254, 243, 199), outline=(28, 25, 23), width=3)
    elif bubble_type == "scream":
        mid_x, mid_y = (bx1 + bx2) // 2, (by1 + by2) // 2
        rx, ry = (bx2 - bx1) // 2 + 12, (by2 - by1) // 2 + 10
        pts = []
        for i in range(20):
            ang = (2 * math.pi * i) / 20
            mult = 1.12 if i % 2 == 0 else 0.88
            pts.append((int(mid_x + rx * mult * math.cos(ang)), int(mid_y + ry * mult * math.sin(ang))))
        draw.polygon(pts, fill=(255, 245, 235), outline=(225, 29, 72), width=3)
    elif bubble_type == "radio":
        draw.rectangle([(bx1, by1), (bx2, by2)], fill=(224, 242, 254), outline=(2, 132, 199), width=3)
    else:
        draw.rounded_rectangle([(bx1, by1), (bx2, by2)], radius=16, fill=(255, 255, 255), outline=(20, 20, 26), width=3)
        if bubble_type == "thought":
            draw.ellipse([(bx1 + box_w // 2 - 6, by2 + 3), (bx1 + box_w // 2 + 6, by2 + 13)], fill=(255, 255, 255), outline=(20, 20, 26), width=2)
        elif tail_dir != "none":
            tx = bx1 + box_w // 2
            offset = -22 if tail_dir == "left" else (22 if tail_dir == "right" else 0)
            draw.polygon(
                [(tx - 9, by2 - 2), (tx + 9, by2 - 2), (tx + offset, by2 + 16)],
                fill=(255, 255, 255),
                outline=(20, 20, 26),
            )

    cur_y = by1 + 7
    if speaker and bubble_type != "caption":
        draw.text((bx1 + 12, cur_y), speaker.upper()[:22], fill=(217, 119, 6), font=font_spk)
        cur_y += 16

    for line in wrapped:
        draw.text((bx1 + 12, cur_y), line, fill=(15, 18, 26), font=font_body)
        cur_y += line_h


def render_page_composite_png(
    issue: ComicIssue,
    page: ComicPage,
    panel_png_lookup: dict[int, bytes],
    page_w: int = 1200,
    page_h: int = 1650,
) -> bytes:
    """Renders a complete print-ready comic page PNG with layout grid, painted panel art, speech bubbles, and SFX stamps."""
    style = STYLE_CATALOG.get(issue.style_id, STYLE_CATALOG["ghibli_anime"])
    gutter_rgb = _hex_to_rgb(style.get("gutter_hex", "#f6f1e3"), (246, 241, 227))
    canvas = Image.new("RGB", (page_w, page_h), gutter_rgb)
    draw = ImageDraw.Draw(canvas)

    # Header bar
    header_h = 68
    draw.rectangle([(28, 18), (page_w - 28, header_h)], fill=(18, 22, 32), outline=_hex_to_rgb(style["accent_hex"]), width=3)
    font_title = _load_font(22, bold=True)
    font_meta = _load_font(15, bold=True)
    draw.text((44, 30), f"{issue.title.upper()} — ISSUE #{issue.issue_number}", fill=(255, 255, 255), font=font_title)
    draw.text((page_w - 310, 34), f"PAGE {page.page_number}  •  {style['badge']}", fill=_hex_to_rgb(style["accent_hex"]), font=font_meta)

    layout = LAYOUT_TEMPLATES.get(page.layout_template, LAYOUT_TEMPLATES["grid_4"])
    slots = layout["slots"]

    grid_x = 28
    grid_y = header_h + 18
    grid_w = page_w - 56
    grid_h = page_h - grid_y - 28

    font_sfx = _load_font(34, bold=True)

    for idx, panel in enumerate(page.panels):
        slot = slots[idx % len(slots)]
        px1 = grid_x + int(slot["x"] * grid_w)
        py1 = grid_y + int(slot["y"] * grid_h)
        pw = int(slot["w"] * grid_w)
        ph = int(slot["h"] * grid_h)
        px2, py2 = px1 + pw, py1 + ph

        raw_png = panel_png_lookup.get(panel.panel_number)
        if not raw_png:
            raw_png = render_panel_png_bytes(panel, style_id=issue.style_id, width=max(320, pw), height=max(240, ph))
        p_img = Image.open(io.BytesIO(raw_png)).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
        canvas.paste(p_img, (px1, py1))

        # Draw SFX stamps on this panel
        for sfx in panel.sfx_stamps:
            sx = px1 + int((sfx.x / 100.0) * pw) - 55
            sy = py1 + int((sfx.y / 100.0) * ph) - 18
            stroke_rgb = _hex_to_rgb(sfx.stroke, (10, 12, 18))
            fill_rgb = _hex_to_rgb(sfx.color, (255, 210, 40))
            for ox, oy in ((-3, -3), (3, -3), (-3, 3), (3, 3), (0, -3), (0, 3)):
                draw.text((sx + ox, sy + oy), sfx.text, fill=stroke_rgb, font=font_sfx)
            draw.text((sx, sy), sfx.text, fill=fill_rgb, font=font_sfx)

        # Draw Speech Bubbles & Captions
        for bub in panel.bubbles:
            _draw_bubble_on_image(
                draw,
                (px1, py1, px2, py2),
                bub.type,
                bub.speaker,
                bub.text,
                bub.x,
                bub.y,
                bub.tail_dir,
            )

    out = io.BytesIO()
    canvas.save(out, format="PNG", optimize=True)
    return out.getvalue()
