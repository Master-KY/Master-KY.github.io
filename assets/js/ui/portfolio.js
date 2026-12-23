import { initI18n, localize, t, tr } from "./i18n.js";

const $ = (sel) => document.querySelector(sel);
const esc = (val) => String(val ?? "").replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));

export const COOL_LABS_LIVE_URL = "";

let activeModalKey = null;
let activeEpisode = "ep1";
let activeActIndex = 0;
let isAutoPlaying = false;
let autoPlayTimer = null;

const EPISODE_LINKS = {
  ep1: { href: "./workbench/?ticker=9992.HK#behavior", toolHref: "./vault/#profit", labelKey: "epSandboxJump" },
  ep2: { href: "./workbench/?ticker=0005.HK#forensics", toolHref: "./vault/#profit", labelKey: "epSandboxJump" },
  ep3: { href: "./workbench/?ticker=6862.HK#financials", toolHref: "./tools/#breakeven", labelKey: "epSandboxJump" }
};

const STORYBOARDS = {
  ep1: {
    code: "EP.01 · 9992.HK",
    shortTab: { zh: "EP.01 盲盒毛利拆解", en: "EP.01 Blind-Box Margin" },
    acts: [
      {
        kicker: { zh: "第一幕 · 商业定价悬念", en: "ACT I · PRICING MYSTERY" },
        title: { zh: "69 元盲盒，毛利率三年跃升 9.3 个百分点", en: "How a $9 blind box expanded gross margin by +9.3pp" },
        body: {
          zh: "泡泡玛特整体毛利率由 FY2022 的 57.5% 一路抬升至 FY2024 的 66.8%，跨越传统玩具制造区间，逼近高端消费品牌水平。",
          en: "Pop Mart's gross margin climbed from 57.5% in FY2022 to 66.8% in FY2024—leaving traditional toy manufacturing behind and approaching luxury retail."
        },
        bars: [
          { label: "FY2022", val: "57.5%", pct: 64, tone: "muted" },
          { label: "FY2023", val: "61.3%", pct: 76, tone: "cobalt" },
          { label: "FY2024", val: "66.8%", pct: 94, tone: "crimson" }
        ]
      },
      {
        kicker: { zh: "第二幕 · 核心利润引擎", en: "ACT II · MARGIN ENGINE" },
        title: { zh: "自主 IP 定价权 × 港澳台及海外高溢价渠道", en: "Proprietary IP mix × higher-priced overseas retail" },
        body: {
          zh: "无需向外部版权方支付高额分成，叠加海外直营门店终端售价较内地具备显著溢价，海外收入占比跃升直接拉阔了集团毛利空间。",
          en: "Owning proprietary IPs avoids heavy licensing royalties, while overseas retail pricing carries a structural premium that lifts blended gross margin."
        },
        bars: [
          { label: "自主/独家 IP", val: "核心护城河", pct: 88, tone: "teal" },
          { label: "海外收入扩张", val: "高毛利增量", pct: 92, tone: "crimson" },
          { label: "会员复购粘性", val: "高频连带", pct: 78, tone: "cobalt" }
        ]
      },
      {
        kicker: { zh: "第三幕 · 现金流还原核验", en: "ACT III · LEASE-ADJUSTED CASH" },
        title: { zh: "扣回 IFRS 16 门店租金后，利润含金量依然扎实", en: "Earnings remain backed by cash after deducting store rent" },
        body: {
          zh: "零售直营店在 IFRS 16 下会把固定房租计入筹资现金流；我们将租赁本息全额从经营现金流扣回后，真实现金转化率仍大于 1.0x。",
          en: "Under IFRS 16, store rent shifts out of operating cash flow. Even after deducting full lease principal and interest, real cash conversion stays above 1.0x."
        },
        bars: [
          { label: "IFRS 账面净利", val: "1.00x 基准", pct: 66, tone: "muted" },
          { label: "扣租金后真 OCF", val: ">1.2x 充沛", pct: 88, tone: "teal" },
          { label: "有息负债压力", val: "净现金底座", pct: 92, tone: "cobalt" }
        ]
      },
      {
        kicker: { zh: "第四幕 · 财报排雷边界", en: "ACT IV · FORENSIC WATCHPOINT" },
        title: { zh: "5 绿 1 黄：唯一黄灯在于头部单一 IP 集中度", en: "5 Green, 1 Yellow: single-IP concentration at 23.3%" },
        body: {
          zh: "FY2024 第一大 IP 收入占比升至 23.3%（跨过 20% 审慎观察线）。估值推演不能线性外推峰值增速，需跟踪多 IP 梯队接力表现。",
          en: "Top-1 IP revenue share reached 23.3% in FY2024 (above our 20% watch threshold). Valuation requires monitoring multi-IP durability rather than extrapolating peak growth."
        },
        bars: [
          { label: "审慎观察线", val: "20.0%", pct: 68, tone: "muted" },
          { label: "Top 1 IP 占比", val: "23.3% 黄灯", pct: 82, tone: "amber" },
          { label: "言行核验得分", val: "91.7 / 100", pct: 91, tone: "teal" }
        ]
      }
    ]
  },
  ep2: {
    code: "EP.02 · CASH & ACCRUALS",
    shortTab: { zh: "EP.02 利润与现金温差", en: "EP.02 Profit vs. Cash" },
    acts: [
      {
        kicker: { zh: "第一幕 · 常见财务错觉", en: "ACT I · THE ACCRUAL ILLUSION" },
        title: { zh: "损益表上的净利润，并不等于账户里可支配的真现金", en: "Reported net profit does not equal spendable cash" },
        body: {
          zh: "权责发生制下，商品发出开票即可确认收入与利润；若下游回款拉长或存货积压，账面盈利虽高，经营现金流却可能原地踏步。",
          en: "Under accrual accounting, revenue is booked upon delivery. Rising receivables or inventory can inflate reported earnings while operating cash lags behind."
        },
        bars: [
          { label: "现金奶牛标准", val: "OCF/NI ≥ 1.1x", pct: 92, tone: "teal" },
          { label: "稳健匹配区间", val: "0.85x – 1.1x", pct: 74, tone: "cobalt" },
          { label: "应收存货预警", val: "OCF/NI < 0.85x", pct: 44, tone: "crimson" }
        ]
      },
      {
        kicker: { zh: "第二幕 · 科技股排雷视角", en: "ACT II · TECH & SEMI CHECK" },
        title: { zh: "还原股份支付薪酬（SBC）与表外长期采购锁单", en: "Adjusting for stock-based compensation and supply locks" },
        body: {
          zh: "部分科技公司在 Non-GAAP 利润中剔除员工发股费用（SBC），但发股真实稀释股东权益；扣除 SBC 后才能看清归属股东的真实自由现金流。",
          en: "Non-GAAP earnings often exclude stock-based compensation (SBC), yet equity grants dilute shareholders. Deducting SBC reveals true owner free cash flow."
        },
        bars: [
          { label: "NVDA 官方 FCF", val: "US$96.6B", pct: 90, tone: "teal" },
          { label: "扣 SBC 现金转化", val: "0.75x 黄灯", pct: 64, tone: "amber" },
          { label: "表外供应承诺", val: "1.52x COGS 红灯", pct: 94, tone: "crimson" }
        ]
      },
      {
        kicker: { zh: "第三幕 · 金融机构分轨视角", en: "ACT III · FINANCIAL REGIME" },
        title: { zh: "银行与保险不看商品毛利率，核心看拨备与资本充足率", en: "Banks and insurers run on capital cushions, not gross margin" },
        body: {
          zh: "银行吸收存款并发放贷款，不能与实体企业比较毛利率或净现金。审阅汇丰等银行年报时，需重点核对 Stage 3 不良贷款率与 CET1 资本缓冲。",
          en: "Customer deposits are bank liabilities, making corporate net-cash metrics meaningless. Instead, inspect Stage 3 credit provisions, RoTE bridges, and CET1 ratios."
        },
        bars: [
          { label: "HSBC 核心 RoTE", val: "17.2%", pct: 88, tone: "cobalt" },
          { label: "CET1 资本充足率", val: "14.9% 绿灯", pct: 82, tone: "teal" },
          { label: "信用成本观察", val: "39.7 bps 黄灯", pct: 58, tone: "amber" }
        ]
      },
      {
        kicker: { zh: "第四幕 · 跨市场统一标尺", en: "ACT IV · ONE CONSISTENT RULER" },
        title: { zh: "三表交叉印证：利润看质量，资产看安全垫", en: "Cross-check all three statements before valuing growth" },
        body: {
          zh: "在《百企财报数据库》中，我们将实体企业与金融机构严格分轨，并追踪连续 3–4 年现金含金量与健康分轨迹，快速筛出真复利标的。",
          en: "Our 118-company archive separates financial and non-financial regimes, pairing cash conversion with 3–4 year health trajectories to filter durable compounders."
        },
        bars: [
          { label: "入库跨市场标的", val: "118 家", pct: 92, tone: "cobalt" },
          { label: "经核验年度记录", val: "458 份年报", pct: 96, tone: "teal" },
          { label: "长期复利候选", val: "32 家入选", pct: 56, tone: "crimson" }
        ]
      }
    ]
  },
  ep3: {
    code: "EP.03 · 6862.HK",
    shortTab: { zh: "EP.03 门店保本杠杆", en: "EP.03 Store Breakeven" },
    acts: [
      {
        kicker: { zh: "第一幕 · 门店刚性成本", en: "ACT I · FIXED COST HURDLE" },
        title: { zh: "连锁餐饮的生死线：开门即锁死的租金与基础人工", en: "Fixed rent and base labor define a restaurant's survival line" },
        body: {
          zh: "每卖出一锅底料，先扣除食材可变成本得到“边际贡献”；每月累积的边际贡献必须先填平固定房租与底薪，剩余部分才是门店净利。",
          en: "Each table's bill minus ingredient cost yields contribution margin. Daily contribution must first cover fixed rent and base payroll before generating store profit."
        },
        bars: [
          { label: "食材可变成本", val: "~40.5% 营收", pct: 62, tone: "muted" },
          { label: "人工+租金刚性率", val: "35.3% 营收", pct: 56, tone: "cobalt" },
          { label: "单店边际贡献率", val: "59.5% 毛利空间", pct: 86, tone: "teal" }
        ]
      },
      {
        kicker: { zh: "第二幕 · 翻台率经营杠杆", en: "ACT II · OPERATING LEVERAGE" },
        title: { zh: "3.0 次保本线 vs 3.9 次实际翻台：利润的非线性放大", en: "3.0x breakeven vs. 3.9x actual table turns" },
        body: {
          zh: "当翻台率停留在 2.2x–2.8x 时门店陷入亏损；一旦跨过约 3.0x 盈亏平衡点升至 3.9x，固定租金已被摊薄，增量客流利润率显著放大。",
          en: "Below ~3.0x daily turns, rigid fixed costs overwhelm store margins. Once turns reach 3.9x, fixed costs are covered and incremental tables flow heavily to operating profit."
        },
        bars: [
          { label: "低迷期亏算模拟", val: "2.2x 亏损区", pct: 46, tone: "crimson" },
          { label: "单店盈亏平衡点", val: "~3.0x 保本线", pct: 66, tone: "amber" },
          { label: "海底捞 FY25 实际", val: "3.9x 盈利区", pct: 90, tone: "teal" }
        ]
      },
      {
        kicker: { zh: "第三幕 · 租赁还原自由现金流", en: "ACT III · REAL STORE FCF" },
        title: { zh: "还原门店租约本息后，FY25 真实自由现金流 RMB 29.5 亿", en: "RMB 2,953.5m lease-adjusted FCF in FY2025" },
        body: {
          zh: "我们将 IFRS 16 租赁偿付额全数扣回经营现金流（还原后 OCF RMB 4,640.4m），再扣减门店资本开支，核算出股东可自由支配现金流。",
          en: "Deducting IFRS 16 lease payments yields RMB 4,640.4m in lease-adjusted OCF, and RMB 2,953.5m in true free cash flow after capital expenditures."
        },
        bars: [
          { label: "租金还原后 OCF", val: "RMB 4,640m", pct: 92, tone: "cobalt" },
          { label: "真实自由现金流", val: "RMB 2,954m", pct: 74, tone: "teal" },
          { label: "现金含金量倍比", val: "1.15x 绿灯", pct: 84, tone: "teal" }
        ]
      },
      {
        kicker: { zh: "第四幕 · 资本配置体检", en: "ACT IV · PAYOUT DISCIPLINE" },
        title: { zh: "高比例分红回馈股东，同时留意 86.0% 派息率黄灯", en: "Generous dividends vs. 86.0% FCF payout watchpoint" },
        body: {
          zh: "扩张放缓期管理层将大量现金分红回馈股东，但当年宣派股息高于自由现金流产出时触发黄灯，需结合净现金储备评估分红可持续性。",
          en: "High dividend payouts reward shareholders in a mature store phase, though an 86.0% payout ratio triggers a yellow watch flag against annual FCF coverage."
        },
        bars: [
          { label: "净现金安全垫", val: "正净现金底座", pct: 82, tone: "teal" },
          { label: "当年宣派派息率", val: "86.0% 黄灯", pct: 86, tone: "amber" },
          { label: "口袋工具箱实测", val: "可自设租金推演", pct: 94, tone: "crimson" }
        ]
      }
    ]
  }
};

