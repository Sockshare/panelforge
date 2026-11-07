/**
 * PanelForge — Studio Ghibli & AI Comic Book Studio Frontend Controller
 */

const state = {
  catalog: null,
  settings: null,
  issuesList: [],
  currentIssue: null,
  activePageNumber: 1,
  activePanelNumber: 1,
  activeBubbleId: null,
  sfxAudioEnabled: true,
  audioCtx: null,
  drawerOpen: false,
};

function showToast(msg, duration = 2600) {
  const el = document.getElementById("studio-toast");
  if (!el) return;
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(el._timer);
  el._timer = setTimeout(() => el.classList.add("hidden"), duration);
}

function setDrawerOpen(open) {
  state.drawerOpen = Boolean(open);
  const drawer = document.getElementById("panel-editor-drawer");
  if (drawer) {
    drawer.classList.toggle("closed", !state.drawerOpen);
  }
}

/* Web Audio Synthesized Comic Sound Effects */
function playSfxSynth(presetId) {
  if (!state.sfxAudioEnabled) return;
  try {
    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    if (!AudioContextClass) return;
    if (!state.audioCtx) state.audioCtx = new AudioContextClass();
    const ctx = state.audioCtx;
    if (ctx.state === "suspended") ctx.resume();

    const preset = (state.catalog?.sfx_presets || []).find((p) => p.id === presetId) || {
      synth: { type: "punch", freq: 160, duration: 0.28 },
    };
    const { type, freq, duration } = preset.synth || { type: "punch", freq: 160, duration: 0.28 };
    const now = ctx.currentTime;

    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.connect(gain);
    gain.connect(ctx.destination);

    if (type === "laser" || type === "snap") {
      osc.type = "sawtooth";
      osc.frequency.setValueAtTime(freq, now);
      osc.frequency.exponentialRampToValueAtTime(90, now + duration);
    } else if (type === "sword") {
      osc.type = "triangle";
      osc.frequency.setValueAtTime(freq, now);
      osc.frequency.exponentialRampToValueAtTime(freq * 1.45, now + duration * 0.4);
      osc.frequency.exponentialRampToValueAtTime(420, now + duration);
    } else if (type === "sweep") {
      osc.type = "sine";
      osc.frequency.setValueAtTime(220, now);
      osc.frequency.exponentialRampToValueAtTime(freq, now + duration * 0.5);
      osc.frequency.exponentialRampToValueAtTime(120, now + duration);
    } else {
      osc.type = "square";
      osc.frequency.setValueAtTime(freq, now);
      osc.frequency.exponentialRampToValueAtTime(38, now + duration);
    }

    gain.gain.setValueAtTime(0.16, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + duration);
    osc.start(now);
    osc.stop(now + duration);
  } catch (_err) {
    // Ignore audio context restrictions in headless browsers
  }
}

async function apiFetch(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(errText || `HTTP ${res.status}`);
  }
  return res.json();
}

function getActivePage() {
  if (!state.currentIssue) return null;
  return (
    state.currentIssue.pages.find((p) => p.page_number === state.activePageNumber) ||
    state.currentIssue.pages[0] ||
    null
  );
}

function getActivePanel() {
  const page = getActivePage();
  if (!page) return null;
  return (
    page.panels.find((pan) => pan.panel_number === state.activePanelNumber) ||
    page.panels[0] ||
    null
  );
}

function populateCatalogControls() {
  const cat = state.catalog;
  if (!cat) return;

  const fillSelect = (id, items, valKey = "id", labelKey = "name") => {
    const sel = document.getElementById(id);
    if (!sel) return;
    sel.innerHTML = items
      .map((item) => `<option value="${item[valKey]}">${item[labelKey]}</option>`)
      .join("");
  };

  fillSelect("header-style-select", cat.styles);
  fillSelect("director-style", cat.styles);
  fillSelect("director-layout", cat.layouts);
  fillSelect("page-layout-select", cat.layouts);
  fillSelect("insp-camera", cat.camera_angles);
  fillSelect("insp-setting", cat.settings);
  fillSelect("insp-mood", cat.lighting_moods);
  fillSelect("insp-pose", cat.poses);
  fillSelect("insp-expression", cat.expressions);
  fillSelect("insp-primary-char", cat.characters);
  fillSelect("insp-secondary-char", cat.characters);

  // Featured 4 Studio Ghibli characters for Cast Modal & Story Generator
  const featuredChars = cat.characters.slice(0, 4);

  // Director Cast Checkboxes
  const castWrap = document.getElementById("director-cast-list");
  if (castWrap) {
    const defaults = new Set(["aria_sky_pirate", "milo_alchemist", "sylvan_spirit", "kael_knight"]);
    castWrap.innerHTML = featuredChars
      .map(
        (c) => `
        <label class="cast-pick-chip" title="${c.role} — ${c.signature_gear}">
          <input type="checkbox" name="director-cast" value="${c.id}" ${defaults.has(c.id) ? "checked" : ""} />
          <span class="cast-swatch" style="background:${c.primary_color}"></span>
          <span>${c.name.split(" (")[0]}</span>
        </label>
      `
      )
      .join("");
  }

  // Studio Ghibli Painted Cast Portrait Cards Modal
  const portraitGrid = document.getElementById("cast-portrait-grid");
  if (portraitGrid) {
    portraitGrid.innerHTML = featuredChars
      .map(
        (c) => `
        <article class="cast-portrait-card" data-cast-card="${c.id}">
          <img class="cast-portrait-img" src="${c.portrait_url}" alt="${c.name}" />
          <div class="cast-portrait-body">
            <div class="cast-portrait-name">${c.name}</div>
            <div class="cast-portrait-role">${c.role} • ${c.archetype}</div>
            <div class="cast-portrait-gear"><strong>Gear:</strong> ${c.signature_gear}</div>
            <div class="cast-portrait-quote">"${c.tagline}"</div>
            <button class="btn btn-secondary btn-full" type="button" data-spotlight-char="${c.id}">
              🎨 Feature in Active Panel
            </button>
          </div>
        </article>
      `
      )
      .join("");

    portraitGrid.querySelectorAll("[data-spotlight-char]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const charId = btn.getAttribute("data-spotlight-char");
        document.getElementById("cast-modal")?.classList.add("hidden");
        await handleFeatureCharacterInPanel(charId);
      });
    });
  }

  // SFX Stamp Toolbar in Floating Bottom Dock
  const sfxBar = document.getElementById("sfx-stamp-bar");
  if (sfxBar) {
    sfxBar.innerHTML =
      `<span class="dock-label">⚡ SFX:</span>` +
      cat.sfx_presets
        .map(
          (s) => `
          <button class="btn-sfx-stamp" type="button" data-sfx-preset="${s.id}" title="Stamp ${s.text} onto active panel">
            ${s.text}
          </button>
        `
        )
        .join("");

    sfxBar.querySelectorAll("[data-sfx-preset]").forEach((btn) => {
      btn.addEventListener("click", () => handleAddSfxStamp(btn.getAttribute("data-sfx-preset")));
    });
  }
}

