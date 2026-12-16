import { currentLanguage, localize, t, tr } from "./i18n.js";
import { runDCF } from "../engines/dcf.js";

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => [...document.querySelectorAll(sel)];
const esc = (val) => String(val ?? "").replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));
const finite = (v) => typeof v === "number" && Number.isFinite(v);

// Concise <= 28-char visual card profiles & bespoke SVG mini-charts for live flagships
const COMPANY_VISUAL_META = {
  "9992.HK": {
    metric: "66.8%",
    metricLabel: { zh: "FY24 整体毛利率", en: "FY24 Gross Margin" },
    shortHook: {
      zh: "盲盒随机奖励飞轮 × 66.8% 高毛利与租金还原现金流",
      en: "Variable-reward blind boxes × 66.8% margin & lease-adjusted cash"
    },
    cardSvg: `<svg class="editorial-viz-svg" viewBox="0 0 96 36" aria-hidden="true"><rect x="8" y="18" width="18" height="15" rx="2" fill="currentColor" opacity="0.24"/><rect x="38" y="12" width="18" height="21" rx="2" fill="currentColor" opacity="0.48"/><rect x="68" y="3" width="18" height="30" rx="2" fill="#990F3D"/></svg>`,
    heroSvg: `<svg viewBox="0 0 120 74" aria-hidden="true"><rect x="12" y="42" width="22" height="24" rx="3" fill="#FAF6F0" opacity="0.25"/><rect x="48" y="28" width="22" height="38" rx="3" fill="#FAF6F0" opacity="0.52"/><rect x="84" y="10" width="24" height="56" rx="3" fill="#F3B340"/><circle cx="96" cy="10" r="4" fill="#FFFFFF"/></svg>`
  },
  "AAPL.US": {
    metric: "−86.2d",
    metricLabel: { zh: "负现金转换周期", en: "Negative Cash Cycle" },
    shortHook: {
      zh: "22 亿活跃设备生态 × 75.4% 服务毛利与缩股回购引擎",
      en: "2.2B active devices × 75.4% Services margin & buyback engine"
    },
    cardSvg: `<svg class="editorial-viz-svg" viewBox="0 0 96 36" aria-hidden="true"><path d="M8 26 L36 22 L64 14 L88 6" fill="none" stroke="#990F3D" stroke-width="2.6" stroke-linecap="round"/><circle cx="88" cy="6" r="4" fill="#990F3D"/></svg>`,
    heroSvg: `<svg viewBox="0 0 120 74" aria-hidden="true"><circle cx="60" cy="37" r="25" fill="none" stroke="#FAF6F0" stroke-opacity="0.22" stroke-width="5"/><path d="M60 12 A25 25 0 1 1 36 46" fill="none" stroke="#5EEAD4" stroke-width="5" stroke-linecap="round"/><circle cx="60" cy="37" r="6" fill="#F3B340"/></svg>`
  },
  "0005.HK": {
    metric: "17.2%",
    metricLabel: { zh: "核心有形股本回报 RoTE", en: "Core RoTE (Ex-Notables)" },
    shortHook: {
      zh: "香港存款护城河 × 银行超额收益估值与商业地产排雷",
      en: "HK deposit moat × Residual Income valuation & HK CRE audit"
    },
    cardSvg: `<svg class="editorial-viz-svg" viewBox="0 0 96 36" aria-hidden="true"><rect x="14" y="13" width="24" height="20" rx="2" fill="currentColor" opacity="0.3"/><rect x="56" y="5" width="24" height="28" rx="2" fill="#990F3D"/></svg>`,
    heroSvg: `<svg viewBox="0 0 120 74" aria-hidden="true"><rect x="18" y="28" width="30" height="38" rx="3" fill="#FAF6F0" opacity="0.3"/><path d="M54 44 L68 44" stroke="#F3B340" stroke-width="2.5" stroke-linecap="round"/><rect x="74" y="14" width="30" height="52" rx="3" fill="#F3B340"/></svg>`
  },
  "6862.HK": {
    metric: "3.9x",
    metricLabel: { zh: "日均翻台经营杠杆", en: "Table-Turn Leverage" },
    shortHook: {
      zh: "翻台率 3.9 次生死线 × 门店租赁还原 FCF 与高派息体检",
      en: "3.9x table-turn leverage × lease-adjusted FCF & 86% payout check"
    },
    cardSvg: `<svg class="editorial-viz-svg" viewBox="0 0 96 36" aria-hidden="true"><path d="M14 31 A34 26 0 0 1 82 31" fill="none" stroke="currentColor" stroke-opacity="0.2" stroke-width="5" stroke-linecap="round"/><path d="M14 31 A34 26 0 0 1 73 14" fill="none" stroke="#990F3D" stroke-width="5" stroke-linecap="round"/></svg>`,
    heroSvg: `<svg viewBox="0 0 120 74" aria-hidden="true"><path d="M18 58 A42 38 0 0 1 102 58" fill="none" stroke="#FAF6F0" stroke-opacity="0.22" stroke-width="7" stroke-linecap="round"/><path d="M18 58 A42 38 0 0 1 92 28" fill="none" stroke="#5EEAD4" stroke-width="7" stroke-linecap="round"/><circle cx="92" cy="28" r="5" fill="#F3B340"/></svg>`
  }
};

