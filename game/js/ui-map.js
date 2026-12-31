// ============================================================================
// 《城市之王 · King of the City》 v2.0 — Neon Night 18-District Hong Kong Atlas
// Real GeoJSON 18 HK Districts + Northern Shenzhen Border + 4 Border Ports +
// 6 Glowing Arterial Corridors + 54 Adaptive Pins + Live Countdown Bubbles
// ============================================================================

import {
  DB,
  STATE,
  getDistrictOwnedCount,
  isDistrictUnlocked,
  getManagerById
} from "./state.js";
import { L, T, formatHKD, esc } from "./game-i18n.js";

const SVG_NS = "http://www.w3.org/2000/svg";
const MAP_W = 1100;
const MAP_H = 760;

// Act-tiered Neon Night palette (Act 1 Emerald -> Act 2 Cyan -> Act 3 Violet -> Act 4 Crimson)
const ACT_THEMES = {
  1: { fill: "#142B34", hover: "#1B3B45", stroke: "#10B981", pin: "#34D399", pinRing: "#064E3B" },
  2: { fill: "#14263B", hover: "#1B3552", stroke: "#38BDF8", pin: "#38BDF8", pinRing: "#0C4A6E" },
  3: { fill: "#1F1D3A", hover: "#2B2752", stroke: "#A855F7", pin: "#C084FC", pinRing: "#3B0764" },
  4: { fill: "#2E1729", hover: "#412039", stroke: "#F43F5E", pin: "#FB7185", pinRing: "#881337" }
};

const RARITY_RING_COLORS = {
  R: "#38BDF8",
  SR: "#C084FC",
  SSR: "#FACC15",
  MYTHIC: "#22D3EE"
};

const BUBBLE_COLORS = {
  opportunity: { bg: "#1E1B4B", stroke: "#FACC15", ring: "#FDE047" },
  boom: { bg: "#431407", stroke: "#FB923C", ring: "#FDBA74" },
  crisis: { bg: "#4C0519", stroke: "#F43F5E", ring: "#FDA4AF" }
};

// Calibrated 1x overview radial offsets & leader lines + zoomed plot-aware offsets
// Zero edits to locked hk18_geography.json; prevents label & plot pin overlaps at ALL zoom levels
const OVERVIEW_LABEL_CONFIG = {
  d06_tsuen_wan: { dx: -44, dy: -22, zdx: -24, zdy: -15, leader: true, short: { sc: "荃湾", tc: "荃灣", en: "Tsuen Wan" } },
  d05_kwai_tsing: { dx: -82, dy: 0, zdx: -12, zdy: -21, leader: true, short: { sc: "葵青", tc: "葵青", en: "Kwai Tsing" } },
  d07_sha_tin: { dx: 36, dy: -36, zdx: 4, zdy: -9, leader: true, short: { sc: "沙田", tc: "沙田", en: "Sha Tin" } },
  d01_sham_shui_po: { dx: -108, dy: 22, zdx: -12, zdy: -18, leader: true, short: { sc: "深水埗", tc: "深水埗", en: "SSP" } },
  d12_yau_tsim_mong: { dx: -94, dy: 28, zdx: -27, zdy: 6, leader: true, short: { sc: "油尖旺", tc: "油尖旺", en: "YTM" } },
  d02_wong_tai_sin: { dx: 84, dy: -26, zdx: 2, zdy: -21, leader: true, short: { sc: "黄大仙", tc: "黃大仙", en: "WTS" } },
  d11_kowloon_city: { dx: 102, dy: -14, zdx: 10, zdy: 16, leader: true, short: { sc: "九龙城", tc: "九龍城", en: "Kln City" } },
  d03_kwun_tong: { dx: 88, dy: 26, zdx: 31, zdy: -3, leader: true, short: { sc: "观塘", tc: "觀塘", en: "Kwun Tong" } },
  d18_central_western: { dx: -94, dy: 40, zdx: -14, zdy: 17, leader: true, short: { sc: "中西区", tc: "中西區", en: "Central" } },
  d17_wan_chai: { dx: -36, dy: 78, zdx: 2, zdy: 17, leader: true, short: { sc: "湾仔", tc: "灣仔", en: "Wan Chai" } },
  d13_eastern: { dx: 92, dy: 0, zdx: -4, zdy: -10, leader: true, short: { sc: "东区", tc: "東區", en: "Eastern" } },
  d16_southern: { dx: 64, dy: 52, zdx: 4, zdy: -3, leader: true, short: { sc: "南区", tc: "南區", en: "Southern" } },
  d10_north: { dx: 0, dy: 4, zdx: 0, zdy: 2, leader: false, short: { sc: "北区", tc: "北區", en: "North" } }
};

const camera = {
  x: 0,
  y: 0,
  w: MAP_W,
  h: MAP_H,
  targetX: 0,
  targetY: 0,
  targetW: MAP_W,
  targetH: MAP_H,
  animFrame: null,
  isDragging: false,
  dragMoved: false,
  startClientX: 0,
  startClientY: 0,
  startCamX: 0,
  startCamY: 0
};

let svgRoot = null;
let stageContainer = null;
let tooltipEl = null;
let gDistricts = null;
let gArteries = null;
let gPorts = null;
let gLabels = null;
let gPlots = null;
let gBubbles = null;
let gPopups = null;
let gAtmosphere = null;
let onSelectPlotCallback = null;
let onSelectDistrictCallback = null;
let onClickBubbleCallback = null;
let touchPanEnabled = false;

export function setTouchPanMode(enabled) {
  touchPanEnabled = Boolean(enabled);
  const wrap = stageContainer?.closest(".map-canvas-wrap");
  if (wrap) {
    wrap.classList.toggle("is-touch-pan", touchPanEnabled);
  }
  return touchPanEnabled;
}

export function isTouchPanMode() {
  return touchPanEnabled;
}

function elSvg(tag, attrs = {}, text = null) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v !== undefined && v !== null) {
      node.setAttribute(k, String(v));
    }
  }
  if (text !== null) node.textContent = text;
  return node;
}

