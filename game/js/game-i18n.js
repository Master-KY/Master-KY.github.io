// ============================================================================
// 《城市之王 · King of the City》 — Independent Trilingual Engine (sc / tc / en)
// Zero coupling to main site i18n.js; persists in localStorage
// ============================================================================

const STORAGE_KEY = "cool01-game-lang";
const VALID_LANGS = ["sc", "tc", "en"];

let currentLang = detectInitialLang();
let uiMessages = { sc: {}, tc: {}, en: {} };

// Extra UI micro-copy complementing ui_locales.json (100% sc/tc/en symmetric, zero jargon)
const EXTRA_UI = {
  sc: {
    dayCardHeader: "营业日程",
    stepDayBtn: "+1 天",
    indoorTag: "🏢 商场铺",
    streetTag: "🏮 街铺",
    trafficLabel: "人流热度",
    paybackEst: "预计回本",
    daysUnit: "{n} 天",
    affordableTag: "可开店",
    needMoreCash: "还差 {amt}",
    opsCostLabel: "员工与杂费",
    netProfitEst: "预估日净利",
    stockDaysLabel: "库存余量：{cur}/{max} 天",
    noRestockNeeded: "🕹️ 免补货业态（永不断货）",
    restockForAmt: "补满库存 (-{amt})",
    restockAllBtn: "📦 一键补满全部门店 ({amt})",
    restockAllClean: "✅ 全线库存充足",
    maxLevelReached: "🌟 已达最高旗舰等级 (Lv.3)",
    upgradeForAmt: "升级至 Lv.{lv} · {title} (-{amt})",
    noManagerAssigned: "暂无店长（4 名普通店员值班中）",
    unassignBtn: "撤回待命",
    hiredRosterTitle: "麾下店长团队 ({n})",
    noManagersYet: "还没有聘请店长，快去上方今日盲盒挑一位人才吧！",
    stationedAt: "驻店：{plot}",
    idleStandby: "待命中（可随时派驻）",
    traitMatchTag: "✨ 专长契合",
    refreshForAmt: "🔄 换一批 ({amt})",
    alreadyHired: "已收入麾下",
    uniBoostSummary: "永久加成池：⚡+{ops} · 🛡️+{pr} · 🍀+{luck} · SSR率 +{ssr}%",
    uniEffectDesc: "新店长属性保底 ⚡+{ops} / 🛡️+{pr} / 🍀+{luck}，SSR 爆率 +{ssr}%",
    rankBadgeLabel: "当前全港排名：第 #{rank} 名",
    nextRivalGap: "距超越 #{rank} {name} 还差 {amt}",
    topRankAchieved: "👑 已登顶全港首富 No.1！全城霓虹皆为你亮！",
    newsHeader: "📰 全港商业快报",
    filterAllHk: "全港 18 区",
    zoomReset: "复位视图",
    clickPlotHint: "点击任意区域放大选铺 · 滚轮缩放 / 拖拽平移",
    starterRecommend: "💡 开局贴士：先点【深水埗】或【观塘】的亮绿铺位开第一家冰室，赚起第一桶金！",
    eventModalBadge: "⚡ 门店气泡详情 · 时间已暂停",
    eventTargetStore: "事发门店：{district} · {plot}（{shop}）",
    reqPrLocked: "🔒 需驻店店长稳场力 ≥ {req}（当前 {cur}）",
    reqStoresLocked: "🔒 需拥有至少 {req} 家分店",
    eventContinueBtn: "拍板收工，继续搞钱！",
    outcomeCash: "现金变动",
    outcomeRep: "全城口碑",
    outcomeBoost: "今日门店倍率",
    outcomeChainDebuff: "连锁热搜风波：{days} 天 ({pct}%)",
    outcomeMutation: "🧬 店长觉醒变异：{trait}！",
    investedLabel: "累计投入资产",
    lastProfitLabel: "昨日净赚",
    totalEarnedLabel: "累计净赚",
    selectStoreToAssign: "选择要派驻的门店：",
    confirmResetMsg: "确定要清空当前商业帝国存档，从 HK$180,000 重新白手起家吗？",
    kingBannerTitle: "🏆 全港 18 区 54 铺大满贯 · 正式加冕【城市之王】！",
    kingBannerSub: "从深水埗一间小铺到垄断香港十八区，整座维港的霓虹今晚都写着你的名字！",
    wardrobeTitle: "老板换装衣柜 & 维港豪宅车库",
    wardrobeDesc: "用连锁店赚来的真金白银，解锁定制西装、超跑、私人直升机与半山海景顶层，随时拍下你的富豪纪念照！",
    wardrobePreviewCard1: "🏠 居住背景：普通村屋 ➔ 市区唐楼 ➔ 维港海景 ➔ 半山豪宅 ➔ 中环 CBD 顶层",
    wardrobePreviewCard2: "🚁 身旁座驾：共享单车 ➔ 红色小巴 ➔ 敞篷超跑 ➔ 豪华游艇 ➔ 私人直升机",
    wardrobePreviewCard3: "🕶️ 像素穿搭：奶茶围裙 ➔ 旺角潮卫衣 ➔ 中环高定西装 ➔ 纯金城市之王皇冠",
    specialHkust: "🎓 科大校园圈",
    specialPier: "🛸 西贡海傍秘境",
    specialCbd: "🏦 中环金融核心",
    specialTourist: "📸 游客打卡核心",
    butlerPrSupport: "（含大管家 +25 镇场支援）",
    actBadgeShort: "第 {act} 幕",
    actUnlockedBanner: "🔓 {title} 已解锁！{desc}",
    districtLockedDetail: "本区属于【{actTitle}】，总身家达到 {req} 自动开放开店权限！",
    districtLockedProgress: "当前身家 {cur} / {req}",
    districtProfileLabel: "街区客群",
    districtCostTier: "开店门槛 {mult}x · 客单水位 {rev}x",
    fitNeutralTag: "⚖️ 正常发挥",
    strategySwitchedToast: "已切换打法：{name}",
    strategyStockDouble: "📦 2倍耗货",
    bubbleEmptyHint: "全城太平，暂无突发气泡",
    bubbleDaysLeft: "剩 {days} 天",
    bubbleAutoToast: "⏳ 气泡自动结算：【{title}】{outcome}",
    bubbleAutoHandledToast: "🛡️ 店长一键摆平：【{title}】{outcome}",
    bubbleTypeOpportunity: "✨ 奇遇商机",
    bubbleTypeBoom: "🔥 爆单支援",
    bubbleTypeCrisis: "❗ 突发危机",
    trophyBarLabel: "战利品光环",
    trophyNoneYet: "击败首富榜对手解锁永久商业加成",
    trophyUnlockedTag: "✅ 已夺得永久光环",
    trophyLockedTag: "🔒 超越后解锁永久光环",
    saveCodeBtn: "💾 存档码",
    saveCodeModalTitle: "💾 零成本跨设备存档码",
    saveCodeDesc: "复制下方这串专属暗号发给微信/电脑，就能在手机和电脑之间无缝接力你的 18 区商业帝国！",
    saveCodeCopyBtn: "📋 一键复制存档码",
    saveCodeImportBtn: "📥 读取这串存档码",
    saveCodeCopied: "✅ 存档码已复制到剪贴板！",
    saveCodeInvalid: "❌ 存档码格式有误，请确认完整复制。",
    saveCodeLoaded: "✅ 存档恢复成功！欢迎回到你的商业帝国！",
    closeBtn: "关闭",
    shenzhenLabel: "深圳 SHENZHEN · 跨境口岸联动",
    actFilterAll: "全部",
    dailyProfitShort: "日净 {amt}",
    repStatusGreat: "✨ 街坊好评如潮",
    repStatusNormal: "🙂 口碑稳健经营",
    repStatusWarn: "🔥 全城吃瓜热议中",
    hudExpandBtn: "📊 详情 ▾",
    hudCollapseBtn: "▴ 收起",
    touchPanOff: "🖐️ 拖图",
    touchPanOn: "🔒 滑页",
    mobJumpMap: "🗺️ 看地图",
    mobJumpShop: "🏪 开店管店",
    mobJumpMgr: "🧢 抽店长",
    mobJumpRank: "🏆 首富榜",
    mobPlotSelectedHint: "📍 已选中【{name}】· 下滑至管理面板即可开铺！",
    docTitleGame: "城市之王 · King of the City | HKYHUGH",
    harbourWatermark: "VICTORIA HARBOUR · 维多利亚港",
    statLegend: "⚡ 运营力（提营收）· 🛡️ 稳场力（抗危机）· 🍀 奇遇（促爆单）",
    dangerZoneTitle: "⚠️ 危险操作区（不可撤销）"
  },
  tc: {
    dayCardHeader: "營業日程",
    stepDayBtn: "+1 日",
    indoorTag: "🏢 商場舖",
    streetTag: "🏮 街舖",
    trafficLabel: "人流旺度",
    paybackEst: "預計回本",
    daysUnit: "{n} 日",
    affordableTag: "夠錢開舖",
    needMoreCash: "仲差 {amt}",
    opsCostLabel: "伙記同雜費",
    netProfitEst: "預計日淨賺",
    stockDaysLabel: "存貨仲夠：{cur}/{max} 日",
    noRestockNeeded: "🕹️ 免補貨店型（永不斷貨）",
    restockForAmt: "補滿存貨 (-{amt})",
    restockAllBtn: "📦 一鍵補滿全線分店 ({amt})",
    restockAllClean: "✅ 全線貨存充足",
    maxLevelReached: "🌟 已升爆最高旗艦級 (Lv.3)",
    upgradeForAmt: "升級做 Lv.{lv} · {title} (-{amt})",
    noManagerAssigned: "未有店長坐鎮（4 個普通伙記頂緊檔）",
    unassignBtn: "調返總部待命",
    hiredRosterTitle: "旗下店長班底 ({n})",
    noManagersYet: "仲未請店長，快啲去上面今日盲盒抽返個猛人啦！",
    stationedAt: "坐鎮：{plot}",
    idleStandby: "待命中（隨時可調派）",
    traitMatchTag: "✨ 專長啱晒",
    refreshForAmt: "🔄 換批新面孔 ({amt})",
    alreadyHired: "已簽入旗下",
    uniBoostSummary: "永久加成池：⚡+{ops} · 🛡️+{pr} · 🍀+{luck} · SSR率 +{ssr}%",
    uniEffectDesc: "新店長屬性保底 ⚡+{ops} / 🛡️+{pr} / 🍀+{luck}，SSR 爆率 +{ssr}%",
    rankBadgeLabel: "目前全港排名：第 #{rank} 位",
    nextRivalGap: "爭 {amt} 爬過 #{rank} {name}",
    topRankAchieved: "👑 已登頂全港首富 No.1！維港霓虹為你而著！",
    newsHeader: "📰 全港商業快報",
    filterAllHk: "全港 18 區",
    zoomReset: "重設視角",
    clickPlotHint: "撳任何區放大揀舖 · 滾輪縮放 / 拖曳移動",
    starterRecommend: "💡 開局貼士：先撳【深水埗】或【觀塘】啲亮綠吉舖，開第一間冰室搵第一桶金！",
    eventModalBadge: "⚡ 舖頭氣泡詳情 · 時間已暫停",
    eventTargetStore: "事發分店：{district} · {plot}（{shop}）",
    reqPrLocked: "🔒 要坐鎮店長鎮場力 ≥ {req}（而家 {cur}）",
    reqStoresLocked: "🔒 要開夠至少 {req} 間分店",
    eventContinueBtn: "拍板收工，繼續搵真銀！",
    outcomeCash: "現金變動",
    outcomeRep: "全城口碑",
    outcomeBoost: "今日分店倍率",
    outcomeChainDebuff: "全線熱搜風波：{days} 日 ({pct}%)",
    outcomeMutation: "🧬 店長覺醒變異：{trait}！",
    investedLabel: "累計砸落本金",
    lastProfitLabel: "尋日淨賺",
    totalEarnedLabel: "累計淨賺",
    selectStoreToAssign: "揀間分店派過去坐鎮：",
    confirmResetMsg: "確定要洗走而家個商業帝國存檔，由 HK$180,000 重新白手興家？",
    kingBannerTitle: "🏆 全港 18 區 54 舖大滿貫 · 正式登基【城市之王】！",
    kingBannerSub: "由深水埗一間細檔做到稱霸香港十八區，今晚維港啲霓虹燈都寫住你個名！",
    wardrobeTitle: "老闆換衫衣櫃 & 維港豪宅車房",
    wardrobeDesc: "用連鎖店賺返嚟嘅真銀，解鎖高定西裝、超跑、私人直升機同半山海景頂層，隨時影低你張富豪紀念相！",
    wardrobePreviewCard1: "🏠 住邊度：普通村屋 ➔ 市區唐樓 ➔ 維港海景 ➔ 半山豪宅 ➔ 中環 CBD 頂層",
    wardrobePreviewCard2: "🚁 揸咩車：共享單車 ➔ 紅Van小巴 ➔ 開篷超跑 ➔ 豪華遊艇 ➔ 私人直升機",
    wardrobePreviewCard3: "🕶️ 像素穿搭：奶茶圍裙 ➔ 旺角潮衛衣 ➔ 中環高定西裝 ➔ 純金城市之王皇冠",
    specialHkust: "🎓 科大校園圈",
    specialPier: "🛸 西貢海傍秘境",
    specialCbd: "🏦 中環金融核心",
    specialTourist: "📸 遊客打卡熱點",
    butlerPrSupport: "（連大管家 +25 鎮場支援）",
    actBadgeShort: "第 {act} 幕",
    actUnlockedBanner: "🔓 {title} 已解鎖！{desc}",
    districtLockedDetail: "呢區屬於【{actTitle}】，總身家去到 {req} 就會自動開放開舖！",
    districtLockedProgress: "目前身家 {cur} / {req}",
    districtProfileLabel: "街區客路",
    districtCostTier: "開舖門檻 {mult}x · 客單水位 {rev}x",
    fitNeutralTag: "⚖️ 正常發揮",
    strategySwitchedToast: "已轉用打法：{name}",
    strategyStockDouble: "📦 2倍清貨",
    bubbleEmptyHint: "全城太平，暫時冇突發氣泡",
    bubbleDaysLeft: "剩 {days} 日",
    bubbleAutoToast: "⏳ 氣泡自動結算：【{title}】{outcome}",
    bubbleAutoHandledToast: "🛡️ 店長一鍵擺平：【{title}】{outcome}",
    bubbleTypeOpportunity: "✨ 奇遇商機",
    bubbleTypeBoom: "🔥 爆單支援",
    bubbleTypeCrisis: "❗ 突發危機",
    trophyBarLabel: "戰利品光環",
    trophyNoneYet: "贏過首富榜對手解鎖永久商業加成",
    trophyUnlockedTag: "✅ 已奪得永久光環",
    trophyLockedTag: "🔒 爬頭後解鎖永久光環",
    saveCodeBtn: "💾 存檔碼",
    saveCodeModalTitle: "💾 零成本跨裝置存檔碼",
    saveCodeDesc: "複製下面呢串專屬暗號傳俾電話/電腦，就可以喺手機同電腦之間無縫接力你個 18 區商業帝國！",
    saveCodeCopyBtn: "📋 一鍵複製存檔碼",
    saveCodeImportBtn: "📥 讀取呢串存檔碼",
    saveCodeCopied: "✅ 存檔碼已複製到剪貼簿！",
    saveCodeInvalid: "❌ 存檔碼格式唔啱，請確認有冇複製漏字。",
    saveCodeLoaded: "✅ 存檔恢復成功！歡迎返到你個商業帝國！",
    closeBtn: "關閉",
    shenzhenLabel: "深圳 SHENZHEN · 跨境口岸聯動",
    actFilterAll: "全部",
    dailyProfitShort: "日淨 {amt}",
    repStatusGreat: "✨ 街坊好評如潮",
    repStatusNormal: "🙂 口碑穩打穩紮",
    repStatusWarn: "🔥 全城食花生熱議緊",
    hudExpandBtn: "📊 詳情 ▾",
    hudCollapseBtn: "▴ 收起",
    touchPanOff: "🖐️ 拖圖",
    touchPanOn: "🔒 滑頁",
    mobJumpMap: "🗺️ 睇地圖",
    mobJumpShop: "🏪 開舖管舖",
    mobJumpMgr: "🧢 抽店長",
    mobJumpRank: "🏆 首富榜",
    mobPlotSelectedHint: "📍 已揀中【{name}】· 碌落下面管理面板即刻開檔！",
    docTitleGame: "城市之王 · King of the City | HKYHUGH",
    harbourWatermark: "VICTORIA HARBOUR · 維多利亞港",
    statLegend: "⚡ 營運力（提營收）· 🛡️ 鎮場力（抗危機）· 🍀 奇遇（促爆單）",
    dangerZoneTitle: "⚠️ 危險操作區（不可復原）"
  },
  en: {
    dayCardHeader: "Calendar",
    stepDayBtn: "+1 Day",
    indoorTag: "🏢 Mall Unit",
    streetTag: "🏮 Street Shop",
    trafficLabel: "Foot Traffic",
    paybackEst: "Est. Payback",
    daysUnit: "{n}d",
    affordableTag: "Ready",
    needMoreCash: "Need {amt}",
    opsCostLabel: "Staff & Ops",
    netProfitEst: "Est. Net Profit",
    stockDaysLabel: "Stock Left: {cur}/{max} days",
    noRestockNeeded: "🕹️ Coin-Op (Never Runs Out)",
    restockForAmt: "Restock Full (-{amt})",
    restockAllBtn: "📦 Restock All ({amt})",
    restockAllClean: "✅ All Stocked",
    maxLevelReached: "🌟 Max Flagship Tier (Lv.3)",
    upgradeForAmt: "Upgrade to Lv.{lv} · {title} (-{amt})",
    noManagerAssigned: "No Manager (4 regular staff holding the fort)",
    unassignBtn: "Recall to HQ",
    hiredRosterTitle: "Your Manager Roster ({n})",
    noManagersYet: "No managers hired yet — roll a candidate from Today's Mystery Box above!",
    stationedAt: "At: {plot}",
    idleStandby: "On Standby (Ready to assign)",
    traitMatchTag: "✨ Specialty Fit",
    refreshForAmt: "🔄 Refresh ({amt})",
    alreadyHired: "Hired",
    uniBoostSummary: "Permanent Buffs: ⚡+{ops} · 🛡️+{pr} · 🍀+{luck} · SSR +{ssr}%",
    uniEffectDesc: "New manager stat floor ⚡+{ops} / 🛡️+{pr} / 🍀+{luck}, SSR rate +{ssr}%",
    rankBadgeLabel: "HK Rich List Rank: #{rank}",
    nextRivalGap: "{amt} behind #{rank} {name}",
    topRankAchieved: "👑 #1 Richest Legend in Hong Kong! The harbour glows for you!",
    newsHeader: "📰 HK STREET WIRE",
    filterAllHk: "All 18 Districts",
    zoomReset: "Reset View",
    clickPlotHint: "Click any district to zoom in · Scroll to zoom / Drag to pan",
    starterRecommend: "💡 Starter Tip: Click a glowing green plot in Sham Shui Po or Kwun Tong to open your first HK Ice Room!",
    eventModalBadge: "⚡ INCIDENT BUBBLE · Clock Paused",
    eventTargetStore: "Branch: {district} · {plot} ({shop})",
    reqPrLocked: "🔒 Requires Manager Chill ≥ {req} (Now {cur})",
    reqStoresLocked: "🔒 Requires at least {req} branches",
    eventContinueBtn: "Deal Done — Back to Business!",
    outcomeCash: "Cash Impact",
    outcomeRep: "City Rep",
    outcomeBoost: "Today's Branch Boost",
    outcomeChainDebuff: "Chainwide Fallout: {days}d ({pct}%)",
    outcomeMutation: "🧬 Manager Awakened: {trait}!",
    investedLabel: "Capital Invested",
    lastProfitLabel: "Last Day Net",
    totalEarnedLabel: "Lifetime Profit",
    selectStoreToAssign: "Assign to branch:",
    confirmResetMsg: "Wipe your current empire and restart fresh with HK$180,000?",
    kingBannerTitle: "🏆 ALL 18 DISTRICTS & 54 PLOTS CONQUERED · KING OF THE CITY!",
    kingBannerSub: "From one tiny stall in Sham Shui Po to all 18 districts — every neon sign in Hong Kong spells your name tonight!",
    wardrobeTitle: "Boss Pixel Wardrobe & Harbour Garage",
    wardrobeDesc: "Spend your empire profits on bespoke suits, supercars, private helicopters, and Mid-Levels penthouses — with instant commemorative PNG snapshots!",
    wardrobePreviewCard1: "🏠 Homes: Village House ➔ Walk-Up Flat ➔ Harbour View ➔ Mid-Levels Villa ➔ Central Penthouse",
    wardrobePreviewCard2: "🚁 Rides: Bike ➔ Red Minibus ➔ Convertible Supercar ➔ Luxury Yacht ➔ Private Helicopter",
    wardrobePreviewCard3: "🕶️ Outfits: Tea Apron ➔ Mong Kok Streetwear ➔ Central Bespoke Suit ➔ Solid Gold Crown",
    specialHkust: "🎓 HKUST Campus",
    specialPier: "🛸 Sai Kung UFO Pier",
    specialCbd: "🏦 Central Financial Core",
    specialTourist: "📸 Tourist Magnet",
    butlerPrSupport: "(+25 HQ Butler Support)",
    actBadgeShort: "Act {act}",
    actUnlockedBanner: "🔓 {title} Unlocked! {desc}",
    districtLockedDetail: "Belongs to {actTitle}. Reach {req} net worth to unlock expansion here!",
    districtLockedProgress: "Current Net Worth {cur} / {req}",
    districtProfileLabel: "Local Crowd",
    districtCostTier: "Setup {mult}x · Revenue Tier {rev}x",
    fitNeutralTag: "⚖️ Standard Fit",
    strategySwitchedToast: "Strategy switched: {name}",
    strategyStockDouble: "📦 2x Stock Burn",
    bubbleEmptyHint: "Streets are calm — no active bubbles",
    bubbleDaysLeft: "{days}d left",
    bubbleAutoToast: "⏳ Auto-settled: [{title}] {outcome}",
    bubbleAutoHandledToast: "🛡️ Manager handled: [{title}] {outcome}",
    bubbleTypeOpportunity: "✨ Golden Opportunity",
    bubbleTypeBoom: "🔥 Viral Rush",
    bubbleTypeCrisis: "❗ Street Crisis",
    trophyBarLabel: "Trophy Buffs",
    trophyNoneYet: "Overtake Rich List rivals for permanent perks",
    trophyUnlockedTag: "✅ Permanent Perk Active",
    trophyLockedTag: "🔒 Overtake to Unlock Perk",
    saveCodeBtn: "💾 Save Code",
    saveCodeModalTitle: "💾 Cross-Device Save Code",
    saveCodeDesc: "Copy this code to transfer your 18-district empire seamlessly between phone and laptop!",
    saveCodeCopyBtn: "📋 Copy Save Code",
    saveCodeImportBtn: "📥 Load This Save Code",
    saveCodeCopied: "✅ Save code copied to clipboard!",
    saveCodeInvalid: "❌ Invalid save code. Please make sure the full string was copied.",
    saveCodeLoaded: "✅ Empire restored! Welcome back, Boss!",
    closeBtn: "Close",
    shenzhenLabel: "SHENZHEN · CROSS-BORDER PORTS",
    actFilterAll: "All",
    dailyProfitShort: "Net {amt}/d",
    repStatusGreat: "✨ Beloved Across Town",
    repStatusNormal: "🙂 Solid Street Cred",
    repStatusWarn: "🔥 Trending on Forums",
    hudExpandBtn: "📊 Stats ▾",
    hudCollapseBtn: "▴ Hide",
    touchPanOff: "🖐️ Pan",
    touchPanOn: "🔒 Scroll",
    mobJumpMap: "🗺️ Map",
    mobJumpShop: "🏪 Shops",
    mobJumpMgr: "🧢 Hire",
    mobJumpRank: "🏆 Rivals",
    mobPlotSelectedHint: "📍 Selected [{name}] · Scroll down to the control dock to build!",
    docTitleGame: "King of the City · 18-District HK Tycoon | HKYHUGH",
    harbourWatermark: "VICTORIA HARBOUR",
    statLegend: "Stats: ⚡ Hustle (Revenue) · 🛡️ Chill (Defense) · 🍀 Luck (Viral Rush)",
    dangerZoneTitle: "⚠️ Danger Zone (Irreversible)"
  }
};

