# Kimi 3.1 Pro 作战指令 #02：《城市之王 · King of the City》Stage-1 三语（简/繁/英）核心数据包与校验脚本生成

> **给作者的使用说明**：
> 1. **强烈建议新开一个独立的 Kimi 3.1 Pro 聊天窗口**（避免与之前的财报对话上下文混杂）。
> 2. 如果你在本地 IDE / CLI 让 Kimi 直接读写工作区：直接让它阅读 `cool01/game/BLUEPRINT.md` 与本指令文件 `cool01/research/kimi-prompts/02_game_stage1_data_mission.md` 并执行。
> 3. 如果你在网页端用 Kimi：直接复制下方分割线 `---` 后的全部内容发给它（无需上传任何 PDF！）。等它生成并跑通 `validate_game.py` 后告诉我，我立刻接手把香港 49 铺位交互地图与半自动经营引擎点亮！

---

你好 Kimi！你现在是我的**独立游戏主策划（擅长《开罗游戏》数值平衡 + GTA 式港味黑色幽默）+ 数据架构工程师**。
我们正在 `cool01/game/` 目录下开发一款纯好玩、零枯燥说教的香港商业大亨网页游戏 —— **《城市之王 · King of the City》**（Stage 1：核心经营骨架 MVP）。

请仔细遵循以下架构规范与 JSON Schema，一次性高质量生成 **6 份核心三语 JSON 数据文件 + 1 份 Python 自动化体检脚本**，并在完成后运行该 Python 脚本自检直到 100% PASS。

---

## 一、全局最高铁律（必须 100% 严格遵守！）

1. **物理隔离铁律（严禁越界修改！）**：
   - 你**只能**在 `cool01/game/data/` 和 `cool01/game/scripts/` 目录下新建/写入下方指定的 **7 个文件**！
   - **绝对禁止**修改或触碰 `cool01/index.html`、`cool01/workbench/`、`cool01/tools/`、`cool01/assets/`、`cool01/data/` 等任何主站已有文件！也**不要**自行编写游戏的 HTML/CSS/JS 前端代码（前端地图与交互引擎由主程 Antigravity 统一开发）。
2. **纯正三语（`sc` 简体 / `tc` 港式地道繁体 / `en` 美式冷幽默英文）铁律**：
   - 所有给玩家看的文字字段，**一律**使用严格对称的三语对象：`{ "sc": "...", "tc": "...", "en": "..." }`。
   - **`tc`（繁体）必须使用地道香港粤语书面/口语风味**（例如：`冰室`、`八號風球`、`散戶炒股廳`、`蛇王大師`、`銅鑼灣收租婆`、`盲盒舖`、`大排檔`、`打風`），**严禁把简体字机械缺字漏翻或直接原样复制简体字充当繁体**！
   - **`en`（英文）要有 GTA / 独立游戏式的地道美式幽默与梗感**，绝不写生硬中式直译。
3. **风格铁律（好玩第一、零枯燥专业术语说教）**：
   - 严禁在游戏台词里出现“资产负债表、IFRS 16 租赁负债、折现率、经营杠杆”等上课式词汇！全部转化为接地气的开店爽感、街头八卦与无厘头黑色幽默。

---

## 二、需要你创建并写入的 7 个文件清单与精确 Schema

### 文件 1：`cool01/game/data/districts_and_plots.json`
构建香港 **10 大商圈** 与 **精确 49 个地标铺位**。
地图采用 `1000 × 700` 矢量画布坐标系（左上 `(0,0)`，右下 `(1000,700)`；维多利亚港位于 `y: 575..605` 之间，九龙与新界在上方 `y < 570`，港岛在下方 `y > 610`）。
**硬性约束**：49 个铺位的 `(x, y)` 坐标必须严格落入所属商圈规定的 `bounds` 矩形内，且**任意两个铺位之间的欧氏距离必须 `>= 28` 像素**（防止地图图标重叠！）。