export function initHongKongMap({
  containerEl,
  tooltipElement,
  onSelectPlot,
  onSelectDistrict,
  onClickBubble
}) {
  stageContainer = containerEl;
  tooltipEl = tooltipElement;
  onSelectPlotCallback = onSelectPlot;
  onSelectDistrictCallback = onSelectDistrict;
  onClickBubbleCallback = onClickBubble;

  stageContainer.innerHTML = "";
  svgRoot = elSvg("svg", {
    class: "hk-map-svg",
    viewBox: `0 0 ${MAP_W} ${MAP_H}`,
    preserveAspectRatio: "xMidYMid meet",
    role: "img",
    "aria-label": "Hong Kong 18-District Neon Night Business Map"
  });

  svgRoot.innerHTML = buildStaticBaseMarkup();
  gDistricts = svgRoot.querySelector("#hk-layer-districts");
  gArteries = svgRoot.querySelector("#hk-layer-arteries");
  gPorts = svgRoot.querySelector("#hk-layer-ports");
  gLabels = svgRoot.querySelector("#hk-layer-labels");
  gPlots = svgRoot.querySelector("#hk-layer-plots");
  gBubbles = svgRoot.querySelector("#hk-layer-bubbles");
  gPopups = svgRoot.querySelector("#hk-layer-popups");
  gAtmosphere = svgRoot.querySelector("#hk-layer-atmosphere");

  renderStaticShenzhenAndArteries();
  stageContainer.appendChild(svgRoot);
  bindCameraInteractions();
  renderMapState();
}

function buildStaticBaseMarkup() {
  return `
    <defs>
      <radialGradient id="neonSeaGrad" cx="52%" cy="56%" r="68%">
        <stop offset="0%" stop-color="#0E2238" />
        <stop offset="52%" stop-color="#081524" />
        <stop offset="100%" stop-color="#040B14" />
      </radialGradient>

      <linearGradient id="szBackdropGrad" x1="0%" y1="0%" x2="0%" y2="100%">
        <stop offset="0%" stop-color="#0B1320" />
        <stop offset="100%" stop-color="#131E30" />
      </linearGradient>

      <filter id="neonGoldGlow" x="-30%" y="-30%" width="160%" height="160%">
        <feDropShadow dx="0" dy="0" stdDeviation="4.5" flood-color="#FACC15" flood-opacity="0.82" />
      </filter>

      <filter id="neonCyanGlow" x="-40%" y="-40%" width="180%" height="180%">
        <feDropShadow dx="0" dy="0" stdDeviation="3.2" flood-color="#38BDF8" flood-opacity="0.78" />
      </filter>

      <filter id="pinShadow" x="-40%" y="-40%" width="180%" height="180%">
        <feDropShadow dx="0" dy="2.5" stdDeviation="2.5" flood-color="#020617" flood-opacity="0.72" />
      </filter>

      <pattern id="nauticalGrid" width="44" height="44" patternUnits="userSpaceOnUse">
        <path d="M 44 0 L 0 0 0 44" fill="none" stroke="#38BDF8" stroke-width="0.55" stroke-opacity="0.09" />
      </pattern>

      <pattern id="seaRipples" width="100" height="48" patternUnits="userSpaceOnUse">
        <path d="M 10 24 Q 26 19 42 24 T 74 24" fill="none" stroke="#38BDF8" stroke-width="0.85" stroke-opacity="0.11" stroke-linecap="round" />
      </pattern>
    </defs>

    <!-- 1. Deep Midnight Harbour Ocean -->
    <rect x="0" y="0" width="${MAP_W}" height="${MAP_H}" fill="url(#neonSeaGrad)" />
    <rect x="0" y="0" width="${MAP_W}" height="${MAP_H}" fill="url(#nauticalGrid)" pointer-events="none" />
    <rect class="sea-wave-drift" x="-100" y="0" width="${MAP_W + 200}" height="${MAP_H}" fill="url(#seaRipples)" pointer-events="none" />

    <!-- 2. Northern Shenzhen Backdrop (Real GeoJSON) -->
    <g id="hk-layer-shenzhen" pointer-events="none"></g>

    <!-- 3. 2.5D Coast Extrusion Shadow beneath 18 HK Districts -->
    <g id="hk-layer-extrusion" transform="translate(0, 4.5)" pointer-events="none"></g>

    <!-- 4. Interactive 18 Real HK District Polygons -->
    <g id="hk-layer-districts"></g>

    <!-- 5. 6 Glowing Arterial Trunk Corridors + Animated Traffic Pulses -->
    <g id="hk-layer-arteries" pointer-events="none"></g>

    <!-- 6. 4 Glowing Shenzhen-HK Border Port Beacons -->
    <g id="hk-layer-ports"></g>

    <!-- 7. Harbour Ambience (Watermark, Star Ferry, Compass) -->
    <g pointer-events="none">
      <text id="harbour-watermark-text" x="360" y="696" fill="#7DD3FC" fill-opacity="0.38" font-size="9.5" font-weight="800" letter-spacing="3.2">VICTORIA HARBOUR</text>

      <!-- Tiny Neon-Lit Star Ferry gliding across Victoria Harbour -->
      <g class="harbour-ferry-1">
        <ellipse cx="595" cy="542" rx="10" ry="3.5" fill="rgba(56,189,248,0.22)" />
        <polygon points="588,542 602,542 600,545 590,545" fill="#10B981" />
        <rect x="591" y="538.5" width="8.5" height="3.5" rx="1" fill="#F8FAFC" />
        <circle cx="595" cy="537" r="1.4" fill="#FACC15" />
      </g>

      <!-- Compass Rose -->
      <g transform="translate(1050, 56)" opacity="0.65">
        <circle cx="0" cy="0" r="20" fill="rgba(7,17,29,0.72)" stroke="#38BDF8" stroke-width="1" stroke-opacity="0.6" />
        <polygon points="0,-14 3.5,-2 0,-5 -3.5,-2" fill="#FACC15" />
        <polygon points="0,14 3.5,2 0,5 -3.5,2" fill="#38BDF8" />
        <text x="0" y="-23" text-anchor="middle" fill="#7DD3FC" font-size="8.5" font-weight="800" letter-spacing="1.2">HK · N</text>
      </g>
    </g>

    <!-- 8. District Labels Layer -->
    <g id="hk-layer-labels" pointer-events="none"></g>

    <!-- 9. 54 Interactive Street Plot Pins -->
    <g id="hk-layer-plots"></g>

    <!-- 10. Non-Blocking Live Countdown Event Bubbles -->
    <g id="hk-layer-bubbles"></g>

    <!-- 11. Floating Daily Profit Popups -->
    <g id="hk-layer-popups" pointer-events="none"></g>

    <!-- 12. Dynamic Weather / Market Atmosphere Overlay -->
    <g id="hk-layer-atmosphere" pointer-events="none"></g>
  `;
}

