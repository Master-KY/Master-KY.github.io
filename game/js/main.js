// ============================================================================
// 《城市之王 · King of the City》 v2.0 — Main Orchestrator & High-Dopamine UI
// 18 Real Districts · 54 Plots · 2-Hour Economy · Rolling Cash Vault ·
// Rival Chase & Trophy Buffs · Non-Blocking Map + Side-Queue Bubbles
// ============================================================================

import { initI18n, getLang, setLang, L, T, formatHKD, esc } from "./game-i18n.js";
import {
  isMuted,
  toggleMute,
  playClick,
  playCoin,
  playOpenShop,
  playUpgrade,
  playMonopoly,
  playOvertake,
  playActUnlock,
  playBubbleSpawn,
  playGachaRoll,
  playEventAlert,
  playError
} from "./sfx.js";
import {
  DB,
  STATE,
  initDatabase,
  loadOrCreateState,
  resetState,
  saveState,
  exportSaveCode,
  importSaveCode,
  getOwnedStoreCount,
  getDistrictOwnedCount,
  isAutoRestockUnlocked,
  isHqButlerUnlocked,
  isDistrictUnlocked,
  getActiveTrophyBonuses,
  getPlayerRankInfo,
  getManagerById
} from "./state.js";
import {
  rollGachaCandidates,
  getGachaRefreshCost,
  hireCandidate,
  assignManagerToPlot,
  setStoreStrategy,
  giveUniLecture,
  estimatePlotShopDaily,
  getPlotUpgradeCost,
  openShopOnPlot,
  upgradeShop,
  getStoreRestockCost,
  restockShop,
  getTotalRestockAllCost,
  restockAllShops,
  runDailyTick
} from "./engine-economy.js";
import {
  tickAndSpawnBubbles,
  getBubbleContext,
  computeDynamicCashDelta,
  evaluateChoiceAvailability,
  resolveBubbleChoice,
  managerAutoResolveBubble
} from "./engine-events.js";
import {
  initHongKongMap,
  renderMapState,
  spawnMapProfitPopups,
  focusDistrictCamera,
  focusPlotCamera,
  zoomMapByFactor,
  resetMapCamera,
  setTouchPanMode,
  isTouchPanMode
} from "./ui-map.js";

// Calibrated 2-hour pacing clock intervals (1x relaxed, 2x brisk, 4x turbo without modal spam)
const SPEED_INTERVAL_MS = {
  1: 4000,
  2: 2200,
  4: 1150
};

let clockTimer = null;
let toastTimeout = null;
let activeBubbleModalState = null; // { bubbleUid, ctx, speedBeforeModal, outcomeResult }
let lastTickerSignature = "";

// Rolling odometer state for the hero cash vault
let displayedCash = 180000;
let cashAnimFrame = null;

async function bootGame() {
  try {
    const [geoData, districtsData, shopsData, managersData, rivalsData, eventsData, localesData] =
      await Promise.all([
        fetch("./data/hk18_geography.json").then((r) => r.json()),
        fetch("./data/districts_and_plots.json").then((r) => r.json()),
        fetch("./data/shop_types.json").then((r) => r.json()),
        fetch("./data/managers_and_unis.json").then((r) => r.json()),
        fetch("./data/rivals.json").then((r) => r.json()),
        fetch("./data/events_and_news.json").then((r) => r.json()),
        fetch("./data/ui_locales.json").then((r) => r.json())
      ]);

    initI18n(localesData);
    initDatabase({ geoData, districtsData, shopsData, managersData, rivalsData, eventsData });
    loadOrCreateState(rollGachaCandidates);
    displayedCash = STATE.cash;

    initHongKongMap({
      containerEl: document.getElementById("hk-svg-mount"),
      tooltipElement: document.getElementById("map-tooltip"),
      onSelectPlot: (plotId) => {
        playClick();
        STATE.selectedPlotId = plotId;
        const plot = DB.plotsById.get(plotId);
        if (plot) STATE.selectedDistrictId = plot.districtId;
        STATE.activeTab = "map";
        saveState();
        renderAll();
        if (window.innerWidth <= 768 && plot) {
          showCelebrationToast(T("mobPlotSelectedHint", { name: L(plot.name) }), 3200);
          const shopJump = document.getElementById("btn-mnav-shop");
          if (shopJump) {
            shopJump.classList.remove("mnav-attn");
            void shopJump.offsetWidth;
            shopJump.classList.add("mnav-attn");
          }
        }
      },
      onSelectDistrict: (districtId) => {
        playClick();
        const plots = DB.plotsByDistrict.get(districtId) || [];
        STATE.selectedDistrictId = districtId;
        if (plots.length > 0 && !plots.some((p) => p.id === STATE.selectedPlotId)) {
          STATE.selectedPlotId = plots[0].id;
        }
        STATE.activeTab = "map";
        focusDistrictCamera(districtId);
        saveState();
        renderAll();
      },
      onClickBubble: (bubbleUid) => {
        openBubbleModal(bubbleUid);
      }
    });

    bindGlobalEvents();
    renderAll(true);
    syncClockLoop();
  } catch (err) {
    console.error("Failed to boot King of the City v2.0:", err);
    const body = document.getElementById("dock-body");
    if (body) {
      body.innerHTML = `<div class="inspector-header-card">Failed to load game assets. Please serve via local HTTP server.</div>`;
    }
  }
}

function bindGlobalEvents() {
  // Language switcher
  document.querySelectorAll(".lang-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      playClick();
      setLang(btn.dataset.lang);
    });
  });

  window.addEventListener("cityking:lang", () => {
    renderAll(true);
    if (activeBubbleModalState) {
      renderEventModalContent();
    }
  });
  window.addEventListener("resize", () => renderMasthead(), { passive: true });

  // Sound toggle
  document.getElementById("btn-sound-toggle")?.addEventListener("click", () => {
    toggleMute();
    renderMasthead();
  });

  // Save code export/import modal
  document.getElementById("btn-save-code")?.addEventListener("click", () => {
    playClick();
    openSaveCodeModal();
  });
  document.getElementById("btn-close-savecode-modal")?.addEventListener("click", () => {
    playClick();
    closeSaveCodeModal();
  });
  document.getElementById("btn-copy-savecode")?.addEventListener("click", async () => {
    const ta = document.getElementById("savecode-textarea");
    const fb = document.getElementById("savecode-feedback");
    if (!ta) return;
    try {
      await navigator.clipboard.writeText(ta.value);
      playCoin();
      if (fb) fb.textContent = T("saveCodeCopied");
    } catch (_) {
      ta.select();
      document.execCommand("copy");
      if (fb) fb.textContent = T("saveCodeCopied");
    }
  });
  document.getElementById("btn-import-savecode")?.addEventListener("click", () => {
    const ta = document.getElementById("savecode-textarea");
    const fb = document.getElementById("savecode-feedback");
    if (!ta) return;
    const res = importSaveCode(ta.value, rollGachaCandidates);
    if (res.ok) {
      playActUnlock();
      displayedCash = STATE.cash;
      closeSaveCodeModal();
      resetMapCamera();
      syncClockLoop();
      renderAll(true);
      showCelebrationToast(T("saveCodeLoaded"));
    } else {
      playError();
      if (fb) fb.textContent = T("saveCodeInvalid");
    }
  });

  // Close event modal button (if player wants to defer bubble without choosing yet)
  document.getElementById("btn-close-event-modal")?.addEventListener("click", () => {
    playClick();
    closeEventModalAndResume();
  });

  // Reset save (inside Save Code modal danger zone)
  document.getElementById("btn-reset-save")?.addEventListener("click", () => {
    playClick();
    if (window.confirm(T("confirmResetMsg"))) {
      activeBubbleModalState = null;
      closeEventModalDom();
      closeSaveCodeModal();
      resetState(rollGachaCandidates);
      displayedCash = STATE.cash;
      resetMapCamera();
      syncClockLoop();
      renderAll(true);
    }
  });

  // District filter bar horizontal arrow controls
  document.getElementById("btn-dist-scroll-left")?.addEventListener("click", () => {
    const bar = document.getElementById("district-filter-bar");
    if (bar) bar.scrollBy({ left: -240, behavior: "smooth" });
  });
  document.getElementById("btn-dist-scroll-right")?.addEventListener("click", () => {
    const bar = document.getElementById("district-filter-bar");
    if (bar) bar.scrollBy({ left: 240, behavior: "smooth" });
  });

  // Speed controls
  document.querySelectorAll(".speed-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (activeBubbleModalState) return;
      playClick();
      STATE.speed = Number(btn.dataset.speed || 0);
      saveState();
      syncClockLoop();
      renderHud();
    });
  });

  // Manual +1 Day step button
  document.getElementById("btn-step-day")?.addEventListener("click", () => {
    if (activeBubbleModalState) return;
    playClick();
    executeOneDayStep();
  });

  // Zoom controls
  document.getElementById("btn-touch-pan")?.addEventListener("click", () => {
    playClick();
    setTouchPanMode(!isTouchPanMode());
    renderMasthead();
  });
  document.getElementById("btn-zoom-in")?.addEventListener("click", () => {
    playClick();
    zoomMapByFactor(0.76);
  });
  document.getElementById("btn-zoom-out")?.addEventListener("click", () => {
    playClick();
    zoomMapByFactor(1.28);
  });
  document.getElementById("btn-zoom-reset")?.addEventListener("click", () => {
    playClick();
    resetMapCamera();
    renderMasthead();
    renderDistrictFilterBar();
    renderMapState();
  });

  // Mobile HUD collapse / expand toggle + auto-collapse on downward scroll
  const hudDeck = document.getElementById("hud-deck");
  document.getElementById("btn-hud-toggle")?.addEventListener("click", () => {
    if (!hudDeck) return;
    playClick();
    const compact = hudDeck.classList.toggle("is-mobile-compact");
    const btn = document.getElementById("btn-hud-toggle");
    if (btn) {
      btn.setAttribute("aria-expanded", String(!compact));
      btn.textContent = compact ? T("hudExpandBtn") : T("hudCollapseBtn");
    }
  });

  let lastMobileScrollY = window.scrollY;
  window.addEventListener(
    "scroll",
    () => {
      if (window.innerWidth > 768 || !hudDeck) return;
      const y = window.scrollY;
      if (y > 96 && y - lastMobileScrollY > 18 && !hudDeck.classList.contains("is-mobile-compact")) {
        hudDeck.classList.add("is-mobile-compact");
        const btn = document.getElementById("btn-hud-toggle");
        if (btn) {
          btn.setAttribute("aria-expanded", "false");
          btn.textContent = T("hudExpandBtn");
        }
      }
      lastMobileScrollY = y;
    },
    { passive: true }
  );

  // Mobile bottom quick-jump navigation
  const setActiveMobileNav = (activeId) => {
    document.querySelectorAll("#mobile-quick-nav .mnav-btn").forEach((b) => {
      b.classList.toggle("is-active", b.id === activeId);
      b.classList.remove("mnav-attn");
    });
  };
  const jumpToSection = (el) => {
    if (!el) return;
    const hudH = hudDeck ? hudDeck.getBoundingClientRect().height : 72;
    const top = el.getBoundingClientRect().top + window.scrollY - hudH - 8;
    window.scrollTo({ top: Math.max(0, top), behavior: "smooth" });
  };
  document.getElementById("btn-mnav-map")?.addEventListener("click", () => {
    playClick();
    setActiveMobileNav("btn-mnav-map");
    jumpToSection(document.getElementById("map-stage-card"));
  });
  document.getElementById("btn-mnav-shop")?.addEventListener("click", () => {
    playClick();
    STATE.activeTab = "map";
    saveState();
    renderDockTabs();
    renderDockBody();
    setActiveMobileNav("btn-mnav-shop");
    jumpToSection(document.getElementById("control-dock"));
  });
  document.getElementById("btn-mnav-mgr")?.addEventListener("click", () => {
    playClick();
    STATE.activeTab = "managers";
    saveState();
    renderDockTabs();
    renderDockBody();
    setActiveMobileNav("btn-mnav-mgr");
    jumpToSection(document.getElementById("control-dock"));
  });
  document.getElementById("btn-mnav-rank")?.addEventListener("click", () => {
    playClick();
    STATE.activeTab = "leaderboard";
    saveState();
    renderDockTabs();
    renderDockBody();
    setActiveMobileNav("btn-mnav-rank");
    jumpToSection(document.getElementById("control-dock"));
  });

  // Restock all shortcut in map footer
  document.getElementById("btn-restock-all")?.addEventListener("click", () => {
    const res = restockAllShops(STATE);
    if (res.ok) {
      playCoin();
      renderAll();
    } else {
      playError();
    }
  });

  // Right dock tabs
  document.querySelectorAll(".dock-tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      playClick();
      STATE.activeTab = btn.dataset.tab;
      saveState();
      renderDockTabs();
      renderDockBody();
    });
  });
}

