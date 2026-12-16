import { initI18n, t } from "./i18n.js";

const $ = (sel) => document.querySelector(sel);

// Reserved 1-line live URL hook for Cool 02 / Cool 03 standalone apps (when empty, opens roadmap modal)
export const COOL_LABS_LIVE_URL = "";

let activeModalKey = null;
let activeEpisode = null;

const EPISODE_LINKS = {
  ep1: { href: "./workbench/?ticker=9992.HK#behavior", labelKey: "epSandboxJump" },
  ep2: { href: "./workbench/?ticker=0005.HK#forensics", labelKey: "epSandboxJump" },
  ep3: { href: "./workbench/?ticker=6862.HK#financials", toolHref: "./tools/#breakeven", labelKey: "epSandboxJump" }
};

function syncCoolLabsLink() {
  const entry = $("#cool-labs-entry");
  if (!entry) return;
  if (COOL_LABS_LIVE_URL) {
    entry.href = COOL_LABS_LIVE_URL;
    entry.removeAttribute("data-open-modal");
  }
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
      primaryCta.href = "./workbench/#forensics";
      primaryCta.textContent = t("s1Btn");
    }
    if (secondaryCta) {
      secondaryCta.href = "https://www.linkedin.com/in/hugh-hon";
      secondaryCta.target = "_blank";
      secondaryCta.textContent = "LinkedIn ↗";
    }
    return;
  }

  if (activeModalKey === "s4" || activeModalKey === "video") {
    $("#modal-badge").textContent = t("modalS4Badge");
    $("#modal-title").textContent = t("modalS4Title");
    $("#modal-intro").textContent = t("modalS4Intro");
    const epKeys = [
      { id: "ep1", textKey: "modalS4Item1" },
      { id: "ep2", textKey: "modalS4Item2" },
      { id: "ep3", textKey: "modalS4Item3" }
    ];
    body.innerHTML = `<ul class="modal-preview-list">${epKeys.map((ep) => {
      const highlighted = activeEpisode === ep.id ? " is-highlighted" : "";
      return `<li class="${highlighted}" data-ep-row="${ep.id}"><p class="modal-ep-copy"></p><a class="modal-ep-jump" href="${EPISODE_LINKS[ep.id].href}"></a></li>`;
    }).join("")}</ul>`;

    epKeys.forEach((ep) => {
      const row = body.querySelector(`[data-ep-row="${ep.id}"]`);
      row.querySelector(".modal-ep-copy").textContent = t(ep.textKey);
      row.querySelector(".modal-ep-jump").textContent = t(EPISODE_LINKS[ep.id].labelKey);
    });

    const targetMeta = activeEpisode && EPISODE_LINKS[activeEpisode] ? EPISODE_LINKS[activeEpisode] : EPISODE_LINKS.ep1;
    if (primaryCta) {
      primaryCta.href = targetMeta.href;
      primaryCta.textContent = t("epSandboxJump");
    }
    if (secondaryCta) {
      if (targetMeta.toolHref) {
        secondaryCta.href = targetMeta.toolHref;
        secondaryCta.removeAttribute("target");
        secondaryCta.textContent = t("epToolJump");
      } else {
        secondaryCta.href = "https://www.linkedin.com/in/hugh-hon";
        secondaryCta.target = "_blank";
        secondaryCta.textContent = "LinkedIn ↗";
      }
    }
  }
}

function openModal(key, episode = null) {
  activeModalKey = key;
  activeEpisode = episode;
  renderModalContent();
  $("#series-modal-backdrop").hidden = false;
  document.body.classList.add("nav-open");
}

function closeModal() {
  activeModalKey = null;
  activeEpisode = null;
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
  if (event.target.id === "series-modal-backdrop" || event.target.closest("#modal-close")) {
    closeModal();
  }
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && activeModalKey) closeModal();
});

document.addEventListener("cool01:language", () => {
  if (activeModalKey) renderModalContent();
});

syncCoolLabsLink();
initI18n();
