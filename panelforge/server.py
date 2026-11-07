"""FastAPI application and REST API for PanelForge Comic Book & Manga Studio."""

from __future__ import annotations

import random
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles

from panelforge import __version__
from panelforge.catalog import (
    ACTION_POSES,
    CAMERA_ANGLES,
    CHARACTER_ARCHETYPES,
    EMOTION_EXPRESSIONS,
    LAYOUT_TEMPLATES,
    LIGHTING_MOODS,
    PANEL_SETTINGS,
    RANDOM_PREMISE_SEEDS,
    SFX_PRESETS,
    STYLE_CATALOG,
)
from panelforge.config import StudioSettings, load_settings, probe_ollama, save_settings
from panelforge.director import _build_procedural_panel, generate_comic_issue, reroll_panel_beat
from panelforge.exporter import export_issue_standalone_html
from panelforge.models import (
    AddBubbleRequest,
    AddSfxRequest,
    BubbleItem,
    ComicPage,
    GenerateIssueRequest,
    SfxStamp,
    UpdatePanelRequest,
)
from panelforge.renderer import render_page_composite_png, render_panel_png_bytes
from panelforge.storage import (
    delete_issue,
    ensure_showcase_issues,
    list_issues,
    load_issue,
    panel_png_path,
    render_and_save_panel,
    save_issue,
)

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_showcase_issues()
    yield


app = FastAPI(
    title="PanelForge — AI Comic Book & Manga Page Builder Studio",
    version=__version__,
    lifespan=lifespan,
)


@app.middleware("http")
async def _no_cache_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


@app.get("/api/health")
def api_health() -> dict[str, Any]:
    s = load_settings()
    issues = list_issues()
    return {
        "status": "ok",
        "app": "panelforge",
        "version": __version__,
        "provider": s.effective_provider(),
        "model": s.effective_model(),
        "ollama_reachable": probe_ollama(s.ollama_url),
        "issue_count": len(issues),
    }


@app.get("/api/catalog")
def api_catalog() -> dict[str, Any]:
    return {
        "styles": list(STYLE_CATALOG.values()),
        "layouts": list(LAYOUT_TEMPLATES.values()),
        "characters": [c.model_dump() for c in CHARACTER_ARCHETYPES.values()],
        "camera_angles": CAMERA_ANGLES,
        "settings": PANEL_SETTINGS,
        "lighting_moods": LIGHTING_MOODS,
        "poses": ACTION_POSES,
        "expressions": EMOTION_EXPRESSIONS,
        "sfx_presets": list(SFX_PRESETS.values()),
        "random_seeds": RANDOM_PREMISE_SEEDS,
    }


@app.get("/api/settings")
def api_get_settings() -> dict[str, Any]:
    s = load_settings()
    return {
        "settings": s.model_dump(),
        "effective_provider": s.effective_provider(),
        "effective_model": s.effective_model(),
        "ollama_reachable": probe_ollama(s.ollama_url),
    }


@app.post("/api/settings")
def api_update_settings(payload: StudioSettings) -> dict[str, Any]:
    saved = save_settings(payload)
    return {
        "settings": saved.model_dump(),
        "effective_provider": saved.effective_provider(),
        "effective_model": saved.effective_model(),
        "ollama_reachable": probe_ollama(saved.ollama_url),
    }


@app.get("/api/issues")
def api_list_issues() -> dict[str, Any]:
    return {"issues": list_issues()}


@app.get("/api/issues/{issue_id}")
def api_get_issue(issue_id: str) -> dict[str, Any]:
    ensure_showcase_issues()
    iss = load_issue(issue_id)
    if not iss:
        raise HTTPException(status_code=404, detail=f"Issue '{issue_id}' not found")
    return {"issue": iss.model_dump()}


@app.post("/api/issues/generate")
def api_generate_issue(req: GenerateIssueRequest) -> dict[str, Any]:
    if not req.premise.strip():
        raise HTTPException(status_code=400, detail="Comic premise cannot be empty")
    issue = generate_comic_issue(req)
    save_issue(issue, render_missing=True)
    return {"issue": issue.model_dump()}