function syncClockLoop() {
  if (clockTimer) {
    clearInterval(clockTimer);
    clockTimer = null;
  }
  if (!STATE || STATE.speed <= 0 || activeBubbleModalState) return;

  const ms = SPEED_INTERVAL_MS[STATE.speed] || 4000;
  clockTimer = setInterval(() => {
    if (activeBubbleModalState || STATE.speed <= 0) return;
    executeOneDayStep();
  }, ms);
}

function executeOneDayStep() {
  const summary = runDailyTick(STATE);

  if (summary.totalDayProfit > 0) {
    playCoin();
    flashVaultPulse("gain");
  } else if (summary.totalDayProfit < 0) {
    flashVaultPulse("loss");
  }

  // Spawn floating profit badges over active stores on HK map
  spawnMapProfitPopups(summary.plotPopups);

  // Tick & spawn NON-BLOCKING map bubbles! (Zero jarring modal interrupts!)
  const bubbleTick = tickAndSpawnBubbles(STATE);
  if (bubbleTick.spawnedBubble) {
    playBubbleSpawn(bubbleTick.spawnedBubble.bubbleType);
  }

  // Show gentle toast for auto-settled expired bubbles (if no bigger celebration)
  if (bubbleTick.autoResolved.length > 0) {
    const lastAuto = bubbleTick.autoResolved[bubbleTick.autoResolved.length - 1];
    showCelebrationToast(
      T("bubbleAutoToast", {
        title: L(lastAuto.event.title),
        outcome: L(lastAuto.choice.outcome)
      }),
      4200
    );
  }

  // Celebrate newly unlocked Acts & Rival Overtakes!
  handleProgressionCelebrations(summary.newOvertakes, summary.newActs);

  renderAll();
}

function handleProgressionCelebrations(newOvertakes = [], newActs = []) {
  if (newActs && newActs.length > 0) {
    const act = newActs[newActs.length - 1];
    playActUnlock();
    showCelebrationToast(
      T("actUnlockedBanner", { title: L(act.title), desc: L(act.desc) }),
      5600
    );
    return;
  }
  if (newOvertakes && newOvertakes.length > 0) {
    const topPassed = newOvertakes[newOvertakes.length - 1];
    playOvertake();
    const trophyTxt = topPassed.trophy
      ? ` · ${T("rivalTrophyUnlocked", {
          name: `${topPassed.trophy.icon} ${L(topPassed.trophy.name)}`
        })}`
      : "";
    showCelebrationToast(
      `${T("overtakeBannerPrefix")} #${topPassed.initialRank} ${topPassed.avatar} ${L(topPassed.name)} —「${L(
        topPassed.overtakeQuote
      )}」${trophyTxt}`,
      5600
    );
  }
}

export function showCelebrationToast(htmlText, durationMs = 4600, isTrustedHtml = false) {
  const el = document.getElementById("map-celebration-toast");
  if (!el) return;
  if (isTrustedHtml) {
    el.innerHTML = htmlText;
  } else {
    el.textContent = String(htmlText ?? "");
  }
  el.classList.add("show");
  if (toastTimeout) clearTimeout(toastTimeout);
  toastTimeout = setTimeout(() => {
    el.classList.remove("show");
  }, durationMs);
}

// ============================================================================
// Hero Cash Vault Rolling Odometer Animation
// ============================================================================

function flashVaultPulse(kind = "gain") {
  const card = document.getElementById("hud-vault-card");
  if (!card) return;
  card.classList.remove("pulse-gain", "pulse-loss");
  void card.offsetWidth;
  card.classList.add(kind === "loss" ? "pulse-loss" : "pulse-gain");
}

function animateVaultCashTo(targetCash) {
  const cashEl = document.getElementById("val-cash");
  if (!cashEl) return;

  const startVal = displayedCash;
  const endVal = Math.round(targetCash || 0);
  if (Math.abs(endVal - startVal) < 2) {
    displayedCash = endVal;
    cashEl.textContent = formatHKD(endVal, endVal >= 100_000_000);
    return;
  }

  if (cashAnimFrame) cancelAnimationFrame(cashAnimFrame);
  const startTime = performance.now();
  const duration = 380;

  function step(now) {
    const t = Math.min(1, (now - startTime) / duration);
    const eased = 1 - Math.pow(1 - t, 3);
    const cur = Math.round(startVal + (endVal - startVal) * eased);
    displayedCash = cur;
    cashEl.textContent = formatHKD(cur, Math.abs(cur) >= 100_000_000);
    if (t < 1) {
      cashAnimFrame = requestAnimationFrame(step);
    } else {
      displayedCash = endVal;
      cashEl.textContent = formatHKD(endVal, Math.abs(endVal) >= 100_000_000);
      cashAnimFrame = null;
    }
  }
  cashAnimFrame = requestAnimationFrame(step);
}

// ============================================================================
// Master Render Functions
// ============================================================================

function renderAll(forceTicker = false) {
  renderMasthead();
  renderHud();
  renderDistrictFilterBar();
  renderEnvironmentBanner();
  renderMapState();
  renderBubbleQueueRail();
  renderMapFooter();
  renderNewsTicker(forceTicker);
  renderDockTabs();
  renderDockBody();
}

