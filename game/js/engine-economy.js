// ============================================================================
// 《城市之王 · King of the City》 v2.0 — Calibrated 2-Hour Tycoon Economy Engine
// 18-District 4-Act Scaling · Fit/Mismatch (±30%) · Operating Strategies ·
// Rival Trophies · Monopolies · Manager Gacha & Campus Lectures
// ============================================================================

import {
  DB,
  STATE,
  saveState,
  getOwnedStoreCount,
  getDistrictOwnedCount,
  isAutoRestockUnlocked,
  isHqButlerUnlocked,
  isDistrictUnlocked,
  getActiveTrophyBonuses,
  getNetWorth,
  getManagerById,
  pushLiveFeed
} from "./state.js";

const ENV_WEIGHTS = {
  sunny_normal: 25,
  weekend_boom: 15,
  concert_night: 10,
  golden_week: 8,
  southbound_mega_wave: 10,
  northbound_weekend: 8,
  typhoon_8: 6,
  bull_market_frenzy: 7,
  black_friday_crash: 5,
  uni_final_week: 6
};

const HIRE_COSTS = {
  R: 22000,
  SR: 58000,
  SSR: 135000,
  MYTHIC: 0
};

function randInt(min, max) {
  return Math.floor(Math.random() * (max - min + 1)) + min;
}

function pickRandom(arr) {
  if (!arr || arr.length === 0) return null;
  return arr[Math.floor(Math.random() * arr.length)];
}

export function rollDailyEnvironment() {
  const entries = DB.dailyEnvironments.map((env) => ({
    id: env.id,
    weight: ENV_WEIGHTS[env.id] || 8
  }));
  const total = entries.reduce((acc, e) => acc + e.weight, 0);
  let r = Math.random() * total;
  for (const e of entries) {
    r -= e.weight;
    if (r <= 0) return e.id;
  }
  return "sunny_normal";
}

export function getPlotShopOpenCost(plot, shopType) {
  const district = DB.districtsById.get(plot.districtId);
  const mult = district?.capexMult || 1.0;
  const base = shopType.baseOpenCost || shopType.openCost || 95000;
  return Math.round(base * mult);
}

export function getPlotUpgradeCost(plot, upgrade) {
  const district = DB.districtsById.get(plot.districtId);
  const mult = district?.capexMult || 1.0;
  return Math.round((upgrade.cost || 0) * mult);
}

export function getDistrictShopFit(district, shopTypeId) {
  if (!district) return { status: "neutral", mult: 1.0 };
  if ((district.preferredShops || []).includes(shopTypeId)) {
    return { status: "preferred", mult: 1.3 };
  }
  if ((district.mismatchedShops || []).includes(shopTypeId)) {
    return { status: "mismatched", mult: 0.7 };
  }
  return { status: "neutral", mult: 1.0 };
}

export function getGachaRefreshCost(state = STATE) {
  const actScale = [1, 1, 2.2, 5.5, 12][state.unlockedAct || 1] || 1;
  return Math.round((9000 + (state.gachaRefreshCountToday || 0) * 4500) * actScale);
}

export function buildRandomManagerName(usedSurnames = null, usedNicknames = null) {
  const allSurnames = DB.namePool.surnames || [];
  const allNicknames = DB.namePool.nicknames || [];
  const availSurnames = usedSurnames
    ? allSurnames.filter((x) => !usedSurnames.has(x.sc))
    : allSurnames;
  const availNicknames = usedNicknames
    ? allNicknames.filter((x) => !usedNicknames.has(x.sc))
    : allNicknames;
  const s = pickRandom(availSurnames.length ? availSurnames : allSurnames) || { sc: "陈", tc: "陳", en: "Chan" };
  const n = pickRandom(availNicknames.length ? availNicknames : allNicknames) || { sc: "算盘精", tc: "算盤精", en: "Abacus Pro" };
  if (usedSurnames) usedSurnames.add(s.sc);
  if (usedNicknames) usedNicknames.add(n.sc);
  return {
    sc: `${s.sc}店长 ·「${n.sc}」`,
    tc: `${s.tc}店長 ·「${n.tc}」`,
    en: `${s.en} "${n.en}"`
  };
}