10 大商圈 ID、铺位数量（合计 **49**）与坐标范围必须严格如下：
1. `d01_sham_shui_po`（深水埗，**5 铺**，`tier: "starter"`，`bounds: {xMin: 355, xMax: 465, yMin: 325, yMax: 405}`，日租范围 `1600–2400`，`trafficMultiplier: 0.90–1.05`）
2. `d02_yuen_long`（元朗 & 屯门，**4 铺**，`tier: "starter"`，`bounds: {xMin: 130, xMax: 275, yMin: 135, yMax: 255}`，日租范围 `1500–2200`，`trafficMultiplier: 0.88–1.02`）
3. `d03_kwun_tong`（观塘工业区，**5 铺**，`tier: "starter"`，`bounds: {xMin: 630, xMax: 745, yMin: 375, yMax: 475}`，日租范围 `2000–2900`，`trafficMultiplier: 0.95–1.12`）
4. `d04_sha_tin`（沙田 & 荃湾，**5 铺**，`tier: "mid"`，`bounds: {xMin: 340, xMax: 535, yMin: 175, yMax: 280}`，日租范围 `3200–4500`，`trafficMultiplier: 1.15–1.32`，多设 `isIndoor: true` 商场铺）
5. `d05_yau_ma_tei`（油麻地 & 庙街，**5 铺**，`tier: "mid"`，`bounds: {xMin: 445, xMax: 550, yMin: 435, yMax: 495}`，日租范围 `3000–4200`，`trafficMultiplier: 1.12–1.30`）
6. `d06_mong_kok`（旺角，**6 铺**，`tier: "mid"`，`bounds: {xMin: 480, xMax: 595, yMin: 330, yMax: 420}`，日租范围 `4800–6800`，`trafficMultiplier: 1.38–1.65`）
7. `d07_sai_kung`（西贡 & 清水湾，**4 铺**，`tier: "secret"`，`bounds: {xMin: 775, xMax: 910, yMin: 245, yMax: 435}`，日租范围 `2400–3800`，`trafficMultiplier: 1.00–1.25`；**其中必须有 1 铺设 `"specialTag": "hkust"` 代表科大校园铺，1 铺设 `"specialTag": "sai_kung_pier"` 代表西贡深夜海傍铺**！）
8. `d08_causeway_bay`（铜锣湾 & 湾仔，**5 铺**，`tier: "prime"`，`bounds: {xMin: 575, xMax: 720, yMin: 612, yMax: 672}`，日租范围 `8500–12500`，`trafficMultiplier: 1.70–2.05`）
9. `d09_tsim_sha_tsui`（尖沙咀，**5 铺**，`tier: "prime"`，`bounds: {xMin: 465, xMax: 595, yMin: 512, yMax: 565}`，日租范围 `8000–11800`，`trafficMultiplier: 1.65–1.98`）
10. `d10_central`（中环 CBD & 半山，**5 铺**，`tier: "prime"`，`bounds: {xMin: 395, xMax: 540, yMin: 615, yMax: 675}`，日租范围 `11000–16500`，`trafficMultiplier: 1.90–2.35`，至少 1 铺设 `"specialTag": "central_cbd"`）