function renderMasthead() {
  const lang = getLang();
  document.querySelectorAll(".lang-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.lang === lang);
  });

  const setTxt = (id, val) => {
    const el = document.getElementById(id);
    if (el) el.textContent = val;
  };

  document.title = T("docTitleGame");
  const isCompactMob = window.innerWidth <= 560;
  const backLink = document.getElementById("back-hub-link");
  if (backLink) {
    backLink.textContent = isCompactMob ? "←" : `← ${T("backToHub")}`;
    backLink.title = T("backToHub");
    backLink.setAttribute("aria-label", T("backToHub"));
  }
  setTxt("game-title", T("gameTitle"));
  setTxt("game-subtitle", T("gameSubtitle"));
  const soundBtn = document.getElementById("btn-sound-toggle");
  if (soundBtn) {
    const soundLabel = isMuted() ? T("soundOff") : T("soundOn");
    soundBtn.textContent = isCompactMob ? (isMuted() ? "🔇" : "🔊") : soundLabel;
    soundBtn.title = soundLabel;
    soundBtn.setAttribute("aria-label", soundLabel);
  }
  const saveBtn = document.getElementById("btn-save-code");
  if (saveBtn) {
    const saveLabel = T("saveCodeBtn");
    saveBtn.textContent = isCompactMob ? "💾" : saveLabel;
    saveBtn.title = saveLabel;
    saveBtn.setAttribute("aria-label", saveLabel);
  }
  setTxt("btn-reset-save", `🗑️ ${T("saveResetBtn")}`);
  setTxt("danger-zone-label", T("dangerZoneTitle"));
  setTxt("btn-zoom-reset", T("zoomReset"));
  setTxt("news-badge-label", T("newsHeader"));
  const panBtn = document.getElementById("btn-touch-pan");
  if (panBtn) {
    const armed = isTouchPanMode();
    panBtn.textContent = armed ? T("touchPanOn") : T("touchPanOff");
    panBtn.classList.toggle("is-armed", armed);
    panBtn.setAttribute("aria-pressed", String(armed));
  }
  const hudDeck = document.getElementById("hud-deck");
  const hudToggle = document.getElementById("btn-hud-toggle");
  if (hudToggle && hudDeck) {
    const compact = hudDeck.classList.contains("is-mobile-compact");
    hudToggle.textContent = compact ? T("hudExpandBtn") : T("hudCollapseBtn");
  }
  setTxt("btn-mnav-map", T("mobJumpMap"));
  setTxt("btn-mnav-shop", T("mobJumpShop"));
  setTxt("btn-mnav-mgr", T("mobJumpMgr"));
  setTxt("btn-mnav-rank", T("mobJumpRank"));
}

function renderHud() {
  const env = DB.envsById.get(STATE.currentEnvId) || DB.dailyEnvironments[0];
  const rankInfo = getPlayerRankInfo(STATE);
  const storeCount = getOwnedStoreCount(STATE);
  const monopolyCount = Object.keys(STATE.monopolies || {}).length;
  const trophies = getActiveTrophyBonuses(STATE);

  // Hero Cash Vault
  document.getElementById("lbl-cash").textContent = `💰 ${T("cashLabel")}`;
  animateVaultCashTo(STATE.cash);
  const cashEl = document.getElementById("val-cash");
  cashEl.classList.toggle("negative", STATE.cash < 0);

  const profitEl = document.getElementById("sub-daily-profit");
  const profitSign = STATE.lastDayProfit > 0 ? "+" : "";
  profitEl.textContent = T("dailyProfitShort", {
    amt: `${profitSign}${formatHKD(STATE.lastDayProfit, true)}`
  });
  profitEl.className = `vault-profit-pill ${
    STATE.lastDayProfit > 0 ? "pos" : STATE.lastDayProfit < 0 ? "neg" : ""
  }`;

  // Core KPI pills
  document.getElementById("lbl-day").textContent = T("dayCardHeader");
  document.getElementById("val-day").textContent = T("dayLabel", { day: STATE.day });
  document.getElementById("sub-env-short").textContent = L(env?.name);
  const mobDayPill = document.getElementById("mobile-hud-day-pill");
  if (mobDayPill) {
    mobDayPill.textContent = `${T("dayLabel", { day: STATE.day })} · #${rankInfo.rank} · ${storeCount}/${DB.plots.length}`;
  }

  document.getElementById("lbl-networth").textContent = T("netWorthLabel");
  document.getElementById("val-networth").textContent = formatHKD(rankInfo.netWorth, true);
  document.getElementById("sub-rank").textContent = `#${rankInfo.rank} · ${T("actBadgeShort", {
    act: STATE.unlockedAct || 1
  })}`;

  document.getElementById("lbl-rep").textContent = T("reputationLabel");
  document.getElementById("val-rep").textContent = `${STATE.reputation} / 100`;
  const repSub = document.getElementById("sub-rep-status");
  if (STATE.chainDebuff?.daysLeft > 0) {
    repSub.textContent = T("outcomeChainDebuff", {
      days: STATE.chainDebuff.daysLeft,
      pct: Math.round((STATE.chainDebuff.mult - 1) * 100)
    });
    repSub.className = "hud-sub neg";
  } else if (STATE.reputation >= 85) {
    repSub.textContent = T("repStatusGreat");
    repSub.className = "hud-sub pos";
  } else if (STATE.reputation >= 65) {
    repSub.textContent = T("repStatusNormal");
    repSub.className = "hud-sub";
  } else {
    repSub.textContent = T("repStatusWarn");
    repSub.className = "hud-sub neg";
  }

  document.getElementById("lbl-stores").textContent = T("storesCountLabel");
  document.getElementById("val-stores").textContent = `${storeCount} / ${DB.plots.length}`;
  document.getElementById("sub-monopolies").textContent = `👑 ${monopolyCount} / ${DB.districts.length}`;

  // Persistent Live Rival Chase Bar
  const targetLabel = document.getElementById("chase-target-label");
  const gapEl = document.getElementById("chase-gap-text");
  const fillEl = document.getElementById("chase-progress-fill");

  if (rankInfo.nextRival) {
    const r = rankInfo.nextRival;
    const gap = Math.max(0, r.netWorthHkd - rankInfo.netWorth);
    targetLabel.textContent = `${T("nextRivalLabel")} ${r.avatar} #${r.initialRank} ${L(r.name)}`;
    gapEl.textContent = `${rankInfo.progressPct}% · ${T("needMoreCash", { amt: formatHKD(gap, true) })}`;
    fillEl.style.width = `${Math.max(4, rankInfo.progressPct)}%`;
    fillEl.classList.remove("crowned");
  } else {
    targetLabel.textContent = T("topRankAchieved");
    gapEl.textContent = "100% 👑";
    fillEl.style.width = "100%";
    fillEl.classList.add("crowned");
  }

  // Permanent Rival Trophy Buff Icons Strip
  const trophyStrip = document.getElementById("trophy-strip");
  if (trophies.unlockedList.length === 0) {
    trophyStrip.innerHTML = `<span class="trophy-empty-chip">🏆 ${esc(T("trophyNoneYet"))}</span>`;
  } else {
    trophyStrip.innerHTML = `
      <span class="trophy-strip-title">${esc(T("trophyBarLabel"))}:</span>
      ${trophies.unlockedList
        .map(
          (r) =>
            `<span class="trophy-icon-chip" title="${esc(L(r.trophy.name))} — ${esc(L(r.trophy.desc))}">${esc(r.trophy.icon)}</span>`
        )
        .join("")}
    `;
  }

  // Speed buttons
  document.getElementById("btn-speed-0").textContent = T("speedPause");
  document.getElementById("btn-speed-1").textContent = T("speed1x");
  document.getElementById("btn-speed-2").textContent = T("speed2x");
  document.getElementById("btn-speed-4").textContent = T("speed4x");
  document.getElementById("btn-step-day").textContent = T("stepDayBtn");

  document.querySelectorAll(".speed-btn").forEach((btn) => {
    btn.classList.toggle("active", Number(btn.dataset.speed) === STATE.speed);
  });

  const restockChip = document.getElementById("chip-auto-restock");
  const butlerChip = document.getElementById("chip-hq-butler");
  const restockOn = isAutoRestockUnlocked(STATE);
  const butlerOn = isHqButlerUnlocked(STATE);
  restockChip.textContent = restockOn ? T("autoRestockActive") : T("autoRestockLocked");
  restockChip.classList.toggle("unlocked", restockOn);
  butlerChip.textContent = butlerOn ? T("hqButlerActive") : T("hqButlerLocked");
  butlerChip.classList.toggle("unlocked", butlerOn);
}