export function rollGachaCandidates(state = STATE, free = false) {
  if (!free) {
    const cost = getGachaRefreshCost(state);
    if (state.cash < cost) return { ok: false, reason: "no_cash" };
    state.cash -= cost;
    state.gachaRefreshCountToday = (state.gachaRefreshCountToday || 0) + 1;
  }

  const trophies = getActiveTrophyBonuses(state);
  const ssrRate = Math.min(48, 7 + (state.uniProgress?.ssrBonusPct || 0) + (trophies.ssrRateBoostPct || 0));
  const srRate = 30;
  const opsFloor = state.uniProgress?.opsFloor || 0;
  const prFloor = state.uniProgress?.prFloor || 0;
  const luckFloor = state.uniProgress?.luckFloor || 0;

  const pool = [];
  const usedTraitIds = new Set();
  const usedTraitDescs = new Set();
  const usedSurnames = new Set();
  const usedNicknames = new Set();

  for (let i = 0; i < 3; i++) {
    const roll = Math.random() * 100;
    let rarity = "R";
    if (roll < ssrRate) rarity = "SSR";
    else if (roll < ssrRate + srRate) rarity = "SR";
    else if (
      !free &&
      i === 2 &&
      (state.uniProgress?.lecturesCount || 0) > 0 &&
      !pool.some((c) => c.rarity !== "R")
    ) {
      rarity = "SR";
    }

    const traitsList = DB.gachaTraitsByRarity[rarity] || DB.gachaTraitsByRarity.R;
    const isFreshTrait = (tr) => tr && !usedTraitIds.has(tr.id) && !usedTraitDescs.has(tr.desc?.sc || "");
    let distinctTraits = traitsList.filter(isFreshTrait);
    if (!distinctTraits.length) {
      distinctTraits = (DB.traits || []).filter((tr) => tr.rarity !== "MYTHIC" && isFreshTrait(tr));
    }
    const trait = pickRandom(distinctTraits.length ? distinctTraits : traitsList) || DB.traits[0];
    if (trait?.id) usedTraitIds.add(trait.id);
    if (trait?.desc?.sc) usedTraitDescs.add(trait.desc.sc);

    const baseRange =
      rarity === "SSR" ? [70, 90] : rarity === "SR" ? [48, 74] : [26, 54];

    const ops = Math.min(98, randInt(baseRange[0], baseRange[1]) + opsFloor);
    const pr = Math.min(98, randInt(baseRange[0], baseRange[1]) + prFloor);
    const luck = Math.min(98, randInt(baseRange[0], baseRange[1]) + luckFloor);

    pool.push({
      id: `cand_${state.day}_${state.nextManagerSeq++}`,
      name: buildRandomManagerName(usedSurnames, usedNicknames),
      rarity,
      ops,
      pr,
      luck,
      traitId: trait.id,
      hireCost: HIRE_COSTS[rarity] || 22000,
      hired: false
    });
  }

  state.gachaPool = pool;
  saveState();
  return { ok: true, pool };
}

export function hireCandidate(candId, state = STATE) {
  const cand = (state.gachaPool || []).find((c) => c.id === candId);
  if (!cand || cand.hired) return { ok: false, reason: "invalid" };
  if (state.cash < cand.hireCost) return { ok: false, reason: "no_cash" };

  state.cash -= cand.hireCost;
  cand.hired = true;

  const manager = {
    id: `mgr_${state.nextManagerSeq++}`,
    name: cand.name,
    rarity: cand.rarity,
    ops: cand.ops,
    pr: cand.pr,
    luck: cand.luck,
    traitId: cand.traitId,
    assignedPlotId: null
  };
  state.managers.push(manager);

  const selectedStore = state.stores[state.selectedPlotId];
  if (selectedStore && !selectedStore.managerId) {
    selectedStore.managerId = manager.id;
    manager.assignedPlotId = selectedStore.plotId;
  }

  saveState();
  return { ok: true, manager };
}