function stopAutoPlay() {
  isAutoPlaying = false;
  if (autoPlayTimer) {
    clearInterval(autoPlayTimer);
    autoPlayTimer = null;
  }
}

function startAutoPlay() {
  stopAutoPlay();
  isAutoPlaying = true;
  autoPlayTimer = setInterval(() => {
    const ep = STORYBOARDS[activeEpisode] || STORYBOARDS.ep1;
    activeActIndex = (activeActIndex + 1) % ep.acts.length;
    renderModalContent();
  }, 4800);
}

function syncCoolLabsLink() {
  const entry = $("#cool-labs-entry");
  if (!entry) return;
  if (COOL_LABS_LIVE_URL) {
    entry.href = COOL_LABS_LIVE_URL;
    entry.removeAttribute("data-open-modal");
  }
}

function buildStoryboardSvg(epCode, act, actIdx, totalActs) {
  const toneColors = {
    crimson: { fill: "#8F2B24", stroke: "#1E1B18", text: "#8F2B24" },
    cobalt: { fill: "rgba(43, 76, 126, 0.24)", stroke: "#2B4C7E", text: "#24426E" },
    teal: { fill: "rgba(31, 87, 75, 0.22)", stroke: "#1F574B", text: "#1F574B" },
    amber: { fill: "rgba(154, 91, 19, 0.22)", stroke: "#8C5612", text: "#7D460B" },
    muted: { fill: "rgba(30, 27, 24, 0.14)", stroke: "#5B5348", text: "#4A433A" }
  };
  const rowsSvg = act.bars.map((bar, i) => {
    const y = 52 + i * 34;
    const width = Math.max(24, Math.round((bar.pct / 100) * 238));
    const c = toneColors[bar.tone] || toneColors.cobalt;
    const labelText = localize(typeof bar.label === "string" ? { zh: bar.label, en: bar.label } : bar.label);
    const valText = localize(typeof bar.val === "string" ? { zh: bar.val, en: bar.val } : bar.val);
    return `
      <text x="26" y="${y + 13}" fill="#3A332B" font-size="11" font-weight="600">${esc(labelText)}</text>
      <rect x="136" y="${y}" width="244" height="17" rx="1.5" fill="rgba(30,27,24,0.07)"/>
      <rect x="136" y="${y}" width="${width}" height="17" rx="1.5" fill="${c.fill}" stroke="${c.stroke}" stroke-width="1.1"/>
      <text x="488" y="${y + 13}" text-anchor="end" fill="${c.text}" font-size="11.5" font-weight="700">${esc(valText)}</text>
    `;
  }).join("");

  return `<svg class="sb-plate-svg" viewBox="0 0 512 172" role="img" aria-label="${esc(localize(act.title))}">
    <rect x="1" y="1" width="510" height="170" fill="#F3E9D5" stroke="rgba(30,27,24,0.3)" stroke-width="1"/>
    <path d="M12 24 V12 H24 M488 12 H500 V24 M12 148 V160 H24 M488 160 H500 V148" fill="none" stroke="rgba(30,27,24,0.45)" stroke-width="1.3"/>
    <text x="26" y="28" fill="#8F2B24" font-size="10.5" font-weight="700" letter-spacing="1.1">${esc(epCode)} // FRAME 0${actIdx + 1} OF 0${totalActs}</text>
    <line x1="26" y1="37" x2="488" y2="37" stroke="rgba(30,27,24,0.18)" stroke-width="1"/>
    ${rowsSvg}
  </svg>`;
}