function renderStaticShenzhenAndArteries() {
  const gSz = svgRoot.querySelector("#hk-layer-shenzhen");
  const gExt = svgRoot.querySelector("#hk-layer-extrusion");

  // Render Shenzhen Northern Backdrop Polygons
  gSz.innerHTML = "";
  for (const sz of DB.shenzhenBackdrop || []) {
    gSz.appendChild(
      elSvg("path", {
        d: sz.svgPath,
        fill: "url(#szBackdropGrad)",
        stroke: "#1E3048",
        "stroke-width": 1.1,
        "stroke-linejoin": "round",
        opacity: 0.92
      })
    );
  }
  // Shenzhen territory banner watermark
  gSz.appendChild(
    elSvg(
      "text",
      {
        id: "sz-banner-text",
        x: 420,
        y: 36,
        fill: "#64748B",
        "fill-opacity": 0.72,
        "font-size": 11.5,
        "font-weight": 800,
        "letter-spacing": 3.5,
        "text-anchor": "middle"
      },
      "深圳 SHENZHEN"
    )
  );

  // Render 2.5D Coast Extrusion Shadow for all 18 HK districts
  gExt.innerHTML = "";
  for (const d of DB.districts) {
    const geo = DB.geoDistrictsById.get(d.id);
    if (!geo?.svgPath) continue;
    gExt.appendChild(
      elSvg("path", {
        d: geo.svgPath,
        fill: "#02060D",
        stroke: "#02060D",
        "stroke-width": 2.4,
        "stroke-linejoin": "round",
        opacity: 0.85
      })
    );
  }

  // Render 6 Glowing Arterial Trunk Corridors + Sparse Animated Light Pulses
  gArteries.innerHTML = "";
  const pulseDurations = ["7.5s", "9.2s", "6.4s", "8.8s", "10.5s", "8.0s"];
  (DB.arteries || []).forEach((art, idx) => {
    // Wide subtle neon bloom
    gArteries.appendChild(
      elSvg("path", {
        d: art.svgPath,
        fill: "none",
        stroke: art.color || "#38BDF8",
        "stroke-width": 4.4,
        "stroke-linecap": "round",
        "stroke-linejoin": "round",
        opacity: 0.16
      })
    );
    // Sharp illuminated trunk line
    gArteries.appendChild(
      elSvg("path", {
        d: art.svgPath,
        fill: "none",
        stroke: art.color || "#38BDF8",
        "stroke-width": 1.45,
        "stroke-linecap": "round",
        "stroke-linejoin": "round",
        "stroke-dasharray": "6 5",
        opacity: 0.68
      })
    );
    // Animated flowing data/traffic photon dot
    const dot = elSvg("circle", {
      r: 2.6,
      fill: "#FFFFFF",
      stroke: art.color || "#38BDF8",
      "stroke-width": 1.2,
      opacity: 0.92
    });
    const motion = elSvg("animateMotion", {
      dur: pulseDurations[idx % pulseDurations.length],
      repeatCount: "indefinite",
      path: art.svgPath
    });
    dot.appendChild(motion);
    gArteries.appendChild(dot);
  });
}

export function renderMapState() {
  if (!svgRoot || !STATE) return;

  const szText = svgRoot.querySelector("#sz-banner-text");
  if (szText) {
    szText.textContent = T("shenzhenLabel");
  }
  const harbourText = svgRoot.querySelector("#harbour-watermark-text");
  if (harbourText) {
    harbourText.textContent = T("harbourWatermark");
  }

  renderDistrictPolygons();
  renderBorderPorts();
  renderDistrictLabels();
  renderPlotPins();
  renderMapBubbles();
  renderAtmosphereOverlay();
}

function renderDistrictPolygons() {
  gDistricts.innerHTML = "";
  const selectedPlot = DB.plotsById.get(STATE.selectedPlotId);
  const selectedDistId = selectedPlot?.districtId || STATE.selectedDistrictId;

  for (const d of DB.districts) {
    const geo = DB.geoDistrictsById.get(d.id);
    if (!geo?.svgPath) continue;

    const unlocked = isDistrictUnlocked(d.id, STATE);
    const isMono = Boolean(STATE.monopolies?.[d.id]);
    const isFocused = STATE.selectedDistrictId === d.id || selectedDistId === d.id;
    const theme = ACT_THEMES[d.unlockTier || 1] || ACT_THEMES[1];

    const fill = !unlocked
      ? "#0E1623"
      : isMono
      ? "rgba(250, 204, 21, 0.22)"
      : isFocused
      ? theme.hover
      : theme.fill;

    const stroke = !unlocked
      ? "#243449"
      : isMono
      ? "#FACC15"
      : isFocused
      ? "#F8FAFC"
      : theme.stroke;

    const strokeWidth = !unlocked ? 1.0 : isMono ? 2.2 : isFocused ? 2.0 : 1.25;
    const strokeOpacity = !unlocked ? 0.55 : isMono ? 0.95 : isFocused ? 0.95 : 0.65;

    const path = elSvg("path", {
      d: geo.svgPath,
      fill,
      stroke,
      "stroke-width": strokeWidth,
      "stroke-opacity": strokeOpacity,
      "stroke-linejoin": "round",
      class: `hk-district-poly ${unlocked ? "is-unlocked" : "is-locked"} ${isMono ? "is-monopoly" : ""}`,
      "data-district-id": d.id,
      filter: isMono ? "url(#neonGoldGlow)" : undefined
    });

    path.addEventListener("mouseenter", (e) => showDistrictTooltip(e, d, unlocked, isMono));
    path.addEventListener("mousemove", moveTooltip);
    path.addEventListener("mouseleave", hideTooltip);
    path.addEventListener("click", () => {
      if (camera.dragMoved) return;
      if (typeof onSelectDistrictCallback === "function") {
        onSelectDistrictCallback(d.id);
      } else {
        focusDistrictCamera(d.id);
      }
    });

    gDistricts.appendChild(path);
  }
}