export function assignManagerToPlot(managerId, targetPlotId, state = STATE) {
  const manager = getManagerById(managerId, state);
  if (!manager) return { ok: false };

  if (manager.assignedPlotId && state.stores[manager.assignedPlotId]) {
    state.stores[manager.assignedPlotId].managerId = null;
  }

  if (!targetPlotId) {
    manager.assignedPlotId = null;
    saveState();
    return { ok: true };
  }

  const targetStore = state.stores[targetPlotId];
  if (!targetStore) return { ok: false };

  if (targetStore.managerId && targetStore.managerId !== manager.id) {
    const prevMgr = getManagerById(targetStore.managerId, state);
    if (prevMgr) {
      prevMgr.assignedPlotId = null;
    }
  }

  targetStore.managerId = manager.id;
  manager.assignedPlotId = targetPlotId;
  saveState();
  return { ok: true };
}

export function setStoreStrategy(plotId, strategyId, state = STATE) {
  const store = state.stores[plotId];
  if (!store || !DB.strategiesById.has(strategyId)) return { ok: false };
  store.strategyId = strategyId;
  saveState();
  return { ok: true, strategy: DB.strategiesById.get(strategyId) };
}

export function giveUniLecture(uniId, state = STATE) {
  const uni = DB.unisById.get(uniId);
  if (!uni) return { ok: false, reason: "invalid" };
  const cd = state.uniProgress.cooldowns[uniId] || 0;
  if (cd > 0) return { ok: false, reason: "cooldown" };
  if (state.cash < uni.lectureCost) return { ok: false, reason: "no_cash" };

  state.cash -= uni.lectureCost;
  state.uniProgress.cooldowns[uniId] = uni.cooldownDays;
  state.uniProgress.opsFloor += uni.statFloorBoost.ops || 0;
  state.uniProgress.prFloor += uni.statFloorBoost.pr || 0;
  state.uniProgress.luckFloor += uni.statFloorBoost.luck || 0;
  state.uniProgress.ssrBonusPct += uni.ssrRateBoostPct || 0;
  state.uniProgress.lecturesCount = (state.uniProgress.lecturesCount || 0) + 1;

  rollGachaCandidates(state, true);

  pushLiveFeed(
    {
      sc: `🎓 老板亲赴 ${uni.name.sc} 开讲！全港新晋店长素质永久提升！`,
      tc: `🎓 老闆親赴 ${uni.name.tc} 開咪演講！全港新晉店長質素永久提升！`,
      en: `🎓 Campus talk at ${uni.name.en} was a hit! New manager stats permanently boosted!`
    },
    "good",
    state
  );

  saveState();
  return { ok: true, uni };
}

