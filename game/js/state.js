// ============================================================================
// 《城市之王 · King of the City》 v2.0 — Game Database & Persistent Save State
// 18 Real HK Districts · 54 Plots · 4-Act Progression · Rival Trophies · Bubbles
// ============================================================================

export const SAVE_KEY = "cool01-city-king-save-v2";
export const INITIAL_CASH = 180000;
export const INITIAL_REPUTATION = 78;
export const MAX_SAVE_CODE_BYTES = 65_536;
const DANGEROUS_KEYS = new Set(["__proto__", "constructor", "prototype"]);
const VALID_TABS = new Set(["map", "managers", "universities", "leaderboard", "wardrobe"]);
const VALID_RARITIES = new Set(["R", "SR", "SSR", "MYTHIC"]);
const VALID_TONES = new Set(["info", "good", "warn", "gold"]);

export const DB = {
  mapViewBox: { width: 1100, height: 760 },
  unlockActs: [],
  unlockActsByNum: new Map(),
  districts: [],
  districtsById: new Map(),
  plots: [],
  plotsById: new Map(),
  plotsByDistrict: new Map(),
  geo: null,
  geoDistrictsById: new Map(),
  shenzhenBackdrop: [],
  borderPorts: [],
  arteries: [],
  operatingStrategies: [],
  strategiesById: new Map(),
  shopTypes: [],
  shopTypesById: new Map(),
  namePool: { surnames: [], nicknames: [] },
  traits: [],
  traitsById: new Map(),
  gachaTraitsByRarity: { R: [], SR: [], SSR: [] },
  universities: [],
  unisById: new Map(),
  rivals: [],
  rivalsById: new Map(),
  dailyEnvironments: [],
  envsById: new Map(),
  interactiveEvents: [],
  eventsById: new Map(),
  newsTicker: []
};

export let STATE = null;

export function initDatabase(raw) {
  const { geoData, districtsData, shopsData, managersData, rivalsData, eventsData } = raw;

  DB.geo = geoData || {};
  DB.mapViewBox = districtsData.mapViewBox || geoData?.mapViewBox || { width: 1100, height: 760 };
  DB.shenzhenBackdrop = geoData?.shenzhenBackdrop || [];
  DB.borderPorts = geoData?.borderPorts || [];
  DB.arteries = geoData?.arteries || [];
  DB.geoDistrictsById = new Map((geoData?.districts || []).map((g) => [g.id, g]));

  DB.unlockActs = [...(districtsData.unlockActs || [])].sort((a, b) => a.act - b.act);
  DB.unlockActsByNum = new Map(DB.unlockActs.map((a) => [a.act, a]));

  DB.districts = districtsData.districts || [];
  DB.districtsById = new Map(DB.districts.map((d) => [d.id, d]));

  DB.plots = districtsData.plots || [];
  DB.plotsById = new Map(DB.plots.map((p) => [p.id, p]));
  DB.plotsByDistrict = new Map();
  for (const d of DB.districts) {
    DB.plotsByDistrict.set(d.id, []);
  }
  for (const p of DB.plots) {
    if (!DB.plotsByDistrict.has(p.districtId)) {
      DB.plotsByDistrict.set(p.districtId, []);
    }
    DB.plotsByDistrict.get(p.districtId).push(p);
  }

  DB.operatingStrategies = shopsData.operatingStrategies || [];
  DB.strategiesById = new Map(DB.operatingStrategies.map((st) => [st.id, st]));

  DB.shopTypes = shopsData.shopTypes || [];
  DB.shopTypesById = new Map(DB.shopTypes.map((s) => [s.id, s]));

  DB.namePool = managersData.namePool || { surnames: [], nicknames: [] };
  DB.traits = managersData.traits || [];
  DB.traitsById = new Map(DB.traits.map((t) => [t.id, t]));
  DB.gachaTraitsByRarity = { R: [], SR: [], SSR: [] };
  for (const t of DB.traits) {
    if (t.inGachaPool && DB.gachaTraitsByRarity[t.rarity]) {
      DB.gachaTraitsByRarity[t.rarity].push(t);
    }
  }

  DB.universities = managersData.universities || [];
  DB.unisById = new Map(DB.universities.map((u) => [u.id, u]));

  DB.rivals = [...(rivalsData.rivals || [])].sort((a, b) => a.initialRank - b.initialRank);
  DB.rivalsById = new Map(DB.rivals.map((r) => [r.id, r]));

  DB.dailyEnvironments = eventsData.dailyEnvironments || [];
  DB.envsById = new Map(DB.dailyEnvironments.map((e) => [e.id, e]));
  DB.interactiveEvents = eventsData.interactiveEvents || [];
  DB.eventsById = new Map(DB.interactiveEvents.map((ev) => [ev.id, ev]));
  DB.newsTicker = eventsData.newsTicker || [];
}