async function handleFeatureCharacterInPanel(charId) {
  const issue = state.currentIssue;
  const page = getActivePage();
  const panel = getActivePanel();
  if (!issue || !page || !panel) return;

  try {
    const res = await apiFetch(
      `/api/issues/${issue.id}/pages/${page.page_number}/panels/${panel.panel_number}`,
      {
        method: "PUT",
        body: JSON.stringify({
          primary_character: charId,
          camera_angle: "extreme_closeup",
          rerender_art: true,
        }),
      }
    );
    state.currentIssue = res.issue;
    renderPageCanvas();
    renderInspector();
    showToast(`Featured painted portrait in Panel #${panel.panel_number}!`);
  } catch (err) {
    showToast(`Failed featuring character: ${err.message}`);
  }
}

function renderIssueRack() {
  const listEl = document.getElementById("issue-rack-list");
  const countEl = document.getElementById("issue-count-badge");
  const headerIssueSel = document.getElementById("header-issue-select");

  if (countEl) countEl.textContent = `${state.issuesList.length} Issues`;

  if (headerIssueSel) {
    headerIssueSel.innerHTML = state.issuesList
      .map(
        (item) =>
          `<option value="${item.id}" ${state.currentIssue && state.currentIssue.id === item.id ? "selected" : ""}>${item.title}</option>`
      )
      .join("");
  }

  if (!listEl) return;
  listEl.innerHTML = state.issuesList
    .map((item) => {
      const isActive = state.currentIssue && state.currentIssue.id === item.id;
      return `
        <div class="rack-item ${isActive ? "active" : ""}" role="listitem" data-issue-id="${item.id}">
          <div>
            <div class="rack-item-title">${item.title}</div>
            <div class="rack-item-sub">#${item.issue_number} • ${item.page_count}p / ${item.panel_count} panels</div>
          </div>
          <span class="rack-badge">${item.cover_badge}</span>
        </div>
      `;
    })
    .join("");

  listEl.querySelectorAll("[data-issue-id]").forEach((card) => {
    card.addEventListener("click", () => {
      const id = card.getAttribute("data-issue-id");
      if (id) {
        document.getElementById("story-modal")?.classList.add("hidden");
        loadIssueById(id);
      }
    });
  });
}