export function estimatePlotShopDaily(
  plot,
  shopType,
  level = 1,
  manager = null,
  state = STATE,
  strategyId = "signature_balanced"
) {
  const district = DB.districtsById.get(plot.districtId);
  const env = DB.envsById.get(state.currentEnvId) || DB.dailyEnvironments[0];
  const upgrade = shopType.upgrades.find((u) => u.level === level) || shopType.upgrades[0];
  const strategy =
    DB.strategiesById.get(strategyId) ||
    DB.strategiesById.get("signature_balanced") ||
    { revenueMult: 1.0, stockConsumeMult: 1.0, viralMult: 1.0, crisisWeightMult: 1.0, dailyRepGainChance: 0 };

  const fit = getDistrictShopFit(district, shopType.id);
  const trophies = getActiveTrophyBonuses(state);

  const isMonopoly = Boolean(state.monopolies[plot.districtId]);
  const monopolyRevMult =
    isMonopoly && district ? 1 + (district.monopolyBonus.trafficBoostPct || 25) / 100 : 1.0;
  const monopolyRentMult =
    isMonopoly && district ? 1 - (district.monopolyBonus.rentDiscountPct || 15) / 100 : 1.0;

  const locEnvMult = plot.isIndoor ? env.indoorTrafficMult : env.streetTrafficMult;
  const tagEnvMult =
    plot.specialTag && env.specialTagMult && env.specialTagMult[plot.specialTag]
      ? env.specialTagMult[plot.specialTag]
      : 1.0;
  const mktEnvMult = 1 + ((env.stockLoungeMult || 1.0) - 1) * (shopType.marketSensitivity || 0);

  let mgrMult = 1.0;
  let salaryMult = 1.0;
  let restockDiscount = 0;
  let traitMatched = false;

  if (manager) {
    const trait = DB.traitsById.get(manager.traitId);
    const opsBoost = 1 + (manager.ops || 0) / 240;
    let traitRevPct = 0;
    if (trait?.effects) {
      const prefs = trait.effects.preferredShopTypes || [];
      if (prefs.length === 0 || prefs.includes(shopType.id)) {
        traitRevPct = trait.effects.revBonusPct || 0;
        traitMatched = prefs.includes(shopType.id);
      } else {
        traitRevPct = Math.round((trait.effects.revBonusPct || 0) * 0.45);
      }
      salaryMult = trait.effects.salaryMult || 1.0;
      restockDiscount = trait.effects.restockCostDiscountPct || 0;
    }
    mgrMult = opsBoost * (1 + traitRevPct / 100);
  }

  const repMult = 0.78 + ((state.reputation ?? 78) / 100) * 0.34;
  const debuffMult =
    state.chainDebuff?.daysLeft > 0
      ? DB.traitsById.get(manager?.traitId)?.effects?.immuneToWeirdReviews
        ? 1.0
        : state.chainDebuff.mult
      : 1.0;

  const tierRevMult = district?.revenueTierMult || 1.0;
  const tierCostMult = Math.pow(tierRevMult, 0.86);
  const trophyRevMult = 1 + (trophies.revBonusPct || 0) / 100;

  // Calibrated gentle empire-logistics scaling so 1..54 stores pace cleanly over ~2 hours
  const nStores = Math.max(1, getOwnedStoreCount(state));
  const empirePaceMult = 1 / (1 + Math.max(0, nStores - 2) * 0.085);

  const estRevenue = Math.round(
    shopType.baseDailyRevenue *
      tierRevMult *
      (upgrade.revenueMult || 1.0) *
      plot.trafficMultiplier *
      fit.mult *
      (strategy.revenueMult || 1.0) *
      monopolyRevMult *
      trophyRevMult *
      locEnvMult *
      tagEnvMult *
      mktEnvMult *
      mgrMult *
      repMult *
      debuffMult *
      empirePaceMult
  );

  const totalRentDiscount = Math.min(0.45, (trophies.rentDiscountPct || 0) / 100);
  const dailyRent = Math.round(plot.baseRentDaily * monopolyRentMult * (1 - totalRentDiscount));

  const opsDiscount = Math.min(0.35, (trophies.opsCostDiscountPct || 0) / 100);
  const dailyOps = Math.round(
    shopType.dailyStaffAndOpsCost * tierCostMult * salaryMult * (1 - opsDiscount)
  );

  const totalRestockDisc = Math.min(0.55, (restockDiscount + (trophies.restockDiscountPct || 0)) / 100);
  const stockConsume = strategy.stockConsumeMult || 1.0;
  const dailyRestock =
    shopType.maxStockDays > 0
      ? Math.round(shopType.restockCostPerDay * tierCostMult * stockConsume * (1 - totalRestockDisc))
      : 0;

  const estNetProfit = estRevenue - dailyRent - dailyOps - dailyRestock;
  const openCost = getPlotShopOpenCost(plot, shopType);
  const paybackDays =
    estNetProfit > 0 ? Math.max(4, Math.round(openCost / estNetProfit)) : 99;

  return {
    fitStatus: fit.status,
    fitMult: fit.mult,
    isFit: fit.status === "preferred",
    isMismatch: fit.status === "mismatched",
    isMonopoly,
    traitMatched,
    openCost,
    estRevenue,
    dailyRent,
    dailyOps,
    dailyRestock,
    estNetProfit,
    paybackDays
  };
}

export function checkActUnlocks(state = STATE) {
  const netWorth = getNetWorth(state);
  const newlyUnlocked = [];
  for (const actObj of DB.unlockActs) {
    if (actObj.act > (state.unlockedAct || 1) && netWorth >= actObj.unlockNetWorthHkd) {
      state.unlockedAct = actObj.act;
      newlyUnlocked.push(actObj);
      pushLiveFeed(
        {
          sc: `🗺️ 解锁【${actObj.title.sc}】！${actObj.desc.sc}`,
          tc: `🗺️ 解鎖【${actObj.title.tc}】！${actObj.desc.tc}`,
          en: `🗺️ Unlocked [${actObj.title.en}]! ${actObj.desc.en}`
        },
        "gold",
        state
      );
    }
  }
  return newlyUnlocked;
}