function renderBorderPorts() {
  gPorts.innerHTML = "";
  const isBorderWave =
    STATE.currentEnvId === "southbound_mega_wave" || STATE.currentEnvId === "northbound_weekend";

  for (const port of DB.borderPorts || []) {
    const g = elSvg("g", {
      class: "border-port-node",
      transform: `translate(${port.x}, ${port.y})`
    });

    // Pulsing radar ring
    g.appendChild(
      elSvg("circle", {
        r: isBorderWave ? 11 : 7.5,
        fill: "none",
        stroke: isBorderWave ? "#FACC15" : "#22D3EE",
        "stroke-width": isBorderWave ? 1.8 : 1.1,
        class: "port-pulse-ring",
        opacity: isBorderWave ? 0.85 : 0.45
      })
    );

    // Diamond port icon
    g.appendChild(
      elSvg("polygon", {
        points: "0,-5.5 5.5,0 0,5.5 -5.5,0",
        fill: isBorderWave ? "#FACC15" : "#22D3EE",
        stroke: "#040B14",
        "stroke-width": 1.2,
        filter: "url(#neonCyanGlow)"
      })
    );

    // Port label above beacon
    g.appendChild(
      elSvg(
        "text",
        {
          x: 0,
          y: -9,
          "text-anchor": "middle",
          fill: isBorderWave ? "#FEF08A" : "#A5F3FC",
          "font-size": 8.2,
          "font-weight": 800,
          "paint-order": "stroke",
          stroke: "#040B14",
          "stroke-width": 2.4
        },
        L(port.name)
      )
    );

    g.addEventListener("mouseenter", (e) => {
      if (!tooltipEl) return;
      tooltipEl.innerHTML = `
        <div class="tt-title">🛃 ${esc(L(port.name))}</div>
        <div class="tt-sub">${esc(T("borderPortTag"))}</div>
      `;
      tooltipEl.classList.add("visible");
      moveTooltip(e);
    });
    g.addEventListener("mousemove", moveTooltip);
    g.addEventListener("mouseleave", hideTooltip);
    g.addEventListener("click", () => {
      if (camera.dragMoved) return;
      if (port.targetDistrictId && typeof onSelectDistrictCallback === "function") {
        onSelectDistrictCallback(port.targetDistrictId);
      }
    });

    gPorts.appendChild(g);
  }
}

function estimateLabelWidth(str, fontSize) {
  let units = 0;
  for (const ch of String(str || "")) {
    const cp = ch.codePointAt(0) || 0;
    if (cp > 0x2e7f) units += 1.04;
    else if (ch === " ") units += 0.36;
    else units += 0.62;
  }
  return Math.max(fontSize * 2.6, units * fontSize);
}

function renderDistrictLabels() {
  gLabels.innerHTML = "";
  const isZoomedIn = camera.w < 680;

  for (const d of DB.districts) {
    const geo = DB.geoDistrictsById.get(d.id);
    if (!geo?.labelCenter) continue;

    const unlocked = isDistrictUnlocked(d.id, STATE);
    const owned = getDistrictOwnedCount(d.id, STATE);
    const isMono = Boolean(STATE.monopolies?.[d.id]);
    const cfg = OVERVIEW_LABEL_CONFIG[d.id] || null;
    const dx = isZoomedIn ? (cfg?.zdx || 0) : (cfg?.dx || 0);
    const dy = isZoomedIn ? (cfg?.zdy || 0) : (cfg?.dy || 0);
    const ax = geo.labelCenter.x;
    const ay = geo.labelCenter.y;
    const cx = ax + dx;
    const cy = ay + dy;

    // Always use concise district names on the SVG canvas so urban labels stay crisp & collision-free when zoomed
    const baseName = cfg?.short ? L(cfg.short) : L(d.name);
    const labelStr = !unlocked
      ? `🔒 ${baseName}`
      : isMono
      ? `👑 ${baseName}`
      : owned > 0
      ? `${baseName} ${owned}/${d.plotCount}`
      : baseName;

    const textColor = !unlocked ? "#B4C2D4" : isMono ? "#E5B85C" : "#F8FAFC";
    const fontSize = isZoomedIn ? 7.6 : 8.8;
    const pillW = estimateLabelWidth(labelStr, fontSize) + 9;
    const pillH = fontSize + 5.2;

    if (!isZoomedIn && cfg?.leader) {
      gLabels.appendChild(
        elSvg("line", {
          x1: ax.toFixed(1),
          y1: ay.toFixed(1),
          x2: (cx - Math.sign(dx) * Math.min(18, pillW * 0.42)).toFixed(1),
          y2: (cy - Math.sign(dy) * 4).toFixed(1),
          stroke: !unlocked ? "#475569" : isMono ? "#E5B85C" : "#64748B",
          "stroke-width": 0.9,
          "stroke-opacity": !unlocked ? 0.48 : 0.72,
          "stroke-dasharray": "2 2"
        })
      );
      gLabels.appendChild(
        elSvg("circle", {
          cx: ax.toFixed(1),
          cy: ay.toFixed(1),
          r: 1.8,
          fill: !unlocked ? "#64748B" : "#CBD5E1",
          opacity: 0.75
        })
      );
    }

    gLabels.appendChild(
      elSvg("rect", {
        x: (cx - pillW / 2).toFixed(1),
        y: (cy - pillH / 2).toFixed(1),
        width: pillW.toFixed(1),
        height: pillH.toFixed(1),
        rx: 3.2,
        fill: !unlocked ? "rgba(8, 13, 22, 0.74)" : "rgba(7, 13, 24, 0.86)",
        stroke: isMono ? "rgba(229, 184, 92, 0.55)" : !unlocked ? "rgba(100, 116, 139, 0.28)" : "rgba(148, 163, 184, 0.3)",
        "stroke-width": 0.65
      })
    );

    gLabels.appendChild(
      elSvg(
        "text",
        {
          x: cx.toFixed(1),
          y: (cy + 0.4).toFixed(1),
          "text-anchor": "middle",
          "dominant-baseline": "middle",
          fill: textColor,
          "font-size": fontSize,
          "font-weight": 800,
          "paint-order": "stroke",
          stroke: "#070B12",
          "stroke-width": 2.2,
          "stroke-linejoin": "round",
          opacity: !unlocked ? 0.84 : 0.98
        },
        labelStr
      )
    );
  }
}

