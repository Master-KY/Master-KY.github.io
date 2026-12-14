// ============================================================================
// 《城市之王 · King of the City》 v2.0 — Non-Blocking Map Bubble Events Engine
// Spawns countdown bubbles on map pins & side queue (5:3:2 opportunity:boom:crisis)
// Supports dynamic daily-rev scaling, auto-resolve on timeout & 1-click Manager PR
// ============================================================================

import {
  DB,
  STATE,
  saveState,
  getOwnedStoresList,
  getOwnedStoreCount,
  isHqButlerUnlocked,
  getActiveTrophyBonuses,
  getManagerById,
  pushLiveFeed
} from "./state.js";
import {
  buildRandomManagerName,
  estimatePlotShopDaily,
  checkRivalOvertakes,
  checkActUnlocks
} from "./engine-economy.js";

const MAX_ACTIVE_BUBBLES = 4;

export function getBubbleContext(bubble, state = STATE) {
  if (!bubble) return null;
  const event = DB.eventsById.get(bubble.eventId);
  const store = state.stores?.[bubble.plotId];
  const plot = DB.plotsById.get(bubble.plotId);
  const district = plot ? DB.districtsById.get(plot.districtId) : null;
  const shopType = store ? DB.shopTypesById.get(store.shopTypeId) : null;
  if (!event || !store || !plot || !shopType) return null;

  const mgr = getManagerById(store.managerId, state);
  const butlerBonus = isHqButlerUnlocked(state) ? 25 : 0;
  const effectivePr = (mgr?.pr || 0) + butlerBonus;
  const canManagerAutoResolve =
    event.bubbleType === "crisis" &&
    (event.managerAutoResolvePr || 0) > 0 &&
    effectivePr >= event.managerAutoResolvePr;

  return {
    bubble,
    event,
    store,
    plot,
    district,
    shopType,
    manager: mgr,
    effectivePr,
    canManagerAutoResolve
  };
}

export function computeDynamicCashDelta(effects, store, state = STATE) {
  const flat = effects?.cashDelta || 0;
  const pct = effects?.cashDeltaPctOfDailyRev || 0;
  if (pct === 0 || !store) return Math.round(flat);

  const plot = DB.plotsById.get(store.plotId);
  const shopType = DB.shopTypesById.get(store.shopTypeId);
  let dailyRev = store.lastRevenue || 0;
  if (dailyRev <= 0 && plot && shopType) {
    const mgr = getManagerById(store.managerId, state);
    dailyRev = estimatePlotShopDaily(plot, shopType, store.level, mgr, state, store.strategyId).estRevenue;
  }
  const scaled = (dailyRev * pct) / 100;
  return Math.round(flat + scaled);
}

export function evaluateChoiceAvailability(choice, targetStore, state = STATE) {
  const storeCount = getOwnedStoreCount(state);
  if (choice.reqMinStores && storeCount < choice.reqMinStores) {
    return {
      unlocked: false,
      reason: "stores",
      req: choice.reqMinStores,
      cur: storeCount
    };
  }

  if (choice.reqPrStat && choice.reqPrStat > 0) {
    const mgr = getManagerById(targetStore?.managerId, state);
    const butlerBonus = isHqButlerUnlocked(state) ? 25 : 0;
    const effectivePr = (mgr?.pr || 0) + butlerBonus;
    if (effectivePr < choice.reqPrStat) {
      return {
        unlocked: false,
        reason: "pr",
        req: choice.reqPrStat,
        cur: effectivePr,
        hasButler: butlerBonus > 0
      };
    }
  }

  return { unlocked: true };
}