function renderModalContent() {
  if (!activeModalKey) return;
  const body = $("#modal-body");
  const primaryCta = $("#modal-primary-cta");
  const secondaryCta = $("#modal-secondary-cta");

  if (activeModalKey === "labs") {
    $("#modal-badge").textContent = t("modalLabsBadge");
    $("#modal-title").textContent = t("modalLabsTitle");
    $("#modal-intro").textContent = t("modalLabsIntro");
    body.innerHTML = `<ul class="modal-preview-list"><li class="is-highlighted"></li><li></li><li></li></ul>`;
    const items = body.querySelectorAll("li");
    items[0].textContent = t("modalLabsItem1");
    items[1].textContent = t("modalLabsItem2");
    items[2].textContent = t("modalLabsItem3");
    if (primaryCta) {
      primaryCta.href = "./tools/";
      primaryCta.textContent = t("heroSecondaryCta");
    }
    if (secondaryCta) {
      secondaryCta.href = "./workbench/";
      secondaryCta.removeAttribute("target");
      secondaryCta.textContent = t("s1Btn");
    }
    return;
  }

  if (activeModalKey === "s3" || activeModalKey === "vault") {
    $("#modal-badge").textContent = t("modalS3Badge");
    $("#modal-title").textContent = t("modalS3Title");
    $("#modal-intro").textContent = t("modalS3Intro");
    body.innerHTML = `<ul class="modal-preview-list"><li></li><li></li><li></li></ul>`;
    const items = body.querySelectorAll("li");
    items[0].textContent = t("modalS3Item1");
    items[1].textContent = t("modalS3Item2");
    items[2].textContent = t("modalS3Item3");
    if (primaryCta) {
      primaryCta.href = "./vault/";
      primaryCta.textContent = t("h2ModalBtn");
    }
    if (secondaryCta) {
      secondaryCta.href = "./workbench/#forensics";
      secondaryCta.removeAttribute("target");
      secondaryCta.textContent = t("s1Btn");
    }
    return;
  }

  if (activeModalKey === "s4" || activeModalKey === "video") {
    const epKey = STORYBOARDS[activeEpisode] ? activeEpisode : "ep1";
    activeEpisode = epKey;
    const ep = STORYBOARDS[epKey];
    const acts = ep.acts;
    if (activeActIndex < 0 || activeActIndex >= acts.length) activeActIndex = 0;
    const act = acts[activeActIndex];

    $("#modal-badge").textContent = t("modalS4Badge");
    $("#modal-title").textContent = t("modalS4Title");
    $("#modal-intro").textContent = t("modalS4Intro");

    const epTabsHtml = Object.entries(STORYBOARDS).map(([id, meta]) => {
      const isCurrent = id === epKey;
      return `<button type="button" class="sb-ep-tab${isCurrent ? " is-active" : ""}" data-sb-ep="${id}" aria-pressed="${isCurrent}">${esc(localize(meta.shortTab))}</button>`;
    }).join("");

    const progressHtml = acts.map((_, idx) => {
      const cls = idx === activeActIndex ? " is-active" : idx < activeActIndex ? " is-done" : "";
      return `<button type="button" class="sb-step-dot${cls}" data-sb-act="${idx}" aria-label="Act ${idx + 1}"><span>0${idx + 1}</span></button>`;
    }).join("");

    const playBtnLabel = isAutoPlaying
      ? tr("⏸ 暂停放映", "⏸ Pause")
      : tr("▶ 自动放映", "▶ Auto-Play");

    body.innerHTML = `
      <div class="sb-player">
        <div class="sb-ep-tabs" role="tablist">${epTabsHtml}</div>
        <div class="sb-progress-strip">${progressHtml}</div>
        <div class="sb-stage-card">
          ${buildStoryboardSvg(ep.code, act, activeActIndex, acts.length)}
          <div class="sb-act-copy">
            <span class="sb-act-kicker">${esc(localize(act.kicker))}</span>
            <h4 class="sb-act-title">${esc(localize(act.title))}</h4>
            <p class="sb-act-body">${esc(localize(act.body))}</p>
          </div>
        </div>
        <div class="sb-controls">
          <button type="button" class="sb-ctrl-btn" data-sb-nav="-1">${esc(tr("‹ 上一幕", "‹ Prev Act"))}</button>
          <button type="button" class="sb-ctrl-btn sb-ctrl-btn--play${isAutoPlaying ? " is-playing" : ""}" data-sb-toggle-play>${esc(playBtnLabel)}</button>
          <button type="button" class="sb-ctrl-btn" data-sb-nav="1">${esc(tr("下一幕 ›", "Next Act ›"))}</button>
        </div>
      </div>
    `;

    const targetMeta = EPISODE_LINKS[epKey] || EPISODE_LINKS.ep1;
    if (primaryCta) {
      primaryCta.href = targetMeta.href;
      primaryCta.textContent = t("epSandboxJump");
    }
    if (secondaryCta) {
      secondaryCta.href = targetMeta.toolHref || "./vault/";
      secondaryCta.removeAttribute("target");
      secondaryCta.textContent = epKey === "ep3" ? t("epToolJump") : t("h2ModalBtn");
    }
  }
}