export function createFreshState() {
  const uniCooldowns = {};
  for (const u of DB.universities) {
    uniCooldowns[u.id] = 0;
  }
  return {
    version: 2,
    day: 1,
    cash: INITIAL_CASH,
    reputation: INITIAL_REPUTATION,
    speed: 0,
    unlockedAct: 1,
    selectedPlotId: "p01",
    selectedDistrictId: "all",
    activeTab: "map",
    currentEnvId: "sunny_normal",
    stores: {}, // plotId -> store object
    managers: [],
    gachaPool: [],
    gachaRefreshCountToday: 0,
    nextManagerSeq: 1,
    nextBubbleSeq: 1,
    activeBubbles: [], // non-blocking map & side-queue bubbles
    eventCooldowns: {}, // eventId -> remaining days
    uniProgress: {
      opsFloor: 0,
      prFloor: 0,
      luckFloor: 0,
      ssrBonusPct: 0,
      lecturesCount: 0,
      cooldowns: uniCooldowns
    },
    monopolies: {}, // districtId -> true
    overtakenRivals: {}, // rivalId -> true
    kingCrowned: false,
    autoRestockToastShown: false,
    hqButlerToastShown: false,
    chainDebuff: {
      daysLeft: 0,
      mult: 1.0
    },
    triggeredOneTimeEvents: {},
    lastEventDay: 0,
    lastDayProfit: 0,
    lastDayRevenue: 0,
    liveFeed: []
  };
}

function stripDangerousKeys(value, depth = 0) {
  if (depth > 32 || value === null || value === undefined) return value;
  const t = typeof value;
  if (t === "string" || t === "number" || t === "boolean") return value;
  if (t !== "object") return undefined;
  if (Array.isArray(value)) {
    return value.map((item) => stripDangerousKeys(item, depth + 1));
  }
  const clean = {};
  for (const key of Object.keys(value)) {
    if (DANGEROUS_KEYS.has(key)) continue;
    clean[key] = stripDangerousKeys(value[key], depth + 1);
  }
  return clean;
}

function clampFinite(value, min, max, fallback) {
  if (typeof value !== "number" || !Number.isFinite(value)) return fallback;
  return Math.min(max, Math.max(min, value));
}

function clampInt(value, min, max, fallback) {
  if (typeof value !== "number" || !Number.isFinite(value)) return fallback;
  return Math.min(max, Math.max(min, Math.trunc(value)));
}

function safeStr(value, maxLen = 120) {
  if (typeof value !== "string") return "";
  return value.slice(0, maxLen);
}

function safeTrilingual(value, fallback = null) {
  if (!value || typeof value !== "object" || Array.isArray(value)) return fallback;
  const sc = safeStr(value.sc, 200);
  const tc = safeStr(value.tc, 200);
  const en = safeStr(value.en, 200);
  if (!sc && !tc && !en) return fallback;
  return { sc: sc || tc || en, tc: tc || sc || en, en: en || sc || tc };
}