function renderPlotPins() {
  gPlots.innerHTML = "";
  const zoomScale = Math.max(0.56, Math.min(1.0, camera.w / MAP_W));

  for (const plot of DB.plots) {
    const district = DB.districtsById.get(plot.districtId);
    const unlocked = isDistrictUnlocked(plot.districtId, STATE);
    const store = STATE.stores[plot.id];
    const isSelected = STATE.selectedPlotId === plot.id;
    const theme = ACT_THEMES[district?.unlockTier || 1] || ACT_THEMES[1];

    const g = elSvg("g", {
      class: `plot-pin-group ${isSelected ? "is-selected" : ""} ${store ? "is-owned" : "is-empty"} ${
        unlocked ? "" : "is-locked-plot"
      }`,
      "data-plot-id": plot.id,
      transform: `translate(${plot.x}, ${plot.y}) scale(${zoomScale})`
    });

    if (isSelected) {
      g.appendChild(
        elSvg("circle", {
          r: store ? 16 : 11,
          fill: "none",
          stroke: "#FACC15",
          "stroke-width": 2.2,
          class: "pin-pulse-ring"
        })
      );
    }

    if (store) {
      const shopType = DB.shopTypesById.get(store.shopTypeId);
      const mgr = getManagerById(store.managerId, STATE);
      const isLowStock = shopType && shopType.maxStockDays > 0 && store.stockDays <= 1;
      const ringColor = mgr ? RARITY_RING_COLORS[mgr.rarity] || "#38BDF8" : "#F8FAFC";

      g.appendChild(
        elSvg("rect", {
          x: -10.5,
          y: -10.5,
          width: 21,
          height: 21,
          rx: 6.5,
          fill: store.isViralToday ? "#451A03" : "#0F172A",
          stroke: store.isViralToday ? "#FACC15" : ringColor,
          "stroke-width": store.isViralToday ? 2.4 : 2.0,
          filter: "url(#pinShadow)"
        })
      );

      g.appendChild(
        elSvg(
          "text",
          {
            x: 0,
            y: 1.2,
            "text-anchor": "middle",
            "dominant-baseline": "middle",
            "font-size": 12
          },
          shopType?.icon || "🏪"
        )
      );

      // Level pips on bottom edge
      for (let lv = 0; lv < store.level; lv++) {
        g.appendChild(
          elSvg("circle", {
            cx: -4.2 + lv * 4.2,
            cy: 10.5,
            r: 2.1,
            fill: "#FACC15",
            stroke: "#040B14",
            "stroke-width": 0.8
          })
        );
      }

      if (isLowStock) {
        g.appendChild(
          elSvg("circle", {
            cx: 9.5,
            cy: -9.5,
            r: 5.5,
            fill: "#E11D48",
            stroke: "#FFFFFF",
            "stroke-width": 1.1
          })
        );
        g.appendChild(
          elSvg(
            "text",
            {
              x: 9.5,
              y: -9.1,
              "text-anchor": "middle",
              "dominant-baseline": "middle",
              fill: "#FFFFFF",
              "font-size": 7.5,
              "font-weight": 900
            },
            "!"
          )
        );
      }
    } else if (!unlocked) {
      // Locked Act plot: subtle dark node
      g.appendChild(
        elSvg("circle", {
          r: 3.6,
          fill: "#1E293B",
          stroke: "#475569",
          "stroke-width": 1.0,
          opacity: 0.65
        })
      );
    } else {
      // Unlocked available vacant plot: sleek glowing neon beacon
      g.appendChild(
        elSvg("circle", {
          r: isSelected ? 7.8 : 6.0,
          fill: theme.pinRing,
          stroke: isSelected ? "#FACC15" : theme.pin,
          "stroke-width": isSelected ? 2.2 : 1.7,
          filter: "url(#pinShadow)"
        })
      );
      g.appendChild(
        elSvg("circle", {
          r: 2.3,
          fill: isSelected ? "#FEF08A" : "#FFFFFF"
        })
      );

      if (plot.specialTag) {
        const tagIcon =
          plot.specialTag === "hkust"
            ? "🎓"
            : plot.specialTag === "sai_kung_pier"
            ? "🛸"
            : plot.specialTag === "border_port"
            ? "🛃"
            : plot.specialTag === "central_cbd"
            ? "🏦"
            : "📸";
        g.appendChild(
          elSvg(
            "text",
            {
              x: 7.5,
              y: -6.5,
              "font-size": 8.5
            },
            tagIcon
          )
        );
      }
    }

    g.addEventListener("mouseenter", (e) => showPlotTooltip(e, plot, district, store, unlocked));
    g.addEventListener("mousemove", moveTooltip);
    g.addEventListener("mouseleave", hideTooltip);
    g.addEventListener("click", (e) => {
      e.stopPropagation();
      if (camera.dragMoved) return;
      if (typeof onSelectPlotCallback === "function") {
        onSelectPlotCallback(plot.id);
      }
    });

    gPlots.appendChild(g);
  }
}