JSON 结构示例：
```json
{
  "mapViewBox": { "width": 1000, "height": 700 },
  "districts": [
    {
      "id": "d01_sham_shui_po",
      "tier": "starter",
      "plotCount": 5,
      "bounds": { "xMin": 355, "xMax": 465, "yMin": 325, "yMax": 405 },
      "name": { "sc": "深水埗", "tc": "深水埗", "en": "Sham Shui Po" },
      "vibe": {
        "sc": "草根创业圣地：电脑城宅男与街坊阿伯齐聚，房租全港最良心。",
        "tc": "草根創業聖地：黃金腦場宅男同街坊阿伯齊聚，舖租全港最良心。",
        "en": "Grassroots hustle hub: gadget geeks and neighborhood uncles, cheapest rent in town."
      },
      "monopolyBonus": {
        "rentDiscountPct": 15,
        "trafficBoostPct": 25,
        "bannerText": {
          "sc": "你已称霸深水埗！鸭寮街所有档主见你都叫一声哥！",
          "tc": "你已稱霸深水埗！鴨寮街所有檔主見你都叫一聲大佬！",
          "en": "You rule Sham Shui Po! Every Apliu Street vendor bows as you pass!"
        }
      }
    }
  ],
  "plots": [
    {
      "id": "p01",
      "districtId": "d01_sham_shui_po",
      "x": 368,
      "y": 342,
      "isIndoor": false,
      "specialTag": null,
      "baseRentDaily": 1650,
      "trafficMultiplier": 0.92,
      "name": { "sc": "鸭寮街转角档", "tc": "鴨寮街轉角檔", "en": "Apliu St. Corner Stall" },
      "flavor": {
        "sc": "隔壁阿叔每天放粤曲，路过买冻柠茶的人络绎不绝。",
        "tc": "隔籬阿叔日日播粵曲，行過買凍檸茶嘅街坊絡繹不絕。",
        "en": "Next-door uncle blasts Cantonese opera all day; thirsty bargain hunters never stop walking by."
      }
    }
  ]
}
```

---

### 文件 2：`cool01/game/data/shop_types.json`
严格定义 **7 大特色店型**（`id` 必须严格使用：`tea_cafe`, `blind_box`, `night_hotpot`, `coffee_lab`, `neon_retail`, `retro_arcade`, `stock_lounge`），数值平衡需满足“投资回本周期约 14–22 游戏天，高阶店型配合核心区爆发力更强”：

```json
{
  "shopTypes": [
    {
      "id": "tea_cafe",
      "icon": "🧋",
      "openCost": 120000,
      "baseDailyRevenue": 11500,
      "dailyStaffAndOpsCost": 2800,
      "restockCostPerDay": 1600,
      "maxStockDays": 6,
      "viralWeight": 1.0,
      "marketSensitivity": 0.1,
      "bestDistricts": ["d01_sham_shui_po", "d02_yuen_long", "d03_kwun_tong", "d06_mong_kok"],
      "districtFitBonusPct": 20,
      "name": { "sc": "港式冰室茶饮", "tc": "港式冰室茶飲", "en": "HK Ice Room & Tea" },
      "themeTag": { "sc": "稳健开荒 · 抗跌神店", "tc": "穩陣開荒 · 抗跌神店", "en": "Steady Starter · Recession-Proof" },
      "desc": { "sc": "...", "tc": "...", "en": "..." },
      "upgrades": [
        { "level": 1, "cost": 0, "revenueMult": 1.0, "title": { "sc": "街坊铁皮档", "tc": "街坊鐵皮檔", "en": "Alleyway Tea Stall" } },
        { "level": 2, "cost": 95000, "revenueMult": 1.45, "title": { "sc": "霓虹卡座冰室", "tc": "霓虹卡座冰室", "en": "Neon Booth Ice Room" } },
        { "level": 3, "cost": 240000, "revenueMult": 2.1, "title": { "sc": "全港手打茶王旗舰", "tc": "全港手打茶王旗艦", "en": "Citywide Tea-King Flagship" } }
      ]
    }
  ]
}
```
*(特别注意：`retro_arcade` 复古街机夹公仔设 `"maxStockDays": 0, "restockCostPerDay": 0` 代表免日常食材补货烦恼；`blind_box` 设 `"viralWeight": 2.2`；`stock_lounge` 霓虹炒股散户厅设 `"openCost": 650000, "baseDailyRevenue": 36000, "marketSensitivity": 1.0` 代表完全吃满股市疯牛/股灾波动！)*

---