function renderDistrictFilterBar() {
  const bar = document.getElementById("district-filter-bar");
  if (!bar) return;

  const chips = [
    `<button type="button" class="district-chip ${
      STATE.selectedDistrictId === "all" ? "active" : ""
    }" data-dist="all">${esc(T("filterAllHk"))} ${esc(getOwnedStoreCount(STATE))}/${esc(DB.plots.length)}</button>`
  ];

  for (const d of DB.districts) {
    const owned = getDistrictOwnedCount(d.id, STATE);
    const unlocked = isDistrictUnlocked(d.id, STATE);
    const isMono = Boolean(STATE.monopolies?.[d.id]);
    const isActive = STATE.selectedDistrictId === d.id;
    const prefix = !unlocked ? "🔒 " : isMono ? "👑 " : "";
    const countTxt = unlocked ? ` ${owned}/${d.plotCount}` : "";
    chips.push(
      `<button type="button" class="district-chip ${isActive ? "active" : ""} ${
        isMono ? "monopoly" : ""
      } ${unlocked ? "" : "locked"}" data-dist="${esc(d.id)}">${prefix}${esc(L(d.name))}${esc(countTxt)}</button>`
    );
  }

  bar.innerHTML = chips.join("");
  bar.querySelectorAll(".district-chip").forEach((btn) => {
    btn.addEventListener("click", () => {
      playClick();
      const distId = btn.dataset.dist;
      if (distId === "all") {
        resetMapCamera();
      } else {
        const plots = DB.plotsByDistrict.get(distId) || [];
        if (plots.length > 0) {
          STATE.selectedPlotId = plots[0].id;
        }
        focusDistrictCamera(distId);
      }
      renderDistrictFilterBar();
      renderMapState();
      renderDockBody();
    });
  });
}

function renderEnvironmentBanner() {
  const env = DB.envsById.get(STATE.currentEnvId) || DB.dailyEnvironments[0];
  document.getElementById("env-banner-name").textContent = L(env?.name);
  document.getElementById("env-banner-desc").textContent = L(env?.desc);
}

function renderBubbleQueueRail() {
  const rail = document.getElementById("bubble-queue-rail");
  if (!rail) return;

  const bubbles = STATE.activeBubbles || [];
  if (bubbles.length === 0) {
    rail.innerHTML = "";
    rail.classList.add("is-empty");
    return;
  }

  rail.classList.remove("is-empty");
  rail.innerHTML = `
    <div class="bubble-rail-title">${esc(T("bubbleQueueTitle"))} (${esc(bubbles.length)})</div>
    ${bubbles
      .map((b) => {
        const ctx = getBubbleContext(b, STATE);
        if (!ctx) return "";
        const urgentCls = b.daysLeft <= 3 ? "is-urgent" : "";
        return `
          <div class="bubble-queue-item type-${esc(b.bubbleType)} ${urgentCls}" data-bubble-uid="${esc(b.uid)}">
            <button type="button" class="bubble-queue-main" data-open-bubble="${esc(b.uid)}">
              <span class="bq-icon">${esc(b.bubbleIcon)}</span>
              <span class="bq-text">
                <span class="bq-title">${esc(L(ctx.plot.name))}</span>
                <span class="bq-sub">${esc(T("bubbleDaysLeft", { days: b.daysLeft }))}</span>
              </span>
            </button>
            ${
              ctx.canManagerAutoResolve
                ? `<button type="button" class="bq-auto-btn" data-auto-bubble="${esc(b.uid)}" title="${esc(T(
                    "bubbleAutoResolveBtn"
                  ))}">🛡️</button>`
                : ""
            }
          </div>
        `;
      })
      .join("")}
  `;

  rail.querySelectorAll("[data-open-bubble]").forEach((btn) => {
    btn.addEventListener("click", () => {
      openBubbleModal(btn.dataset.openBubble);
    });
  });

  rail.querySelectorAll("[data-auto-bubble]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const res = managerAutoResolveBubble(btn.dataset.autoBubble, STATE);
      if (res) {
        playCoin();
        showCelebrationToast(
          T("bubbleAutoHandledToast", {
            title: L(res.event.title),
            outcome: L(res.choice.outcome)
          }),
          4600
        );
        handleProgressionCelebrations(res.newOvertakes, res.newActs);
        renderAll();
      }
    });
  });
}

function renderMapFooter() {
  const hint = document.getElementById("map-hint-text");
  const restockAllBtn = document.getElementById("btn-restock-all");
  const count = getOwnedStoreCount(STATE);

  if (count === 0) {
    hint.textContent = T("starterRecommend");
  } else if (STATE.liveFeed && STATE.liveFeed.length > 0) {
    hint.textContent = L(STATE.liveFeed[0].text);
  } else {
    hint.textContent = T("clickPlotHint");
  }

  if (count > 0) {
    const totalCost = getTotalRestockAllCost(STATE);
    restockAllBtn.style.display = "inline-flex";
    if (totalCost > 0) {
      restockAllBtn.textContent = T("restockAllBtn", { amt: formatHKD(totalCost, true) });
      restockAllBtn.disabled = STATE.cash < totalCost;
    } else {
      restockAllBtn.textContent = T("restockAllClean");
      restockAllBtn.disabled = true;
    }
  } else {
    restockAllBtn.style.display = "none";
  }
}

function renderNewsTicker(force = false) {
  const track = document.getElementById("news-marquee-track");
  if (!track) return;
  const lang = getLang();
  const topFeedKey = STATE.liveFeed?.[0] ? `${STATE.liveFeed[0].day}_${lang}` : lang;
  const sig = `${lang}_${topFeedKey}`;
  if (!force && sig === lastTickerSignature) return;
  lastTickerSignature = sig;

  const items = [];
  for (const f of (STATE.liveFeed || []).slice(0, 3)) {
    items.push(`<span class="news-item feed-highlight">${esc(L(f.text))}</span>`);
  }
  for (const n of DB.newsTicker) {
    items.push(`<span class="news-item">${esc(L(n))}</span>`);
  }
  const html = items.join("");
  track.innerHTML = html + html;
}

function renderDockTabs() {
  document.getElementById("tab-btn-map").textContent = T("tabMap");
  document.getElementById("tab-btn-managers").textContent = T("tabManagers");
  document.getElementById("tab-btn-universities").textContent = T("tabUniversities");
  document.getElementById("tab-btn-leaderboard").textContent = T("tabLeaderboard");
  document.getElementById("tab-btn-wardrobe").textContent = T("tabWardrobeTeaser");

  document.querySelectorAll(".dock-tab-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.tab === STATE.activeTab);
  });
}

function renderDockBody() {
  const body = document.getElementById("dock-body");
  if (!body) return;

  if (STATE.activeTab === "map") renderMapInspectorTab(body);
  else if (STATE.activeTab === "managers") renderManagersTab(body);
  else if (STATE.activeTab === "universities") renderUniversitiesTab(body);
  else if (STATE.activeTab === "leaderboard") renderLeaderboardTab(body);
  else renderWardrobeTab(body);
}

// ============================================================================
// Tab 1: Plot / Store Inspector (District Lock, ±30% Fit, 3-Way Strategy)
// ============================================================================