function openModal(key, episode = null) {
  stopAutoPlay();
  activeModalKey = key;
  activeEpisode = episode && STORYBOARDS[episode] ? episode : "ep1";
  activeActIndex = 0;
  if (key === "s4" || key === "video") {
    startAutoPlay();
  }
  renderModalContent();
  $("#series-modal-backdrop").hidden = false;
  document.body.classList.add("nav-open");
}

function closeModal() {
  stopAutoPlay();
  activeModalKey = null;
  $("#series-modal-backdrop").hidden = true;
  document.body.classList.remove("nav-open");
}

document.addEventListener("click", (event) => {
  const openBtn = event.target.closest("[data-open-modal]");
  if (openBtn) {
    event.preventDefault();
    openModal(openBtn.dataset.openModal, openBtn.dataset.episode || null);
    return;
  }
  const epTab = event.target.closest("[data-sb-ep]");
  if (epTab && activeModalKey) {
    activeEpisode = epTab.dataset.sbEp;
    activeActIndex = 0;
    renderModalContent();
    return;
  }
  const actBtn = event.target.closest("[data-sb-act]");
  if (actBtn && activeModalKey) {
    stopAutoPlay();
    activeActIndex = Number(actBtn.dataset.sbAct) || 0;
    renderModalContent();
    return;
  }
  const navBtn = event.target.closest("[data-sb-nav]");
  if (navBtn && activeModalKey) {
    stopAutoPlay();
    const ep = STORYBOARDS[activeEpisode] || STORYBOARDS.ep1;
    const step = Number(navBtn.dataset.sbNav) || 1;
    activeActIndex = (activeActIndex + step + ep.acts.length) % ep.acts.length;
    renderModalContent();
    return;
  }
  if (event.target.closest("[data-sb-toggle-play]") && activeModalKey) {
    if (isAutoPlaying) stopAutoPlay();
    else startAutoPlay();
    renderModalContent();
    return;
  }
  if (event.target.id === "series-modal-backdrop" || event.target.closest("#modal-close")) {
    closeModal();
  }
});

document.addEventListener("keydown", (event) => {
  if (!activeModalKey) return;
  if (event.key === "Escape") {
    closeModal();
    return;
  }
  if ((activeModalKey === "s4" || activeModalKey === "video") && (event.key === "ArrowRight" || event.key === "ArrowLeft")) {
    stopAutoPlay();
    const ep = STORYBOARDS[activeEpisode] || STORYBOARDS.ep1;
    const step = event.key === "ArrowRight" ? 1 : -1;
    activeActIndex = (activeActIndex + step + ep.acts.length) % ep.acts.length;
    renderModalContent();
  }
});

document.addEventListener("cool01:language", () => {
  if (activeModalKey) renderModalContent();
});

syncCoolLabsLink();
initI18n();