function renderMapBubbles() {
  gBubbles.innerHTML = "";
  const bubbles = STATE.activeBubbles || [];
  if (bubbles.length === 0) return;

  const zoomScale = Math.max(0.62, Math.min(1.0, camera.w / MAP_W));
  const radius = 14;
  const circumference = 2 * Math.PI * radius;

  for (const b of bubbles) {
    const plot = DB.plotsById.get(b.plotId);
    const ev = DB.eventsById.get(b.eventId);
    if (!plot || !ev) continue;

    const palette = BUBBLE_COLORS[b.bubbleType] || BUBBLE_COLORS.opportunity;
    const ratio = Math.max(0.05, Math.min(1, (b.daysLeft || 1) / Math.max(1, b.maxDays || 12)));
    const dashOffset = circumference * (1 - ratio);

    const g = elSvg("g", {
      class: `map-event-bubble bubble-${b.bubbleType}`,
      "data-bubble-uid": b.uid,
      transform: `translate(${plot.x}, ${plot.y - 24 * zoomScale}) scale(${zoomScale})`
    });

    const bob = elSvg("g", { class: "bubble-bob-inner" });

    // Speech pointer tail
    bob.appendChild(
      elSvg("polygon", {
        points: "-4,12 4,12 0,18",
        fill: palette.stroke
      })
    );

    // Dark badge backing
    bob.appendChild(
      elSvg("circle", {
        r: radius,
        fill: palette.bg,
        stroke: "rgba(255,255,255,0.18)",
        "stroke-width": 2.4,
        filter: "url(#pinShadow)"
      })
    );

    // Countdown progress arc ring
    bob.appendChild(
      elSvg("circle", {
        r: radius,
        fill: "none",
        stroke: palette.ring,
        "stroke-width": 2.8,
        "stroke-dasharray": circumference.toFixed(1),
        "stroke-dashoffset": dashOffset.toFixed(1),
        "stroke-linecap": "round",
        transform: "rotate(-90)"
      })
    );

    // Bubble emoji icon
    bob.appendChild(
      elSvg(
        "text",
        {
          x: 0,
          y: 1.5,
          "text-anchor": "middle",
          "dominant-baseline": "middle",
          "font-size": 13.5
        },
        b.bubbleIcon || ev.bubbleIcon || "✨"
      )
    );

    // Days left micro pill
    bob.appendChild(
      elSvg("rect", {
        x: 6,
        y: -17,
        width: 17,
        height: 11,
        rx: 5.5,
        fill: palette.stroke
      })
    );
    bob.appendChild(
      elSvg(
        "text",
        {
          x: 14.5,
          y: -11,
          "text-anchor": "middle",
          "dominant-baseline": "middle",
          fill: "#040B14",
          "font-size": 7.5,
          "font-weight": 900
        },
        `${b.daysLeft}d`
      )
    );

    g.appendChild(bob);

    g.addEventListener("mouseenter", (e) => {
      if (!tooltipEl) return;
      tooltipEl.innerHTML = `
        <div class="tt-title">${esc(b.bubbleIcon)} ${esc(L(ev.title))}</div>
        <div class="tt-sub">${esc(L(plot.name))} · ${esc(T("bubbleDaysLeft", { days: b.daysLeft }))}</div>
      `;
      tooltipEl.classList.add("visible");
      moveTooltip(e);
    });
    g.addEventListener("mousemove", moveTooltip);
    g.addEventListener("mouseleave", hideTooltip);
    g.addEventListener("click", (e) => {
      e.stopPropagation();
      if (camera.dragMoved) return;
      if (typeof onClickBubbleCallback === "function") {
        onClickBubbleCallback(b.uid);
      }
    });

    gBubbles.appendChild(g);
  }
}

function renderAtmosphereOverlay() {
  gAtmosphere.innerHTML = "";
  const envId = STATE.currentEnvId;

  if (envId === "typhoon_8") {
    gAtmosphere.appendChild(
      elSvg("rect", {
        x: 0,
        y: 0,
        width: MAP_W,
        height: MAP_H,
        fill: "rgba(15, 23, 42, 0.32)"
      })
    );
    for (let i = 0; i < 24; i++) {
      const rx = 30 + ((i * 49) % 1040);
      const ry = (i * 63) % 660;
      gAtmosphere.appendChild(
        elSvg("line", {
          x1: rx,
          y1: ry,
          x2: rx - 22,
          y2: ry + 48,
          stroke: "#7DD3FC",
          "stroke-width": 1.3,
          "stroke-opacity": 0.34,
          class: "typhoon-rain-streak"
        })
      );
    }
  } else if (envId === "concert_night") {
    gAtmosphere.appendChild(
      elSvg("polygon", {
        points: "565,495 495,310 580,310",
        fill: "rgba(244, 63, 94, 0.14)"
      })
    );
    gAtmosphere.appendChild(
      elSvg("polygon", {
        points: "615,495 605,305 695,305",
        fill: "rgba(168, 85, 247, 0.14)"
      })
    );
  } else if (envId === "golden_week" || envId === "weekend_boom" || envId === "southbound_mega_wave") {
    const colors = ["#FACC15", "#38BDF8", "#34D399", "#F472B6"];
    for (let i = 0; i < 16; i++) {
      gAtmosphere.appendChild(
        elSvg("circle", {
          cx: 95 + ((i * 67) % 910),
          cy: 90 + ((i * 59) % 580),
          r: 2.2 + (i % 2),
          fill: colors[i % colors.length],
          opacity: 0.45,
          class: "map-sparkle-dot"
        })
      );
    }
  } else if (envId === "bull_market_frenzy") {
    gAtmosphere.appendChild(
      elSvg("rect", {
        x: 0,
        y: 0,
        width: MAP_W,
        height: MAP_H,
        fill: "rgba(16, 185, 129, 0.06)"
      })
    );
  } else if (envId === "black_friday_crash") {
    gAtmosphere.appendChild(
      elSvg("rect", {
        x: 0,
        y: 0,
        width: MAP_W,
        height: MAP_H,
        fill: "rgba(225, 29, 72, 0.09)"
      })
    );
  }
}

export function spawnMapProfitPopups(popups = []) {
  if (!gPopups || !popups.length) return;
  const zoomScale = Math.max(0.65, Math.min(1.0, camera.w / MAP_W));

  for (const item of popups.slice(0, 14)) {
    const isPos = item.profit >= 0;
    const prefix = item.isViral ? "🔥 " : item.isStockout ? "📦 " : "";
    const textStr = `${prefix}${isPos ? "+" : ""}${formatHKD(item.profit, true)}`;

    const textNode = elSvg(
      "text",
      {
        x: item.x,
        y: item.y - 16 * zoomScale,
        "text-anchor": "middle",
        fill: item.isViral ? "#FDE047" : isPos ? "#4ADE80" : "#FB7185",
        stroke: "#020617",
        "stroke-width": 2.8,
        "paint-order": "stroke",
        "font-size": (item.isViral ? 12.5 : 10.5) * zoomScale,
        "font-weight": 900,
        class: "floating-profit-text"
      },
      textStr
    );

    gPopups.appendChild(textNode);
    setTimeout(() => {
      if (textNode.parentNode) textNode.parentNode.removeChild(textNode);
    }, 1500);
  }
}

// ============================================================================
// Tooltips & Smooth Camera Controls
// ============================================================================