function renderPageCanvas() {
  const issue = state.currentIssue;
  const page = getActivePage();
  if (!issue || !page) return;

  // Stage top bar & header selectors
  const titleEl = document.getElementById("stage-issue-title");
  if (titleEl) titleEl.textContent = `${issue.title} (#${issue.issue_number})`;

  const styleSelect = document.getElementById("header-style-select");
  if (styleSelect) styleSelect.value = issue.style_id;

  const issueSelect = document.getElementById("header-issue-select");
  if (issueSelect) issueSelect.value = issue.id;

  const editBtn = document.getElementById("btn-toggle-inspector");
  if (editBtn) editBtn.textContent = `🎨 Edit Panel #${state.activePanelNumber}`;

  const stagePanelArtBtn = document.getElementById("btn-stage-panel-art");
  if (stagePanelArtBtn) stagePanelArtBtn.textContent = `✨ New Panel #${state.activePanelNumber} Art`;

  const tabsEl = document.getElementById("page-tabs-container");
  if (tabsEl) {
    tabsEl.innerHTML = issue.pages
      .map(
        (pg) => `
        <button class="page-tab-btn ${pg.page_number === page.page_number ? "active" : ""}" type="button" data-page-num="${pg.page_number}">
          Page ${pg.page_number}
        </button>
      `
      )
      .join("");
    tabsEl.querySelectorAll("[data-page-num]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.activePageNumber = parseInt(btn.getAttribute("data-page-num"), 10);
        const newPage = getActivePage();
        if (newPage && newPage.panels.length) {
          state.activePanelNumber = newPage.panels[0].panel_number;
          state.activeBubbleId = newPage.panels[0].bubbles[0]?.id || null;
        }
        renderPageCanvas();
        renderInspector();
      });
    });
  }

  const layoutSelect = document.getElementById("page-layout-select");
  if (layoutSelect) layoutSelect.value = page.layout_template;

  // Style frame & header
  const styleMeta =
    (state.catalog?.styles || []).find((s) => s.id === issue.style_id) ||
    { gutter_hex: "#f6f1e3", accent_hex: "#f59e0b", badge: "STUDIO GHIBLI GOUACHE" };

  const frameEl = document.getElementById("comic-page-frame");
  if (frameEl) frameEl.style.background = styleMeta.gutter_hex;

  const hLeft = document.getElementById("cp-header-left");
  const hRight = document.getElementById("cp-header-right");
  if (hLeft) hLeft.textContent = `${issue.title.toUpperCase()} • ISSUE #${issue.issue_number}`;
  if (hRight) hRight.textContent = `PAGE ${page.page_number} • ${styleMeta.badge}`;

  // Layout slots
  const layoutMeta =
    (state.catalog?.layouts || []).find((l) => l.id === page.layout_template) ||
    state.catalog.layouts[0];
  const slots = layoutMeta.slots;

  const canvasEl = document.getElementById("comic-page-canvas");
  if (!canvasEl) return;
  canvasEl.innerHTML = "";

  page.panels.forEach((panel, idx) => {
    const slot = slots[idx % slots.length];
    const slotEl = document.createElement("div");
    slotEl.className = `comic-panel-slot ${panel.panel_number === state.activePanelNumber ? "selected" : ""}`;
    slotEl.dataset.panelNumber = String(panel.panel_number);
    slotEl.style.left = `${(slot.x * 100).toFixed(2)}%`;
    slotEl.style.top = `${(slot.y * 100).toFixed(2)}%`;
    slotEl.style.width = `${(slot.w * 100).toFixed(2)}%`;
    slotEl.style.height = `${(slot.h * 100).toFixed(2)}%`;

    const imgEl = document.createElement("img");
    imgEl.className = "panel-art-img";
    imgEl.alt = `Panel ${panel.panel_number} Artwork`;
    const cacheBust = `${encodeURIComponent(issue.updated_at || "1")}_${panel.art_seed || 0}`;
    imgEl.src = `${panel.image_url}?v=${cacheBust}`;
    slotEl.appendChild(imgEl);

    // Setting / Camera tag & panel number badge
    const camTag = document.createElement("span");
    camTag.className = "panel-camera-tag";
    camTag.textContent = panel.setting.replace(/_/g, " ");
    slotEl.appendChild(camTag);

    const numTag = document.createElement("span");
    numTag.className = "panel-badge-tag";
    numTag.textContent = `#${panel.panel_number}`;
    slotEl.appendChild(numTag);

    // SFX Stamps on this panel
    (panel.sfx_stamps || []).forEach((sfx) => {
      const sfxEl = document.createElement("div");
      sfxEl.className = "canvas-sfx";
      sfxEl.dataset.sfxId = sfx.id;
      sfxEl.textContent = sfx.text;
      sfxEl.style.left = `${sfx.x}%`;
      sfxEl.style.top = `${sfx.y}%`;
      sfxEl.style.color = sfx.color;
      sfxEl.style.transform = `translate(-50%, -50%) rotate(${sfx.angle}deg) scale(${sfx.scale})`;
      makeOverlayDraggable(sfxEl, slotEl, panel, (nx, ny) => {
        sfx.x = nx;
        sfx.y = ny;
        persistPanelOverlays(panel);
      });
      slotEl.appendChild(sfxEl);
    });

    // Speech / Thought / Caption / Scream / Radio Bubbles
    (panel.bubbles || []).forEach((bub) => {
      const bubEl = document.createElement("div");
      const isSelectedBub = bub.id === state.activeBubbleId;
      bubEl.className = `canvas-bubble type-${bub.type} tail-${bub.tail_dir || "bottom"} ${isSelectedBub ? "active-bubble" : ""}`;
      bubEl.dataset.bubbleId = bub.id;
      bubEl.style.left = `${bub.x}%`;
      bubEl.style.top = `${bub.y}%`;

      if (bub.speaker && bub.type !== "caption") {
        const spkEl = document.createElement("div");
        spkEl.className = "bubble-speaker-tag";
        spkEl.textContent = bub.speaker;
        bubEl.appendChild(spkEl);
      }

      const txtEl = document.createElement("div");
      txtEl.className = "bubble-copy-text";
      txtEl.textContent = bub.text;
      bubEl.appendChild(txtEl);

      const tailEl = document.createElement("div");
      tailEl.className = "bubble-tail-ind";
      bubEl.appendChild(tailEl);

      bubEl.addEventListener("click", (ev) => {
        ev.stopPropagation();
        state.activePanelNumber = panel.panel_number;
        state.activeBubbleId = bub.id;
        setDrawerOpen(true);
        renderPageCanvas();
        renderInspector();
      });

      makeOverlayDraggable(bubEl, slotEl, panel, (nx, ny) => {
        bub.x = nx;
        bub.y = ny;
        state.activePanelNumber = panel.panel_number;
        state.activeBubbleId = bub.id;
        renderInspector();
        persistPanelOverlays(panel);
      });

      slotEl.appendChild(bubEl);
    });

    slotEl.addEventListener("click", () => {
      state.activePanelNumber = panel.panel_number;
      state.activeBubbleId = panel.bubbles[0]?.id || null;
      setDrawerOpen(true);
      renderPageCanvas();
      renderInspector();
    });

    canvasEl.appendChild(slotEl);
  });
}

function makeOverlayDraggable(el, containerEl, panel, onDropCallback) {
  let dragging = false;
  let moved = false;

  el.addEventListener("pointerdown", (e) => {
    e.stopPropagation();
    dragging = true;
    moved = false;
    el.setPointerCapture(e.pointerId);
  });

  el.addEventListener("pointermove", (e) => {
    if (!dragging) return;
    moved = true;
    const rect = containerEl.getBoundingClientRect();
    const rawX = ((e.clientX - rect.left) / Math.max(1, rect.width)) * 100;
    const rawY = ((e.clientY - rect.top) / Math.max(1, rect.height)) * 100;
    const clampedX = Math.max(5, Math.min(94, Math.round(rawX)));
    const clampedY = Math.max(5, Math.min(91, Math.round(rawY)));
    el.style.left = `${clampedX}%`;
    el.style.top = `${clampedY}%`;
    el.dataset.dragX = String(clampedX);
    el.dataset.dragY = String(clampedY);
  });

  el.addEventListener("pointerup", (e) => {
    if (!dragging) return;
    dragging = false;
    try {
      el.releasePointerCapture(e.pointerId);
    } catch (_err) {}
    if (moved && el.dataset.dragX && el.dataset.dragY) {
      onDropCallback(parseFloat(el.dataset.dragX), parseFloat(el.dataset.dragY));
    }
  });
}

