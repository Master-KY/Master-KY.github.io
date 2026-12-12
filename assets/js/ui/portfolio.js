import { initI18n, t } from "./i18n.js";

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => [...document.querySelectorAll(sel)];

let activeCategory = "all";
let activeModalKey = null;
let simChoice = null;

function applyCategoryFilter(category) {
  activeCategory = category;
  $$("#category-filters button").forEach((btn) => {
    btn.classList.toggle("is-active", btn.dataset.category === category);
  });
  $$(".folder-card").forEach((card) => {
    const match = category === "all" || card.dataset.seriesCat === category;
    card.hidden = !match;
  });
}

function renderModalContent() {
  if (!activeModalKey) return;
  const body = $("#modal-body");

  if (activeModalKey === "s2") {
    $("#modal-badge").textContent = t("modalS2Badge");
    $("#modal-title").textContent = t("modalS2Title");
    $("#modal-intro").textContent = t("modalS2Intro");
    const outcomeText = simChoice === "A" ? t("modalS2ResultA") : simChoice === "B" ? t("modalS2ResultB") : "";
    body.innerHTML = `
      <div class="sim-choices">
        <button type="button" class="sim-choice-btn ${simChoice === "A" ? "is-selected" : ""}" data-sim-pick="A"></button>
        <button type="button" class="sim-choice-btn ${simChoice === "B" ? "is-selected" : ""}" data-sim-pick="B"></button>
      </div>
      ${outcomeText ? `<div class="sim-outcome"></div>` : ""}
    `;
    const btns = body.querySelectorAll("[data-sim-pick]");
    btns[0].textContent = t("modalS2ChoiceA");
    btns[1].textContent = t("modalS2ChoiceB");
    if (outcomeText) {
      body.querySelector(".sim-outcome").textContent = outcomeText;
    }
    return;
  }

  if (activeModalKey === "s3") {
    $("#modal-badge").textContent = t("modalS3Badge");
    $("#modal-title").textContent = t("modalS3Title");
    $("#modal-intro").textContent = t("modalS3Intro");
    body.innerHTML = `<ul class="modal-preview-list"><li></li><li></li><li></li></ul>`;
    const items = body.querySelectorAll("li");
    items[0].textContent = t("modalS3Item1");
    items[1].textContent = t("modalS3Item2");
    items[2].textContent = t("modalS3Item3");
    return;
  }

  if (activeModalKey === "s4") {
    $("#modal-badge").textContent = t("modalS4Badge");
    $("#modal-title").textContent = t("modalS4Title");
    $("#modal-intro").textContent = t("modalS4Intro");
    body.innerHTML = `<ul class="modal-preview-list"><li></li><li></li><li></li></ul>`;
    const items = body.querySelectorAll("li");
    items[0].textContent = t("modalS4Item1");
    items[1].textContent = t("modalS4Item2");
    items[2].textContent = t("modalS4Item3");
  }
}

function openModal(key) {
  activeModalKey = key;
  if (key === "s2" && !simChoice) simChoice = "A";
  renderModalContent();
  $("#series-modal-backdrop").hidden = false;
  document.body.classList.add("nav-open");
}

function closeModal() {
  activeModalKey = null;
  $("#series-modal-backdrop").hidden = true;
  document.body.classList.remove("nav-open");
}

$("#category-filters")?.addEventListener("click", (event) => {
  const btn = event.target.closest("[data-category]");
  if (btn) applyCategoryFilter(btn.dataset.category);
});

document.addEventListener("click", (event) => {
  const openBtn = event.target.closest("[data-open-modal]");
  if (openBtn) {
    openModal(openBtn.dataset.openModal);
    return;
  }
  const simBtn = event.target.closest("[data-sim-pick]");
  if (simBtn) {
    simChoice = simBtn.dataset.simPick;
    renderModalContent();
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

initI18n();