// Fixed 3-company research pipeline (automatically excludes any ticker already live in companies.json)
const PIPELINE_CANDIDATES = [
  {
    ticker: "1299.HK",
    market: "HKEX · FIG",
    name: { zh: "友邦保险 AIA Group", en: "AIA Group" },
    note: { zh: "泛亚寿险龙头 · IFRS 17 CSM 与精算内含价值模型", en: "Pan-Asian Life · IFRS 17 CSM & Appraisal Value model" }
  },
  {
    ticker: "0700.HK",
    market: "HKEX · TECH",
    name: { zh: "腾讯控股 Tencent", en: "Tencent Holdings" },
    note: { zh: "互联网生态 · 联营投资公允价值、Non-IFRS 与回购注销", en: "Internet Ecosystem · Investee fair value, Non-IFRS & buybacks" }
  },
  {
    ticker: "NVDA.US",
    market: "NASDAQ · AI",
    name: { zh: "英伟达 NVIDIA", en: "NVIDIA Corp." },
    note: { zh: "AI 算力底座 · 供应链承诺、客户集中度与 SBC 还原现金流", en: "AI Compute · Supply commitments, concentration & SBC-adjusted FCF" }
  }
];

const galleryState = {
  activeHall: "00",
  activeTheme: "lobby",
  activePillKey: "hallPill00",
  liveCompanies: [],
  spotlightItems: [],
  spotlightIndex: 0,
  spotlightTimer: null,
  spotlightPaused: false
};