export function hydrateState(rawLoaded) {
  const fresh = createFreshState();
  if (!rawLoaded || typeof rawLoaded !== "object" || Array.isArray(rawLoaded)) {
    return fresh;
  }
  const loaded = stripDangerousKeys(rawLoaded);
  if (!loaded || typeof loaded !== "object" || Array.isArray(loaded)) {
    return fresh;
  }
  try {
    const encodedBytes = new TextEncoder().encode(JSON.stringify(loaded)).length;
    if (encodedBytes > MAX_SAVE_CODE_BYTES) {
      return fresh;
    }
  } catch (_) {
    return fresh;
  }

  const uniCooldowns = { ...fresh.uniProgress.cooldowns };
  if (loaded.uniProgress?.cooldowns && typeof loaded.uniProgress.cooldowns === "object") {
    for (const u of DB.universities) {
      if (Object.hasOwn(loaded.uniProgress.cooldowns, u.id)) {
        uniCooldowns[u.id] = clampInt(loaded.uniProgress.cooldowns[u.id], 0, 365, 0);
      }
    }
  }

  const merged = {
    ...fresh,
    version: 2,
    day: clampInt(loaded.day, 1, 1_000_000, fresh.day),
    cash: clampFinite(loaded.cash, -1e12, 1e15, fresh.cash),
    reputation: clampFinite(loaded.reputation, 0, 100, fresh.reputation),
    speed: 0, // Always boot paused so events/stock don't ambush player on reload
    unlockedAct: clampInt(loaded.unlockedAct, 1, 4, fresh.unlockedAct),
    selectedPlotId: typeof loaded.selectedPlotId === "string" && DB.plotsById.has(loaded.selectedPlotId)
      ? loaded.selectedPlotId
      : (DB.plots[0]?.id || fresh.selectedPlotId),
    selectedDistrictId: loaded.selectedDistrictId === "all" || (typeof loaded.selectedDistrictId === "string" && DB.districtsById.has(loaded.selectedDistrictId))
      ? loaded.selectedDistrictId
      : "all",
    activeTab: VALID_TABS.has(loaded.activeTab) ? loaded.activeTab : "map",
    currentEnvId: typeof loaded.currentEnvId === "string" && DB.envsById.has(loaded.currentEnvId)
      ? loaded.currentEnvId
      : "sunny_normal",
    stores: {},
    managers: [],
    gachaPool: [],
    gachaRefreshCountToday: clampInt(loaded.gachaRefreshCountToday, 0, 10_000, 0),
    nextManagerSeq: clampInt(loaded.nextManagerSeq, 1, 1_000_000_000, 1),
    nextBubbleSeq: clampInt(loaded.nextBubbleSeq, 1, 1_000_000_000, 1),
    activeBubbles: [],
    eventCooldowns: {},
    uniProgress: {
      opsFloor: clampInt(loaded.uniProgress?.opsFloor, 0, 100, 0),
      prFloor: clampInt(loaded.uniProgress?.prFloor, 0, 100, 0),
      luckFloor: clampInt(loaded.uniProgress?.luckFloor, 0, 100, 0),
      ssrBonusPct: clampFinite(loaded.uniProgress?.ssrBonusPct, 0, 100, 0),
      lecturesCount: clampInt(loaded.uniProgress?.lecturesCount, 0, 100_000, 0),
      cooldowns: uniCooldowns
    },
    monopolies: {},
    overtakenRivals: {},
    kingCrowned: Boolean(loaded.kingCrowned),
    autoRestockToastShown: Boolean(loaded.autoRestockToastShown),
    hqButlerToastShown: Boolean(loaded.hqButlerToastShown),
    chainDebuff: {
      daysLeft: clampInt(loaded.chainDebuff?.daysLeft, 0, 365, 0),
      mult: clampFinite(loaded.chainDebuff?.mult, 0.1, 2.0, 1.0)
    },
    triggeredOneTimeEvents: {},
    lastEventDay: clampInt(loaded.lastEventDay, 0, 1_000_000, 0),
    lastDayProfit: clampFinite(loaded.lastDayProfit, -1e14, 1e14, 0),
    lastDayRevenue: clampFinite(loaded.lastDayRevenue, 0, 1e14, 0),
    liveFeed: []
  };

  if (loaded.stores && typeof loaded.stores === "object" && !Array.isArray(loaded.stores)) {
    for (const plotId of Object.keys(loaded.stores)) {
      if (!DB.plotsById.has(plotId)) continue;
      const rawStore = loaded.stores[plotId];
      if (!rawStore || typeof rawStore !== "object" || Array.isArray(rawStore)) continue;
      if (typeof rawStore.shopTypeId !== "string" || !DB.shopTypesById.has(rawStore.shopTypeId)) continue;
      const shopType = DB.shopTypesById.get(rawStore.shopTypeId);
      const maxStock = shopType?.maxStockDays > 0 ? shopType.maxStockDays : 0;
      merged.stores[plotId] = {
        plotId,
        shopTypeId: rawStore.shopTypeId,
        level: clampInt(rawStore.level, 1, 3, 1),
        strategyId: typeof rawStore.strategyId === "string" && DB.strategiesById.has(rawStore.strategyId)
          ? rawStore.strategyId
          : "signature_balanced",
        stockDays: maxStock > 0 ? clampFinite(rawStore.stockDays, 0, maxStock, maxStock) : 0,
        investedCapital: clampFinite(rawStore.investedCapital, 0, 1e14, 0),
        managerId: typeof rawStore.managerId === "string" && rawStore.managerId.length <= 64 ? rawStore.managerId : null,
        openedDay: clampInt(rawStore.openedDay, 1, 1_000_000, 1),
        lastProfit: clampFinite(rawStore.lastProfit, -1e14, 1e14, 0),
        lastRevenue: clampFinite(rawStore.lastRevenue, 0, 1e14, 0),
        todayBoostMult: clampFinite(rawStore.todayBoostMult, 0.1, 10, 1.0),
        totalEarned: clampFinite(rawStore.totalEarned, -1e15, 1e15, 0),
        isViralToday: Boolean(rawStore.isViralToday),
        isSlackingToday: Boolean(rawStore.isSlackingToday)
      };
    }
  }

  const managersById = new Map();
  if (Array.isArray(loaded.managers)) {
    for (const rawMgr of loaded.managers.slice(0, 200)) {
      if (!rawMgr || typeof rawMgr !== "object" || Array.isArray(rawMgr)) continue;
      if (typeof rawMgr.id !== "string" || !rawMgr.id || rawMgr.id.length > 64) continue;
      if (typeof rawMgr.traitId !== "string" || !DB.traitsById.has(rawMgr.traitId)) continue;
      if (managersById.has(rawMgr.id)) continue;
      const trait = DB.traitsById.get(rawMgr.traitId);
      const assignedPlotId = typeof rawMgr.assignedPlotId === "string" && Object.hasOwn(merged.stores, rawMgr.assignedPlotId)
        ? rawMgr.assignedPlotId
        : null;
      const mgr = {
        id: rawMgr.id,
        name: safeTrilingual(rawMgr.name, { sc: "店长", tc: "店長", en: "Manager" }),
        rarity: VALID_RARITIES.has(rawMgr.rarity) ? rawMgr.rarity : (trait?.rarity || "R"),
        ops: clampInt(rawMgr.ops, 0, 200, 30),
        pr: clampInt(rawMgr.pr, 0, 200, 30),
        luck: clampInt(rawMgr.luck, 0, 200, 30),
        traitId: rawMgr.traitId,
        assignedPlotId
      };
      managersById.set(mgr.id, mgr);
      merged.managers.push(mgr);
    }
  }

  for (const store of Object.values(merged.stores)) {
    if (store.managerId && !managersById.has(store.managerId)) {
      store.managerId = null;
    }
  }

  if (Array.isArray(loaded.gachaPool)) {
    for (const rawCand of loaded.gachaPool.slice(0, 10)) {
      if (!rawCand || typeof rawCand !== "object" || Array.isArray(rawCand)) continue;
      if (typeof rawCand.id !== "string" || !rawCand.id || rawCand.id.length > 64) continue;
      if (typeof rawCand.traitId !== "string" || !DB.traitsById.has(rawCand.traitId)) continue;
      merged.gachaPool.push({
        id: rawCand.id,
        name: safeTrilingual(rawCand.name, { sc: "候选人", tc: "候選人", en: "Candidate" }),
        rarity: VALID_RARITIES.has(rawCand.rarity) && rawCand.rarity !== "MYTHIC" ? rawCand.rarity : "R",
        ops: clampInt(rawCand.ops, 0, 200, 30),
        pr: clampInt(rawCand.pr, 0, 200, 30),
        luck: clampInt(rawCand.luck, 0, 200, 30),
        traitId: rawCand.traitId,
        hireCost: clampFinite(rawCand.hireCost, 0, 1e12, 22000),
        hired: Boolean(rawCand.hired)
      });
    }
  }

  if (Array.isArray(loaded.activeBubbles)) {
    for (const rawBubble of loaded.activeBubbles.slice(0, 20)) {
      if (!rawBubble || typeof rawBubble !== "object" || Array.isArray(rawBubble)) continue;
      if (typeof rawBubble.uid !== "string" || !rawBubble.uid || rawBubble.uid.length > 64) continue;
      if (typeof rawBubble.eventId !== "string" || !DB.eventsById.has(rawBubble.eventId)) continue;
      if (typeof rawBubble.plotId !== "string" || !Object.hasOwn(merged.stores, rawBubble.plotId)) continue;
      const ev = DB.eventsById.get(rawBubble.eventId);
      const maxDays = clampInt(rawBubble.maxDays, 1, 365, ev.durationDays || 14);
      merged.activeBubbles.push({
        uid: rawBubble.uid,
        eventId: rawBubble.eventId,
        plotId: rawBubble.plotId,
        bubbleType: ev.bubbleType || "opportunity",
        bubbleIcon: ev.bubbleIcon || "✨",
        daysLeft: clampInt(rawBubble.daysLeft, 0, maxDays, maxDays),
        maxDays,
        spawnedDay: clampInt(rawBubble.spawnedDay, 1, 1_000_000, merged.day)
      });
    }
  }

  if (loaded.eventCooldowns && typeof loaded.eventCooldowns === "object" && !Array.isArray(loaded.eventCooldowns)) {
    for (const evId of Object.keys(loaded.eventCooldowns)) {
      if (!DB.eventsById.has(evId)) continue;
      const days = clampInt(loaded.eventCooldowns[evId], 0, 365, 0);
      if (days > 0) merged.eventCooldowns[evId] = days;
    }
  }

  if (loaded.monopolies && typeof loaded.monopolies === "object" && !Array.isArray(loaded.monopolies)) {
    for (const distId of Object.keys(loaded.monopolies)) {
      if (DB.districtsById.has(distId) && loaded.monopolies[distId]) {
        merged.monopolies[distId] = true;
      }
    }
  }

  if (loaded.overtakenRivals && typeof loaded.overtakenRivals === "object" && !Array.isArray(loaded.overtakenRivals)) {
    for (const rivalId of Object.keys(loaded.overtakenRivals)) {
      if (DB.rivalsById.has(rivalId) && loaded.overtakenRivals[rivalId]) {
        merged.overtakenRivals[rivalId] = true;
      }
    }
  }

  if (loaded.triggeredOneTimeEvents && typeof loaded.triggeredOneTimeEvents === "object" && !Array.isArray(loaded.triggeredOneTimeEvents)) {
    for (const evId of Object.keys(loaded.triggeredOneTimeEvents)) {
      if (DB.eventsById.has(evId) && loaded.triggeredOneTimeEvents[evId]) {
        merged.triggeredOneTimeEvents[evId] = true;
      }
    }
  }

  if (Array.isArray(loaded.liveFeed)) {
    for (const entry of loaded.liveFeed.slice(0, 17)) {
      if (!entry || typeof entry !== "object" || Array.isArray(entry)) continue;
      const text = safeTrilingual(entry.text, null);
      if (!text) continue;
      merged.liveFeed.push({
        day: clampInt(entry.day, 1, 1_000_000, merged.day),
        text,
        tone: VALID_TONES.has(entry.tone) ? entry.tone : "info"
      });
    }
  }

  // Re-sync unlockedAct with netWorth (monotonic)
  const netWorth = getNetWorth(merged);
  let computedAct = merged.unlockedAct || 1;
  for (const actObj of DB.unlockActs) {
    if (netWorth >= actObj.unlockNetWorthHkd) {
      computedAct = Math.max(computedAct, actObj.act);
    }
  }
  merged.unlockedAct = computedAct;

  return merged;
}