function renderMapInspectorTab(container) {
  const plot = DB.plotsById.get(STATE.selectedPlotId) || DB.plots[0];
  const district = DB.districtsById.get(plot.districtId);
  const unlocked = isDistrictUnlocked(plot.districtId, STATE);
  const ownedInDist = getDistrictOwnedCount(district.id, STATE);
  const isMono = Boolean(STATE.monopolies?.[district.id]);
  const store = STATE.stores[plot.id];
  const rankInfo = getPlayerRankInfo(STATE);

  const specialTagHtml = plot.specialTag
    ? `<span class="tag-pill special">${esc(
        plot.specialTag === "hkust"
          ? T("specialHkust")
          : plot.specialTag === "sai_kung_pier"
          ? T("specialPier")
          : plot.specialTag === "border_port"
          ? T("borderPortTag")
          : plot.specialTag === "tourist_hub"
          ? T("specialTourist")
          : T("specialCbd")
      )}</span>`
    : "";

  const headerHtml = `
    <div class="inspector-header-card">
      <div class="plot-tag-row">
        <span class="tag-pill ${unlocked ? "district" : "locked"}">${
          unlocked ? "" : "🔒 "
        }${esc(L(district.name))} (${esc(ownedInDist)}/${esc(district.plotCount)})</span>
        <span class="tag-pill">${esc(plot.isIndoor ? T("indoorTag") : T("streetTag"))}</span>
        ${specialTagHtml}
        ${isMono ? `<span class="tag-pill monopoly">👑 ${esc(T("monopolyActiveTag"))}</span>` : ""}
      </div>
      <h2 class="plot-title">${esc(L(plot.name))}</h2>
      <p class="plot-flavor">${esc(L(plot.flavor))}</p>
      <div class="district-profile-line">
        <strong>${esc(T("districtProfileLabel"))}:</strong> ${esc(L(district.customerProfile))}
      </div>
      <div class="plot-meta-grid">
        <div class="meta-box">
          <div class="meta-k">${esc(T("trafficLabel"))}</div>
          <div class="meta-v">${esc(plot.trafficMultiplier.toFixed(2))}x</div>
        </div>
        <div class="meta-box">
          <div class="meta-k">${esc(T("dailyRent"))}</div>
          <div class="meta-v">${esc(formatHKD(plot.baseRentDaily, true))}</div>
        </div>
        <div class="meta-box">
          <div class="meta-k">${esc(T("actBadgeShort", { act: district.unlockTier || 1 }))}</div>
          <div class="meta-v">${esc(district.revenueTierMult)}x</div>
        </div>
      </div>
    </div>
  `;

  // If District is LOCKED (future Act), show clean Act Unlock Progress Card
  if (!unlocked) {
    const actObj = DB.unlockActsByNum.get(district.unlockTier || 2);
    const req = district.unlockNetWorthHkd || 0;
    const pct = Math.min(99, Math.round((rankInfo.netWorth / Math.max(1, req)) * 100));
    container.innerHTML = `
      ${headerHtml}
      <div class="locked-act-card">
        <div class="locked-act-icon">🔒</div>
        <h3 class="locked-act-title">${esc(L(actObj?.title))}</h3>
        <p class="locked-act-desc">${esc(T("districtLockedDetail", {
          actTitle: L(actObj?.title),
          req: formatHKD(req, true)
        }))}</p>
        <div class="locked-progress-track">
          <div class="locked-progress-fill" style="width:${Math.max(4, pct)}%"></div>
        </div>
        <div class="locked-progress-meta">${esc(T("districtLockedProgress", {
          cur: formatHKD(rankInfo.netWorth, true),
          req: formatHKD(req, true)
        }))} (${pct}%)</div>
      </div>
    `;
    return;
  }

  // Case A: Vacant Unlocked Plot — Show 7 Shop Types sorted with Preferred (+30%) on top!
  if (!store) {
    const rankedShops = [...DB.shopTypes]
      .map((shop) => ({
        shop,
        est: estimatePlotShopDaily(plot, shop, 1, null, STATE, "signature_balanced")
      }))
      .sort((a, b) => {
        const order = { preferred: 0, neutral: 1, mismatched: 2 };
        return order[a.est.fitStatus] - order[b.est.fitStatus];
      });

    const cards = rankedShops
      .map(({ shop, est }) => {
        const canAfford = STATE.cash >= est.openCost;
        const missing = Math.max(0, est.openCost - STATE.cash);
        const fitBadge =
          est.fitStatus === "preferred"
            ? `<span class="fit-badge preferred">${esc(T("fitPreferredTag"))}</span>`
            : est.fitStatus === "mismatched"
            ? `<span class="fit-badge mismatch">${esc(T("fitMismatchTag"))}</span>`
            : `<span class="fit-badge neutral">${esc(T("fitNeutralTag"))}</span>`;

        return `
          <div class="shop-choice-card ${esc(est.fitStatus)}">
            <div class="shop-card-top">
              <div class="shop-name-group">
                <span class="shop-emoji">${esc(shop.icon)}</span>
                <div>
                  <div class="shop-name">${esc(L(shop.name))}</div>
                  <div class="shop-tagline">${esc(L(shop.tagline))}</div>
                </div>
              </div>
              ${fitBadge}
            </div>
            <p class="shop-flavor">${esc(L(shop.flavor))}</p>
            <div class="shop-numbers-row">
              <div class="shop-num-cell">
                <span>${esc(T("estDailyRev"))}</span>
                <strong>${esc(formatHKD(est.estRevenue, true))}</strong>
              </div>
              <div class="shop-num-cell">
                <span>${esc(T("netProfitEst"))}</span>
                <strong style="color:${est.estNetProfit >= 0 ? "#059669" : "#E11D48"}">${
          est.estNetProfit >= 0 ? "+" : ""
        }${esc(formatHKD(est.estNetProfit, true))}</strong>
              </div>
              <div class="shop-num-cell">
                <span>${esc(T("paybackEst"))}</span>
                <strong>${esc(T("daysUnit", { n: est.paybackDays }))}</strong>
              </div>
            </div>
            <button type="button" class="open-shop-btn" data-open-shop="${esc(shop.id)}" ${
          canAfford ? "" : "disabled"
        }>
              ${esc(
                canAfford
                  ? `${T("openShopBtn")} · ${formatHKD(est.openCost, true)}`
                  : `${formatHKD(est.openCost, true)} (${T("needMoreCash", {
                      amt: formatHKD(missing, true)
                    })})`
              )}
            </button>
          </div>
        `;
      })
      .join("");

    container.innerHTML = `
      ${headerHtml}
      <div class="section-heading">${esc(T("emptyPlotTitle"))}</div>
      <div class="shop-picker-list">${cards}</div>
    `;

    container.querySelectorAll("[data-open-shop]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const res = openShopOnPlot(plot.id, btn.dataset.openShop, STATE);
        if (!res.ok) {
          playError();
          return;
        }
        playOpenShop();
        if (res.unlockedMilestone === "king_of_city") {
          playMonopoly();
          showCelebrationToast(
            `<strong>${esc(T("kingBannerTitle"))}</strong><br/>${esc(T("kingBannerSub"))}`,
            8500,
            true
          );
        } else if (res.newMonopolyDistrict) {
          playMonopoly();
          showCelebrationToast(L(res.newMonopolyDistrict.monopolyBonus.bannerText), 5600);
        } else if (res.unlockedMilestone === "auto_restock") {
          playUpgrade();
          showCelebrationToast(T("autoRestockActive"), 4600);
        } else if (res.unlockedMilestone === "hq_butler") {
          playUpgrade();
          showCelebrationToast(T("hqButlerActive"), 4600);
        } else {
          handleProgressionCelebrations(res.newOvertakes, res.newActs);
        }
        syncClockLoop();
        renderAll();
      });
    });
    return;
  }

  // Case B: Owned Store — Management, 3-Way Strategy Switcher, Stock, Upgrade & Manager
  const shopType = DB.shopTypesById.get(store.shopTypeId);
  const mgr = getManagerById(store.managerId, STATE);
  const mgrTrait = mgr ? DB.traitsById.get(mgr.traitId) : null;
  const currentStrategyId = store.strategyId || "signature_balanced";
  const est = estimatePlotShopDaily(plot, shopType, store.level, mgr, STATE, currentStrategyId);
  const curUpgrade = shopType.upgrades.find((u) => u.level === store.level);
  const nextUpgrade = shopType.upgrades.find((u) => u.level === store.level + 1);
  const nextUpgradeCost = nextUpgrade ? getPlotUpgradeCost(plot, nextUpgrade) : 0;
  const restockCost = getStoreRestockCost(store, STATE);

  const stockPct =
    shopType.maxStockDays > 0
      ? Math.round((store.stockDays / shopType.maxStockDays) * 100)
      : 100;
  const stockColor =
    stockPct <= 25 ? "#E11D48" : stockPct <= 50 ? "#F59E0B" : "#059669";

  // 3-Way Operating Strategy Switcher
  const strategyHtml = `
    <div class="strategy-section">
      <div class="strategy-header">${esc(T("strategyTitle"))}</div>
      <div class="strategy-grid">
        ${DB.operatingStrategies
          .map((st) => {
            const isSel = st.id === currentStrategyId;
            return `
              <button type="button" class="strategy-btn ${isSel ? "active" : ""}" data-strategy-id="${
              esc(st.id)
            }" title="${esc(L(st.desc))}">
                <span class="st-icon">${esc(st.icon)}</span>
                <span class="st-name">${esc(L(st.name))}</span>
                <span class="st-meta">${Math.round(st.revenueMult * 100)}%${
              st.stockConsumeMult > 1 ? ` · ${esc(T("strategyStockDouble"))}` : ""
            }</span>
              </button>
            `;
          })
          .join("")}
      </div>
      <div class="strategy-desc-note">${esc(L(
        DB.strategiesById.get(currentStrategyId)?.desc
      ))}</div>
    </div>
  `;

  const managerAssignOptions = [
    `<option value="">— ${esc(T("unassignBtn"))} —</option>`,
    ...(STATE.managers || []).map((m) => {
      const mPlot = m.assignedPlotId ? DB.plotsById.get(m.assignedPlotId) : null;
      const where = mPlot ? ` [${L(mPlot.name)}]` : "";
      return `<option value="${esc(m.id)}" ${m.id === store.managerId ? "selected" : ""}>[${
        esc(m.rarity)
      }] ${esc(L(m.name))} (⚡${esc(m.ops)}/🛡️${esc(m.pr)})${esc(where)}</option>`;
    })
  ].join("");

  const activeStoreBubbles = (STATE.activeBubbles || []).filter((b) => b.plotId === plot.id);
  const bubbleAlertHtml =
    activeStoreBubbles.length > 0
      ? activeStoreBubbles
          .map((b) => {
            const ev = DB.eventsById.get(b.eventId);
            return `
              <button type="button" class="store-bubble-alert-btn type-${esc(b.bubbleType)}" data-inspect-bubble="${esc(b.uid)}">
                <span>${esc(b.bubbleIcon)} ${esc(L(ev?.title))}</span>
                <span class="sba-days">${esc(T("bubbleDaysLeft", { days: b.daysLeft }))} →</span>
              </button>
            `;
          })
          .join("")
      : "";

  container.innerHTML = `
    ${headerHtml}
    ${bubbleAlertHtml}
    <div class="owned-store-card">
      <div class="owned-store-banner">
        <div class="owned-store-title">
          <span style="font-size:26px;">${esc(shopType.icon)}</span>
          <div>
            <h3>${esc(L(shopType.name))}</h3>
            <div class="shop-tagline">${esc(L(curUpgrade?.title))} · ${esc(
              est.fitStatus === "preferred"
                ? T("fitPreferredTag")
                : est.fitStatus === "mismatched"
                ? T("fitMismatchTag")
                : T("fitNeutralTag")
            )}</div>
          </div>
        </div>
        <span class="level-badge">Lv.${esc(store.level)} / 3</span>
      </div>

      <div class="store-pnl-grid">
        <div class="pnl-cell">
          <span>${esc(T("estDailyRev"))}</span>
          <strong>${esc(formatHKD(est.estRevenue, true))}</strong>
        </div>
        <div class="pnl-cell">
          <span>${esc(T("dailyRent"))}</span>
          <strong class="neg">-${esc(formatHKD(est.dailyRent, true))}</strong>
        </div>
        <div class="pnl-cell">
          <span>${esc(T("opsCostLabel"))}</span>
          <strong class="neg">-${esc(formatHKD(est.dailyOps, true))}</strong>
        </div>
        <div class="pnl-cell">
          <span>${esc(T("netProfitEst"))}</span>
          <strong class="${est.estNetProfit >= 0 ? "pos" : "neg"}">${
    est.estNetProfit >= 0 ? "+" : ""
  }${esc(formatHKD(est.estNetProfit, true))}</strong>
        </div>
        <div class="pnl-cell">
          <span>${esc(T("lastProfitLabel"))}</span>
          <strong class="${store.lastProfit >= 0 ? "pos" : "neg"}">${
    store.lastProfit >= 0 ? "+" : ""
  }${esc(formatHKD(store.lastProfit, true))}</strong>
        </div>
        <div class="pnl-cell">
          <span>${esc(T("totalEarnedLabel"))}</span>
          <strong>${esc(formatHKD(store.totalEarned, true))}</strong>
        </div>
      </div>

      ${strategyHtml}

      <div class="stock-bar-wrap">
        <div class="stock-bar-header">
          <span>${esc(
            shopType.maxStockDays > 0
              ? T("stockDaysLabel", { cur: store.stockDays, max: shopType.maxStockDays })
              : T("noRestockNeeded")
          )}</span>
          ${isAutoRestockUnlocked(STATE) ? `<span style="color:#059669;">🤖 Auto</span>` : ""}
        </div>
        <div class="stock-progress-track">
          <div class="stock-progress-fill" style="width:${stockPct}%;background:${stockColor};"></div>
        </div>
      </div>

      <div class="store-actions-stack">
        ${
          shopType.maxStockDays > 0 && restockCost > 0
            ? `<button type="button" class="secondary-action-btn" id="btn-restock-one" ${
                STATE.cash < restockCost ? "disabled" : ""
              }>📦 ${esc(T("restockForAmt", { amt: formatHKD(restockCost, true) }))}</button>`
            : ""
        }
        ${
          nextUpgrade
            ? `<button type="button" class="primary-action-btn" id="btn-upgrade-one" ${
                STATE.cash < nextUpgradeCost ? "disabled" : ""
              }>⬆️ ${esc(T("upgradeForAmt", {
                lv: nextUpgrade.level,
                title: L(nextUpgrade.title),
                amt: formatHKD(nextUpgradeCost, true)
              }))}</button>`
            : `<button type="button" class="secondary-action-btn" disabled>${esc(T(
                "maxLevelReached"
              ))}</button>`
        }
      </div>

      <div class="manager-slot-box">
        <div class="slot-title-row">
          <span>👤 ${esc(T("assignManager"))}</span>
          ${est.traitMatched ? `<span class="fit-badge preferred">${esc(T("traitMatchTag"))}</span>` : ""}
        </div>
        ${
          mgr
            ? `
          <div class="assigned-mgr-summary">
            <span class="rarity-badge rarity-${esc(mgr.rarity)}">${esc(mgr.rarity)}</span>
            <strong>${esc(L(mgr.name))}</strong>
            <span style="color:#64748B;">⚡${esc(mgr.ops)} · 🛡️${esc(mgr.pr)} · 🍀${esc(mgr.luck)}</span>
          </div>
          <div class="trait-box" style="margin-bottom:8px;">
            <strong>${esc(L(mgrTrait?.name))}</strong>：${esc(L(mgrTrait?.desc))}
          </div>
        `
            : `<div style="font-size:12px;color:#64748B;margin-bottom:8px;">${esc(T(
                "noManagerAssigned"
              ))}</div>`
        }
        <select class="assign-select" id="select-plot-manager">
          ${managerAssignOptions}
        </select>
      </div>
    </div>
  `;

  container.querySelectorAll("[data-inspect-bubble]").forEach((btn) => {
    btn.addEventListener("click", () => {
      openBubbleModal(btn.dataset.inspectBubble);
    });
  });

  container.querySelectorAll("[data-strategy-id]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const res = setStoreStrategy(plot.id, btn.dataset.strategyId, STATE);
      if (res.ok) {
        playClick();
        renderAll();
      }
    });
  });

  container.querySelector("#btn-restock-one")?.addEventListener("click", () => {
    const res = restockShop(plot.id, STATE);
    if (res.ok) {
      playCoin();
      renderAll();
    } else {
      playError();
    }
  });

  container.querySelector("#btn-upgrade-one")?.addEventListener("click", () => {
    const res = upgradeShop(plot.id, STATE);
    if (res.ok) {
      playUpgrade();
      handleProgressionCelebrations(res.newOvertakes, res.newActs);
      renderAll();
    } else {
      playError();
    }
  });

  container.querySelector("#select-plot-manager")?.addEventListener("change", (e) => {
    playClick();
    const chosenId = e.target.value;
    if (!chosenId) {
      if (store.managerId) assignManagerToPlot(store.managerId, null, STATE);
    } else {
      assignManagerToPlot(chosenId, plot.id, STATE);
    }
    renderAll();
  });
}