function detectInitialLang() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (VALID_LANGS.includes(saved)) return saved;
    const siteLang = localStorage.getItem("cool01-language");
    if (siteLang === "en") return "en";
    if (siteLang === "tc") return "tc";
    if (siteLang === "zh") return "sc";
    const nav = String(navigator?.language || "").toLowerCase();
    if (nav.startsWith("en")) return "en";
    if (nav.includes("hk") || nav.includes("tw") || nav.includes("mo") || nav.includes("hant")) return "tc";
  } catch (_) {
    // ignore storage errors
  }
  return "sc";
}

export function initI18n(loadedLocales) {
  uiMessages = loadedLocales || { sc: {}, tc: {}, en: {} };
  syncDocLang();
}

function syncDocLang() {
  if (typeof document !== "undefined") {
    document.documentElement.lang =
      currentLang === "en" ? "en" : currentLang === "tc" ? "zh-HK" : "zh-CN";
  }
}

export function getLang() {
  return currentLang;
}

export function setLang(nextLang) {
  if (!VALID_LANGS.includes(nextLang) || nextLang === currentLang) return;
  currentLang = nextLang;
  try {
    localStorage.setItem(STORAGE_KEY, currentLang);
    localStorage.setItem("cool01-language", currentLang === "sc" ? "zh" : currentLang);
  } catch (_) {
    // ignore
  }
  syncDocLang();
  window.dispatchEvent(new CustomEvent("cityking:lang", { detail: { lang: currentLang } }));
}