async function persistPanelOverlays(panel) {
  const issue = state.currentIssue;
  const page = getActivePage();
  if (!issue || !page) return;
  try {
    const data = await apiFetch(
      `/api/issues/${issue.id}/pages/${page.page_number}/panels/${panel.panel_number}`,
      {
        method: "PUT",
        body: JSON.stringify({
          bubbles: panel.bubbles,
          sfx_stamps: panel.sfx_stamps,
          rerender_art: false,
        }),
      }
    );
    state.currentIssue = data.issue;
  } catch (err) {
    console.error("Failed saving overlay coordinates:", err);
  }
}

function renderInspector() {
  const panel = getActivePanel();
  if (!panel) return;

  const titleEl = document.getElementById("inspector-panel-title");
  if (titleEl) titleEl.textContent = `🎨 Panel #${panel.panel_number} Director`;

  document.getElementById("insp-camera").value = panel.camera_angle;
  document.getElementById("insp-setting").value = panel.setting;
  document.getElementById("insp-mood").value = panel.lighting_mood;
  document.getElementById("insp-pose").value = panel.pose;
  document.getElementById("insp-primary-char").value = panel.primary_character;
  document.getElementById("insp-secondary-char").value = panel.secondary_character || panel.primary_character;
  document.getElementById("insp-expression").value = panel.expression;
  document.getElementById("insp-speed-lines").checked = Boolean(panel.speed_lines);

  const htPct = Math.round((panel.halftone_intensity ?? 0.12) * 100);
  document.getElementById("insp-halftone").value = String(htPct);
  document.getElementById("halftone-val-label").textContent = `${htPct}%`;
  document.getElementById("insp-scene-desc").value = panel.scene_description || "";

  // Bubbles Chip List
  const bubListEl = document.getElementById("inspector-bubble-list");
  if (bubListEl) {
    if (!panel.bubbles.length) {
      bubListEl.innerHTML = `<span class="hint-tag">No balloons yet — click 💬 Speech in the bottom dock!</span>`;
    } else {
      if (!state.activeBubbleId || !panel.bubbles.some((b) => b.id === state.activeBubbleId)) {
        state.activeBubbleId = panel.bubbles[0].id;
      }
      bubListEl.innerHTML = panel.bubbles
        .map(
          (b, i) => `
          <button class="insp-chip ${b.id === state.activeBubbleId ? "active" : ""}" type="button" data-select-bub="${b.id}">
            #${i + 1} ${b.speaker || b.type}
          </button>
        `
        )
        .join("");

      bubListEl.querySelectorAll("[data-select-bub]").forEach((btn) => {
        btn.addEventListener("click", () => {
          state.activeBubbleId = btn.getAttribute("data-select-bub");
          renderPageCanvas();
          renderInspector();
        });
      });
    }
  }

  // Populate active bubble form
  const activeBub = panel.bubbles.find((b) => b.id === state.activeBubbleId) || panel.bubbles[0];
  const formEl = document.getElementById("bubble-editor-form");
  if (activeBub && formEl) {
    formEl.classList.remove("hidden");
    document.getElementById("bub-type").value = activeBub.type;
    document.getElementById("bub-tail").value = activeBub.tail_dir || "bottom";
    document.getElementById("bub-speaker").value = activeBub.speaker || "";
    document.getElementById("bub-text").value = activeBub.text || "";
    document.getElementById("bub-x").value = String(Math.round(activeBub.x));
    document.getElementById("bub-y").value = String(Math.round(activeBub.y));
  } else if (formEl) {
    formEl.classList.add("hidden");
  }

  // SFX Stamp List
  const sfxListEl = document.getElementById("inspector-sfx-list");
  if (sfxListEl) {
    if (!panel.sfx_stamps.length) {
      sfxListEl.innerHTML = `<span class="hint-tag">Click any SFX button in the bottom dock!</span>`;
    } else {
      sfxListEl.innerHTML = panel.sfx_stamps
        .map(
          (s) => `
          <span class="insp-chip">
            ${s.text}
            <button class="chip-del-btn" type="button" data-del-sfx="${s.id}" title="Remove SFX">✕</button>
          </span>
        `
        )
        .join("");
      sfxListEl.querySelectorAll("[data-del-sfx]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const sid = btn.getAttribute("data-del-sfx");
          panel.sfx_stamps = panel.sfx_stamps.filter((s) => s.id !== sid);
          persistPanelOverlays(panel).then(() => {
            renderPageCanvas();
            renderInspector();
            showToast("Removed SFX stamp");
          });
        });
      });
    }
  }
}

async function loadIssueById(issueId) {
  const data = await apiFetch(`/api/issues/${issueId}`);
  state.currentIssue = data.issue;
  state.activePageNumber = state.currentIssue.pages[0]?.page_number || 1;
  const firstPan = state.currentIssue.pages[0]?.panels[0];
  state.activePanelNumber = firstPan?.panel_number || 1;
  state.activeBubbleId = firstPan?.bubbles[0]?.id || null;

  renderIssueRack();
  renderPageCanvas();
  renderInspector();
}