// ============================================================================
// Tab 2: Manager Mystery Box Gacha & Hired Roster
// ============================================================================

function renderManagersTab(container) {
  const refreshCost = getGachaRefreshCost(STATE);
  const canRefresh = STATE.cash >= refreshCost;
  const trophies = getActiveTrophyBonuses(STATE);
  const totalSsrBonus = (STATE.uniProgress.ssrBonusPct || 0) + (trophies.ssrRateBoostPct || 0);

  const gachaCards = (STATE.gachaPool || [])
    .map((cand) => {
      const trait = DB.traitsById.get(cand.traitId);
      const canAfford = STATE.cash >= cand.hireCost;
      return `
        <div class="manager-card">
          <div class="manager-card-head">
            <div class="manager-name-row">
              <span class="rarity-badge rarity-${esc(cand.rarity)}">${esc(cand.rarity)}</span>
              <span class="manager-name">${esc(L(cand.name))}</span>
            </div>
            <strong style="font-family:var(--font-mono);font-size:12.5px;">${esc(formatHKD(
              cand.hireCost,
              true
            ))}</strong>
          </div>
          <div class="stat-bars-row">
            <div class="stat-pill"><span>${esc(T("statOps"))}</span><strong>${esc(cand.ops)}</strong></div>
            <div class="stat-pill"><span>${esc(T("statPr"))}</span><strong>${esc(cand.pr)}</strong></div>
            <div class="stat-pill"><span>${esc(T("statLuck"))}</span><strong>${esc(cand.luck)}</strong></div>
          </div>
          <div class="trait-box">
            <strong>${esc(L(trait?.name))}</strong>：${esc(L(trait?.desc))}
          </div>
          <button type="button" class="primary-action-btn" data-hire-cand="${esc(cand.id)}" ${
        cand.hired || !canAfford ? "disabled" : ""
      }>
            ${esc(
              cand.hired
                ? `✅ ${T("alreadyHired")}`
                : canAfford
                ? `${T("hireBtn")} (-${formatHKD(cand.hireCost, true)})`
                : T("needMoreCash", { amt: formatHKD(cand.hireCost - STATE.cash, true) })
            )}
          </button>
        </div>
      `;
    })
    .join("");

  const ownedStores = Object.values(STATE.stores || {});
  const rosterHtml =
    (STATE.managers || []).length === 0
      ? `<div class="inspector-header-card" style="font-size:12.5px;color:#64748B;">${esc(T(
          "noManagersYet"
        ))}</div>`
      : STATE.managers
          .map((m) => {
            const trait = DB.traitsById.get(m.traitId);
            const assignedPlot = m.assignedPlotId ? DB.plotsById.get(m.assignedPlotId) : null;
            const storeOpts = [
              `<option value="">— ${esc(T("unassignBtn"))} —</option>`,
              ...ownedStores.map((s) => {
                const p = DB.plotsById.get(s.plotId);
                const sh = DB.shopTypesById.get(s.shopTypeId);
                return `<option value="${esc(s.plotId)}" ${
                  m.assignedPlotId === s.plotId ? "selected" : ""
                }>${esc(sh?.icon || "🏪")} ${esc(L(p?.name))}</option>`;
              })
            ].join("");

            return `
              <div class="manager-card">
                <div class="manager-card-head">
                  <div class="manager-name-row">
                    <span class="rarity-badge rarity-${esc(m.rarity)}">${esc(m.rarity)}</span>
                    <span class="manager-name">${esc(L(m.name))}</span>
                  </div>
                  <span style="font-size:11.5px;font-weight:700;color:${
                    assignedPlot ? "#059669" : "#64748B"
                  };">
                    ${esc(
                      assignedPlot
                        ? T("stationedAt", { plot: L(assignedPlot.name) })
                        : T("idleStandby")
                    )}
                  </span>
                </div>
                <div class="stat-bars-row">
                  <div class="stat-pill"><span>${esc(T("statOps"))}</span><strong>${esc(m.ops)}</strong></div>
                  <div class="stat-pill"><span>${esc(T("statPr"))}</span><strong>${esc(m.pr)}</strong></div>
                  <div class="stat-pill"><span>${esc(T("statLuck"))}</span><strong>${esc(m.luck)}</strong></div>
                </div>
                <div class="trait-box">
                  <strong>${esc(L(trait?.name))}</strong>：${esc(L(trait?.desc))}
                </div>
                ${
                  ownedStores.length > 0
                    ? `<select class="assign-select" data-assign-mgr="${esc(m.id)}">${storeOpts}</select>`
                    : ""
                }
              </div>
            `;
          })
          .join("");

  container.innerHTML = `
    <div class="stat-legend-bar">${esc(T("statLegend"))}</div>
    <div class="uni-summary-banner">
      ${esc(T("uniBoostSummary", {
        ops: STATE.uniProgress.opsFloor,
        pr: STATE.uniProgress.prFloor,
        luck: STATE.uniProgress.luckFloor,
        ssr: totalSsrBonus
      }))}
    </div>
    <div class="gacha-header-row">
      <div class="section-heading" style="margin:0;">🎁 ${esc(T("gachaTitle"))}</div>
      <button type="button" class="secondary-action-btn" id="btn-refresh-gacha" style="width:auto;padding:5px 10px;font-size:11.5px;" ${
        canRefresh ? "" : "disabled"
      }>
        ${esc(T("refreshForAmt", { amt: formatHKD(refreshCost, true) }))}
      </button>
    </div>
    <div style="display:flex;flex-direction:column;gap:9px;">${gachaCards}</div>
    <div class="section-heading" style="margin-top:14px;">${esc(T("hiredRosterTitle", {
      n: STATE.managers.length
    }))}</div>
    <div style="display:flex;flex-direction:column;gap:9px;">${rosterHtml}</div>
  `;

  container.querySelector("#btn-refresh-gacha")?.addEventListener("click", () => {
    const res = rollGachaCandidates(STATE, false);
    if (res.ok) {
      const best = res.pool.some((c) => c.rarity === "SSR")
        ? "SSR"
        : res.pool.some((c) => c.rarity === "SR")
        ? "SR"
        : "R";
      playGachaRoll(best);
      renderAll();
    } else {
      playError();
    }
  });

  container.querySelectorAll("[data-hire-cand]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const res = hireCandidate(btn.dataset.hireCand, STATE);
      if (res.ok) {
        playGachaRoll(res.manager.rarity);
        renderAll();
      } else {
        playError();
      }
    });
  });

  container.querySelectorAll("[data-assign-mgr]").forEach((sel) => {
    sel.addEventListener("change", (e) => {
      playClick();
      assignManagerToPlot(sel.dataset.assignMgr, e.target.value || null, STATE);
      renderAll();
    });
  });
}