export function openShopOnPlot(plotId, shopTypeId, state = STATE) {
  const plot = DB.plotsById.get(plotId);
  const shopType = DB.shopTypesById.get(shopTypeId);
  if (!plot || !shopType || state.stores[plotId]) {
    return { ok: false, reason: "invalid" };
  }
  if (!isDistrictUnlocked(plot.districtId, state)) {
    return { ok: false, reason: "locked_district" };
  }

  const openCost = getPlotShopOpenCost(plot, shopType);
  if (state.cash < openCost) {
    return { ok: false, reason: "no_cash" };
  }

  state.cash -= openCost;
  state.stores[plotId] = {
    plotId,
    shopTypeId,
    level: 1,
    strategyId: "signature_balanced",
    stockDays: shopType.maxStockDays,
    investedCapital: openCost,
    managerId: null,
    openedDay: state.day,
    lastProfit: 0,
    lastRevenue: 0,
    todayBoostMult: 1.0,
    totalEarned: 0,
    isViralToday: false,
    isSlackingToday: false
  };

  const idleMgr = (state.managers || []).find((m) => !m.assignedPlotId);
  if (idleMgr) {
    state.stores[plotId].managerId = idleMgr.id;
    idleMgr.assignedPlotId = plotId;
  }

  const district = DB.districtsById.get(plot.districtId);
  pushLiveFeed(
    {
      sc: `🎉 新店开张！【${plot.name.sc}】迎来了全新的 ${shopType.icon} ${shopType.name.sc}！`,
      tc: `🎉 新舖開張！【${plot.name.tc}】開咗間全新嘅 ${shopType.icon} ${shopType.name.tc}！`,
      en: `🎉 Grand Opening! ${shopType.icon} ${shopType.name.en} opened at ${plot.name.en}!`
    },
    "good",
    state
  );

  let newMonopolyDistrict = null;
  if (district && !state.monopolies[district.id]) {
    const ownedInDist = getDistrictOwnedCount(district.id, state);
    if (ownedInDist >= district.plotCount) {
      state.monopolies[district.id] = true;
      newMonopolyDistrict = district;
      pushLiveFeed(district.monopolyBonus.bannerText, "gold", state);
    }
  }

  const totalStores = getOwnedStoreCount(state);
  let unlockedMilestone = null;
  if (totalStores >= 5 && !state.autoRestockToastShown) {
    state.autoRestockToastShown = true;
    unlockedMilestone = "auto_restock";
  } else if (totalStores >= 15 && !state.hqButlerToastShown) {
    state.hqButlerToastShown = true;
    unlockedMilestone = "hq_butler";
  }
  if (totalStores >= DB.plots.length && !state.kingCrowned) {
    state.kingCrowned = true;
    unlockedMilestone = "king_of_city";
  }

  if (totalStores === 1 && state.speed === 0) {
    state.speed = 1;
  }

  const newOvertakes = checkRivalOvertakes(state);
  const newActs = checkActUnlocks(state);
  saveState();
  return {
    ok: true,
    store: state.stores[plotId],
    newMonopolyDistrict,
    unlockedMilestone,
    newOvertakes,
    newActs
  };
}

export function upgradeShop(plotId, state = STATE) {
  const store = state.stores[plotId];
  const plot = DB.plotsById.get(plotId);
  if (!store || !plot) return { ok: false, reason: "invalid" };
  const shopType = DB.shopTypesById.get(store.shopTypeId);
  const nextUpgrade = shopType.upgrades.find((u) => u.level === store.level + 1);
  if (!nextUpgrade) return { ok: false, reason: "max_level" };

  const upgradeCost = getPlotUpgradeCost(plot, nextUpgrade);
  if (state.cash < upgradeCost) return { ok: false, reason: "no_cash" };

  state.cash -= upgradeCost;
  store.level = nextUpgrade.level;
  store.investedCapital += upgradeCost;

  const newOvertakes = checkRivalOvertakes(state);
  const newActs = checkActUnlocks(state);
  saveState();
  return { ok: true, store, nextUpgrade, upgradeCost, newOvertakes, newActs };
}

