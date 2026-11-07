"""Printable HTML/PDF Comic Issue Exporter for PanelForge."""

from __future__ import annotations

import base64
import html

from panelforge.catalog import LAYOUT_TEMPLATES, STYLE_CATALOG
from panelforge.models import ComicIssue


def export_issue_standalone_html(
    issue: ComicIssue,
    panel_png_lookup: dict[tuple[int, int], bytes],
) -> str:
    """Generates a self-contained, print-ready HTML/PDF comic book issue with embedded base64 art and speech balloons."""
    style = STYLE_CATALOG.get(issue.style_id, STYLE_CATALOG["ghibli_anime"])
    accent = style["accent_hex"]
    gutter = style["gutter_hex"]

    cast_cards_html = []
    for c in issue.cast:
        cast_cards_html.append(
            f"""
            <div class="cast-card" style="border-left: 5px solid {html.escape(c.primary_color)}">
              <div class="cast-name">{html.escape(c.name)}</div>
              <div class="cast-role">{html.escape(c.role)} • {html.escape(c.archetype)}</div>
              <div class="cast-gear"><strong>Gear:</strong> {html.escape(c.signature_gear)}</div>
              <div class="cast-tag">"{html.escape(c.tagline)}"</div>
            </div>
            """
        )

    pages_html = []
    for page in issue.pages:
        layout = LAYOUT_TEMPLATES.get(page.layout_template, LAYOUT_TEMPLATES["grid_4"])
        slots = layout["slots"]
        panels_markup = []
        for idx, pan in enumerate(page.panels):
            slot = slots[idx % len(slots)]
            left_pct = slot["x"] * 100.0
            top_pct = slot["y"] * 100.0
            width_pct = slot["w"] * 100.0
            height_pct = slot["h"] * 100.0

            raw_bytes = panel_png_lookup.get((page.page_number, pan.panel_number), b"")
            b64_img = base64.b64encode(raw_bytes).decode("ascii") if raw_bytes else ""

            bubbles_markup = []
            for b in pan.bubbles:
                spk_html = f'<div class="b-spk">{html.escape(b.speaker)}</div>' if b.speaker and b.type != "caption" else ""
                bubbles_markup.append(
                    f"""
                    <div class="print-bubble bubble-{html.escape(b.type)}" style="left:{b.x:.1f}%; top:{b.y:.1f}%;">
                      {spk_html}
                      <div class="b-txt">{html.escape(b.text)}</div>
                    </div>
                    """
                )

            sfx_markup = []
            for s in pan.sfx_stamps:
                sfx_markup.append(
                    f"""
                    <div class="print-sfx" style="left:{s.x:.1f}%; top:{s.y:.1f}%; color:{html.escape(s.color)}; transform: translate(-50%, -50%) rotate({s.angle:.1f}deg) scale({s.scale:.2f});">
                      {html.escape(s.text)}
                    </div>
                    """
                )

            panels_markup.append(
                f"""
                <div class="print-panel" style="left:{left_pct:.2f}%; top:{top_pct:.2f}%; width:{width_pct:.2f}%; height:{height_pct:.2f}%;">
                  <img src="data:image/png;base64,{b64_img}" alt="Panel {pan.panel_number}" />
                  {''.join(sfx_markup)}
                  {''.join(bubbles_markup)}
                  <span class="panel-num">#{pan.panel_number}</span>
                </div>
                """
            )

        pages_html.append(
            f"""
            <section class="comic-page" style="background:{html.escape(gutter)};">
              <header class="page-banner">
                <div><strong>{html.escape(issue.title.upper())}</strong> • ISSUE #{issue.issue_number}</div>
                <div>PAGE {page.page_number} • {html.escape(layout['name'])}</div>
              </header>
              <div class="page-grid-stage">
                {''.join(panels_markup)}
              </div>
            </section>
            """
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>{html.escape(issue.title)} — Issue #{issue.issue_number} (PanelForge Printable Edition)</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      background: #0b0e17;
      color: #f8fafc;
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
      padding: 24px;
    }}
    .print-toolbar {{
      max-width: 960px;
      margin: 0 auto 24px auto;
      background: #131826;
      border: 2px solid {accent};
      border-radius: 12px;
      padding: 16px 24px;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }}
    .print-btn {{
      background: {accent};
      color: #090b10;
      border: none;
      padding: 10px 20px;
      font-weight: 800;
      border-radius: 8px;
      cursor: pointer;
      font-size: 14px;
    }}
    .comic-page {{
      width: 920px;
      height: 1260px;
      margin: 0 auto 36px auto;
      padding: 22px;
      border: 4px solid #090b10;
      box-shadow: 0 20px 50px rgba(0,0,0,0.65);
      display: flex;
      flex-direction: column;
      page-break-after: always;
    }}
    .page-banner {{
      background: #0d111c;
      color: #ffffff;
      border: 2px solid {accent};
      padding: 10px 18px;
      font-size: 14px;
      letter-spacing: 0.08em;
      display: flex;
      justify-content: space-between;
      margin-bottom: 14px;
    }}
    .page-grid-stage {{
      position: relative;
      flex: 1;
      width: 100%;
    }}
    .print-panel {{
      position: absolute;
      overflow: hidden;
      border: 4px solid #090b10;
      background: #111827;
    }}
    .print-panel img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }}
    .panel-num {{
      position: absolute;
      bottom: 6px;
      right: 8px;
      background: rgba(9, 11, 16, 0.85);
      color: #fff;
      font-size: 11px;
      font-weight: 800;
      padding: 2px 6px;
      border-radius: 4px;
    }}
    .print-bubble {{
      position: absolute;
      transform: translate(-50%, -50%);
      max-width: 230px;
      min-width: 110px;
      background: #ffffff;
      color: #090b10;
      border: 3px solid #090b10;
      border-radius: 16px;
      padding: 8px 12px;
      font-size: 12px;
      font-weight: 700;
      line-height: 1.3;
      box-shadow: 3px 3px 0px #090b10;
    }}
    .bubble-caption {{
      background: #fef08a;
      border-radius: 4px;
      font-style: italic;
    }}
    .bubble-scream {{
      background: #fff1f2;
      border: 3px solid #e11d48;
      border-radius: 6px;
      text-transform: uppercase;
    }}
    .bubble-radio {{
      background: #e0f2fe;
      border: 3px dashed #0284c7;
      border-radius: 6px;
    }}
    .b-spk {{
      font-size: 10px;
      font-weight: 900;
      color: #e11d48;
      text-transform: uppercase;
      margin-bottom: 2px;
    }}
    .print-sfx {{
      position: absolute;
      font-weight: 900;
      font-size: 26px;
      letter-spacing: 0.06em;
      text-shadow: -2px -2px 0 #090b10, 2px -2px 0 #090b10, -2px 2px 0 #090b10, 2px 2px 0 #090b10;
      white-space: nowrap;
      pointer-events: none;
    }}
    .cast-sheet {{
      max-width: 920px;
      margin: 0 auto 36px auto;
      background: #131826;
      border: 3px solid #1e293b;
      border-radius: 12px;
      padding: 24px;
    }}
    .cast-grid {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 16px;
      margin-top: 14px;
    }}
    .cast-card {{
      background: #0d111c;
      padding: 14px;
      border-radius: 8px;
    }}
    .cast-name {{ font-weight: 800; font-size: 15px; margin-bottom: 4px; }}
    .cast-role {{ font-size: 12px; color: #94a3b8; margin-bottom: 8px; }}
    .cast-gear {{ font-size: 12px; color: #e2e8f0; margin-bottom: 6px; }}
    .cast-tag {{ font-size: 12px; color: #38bdf8; font-style: italic; }}
    @media print {{
      body {{ background: #fff; padding: 0; }}
      .print-toolbar {{ display: none; }}
      .comic-page {{ box-shadow: none; margin: 0 auto; }}
    }}
  </style>
</head>
<body>
  <div class="print-toolbar">
    <div>
      <h2>{html.escape(issue.title)} (Issue #{issue.issue_number})</h2>
      <p style="color:#94a3b8; font-size:13px;">{html.escape(issue.subtitle)} • {len(issue.pages)} Pages • Generated by PanelForge Studio</p>
    </div>
    <button class="print-btn" onclick="window.print()">🖨️ Print / Save as PDF</button>
  </div>
  {''.join(pages_html)}
  <section class="cast-sheet">
    <h3>CHARACTER SHEET DNA & VISUAL CONTINUITY</h3>
    <div class="cast-grid">
      {''.join(cast_cards_html)}
    </div>
  </section>
</body>
</html>
"""