// ============================================================================
// Tab 3: Hong Kong 5-University Campus Lecture Tour
// ============================================================================

function renderUniversitiesTab(container) {
  const trophies = getActiveTrophyBonuses(STATE);
  const totalSsrBonus = (STATE.uniProgress.ssrBonusPct || 0) + (trophies.ssrRateBoostPct || 0);

  const cards = DB.universities
    .map((u) => {
      const cd = STATE.uniProgress.cooldowns[u.id] || 0;
      const canAfford = STATE.cash >= u.lectureCost;
      const disabled = cd > 0 || !canAfford;

      return `
        <div class="uni-card">
          <div class="uni-head">
            <span class="uni-name">🎓 ${esc(L(u.name))}</span>
            <span class="uni-cost">${esc(formatHKD(u.lectureCost, true))}</span>
          </div>
          <p class="uni-joke">「${esc(L(u.campusJoke))}」</p>
          <div class="uni-buff-line">
            ${esc(T("uniEffectDesc", {
              ops: u.statFloorBoost.ops,
              pr: u.statFloorBoost.pr,
              luck: u.statFloorBoost.luck,
              ssr: u.ssrRateBoostPct
            }))}
          </div>
          <button type="button" class="primary-action-btn" data-lecture-uni="${esc(u.id)}" ${
        disabled ? "disabled" : ""
      }>
            ${esc(
              cd > 0
                ? T("uniCooldown", { days: cd })
                : canAfford
                ? `${T("giveLectureBtn")} (-${formatHKD(u.lectureCost, true)})`
                : T("needMoreCash", { amt: formatHKD(u.lectureCost - STATE.cash, true) })
            )}
          </button>
        </div>
      `;
    })
    .join("");

  container.innerHTML = `
    <div class="stat-legend-bar">${esc(T("statLegend"))}</div>
    <div class="uni-summary-banner">
      ${esc(T("uniBoostSummary", {
        ops: STATE.uniProgress.opsFloor,
        pr: STATE.uniProgress.prFloor,
        luck: STATE.uniProgress.luckFloor,
        ssr: totalSsrBonus
      }))}
    </div>
    <div style="display:flex;flex-direction:column;gap:9px;">${cards}</div>
  `;

  container.querySelectorAll("[data-lecture-uni]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const res = giveUniLecture(btn.dataset.lectureUni, STATE);
      if (res.ok) {
        playUpgrade();
        showCelebrationToast(`🎓 ${L(res.uni.name)} — ${L(res.uni.campusJoke)}`, 5200);
        renderAll();
      } else {
        playError();
      }
    });
  });
}

// ============================================================================
// Tab 4: HK Rich List Top 10 + Permanent Rival Trophy Buffs
// ============================================================================

function renderLeaderboardTab(container) {
  const rankInfo = getPlayerRankInfo(STATE);
  const storeCount = getOwnedStoreCount(STATE);

  const playerEntry = {
    isPlayer: true,
    id: "player",
    avatar: "😎",
    netWorthHkd: rankInfo.netWorth,
    storeCount,
    name: { sc: "你（未来城市之王）", tc: "你（未來城市之王）", en: "YOU (Future King)" },
    title: {
      sc: `全港第 #${rankInfo.rank} 名 · ${storeCount} 家分店`,
      tc: `全港第 #${rankInfo.rank} 位 · ${storeCount} 間分店`,
      en: `Rank #${rankInfo.rank} · ${storeCount} Branches`
    }
  };

  const merged = [...DB.rivals.map((r) => ({ ...r, isPlayer: false })), playerEntry].sort(
    (a, b) => b.netWorthHkd - a.netWorthHkd
  );

  const gapBanner = rankInfo.nextRival
    ? T("nextRivalGap", {
        rank: rankInfo.nextRival.initialRank,
        name: L(rankInfo.nextRival.name),
        amt: formatHKD(rankInfo.nextRival.netWorthHkd - rankInfo.netWorth, true)
      })
    : T("topRankAchieved");

  const rowsHtml = merged
    .map((entry, idx) => {
      const isOvertaken = !entry.isPlayer && Boolean(STATE.overtakenRivals?.[entry.id]);
      const trophyHtml =
        !entry.isPlayer && entry.trophy
          ? `
            <div class="rival-trophy-line ${isOvertaken ? "unlocked" : "locked"}">
              <span>${esc(entry.trophy.icon)} <strong>${esc(L(entry.trophy.name))}</strong></span>
              <span class="rtl-badge">${esc(isOvertaken ? T("trophyUnlockedTag") : T("trophyLockedTag"))}</span>
            </div>
            <div class="rival-trophy-desc">${esc(L(entry.trophy.desc))}</div>
          `
          : "";

      return `
        <div class="rival-row ${entry.isPlayer ? "is-player" : ""} ${
        isOvertaken ? "is-overtaken" : ""
      }">
          <div class="rival-row-main">
            <div class="rival-rank">#${idx + 1}</div>
            <div class="rival-avatar">${esc(entry.avatar)}</div>
            <div class="rival-info">
              <div class="rival-name">${esc(L(entry.name))}</div>
              <div class="rival-title">${esc(L(entry.title))}</div>
            </div>
            <div class="rival-worth">${esc(formatHKD(entry.netWorthHkd, true))}</div>
          </div>
          ${trophyHtml}
        </div>
      `;
    })
    .join("");

  container.innerHTML = `
    <div class="uni-summary-banner" style="background:linear-gradient(135deg,#0F172A,#1E293B);color:#FDE68A;border-color:#F59E0B;">
      <strong>${esc(T("rankBadgeLabel", { rank: rankInfo.rank }))}</strong><br/>
      <span style="font-weight:600;color:#CBD5E1;">${esc(gapBanner)}</span>
    </div>
    <div class="rival-list">${rowsHtml}</div>
  `;
}

// ============================================================================
// Tab 5: Stage-3 Pixel Wardrobe Preview
// ============================================================================