async function handleChangeIssueStyle(newStyleId) {
  const issue = state.currentIssue;
  if (!issue) return;
  try {
    showToast(`Applying ${newStyleId.replace("_", " ")} art filter...`);
    const res = await apiFetch(`/api/issues/${issue.id}/style`, {
      method: "PUT",
      body: JSON.stringify({ style_id: newStyleId }),
    });
    state.currentIssue = res.issue;
    const listRes = await apiFetch("/api/issues");
    state.issuesList = listRes.issues;
    renderIssueRack();
    renderPageCanvas();
    renderInspector();
    showToast(`Switched style to ${res.issue.subtitle}!`);
  } catch (err) {
    showToast(`Failed switching style: ${err.message}`);
  }
}

async function handleForgeIssue() {
  const btn = document.getElementById("btn-forge-issue");
  const title = document.getElementById("director-title").value.trim();
  const premise = document.getElementById("director-premise").value.trim();
  const style_id = document.getElementById("director-style").value;
  const layout_template = document.getElementById("director-layout").value;
  const pageCountEl = document.getElementById("director-page-count");
  const page_count = Math.max(1, Math.min(5, parseInt(pageCountEl?.value || "2", 10)));

  const checkedCast = Array.from(document.querySelectorAll('input[name="director-cast"]:checked')).map(
    (el) => el.value
  );
  const cast_ids = checkedCast.length
    ? checkedCast
    : ["aria_sky_pirate", "milo_alchemist", "sylvan_spirit", "kael_knight"];

  if (!premise) {
    showToast("Please enter a comic story premise first!");
    return;
  }

  btn.disabled = true;
  btn.textContent = "⚡ Painting Panels...";
  try {
    const res = await apiFetch("/api/issues/generate", {
      method: "POST",
      body: JSON.stringify({
        title,
        premise,
        style_id,
        layout_template,
        cast_ids,
        page_count,
      }),
    });
    const listRes = await apiFetch("/api/issues");
    state.issuesList = listRes.issues;
    await loadIssueById(res.issue.id);
    document.getElementById("story-modal")?.classList.add("hidden");
    playSfxSynth("krakoom");
    showToast(`Created "${res.issue.title}" (${res.issue.pages.length} pages with AI artwork)!`);
  } catch (err) {
    showToast(`Failed to generate issue: ${err.message}`);
  } finally {
    btn.disabled = false;
    btn.textContent = "⚡ Forge New Comic Issue";
  }
}

async function handleQuickCreateComicBook() {
  const btn = document.getElementById("btn-quick-create-comic");
  const title = (document.getElementById("quick-comic-title")?.value || "").trim() || "NEW STUDIO COMIC ISSUE";
  const premise = (document.getElementById("quick-comic-premise")?.value || "").trim();
  const page_count = Math.max(
    1,
    Math.min(5, parseInt(document.getElementById("quick-comic-pages")?.value || "2", 10))
  );
  const style_id = document.getElementById("header-style-select")?.value || "ghibli_anime";
  const layout_template = document.getElementById("page-layout-select")?.value || "grid_4";
  const cast_ids = ["aria_sky_pirate", "milo_alchemist", "sylvan_spirit", "kael_knight"];

  if (!premise) {
    showToast("Please enter a Story Premise & AI Artwork Prompt in the bar above!");
    return;
  }

  if (btn) {
    btn.disabled = true;
    btn.textContent = "⚡ Creating Comic & AI Art...";
  }
  try {
    const res = await apiFetch("/api/issues/generate", {
      method: "POST",
      body: JSON.stringify({
        title,
        premise,
        style_id,
        layout_template,
        cast_ids,
        page_count,
      }),
    });
    const listRes = await apiFetch("/api/issues");
    state.issuesList = listRes.issues;
    await loadIssueById(res.issue.id);
    playSfxSynth("krakoom");
    showToast(`Created "${res.issue.title}" (${res.issue.pages.length} pages with fresh AI art)!`);
  } catch (err) {
    showToast(`Failed creating comic book: ${err.message}`);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = "⚡ Create Comic Book";
    }
  }
}

async function handleGeneratePageAiArt() {
  const issue = state.currentIssue;
  const page = getActivePage();
  if (!issue || !page) return;

  const btn = document.getElementById("btn-generate-page-art");
  const customPrompt = (document.getElementById("quick-comic-premise")?.value || "").trim();
  if (btn) {
    btn.disabled = true;
    btn.textContent = "🎨 Generating Page Art...";
  }
  try {
    const res = await apiFetch(`/api/issues/${issue.id}/pages/${page.page_number}/generate-art`, {
      method: "POST",
      body: JSON.stringify({ art_prompt: customPrompt }),
    });
    state.currentIssue = res.issue;
    renderPageCanvas();
    renderInspector();
    playSfxSynth("zap");
    showToast(`Generated fresh AI artwork for all ${page.panels.length} panels on Page ${page.page_number}!`);
  } catch (err) {
    showToast(`Failed generating page artwork: ${err.message}`);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = "🎨 Generate Page AI Art";
    }
  }
}

async function handleGenerateBookAiArt() {
  const issue = state.currentIssue;
  if (!issue) return;

  const btn = document.getElementById("btn-generate-book-art");
  const customPrompt = (document.getElementById("quick-comic-premise")?.value || "").trim();
  if (btn) {
    btn.disabled = true;
    btn.textContent = "✨ Painting All Pages...";
  }
  try {
    const res = await apiFetch(`/api/issues/${issue.id}/generate-art`, {
      method: "POST",
      body: JSON.stringify({ art_prompt: customPrompt }),
    });
    state.currentIssue = res.issue;
    renderPageCanvas();
    renderInspector();
    playSfxSynth("krakoom");
    showToast(`Generated fresh AI artwork across all ${res.issue.pages.length} pages of "${res.issue.title}"!`);
  } catch (err) {
    showToast(`Failed generating comic book artwork: ${err.message}`);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = "✨ Generate All Comic Art";
    }
  }
}

