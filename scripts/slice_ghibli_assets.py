"""Slices Studio Ghibli 2x2 sheets and bundles 12 high-res painted anime assets into panelforge/static/assets/ghibli/."""

from __future__ import annotations

import shutil
from pathlib import Path
from PIL import Image

BRAIN_DIR = Path("/usr/local/google/home/morrisette/.gemini/jetski/brain/df3f36c8-5785-42fe-8240-0622b1c82e9d")
OUT_DIR = Path("/usr/local/google/home/morrisette/.gemini/jetski/scratch/panelforge/panelforge/static/assets/ghibli")


def slice_grid_2x2(
    src_path: Path,
    names: tuple[str, str, str, str],
    outer_pad: int = 18,
    inner_pad: int = 14,
) -> None:
    img = Image.open(src_path).convert("RGB")
    w, h = img.size
    mid_x, mid_y = w // 2, h // 2

    quadrants = {
        names[0]: (outer_pad, outer_pad, mid_x - inner_pad, mid_y - inner_pad),
        names[1]: (mid_x + inner_pad, outer_pad, w - outer_pad, mid_y - inner_pad),
        names[2]: (outer_pad, mid_y + inner_pad, mid_x - inner_pad, h - outer_pad),
        names[3]: (mid_x + inner_pad, mid_y + inner_pad, w - outer_pad, h - outer_pad),
    }

    for out_name, box in quadrants.items():
        crop = img.crop(box).resize((768, 768), Image.Resampling.LANCZOS)
        out_path = OUT_DIR / out_name
        crop.save(out_path, format="JPEG", quality=94, optimize=True)
        print(f"Saved quadrant {out_name} ({crop.size})")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    full_scenes = {
        "scene_sky_island.jpg": BRAIN_DIR / "ghibli_comic_sky_island_1794012256393.jpg",
        "scene_spirit_forest.jpg": BRAIN_DIR / "ghibli_comic_spirit_forest_1794012272999.jpg",
        "scene_clockwork_town.jpg": BRAIN_DIR / "ghibli_comic_clockwork_town_1794012281852.jpg",
        "scene_star_train.jpg": BRAIN_DIR / "ghibli_comic_star_train_1794012291653.jpg",
    }

    for dst_name, src_file in full_scenes.items():
        img = Image.open(src_file).convert("RGB")
        # Trim any thin edge border by 6px
        w, h = img.size
        cropped = img.crop((6, 6, w - 6, h - 6)).resize((1024, 1024), Image.Resampling.LANCZOS)
        out_path = OUT_DIR / dst_name
        cropped.save(out_path, format="JPEG", quality=94, optimize=True)
        print(f"Saved full scene {dst_name} ({cropped.size})")

    slice_grid_2x2(
        BRAIN_DIR / "ghibli_comic_characters_sheet_1794012438507.jpg",
        (
            "char_sky_pirate.jpg",
            "char_alchemist.jpg",
            "char_forest_spirit.jpg",
            "char_starlight_knight.jpg",
        ),
        outer_pad=8,
        inner_pad=12,
    )

    slice_grid_2x2(
        BRAIN_DIR / "ghibli_comic_action_scenes_1794012448957.jpg",
        (
            "scene_airship_dogfight.jpg",
            "scene_temple_spell.jpg",
            "scene_rooftop_chase.jpg",
            "scene_ramen_night.jpg",
        ),
        outer_pad=22,
        inner_pad=16,
    )


if __name__ == "__main__":
    main()