export function getStoreRestockCost(store, state = STATE) {
  const shopType = DB.shopTypesById.get(store.shopTypeId);
  const plot = DB.plotsById.get(store.plotId);
  const district = plot ? DB.districtsById.get(plot.districtId) : null;
  if (!shopType || shopType.maxStockDays <= 0) return 0;
  const missing = Math.max(0, shopType.maxStockDays - store.stockDays);
  if (missing <= 0) return 0;

  const mgr = getManagerById(store.managerId, state);
  const mgrDisc = DB.traitsById.get(mgr?.traitId)?.effects?.restockCostDiscountPct || 0;
  const trophyDisc = getActiveTrophyBonuses(state).restockDiscountPct || 0;
  const totalDisc = Math.min(0.55, (mgrDisc + trophyDisc) / 100);
  const tierCostMult = Math.pow(district?.revenueTierMult || 1.0, 0.86);

  return Math.round(missing * shopType.restockCostPerDay * tierCostMult * (1 - totalDisc));
}

export function restockShop(plotId, state = STATE) {
  const store = state.stores[plotId];
  if (!store) return { ok: false, reason: "invalid" };
  const shopType = DB.shopTypesById.get(store.shopTypeId);
  if (!shopType || shopType.maxStockDays <= 0) return { ok: false, reason: "not_needed" };
  const cost = getStoreRestockCost(store, state);
  if (cost <= 0) return { ok: false, reason: "already_full" };
  if (state.cash < cost) return { ok: false, reason: "no_cash" };

  state.cash -= cost;
  store.stockDays = shopType.maxStockDays;
  saveState();
  return { ok: true, cost };
}

export function getTotalRestockAllCost(state = STATE) {
  let total = 0;
  for (const store of Object.values(state.stores || {})) {
    total += getStoreRestockCost(store, state);
  }
  return total;
}

export function restockAllShops(state = STATE) {
  let count = 0;
  let spent = 0;
  for (const store of Object.values(state.stores || {})) {
    const cost = getStoreRestockCost(store, state);
    if (cost > 0 && state.cash >= cost) {
      const shopType = DB.shopTypesById.get(store.shopTypeId);
      state.cash -= cost;
      store.stockDays = shopType.maxStockDays;
      spent += cost;
      count += 1;
    }
  }
  if (count > 0) saveState();
  return { ok: count > 0, count, spent };
}

export function checkRivalOvertakes(state = STATE) {
  const netWorth = getNetWorth(state);
  const newlyOvertaken = [];
  const ascending = [...DB.rivals].sort((a, b) => a.netWorthHkd - b.netWorthHkd);
  for (const rival of ascending) {
    if (netWorth >= rival.netWorthHkd && !state.overtakenRivals[rival.id]) {
      state.overtakenRivals[rival.id] = true;
      newlyOvertaken.push(rival);
      const tIcon = rival.trophy?.icon || "🏆";
      const tSc = rival.trophy?.name?.sc || "";
      const tTc = rival.trophy?.name?.tc || "";
      const tEn = rival.trophy?.name?.en || "";
      pushLiveFeed(
        {
          sc: `🚀 超越 #${rival.initialRank} ${rival.name.sc}！夺得永久战利品 ${tIcon}【${tSc}】`,
          tc: `🚀 爬過 #${rival.initialRank} ${rival.name.tc}！奪得永久戰利品 ${tIcon}【${tTc}】`,
          en: `🚀 Passed #${rival.initialRank} ${rival.name.en}! Unlocked permanent trophy ${tIcon} [${tEn}]`
        },
        "gold",
        state
      );
    }
  }
  return newlyOvertaken;
}