export function resolveBubbleChoice(bubbleUid, choiceId, state = STATE, meta = {}) {
  const idx = (state.activeBubbles || []).findIndex((b) => b.uid === bubbleUid);
  if (idx === -1) return null;

  const bubble = state.activeBubbles[idx];
  const ctx = getBubbleContext(bubble, state);
  // Remove bubble immediately
  state.activeBubbles.splice(idx, 1);

  if (!ctx) {
    saveState();
    return null;
  }

  const { event, store } = ctx;
  const choice =
    (event.choices || []).find((c) => c.id === choiceId) ||
    (event.choices || []).find((c) => c.id === event.autoResolveChoiceId) ||
    event.choices?.[0];

  if (!choice) {
    saveState();
    return null;
  }

  const eff = choice.effects || {};
  let mgr = getManagerById(store.managerId, state);
  const trait = DB.traitsById.get(mgr?.traitId);
  const trophies = getActiveTrophyBonuses(state);

  const totalShieldPct = Math.min(
    75,
    (trait?.effects?.crisisShieldPct || 0) + (trophies.crisisShieldPct || 0)
  );
  const pettyImmune = Boolean(trait?.effects?.immuneToPettyScams);

  let cashDelta = computeDynamicCashDelta(eff, store, state);
  let repDelta = eff.repDelta || 0;

  if (cashDelta < 0 && totalShieldPct > 0) {
    cashDelta = Math.round(cashDelta * (1 - totalShieldPct / 100));
  }
  if (repDelta < 0) {
    if (pettyImmune && event.bubbleType === "crisis") {
      repDelta = 0;
    } else if (totalShieldPct > 0) {
      repDelta = Math.round(repDelta * (1 - totalShieldPct / 100));
    }
  }

  state.cash += cashDelta;
  state.reputation = Math.max(0, Math.min(100, state.reputation + repDelta));

  if (eff.storeBoostTodayMult && eff.storeBoostTodayMult > 0) {
    store.todayBoostMult = Math.max(store.todayBoostMult || 1.0, eff.storeBoostTodayMult);
  }

  if (eff.dispatchFromNearby) {
    const otherStores = getOwnedStoresList(state).filter((s) => s.plotId !== store.plotId);
    for (const s of otherStores.slice(0, 2)) {
      s.todayBoostMult = Math.max(s.todayBoostMult || 1.0, 1.18);
    }
  }

  let appliedChainDebuff = null;
  if (eff.chainDebuffDays && eff.chainDebuffDays > 0 && eff.chainRevMult < 1.0) {
    if (!(pettyImmune && event.bubbleType === "crisis")) {
      state.chainDebuff = {
        daysLeft: eff.chainDebuffDays,
        mult: eff.chainRevMult
      };
      appliedChainDebuff = { ...state.chainDebuff };
    }
  }

  // Manager Mythic Mutation (Alien Cyborg / Matrix Neo)
  let mutatedTrait = null;
  if (eff.managerMutation) {
    const mythicTrait = DB.traitsById.get(eff.managerMutation);
    if (mythicTrait) {
      if (!mgr) {
        mgr = {
          id: `mgr_${state.nextManagerSeq++}`,
          name: buildRandomManagerName(),
          rarity: "MYTHIC",
          ops: 68,
          pr: 68,
          luck: 68,
          traitId: mythicTrait.id,
          assignedPlotId: store.plotId
        };
        state.managers.push(mgr);
        store.managerId = mgr.id;
      } else {
        mgr.rarity = "MYTHIC";
        mgr.traitId = mythicTrait.id;
      }

      if (mythicTrait.effects?.statBoost) {
        mgr.ops = Math.min(99, mgr.ops + (mythicTrait.effects.statBoost.ops || 0));
        mgr.pr = Math.min(99, mgr.pr + (mythicTrait.effects.statBoost.pr || 0));
        mgr.luck = Math.min(99, mgr.luck + (mythicTrait.effects.statBoost.luck || 0));
      }
      if (mythicTrait.effects?.lockAllStatsAt) {
        const locked = mythicTrait.effects.lockAllStatsAt;
        mgr.ops = locked;
        mgr.pr = locked;
        mgr.luck = locked;
      }
      mutatedTrait = mythicTrait;
    }
  }

  const prefix = meta.isAutoTimeout ? "⏳" : meta.isManagerAuto ? "🛡️" : event.bubbleIcon || "⚡";
  pushLiveFeed(
    {
      sc: `${prefix}【${event.title.sc}】${choice.outcome.sc}`,
      tc: `${prefix}【${event.title.tc}】${choice.outcome.tc}`,
      en: `${prefix} [${event.title.en}] ${choice.outcome.en}`
    },
    cashDelta >= 0 && repDelta >= 0 ? "good" : "warn",
    state
  );

  const newOvertakes = checkRivalOvertakes(state);
  const newActs = checkActUnlocks(state);
  saveState();

  return {
    event,
    choice,
    store,
    plot: ctx.plot,
    cashDelta,
    repDelta,
    storeBoostTodayMult: eff.storeBoostTodayMult || 1.0,
    appliedChainDebuff,
    mutatedTrait,
    newOvertakes,
    newActs
  };
}

export function managerAutoResolveBubble(bubbleUid, state = STATE) {
  const bubble = (state.activeBubbles || []).find((b) => b.uid === bubbleUid);
  const ctx = getBubbleContext(bubble, state);
  if (!ctx || !ctx.canManagerAutoResolve) return null;

  const unlockedChoices = (ctx.event.choices || []).filter(
    (c) => evaluateChoiceAvailability(c, ctx.store, state).unlocked
  );
  // Prefer PR-gated counterattack choice, otherwise highest rep + cash choice
  const prChoice = unlockedChoices.find((c) => (c.reqPrStat || 0) > 0);
  let best = prChoice || unlockedChoices[0];
  if (!prChoice && unlockedChoices.length > 1) {
    best = [...unlockedChoices].sort((a, b) => {
      const scoreA = (a.effects?.repDelta || 0) * 5000 + (a.effects?.cashDelta || 0);
      const scoreB = (b.effects?.repDelta || 0) * 5000 + (b.effects?.cashDelta || 0);
      return scoreB - scoreA;
    })[0];
  }
  if (!best) return null;
  return resolveBubbleChoice(bubbleUid, best.id, state, { isManagerAuto: true });
}

