# ⚡ PanelForge (`panelforge`) — AI Comic Book & Manga Page Builder Studio

**PanelForge** is a local-first **AI Comic Book, Graphic Novel & Manga Page Builder Studio** running on port **`8092`**. Type any comic premise or script beat (or click **🎲 Random Issue Generator**), choose from **5 iconic visual comic styles**, **5 comic page grid layouts**, and **6 recurring character archetypes**, and watch PanelForge direct, render, and letter multi-page comic issues in seconds.

![PanelForge Studio — Neon Ronin Showcase](docs/screenshots/01_studio_neon_ronin_showcase.png)

---

## ✨ Key Features

1. **Multi-Agent Script Director & Story-to-Page Pipeline**:
   - **5 Visual Comic Styles**:
     - *Classic American Superhero (Bold Halftones)*
     - *Shonen Manga (High-Contrast Ink & Speed-Lines)*
     - *Cyberpunk Noir Graphic Novel (Neon Rain & Chrome)*
     - *Saturday Morning Cartoon Strip (Cel-Shaded Pop)*
     - *Indie Sci-Fi Watercolor (Painterly Graphic Novel)*
   - **5 Page Layout Grid Templates**:
     - *4-Panel Classic Grid*, *6-Panel Action Page*, *5-Panel Dynamic Diagonal Splash*, *3-Tier Wide Widescreen*, and *Full Hero Splash + 3 Inset Panels*.
   - **6 Character Sheet DNA Archetypes**:
     - *Vanguard (The Neon Ronin)*, *Dr. Astra & Bolt-9*, *Detective Kael Vance*, *Captain Starlight*, *Nyx the Shadow Alchemist*, and *Overlord Malakor (The Void Titan)*.
2. **Procedural Multi-Layer Comic Panel Renderer (100% Local + Optional AI Upgrade)**:
   - Works 100% offline out-of-the-box with automatic upgrade to local **Ollama (`llama3.2:3b`)**, **Google Gemini**, or **OpenAI** when configured.
   - Renders multi-layered high-resolution panel artwork featuring architectural/sci-fi/shrine/lab/rift backgrounds, perspective floor grids, **Ben-Day halftone dot matrices**, **radial manga speed-lines**, expressive posed character silhouettes, energy clashes, and dramatic eye/visor close-up cut-ins.
3. **Interactive Comic Page Canvas, Draggable Balloons & Web Audio SFX Stamp Bar**:
   - **Draggable & Editable Balloons**: Click or drag any *Speech Bubble*, *Thought Cloud*, *Narrator Caption*, *Scream Burst*, or *Radio Transmission* directly on the comic page canvas.
   - **Dynamic SFX Action Stamp Bar (`POW!`, `KRAKOOM!`, `WHOOSH!`, `ZAP!`, `MENACING ゴゴゴ`, `CLANG!`, `THWIP!`, `KA-BOOM!`)**: Stamp stylized comic sound effects onto any panel and hear real-time **Web Audio API synthesized comic sound effects**.
   - **3 Pre-Loaded Showcase Comic Issues**: Ships ready to read and edit with *NEON RONIN: CYBER ECLIPSE*, *SOLAR GUARDIANS: CHRONOS CRISIS*, and *BLADE OF THE ASTRAL SHRINE*.
   - **One-Click Print & Composite Exports**: Export a high-resolution composite page PNG (`/api/issues/{id}/pages/{page}/composite.png`) or a standalone printable multi-page HTML/PDF edition (`/api/issues/{id}/export.html`).

---

## 🚀 Quick Start

```bash
cd /usr/local/google/home/morrisette/.gemini/jetski/scratch/panelforge
chmod +x run.sh
./run.sh
```

Then open **http://127.0.0.1:8092** in your browser.

### Diagnostics & Automated Tests

```bash
# Run setup & health check
.venv/bin/python scripts/selfcheck.py

# Run full unit, API smoke, and headless Chromium Playwright UI suite
.venv/bin/pytest -v
```