### 文件 3：`cool01/game/data/managers_and_unis.json`
包含：
1. `namePool`：至少 **20 个港味姓氏** + **24 个搞笑花名/外号**（三语，随机拼出如“陈·兰桂坊车神”“黄·算盘精”）；
2. `traits`：**12 个天赋词条**——其中 10 个常规抽卡池词条（`"inGachaPool": true`，涵盖 `R` / `SR` / `SSR`，必须包含如天选社牛、极速摇茶手、中环冷面杀手、玄学锦鲤、摸鱼鬼才/蛇王大师等），外加 **2 个事件专属神话变异词条（`"inGachaPool": false, "rarity": "MYTHIC"`）**：
   - `"alien_boost"`（🛸 星际改造人：西贡外星人实验产物，运营/稳场/奇遇全 `+25`，营收 `+35%`）
   - `"matrix_neo"`（🕶️ 矩阵觉醒者：看穿代码世界的天选打工人，三维锁定 `99`，营收 `+50%` 且免疫一切奇葩差评！）
3. `universities`：**5 所香港高校演讲配置**（`hkust`, `hku`, `cuhk`, `polyu`, `ive`）：

```json
{
  "namePool": {
    "surnames": [{ "sc": "陈", "tc": "陳", "en": "Chan" }],
    "nicknames": [{ "sc": "摇茶狂魔", "tc": "搖茶狂魔", "en": "Boba Shaker" }]
  },
  "traits": [
    {
      "id": "central_killer",
      "rarity": "SSR",
      "inGachaPool": true,
      "name": { "sc": "中环冷面杀手", "tc": "中環冷面殺手", "en": "Central Stone-Cold Closer" },
      "desc": {
        "sc": "眼神比冻柠茶还冷，坐镇炒股厅或咖啡馆营收 +25%，奇葩客不敢造次。",
        "tc": "眼神凍過少冰檸茶，坐鎮炒股廳或咖啡館營收 +25%，西客唔敢搞事。",
        "en": "Icy stare colder than iced lemon tea. +25% revenue in Stock Lounges or Coffee Labs; Karens back off instantly."
      },
      "effects": {
        "revBonusPct": 25,
        "salaryMult": 1.25,
        "crisisShieldPct": 35,
        "viralBonusPct": 10,
        "preferredShopTypes": ["stock_lounge", "coffee_lab"],
        "slackerChancePct": 0
      }
    }
  ],
  "universities": [
    {
      "id": "hkust",
      "lectureCost": 180000,
      "cooldownDays": 10,
      "statFloorBoost": { "ops": 6, "pr": 2, "luck": 2 },
      "ssrRateBoostPct": 4,
      "name": { "sc": "香港科技大学 (HKUST)", "tc": "香港科技大學 (HKUST)", "en": "HKUST (Clear Water Bay)" },
      "campusJoke": {
        "sc": "你在无敌海景讲堂聊怎么躺着赚钱，台下商学院学霸连夜用 Python 算出了最优摇茶配方！",
        "tc": "你喺無敵海景講堂傾點樣躺平賺錢，台下商學院學霸連夜用 Python 算出最優搖茶配方！",
        "en": "You spoke at the sea-view lecture theater; SBM students stayed up all night optimizing boba margins in Python!"
      }
    }
  ]
}
```

---

### 文件 4：`cool01/game/data/rivals.json`
创建 **全港商业首富榜 Top 10** 中的 **9 位搞笑本土虚构对手**（按 `netWorthHkd` 从低到高排序：从第 9 名 `HK$450,000` 一路递增至第 1 名终极 Boss `HK$160,000,000`，让玩家以 `HK$250,000` 第 10 名开局时，前 5 分钟就能爽快超车第 9、第 8 名，一路平滑攀升到终局！）：

```json
{
  "rivals": [
    {
      "id": "rival_09",
      "initialRank": 9,
      "avatar": "🍢",
      "netWorthHkd": 450000,
      "storeCount": 2,
      "name": { "sc": "旺角鱼蛋强", "tc": "旺角魚蛋強", "en": "Fishball Keung of Mong Kok" },
      "title": { "sc": "街头咖喱霸主", "tc": "街頭咖喱霸主", "en": "Curry Street-Cart Baron" },
      "overtakeQuote": {
        "sc": "唔系吧？！我笃了十年鱼蛋，居然这么快被你超车？！",
        "tc": "唔係啩？！我篤咗十年魚蛋，居然咁快俾你爬頭？！",
        "en": "No way! Ten years skewering curry fishballs and you pass me already?!"
      }
    }
  ]
}
```