export function loadOrCreateState(rollGachaFn) {
  let loaded = null;
  try {
    const raw = localStorage.getItem(SAVE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      if (parsed && typeof parsed === "object" && typeof parsed.cash === "number") {
        loaded = parsed;
      }
    }
  } catch (_) {
    loaded = null;
  }

  STATE = loaded ? hydrateState(loaded) : createFreshState();

  if (!Array.isArray(STATE.gachaPool) || STATE.gachaPool.length === 0) {
    if (typeof rollGachaFn === "function") {
      rollGachaFn(STATE, true);
    }
  }
  saveState();
  return STATE;
}

export function saveState() {
  if (!STATE) return;
  try {
    localStorage.setItem(SAVE_KEY, JSON.stringify(STATE));
  } catch (_) {
    // ignore storage quota errors
  }
}

export function resetState(rollGachaFn) {
  STATE = createFreshState();
  if (typeof rollGachaFn === "function") {
    rollGachaFn(STATE, true);
  }
  saveState();
  return STATE;
}

export function exportSaveCode(state = STATE) {
  const json = JSON.stringify(state);
  const bytes = new TextEncoder().encode(json);
  let binary = "";
  for (let i = 0; i < bytes.length; i++) {
    binary += String.fromCharCode(bytes[i]);
  }
  return `CK2:${btoa(binary)}`;
}