export function tickAndSpawnBubbles(state = STATE) {
  // 1. Tick down event cooldowns
  for (const evId of Object.keys(state.eventCooldowns || {})) {
    if (state.eventCooldowns[evId] > 0) {
      state.eventCooldowns[evId] -= 1;
      if (state.eventCooldowns[evId] <= 0) {
        delete state.eventCooldowns[evId];
      }
    }
  }

  // 2. Tick active bubbles & auto-resolve any that hit 0 days
  const autoResolved = [];
  const expiredUids = [];
  for (const b of state.activeBubbles || []) {
    b.daysLeft = Math.max(0, (b.daysLeft || 1) - 1);
    if (b.daysLeft <= 0) {
      expiredUids.push(b.uid);
    }
  }
  for (const uid of expiredUids) {
    const bubble = (state.activeBubbles || []).find((b) => b.uid === uid);
    if (!bubble) continue;
    const ev = DB.eventsById.get(bubble.eventId);
    const res = resolveBubbleChoice(uid, ev?.autoResolveChoiceId, state, { isAutoTimeout: true });
    if (res) autoResolved.push(res);
  }

  // 3. Maybe spawn 1 new non-blocking bubble if capacity allows
  let spawnedBubble = null;
  const ownedStores = getOwnedStoresList(state);
  if (
    ownedStores.length >= 1 &&
    state.day >= 2 &&
    (state.activeBubbles || []).length < MAX_ACTIVE_BUBBLES
  ) {
    let luckBoost = 1.0;
    for (const s of ownedStores) {
      const mgr = getManagerById(s.managerId, state);
      if (mgr) {
        luckBoost += (mgr.luck || 0) / 700;
        const trait = DB.traitsById.get(mgr.traitId);
        if (trait?.effects?.luckyEventMult) luckBoost *= 1.08;
      }
    }
    const spawnChance = Math.min(0.42, 0.27 * Math.min(1.5, luckBoost));
    if (Math.random() <= spawnChance) {
      spawnedBubble = spawnOneBubble(ownedStores, state);
    }
  }

  saveState();
  return { spawnedBubble, autoResolved };
}

function spawnOneBubble(ownedStores, state) {
  const activeEventIds = new Set((state.activeBubbles || []).map((b) => b.eventId));
  const activePlotIds = new Set((state.activeBubbles || []).map((b) => b.plotId));

  const candidates = [];

  for (const ev of DB.interactiveEvents) {
    if (activeEventIds.has(ev.id)) continue;
    if ((state.eventCooldowns?.[ev.id] || 0) > 0) continue;

    const trig = ev.trigger || {};
    if (trig.minStores && ownedStores.length < trig.minStores) continue;
    if (trig.oneTimeOnly && state.triggeredOneTimeEvents?.[ev.id]) continue;

    // Bubble type base weight enforces juicy 5:3:2 opportunity:boom:crisis feel
    const typeBaseWeight =
      ev.bubbleType === "opportunity" ? 18 : ev.bubbleType === "boom" ? 15 : 8;

    for (const store of ownedStores) {
      if (activePlotIds.has(store.plotId)) continue;
      const plot = DB.plotsById.get(store.plotId);
      const district = plot ? DB.districtsById.get(plot.districtId) : null;
      if (!plot || !district) continue;

      if (trig.region && district.region !== trig.region) continue;
      if (trig.districtId && plot.districtId !== trig.districtId) continue;
      if (trig.shopType && store.shopTypeId !== trig.shopType) continue;
      if (trig.specialTag && plot.specialTag !== trig.specialTag) continue;

      const strategy = DB.strategiesById.get(store.strategyId || "signature_balanced");
      let weight = typeBaseWeight;

      if (ev.bubbleType === "crisis") {
        weight *= strategy?.crisisWeightMult || 1.0;
      } else if (ev.bubbleType === "boom") {
        weight *= strategy?.viralMult || 1.0;
      }
      if (trig.oneTimeOnly) {
        weight *= 2.4; // Make special easter eggs (Sai Kung UFO / Matrix / etc.) delightfully discoverable!
      } else if (trig.districtId || trig.specialTag || trig.shopType) {
        weight *= 1.45;
      }

      candidates.push({ event: ev, store, weight });
    }
  }

  if (candidates.length === 0) return null;

  const totalW = candidates.reduce((acc, c) => acc + c.weight, 0);
  let r = Math.random() * totalW;
  let picked = candidates[0];
  for (const c of candidates) {
    r -= c.weight;
    if (r <= 0) {
      picked = c;
      break;
    }
  }

  const ev = picked.event;
  if (ev.trigger?.oneTimeOnly) {
    state.triggeredOneTimeEvents[ev.id] = true;
  }
  state.eventCooldowns[ev.id] = Math.max(ev.cooldownDays || 16, ev.durationDays || 10);
  state.lastEventDay = state.day;

  const maxDays = ev.durationDays || 12;
  const bubble = {
    uid: `bbl_${state.day}_${state.nextBubbleSeq++}`,
    eventId: ev.id,
    plotId: picked.store.plotId,
    bubbleType: ev.bubbleType || "opportunity",
    bubbleIcon: ev.bubbleIcon || "✨",
    daysLeft: maxDays,
    maxDays,
    spawnedDay: state.day
  };

  state.activeBubbles.push(bubble);
  return bubble;
}