function renderWardrobeTab(container) {
  container.innerHTML = `
    <div class="wardrobe-hero">
      <span class="wardrobe-pill">🚀 ${esc(T("wardrobeStage3Note"))}</span>
      <h3>${esc(T("wardrobeTitle"))}</h3>
      <p>${esc(T("wardrobeDesc"))}</p>
    </div>
    <div class="wardrobe-feature-list">
      <div class="wardrobe-feature-card">${esc(T("wardrobePreviewCard1"))}</div>
      <div class="wardrobe-feature-card">${esc(T("wardrobePreviewCard2"))}</div>
      <div class="wardrobe-feature-card">${esc(T("wardrobePreviewCard3"))}</div>
    </div>
  `;
}

// ============================================================================
// Click-to-Inspect Bubble Incident Modal
// ============================================================================

function openBubbleModal(bubbleUid) {
  const bubble = (STATE.activeBubbles || []).find((b) => b.uid === bubbleUid);
  const ctx = getBubbleContext(bubble, STATE);
  if (!ctx) return;

  const prevSpeed = STATE.speed;
  STATE.speed = 0;
  syncClockLoop();

  STATE.selectedPlotId = ctx.plot.id;
  STATE.selectedDistrictId = ctx.plot.districtId;
  focusPlotCamera(ctx.plot.id);

  activeBubbleModalState = {
    bubbleUid,
    ctx,
    speedBeforeModal: prevSpeed,
    outcomeResult: null
  };

  playEventAlert(ctx.event.bubbleType);
  renderAll();
  openEventModalDom();
}

function openEventModalDom() {
  const backdrop = document.getElementById("event-modal-backdrop");
  if (!backdrop) return;
  renderEventModalContent();
  backdrop.classList.add("open");
}

function closeEventModalDom() {
  const backdrop = document.getElementById("event-modal-backdrop");
  if (backdrop) backdrop.classList.remove("open");
}

function closeEventModalAndResume() {
  const restoreSpeed = activeBubbleModalState?.speedBeforeModal || 0;
  activeBubbleModalState = null;
  closeEventModalDom();
  STATE.speed = restoreSpeed;
  saveState();
  syncClockLoop();
  renderAll();
}

function renderEventModalContent() {
  if (!activeBubbleModalState) return;
  const { bubbleUid, ctx, outcomeResult } = activeBubbleModalState;
  const { event, store, plot, district, shopType, canManagerAutoResolve } = ctx;

  const typeBadge =
    event.bubbleType === "opportunity"
      ? T("bubbleTypeOpportunity")
      : event.bubbleType === "boom"
      ? T("bubbleTypeBoom")
      : T("bubbleTypeCrisis");

  document.getElementById("event-modal-badge").textContent = `${typeBadge} · ${T("eventModalBadge")}`;
  document.getElementById("event-modal-day").textContent = T("dayLabel", { day: STATE.day });

  const body = document.getElementById("event-modal-body");

  if (!outcomeResult) {
    const autoBtnHtml = canManagerAutoResolve
      ? `
        <button type="button" class="manager-auto-banner-btn" id="btn-modal-manager-auto">
          ${esc(T("bubbleAutoResolveBtn"))}
        </button>
      `
      : "";

    const choiceButtons = (event.choices || [])
      .map((choice) => {
        const avail = evaluateChoiceAvailability(choice, store, STATE);
        let lockNote = "";
        if (!avail.unlocked) {
          if (avail.reason === "pr") {
            lockNote = `<span class="choice-lock-note">${esc(T("reqPrLocked", {
              req: avail.req,
              cur: avail.cur
            }))}${avail.hasButler ? ` ${esc(T("butlerPrSupport"))}` : ""}</span>`;
          } else {
            lockNote = `<span class="choice-lock-note">${esc(T("reqStoresLocked", {
              req: avail.req
            }))}</span>`;
          }
        }
        const estCash = computeDynamicCashDelta(choice.effects, store, STATE);
        const previewTag =
          avail.unlocked && estCash !== 0
            ? `<span class="choice-cash-preview ${estCash > 0 ? "pos" : "neg"}">${
                estCash > 0 ? "+" : ""
              }${esc(formatHKD(estCash, true))}</span>`
            : "";

        return `
          <button type="button" class="event-choice-btn" data-event-choice="${esc(choice.id)}" ${
          avail.unlocked ? "" : "disabled"
        }>
            <div class="choice-top-row">
              <span>${esc(L(choice.label))}</span>
              ${previewTag}
            </div>
            ${lockNote}
          </button>
        `;
      })
      .join("");

    body.innerHTML = `
      <div class="event-store-pill">
        📍 ${esc(T("eventTargetStore", {
          district: L(district?.name),
          plot: L(plot?.name),
          shop: `${shopType?.icon || "🏪"} ${L(shopType?.name)}`
        }))}
      </div>
      <h2 class="event-title">${esc(event.bubbleIcon)} ${esc(L(event.title))}</h2>
      <p class="event-story">${esc(L(event.story))}</p>
      ${autoBtnHtml}
      <div class="event-choices-stack">${choiceButtons}</div>
    `;

    body.querySelector("#btn-modal-manager-auto")?.addEventListener("click", () => {
      const result = managerAutoResolveBubble(bubbleUid, STATE);
      if (!result) return;
      activeBubbleModalState.outcomeResult = result;
      playCoin();
      renderAll();
      renderEventModalContent();
    });

    body.querySelectorAll("[data-event-choice]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const result = resolveBubbleChoice(bubbleUid, btn.dataset.eventChoice, STATE);
        if (!result) return;
        activeBubbleModalState.outcomeResult = result;
        if (result.mutatedTrait) {
          playMonopoly();
        } else if (result.cashDelta >= 0 && result.repDelta >= 0) {
          playCoin();
        } else {
          playError();
        }
        renderAll();
        renderEventModalContent();
      });
    });
    return;
  }

  // Outcome view after player makes their call
  const chips = [];
  if (outcomeResult.cashDelta !== 0) {
    chips.push(
      `<span class="outcome-chip ${outcomeResult.cashDelta > 0 ? "pos" : "neg"}">${esc(T(
        "outcomeCash"
      ))}: ${outcomeResult.cashDelta > 0 ? "+" : ""}${esc(formatHKD(outcomeResult.cashDelta, true))}</span>`
    );
  }
  if (outcomeResult.repDelta !== 0) {
    chips.push(
      `<span class="outcome-chip ${outcomeResult.repDelta > 0 ? "pos" : "neg"}">${esc(T(
        "outcomeRep"
      ))}: ${outcomeResult.repDelta > 0 ? "+" : ""}${esc(outcomeResult.repDelta)}</span>`
    );
  }
  if (outcomeResult.storeBoostTodayMult && outcomeResult.storeBoostTodayMult !== 1.0) {
    chips.push(
      `<span class="outcome-chip pos">${esc(T("outcomeBoost"))}: ${esc(outcomeResult.storeBoostTodayMult.toFixed(
        2
      ))}x</span>`
    );
  }
  if (outcomeResult.appliedChainDebuff) {
    chips.push(
      `<span class="outcome-chip neg">${esc(T("outcomeChainDebuff", {
        days: outcomeResult.appliedChainDebuff.daysLeft,
        pct: Math.round((outcomeResult.appliedChainDebuff.mult - 1) * 100)
      }))}</span>`
    );
  }
  if (outcomeResult.mutatedTrait) {
    chips.push(
      `<span class="outcome-chip mythic">${esc(T("outcomeMutation", {
        trait: L(outcomeResult.mutatedTrait.name)
      }))}</span>`
    );
  }

  body.innerHTML = `
    <h2 class="event-title">${esc(event.bubbleIcon)} ${esc(L(event.title))}</h2>
    <div class="event-outcome-box">
      <p class="event-outcome-text">${esc(L(outcomeResult.choice.outcome))}</p>
      <div class="outcome-chips">${chips.join("")}</div>
    </div>
    <button type="button" class="primary-action-btn" id="btn-event-continue" style="margin-top:14px;">
      ${esc(T("eventContinueBtn"))}
    </button>
  `;

  body.querySelector("#btn-event-continue")?.addEventListener("click", () => {
    playClick();
    const res = activeBubbleModalState.outcomeResult;
    closeEventModalAndResume();
    handleProgressionCelebrations(res.newOvertakes, res.newActs);
  });
}

// ============================================================================
// Save Code Modal Helpers
// ============================================================================

function openSaveCodeModal() {
  const backdrop = document.getElementById("savecode-modal-backdrop");
  const ta = document.getElementById("savecode-textarea");
  const fb = document.getElementById("savecode-feedback");
  if (!backdrop || !ta) return;

  document.getElementById("savecode-modal-title").textContent = T("saveCodeModalTitle");
  document.getElementById("savecode-desc").textContent = T("saveCodeDesc");
  document.getElementById("btn-copy-savecode").textContent = T("saveCodeCopyBtn");
  document.getElementById("btn-import-savecode").textContent = T("saveCodeImportBtn");
  ta.value = exportSaveCode(STATE);
  if (fb) fb.textContent = "";
  backdrop.classList.add("open");
}

function closeSaveCodeModal() {
  document.getElementById("savecode-modal-backdrop")?.classList.remove("open");
}

// Boot the game!
bootGame();
