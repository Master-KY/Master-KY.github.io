// ============================================================================
// 《城市之王 · King of the City》 v2.0 — Game Database & Persistent Save State
// 18 Real HK Districts · 54 Plots · 4-Act Progression · Rival Trophies · Bubbles
// ============================================================================

export const SAVE_KEY = "cool01-city-king-save-v2";
export const INITIAL_CASH = 180000;
export const INITIAL_REPUTATION = 78;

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

function hydrateState(loaded) {
  const fresh = createFreshState();
  const merged = {
    ...fresh,
    ...loaded,
    version: 2,
    uniProgress: {
      ...fresh.uniProgress,
      ...(loaded.uniProgress || {}),
      cooldowns: {
        ...fresh.uniProgress.cooldowns,
        ...(loaded.uniProgress?.cooldowns || {})
      }
    },
    chainDebuff: {
      ...fresh.chainDebuff,
      ...(loaded.chainDebuff || {})
    },
    activeBubbles: Array.isArray(loaded.activeBubbles) ? loaded.activeBubbles : [],
    eventCooldowns: loaded.eventCooldowns && typeof loaded.eventCooldowns === "object"
      ? loaded.eventCooldowns
      : {},
    speed: 0 // Always boot paused so events/stock don't ambush player on reload
  };

  // Ensure every loaded store has a valid strategyId
  for (const store of Object.values(merged.stores || {})) {
    if (!store.strategyId || !DB.strategiesById.has(store.strategyId)) {
      store.strategyId = "signature_balanced";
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

  if (!DB.plotsById.has(merged.selectedPlotId) && DB.plots.length > 0) {
    merged.selectedPlotId = DB.plots[0].id;
  }
  if (!DB.envsById.has(merged.currentEnvId)) {
    merged.currentEnvId = "sunny_normal";
  }
  // Drop orphaned bubbles referencing missing events or plots
  merged.activeBubbles = merged.activeBubbles.filter(
    (b) => DB.eventsById.has(b.eventId) && Boolean(merged.stores[b.plotId])
  );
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
    const trimmed = String(code || "").trim();
    const payload = trimmed.startsWith("CK2:") ? trimmed.slice(4) : trimmed;
    const binary = atob(payload);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) {
      bytes[i] = binary.charCodeAt(i);
    }
    const jsonStr = new TextDecoder().decode(bytes);
    const parsed = JSON.parse(jsonStr);
    if (!parsed || typeof parsed !== "object" || typeof parsed.cash !== "number" || typeof parsed.day !== "number") {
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