export function importSaveCode(code, rollGachaFn) {
  try {
    if (typeof code !== "string") return { ok: false };
    const trimmed = code.trim();
    if (!trimmed) return { ok: false };
    const payload = trimmed.startsWith("CK2:") ? trimmed.slice(4) : trimmed;
    if (payload.length > 90_000) return { ok: false };
    const binary = atob(payload);
    if (binary.length > MAX_SAVE_CODE_BYTES) return { ok: false };
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) {
      bytes[i] = binary.charCodeAt(i);
    }
    const jsonStr = new TextDecoder().decode(bytes);
    const parsed = JSON.parse(jsonStr);
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed) || !Number.isFinite(parsed.cash) || !Number.isFinite(parsed.day)) {
      return { ok: false };
    }
    STATE = hydrateState(parsed);
    if (!Array.isArray(STATE.gachaPool) || STATE.gachaPool.length === 0) {
      if (typeof rollGachaFn === "function") rollGachaFn(STATE, true);
    }
    saveState();
    return { ok: true, state: STATE };
  } catch (_) {
    return { ok: false };
  }
}

export function getOwnedStoresList(state = STATE) {
  return Object.values(state.stores || {});
}

export function getOwnedStoreCount(state = STATE) {
  return Object.keys(state.stores || {}).length;
}