export function L(trilingualObj) {
  if (!trilingualObj) return "";
  if (typeof trilingualObj === "string") return trilingualObj;
  return trilingualObj[currentLang] || trilingualObj.sc || trilingualObj.tc || trilingualObj.en || "";
}

export function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;"
  }[char]));
}

export function T(key, vars = {}) {
  const dict = Object.hasOwn(uiMessages, currentLang) ? uiMessages[currentLang] : {};
  const extra = Object.hasOwn(EXTRA_UI, currentLang) ? EXTRA_UI[currentLang] : {};
  let raw = Object.hasOwn(dict, key) ? dict[key] : Object.hasOwn(extra, key) ? extra[key] : key;
  for (const [k, v] of Object.entries(vars)) {
    raw = raw.replaceAll(`{${k}}`, String(v));
  }
  return raw;
}

export function formatHKD(amount, compact = false) {
  const sign = amount < 0 ? "-" : "";
  const abs = Math.abs(Math.round(amount || 0));
  if (compact) {
    if (currentLang === "en") {
      if (abs >= 1_000_000_000) return `${sign}HK$${(abs / 1_000_000_000).toFixed(2)}B`;
      if (abs >= 1_000_000) return `${sign}HK$${(abs / 1_000_000).toFixed(abs >= 100_000_000 ? 1 : 2)}M`;
      if (abs >= 10_000) return `${sign}HK$${(abs / 1_000).toFixed(1)}k`;
      return `${sign}HK$${abs.toLocaleString("en-US")}`;
    }
    if (abs >= 100_000_000) {
      const unit = currentLang === "tc" ? "億" : "亿";
      return `${sign}HK$${(abs / 100_000_000).toFixed(2)}${unit}`;
    }
    if (abs >= 10_000) {
      const unit = currentLang === "tc" ? "萬" : "万";
      return `${sign}HK$${(abs / 10_000).toFixed(abs >= 1_000_000 ? 1 : 2)}${unit}`;
    }
  }
  return `${sign}HK$${abs.toLocaleString("en-US")}`;
}