async function handleGenerateSinglePanelAiArt() {
  const issue = state.currentIssue;
  const page = getActivePage();
  const panel = getActivePanel();
  if (!issue || !page || !panel) return;

  const btnDrawer = document.getElementById("btn-generate-panel-art");
  const btnStage = document.getElementById("btn-stage-panel-art");
  if (btnDrawer) {
    btnDrawer.disabled = true;
    btnDrawer.textContent = "✨ Painting...";
  }
  if (btnStage) {
    btnStage.disabled = true;
    btnStage.textContent = "✨ Painting...";
  }
  try {
    const descEl = document.getElementById("insp-scene-desc");
    const customDesc = descEl && descEl.value.trim() ? descEl.value.trim() : panel.scene_description;
    const newSeed = Math.floor(Math.random() * 9000000) + 100000;
    const res = await apiFetch(
      `/api/issues/${issue.id}/pages/${page.page_number}/panels/${panel.panel_number}`,
      {
        method: "PUT",
        body: JSON.stringify({
          scene_description: customDesc,
          art_seed: newSeed,
          rerender_art: true,
        }),
      }
    );
    state.currentIssue = res.issue;
    renderPageCanvas();
    renderInspector();
    playSfxSynth("zap");
    showToast(`Generated new AI artwork for Panel #${panel.panel_number}!`);
  } catch (err) {
    showToast(`Failed generating panel art: ${err.message}`);
  } finally {
    if (btnDrawer) {
      btnDrawer.disabled = false;
      btnDrawer.textContent = "✨ Generate New AI Art";
    }
    if (btnStage) {
      btnStage.disabled = false;
      btnStage.textContent = `✨ New Panel #${state.activePanelNumber} Art`;
    }
  }
}

function rollRandomPremiseSeed() {
  const seeds = state.catalog?.random_seeds || [];
  if (!seeds.length) return null;
  const pick = seeds[Math.floor(Math.random() * seeds.length)];
  const dirTitle = document.getElementById("director-title");
  const dirPrem = document.getElementById("director-premise");
  const dirStyle = document.getElementById("director-style");
  const dirLayout = document.getElementById("director-layout");
  if (dirTitle) dirTitle.value = pick.title;
  if (dirPrem) dirPrem.value = pick.premise;
  if (dirStyle) dirStyle.value = pick.style_id;
  if (dirLayout) dirLayout.value = pick.layout_template;

  const quickTitle = document.getElementById("quick-comic-title");
  const quickPrem = document.getElementById("quick-comic-premise");
  if (quickTitle) quickTitle.value = pick.title;
  if (quickPrem) quickPrem.value = pick.premise;

  const castSet = new Set(pick.cast_ids || []);
  document.querySelectorAll('input[name="director-cast"]').forEach((cb) => {
    cb.checked = castSet.has(cb.value);
  });
  return pick;
}

async function handleApplyPanelChanges() {
  const issue = state.currentIssue;
  const page = getActivePage();
  const panel = getActivePanel();
  if (!issue || !page || !panel) return;

  const btn = document.getElementById("btn-apply-panel");
  btn.disabled = true;
  btn.textContent = "🎨 Rendering...";
  try {
    const payload = {
      camera_angle: document.getElementById("insp-camera").value,
      setting: document.getElementById("insp-setting").value,
      lighting_mood: document.getElementById("insp-mood").value,
      pose: document.getElementById("insp-pose").value,
      primary_character: document.getElementById("insp-primary-char").value,
      secondary_character: document.getElementById("insp-secondary-char").value,
      expression: document.getElementById("insp-expression").value,
      speed_lines: document.getElementById("insp-speed-lines").checked,
      halftone_intensity: parseInt(document.getElementById("insp-halftone").value, 10) / 100.0,
      scene_description: document.getElementById("insp-scene-desc").value,
      rerender_art: true,
    };

    const res = await apiFetch(
      `/api/issues/${issue.id}/pages/${page.page_number}/panels/${panel.panel_number}`,
      {
        method: "PUT",
        body: JSON.stringify(payload),
      }
    );
    state.currentIssue = res.issue;
    renderPageCanvas();
    renderInspector();
    playSfxSynth("whoosh");
    showToast(`Updated Panel #${panel.panel_number} artwork!`);
  } catch (err) {
    showToast(`Error updating panel: ${err.message}`);
  } finally {
    btn.disabled = false;
    btn.textContent = "🎨 Apply Settings";
  }
}

async function handleRerollPanel() {
  const issue = state.currentIssue;
  const page = getActivePage();
  const panel = getActivePanel();
  if (!issue || !page || !panel) return;

  try {
    const res = await apiFetch(
      `/api/issues/${issue.id}/pages/${page.page_number}/panels/${panel.panel_number}/reroll`,
      { method: "POST" }
    );
    state.currentIssue = res.issue;
    renderPageCanvas();
    renderInspector();
    playSfxSynth("zap");
    showToast(`Re-rolled Panel #${panel.panel_number} scene, camera & dialogue!`);
  } catch (err) {
    showToast(`Error re-rolling panel: ${err.message}`);
  }
}

async function handleAddBubble(bubbleType) {
  const issue = state.currentIssue;
  const page = getActivePage();
  const panel = getActivePanel();
  if (!issue || !page || !panel) return;

  const defaultCopy = {
    speech: "Look ahead through the clouds — the floating island is right there!",
    thought: "The wind currents feel different near the ancient ruins...",
    caption: "MEANWHILE, ABOVE THE SEA OF CLOUDS...",
    scream: "HOLD ONTO THE RIGGING — FULL SPEED AHEAD!!",
    radio: "[COMPASS SIGNAL]: Resonance detected in the temple!",
  };
  const primaryChar = (state.catalog?.characters || []).find((c) => c.id === panel.primary_character);
  const speakerName =
    bubbleType === "caption" ? "NARRATOR" : primaryChar ? primaryChar.name.split(" (")[0] : "Aria";

  const offset = (panel.bubbles.length * 14) % 42;
  const res = await apiFetch(
    `/api/issues/${issue.id}/pages/${page.page_number}/panels/${panel.panel_number}/bubbles`,
    {
      method: "POST",
      body: JSON.stringify({
        type: bubbleType,
        speaker: speakerName,
        text: defaultCopy[bubbleType] || "New dialogue line!",
        x: 34 + offset,
        y: 24 + offset,
        tail_dir: bubbleType === "caption" ? "none" : "bottom",
      }),
    }
  );
  state.currentIssue = res.issue;
  state.activeBubbleId = res.bubble.id;
  renderPageCanvas();
  renderInspector();
  playSfxSynth("thwip");
  showToast(`Added ${bubbleType} balloon to Panel #${panel.panel_number}`);
}

