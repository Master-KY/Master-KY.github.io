# 《Kimi 3.1 Pro 作战指令 03：〈城市之王 v2.0〉真·香港 18 区 54 铺 + 2 小时四幕经济 + 30 条气泡事件三语数据包》

> **使用方法**：请打开一个**全新的 Kimi 3.1 Pro 窗口**（开启本地工作区读写权限，指向 `g:\我的雲端硬碟\Cool Stuff\cool01`），把以下整份指令完整发给 Kimi 执行。

---

你好 Kimi！我们正在将 `g:\我的雲端硬碟\Cool Stuff\cool01\game\` 下的港式黑色幽默商业经营游戏 **《城市之王 · King of the City》** 全面重制升级至 **v2.0 正式版**。

请先阅读 `cool01/game/BLUEPRINT.md` 了解 v2.0 总体架构。Antigravity 总架构师已经用香港官方 18 区与深圳南岸 GeoJSON 生成并锁定了真实地理矢量底图 `cool01/game/data/hk18_geography.json`（`1100 × 760` 画布），并通过 Python 数学仿真锁定了 **~2 小时四幕式通关数值曲线** 与 **54 个绝对落在各区真实陆地多边形内的精确铺位坐标**。

你的任务是严格按下方 **v2.0 JSON Schema 与精确坐标/数值表**，一次性升级生成 **6 个三语（`sc` 简体 / `tc` 地道港式粤语繁体 / `en` 美式黑色幽默英语）数据文件** 与 **v2.0 自动化体检脚本 `validate_game.py`**，并在本地运行至 `PASS`！

---

## 零、物理隔离铁律（违反即失败！）

1. **严禁修改或覆盖 `cool01/game/data/hk18_geography.json`**！（它是锁定的真实 18 区 + 深圳口岸 + 6 条主干道 SVG 矢量文件，你的校验脚本只能只读校验它）。
2. **严禁修改 `cool01/game/index.html`、`cool01/game/css/*`、`cool01/game/js/*` 以及 `cool01/game/` 以外的任何主站文件**！前端视图与引擎将由 Antigravity 接手重构。
3. **绝对禁止出现任何枯燥会计/金融教科书术语说教**：全文三语严禁出现 `IFRS`、`GAAP`、`资产负债表`、`資產負債表`、`折现率`、`折現率`、`WACC`、`EBITDA`、`现金流量表` 等字眼！好玩第一、地道港式街头幽默第一！
4. **三语质量硬指标**：
   - `sc`：鲜活接地气的现代简体中文；
   - `tc`：**必须是真·香港地道粤语口语繁体**（善用 `舖`、`搵銀`、`伙記`、`排長龍`、`食白果`、`爬頭`、`篤魚蛋`、`八號風球`、`蹭冷氣`、`北上掃貨` 等地道表达，严禁偷懒放简体字，严禁与 `sc` 完全相同！）；
   - `en`：地道 GTA / *Two Point* 式冷幽默英文，不要机翻腔！

---

## 一、你需要生成/覆盖的 7 个目标文件清单

全部位于 `cool01/game/` 下：
1. `cool01/game/data/districts_and_plots.json`（**真·香港 18 区 + 54 个精确铺位**）
2. `cool01/game/data/shop_types.json`（**7 大店型 v2 平衡版 + 3 种单店经营打法 `operatingStrategies`**）
3. `cool01/game/data/rivals.json`（**匹配 2 小时曲线的 9 大首富对手 `HK$75万` → `HK$13.5亿` + 专属永久击败战利品 `trophy`**）
4. `cool01/game/data/managers_and_unis.json`（**保留 24 姓氏×24 绰号 + 12 词条，升级 5 大香港高校演讲成本与加成梯度以适配 2 小时曲线**）
5. `cool01/game/data/events_and_news.json`（**10 种含深港通关南下潮的每日环境 + 30 条 5:3:2 黄金正负比地图气泡事件 + 40 条慢速《全港商业快报》**）
6. `cool01/game/data/ui_locales.json`（**完整三语 UI 词条，含四幕解锁、首富追逐条、气泡队列与经营打法新键**）
7. `cool01/game/scripts/validate_game.py`（**升级版零外部依赖 Python 标准库体检脚本，并亲自跑通输出 `PASS`**）

---

## 二、各文件精确 Schema 与锁定数值/坐标表

### 文件 1：`cool01/game/data/districts_and_plots.json`

```json
{
  "mapViewBox": { "width": 1100, "height": 760 },
  "unlockActs": [
    {
      "act": 1,
      "unlockNetWorthHkd": 0,
      "title": { "sc": "第一幕：草根起家", "tc": "第一幕：草根起家", "en": "Act I: Street Hustle" },
      "desc": { "sc": "...", "tc": "...", "en": "..." }
    },
    {
      "act": 2,
      "unlockNetWorthHkd": 3800000,
      "title": { "sc": "第二幕：新市镇与深港通关潮", "tc": "第二幕：新市鎮與深港通關潮", "en": "Act II: New Towns & Border Boom" },
      "desc": { "sc": "...", "tc": "...", "en": "..." }
    },
    {
      "act": 3,
      "unlockNetWorthHkd": 30000000,
      "title": { "sc": "第三幕：九龙激战与山海秘境", "tc": "第三幕：九龍激戰與山海秘境", "en": "Act III: Neon Core & Coastal Secrets" },
      "desc": { "sc": "...", "tc": "...", "en": "..." }
    },
    {
      "act": 4,
      "unlockNetWorthHkd": 195000000,
      "title": { "sc": "第四幕：港岛豪门终局战", "tc": "第四幕：港島豪門終局戰", "en": "Act IV: Island Tycoon Showdown" },
      "desc": { "sc": "...", "tc": "...", "en": "..." }
    }
  ],
  "districts": [ ...18 个行政区对象... ],
  "plots": [ ...54 个黄金铺位对象... ]
}
```

#### 18 个行政区（`districts`）精确锁定参数表（ID、幕次、解锁身家、成本/收益级差、合拍与水土不服店型必须 100% 一致！）：

每个 `district` 对象结构：
```json
{
  "id": "d01_sham_shui_po",
  "region": "kowloon",
  "unlockTier": 1,
  "unlockNetWorthHkd": 0,
  "plotCount": 3,
  "capexMult": 1.0,
  "revenueTierMult": 1.0,
  "preferredShops": ["tea_cafe", "retro_arcade"],
  "mismatchedShops": ["stock_lounge"],
  "name": { "sc": "深水埗区", "tc": "深水埗區", "en": "Sham Shui Po" },
  "customerProfile": { "sc": "脑场极客 · 街坊寻宝客", "tc": "腦場機友 · 街坊尋寶客", "en": "Gadget Geeks & Bargain Uncles" },
  "vibe": { "sc": "...", "tc": "...", "en": "..." },
  "monopolyBonus": {
    "rentDiscountPct": 15,
    "trafficBoostPct": 25,
    "bannerText": { "sc": "...", "tc": "...", "en": "..." }
  }
}
```

18 区锁定数值清单：
1. `d01_sham_shui_po`（深水埗区 | `kowloon` | Tier `1` | `unlockNetWorthHkd: 0` | `capexMult: 1.0` | `revenueTierMult: 1.0` | `preferredShops: ["tea_cafe", "retro_arcade"]` | `mismatchedShops: ["stock_lounge"]`）
2. `d02_wong_tai_sin`（黄大仙区 | `kowloon` | Tier `1` | `unlockNetWorthHkd: 0` | `capexMult: 1.05` | `revenueTierMult: 1.04` | `preferredShops: ["tea_cafe", "night_hotpot"]` | `mismatchedShops: ["stock_lounge"]`）
3. `d03_kwun_tong`（观塘区 | `kowloon` | Tier `1` | `unlockNetWorthHkd: 0` | `capexMult: 1.18` | `revenueTierMult: 1.15` | `preferredShops: ["coffee_lab", "tea_cafe"]` | `mismatchedShops: ["neon_retail"]`）
4. `d04_tuen_mun`（屯门区 | `nt` | Tier `1` | `unlockNetWorthHkd: 0` | `capexMult: 1.0` | `revenueTierMult: 1.02` | `preferredShops: ["tea_cafe", "blind_box"]` | `mismatchedShops: ["stock_lounge"]`）
5. `d05_kwai_tsing`（葵青区 | `nt` | Tier `1` | `unlockNetWorthHkd: 0` | `capexMult: 1.12` | `revenueTierMult: 1.10` | `preferredShops: ["retro_arcade", "night_hotpot"]` | `mismatchedShops: ["stock_lounge"]`）
6. `d06_tsuen_wan`（荃湾区 | `nt` | Tier `2` | `unlockNetWorthHkd: 3800000` | `capexMult: 2.6` | `revenueTierMult: 2.25` | `preferredShops: ["blind_box", "tea_cafe"]` | `mismatchedShops: ["stock_lounge"]`）
7. `d07_sha_tin`（沙田区 | `nt` | Tier `2` | `unlockNetWorthHkd: 3800000` | `capexMult: 3.2` | `revenueTierMult: 2.75` | `preferredShops: ["blind_box", "coffee_lab"]` | `mismatchedShops: ["night_hotpot"]`）
8. `d08_tai_po`（大埔区 | `nt` | Tier `2` | `unlockNetWorthHkd: 3800000` | `capexMult: 2.5` | `revenueTierMult: 2.18` | `preferredShops: ["tea_cafe", "night_hotpot"]` | `mismatchedShops: ["stock_lounge"]`）
9. `d09_yuen_long`（元朗区 | `nt` | Tier `2` | `unlockNetWorthHkd: 3800000` | `capexMult: 2.85` | `revenueTierMult: 2.45` | `preferredShops: ["night_hotpot", "neon_retail"]` | `mismatchedShops: ["coffee_lab"]`）
10. `d10_north`（北区·口岸圈 | `nt` | Tier `2` | `unlockNetWorthHkd: 3800000` | `capexMult: 3.4` | `revenueTierMult: 2.95` | `preferredShops: ["neon_retail", "blind_box"]` | `mismatchedShops: ["retro_arcade"]`）
11. `d11_kowloon_city`（九龙城区 | `kowloon` | Tier `3` | `unlockNetWorthHkd: 30000000` | `capexMult: 7.5` | `revenueTierMult: 5.8` | `preferredShops: ["night_hotpot", "tea_cafe"]` | `mismatchedShops: ["stock_lounge"]`）
12. `d12_yau_tsim_mong`（油尖旺区 | `kowloon` | Tier `3` | `unlockNetWorthHkd: 30000000` | `capexMult: 9.5` | `revenueTierMult: 7.4` | `preferredShops: ["blind_box", "neon_retail", "night_hotpot"]` | `mismatchedShops: ["coffee_lab"]`）
13. `d13_eastern`（东区 | `hk_island` | Tier `3` | `unlockNetWorthHkd: 30000000` | `capexMult: 7.0` | `revenueTierMult: 5.5` | `preferredShops: ["coffee_lab", "retro_arcade"]` | `mismatchedShops: ["night_hotpot"]`）
14. `d14_sai_kung`（西贡区 | `nt` | Tier `3` | `unlockNetWorthHkd: 30000000` | `capexMult: 6.8` | `revenueTierMult: 5.3` | `preferredShops: ["coffee_lab", "night_hotpot"]` | `mismatchedShops: ["neon_retail"]`）
15. `d15_islands`（离岛区 | `nt` | Tier `3` | `unlockNetWorthHkd: 30000000` | `capexMult: 7.2` | `revenueTierMult: 5.6` | `preferredShops: ["neon_retail", "tea_cafe"]` | `mismatchedShops: ["stock_lounge"]`）
16. `d16_southern`（南区 | `hk_island` | Tier `4` | `unlockNetWorthHkd: 195000000` | `capexMult: 18.0` | `revenueTierMult: 13.2` | `preferredShops: ["coffee_lab", "blind_box"]` | `mismatchedShops: ["retro_arcade", "night_hotpot"]`）
17. `d17_wan_chai`（湾仔区·含铜锣湾 | `hk_island` | Tier `4` | `unlockNetWorthHkd: 195000000` | `capexMult: 22.0` | `revenueTierMult: 16.0` | `preferredShops: ["neon_retail", "blind_box", "stock_lounge"]` | `mismatchedShops: ["retro_arcade"]`）
18. `d18_central_western`（中西区·中环金融核 | `hk_island` | Tier `4` | `unlockNetWorthHkd: 195000000` | `capexMult: 26.0` | `revenueTierMult: 19.2` | `preferredShops: ["stock_lounge", "coffee_lab"]` | `mismatchedShops: ["night_hotpot", "retro_arcade"]`）

#### 54 个铺位（`plots`）精确锁定坐标表（`x`, `y`, `districtId`, `specialTag` 严禁改动分毫！已与 `hk18_geography.json` 几何对齐！）：

每个 `plot` 对象结构：
```json
{
  "id": "p01",
  "districtId": "d01_sham_shui_po",
  "x": 590.2,
  "y": 442.4,
  "isIndoor": false,
  "specialTag": null,
  "baseRentDaily": 1450,
  "trafficMultiplier": 0.96,
  "name": { "sc": "鸭寮街黄金脑场角", "tc": "鴨寮街黃金腦場角", "en": "Apliu & Golden Arcade Corner" },
  "flavor": { "sc": "...", "tc": "...", "en": "..." }
}
```
- `baseRentDaily` 按区域级差自然递增：
  - Tier 1（`d01`–`d05`）：`1,300 – 2,200`
  - Tier 2（`d06`–`d10`）：`3,800 – 6,800`
  - Tier 3（`d11`–`d15`）：`11,000 – 22,000`
  - Tier 4（`d16`–`d18`）：`32,000 – 68,000`
- `trafficMultiplier` 范围在 `0.94` 到 `1.42` 之间（同区内 3 个铺位可做成“亲民街口 `0.96` / 主力旺位 `1.12` / 区王地标 `1.28`”的层次感）。
- `specialTag` 只允许 `null` 或以下 5 种有效标签之一：`"border_port"`、`"hkust"`、`"sai_kung_pier"`、`"central_cbd"`、`"tourist_hub"`。

**54 个铺位精确 `(id, districtId, x, y, isIndoor建议, specialTag锁定, 地标创作主题)` 清单**：
- **d01 深水埗区**：
  - `p01`: `(590.2, 442.4)`, `isIndoor: false`, `specialTag: null` — 鸭寮街/黄金脑场转角
  - `p02`: `(570.2, 433.1)`, `isIndoor: true`, `specialTag: null` — 荔枝角D2文创工厦口
  - `p03`: `(576.9, 448.1)`, `isIndoor: true`, `specialTag: null` — 南昌海滨汇宠物长廊旁
- **d02 黄大仙区**：
  - `p04`: `(626.6, 424.2)`, `isIndoor: false`, `specialTag: null` — 黄大仙祠签文茶座口
  - `p05`: `(666.8, 432.3)`, `isIndoor: false`, `specialTag: null` — 彩虹邨篮球场打卡口
  - `p06`: `(647.5, 413.0)`, `isIndoor: true`, `specialTag: null` — 钻石山荷里活冷气中庭
- **d03 观塘区**：
  - `p07`: `(684.6, 473.3)`, `isIndoor: false`, `specialTag: null` — 骏业街打工仔午饭冲锋口
  - `p08`: `(666.8, 455.9)`, `isIndoor: true`, `specialTag: null` — 九龙湾企业广场天桥位
  - `p09`: `(702.5, 495.0)`, `isIndoor: false`, `specialTag: null` — 油塘鲤鱼门海风夕阳档
- **d04 屯门区**：
  - `p10`: `(314.2, 342.7)`, `isIndoor: true`, `specialTag: "border_port"` — 屯门市广场深圳湾巴士总站口
  - `p11`: `(299.3, 373.9)`, `isIndoor: false`, `specialTag: null` — 屯门码头轻铁海风长廊
  - `p12`: `(339.5, 372.8)`, `isIndoor: false`, `specialTag: null` — 黄金海岸棕榈树慢活径
- **d05 葵青区**：
  - `p13`: `(539.3, 399.6)`, `isIndoor: true`, `specialTag: null` — 葵涌广场扫街迷宫王座
  - `p14`: `(507.6, 398.2)`, `isIndoor: true`, `specialTag: null` — 青衣城机场快线接驳闸
  - `p15`: `(534.3, 425.9)`, `isIndoor: false`, `specialTag: null` — 葵涌货柜码头通宵补给档
- **d06 荃湾区**：
  - `p16`: `(518.8, 378.1)`, `isIndoor: true`, `specialTag: null` — 荃湾离地天桥网核心交汇铺
  - `p17`: `(438.4, 383.2)`, `isIndoor: false`, `specialTag: null` — 深井烧鹅青马海景街口
  - `p18`: `(490.5, 360.7)`, `isIndoor: true`, `specialTag: null` — 南丰纱厂文青毛孩聚脚点
- **d07 沙田区**：
  - `p19`: `(629.6, 360.7)`, `isIndoor: true`, `specialTag: "tourist_hub"` — 沙田新城市广场音乐喷泉旧址位
  - `p20`: `(654.9, 330.9)`, `isIndoor: false`, `specialTag: null` — 沙田马场/吐露港单车驿站
  - `p21`: `(693.6, 292.3)`, `isIndoor: true`, `specialTag: null` — 马鞍山海滨乌溪沙日落铺
- **d08 大埔区**：
  - `p22`: `(600.6, 249.7)`, `isIndoor: true`, `specialTag: null` — 大埔超级城冷气回旋处
  - `p23`: `(564.9, 242.4)`, `isIndoor: false`, `specialTag: null` — 林村许愿树抛宝牒市集位
  - `p24`: `(698.8, 215.9)`, `isIndoor: false`, `specialTag: null` — 大美督水坝周末单车终点档
- **d09 元朗区**：
  - `p25`: `(391.5, 260.1)`, `isIndoor: false`, `specialTag: null` — 元朗大马路老婆饼飘香角
  - `p26`: `(352.1, 232.0)`, `isIndoor: false`, `specialTag: null` — 天水围新北江街坊夜市口
  - `p27`: `(445.9, 195.0)`, `isIndoor: true`, `specialTag: "border_port"` — 落马洲支线福田通关抢货第一站
- **d10 北区（口岸圈）**：
  - `p28`: `(539.6, 168.4)`, `isIndoor: true`, `specialTag: "border_port"` — 上水广场拖箱扫货黄金角
  - `p29`: `(561.2, 182.9)`, `isIndoor: false`, `specialTag: null` — 粉岭联和墟百年骑楼转角
  - `p30`: `(579.8, 119.4)`, `isIndoor: true`, `specialTag: "border_port"` — 罗湖/香园围跨境口岸免税门户
- **d11 九龙城区**：
  - `p31`: `(634.1, 444.7)`, `isIndoor: false`, `specialTag: null` — 九龙城小曼谷泰香食街位
  - `p32`: `(644.3, 459.4)`, `isIndoor: true`, `specialTag: "tourist_hub"` — 启德体育园五万人主场正门位
  - `p33`: `(624.2, 483.8)`, `isIndoor: false`, `specialTag: "tourist_hub"` — 红磡体育馆安可散场夜宵口
- **d12 油尖旺区**：
  - `p34`: `(601.8, 461.2)`, `isIndoor: false`, `specialTag: "tourist_hub"` — 旺角西洋菜南街霓虹人潮核
  - `p35`: `(602.4, 482.2)`, `isIndoor: false`, `specialTag: null` — 油麻地庙街算命摊大排档口
  - `p36`: `(604.3, 499.9)`, `isIndoor: true`, `specialTag: "tourist_hub"` — 尖沙咀海港星光大道游轮角
- **d13 东区**：
  - `p37`: `(672.0, 514.8)`, `isIndoor: true`, `specialTag: null` — 太古城中心真冰溜冰场旁
  - `p38`: `(646.0, 507.4)`, `isIndoor: false`, `specialTag: null` — 北角春秧街叮叮车穿街奇景位
  - `p39`: `(705.5, 546.5)`, `isIndoor: false`, `specialTag: null` — 筲箕湾东大街米其林鱼蛋巷
- **d14 西贡区**：
  - `p40`: `(741.6, 433.9)`, `isIndoor: true`, `specialTag: "hkust"` — 香港科大无敌海景讲堂楼下
  - `p41`: `(756.1, 359.3)`, `isIndoor: false`, `specialTag: "sai_kung_pier"` — 西贡海鲜街深夜飞碟观景码头
  - `p42`: `(736.7, 478.9)`, `isIndoor: true`, `specialTag: null` — 将军澳跨湾大桥海滨长廊口
- **d15 离岛区**：
  - `p43`: `(262.1, 509.5)`, `isIndoor: true`, `specialTag: "tourist_hub"` — 东涌机场名牌奥特莱斯登机前冲刺位
  - `p44`: `(208.5, 566.6)`, `isIndoor: false`, `specialTag: "tourist_hub"` — 昂坪天坛大佛云海缆车市集
  - `p45`: `(392.2, 638.3)`, `isIndoor: false`, `specialTag: null` — 长洲抢包山平安包大鱼蛋海傍
- **d16 南区**：
  - `p46`: `(607.3, 577.1)`, `isIndoor: true`, `specialTag: "tourist_hub"` — 海洋公园缆车山下快乐出口
  - `p47`: `(644.4, 593.4)`, `isIndoor: false`, `specialTag: null` — 浅水湾亿万豪宅阳光沙滩会所位
  - `p48`: `(665.6, 621.9)`, `isIndoor: false`, `specialTag: null` — 赤柱美利楼异国海风露天座
- **d17 湾仔区（含铜锣湾）**：
  - `p49`: `(623.2, 524.5)`, `isIndoor: false`, `specialTag: "tourist_hub"` — 铜锣湾时代/百德新街潮人街拍核
  - `p50`: `(606.8, 525.1)`, `isIndoor: true`, `specialTag: "central_cbd"` — 湾仔会展金融峰会天桥金口位
  - `p51`: `(624.1, 540.1)`, `isIndoor: false`, `specialTag: null` — 跑马地夜马香槟呐喊看台口
- **d18 中西区（中环金融核）**：
  - `p52`: `(585.4, 518.7)`, `isIndoor: true`, `specialTag: "central_cbd"` — 中环 IFC / 交易广场投行金口大堂
  - `p53`: `(575.6, 529.4)`, `isIndoor: false`, `specialTag: "central_cbd"` — 兰桂坊半山自动扶梯微醺交汇口
  - `p54`: `(544.8, 520.8)`, `isIndoor: false`, `specialTag: null` — 坚尼地城新海傍维港日落打卡墙

---

### 文件 2：`cool01/game/data/shop_types.json`

根节点包含 **`operatingStrategies`（3 种单店经营打法）** 与 **`shopTypes`（7 大港味店型）**：

1. **`operatingStrategies`（固定 3 项）**：
   - `"value_crowd"`（`🏷️ 街坊薄利冲量`）：`revenueMult: 0.92`, `stockConsumeMult: 1.0`, `viralMult: 0.9`, `crisisWeightMult: 0.6`, `dailyRepGainChance: 0.25`, 附三语 `name` 与 `desc`
   - `"signature_balanced"`（`⚖️ 招牌稳健经营`）：`revenueMult: 1.0`, `stockConsumeMult: 1.0`, `viralMult: 1.0`, `crisisWeightMult: 1.0`, `dailyRepGainChance: 0.08`, 附三语 `name` 与 `desc`
   - `"viral_limited"`（`🔥 网红饥饿营销`）：`revenueMult: 1.28`, `stockConsumeMult: 2.0`, `viralMult: 2.1`, `crisisWeightMult: 1.65`, `dailyRepGainChance: 0.0`, 附三语 `name` 与 `desc`
2. **`shopTypes`（7 大店型 v2 2-Hour 基准数值）**（注：实际到某区的开店/升级费会由引擎乘上该区 `district.capexMult`，基础日收乘上 `district.revenueTierMult`！）：
   - `tea_cafe` (`🧋`): `baseOpenCost: 135000`, `baseDailyRevenue: 5200`, `dailyStaffAndOpsCost: 1350`, `restockCostPerDay: 650`, `maxStockDays: 6`, `viralWeight: 1.0`, `marketSensitivity: 0.1` | 升级 Lv.2 `cost: 190000, revenueMult: 1.55`；Lv.3 `cost: 420000, revenueMult: 2.35`
   - `blind_box` (`🎁`): `baseOpenCost: 220000`, `baseDailyRevenue: 7800`, `dailyStaffAndOpsCost: 1900`, `restockCostPerDay: 1500`, `maxStockDays: 4`, `viralWeight: 2.2`, `marketSensitivity: 0.3` | Lv.2 `cost: 310000, revenueMult: 1.58`；Lv.3 `cost: 680000, revenueMult: 2.45`
   - `night_hotpot` (`🍜`): `baseOpenCost: 260000`, `baseDailyRevenue: 9200`, `dailyStaffAndOpsCost: 2400`, `restockCostPerDay: 1800`, `maxStockDays: 4`, `viralWeight: 1.4`, `marketSensitivity: 0.2` | Lv.2 `cost: 360000, revenueMult: 1.6`；Lv.3 `cost: 780000, revenueMult: 2.5`
   - `coffee_lab` (`☕`): `baseOpenCost: 290000`, `baseDailyRevenue: 9600`, `dailyStaffAndOpsCost: 2200`, `restockCostPerDay: 1100`, `maxStockDays: 5`, `viralWeight: 1.2`, `marketSensitivity: 0.2` | Lv.2 `cost: 410000, revenueMult: 1.58`；Lv.3 `cost: 880000, revenueMult: 2.45`
   - `retro_arcade` (`🕹️`): `baseOpenCost: 340000`, `baseDailyRevenue: 9500`, `dailyStaffAndOpsCost: 1950`, `restockCostPerDay: 0`, `maxStockDays: 0`, `viralWeight: 1.3`, `marketSensitivity: 0.2` | Lv.2 `cost: 480000, revenueMult: 1.55`；Lv.3 `cost: 1020000, revenueMult: 2.4`
   - `neon_retail` (`🛍️`): `baseOpenCost: 420000`, `baseDailyRevenue: 13200`, `dailyStaffAndOpsCost: 2900`, `restockCostPerDay: 2600`, `maxStockDays: 7`, `viralWeight: 1.55`, `marketSensitivity: 0.45` | Lv.2 `cost: 590000, revenueMult: 1.62`；Lv.3 `cost: 1250000, revenueMult: 2.55`
   - `stock_lounge` (`📈`): `baseOpenCost: 560000`, `baseDailyRevenue: 19500`, `dailyStaffAndOpsCost: 9800`, `restockCostPerDay: 900`, `maxStockDays: 5`, `viralWeight: 1.75`, `marketSensitivity: 1.0` | Lv.2 `cost: 790000, revenueMult: 1.68`；Lv.3 `cost: 1680000, revenueMult: 2.7`
   *(注：每个店型保留 `id`, `icon`, `baseOpenCost`, `baseDailyRevenue`, `dailyStaffAndOpsCost`, `restockCostPerDay`, `maxStockDays`, `viralWeight`, `marketSensitivity`, `name`, `themeTag`, `desc`, `upgrades`)*。

---

### 文件 3：`cool01/game/data/rivals.json`（匹配 2 小时曲线 + 永久击败战利品 `trophy`！）

9 位本土搞笑商业大佬，按 `initialRank` `9 → 1` 阶梯分布，新增 **`trophy`** 字段（玩家首次总身家超越该大佬时，永久解锁这项战利品 Buff！）：
- `#9` `rival_09` 🍢 旺角鱼蛋强：`netWorthHkd: 750000`, `storeCount: 2` | `trophy`: `{ "icon": "🌶️", "name": {sc,tc,en}, "desc": {sc,tc,en}, "effects": { "revBonusPct": 4 } }`（祖传咖喱胆秘方：全线门店日常营收 `+4%`）
- `#8` `rival_08` 🕹️ 深水埗鸭寮机神：`netWorthHkd: 2100000`, `storeCount: 4` | `trophy`: `{ "icon": "🔧", "name": ..., "desc": ..., "effects": { "opsCostDiscountPct": 6 } }`（万能省电改装板：全线门店日常杂费 `-6%`）
- `#7` `rival_07` 🍲 庙街煲仔祥：`netWorthHkd: 5800000`, `storeCount: 8` | `trophy`: `{ "icon": "🔥", "name": ..., "desc": ..., "effects": { "viralBonusPct": 15 } }`（猛火镬气秘传：爆单日额外收益 `+15%`）
- `#6` `rival_06` 🔑 铜锣湾收租婆：`netWorthHkd: 15000000`, `storeCount: 13` | `trophy`: `{ "icon": "🧧", "name": ..., "desc": ..., "effects": { "rentDiscountPct": 8 } }`（免加租黄金钥匙串：全港所有门店每日租金永久 `-8%`）
- `#5` `rival_05` 🛃 上水拖箱女皇（或尖沙咀金表斌）：`netWorthHkd: 38000000`, `storeCount: 19` | `trophy`: `{ "icon": "🧳", "name": ..., "desc": ..., "effects": { "restockDiscountPct": 15 } }`（跨境免税批发渠道：全港补货成本永久 `-15%`）
- `#4` `rival_04` 🛥️ 西贡游艇少爷：`netWorthHkd: 95000000`, `storeCount: 26` | `trophy`: `{ "icon": "🍾", "name": ..., "desc": ..., "effects": { "crisisShieldPct": 20 } }`（海傍名流公关令：负面危机现金与口碑伤害 `-20%`）
- `#3` `rival_03` 🎁 旺角盲盒教主：`netWorthHkd: 260000000`, `storeCount: 34` | `trophy`: `{ "icon": "✨", "name": ..., "desc": ..., "effects": { "revBonusPct": 8 } }`（全城隐藏款饥饿法则：全线门店日常营收 `+8%`）
- `#2` `rival_02` 📈 中环量化怪客：`netWorthHkd: 620000000`, `storeCount: 44` | `trophy`: `{ "icon": "🖥️", "name": ..., "desc": ..., "effects": { "ssrRateBoostPct": 8, "revBonusPct": 6 } }`（高频印钞算法：猎头 SSR 爆率 `+8%`、全线营收 `+6%`）
- `#1` `rival_01` 🏙️ 神秘李半城：`netWorthHkd: 1350000000`, `storeCount: 52` | `trophy`: `{ "icon": "👑", "name": ..., "desc": ..., "effects": { "revBonusPct": 15, "rentDiscountPct": 10 } }`（半城商业王座印章：全线营收 `+15%`、全港租金再减 `10%`！）

---

### 文件 4：`cool01/game/data/managers_and_unis.json`

- 保留 Stage 1 已通过校验的 24 个姓氏、24 个港味绰号、12 个天赋词条（含 2 个 `MYTHIC` 变异词条 `alien_boost` 与 `matrix_neo`）。
- 升级 5 大香港高校 `universities` 的 `lectureCost` 与 `cooldownDays` 以匹配 2 小时四幕资金曲线（避免后期几千万现金没地方花）：
  - `ive`（IVE 专教院）：`lectureCost: 180000`, `cooldownDays: 14`, `statFloorBoost: {ops: 4, pr: 2, luck: 3}`, `ssrRateBoostPct: 2`
  - `polyu`（香港理工大学）：`lectureCost: 650000`, `cooldownDays: 18`, `statFloorBoost: {ops: 5, pr: 3, luck: 2}`, `ssrRateBoostPct: 3`
  - `cuhk`（香港中文大学）：`lectureCost: 2200000`, `cooldownDays: 22`, `statFloorBoost: {ops: 3, pr: 4, luck: 6}`, `ssrRateBoostPct: 4`
  - `hkust`（香港科技大学）：`lectureCost: 6800000`, `cooldownDays: 25`, `statFloorBoost: {ops: 7, pr: 3, luck: 3}`, `ssrRateBoostPct: 5`
  - `hku`（香港大学）：`lectureCost: 15000000`, `cooldownDays: 28`, `statFloorBoost: {ops: 4, pr: 7, luck: 3}`, `ssrRateBoostPct: 6`

---

### 文件 5：`cool01/game/data/events_and_news.json`（核心重头戏：10 种环境 + **30 条非阻塞地图气泡事件** + 40 条快报！）

#### 1. `dailyEnvironments`（共 **10 种**，在原有 9 种基础上新增 `southbound_mega_wave` 深港通关南下扫货潮！）：
保留原有 9 种 ID，并新增第 10 种：
- `"southbound_mega_wave"`（`🛃 口岸通关大爆满，南下扫货潮`）：`streetTrafficMult: 1.22`, `indoorTrafficMult: 1.28`, `stockLoungeMult: 1.1`, `specialTagMult: { "border_port": 2.35, "tourist_hub": 1.45 }`！
- 同时在 `"northbound_weekend"`（周末北上潮）中设置 `specialTagMult: { "border_port": 1.35, "hkust": 1.05, "central_cbd": 0.88 }`（大家北上路过口岸顺手买手信，市内街铺安静，口岸铺反而小旺！）。

#### 2. `interactiveEvents`（共 **30 条**，严格执行 **5 : 3 : 2 正负黄金比例** + **气泡挂起自动结算协议**！）：
为了彻底消灭“4 倍速疯狂弹窗”和“天天被敲诈”，每条事件必须采用以下 **v2 气泡协议**：
```json
{
  "id": "evt_saikung_alien",
  "bubbleType": "opportunity",
  "bubbleIcon": "🛸",
  "durationDays": 14,
  "cooldownDays": 40,
  "autoResolveChoiceId": "c2",
  "managerAutoResolvePr": 0,
  "trigger": {
    "minStores": 1,
    "region": null,
    "districtId": "d14_sai_kung",
    "shopType": null,
    "specialTag": null,
    "oneTimeOnly": true
  },
  "title": { "sc": "...", "tc": "...", "en": "..." },
  "story": { "sc": "...", "tc": "...", "en": "..." },
  "choices": [
    {
      "id": "c1",
      "label": { "sc": "...", "tc": "...", "en": "..." },
      "reqPrStat": 0,
      "reqMinStores": 0,
      "outcome": { "sc": "...", "tc": "...", "en": "..." },
      "effects": {
        "cashDelta": 150000,
        "cashDeltaPctOfDailyRev": 0,
        "repDelta": 5,
        "chainDebuffDays": 0,
        "chainRevMult": 1.0,
        "storeBoostTodayMult": 2.2,
        "managerMutation": "alien_boost",
        "dispatchFromNearby": false
      }
    }
  ]
}
```
> **极重要数值缩放设计（`cashDeltaPctOfDailyRev`）**：
> 在 2 小时流程里，第 1 幕玩家日收只有 `HK$5,000`，第 4 幕在中环日收高达 `HK$2,000,000`！如果事件固定只加减 `HK$20,000`，后期就像毛毛雨、前期又像巨款！
> 因此：`effects` 同时支持固定金额 `cashDelta`（前期保底）和按事发门店当日预估营收比例计算的 **`cashDeltaPctOfDailyRev`**（例如 `+300` 代表额外赚该店 3 天的营业额，`-150` 代表赔掉该店 1.5 天的营业额）！前端引擎会取对玩家更有体感的一方动态结算，从第 1 分钟到第 120 分钟永远刺激有感！

**30 条事件的严格配比要求**：
1. **`bubbleType: "opportunity"`（必须恰好 15 条 · 占 50% · 金/紫奇遇气泡）**：
   - 包含西贡深夜飞碟脑开发（`evt_saikung_alien` 产出 `alien_boost`）、深水埗/街机厅 `↑↑↓↓←→←→` 矩阵觉醒（`evt_matrix_cheatcode` 产出 `matrix_neo`）、中环 2036 穿越股民留代码（`evt_2036_note`）、TVB 剧组借铺拍豪门争产戏、长洲抢包山冠军进店庆功、沙田马场头马马主全场买单、深港跨境旅游团大巴停在门口、科大教授带着 AI 摇茶机器人来实测、兰桂坊神秘富豪找失散三十年的初恋奶茶味、彩虹邨国际时尚杂志借招牌拍封面、昂坪云海许愿池锦鲤显灵、春秧街电车司机集体指定下午茶、庙街塔罗大师算出你店今天旺财、货柜码头船长豪买十箱手信、启德演唱会巨星后台点名外卖等！
   - **规则**：`autoResolveChoiceId` 必须指向一个 **`cashDelta >= 0` 且 `repDelta >= 0` 且 `chainDebuffDays == 0`** 的温和正向选项（4 倍速玩家没空点气泡时，倒计时结束自动入账小惊喜，绝不扣钱扣口碑！）。
2. **`bubbleType: "boom"`（必须恰好 9 条 · 占 30% · 橙色爆单/风口调度气泡）**：
   - 包含顶流巨星打卡百米长龙（含 `dispatchFromNearby: true` 跨店调货暴击选项）、罗湖/落马洲通关旅行团塞爆收银台、红馆/启德安可夜三万人散场冲店、小红书/IG 爆款帖一夜十万赞、八号风球落波后全区报复性觅食、维港烟花汇演前夕海傍爆满、动漫节/书展散场潮玩扫货、夜马头奖彩民包场请客、毕业季全校师生谢师宴团购等！
   - **规则**：至少 5 条包含 `dispatchFromNearby: true`（`reqMinStores: 2` 或 `3`）的高倍跨店支援选项；`autoResolveChoiceId` 同样指向正向稳妥选项（不点也能小赚一波）。
3. **`bubbleType: "crisis"`（必须恰好 6 条 · 仅占 20% · 红色感叹号危机气泡）**：
   - 包含直播空杯碰瓷大妈、炒股大叔亏钱抱走 Wi-Fi 路由器、隔壁黑心财团全场五折请假排队演员、包租婆半夜端糖水谈加租、网红恶意剪辑黑暗料理博流量、对手高薪挖角店员搞突袭等 6 条经典黑色幽默危机。
   - **规则**：
     - 每条 `"crisis"` 的 `cooldownDays` 必须 `>= 38`（杜绝频繁被敲诈！）；
     - 每条 `"crisis"` 必须设置合理的 `managerAutoResolvePr`（`50` 到 `72` 之间，让玩家驻店高稳场店长可在侧边栏一键摆平！）；
     - 每条 `"crisis"` 至少有一个 `reqPrStat >= 50` 的高稳场反杀大赚选项，以及一个失败连坐选项（至少 2 条含 `chainDebuffDays: 3, chainRevMult: 0.78` 或 `0.75`），且 **`autoResolveChoiceId` 指向超时未处理的吃亏选项**（督促玩家在 14 天倒计时内点一下或派好店长！）。

#### 3. `newsTicker`（至少 **40 条** 港味三语冷幽默快报，涵盖 18 区、深港通关口岸、打风蹭冷气、炒股厅、科大期末周、李半城八卦等）。

---

### 文件 6：`cool01/game/data/ui_locales.json`

保留原有全部 55 个必需键（`sc`, `tc`, `en` 100% 键对称），并新增以下 v2 核心 UI 键：
- `nextRivalLabel`: `"猎杀目标"` / `"爬頭目標"` / `"Next Target"`
- `rivalTrophyUnlocked`: `"🏆 夺得大佬战利品：{name}"` / `"🏆 搶到大佬戰利品：{name}"` / `"🏆 Claimed Boss Trophy: {name}"`
- `districtLockedTag`: `"🔒 总身家达 {amt} 解锁本区"` / `"🔒 總身家夠 {amt} 解鎖呢區"` / `"🔒 Reach {amt} Net Worth to Unlock"`
- `strategyTitle`: `"门店经营打法"` / `"分店經營打法"` / `"Store Strategy"`
- `bubbleQueueTitle`: `"待办事件"` / `"待辦事件"` / `"Live Incidents"`
- `bubbleAutoResolveBtn`: `"🛡️ 店长一键摆平"` / `"🛡️ 店長一鍵搞掂"` / `"🛡️ Manager Handle It"`
- `fitPreferredTag`: `"🔥 王牌合拍 +30%"` / `"🔥 王牌夾晒 +30%"` / `"🔥 Prime Fit +30%"`
- `fitMismatchTag`: `"💧 水土不服 -30%"` / `"💧 水土不服 -30%"` / `"💧 Poor Fit -30%"`
- `borderPortTag`: `"🛃 深港通关口岸圈"` / `"🛃 深港通關口岸圈"` / `"🛃 SZ-HK Border Hub"`

---

### 文件 7：升级 `cool01/game/scripts/validate_game.py` 并运行自检至 `PASS`

请更新 `cool01/game/scripts/validate_game.py`（纯 Python 标准库），全面校验：
1. 只读加载 `hk18_geography.json` 与 `districts_and_plots.json`：验证 **18 个区 ID 100% 一致**、四幕 `unlockTier` (`1..4`) 与 `unlockNetWorthHkd` (`0 / 3800000 / 30000000 / 195000000`) 精确匹配、**54 个铺位**（每区恰好 3 个）、所有铺位两两间距 `>= 14.0px`，且用射线法验证 **54 个铺位 `(x, y)` 100% 落在 `hk18_geography.json` 对应行政区的 `svgPath` 多边形内部**！
2. 校验 `shop_types.json` 的 3 种 `operatingStrategies` 与 7 大 `shopTypes` 三级升级数值合法。
3. 校验 `rivals.json` 9 位对手 `netWorthHkd` 严格递增至 `1,350,000,000`，且每位对手都具备非空 `trophy` 对象与合法 `effects`。
4. 校验 `events_and_news.json` 包含 10 种环境（含 `southbound_mega_wave`）、**30 条气泡事件**（严格 `15 opportunity + 9 boom + 6 crisis`）、所有 `autoResolveChoiceId` 均指向该事件合法的 `choices[].id`（且 `opportunity`/`boom` 的 `autoResolveChoiceId` 绝无负现金或 `chainDebuffDays > 0`），以及 `>= 40` 条快报。
5. 校验全部 JSON 文件的 `sc / tc / en` 三语完整性、零专业术语说教违禁词（`IFRS`、`GAAP`、`资产负债表`、`折现率`、`WACC` 等），以及 `tc` 必须为地道繁体（拒绝与含简体特征字的 `sc` 相同）。

全部生成并跑通 `python cool01/game/scripts/validate_game.py` 输出 **`PASS`** 后，向我汇报各文件统计摘要即可！