---

### 文件 5：`cool01/game/data/events_and_news.json`
包含三大板块：
1. `dailyEnvironments`：**8 种每日全城天气 + 港股情绪组合**（`sunny_normal`, `weekend_boom`, `typhoon_8`, `concert_night`, `golden_week`, `northbound_weekend`, `bull_market_frenzy`, `black_friday_crash`, `uni_final_week` —— 可做 8–9 种，包含 `streetTrafficMult`, `indoorTrafficMult`, `stockLoungeMult`, `specialTagMult` 如 `{"hkust": 2.8}`）；
2. `interactiveEvents`：**8 个 Stage-1 精选高能 GTA 式黑色幽默弹窗试玩事件**（模块化设计，必须包含：① **西贡深夜外星人抓店长做脑实验** `managerMutation: "alien_boost"`；② **收银机敲 `↑↑↓↓←→←→` 矩阵觉醒 99 满级** `managerMutation: "matrix_neo"`；③ **直播空杯碰瓷大妈** 失败触发全连锁连跌 3 天 `chainDebuffDays: 3, chainRevMult: 0.75`；④ **顶流巨星突袭打卡排队百米** 支持 `dispatchFromNearby: true` 跨店抽调爆赚；⑤ **炒股厅亏钱大叔怪 Wi-Fi 慢 0.1 秒**；⑥ **黑心财团隔壁开店 5 折恶意狙击**；⑦ **2036 年穿越股民留神秘代码纸条**；⑧ **包租婆看你赚钱笑眯眯半夜谈加租**）；
3. `newsTicker`：**30 条《全港商业快报》底部跑马灯三语冷幽默短讯**！

`interactiveEvents` 单条结构规范：
```json
{
  "id": "evt_saikung_alien",
  "category": "supernatural",
  "trigger": {
    "minStores": 2,
    "districtId": "d07_sai_kung",
    "shopType": null,
    "oneTimeOnly": true
  },
  "title": {
    "sc": "🛸 西贡深夜第三类接触！",
    "tc": "🛸 西貢深夜第三類接觸！",
    "en": "🛸 Close Encounters in Sai Kung!"
  },
  "story": {
    "sc": "凌晨三点，一架静音飞碟悬停在你的西贡分店门口，三个穿黑西装的灰人进来买宵夜，顺手把正在打瞌睡的店长吸进飞碟做了两小时“量子脑开发”……",
    "tc": "凌晨三點，一架靜音飛碟停喺你間西貢分店門口，三個著黑西裝嘅外星灰人入嚟買宵夜，順手將釣緊魚嘅店長吸上飛碟做咗兩個鐘「量子腦開發」……",
    "en": "At 3 AM, a silent UFO hovers outside your Sai Kung branch. Three grey aliens in Men-in-Black suits order takeout—and beam your sleepy manager aboard for a two-hour 'quantum brain upgrade'..."
  },
  "choices": [
    {
      "id": "c1",
      "label": {
        "sc": "淡定收下外星币，欢迎星际店长归队！",
        "tc": "淡定收低外星幣，歡迎星際店長歸隊！",
        "en": "Accept their space cash & welcome your cosmic manager back!"
      },
      "reqPrStat": 0,
      "reqMinStores": 0,
      "outcome": {
        "sc": "店长双眼泛着紫光回到岗位，心算速度堪比量子计算机！获得神话词条【星际改造人】，全属性永久暴涨 +25！",
        "tc": "店長雙眼發住紫光返到崗位，心算快過量子電腦！獲得神話詞條【星際改造人】，全屬性永久暴漲 +25！",
        "en": "Your manager returns with glowing purple eyes and quantum-level mental math! Unlocked Mythic trait [Cosmic Cyborg] (+25 to all stats permanently)!"
      },
      "effects": {
        "cashDelta": 50000,
        "repDelta": 5,
        "chainDebuffDays": 0,
        "chainRevMult": 1.0,
        "storeBoostTodayMult": 2.0,
        "managerMutation": "alien_boost",
        "dispatchFromNearby": false
      }
    }
  ]
}
```