async function handleSaveBubbleEdits() {
  const panel = getActivePanel();
  if (!panel) return;
  const bub = panel.bubbles.find((b) => b.id === state.activeBubbleId) || panel.bubbles[0];
  if (!bub) return;

  bub.type = document.getElementById("bub-type").value;
  bub.tail_dir = document.getElementById("bub-tail").value;
  bub.speaker = document.getElementById("bub-speaker").value.trim();
  bub.text = document.getElementById("bub-text").value.trim() || "...";
  bub.x = Math.max(4, Math.min(95, parseFloat(document.getElementById("bub-x").value) || 30));
  bub.y = Math.max(4, Math.min(92, parseFloat(document.getElementById("bub-y").value) || 22));

  await persistPanelOverlays(panel);
  renderPageCanvas();
  renderInspector();
  showToast("Updated dialogue balloon!");
}

async function handleDeleteBubble() {
  const panel = getActivePanel();
  if (!panel || !state.activeBubbleId) return;
  panel.bubbles = panel.bubbles.filter((b) => b.id !== state.activeBubbleId);
  state.activeBubbleId = panel.bubbles[0]?.id || null;
  await persistPanelOverlays(panel);
  renderPageCanvas();
  renderInspector();
  showToast("Deleted balloon");
}

async function handleAddSfxStamp(presetId) {
  const issue = state.currentIssue;
  const page = getActivePage();
  const panel = getActivePanel();
  if (!issue || !page || !panel) return;

  playSfxSynth(presetId);
  const jitterX = 64 + ((panel.sfx_stamps.length * 11) % 22);
  const jitterY = 22 + ((panel.sfx_stamps.length * 17) % 45);

  const res = await apiFetch(
    `/api/issues/${issue.id}/pages/${page.page_number}/panels/${panel.panel_number}/sfx`,
    {
      method: "POST",
      body: JSON.stringify({
        preset_id: presetId,
        x: jitterX,
        y: jitterY,
      }),
    }
  );
  state.currentIssue = res.issue;
  renderPageCanvas();
  renderInspector();
  showToast(`Stamped "${res.sfx.text}" on Panel #${panel.panel_number}!`);
}

async function handleChangePageLayout(newLayoutId) {
  const issue = state.currentIssue;
  const page = getActivePage();
  if (!issue || !page) return;
  const res = await apiFetch(`/api/issues/${issue.id}/pages/${page.page_number}/layout`, {
    method: "PUT",
    body: JSON.stringify({ layout_template: newLayoutId }),
  });
  state.currentIssue = res.issue;
  const updatedPage = getActivePage();
  if (updatedPage && updatedPage.panels.length) {
    state.activePanelNumber = updatedPage.panels[0].panel_number;
  }
  renderPageCanvas();
  renderInspector();
  showToast(`Switched Page ${page.page_number} layout to ${newLayoutId}`);
}

async function handleAddPage() {
  const issue = state.currentIssue;
  if (!issue) return;
  const layout_template = document.getElementById("page-layout-select").value || "grid_4";
  const res = await apiFetch(`/api/issues/${issue.id}/pages`, {
    method: "POST",
    body: JSON.stringify({ layout_template }),
  });
  state.currentIssue = res.issue;
  state.activePageNumber = res.added_page;
  const addedPage = getActivePage();
  if (addedPage && addedPage.panels.length) {
    state.activePanelNumber = addedPage.panels[0].panel_number;
  }
  renderIssueRack();
  renderPageCanvas();
  renderInspector();
  playSfxSynth("whoosh");
  showToast(`Added Page ${res.added_page} to ${issue.title}!`);
}