function showDistrictTooltip(e, district, unlocked, isMono) {
  if (!tooltipEl) return;
  const owned = getDistrictOwnedCount(district.id, STATE);
  const actObj = DB.unlockActsByNum.get(district.unlockTier || 1);

  if (!unlocked) {
    tooltipEl.innerHTML = `
      <div class="tt-title">🔒 ${esc(L(district.name))}</div>
      <div class="tt-sub">${esc(L(actObj?.title))} · ${esc(T("districtLockedTag", { amt: formatHKD(district.unlockNetWorthHkd, true) }))}</div>
    `;
  } else {
    tooltipEl.innerHTML = `
      <div class="tt-title">${isMono ? "👑 " : ""}${esc(L(district.name))} (${esc(owned)}/${esc(district.plotCount)})</div>
      <div class="tt-sub">${esc(L(district.customerProfile))}</div>
      <div class="tt-meta">${esc(T("districtCostTier", { mult: district.capexMult, rev: district.revenueTierMult }))}</div>
    `;
  }
  tooltipEl.classList.add("visible");
  moveTooltip(e);
}

function showPlotTooltip(e, plot, district, store, unlocked) {
  if (!tooltipEl) return;
  const shopType = store ? DB.shopTypesById.get(store.shopTypeId) : null;
  const distName = district ? L(district.name) : "";

  if (!unlocked) {
    tooltipEl.innerHTML = `
      <div class="tt-title">🔒 ${esc(L(plot.name))}</div>
      <div class="tt-sub">${esc(distName)} · ${esc(T("districtLockedTag", { amt: formatHKD(district?.unlockNetWorthHkd || 0, true) }))}</div>
    `;
  } else if (store && shopType) {
    tooltipEl.innerHTML = `
      <div class="tt-title">${esc(shopType.icon)} ${esc(L(plot.name))} · Lv.${esc(store.level)}</div>
      <div class="tt-sub">${esc(distName)} · ${esc(L(shopType.name))}</div>
      <div class="tt-meta">${esc(T("lastProfitLabel"))}: ${esc(formatHKD(store.lastProfit, true))} · ${esc(T("trafficLabel"))} ${esc(plot.trafficMultiplier.toFixed(2))}x</div>
    `;
  } else {
    tooltipEl.innerHTML = `
      <div class="tt-title">${plot.isIndoor ? "🏢" : "🏮"} ${esc(L(plot.name))}</div>
      <div class="tt-sub">${esc(distName)} · ${esc(plot.isIndoor ? T("indoorTag") : T("streetTag"))}</div>
      <div class="tt-meta">${esc(T("dailyRent"))}: ${esc(formatHKD(plot.baseRentDaily))}/d · ${esc(T("trafficLabel"))} ${esc(plot.trafficMultiplier.toFixed(2))}x</div>
    `;
  }

  tooltipEl.classList.add("visible");
  moveTooltip(e);
}

function moveTooltip(e) {
  if (!tooltipEl || !stageContainer) return;
  const rect = stageContainer.getBoundingClientRect();
  let left = e.clientX - rect.left + 14;
  let top = e.clientY - rect.top - 12;
  if (left + 250 > rect.width) left = e.clientX - rect.left - 255;
  if (top + 88 > rect.height) top = rect.height - 94;
  if (top < 6) top = 6;
  if (left < 6) left = 6;
  tooltipEl.style.left = `${left}px`;
  tooltipEl.style.top = `${top}px`;
}

function hideTooltip() {
  if (tooltipEl) tooltipEl.classList.remove("visible");
}

function clampCamera(x, y, w, h) {
  const clampedW = Math.max(220, Math.min(MAP_W, w));
  const clampedH = (clampedW * MAP_H) / MAP_W;
  const maxX = Math.max(0, MAP_W - clampedW);
  const maxY = Math.max(0, MAP_H - clampedH);
  return {
    x: Math.max(0, Math.min(maxX, x)),
    y: Math.max(0, Math.min(maxY, y)),
    w: clampedW,
    h: clampedH
  };
}

function animateCamera() {
  if (!svgRoot) return;
  const prevZoomBucket = camera.w < 680;
  camera.x += (camera.targetX - camera.x) * 0.22;
  camera.y += (camera.targetY - camera.y) * 0.22;
  camera.w += (camera.targetW - camera.w) * 0.22;
  camera.h += (camera.targetH - camera.h) * 0.22;

  svgRoot.setAttribute(
    "viewBox",
    `${camera.x.toFixed(1)} ${camera.y.toFixed(1)} ${camera.w.toFixed(1)} ${camera.h.toFixed(1)}`
  );

  const curZoomBucket = camera.w < 680;
  if (curZoomBucket !== prevZoomBucket) {
    renderDistrictLabels();
  }

  const diff =
    Math.abs(camera.targetX - camera.x) +
    Math.abs(camera.targetY - camera.y) +
    Math.abs(camera.targetW - camera.w);

  if (diff > 0.8) {
    camera.animFrame = requestAnimationFrame(animateCamera);
  } else {
    camera.x = camera.targetX;
    camera.y = camera.targetY;
    camera.w = camera.targetW;
    camera.h = camera.targetH;
    svgRoot.setAttribute(
      "viewBox",
      `${camera.x.toFixed(1)} ${camera.y.toFixed(1)} ${camera.w.toFixed(1)} ${camera.h.toFixed(1)}`
    );
    camera.animFrame = null;
    renderPlotPins();
    renderMapBubbles();
    renderDistrictLabels();
  }
}

function setCameraTarget(x, y, w, h) {
  const c = clampCamera(x, y, w, h);
  camera.targetX = c.x;
  camera.targetY = c.y;
  camera.targetW = c.w;
  camera.targetH = c.h;
  if (!camera.animFrame) {
    camera.animFrame = requestAnimationFrame(animateCamera);
  }
}

export function resetMapCamera() {
  STATE.selectedDistrictId = "all";
  setTouchPanMode(false);
  setCameraTarget(0, 0, MAP_W, MAP_H);
}