---

### 文件 6：`cool01/game/data/ui_locales.json`
提供对称的 `{ "sc": {...}, "tc": {...}, "en": {...} }` 界面静态词条字典，至少涵盖以下核心键名（可合理扩充辅助键，但三语键集合必须 100% 一致）：
`gameTitle`, `gameSubtitle`, `backToHub`, `cool04Teaser`, `dayLabel`, `cashLabel`, `netWorthLabel`, `reputationLabel`, `storesCountLabel`, `dailyProfitLabel`, `speedPause`, `speed1x`, `speed2x`, `speed4x`, `soundOn`, `soundOff`, `autoRestockLocked`, `autoRestockActive`, `hqButlerLocked`, `hqButlerActive`, `tabMap`, `tabManagers`, `tabUniversities`, `tabLeaderboard`, `tabWardrobeTeaser`, `emptyPlotTitle`, `chooseShopType`, `openShopBtn`, `dailyRent`, `estDailyRev`, `districtFitTag`, `monopolyProgress`, `monopolyActiveTag`, `storeLevel`, `upgradeStoreBtn`, `restockBtn`, `stockFull`, `stockLowWarn`, `assignManager`, `swapManager`, `gachaTitle`, `refreshGachaBtn`, `hireBtn`, `statOps`, `statPr`, `statLuck`, `uniTitle`, `giveLectureBtn`, `uniCooldown`, `leaderboardTitle`, `youLabel`, `overtakeBannerPrefix`, `reputationDebuffWarn`, `saveResetBtn`, `wardrobeStage3Note`.

---

### 文件 7：`cool01/game/scripts/validate_game.py`
仅使用 Python 标准库（`json`, `math`, `pathlib`）编写严格的自动化审计脚本，定位 `Path(__file__).resolve().parents[1] / "data"`，自动执行以下检查并打印《城市之王 Stage-1 数据与三语完整性体检报告》：
1. **49 铺位与地理防重叠检查**：
   - 验证 `districts` 数量 == 10，`plots` 数量 == **49**，且各区实际铺位数与 `plotCount` 严格相等；
   - 验证每个 `plot` 的 `(x, y)` 严格位于对应商圈 `bounds` 内；
   - 验证**任意两铺位 `(x1, y1)` 与 `(x2, y2)` 之间的距离 `math.hypot(x1-x2, y1-y2) >= 28.0`**（如有任何两点太近导致撞车，报错指出具体 `id` 并修正坐标！）；
   - 验证至少包含 `"hkust"`, `"sai_kung_pier"`, `"central_cbd"` 三个 `specialTag`。
2. **跨表 ID 引用与数值合法性检查**：
   - 验证 7 大店型 ID 齐全、`upgrades` 为 1/2/3 三级递增；
   - 验证 12 个词条（含 `"alien_boost"` 与 `"matrix_neo"`）、5 所高校、9 位递增身家的首富对手、>=8 种天气、>=8 个互动事件、>=30 条跑马灯快报全部非空且引用 ID 合法。
3. **100% 三语（`sc` / `tc` / `en`）防漏翻与繁简区分扫描**：
   - 递归遍历全部 6 个 JSON 文件：凡是字典包含 `sc`、`tc`、`en` 中任意一个键，必须**同时包含 `sc`、`tc`、`en` 三键且全部为非空字符串**；
   - 检查 `ui_locales.json` 的 `sc`、`tc`、`en` 顶层键集合 100% 完全一致；
   - 抽检长文本字段（长度 >= 12 的中文句子），确保 `tc` 确实包含繁体特征字符而非整包偷懒复制 `sc`！
4. 全部通过打印 `PASS` 并以退出码 `0` 结束；否则打印具体错误明细并以退出码 `1` 结束。

请完成全部 7 个文件的创建，并亲自运行 `python cool01/game/scripts/validate_game.py` 确保零报错 PASS！