function wireEvents() {
  // Header Selectors
  document.getElementById("header-issue-select")?.addEventListener("change", (e) => {
    if (e.target.value) loadIssueById(e.target.value);
  });

  document.getElementById("header-style-select")?.addEventListener("change", (e) => {
    if (e.target.value) handleChangeIssueStyle(e.target.value);
  });

  document.getElementById("page-layout-select")?.addEventListener("change", (e) => {
    handleChangePageLayout(e.target.value);
  });

  // Inline Comic Book Creator Bar Toggle & Actions
  document.getElementById("btn-toggle-creator-bar")?.addEventListener("click", () => {
    const bar = document.getElementById("comic-creator-bar");
    if (bar) bar.classList.toggle("collapsed");
  });

  document.getElementById("btn-quick-roll-seed")?.addEventListener("click", () => {
    const pick = rollRandomPremiseSeed();
    if (pick) showToast(`Loaded comic idea: "${pick.title}"`);
  });

  document.getElementById("btn-quick-create-comic")?.addEventListener("click", handleQuickCreateComicBook);
  document.getElementById("btn-generate-page-art")?.addEventListener("click", handleGeneratePageAiArt);
  document.getElementById("btn-generate-book-art")?.addEventListener("click", handleGenerateBookAiArt);
  document.getElementById("btn-stage-panel-art")?.addEventListener("click", handleGenerateSinglePanelAiArt);
  document.getElementById("btn-generate-panel-art")?.addEventListener("click", handleGenerateSinglePanelAiArt);

  // Slide-Over Panel Editor Drawer toggles
  document.getElementById("btn-directors-cut")?.addEventListener("click", () => {
    setDrawerOpen(!state.drawerOpen);
  });
  document.getElementById("btn-toggle-inspector")?.addEventListener("click", () => {
    setDrawerOpen(!state.drawerOpen);
  });
  document.getElementById("btn-close-drawer")?.addEventListener("click", () => {
    setDrawerOpen(false);
  });

  // Canvas Zoom Controls
  document.querySelectorAll("[data-zoom]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-zoom]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const scale = parseFloat(btn.getAttribute("data-zoom")) || 1;
      const frame = document.getElementById("comic-page-frame");
      if (frame) {
        frame.style.transform = scale === 1 ? "none" : `scale(${scale})`;
      }
    });
  });

  // Story Generator Modal
  const storyModal = document.getElementById("story-modal");
  document.getElementById("btn-open-story-modal")?.addEventListener("click", () => {
    storyModal?.classList.remove("hidden");
  });
  document.getElementById("btn-close-story-modal")?.addEventListener("click", () => {
    storyModal?.classList.add("hidden");
  });

  // Cast & Character Portraits Modal
  const castModal = document.getElementById("cast-modal");
  document.getElementById("btn-open-cast-modal")?.addEventListener("click", () => {
    castModal?.classList.remove("hidden");
  });
  document.getElementById("btn-close-cast-modal")?.addEventListener("click", () => {
    castModal?.classList.add("hidden");
  });

  // Escape key closes open modals or drawer
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      storyModal?.classList.add("hidden");
      castModal?.classList.add("hidden");
      document.getElementById("settings-modal")?.classList.add("hidden");
      setDrawerOpen(false);
    }
  });

  document.getElementById("btn-roll-seed")?.addEventListener("click", () => {
    const pick = rollRandomPremiseSeed();
    if (pick) showToast(`Loaded seed: "${pick.title}"`);
  });

  document.getElementById("btn-random-issue")?.addEventListener("click", async () => {
    rollRandomPremiseSeed();
    await handleForgeIssue();
  });

  document.getElementById("btn-forge-issue")?.addEventListener("click", handleForgeIssue);
  document.getElementById("btn-apply-panel")?.addEventListener("click", handleApplyPanelChanges);
  document.getElementById("btn-reroll-panel")?.addEventListener("click", handleRerollPanel);
  document.getElementById("btn-save-bubble")?.addEventListener("click", handleSaveBubbleEdits);
  document.getElementById("btn-delete-bubble")?.addEventListener("click", handleDeleteBubble);
  document.getElementById("btn-add-page")?.addEventListener("click", handleAddPage);

  document.getElementById("insp-halftone")?.addEventListener("input", (e) => {
    document.getElementById("halftone-val-label").textContent = `${e.target.value}%`;
  });

  document.querySelectorAll("[data-add-bubble]").forEach((btn) => {
    btn.addEventListener("click", () => handleAddBubble(btn.getAttribute("data-add-bubble")));
  });

  // Audio toggle
  const audioBtn = document.getElementById("btn-sfx-audio");
  audioBtn?.addEventListener("click", () => {
    state.sfxAudioEnabled = !state.sfxAudioEnabled;
    audioBtn.textContent = state.sfxAudioEnabled ? "🔊" : "🔇";
    audioBtn.classList.toggle("active-audio", state.sfxAudioEnabled);
  });

  // Export buttons
  document.getElementById("btn-export-png")?.addEventListener("click", () => {
    if (!state.currentIssue) return;
    window.open(
      `/api/issues/${state.currentIssue.id}/pages/${state.activePageNumber}/composite.png`,
      "_blank"
    );
  });

  document.getElementById("btn-export-html")?.addEventListener("click", () => {
    if (!state.currentIssue) return;
    window.open(`/api/issues/${state.currentIssue.id}/export.html`, "_blank");
  });

  // Settings Modal
  const settingsModal = document.getElementById("settings-modal");
  document.getElementById("btn-open-settings")?.addEventListener("click", () => {
    settingsModal?.classList.remove("hidden");
  });
  document.getElementById("btn-close-settings")?.addEventListener("click", () => {
    settingsModal?.classList.add("hidden");
  });
  document.getElementById("btn-save-settings")?.addEventListener("click", async () => {
    const payload = {
      provider: document.getElementById("set-provider").value,
      ollama_url: document.getElementById("set-ollama-url").value.trim(),
      ollama_model: document.getElementById("set-ollama-model").value.trim(),
      gemini_api_key: document.getElementById("set-gemini-key").value.trim(),
      openai_api_key: document.getElementById("set-openai-key").value.trim(),
      sfx_audio_enabled: state.sfxAudioEnabled,
    };
    const res = await apiFetch("/api/settings", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    updateEngineBadge(res);
    settingsModal?.classList.add("hidden");
    showToast(`Saved AI engine settings (${res.effective_provider})`);
  });
}

function updateEngineBadge(settingsResp) {
  const pill = document.getElementById("engine-status-pill");
  if (!pill) return;
  const prov = (settingsResp.effective_provider || "local").toUpperCase();
  const mod = settingsResp.effective_model || "panelforge-ghibli-v2";
  pill.textContent = `⚡ ${prov}: ${mod}`;
}

async function initStudio() {
  wireEvents();
  const [cat, setRes, issuesRes] = await Promise.all([
    apiFetch("/api/catalog"),
    apiFetch("/api/settings"),
    apiFetch("/api/issues"),
  ]);
  state.catalog = cat;
  state.settings = setRes.settings;
  state.issuesList = issuesRes.issues || [];

  populateCatalogControls();
  updateEngineBadge(setRes);

  if (state.issuesList.length > 0) {
    await loadIssueById(state.issuesList[0].id);
  }
}

window.addEventListener("DOMContentLoaded", initStudio);