export function getDistrictOwnedCount(districtId, state = STATE) {
  const plots = DB.plotsByDistrict.get(districtId) || [];
  let count = 0;
  for (const p of plots) {
    if (state.stores[p.id]) count += 1;
  }
  return count;
}

export function isAutoRestockUnlocked(state = STATE) {
  return getOwnedStoreCount(state) >= 5;
}

export function isHqButlerUnlocked(state = STATE) {
  return getOwnedStoreCount(state) >= 15;
}

export function getNetWorth(state = STATE) {
  let assets = 0;
  for (const store of Object.values(state.stores || {})) {
    assets += store.investedCapital || 0;
  }
  return Math.round((state.cash || 0) + assets);
}

export function isDistrictUnlocked(districtId, state = STATE) {
  const d = DB.districtsById.get(districtId);
  if (!d) return false;
  if ((d.unlockTier || 1) <= (state.unlockedAct || 1)) return true;
  return getNetWorth(state) >= (d.unlockNetWorthHkd || 0);
}

export function getActiveTrophyBonuses(state = STATE) {
  const totals = {
    revBonusPct: 0,
    opsCostDiscountPct: 0,
    viralBonusPct: 0,
    rentDiscountPct: 0,
    restockDiscountPct: 0,
    crisisShieldPct: 0,
    ssrRateBoostPct: 0,
    unlockedList: []
  };

  const ascending = [...DB.rivals].sort((a, b) => a.netWorthHkd - b.netWorthHkd);
  for (const rival of ascending) {
    if (state.overtakenRivals?.[rival.id] && rival.trophy) {
      totals.unlockedList.push(rival);
      const eff = rival.trophy.effects || {};
      totals.revBonusPct += eff.revBonusPct || 0;
      totals.opsCostDiscountPct += eff.opsCostDiscountPct || 0;
      totals.viralBonusPct += eff.viralBonusPct || 0;
      totals.rentDiscountPct += eff.rentDiscountPct || 0;
      totals.restockDiscountPct += eff.restockDiscountPct || 0;
      totals.crisisShieldPct += eff.crisisShieldPct || 0;
      totals.ssrRateBoostPct += eff.ssrRateBoostPct || 0;
    }
  }
  return totals;
}

export function getPlayerRankInfo(state = STATE) {
  const netWorth = getNetWorth(state);
  let rank = 10;
  let prevThreshold = 0;
  let nextRival = null;

  const ascending = [...DB.rivals].sort((a, b) => a.netWorthHkd - b.netWorthHkd);
  for (const rival of ascending) {
    if (netWorth >= rival.netWorthHkd) {
      rank = Math.min(rank, rival.initialRank);
      prevThreshold = rival.netWorthHkd;
    } else if (!nextRival) {
      nextRival = rival;
    }
  }

  let progressPct = 100;
  if (nextRival) {
    const span = Math.max(1, nextRival.netWorthHkd - prevThreshold);
    progressPct = Math.max(0, Math.min(99, Math.round(((netWorth - prevThreshold) / span) * 100)));
  }

  return { rank, netWorth, prevThreshold, nextRival, progressPct };
}

export function getManagerById(managerId, state = STATE) {
  if (!managerId) return null;
  return (state.managers || []).find((m) => m.id === managerId) || null;
}

export function pushLiveFeed(trilingualText, tone = "info", state = STATE) {
  if (!state) return;
  state.liveFeed = [
    { day: state.day, text: trilingualText, tone },
    ...(state.liveFeed || []).slice(0, 16)
  ];
}