@app.delete("/api/issues/{issue_id}")
def api_delete_issue(issue_id: str) -> dict[str, Any]:
    deleted = delete_issue(issue_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Issue not found")
    return {"deleted": True, "id": issue_id}


@app.put("/api/issues/{issue_id}/style")
def api_change_issue_style(issue_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    iss = load_issue(issue_id)
    if not iss:
        raise HTTPException(status_code=404, detail="Issue not found")
    new_style = payload.get("style_id", "ghibli_anime")
    if new_style not in STYLE_CATALOG:
        raise HTTPException(status_code=400, detail="Unknown style_id")
    iss.style_id = new_style
    if "title" in payload and str(payload["title"]).strip():
        iss.title = str(payload["title"]).strip()
    save_issue(iss, render_missing=True)
    return {"issue": iss.model_dump()}


@app.post("/api/issues/{issue_id}/pages")
def api_add_page(issue_id: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    iss = load_issue(issue_id)
    if not iss:
        raise HTTPException(status_code=404, detail="Issue not found")
    payload = payload or {}
    layout_id = payload.get("layout_template", "grid_4")
    if layout_id not in LAYOUT_TEMPLATES:
        layout_id = "grid_4"

    new_page_num = len(iss.pages) + 1
    next_panel_num = sum(len(p.panels) for p in iss.pages) + 1
    panel_count = LAYOUT_TEMPLATES[layout_id]["panel_count"]
    rng = random.Random(new_page_num * 97 + next_panel_num)

    panels = []
    for s_idx in range(panel_count):
        pan = _build_procedural_panel(
            panel_number=next_panel_num,
            slot_idx=s_idx,
            total_panels_on_page=panel_count,
            page_number=new_page_num,
            premise=iss.premise,
            style_id=iss.style_id,
            cast=iss.cast,
            rng=rng,
        )
        render_and_save_panel(iss.id, iss.style_id, new_page_num, pan)
        panels.append(pan)
        next_panel_num += 1

    new_page = ComicPage(
        page_number=new_page_num,
        title=f"Page {new_page_num}: New Act",
        layout_template=layout_id,
        panels=panels,
    )
    iss.pages.append(new_page)
    save_issue(iss, render_missing=False)
    return {"issue": iss.model_dump(), "added_page": new_page_num}


@app.put("/api/issues/{issue_id}/pages/{page_number}/layout")
def api_change_page_layout(issue_id: str, page_number: int, payload: dict[str, Any]) -> dict[str, Any]:
    iss = load_issue(issue_id)
    if not iss:
        raise HTTPException(status_code=404, detail="Issue not found")
    layout_id = payload.get("layout_template", "grid_4")
    if layout_id not in LAYOUT_TEMPLATES:
        raise HTTPException(status_code=400, detail="Unknown layout_template")

    target_page = next((pg for pg in iss.pages if pg.page_number == page_number), None)
    if not target_page:
        raise HTTPException(status_code=404, detail="Page not found")

    target_page.layout_template = layout_id
    desired_count = LAYOUT_TEMPLATES[layout_id]["panel_count"]
    rng = random.Random()

    while len(target_page.panels) < desired_count:
        s_idx = len(target_page.panels)
        max_num = max((pan.panel_number for pg in iss.pages for pan in pg.panels), default=0) + 1
        new_pan = _build_procedural_panel(
            panel_number=max_num,
            slot_idx=s_idx,
            total_panels_on_page=desired_count,
            page_number=page_number,
            premise=iss.premise,
            style_id=iss.style_id,
            cast=iss.cast,
            rng=rng,
        )
        render_and_save_panel(iss.id, iss.style_id, page_number, new_pan)
        target_page.panels.append(new_pan)

    if len(target_page.panels) > desired_count:
        target_page.panels = target_page.panels[:desired_count]

    for idx, pan in enumerate(target_page.panels):
        pan.layout_slot = idx

    save_issue(iss, render_missing=False)
    return {"issue": iss.model_dump()}


@app.put("/api/issues/{issue_id}/pages/{page_number}/panels/{panel_number}")
def api_update_panel(
    issue_id: str,
    page_number: int,
    panel_number: int,
    req: UpdatePanelRequest,
) -> dict[str, Any]:
    iss = load_issue(issue_id)
    if not iss:
        raise HTTPException(status_code=404, detail="Issue not found")

    target_pan = None
    for pg in iss.pages:
        if pg.page_number == page_number:
            for pan in pg.panels:
                if pan.panel_number == panel_number:
                    target_pan = pan
                    break
    if not target_pan:
        raise HTTPException(status_code=404, detail="Panel not found")

    for field_name in (
        "camera_angle",
        "setting",
        "lighting_mood",
        "primary_character",
        "secondary_character",
        "pose",
        "expression",
        "speed_lines",
        "halftone_intensity",
        "scene_description",
        "art_seed",
        "bubbles",
        "sfx_stamps",
    ):
        val = getattr(req, field_name, None)
        if val is not None:
            setattr(target_pan, field_name, val)

    if req.rerender_art:
        if req.art_seed is None and int(getattr(target_pan, "art_seed", 0) or 0) == 0:
            target_pan.art_seed = int(uuid.uuid4().hex[:7], 16)
        render_and_save_panel(iss.id, iss.style_id, page_number, target_pan)

    save_issue(iss, render_missing=False)
    return {"issue": iss.model_dump(), "panel": target_pan.model_dump()}


@app.post("/api/issues/{issue_id}/pages/{page_number}/panels/{panel_number}/reroll")
def api_reroll_panel(issue_id: str, page_number: int, panel_number: int) -> dict[str, Any]:
    iss = load_issue(issue_id)
    if not iss:
        raise HTTPException(status_code=404, detail="Issue not found")
    pan = reroll_panel_beat(iss, page_number, panel_number)
    render_and_save_panel(iss.id, iss.style_id, page_number, pan)
    save_issue(iss, render_missing=False)
    return {"issue": iss.model_dump(), "panel": pan.model_dump()}


@app.post("/api/issues/{issue_id}/pages/{page_number}/generate-art")
def api_generate_page_art(issue_id: str, page_number: int, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """Generates fresh on-the-fly AI artwork for every panel on the specified comic page."""
    iss = load_issue(issue_id)
    if not iss:
        raise HTTPException(status_code=404, detail="Issue not found")
    page = next((pg for pg in iss.pages if pg.page_number == page_number), None)
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")

    payload = payload or {}
    custom_prompt = str(payload.get("art_prompt", "")).strip()
    weathers = ["magic_motes", "starlight", "sparkles", "petals", "lanterns"]
    glows = ["#fbbf24", "#38bdf8", "#f472b6", "#34d399", "#a78bfa"]

    for idx, pan in enumerate(page.panels):
        seed_val = int(uuid.uuid4().hex[:7], 16)
        pan.art_seed = seed_val
        if custom_prompt:
            pan.scene_description = f"{custom_prompt} — Panel {pan.panel_number} ({pan.camera_angle.replace('_', ' ')})"
        pan.ai_art_spec = {
            "weather": weathers[(seed_val + idx) % len(weathers)],
            "accent_glow": glows[(seed_val + idx * 3) % len(glows)],
            "hue_shift": float(((seed_val % 11) - 5) * 7.5),
        }
        render_and_save_panel(iss.id, iss.style_id, page.page_number, pan)

    save_issue(iss, render_missing=False)
    return {"issue": iss.model_dump(), "page_number": page_number}


@app.post("/api/issues/{issue_id}/generate-art")
def api_generate_issue_art(issue_id: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """Generates fresh on-the-fly AI artwork across all pages and panels of the comic book."""
    iss = load_issue(issue_id)
    if not iss:
        raise HTTPException(status_code=404, detail="Issue not found")

    payload = payload or {}
    custom_prompt = str(payload.get("art_prompt", "")).strip()
    weathers = ["magic_motes", "starlight", "sparkles", "petals", "lanterns"]
    glows = ["#fbbf24", "#38bdf8", "#f472b6", "#34d399", "#a78bfa"]

    for pg in iss.pages:
        for idx, pan in enumerate(pg.panels):
            seed_val = int(uuid.uuid4().hex[:7], 16)
            pan.art_seed = seed_val
            if custom_prompt:
                pan.scene_description = f"{custom_prompt} — Page {pg.page_number}, Panel {pan.panel_number}"
            pan.ai_art_spec = {
                "weather": weathers[(seed_val + idx) % len(weathers)],
                "accent_glow": glows[(seed_val + idx * 3) % len(glows)],
                "hue_shift": float(((seed_val % 11) - 5) * 7.5),
            }
            render_and_save_panel(iss.id, iss.style_id, pg.page_number, pan)

    save_issue(iss, render_missing=False)
    return {"issue": iss.model_dump()}


@app.post("/api/issues/{issue_id}/pages/{page_number}/panels/{panel_number}/bubbles")
def api_add_bubble(
    issue_id: str,
    page_number: int,
    panel_number: int,
    req: AddBubbleRequest,
) -> dict[str, Any]:
    iss = load_issue(issue_id)
    if not iss:
        raise HTTPException(status_code=404, detail="Issue not found")
    target_pan = next(
        (pan for pg in iss.pages if pg.page_number == page_number for pan in pg.panels if pan.panel_number == panel_number),
        None,
    )
    if not target_pan:
        raise HTTPException(status_code=404, detail="Panel not found")

    bub = BubbleItem(
        id=f"bub-{uuid.uuid4().hex[:6]}",
        type=req.type,
        speaker=req.speaker,
        text=req.text,
        x=req.x,
        y=req.y,
        tail_dir=req.tail_dir,
    )
    target_pan.bubbles.append(bub)
    save_issue(iss, render_missing=False)
    return {"issue": iss.model_dump(), "bubble": bub.model_dump()}


@app.post("/api/issues/{issue_id}/pages/{page_number}/panels/{panel_number}/sfx")
def api_add_sfx(
    issue_id: str,
    page_number: int,
    panel_number: int,
    req: AddSfxRequest,
) -> dict[str, Any]:
    iss = load_issue(issue_id)
    if not iss:
        raise HTTPException(status_code=404, detail="Issue not found")
    target_pan = next(
        (pan for pg in iss.pages if pg.page_number == page_number for pan in pg.panels if pan.panel_number == panel_number),
        None,
    )
    if not target_pan:
        raise HTTPException(status_code=404, detail="Panel not found")

    preset = SFX_PRESETS.get(req.preset_id, SFX_PRESETS["pow"])
    stamp = SfxStamp(
        id=f"sfx-{uuid.uuid4().hex[:6]}",
        text=(req.custom_text or preset["text"]).strip(),
        color=preset["color"],
        stroke=preset["stroke"],
        angle=preset["angle"],
        scale=preset["scale"],
        x=req.x,
        y=req.y,
    )
    target_pan.sfx_stamps.append(stamp)
    save_issue(iss, render_missing=False)
    return {"issue": iss.model_dump(), "sfx": stamp.model_dump()}


@app.get("/api/issues/{issue_id}/pages/{page_number}/panels/{panel_number}/image.png")
def api_get_panel_png(issue_id: str, page_number: int, panel_number: int) -> Response:
    p_path = panel_png_path(issue_id, page_number, panel_number)
    if not p_path.is_file():
        iss = load_issue(issue_id)
        if not iss:
            raise HTTPException(status_code=404, detail="Issue not found")
        target_pan = next(
            (pan for pg in iss.pages if pg.page_number == page_number for pan in pg.panels if pan.panel_number == panel_number),
            None,
        )
        if not target_pan:
            raise HTTPException(status_code=404, detail="Panel not found")
        render_and_save_panel(iss.id, iss.style_id, page_number, target_pan)
    return Response(content=p_path.read_bytes(), media_type="image/png", headers={"Cache-Control": "no-cache"})


@app.get("/api/issues/{issue_id}/pages/{page_number}/composite.png")
def api_get_page_composite_png(issue_id: str, page_number: int) -> Response:
    iss = load_issue(issue_id)
    if not iss:
        raise HTTPException(status_code=404, detail="Issue not found")
    page = next((pg for pg in iss.pages if pg.page_number == page_number), None)
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")

    lookup: dict[int, bytes] = {}
    for pan in page.panels:
        p_path = panel_png_path(iss.id, page.page_number, pan.panel_number)
        if p_path.is_file():
            lookup[pan.panel_number] = p_path.read_bytes()
        else:
            lookup[pan.panel_number] = render_panel_png_bytes(pan, style_id=iss.style_id)

    composite = render_page_composite_png(iss, page, lookup)
    filename = f"{iss.id}_page_{page_number}.png"
    return Response(
        content=composite,
        media_type="image/png",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )


@app.get("/api/issues/{issue_id}/export.html", response_class=HTMLResponse)
def api_export_issue_html(issue_id: str) -> HTMLResponse:
    iss = load_issue(issue_id)
    if not iss:
        raise HTTPException(status_code=404, detail="Issue not found")

    lookup: dict[tuple[int, int], bytes] = {}
    for pg in iss.pages:
        for pan in pg.panels:
            p_path = panel_png_path(iss.id, pg.page_number, pan.panel_number)
            if p_path.is_file():
                lookup[(pg.page_number, pan.panel_number)] = p_path.read_bytes()
            else:
                lookup[(pg.page_number, pan.panel_number)] = render_panel_png_bytes(pan, style_id=iss.style_id)

    html_doc = export_issue_standalone_html(iss, lookup)
    return HTMLResponse(content=html_doc)


if STATIC_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