export function focusDistrictCamera(districtId) {
  STATE.selectedDistrictId = districtId;
  if (districtId === "all") {
    resetMapCamera();
    return;
  }

  const geo = DB.geoDistrictsById.get(districtId);
  if (geo?.bounds) {
    const b = geo.bounds;
    const spanW = Math.max(150, b.xMax - b.xMin + 120);
    const spanH = Math.max(110, b.yMax - b.yMin + 95);
    const desiredW = Math.min(MAP_W * 0.72, Math.max(290, spanW, (spanH * MAP_W) / MAP_H));
    const desiredH = (desiredW * MAP_H) / MAP_W;
    const cx = (b.xMin + b.xMax) / 2;
    const cy = (b.yMin + b.yMax) / 2;
    setCameraTarget(cx - desiredW / 2, cy - desiredH / 2, desiredW, desiredH);
    return;
  }

  const plots = DB.plotsByDistrict.get(districtId) || [];
  if (plots.length === 0) return;
  const cx = plots.reduce((a, p) => a + p.x, 0) / plots.length;
  const cy = plots.reduce((a, p) => a + p.y, 0) / plots.length;
  const desiredW = 360;
  const desiredH = (desiredW * MAP_H) / MAP_W;
  setCameraTarget(cx - desiredW / 2, cy - desiredH / 2, desiredW, desiredH);
}

export function focusPlotCamera(plotId) {
  const plot = DB.plotsById.get(plotId);
  if (!plot) return;
  const desiredW = 340;
  const desiredH = (desiredW * MAP_H) / MAP_W;
  setCameraTarget(plot.x - desiredW / 2, plot.y - desiredH / 2, desiredW, desiredH);
}

export function zoomMapByFactor(factor) {
  const nextW = camera.targetW * factor;
  const cx = camera.targetX + camera.targetW / 2;
  const cy = camera.targetY + camera.targetH / 2;
  const clamped = clampCamera(0, 0, nextW, (nextW * MAP_H) / MAP_W);
  setCameraTarget(cx - clamped.w / 2, cy - clamped.h / 2, clamped.w, clamped.h);
}

function bindCameraInteractions() {
  if (!svgRoot) return;

  svgRoot.addEventListener(
    "wheel",
    (e) => {
      if (window.innerWidth <= 900 && !touchPanEnabled && !e.ctrlKey) {
        return;
      }
      e.preventDefault();
      const rect = svgRoot.getBoundingClientRect();
      const mx = (e.clientX - rect.left) / rect.width;
      const my = (e.clientY - rect.top) / rect.height;
      const factor = e.deltaY < 0 ? 0.84 : 1.19;
      const next = clampCamera(0, 0, camera.targetW * factor, (camera.targetW * factor * MAP_H) / MAP_W);
      const focusX = camera.targetX + mx * camera.targetW;
      const focusY = camera.targetY + my * camera.targetH;
      setCameraTarget(focusX - mx * next.w, focusY - my * next.h, next.w, next.h);
    },
    { passive: false }
  );

  svgRoot.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    // On touch screens, preserve 1-finger vertical page scrolling unless touch-pan mode is explicitly armed
    if (e.pointerType === "touch" && !touchPanEnabled) {
      camera.isDragging = false;
      camera.dragMoved = false;
      return;
    }
    camera.isDragging = true;
    camera.dragMoved = false;
    camera.startClientX = e.clientX;
    camera.startClientY = e.clientY;
    camera.startCamX = camera.targetX;
    camera.startCamY = camera.targetY;
  });

  // Two-finger pinch-zoom & pan on touch screens (never blocks 1-finger page scroll!)
  let pinchState = null;
  svgRoot.addEventListener(
    "touchstart",
    (e) => {
      if (e.touches.length === 2) {
        const [t1, t2] = [e.touches[0], e.touches[1]];
        const dist = Math.hypot(t2.clientX - t1.clientX, t2.clientY - t1.clientY);
        pinchState = {
          startDist: Math.max(20, dist),
          midX: (t1.clientX + t2.clientX) / 2,
          midY: (t1.clientY + t2.clientY) / 2,
          startW: camera.targetW,
          startX: camera.targetX,
          startY: camera.targetY
        };
      }
    },
    { passive: true }
  );

  svgRoot.addEventListener(
    "touchmove",
    (e) => {
      if (e.touches.length === 2 && pinchState) {
        e.preventDefault();
        const [t1, t2] = [e.touches[0], e.touches[1]];
        const dist = Math.max(20, Math.hypot(t2.clientX - t1.clientX, t2.clientY - t1.clientY));
        const midX = (t1.clientX + t2.clientX) / 2;
        const midY = (t1.clientY + t2.clientY) / 2;
        const rect = svgRoot.getBoundingClientRect();
        const scaleRatio = pinchState.startDist / dist;
        const next = clampCamera(
          0,
          0,
          pinchState.startW * scaleRatio,
          (pinchState.startW * scaleRatio * MAP_H) / MAP_W
        );
        const dx = ((midX - pinchState.midX) / rect.width) * next.w;
        const dy = ((midY - pinchState.midY) / rect.height) * next.h;
        const cx = pinchState.startX + pinchState.startW / 2 - dx;
        const cy = pinchState.startY + (pinchState.startW * MAP_H) / MAP_W / 2 - dy;
        setCameraTarget(cx - next.w / 2, cy - next.h / 2, next.w, next.h);
      }
    },
    { passive: false }
  );

  svgRoot.addEventListener(
    "touchend",
    (e) => {
      if (e.touches.length < 2) pinchState = null;
    },
    { passive: true }
  );

  window.addEventListener("pointermove", (e) => {
    if (!camera.isDragging || !svgRoot) return;
    const dx = e.clientX - camera.startClientX;
    const dy = e.clientY - camera.startClientY;
    if (Math.abs(dx) > 4 || Math.abs(dy) > 4) {
      camera.dragMoved = true;
    }
    if (!camera.dragMoved) return;
    const rect = svgRoot.getBoundingClientRect();
    const scaleX = camera.w / rect.width;
    const scaleY = camera.h / rect.height;
    const c = clampCamera(
      camera.startCamX - dx * scaleX,
      camera.startCamY - dy * scaleY,
      camera.targetW,
      camera.targetH
    );
    camera.x = camera.targetX = c.x;
    camera.y = camera.targetY = c.y;
    svgRoot.setAttribute(
      "viewBox",
      `${camera.x.toFixed(1)} ${camera.y.toFixed(1)} ${camera.w.toFixed(1)} ${camera.h.toFixed(1)}`
    );
  });

  window.addEventListener("pointerup", () => {
    camera.isDragging = false;
    setTimeout(() => {
      camera.dragMoved = false;
    }, 30);
  });
}
