"""Pydantic data models for PanelForge Comic Book & Manga Studio."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field

BubbleType = Literal["speech", "thought", "caption", "scream", "radio"]
TailDir = Literal["left", "right", "bottom", "none"]


class BubbleItem(BaseModel):
    id: str
    type: BubbleType = "speech"
    speaker: str = ""
    text: str
    x: float = Field(default=24.0, ge=2.0, le=96.0)
    y: float = Field(default=18.0, ge=2.0, le=94.0)
    tail_dir: TailDir = "bottom"


class SfxStamp(BaseModel):
    id: str
    text: str = "WHOOSH!"
    color: str = "#ffbe0b"
    stroke: str = "#090b10"
    angle: float = -12.0
    scale: float = 1.0
    x: float = Field(default=72.0, ge=4.0, le=95.0)
    y: float = Field(default=26.0, ge=4.0, le=92.0)


class ComicPanel(BaseModel):
    panel_number: int
    layout_slot: int = 0
    camera_angle: str = "wide_clash"
    setting: str = "sky_island"
    lighting_mood: str = "sunset_gold"
    primary_character: str = "aria_sky_pirate"
    secondary_character: str = "milo_alchemist"
    pose: str = "heroic_stance"
    expression: str = "determined"
    speed_lines: bool = False
    halftone_intensity: float = Field(default=0.18, ge=0.0, le=1.0)
    scene_description: str = ""
    art_seed: int = 0
    ai_art_spec: dict[str, Any] = Field(default_factory=dict)
    bubbles: list[BubbleItem] = Field(default_factory=list)
    sfx_stamps: list[SfxStamp] = Field(default_factory=list)
    image_url: str = ""


class ComicPage(BaseModel):
    page_number: int
    title: str = "Page 1"
    layout_template: str = "grid_4"
    panels: list[ComicPanel] = Field(default_factory=list)


class CharacterProfile(BaseModel):
    id: str
    name: str
    role: str
    archetype: str
    primary_color: str
    secondary_color: str
    accent_color: str
    silhouette_style: str
    signature_gear: str
    tagline: str
    portrait_url: str = "/assets/ghibli/char_sky_pirate.jpg"


class ComicIssue(BaseModel):
    id: str
    title: str
    subtitle: str = ""
    issue_number: int = 1
    series_name: str = "PANELFORGE STUDIO PRESENTS"
    style_id: str = "ghibli_anime"
    premise: str = ""
    cast: list[CharacterProfile] = Field(default_factory=list)
    pages: list[ComicPage] = Field(default_factory=list)
    created_at: str = ""
    updated_at: str = ""
    engine_used: str = "panelforge-ghibli-v2"
    cover_badge: str = "STUDIO GHIBLI ANIME"


class GenerateIssueRequest(BaseModel):
    title: str = ""
    premise: str
    style_id: str = "ghibli_anime"
    layout_template: str = "grid_4"
    cast_ids: list[str] = Field(
        default_factory=lambda: [
            "aria_sky_pirate",
            "milo_alchemist",
            "sylvan_spirit",
            "kael_knight",
        ]
    )
    page_count: int = Field(default=2, ge=1, le=5)


class UpdatePanelRequest(BaseModel):
    camera_angle: str | None = None
    setting: str | None = None
    lighting_mood: str | None = None
    primary_character: str | None = None
    secondary_character: str | None = None
    pose: str | None = None
    expression: str | None = None
    speed_lines: bool | None = None
    halftone_intensity: float | None = None
    scene_description: str | None = None
    art_seed: int | None = None
    bubbles: list[BubbleItem] | None = None
    sfx_stamps: list[SfxStamp] | None = None
    rerender_art: bool = True


class AddBubbleRequest(BaseModel):
    type: BubbleType = "speech"
    speaker: str = "Aria"
    text: str = "Look beyond the cloud wall—the floating island is waking up!"
    x: float = 28.0
    y: float = 22.0
    tail_dir: TailDir = "bottom"


class AddSfxRequest(BaseModel):
    preset_id: str = "whoosh"
    custom_text: str | None = None
    x: float = 68.0
    y: float = 28.0