function fmtNum(value, digits = 2) {
  if (!finite(value)) return "—";
  const loc = currentLanguage() === "en" ? "en-US" : "zh-HK";
  return value.toLocaleString(loc, { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

function buildDcfInput(data) {
  const idx = data.meta.fiscalYears.length - 1;
  const income = data.historicalFinancials.incomeStatement;
  const balance = data.historicalFinancials.balanceSheet;
  const netCashRmbMillion = balance.cashAndEquivalents[idx]
    + balance.termDepositsAndShortTermInvestments[idx]
    - balance.bankBorrowingsTotal[idx]
    - balance.leaseLiabilitiesTotal_IFRS16[idx];
  return {
    baseRevenue: income.revenueTotal[idx],
    baseEbitMarginPct: income.operatingMarginPct[idx],
    assumptions: data.dcfAssumptionsBase,
    netCashRmbMillion,
    dilutedSharesMillion: data.meta.latestMarketSnapshot.dilutedSharesMillion,
    fxRateRmbToHkd: data.meta.fxRateRmbToHkd
  };
}

/* ==========================================================================
   1. Hall 00 J.P. Morgan Interactive Spotlight & Hall 01 Dynamic Company Grid
   ========================================================================== */
function renderHall01Cards() {
  const grid = $("#research-live-grid");
  if (!grid || !galleryState.liveCompanies.length) return;

  grid.innerHTML = galleryState.liveCompanies.map((company) => {
    const vmeta = COMPANY_VISUAL_META[company.ticker] || {
      metric: "LIVE",
      metricLabel: company.sector,
      shortHook: company.lens,
      cardSvg: COMPANY_VISUAL_META["9992.HK"].cardSvg
    };
    return `<a class="editorial-card" href="./workbench/?ticker=${encodeURIComponent(company.ticker)}">
      <div class="editorial-card-top">
        <span class="mono-kicker">${esc(company.ticker)} · ${esc(company.market || "EQUITY")}</span>
        <span class="sector-pill">${esc(localize(company.sector))}</span>
      </div>
      <h3 class="editorial-card-title"><span>${esc(localize(company.name))}</span> <i aria-hidden="true">›</i></h3>
      <div class="editorial-card-viz">
        <div class="editorial-viz-metric">
          <strong>${esc(vmeta.metric)}</strong>
          <span>${esc(localize(vmeta.metricLabel))}</span>
        </div>
        ${vmeta.cardSvg}
      </div>
      <p class="editorial-card-desc">${esc(localize(vmeta.shortHook || company.lens))}</p>
      <div class="editorial-card-foot"><span>${esc(t("h1CardCta"))}</span><b aria-hidden="true">↗</b></div>
    </a>`;
  }).join("");

  const liveTickers = new Set(galleryState.liveCompanies.map((c) => c.ticker));
  const queued = PIPELINE_CANDIDATES.filter((c) => !liveTickers.has(c.ticker));
  const pipeWrap = $("#research-pipeline-wrap");
  const pipeGrid = $("#research-pipeline-grid");
  if (pipeWrap && pipeGrid) {
    pipeWrap.hidden = queued.length === 0;
    pipeGrid.innerHTML = queued.map((item) => `
      <article class="pipeline-blueprint-card">
        <div class="pipeline-blueprint-top">
          <span>${esc(item.ticker)} · ${esc(item.market)}</span>
          <em>${esc(t("h1QueuedTag"))}</em>
        </div>
        <h4>${esc(localize(item.name))}</h4>
        <p>${esc(localize(item.note))}</p>
      </article>
    `).join("");
  }
}

function renderSpotlightTabs() {
  const dock = $("#hero-spotlight-tabs");
  if (!dock || !galleryState.spotlightItems.length) return;
  dock.innerHTML = galleryState.spotlightItems.map((item, idx) => {
    const active = idx === galleryState.spotlightIndex;
    return `<button type="button" role="tab" aria-selected="${active}" class="jpm-tab${active ? " is-active" : ""}" data-spotlight-idx="${idx}">
      <span class="jpm-tab-ticker">${esc(item.company.ticker)} · ${esc(item.company.market || "")}</span>
      <strong class="jpm-tab-name">${esc(localize(item.company.name))}</strong>
      <i class="jpm-tab-bar" aria-hidden="true"></i>
    </button>`;
  }).join("");
}

function renderActiveSpotlight(animate = false) {
  const item = galleryState.spotlightItems[galleryState.spotlightIndex];
  if (!item) return;
  const stageBody = $("#spotlight-stage-body");

  const applyContent = () => {
    const vmeta = COMPANY_VISUAL_META[item.company.ticker] || COMPANY_VISUAL_META["9992.HK"];
    const currency = item.currency || "HKD";
    $("#spotlight-ticker").textContent = `${item.company.ticker} · ${item.company.market || "EQUITY"} · ${item.standard || "IFRS"}`;
    $("#spotlight-name").textContent = localize(item.company.name);
    $("#spotlight-hook").textContent = localize(vmeta.shortHook || item.company.lens);
    $("#spotlight-art").innerHTML = vmeta.heroSvg;
    $("#spotlight-mkt-price").textContent = finite(item.price) ? `${currency} ${fmtNum(item.price)}` : "—";
    $("#spotlight-base-val").textContent = finite(item.baseValue) ? `${currency} ${fmtNum(item.baseValue)}` : "—";

    const badge = $("#spotlight-gap-badge");
    if (badge && finite(item.premiumPct)) {
      const isPrem = item.premiumPct > 0;
      badge.className = `spotlight-gap-badge ${isPrem ? "is-premium" : "is-discount"}`;
      const label = t(isPrem ? "marketPremium" : "marketDiscount");
      const sign = isPrem ? "+" : item.premiumPct < 0 ? "−" : "";
      badge.textContent = `${label} ${sign}${fmtNum(Math.abs(item.premiumPct), 1)}%`;
    }

    const cta = $("#spotlight-cta");
    if (cta) {
      const priceParam = finite(item.price) ? `&mktPrice=${encodeURIComponent(item.price)}` : "";
      cta.href = `./workbench/?ticker=${encodeURIComponent(item.company.ticker)}${priceParam}#valuation`;
    }

    $$("#hero-spotlight-tabs .jpm-tab").forEach((btn, idx) => {
      const active = idx === galleryState.spotlightIndex;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-selected", String(active));
    });
  };

  if (animate && stageBody && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    stageBody.classList.add("is-switching");
    setTimeout(() => {
      applyContent();
      stageBody.classList.remove("is-switching");
    }, 140);
  } else {
    applyContent();
  }
}

function restartSpotlightAutoCycle() {
  if (galleryState.spotlightTimer) clearInterval(galleryState.spotlightTimer);
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  galleryState.spotlightTimer = setInterval(() => {
    if (galleryState.spotlightPaused || document.hidden || galleryState.spotlightItems.length < 2) return;
    galleryState.spotlightIndex = (galleryState.spotlightIndex + 1) % galleryState.spotlightItems.length;
    renderActiveSpotlight(true);
  }, 5500);
}

async function loadCompaniesAndSpotlight() {
  try {
    const [indexRes, pulseRes] = await Promise.all([
      fetch("./data/companies.json"),
      fetch("./data/market-pulse.json").catch(() => null)
    ]);
    if (!indexRes.ok) return;
    const indexData = await indexRes.json();
    const pulseData = pulseRes && pulseRes.ok ? await pulseRes.json() : null;

    galleryState.liveCompanies = (indexData.companies || []).filter((c) => c.status === "live" && c.dataPath);
    renderHall01Cards();

    const items = await Promise.all(galleryState.liveCompanies.map(async (company) => {
      try {
        const cleanPath = String(company.dataPath).replace(/^\.\.\//, "./");
        const res = await fetch(cleanPath);
        if (!res.ok) throw new Error("fetch failed");
        const data = await res.json();
        const baseValue = runDCF(buildDcfInput(data)).perShareHkd;
        const quote = pulseData?.equities?.[company.ticker];
        const price = finite(quote?.price) && quote.price > 0
          ? quote.price
          : data.meta.latestMarketSnapshot?.referenceSharePriceHkd;
        const currency = quote?.currency || data.meta.tradingCurrency || "HKD";
        const premiumPct = finite(price) && finite(baseValue) && baseValue > 0 ? (price / baseValue - 1) * 100 : null;
        return {
          company,
          price,
          baseValue,
          currency,
          premiumPct,
          standard: data.meta.accountingStandard || "IFRS"
        };
      } catch (_) {
        return { company, price: null, baseValue: null, currency: "HKD", premiumPct: null, standard: "IFRS" };
      }
    }));

    galleryState.spotlightItems = items;
    renderSpotlightTabs();
    renderActiveSpotlight(false);
    restartSpotlightAutoCycle();
    if (window.ScrollTrigger) window.ScrollTrigger.refresh();
  } catch (_) {
    // static HTML fallback stays visible
  }
}

/* ==========================================================================
   2. Theme State Machine, Topbar Hall Pill Dropdown & Left Spine Sync
   ========================================================================== */
function activateHall(section) {
  if (!section) return;
  const hall = section.dataset.hall || "00";
  const theme = section.dataset.hallTheme || "lobby";
  const pillKey = section.dataset.hallPill || "hallPill00";

  galleryState.activeHall = hall;
  galleryState.activeTheme = theme;
  galleryState.activePillKey = pillKey;

  document.body.dataset.theme = theme;
  const pillText = $("#hall-pill-text");
  if (pillText) pillText.textContent = t(pillKey);

  $$("[data-spine-node]").forEach((node) => {
    node.classList.toggle("is-active", node.dataset.spineNode === hall);
  });
  $$("[data-hall-jump]").forEach((node) => {
    node.classList.toggle("is-active", node.dataset.hallJump === hall);
  });
}

function setupHallQuickMenu() {
  const pillBtn = $("#hall-status-pill");
  const menu = $("#hall-quick-menu");
  if (!pillBtn || !menu) return;

  const closeMenu = () => {
    menu.hidden = true;
    pillBtn.setAttribute("aria-expanded", "false");
  };

  pillBtn.addEventListener("click", (event) => {
    event.stopPropagation();
    const nextOpen = menu.hidden;
    menu.hidden = !nextOpen;
    pillBtn.setAttribute("aria-expanded", String(nextOpen));
  });

  menu.addEventListener("click", (event) => {
    if (event.target.closest("a")) closeMenu();
  });

  document.addEventListener("click", (event) => {
    if (!menu.hidden && !event.target.closest(".hall-pill-wrap")) closeMenu();
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !menu.hidden) closeMenu();
  });
}

/* ==========================================================================
   3. Progressive-Enhancement GSAP + ScrollTrigger (with IO Fallback)
   ========================================================================== */
function setupScrollChoreography() {
  const sections = $$(".hall-section");
  if (!sections.length) return;

  const hasGSAP = typeof window.gsap !== "undefined" && typeof window.ScrollTrigger !== "undefined";
  if (hasGSAP) {
    const { gsap, ScrollTrigger } = window;
    gsap.registerPlugin(ScrollTrigger);

    // Theme triggers top-to-bottom in exact page order
    sections.forEach((section) => {
      ScrollTrigger.create({
        trigger: section,
        start: "top 52%",
        end: "bottom 48%",
        onEnter: () => activateHall(section),
        onEnterBack: () => activateHall(section)
      });
    });

    // Continuous left spine scaleY progress bar
    const progressBar = $("#spine-progress-bar");
    if (progressBar) {
      gsap.to(progressBar, {
        scaleY: 1,
        ease: "none",
        scrollTrigger: {
          trigger: document.documentElement,
          start: "top top",
          end: "max",
          scrub: 0.2
        }
      });
    }

    // Accessible motion-guarded reveal via gsap.matchMedia()
    const mm = gsap.matchMedia();
    mm.add("(prefers-reduced-motion: no-preference)", () => {
      sections.forEach((section) => {
        const targets = section.querySelectorAll("[data-gsap-reveal]");
        if (!targets.length) return;
        gsap.from(targets, {
          y: 22,
          opacity: 0,
          duration: 0.65,
          stagger: 0.08,
          ease: "power2.out",
          clearProps: "transform,opacity",
          scrollTrigger: {
            trigger: section,
            start: "top 82%",
            once: true
          }
        });
      });
    });
    return;
  }

  // Native IntersectionObserver fallback if GSAP script is unavailable
  const observer = new IntersectionObserver((entries) => {
    const active = entries
      .filter((e) => e.isIntersecting)
      .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0];
    if (active) activateHall(active.target);
  }, { threshold: [0.25, 0.55] });
  sections.forEach((s) => observer.observe(s));
}

/* ==========================================================================
   4. Hall 04 8-Bit Pixel Sparks (Strictly Scoped to Cyber Theme + Pointer)
   ========================================================================== */
function setupCyberSparks() {
  const canHover = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!canHover || reduced) return;

  $$("[data-cyber-spark]").forEach((card) => {
    card.addEventListener("mouseenter", () => {
      if (document.body.dataset.theme !== "cyber" || window.innerWidth < 900) return;
      for (let i = 0; i < 9; i += 1) {
        const spark = document.createElement("span");
        spark.className = "cyber-pixel-spark";
        const isCyan = Math.random() > 0.45;
        spark.style.background = isCyan ? "#00F0FF" : "#FF2A85";
        spark.style.left = `${12 + Math.random() * 76}%`;
        spark.style.bottom = `${8 + Math.random() * 28}px`;
        spark.style.setProperty("--dx", `${(Math.random() - 0.5) * 44}px`);
        spark.style.setProperty("--dy", `${-20 - Math.random() * 34}px`);
        spark.addEventListener("animationend", () => spark.remove(), { once: true });
        card.appendChild(spark);
      }
    });
  });
}

/* ==========================================================================
   5. Event Listeners & Boot
   ========================================================================== */
$("#hero-spotlight-tabs")?.addEventListener("click", (event) => {
  const tab = event.target.closest("[data-spotlight-idx]");
  if (!tab) return;
  const idx = Number(tab.dataset.spotlightIdx);
  if (Number.isInteger(idx) && idx >= 0 && idx < galleryState.spotlightItems.length) {
    galleryState.spotlightIndex = idx;
    renderActiveSpotlight(true);
    restartSpotlightAutoCycle();
  }
});

const heroStage = $(".jpm-hero-stage");
if (heroStage) {
  heroStage.addEventListener("mouseenter", () => { galleryState.spotlightPaused = true; });
  heroStage.addEventListener("mouseleave", () => { galleryState.spotlightPaused = false; });
  heroStage.addEventListener("focusin", () => { galleryState.spotlightPaused = true; });
  heroStage.addEventListener("focusout", () => { galleryState.spotlightPaused = false; });
}

document.addEventListener("cool01:language", () => {
  const pillText = $("#hall-pill-text");
  if (pillText) pillText.textContent = t(galleryState.activePillKey);
  renderHall01Cards();
  renderSpotlightTabs();
  renderActiveSpotlight(false);
});

setupHallQuickMenu();
setupCyberSparks();
loadCompaniesAndSpotlight();

if (document.readyState === "complete") {
  setupScrollChoreography();
} else {
  window.addEventListener("load", setupScrollChoreography, { once: true });
}