export function runDailyTick(state = STATE) {
  state.day += 1;
  state.gachaRefreshCountToday = 0;

  for (const uniId of Object.keys(state.uniProgress.cooldowns || {})) {
    if (state.uniProgress.cooldowns[uniId] > 0) {
      state.uniProgress.cooldowns[uniId] -= 1;
    }
  }

  state.currentEnvId = rollDailyEnvironment();
  const env = DB.envsById.get(state.currentEnvId) || DB.dailyEnvironments[0];

  if (state.day % 3 === 0 || (state.gachaPool || []).every((c) => c.hired)) {
    rollGachaCandidates(state, true);
  }

  const autoRestock = isAutoRestockUnlocked(state);
  const hqButler = isHqButlerUnlocked(state);
  const trophies = getActiveTrophyBonuses(state);

  let totalDayProfit = 0;
  let totalDayRevenue = 0;
  const plotPopups = [];

  for (const store of Object.values(state.stores || {})) {
    const plot = DB.plotsById.get(store.plotId);
    const shopType = DB.shopTypesById.get(store.shopTypeId);
    if (!plot || !shopType) continue;

    const strategy =
      DB.strategiesById.get(store.strategyId || "signature_balanced") ||
      DB.strategiesById.get("signature_balanced");
    const stockBurn = Math.max(1, Math.round(strategy?.stockConsumeMult || 1));

    let autoRestockSpent = 0;
    if (autoRestock && shopType.maxStockDays > 0 && store.stockDays <= stockBurn) {
      const rCost = getStoreRestockCost(store, state);
      if (rCost > 0 && state.cash >= rCost) {
        state.cash -= rCost;
        store.stockDays = shopType.maxStockDays;
        autoRestockSpent = rCost;
      }
    }

    let isStockout = false;
    if (shopType.maxStockDays > 0) {
      if (store.stockDays > 0) {
        store.stockDays = Math.max(0, store.stockDays - stockBurn);
      } else {
        isStockout = true;
      }
    }

    const mgr = getManagerById(store.managerId, state);
    const trait = DB.traitsById.get(mgr?.traitId);
    const baseEst = estimatePlotShopDaily(
      plot,
      shopType,
      store.level,
      mgr,
      state,
      store.strategyId || "signature_balanced"
    );

    let revenue = baseEst.estRevenue;

    // Strategy daily reputation gain chance (value_crowd builds steady local goodwill)
    if (strategy?.dailyRepGainChance > 0 && Math.random() < strategy.dailyRepGainChance) {
      state.reputation = Math.min(100, state.reputation + 1);
    }

    const luckFactor = 1 + (mgr?.luck || 0) / 140;
    const viralChance =
      0.045 *
      (shopType.viralWeight || 1.0) *
      (strategy?.viralMult || 1.0) *
      luckFactor;
    store.isViralToday = !isStockout && Math.random() < viralChance;
    if (store.isViralToday) {
      const traitViralPct = trait?.effects?.viralBonusPct || 0;
      const trophyViralPct = trophies.viralBonusPct || 0;
      revenue *= 1.55 * (1 + (traitViralPct + trophyViralPct) / 100);
    }

    store.isSlackingToday = false;
    if (!hqButler && trait?.effects?.slackerChancePct > 0) {
      if (Math.random() * 100 < trait.effects.slackerChancePct) {
        store.isSlackingToday = true;
        revenue *= trait.effects.slackerRevenueMult || 0.8;
      }
    }

    if (store.todayBoostMult && store.todayBoostMult !== 1.0) {
      revenue *= store.todayBoostMult;
      store.todayBoostMult = 1.0;
    }

    if (isStockout) {
      revenue *= 0.34;
    }

    const jitter = 0.94 + Math.random() * 0.12;
    revenue = Math.round(revenue * jitter);

    const netProfit = Math.round(revenue - baseEst.dailyRent - baseEst.dailyOps - autoRestockSpent);
    state.cash += netProfit;

    store.lastRevenue = revenue;
    store.lastProfit = netProfit;
    store.totalEarned = (store.totalEarned || 0) + netProfit;

    totalDayRevenue += revenue;
    totalDayProfit += netProfit;

    plotPopups.push({
      plotId: store.plotId,
      x: plot.x,
      y: plot.y,
      profit: netProfit,
      isViral: store.isViralToday,
      isStockout,
      isLowStock: shopType.maxStockDays > 0 && store.stockDays <= 1
    });
  }

  state.lastDayRevenue = totalDayRevenue;
  state.lastDayProfit = totalDayProfit;

  if (state.chainDebuff.daysLeft > 0) {
    state.chainDebuff.daysLeft -= 1;
    if (state.chainDebuff.daysLeft <= 0) {
      state.chainDebuff.daysLeft = 0;
      state.chainDebuff.mult = 1.0;
    }
  } else if (state.reputation < 78) {
    state.reputation = Math.min(78, state.reputation + 1);
  }

  const newOvertakes = checkRivalOvertakes(state);
  const newActs = checkActUnlocks(state);
  saveState();

  return {
    day: state.day,
    env,
    totalDayProfit,
    totalDayRevenue,
    plotPopups,
    newOvertakes,
    newActs
  };
}
