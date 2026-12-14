import json
import math
import re
from collections import Counter
from pathlib import Path


DATA_DIR = Path(__file__).resolve().parents[1] / "data"
LANG_KEYS = ("sc", "tc", "en")
DATA_FILES = (
    "districts_and_plots.json",
    "shop_types.json",
    "rivals.json",
    "managers_and_unis.json",
    "events_and_news.json",
    "ui_locales.json",
)
GEOGRAPHY_FILE = "hk18_geography.json"

TIER_UNLOCKS = {1: 0, 2: 3_800_000, 3: 30_000_000, 4: 195_000_000}
TIER_RENT_RANGES = {1: (1_300, 2_200), 2: (3_800, 6_800), 3: (11_000, 22_000), 4: (32_000, 68_000)}
REGIONS = {"kowloon", "nt", "hk_island"}
SPECIAL_TAGS = {None, "border_port", "hkust", "sai_kung_pier", "central_cbd", "tourist_hub"}
SHOP_IDS = {"tea_cafe", "blind_box", "night_hotpot", "coffee_lab", "retro_arcade", "neon_retail", "stock_lounge"}
MYTHIC_TRAIT_IDS = {"alien_boost", "matrix_neo"}

# id: region, tier, capex multiplier, revenue multiplier, preferred shops, mismatched shops
DISTRICT_SPECS = {
    "d01_sham_shui_po": ("kowloon", 1, 1.0, 1.0, ["tea_cafe", "retro_arcade"], ["stock_lounge"]),
    "d02_wong_tai_sin": ("kowloon", 1, 1.05, 1.04, ["tea_cafe", "night_hotpot"], ["stock_lounge"]),
    "d03_kwun_tong": ("kowloon", 1, 1.18, 1.15, ["coffee_lab", "tea_cafe"], ["neon_retail"]),
    "d04_tuen_mun": ("nt", 1, 1.0, 1.02, ["tea_cafe", "blind_box"], ["stock_lounge"]),
    "d05_kwai_tsing": ("nt", 1, 1.12, 1.10, ["retro_arcade", "night_hotpot"], ["stock_lounge"]),
    "d06_tsuen_wan": ("nt", 2, 2.6, 2.25, ["blind_box", "tea_cafe"], ["stock_lounge"]),
    "d07_sha_tin": ("nt", 2, 3.2, 2.75, ["blind_box", "coffee_lab"], ["night_hotpot"]),
    "d08_tai_po": ("nt", 2, 2.5, 2.18, ["tea_cafe", "night_hotpot"], ["stock_lounge"]),
    "d09_yuen_long": ("nt", 2, 2.85, 2.45, ["night_hotpot", "neon_retail"], ["coffee_lab"]),
    "d10_north": ("nt", 2, 3.4, 2.95, ["neon_retail", "blind_box"], ["retro_arcade"]),
    "d11_kowloon_city": ("kowloon", 3, 7.5, 5.8, ["night_hotpot", "tea_cafe"], ["stock_lounge"]),
    "d12_yau_tsim_mong": ("kowloon", 3, 9.5, 7.4, ["blind_box", "neon_retail", "night_hotpot"], ["coffee_lab"]),
    "d13_eastern": ("hk_island", 3, 7.0, 5.5, ["coffee_lab", "retro_arcade"], ["night_hotpot"]),
    "d14_sai_kung": ("nt", 3, 6.8, 5.3, ["coffee_lab", "night_hotpot"], ["neon_retail"]),
    "d15_islands": ("nt", 3, 7.2, 5.6, ["neon_retail", "tea_cafe"], ["stock_lounge"]),
    "d16_southern": ("hk_island", 4, 18.0, 13.2, ["coffee_lab", "blind_box"], ["retro_arcade", "night_hotpot"]),
    "d17_wan_chai": ("hk_island", 4, 22.0, 16.0, ["neon_retail", "blind_box", "stock_lounge"], ["retro_arcade"]),
    "d18_central_western": ("hk_island", 4, 26.0, 19.2, ["stock_lounge", "coffee_lab"], ["night_hotpot", "retro_arcade"]),
}

# id, district, x, y, isIndoor, specialTag: coordinates are locked to the geography file.
PLOT_SPECS = [
    ("p01", "d01_sham_shui_po", 590.2, 442.4, False, None),
    ("p02", "d01_sham_shui_po", 570.2, 433.1, True, None),
    ("p03", "d01_sham_shui_po", 576.9, 448.1, True, None),
    ("p04", "d02_wong_tai_sin", 626.6, 424.2, False, None),
    ("p05", "d02_wong_tai_sin", 666.8, 432.3, False, None),
    ("p06", "d02_wong_tai_sin", 647.5, 413.0, True, None),
    ("p07", "d03_kwun_tong", 684.6, 473.3, False, None),
    ("p08", "d03_kwun_tong", 666.8, 455.9, True, None),
    ("p09", "d03_kwun_tong", 702.5, 495.0, False, None),
    ("p10", "d04_tuen_mun", 314.2, 342.7, True, "border_port"),
    ("p11", "d04_tuen_mun", 299.3, 373.9, False, None),
    ("p12", "d04_tuen_mun", 339.5, 372.8, False, None),
    ("p13", "d05_kwai_tsing", 539.3, 399.6, True, None),
    ("p14", "d05_kwai_tsing", 507.6, 398.2, True, None),
    ("p15", "d05_kwai_tsing", 534.3, 425.9, False, None),
    ("p16", "d06_tsuen_wan", 518.8, 378.1, True, None),
    ("p17", "d06_tsuen_wan", 438.4, 383.2, False, None),
    ("p18", "d06_tsuen_wan", 490.5, 360.7, True, None),
    ("p19", "d07_sha_tin", 629.6, 360.7, True, "tourist_hub"),
    ("p20", "d07_sha_tin", 654.9, 330.9, False, None),
    ("p21", "d07_sha_tin", 693.6, 292.3, True, None),
    ("p22", "d08_tai_po", 600.6, 249.7, True, None),
    ("p23", "d08_tai_po", 564.9, 242.4, False, None),
    ("p24", "d08_tai_po", 698.8, 215.9, False, None),
    ("p25", "d09_yuen_long", 391.5, 260.1, False, None),
    ("p26", "d09_yuen_long", 352.1, 232.0, False, None),
    ("p27", "d09_yuen_long", 445.9, 195.0, True, "border_port"),
    ("p28", "d10_north", 539.6, 168.4, True, "border_port"),
    ("p29", "d10_north", 561.2, 182.9, False, None),
    ("p30", "d10_north", 579.8, 119.4, True, "border_port"),
    ("p31", "d11_kowloon_city", 634.1, 444.7, False, None),
    ("p32", "d11_kowloon_city", 644.3, 459.4, True, "tourist_hub"),
    ("p33", "d11_kowloon_city", 624.2, 483.8, False, "tourist_hub"),
    ("p34", "d12_yau_tsim_mong", 601.8, 461.2, False, "tourist_hub"),
    ("p35", "d12_yau_tsim_mong", 602.4, 482.2, False, None),
    ("p36", "d12_yau_tsim_mong", 604.3, 499.9, True, "tourist_hub"),
    ("p37", "d13_eastern", 672.0, 514.8, True, None),
    ("p38", "d13_eastern", 646.0, 507.4, False, None),
    ("p39", "d13_eastern", 705.5, 546.5, False, None),
    ("p40", "d14_sai_kung", 741.6, 433.9, True, "hkust"),
    ("p41", "d14_sai_kung", 756.1, 359.3, False, "sai_kung_pier"),
    ("p42", "d14_sai_kung", 736.7, 478.9, True, None),
    ("p43", "d15_islands", 262.1, 509.5, True, "tourist_hub"),
    ("p44", "d15_islands", 208.5, 566.6, False, "tourist_hub"),
    ("p45", "d15_islands", 392.2, 638.3, False, None),
    ("p46", "d16_southern", 607.3, 577.1, True, "tourist_hub"),
    ("p47", "d16_southern", 644.4, 593.4, False, None),
    ("p48", "d16_southern", 665.6, 621.9, False, None),
    ("p49", "d17_wan_chai", 623.2, 524.5, False, "tourist_hub"),
    ("p50", "d17_wan_chai", 606.8, 525.1, True, "central_cbd"),
    ("p51", "d17_wan_chai", 624.1, 540.1, False, None),
    ("p52", "d18_central_western", 585.4, 518.7, True, "central_cbd"),
    ("p53", "d18_central_western", 575.6, 529.4, False, "central_cbd"),
    ("p54", "d18_central_western", 544.8, 520.8, False, None),
]

STRATEGY_SPECS = {
    "value_crowd": (0.92, 1.0, 0.9, 0.6, 0.25),
    "signature_balanced": (1.0, 1.0, 1.0, 1.0, 0.08),
    "viral_limited": (1.28, 2.0, 2.1, 1.65, 0.0),
}
STRATEGY_FIELDS = ("revenueMult", "stockConsumeMult", "viralMult", "crisisWeightMult", "dailyRepGainChance")

# id: icon, open, revenue, staff/ops, restock, stock days, viral, sensitivity, (Lv2 cost/mult, Lv3 cost/mult)
SHOP_SPECS = {
    "tea_cafe": ("🧋", 135_000, 5_200, 1_350, 650, 6, 1.0, 0.1, ((190_000, 1.55), (420_000, 2.35))),
    "blind_box": ("🎁", 220_000, 7_800, 1_900, 1_500, 4, 2.2, 0.3, ((310_000, 1.58), (680_000, 2.45))),
    "night_hotpot": ("🍜", 260_000, 9_200, 2_400, 1_800, 4, 1.4, 0.2, ((360_000, 1.6), (780_000, 2.5))),
    "coffee_lab": ("☕", 290_000, 9_600, 2_200, 1_100, 5, 1.2, 0.2, ((410_000, 1.58), (880_000, 2.45))),
    "retro_arcade": ("🕹️", 340_000, 9_500, 1_950, 0, 0, 1.3, 0.2, ((480_000, 1.55), (1_020_000, 2.4))),
    "neon_retail": ("🛍️", 420_000, 13_200, 2_900, 2_600, 7, 1.55, 0.45, ((590_000, 1.62), (1_250_000, 2.55))),
    "stock_lounge": ("📈", 560_000, 19_500, 9_800, 900, 5, 1.75, 1.0, ((790_000, 1.68), (1_680_000, 2.7))),
}
SHOP_NUMERIC_FIELDS = ("baseOpenCost", "baseDailyRevenue", "dailyStaffAndOpsCost", "restockCostPerDay", "maxStockDays", "viralWeight", "marketSensitivity")

# id: rank, avatar, net worth, stores, trophy icon, exact trophy effects
RIVAL_SPECS = {
    "rival_09": (9, "🍢", 750_000, 2, "🌶️", {"revBonusPct": 4}),
    "rival_08": (8, "🕹️", 2_100_000, 4, "🔧", {"opsCostDiscountPct": 6}),
    "rival_07": (7, "🍲", 5_800_000, 8, "🔥", {"viralBonusPct": 15}),
    "rival_06": (6, "🔑", 15_000_000, 13, "🧧", {"rentDiscountPct": 8}),
    "rival_05": (5, "🛃", 38_000_000, 19, "🧳", {"restockDiscountPct": 15}),
    "rival_04": (4, "🛥️", 95_000_000, 26, "🍾", {"crisisShieldPct": 20}),
    "rival_03": (3, "🎁", 260_000_000, 34, "✨", {"revBonusPct": 8}),
    "rival_02": (2, "📈", 620_000_000, 44, "🖥️", {"ssrRateBoostPct": 8, "revBonusPct": 6}),
    "rival_01": (1, "🏙️", 1_350_000_000, 52, "👑", {"revBonusPct": 15, "rentDiscountPct": 10}),
}

UNIVERSITY_SPECS = {
    "ive": (180_000, 14, {"ops": 4, "pr": 2, "luck": 3}, 2),
    "polyu": (650_000, 18, {"ops": 5, "pr": 3, "luck": 2}, 3),
    "cuhk": (2_200_000, 22, {"ops": 3, "pr": 4, "luck": 6}, 4),
    "hkust": (6_800_000, 25, {"ops": 7, "pr": 3, "luck": 3}, 5),
    "hku": (15_000_000, 28, {"ops": 4, "pr": 7, "luck": 3}, 6),
}
TRAIT_IDS = {
    "social_butterfly", "turbo_tea_shaker", "snake_master", "receipt_guardian",
    "mystic_koi", "crisis_captain", "queue_director", "stock_radar",
    "central_killer", "district_connector", "alien_boost", "matrix_neo",
}
ENVIRONMENT_IDS = {
    "sunny_normal", "weekend_boom", "typhoon_8", "concert_night", "golden_week",
    "northbound_weekend", "bull_market_frenzy", "black_friday_crash", "uni_final_week",
    "southbound_mega_wave",
}

UI_REQUIRED_KEYS = {
    "gameTitle", "gameSubtitle", "backToHub", "cool04Teaser", "dayLabel", "cashLabel",
    "netWorthLabel", "reputationLabel", "storesCountLabel", "dailyProfitLabel", "speedPause",
    "speed1x", "speed2x", "speed4x", "soundOn", "soundOff", "autoRestockLocked",
    "autoRestockActive", "hqButlerLocked", "hqButlerActive", "tabMap", "tabManagers",
    "tabUniversities", "tabLeaderboard", "tabWardrobeTeaser", "emptyPlotTitle", "chooseShopType",
    "openShopBtn", "dailyRent", "estDailyRev", "districtFitTag", "monopolyProgress",
    "monopolyActiveTag", "storeLevel", "upgradeStoreBtn", "restockBtn", "stockFull",
    "stockLowWarn", "assignManager", "swapManager", "gachaTitle", "refreshGachaBtn", "hireBtn",
    "statOps", "statPr", "statLuck", "uniTitle", "giveLectureBtn", "uniCooldown",
    "leaderboardTitle", "youLabel", "overtakeBannerPrefix", "reputationDebuffWarn", "saveResetBtn",
    "wardrobeStage3Note", "nextRivalLabel", "rivalTrophyUnlocked", "districtLockedTag",
    "strategyTitle", "bubbleQueueTitle", "bubbleAutoResolveBtn", "fitPreferredTag",
    "fitMismatchTag", "borderPortTag",
}

FORBIDDEN_TOKENS = (
    "ifrs", "gaap", "wacc", "ebitda", "资产负债表", "資產負債表",
    "折现率", "折現率", "现金流量表", "現金流量表",
)
TRADITIONAL_CHARS = frozenset(
    "萬與專業東絲兩嚴個們這為麗舉義樂習書買亂爭雲產親億僅從倉儀價眾優會傳傷倫體餘僥偵側僑償"
    "兌點黨蘭關興養獸內網羅罰職聯聲腦臉臨致臺舊艙藝節華葉著藍藏蘇蘋處虛蟲蟻衛裝裏裡製複"
    "見觀覺覽觸訂計訊討訓記講談請謝認識讀寫語說話課調論變讓該詳評試誠諸謎證護報據擁擇擊戰搶擔擬攤攝"
    "敗貨販貪貫責貴費貼貿賠賺購賽贈贏錢銀銷錄鍾鐵鑼鑽閉閒開關門間問題陳陸陽階際雜難雙雞離電靜靚"
    "頂順須顧額顏題風颱飄飛餐飲飯餅餓館餸饒驚馬駕駛騎驗體髮鬥鬧魚鴨鵝鷄鳥龍龜貓頭長車輛輪轉輕輸"
    "過進遠連運遊選還郵鄰醫院釋針鈴鋪舖錶錦鎮鏡鐘靈響頁領頻員營動機發經濟總統線絡續"
    "紅級紙終結絕組細給維緊縮繳罷慣環現麵鹹時曬暫權標樓檔檯檸欄歡歐歲歷殘殺殼毀氣"
    "漢湯溝滿漁灣災無煙熱燈牆狀獨獲獎當異畫疊療瘋盜盡監盤瞓矚碼確礙禮禦種稱穩"
    "窮窩競筆算簡簽籠籌粵糧糾紀約納純紛練縣繼綿義聽腳膽臟艱艷範藥號術補橋創"
    "訪設訴詞詠誇誌誓誤誘誰謠識譜議財賬質趕趨蹟軟載較輔輝辦農迴違遙鄭釀鈎銅鋒錯鍛鍊鎖"
    "隊隨險雖頑颱飲飽養鮮鯉鴻鷹鹽麼黃齊齒嘅咗喺唔係啩嚟學傾冧"
)


def add_error(errors, path, message):
    errors.append(f"{path}: {message}")


def is_number(value):
    return type(value) in (int, float) and math.isfinite(value)


def read_list(errors, parent, key, path):
    if not isinstance(parent, dict) or key not in parent:
        add_error(errors, path, f"缺少数组字段 {key}")
        return []
    value = parent[key]
    if not isinstance(value, list):
        add_error(errors, f"{path}.{key}", "必须是数组")
        return []
    return value


def check_number(errors, parent, key, path, minimum=None, exclusive_minimum=False, integer=False):
    field_path = f"{path}.{key}"
    if not isinstance(parent, dict) or key not in parent:
        add_error(errors, field_path, "缺少数值字段")
        return None
    value = parent[key]
    if not is_number(value):
        add_error(errors, field_path, "必须是有限数值，且不得为布尔值")
        return None
    if integer and type(value) is not int:
        add_error(errors, field_path, f"必须是整数，实际为 {value!r}")
        return None
    if minimum is not None:
        invalid = value <= minimum if exclusive_minimum else value < minimum
        if invalid:
            operator = ">" if exclusive_minimum else ">="
            add_error(errors, field_path, f"必须 {operator} {minimum}，实际为 {value}")
            return None
    return value


def check_expected(errors, parent, key, expected, path):
    field_path = f"{path}.{key}"
    if not isinstance(parent, dict) or key not in parent:
        add_error(errors, field_path, f"缺少字段，应为 {expected!r}")
        return
    actual = parent[key]
    if is_number(actual) and is_number(expected):
        matches = math.isclose(actual, expected, rel_tol=0.0, abs_tol=1e-9)
    else:
        matches = actual == expected and type(actual) is type(expected)
    if not matches:
        add_error(errors, field_path, f"应为 {expected!r}，实际为 {actual!r}")


def check_reference(errors, value, valid_ids, path, description):
    if value is None and None in valid_ids:
        return
    if not isinstance(value, str) or not value.strip():
        add_error(errors, path, f"{description}必须是非空字符串" + ("或 null" if None in valid_ids else ""))
    elif value not in valid_ids:
        add_error(errors, path, f"未知{description} {value!r}")


def require_locale_field(errors, parent, key, path):
    if not isinstance(parent, dict) or key not in parent:
        add_error(errors, f"{path}.{key}", "缺少三语字段")
        return
    value = parent[key]
    if not isinstance(value, dict) or not any(lang in value for lang in LANG_KEYS):
        add_error(errors, f"{path}.{key}", "必须是包含 sc/tc/en 的三语对象")


def check_sc_tc(errors, sc, tc, path):
    if not isinstance(sc, str) or not isinstance(tc, str):
        return
    if len(sc.strip()) < 12:
        return
    if sc.strip() == tc.strip():
        add_error(errors, path, "简体长文本长度 >= 12，繁体不得照抄简体")
    if not any(char in TRADITIONAL_CHARS for char in tc):
        add_error(errors, path, "繁体长文本缺少繁体或港式特征字符")


def scan_locale_tree(errors, node, path, skip_root=False):
    if isinstance(node, dict):
        is_locale_node = any(key in node for key in LANG_KEYS)
        if is_locale_node and not skip_root:
            for key in LANG_KEYS:
                if key not in node:
                    add_error(errors, path, f"三语对象缺少 {key}")
                elif not isinstance(node[key], str) or not node[key].strip():
                    add_error(errors, f"{path}.{key}", "必须是非空字符串")
            if all(isinstance(node.get(key), str) for key in LANG_KEYS):
                check_sc_tc(errors, node["sc"], node["tc"], path)
        for key, value in node.items():
            scan_locale_tree(errors, value, f"{path}.{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            scan_locale_tree(errors, value, f"{path}[{index}]")


def scan_forbidden_tokens(errors, filename, raw_text):
    lowered = raw_text.casefold()
    for token in FORBIDDEN_TOKENS:
        if token.casefold() in lowered:
            add_error(errors, filename, f"出现专业说教违禁词 {token!r}")


def index_by_id(errors, items, path):
    indexed = {}
    for index, item in enumerate(items):
        item_path = f"{path}[{index}]"
        if not isinstance(item, dict):
            add_error(errors, item_path, "必须是对象")
            continue
        item_id = item.get("id")
        if not isinstance(item_id, str) or not item_id.strip():
            add_error(errors, f"{item_path}.id", "必须是非空字符串")
            continue
        if item_id in indexed:
            add_error(errors, f"{item_path}.id", f"重复 ID {item_id!r}")
            continue
        indexed[item_id] = item
    return indexed


def check_id_set(errors, actual, expected, path, description):
    for item_id in sorted(expected - set(actual)):
        add_error(errors, path, f"缺少{description} {item_id}")
    for item_id in sorted(set(actual) - expected):
        add_error(errors, path, f"出现未指定{description} {item_id}")


def load_json(errors, filename):
    path = DATA_DIR / filename
    try:
        raw = path.read_text(encoding="utf-8")
        value = json.loads(raw)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        add_error(errors, filename, f"无法读取或解析 JSON：{exc}")
        return {}, ""
    if not isinstance(value, dict):
        add_error(errors, filename, "JSON 根节点必须是对象")
        return {}, raw
    return value, raw


def parse_svg_polygons(errors, svg_path, path):
    if not isinstance(svg_path, str) or not svg_path.strip():
        add_error(errors, path, "svgPath 必须是非空字符串")
        return []
    polygons = []
    current = None
    chunks = re.findall(r"([MLZmlz])([^MLZmlz]*)", svg_path)
    residue = re.sub(r"[MLZmlz][^MLZmlz]*", "", svg_path)
    if not chunks or residue.strip():
        add_error(errors, path, "svgPath 含无法解析的内容；只支持 M/L/Z 直线路径")
        return []
    for command, number_text in chunks:
        numbers = [float(token) for token in re.findall(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)", number_text)]
        if len(numbers) % 2:
            add_error(errors, path, f"命令 {command} 的坐标数量不是偶数")
            return []
        points = list(zip(numbers[::2], numbers[1::2]))
        if command.upper() == "Z":
            if points or current is None:
                add_error(errors, path, "Z 命令位置或参数非法")
                return []
            if len(current) >= 3:
                polygons.append(current)
            current = None
            continue
        if not points:
            add_error(errors, path, f"命令 {command} 缺少坐标")
            return []
        if command.upper() == "M":
            if current is not None:
                if len(current) >= 3:
                    polygons.append(current)
                current = None
            current = [points[0]]
            points = points[1:]
        if current is None:
            add_error(errors, path, "L 命令之前缺少 M")
            return []
        current.extend(points)
    if current is not None:
        if len(current) >= 3:
            polygons.append(current)
    if not polygons:
        add_error(errors, path, "svgPath 未形成任何有效多边形")
    return polygons


def point_on_segment(x, y, first, second):
    x1, y1 = first
    x2, y2 = second
    cross = (x - x1) * (y2 - y1) - (y - y1) * (x2 - x1)
    if abs(cross) > 1e-8:
        return False
    return min(x1, x2) - 1e-9 <= x <= max(x1, x2) + 1e-9 and min(y1, y2) - 1e-9 <= y <= max(y1, y2) + 1e-9


def point_in_polygon(x, y, polygon):
    inside = False
    previous = polygon[-1]
    for current in polygon:
        if point_on_segment(x, y, previous, current):
            return True
        x1, y1 = previous
        x2, y2 = current
        if (y1 > y) != (y2 > y):
            intersection_x = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if intersection_x > x:
                inside = not inside
        previous = current
    return inside


def validate_geography_and_plots(errors, geography, data):
    geo_name = GEOGRAPHY_FILE
    filename = "districts_and_plots.json"
    for source, label in ((geography, geo_name), (data, filename)):
        view_box = source.get("mapViewBox")
        if not isinstance(view_box, dict):
            add_error(errors, f"{label}.mapViewBox", "必须是对象")
        else:
            check_expected(errors, view_box, "width", 1100, f"{label}.mapViewBox")
            check_expected(errors, view_box, "height", 760, f"{label}.mapViewBox")

    geo_districts = read_list(errors, geography, "districts", geo_name)
    geo_map = index_by_id(errors, geo_districts, f"{geo_name}.districts")
    check_id_set(errors, geo_map, set(DISTRICT_SPECS), f"{geo_name}.districts", "行政区")
    polygons_by_district = {}
    for district_id, spec in DISTRICT_SPECS.items():
        district = geo_map.get(district_id)
        if district is None:
            continue
        path = f"{geo_name}.districts[{district_id}]"
        check_expected(errors, district, "region", spec[0], path)
        check_expected(errors, district, "unlockTier", spec[1], path)
        polygons_by_district[district_id] = parse_svg_polygons(errors, district.get("svgPath"), path)

    districts = read_list(errors, data, "districts", filename)
    plots = read_list(errors, data, "plots", filename)
    if len(districts) != 18:
        add_error(errors, f"{filename}.districts", f"应有 18 区，实际为 {len(districts)}")
    if len(plots) != 54:
        add_error(errors, f"{filename}.plots", f"应有 54 铺，实际为 {len(plots)}")
    district_map = index_by_id(errors, districts, f"{filename}.districts")
    check_id_set(errors, district_map, set(DISTRICT_SPECS), f"{filename}.districts", "行政区")

    unlock_acts = read_list(errors, data, "unlockActs", filename)
    if len(unlock_acts) != 4:
        add_error(errors, f"{filename}.unlockActs", f"应有四幕，实际为 {len(unlock_acts)}")
    for index, act in enumerate(unlock_acts[:4]):
        path = f"{filename}.unlockActs[{index}]"
        if not isinstance(act, dict):
            add_error(errors, path, "必须是对象")
            continue
        tier = index + 1
        check_expected(errors, act, "act", tier, path)
        check_expected(errors, act, "unlockNetWorthHkd", TIER_UNLOCKS[tier], path)
        require_locale_field(errors, act, "title", path)
        require_locale_field(errors, act, "desc", path)

    for district_id, spec in DISTRICT_SPECS.items():
        district = district_map.get(district_id)
        if district is None:
            continue
        region, tier, capex, revenue, preferred, mismatched = spec
        path = f"{filename}.districts[{district_id}]"
        check_expected(errors, district, "region", region, path)
        check_expected(errors, district, "unlockTier", tier, path)
        check_expected(errors, district, "unlockNetWorthHkd", TIER_UNLOCKS[tier], path)
        check_expected(errors, district, "plotCount", 3, path)
        check_expected(errors, district, "capexMult", capex, path)
        check_expected(errors, district, "revenueTierMult", revenue, path)
        check_expected(errors, district, "preferredShops", preferred, path)
        check_expected(errors, district, "mismatchedShops", mismatched, path)
        for key in ("name", "customerProfile", "vibe"):
            require_locale_field(errors, district, key, path)
        bonus = district.get("monopolyBonus")
        if not isinstance(bonus, dict):
            add_error(errors, f"{path}.monopolyBonus", "必须是对象")
        else:
            check_expected(errors, bonus, "rentDiscountPct", 15, f"{path}.monopolyBonus")
            check_expected(errors, bonus, "trafficBoostPct", 25, f"{path}.monopolyBonus")
            require_locale_field(errors, bonus, "bannerText", f"{path}.monopolyBonus")

    plot_map = index_by_id(errors, plots, f"{filename}.plots")
    expected_plot_ids = {spec[0] for spec in PLOT_SPECS}
    check_id_set(errors, plot_map, expected_plot_ids, f"{filename}.plots", "铺位")
    actual_counts = Counter()
    coordinates = []
    for plot_id, district_id, expected_x, expected_y, indoor, tag in PLOT_SPECS:
        plot = plot_map.get(plot_id)
        if plot is None:
            continue
        path = f"{filename}.plots[{plot_id}]"
        check_expected(errors, plot, "districtId", district_id, path)
        check_expected(errors, plot, "x", expected_x, path)
        check_expected(errors, plot, "y", expected_y, path)
        check_expected(errors, plot, "isIndoor", indoor, path)
        check_expected(errors, plot, "specialTag", tag, path)
        actual_counts[district_id] += 1
        x = plot.get("x")
        y = plot.get("y")
        if is_number(x) and is_number(y):
            coordinates.append((plot_id, x, y))
            polygons = polygons_by_district.get(district_id, [])
            if polygons and not any(point_in_polygon(x, y, polygon) for polygon in polygons):
                add_error(errors, path, f"坐标 ({x}, {y}) 不在 {district_id} 的 svgPath 多边形内部")
        rent = check_number(errors, plot, "baseRentDaily", path, minimum=0, exclusive_minimum=True, integer=True)
        traffic = check_number(errors, plot, "trafficMultiplier", path, minimum=0, exclusive_minimum=True)
        tier = DISTRICT_SPECS[district_id][1]
        low, high = TIER_RENT_RANGES[tier]
        if rent is not None and not low <= rent <= high:
            add_error(errors, f"{path}.baseRentDaily", f"Tier {tier} 日租须在 {low}–{high}，实际为 {rent}")
        if traffic is not None and not 0.94 <= traffic <= 1.42:
            add_error(errors, f"{path}.trafficMultiplier", f"须在 0.94–1.42，实际为 {traffic}")
        require_locale_field(errors, plot, "name", path)
        require_locale_field(errors, plot, "flavor", path)

    for district_id in DISTRICT_SPECS:
        if actual_counts[district_id] != 3:
            add_error(errors, f"{filename}.plots", f"{district_id} 应恰好 3 铺，实际为 {actual_counts[district_id]}")
    for first in range(len(coordinates)):
        first_id, x1, y1 = coordinates[first]
        for second in range(first + 1, len(coordinates)):
            second_id, x2, y2 = coordinates[second]
            distance = math.hypot(x1 - x2, y1 - y2)
            if distance < 14.0 - 1e-9:
                add_error(errors, f"{filename}.plots", f"{first_id} 与 {second_id} 间距 {distance:.3f} < 14.0px")


def validate_shop_types(errors, data):
    filename = "shop_types.json"
    strategies = data.get("operatingStrategies")
    if not isinstance(strategies, list):
        add_error(errors, f"{filename}.operatingStrategies", "必须是数组")
        strategies = []
    if len(strategies) != 3:
        add_error(errors, f"{filename}.operatingStrategies", f"应有 3 种打法，实际为 {len(strategies)}")
    strategy_map = index_by_id(errors, strategies, f"{filename}.operatingStrategies")
    check_id_set(errors, strategy_map, set(STRATEGY_SPECS), f"{filename}.operatingStrategies", "经营打法")
    for strategy_id, expected_values in STRATEGY_SPECS.items():
        strategy = strategy_map.get(strategy_id)
        if strategy is None:
            continue
        path = f"{filename}.operatingStrategies[{strategy_id}]"
        for key, expected in zip(STRATEGY_FIELDS, expected_values):
            check_expected(errors, strategy, key, expected, path)
        require_locale_field(errors, strategy, "name", path)
        require_locale_field(errors, strategy, "desc", path)

    shops = read_list(errors, data, "shopTypes", filename)
    if len(shops) != 7:
        add_error(errors, f"{filename}.shopTypes", f"应有 7 个店型，实际为 {len(shops)}")
    shop_map = index_by_id(errors, shops, f"{filename}.shopTypes")
    check_id_set(errors, shop_map, SHOP_IDS, f"{filename}.shopTypes", "店型")
    for shop_id, spec in SHOP_SPECS.items():
        shop = shop_map.get(shop_id)
        if shop is None:
            continue
        path = f"{filename}.shopTypes[{shop_id}]"
        check_expected(errors, shop, "icon", spec[0], path)
        for key, expected in zip(SHOP_NUMERIC_FIELDS, spec[1:8]):
            check_expected(errors, shop, key, expected, path)
        for key in ("name", "themeTag", "desc"):
            require_locale_field(errors, shop, key, path)
        upgrades = read_list(errors, shop, "upgrades", path)
        if len(upgrades) != 3:
            add_error(errors, f"{path}.upgrades", f"必须恰好 3 级，实际为 {len(upgrades)}")
        expected_upgrades = ((0, 1.0), *spec[8])
        for index, upgrade in enumerate(upgrades[:3]):
            upgrade_path = f"{path}.upgrades[{index}]"
            if not isinstance(upgrade, dict):
                add_error(errors, upgrade_path, "必须是对象")
                continue
            check_expected(errors, upgrade, "level", index + 1, upgrade_path)
            check_expected(errors, upgrade, "cost", expected_upgrades[index][0], upgrade_path)
            check_expected(errors, upgrade, "revenueMult", expected_upgrades[index][1], upgrade_path)
            require_locale_field(errors, upgrade, "title", upgrade_path)


def validate_rivals(errors, data):
    filename = "rivals.json"
    rivals = read_list(errors, data, "rivals", filename)
    if len(rivals) != 9:
        add_error(errors, f"{filename}.rivals", f"应有 9 位对手，实际为 {len(rivals)}")
    rival_map = index_by_id(errors, rivals, f"{filename}.rivals")
    check_id_set(errors, rival_map, set(RIVAL_SPECS), f"{filename}.rivals", "对手")
    previous_worth = None
    for index, (rival_id, spec) in enumerate(RIVAL_SPECS.items()):
        rival = rival_map.get(rival_id)
        if rival is None:
            continue
        rank, avatar, worth, stores, trophy_icon, effects = spec
        path = f"{filename}.rivals[{rival_id}]"
        if index < len(rivals) and isinstance(rivals[index], dict):
            check_expected(errors, rivals[index], "id", rival_id, f"{filename}.rivals[{index}]")
        check_expected(errors, rival, "initialRank", rank, path)
        check_expected(errors, rival, "avatar", avatar, path)
        check_expected(errors, rival, "netWorthHkd", worth, path)
        check_expected(errors, rival, "storeCount", stores, path)
        if previous_worth is not None and worth <= previous_worth:
            add_error(errors, f"{path}.netWorthHkd", "对手身家必须严格递增")
        previous_worth = worth
        for key in ("name", "title", "overtakeQuote"):
            require_locale_field(errors, rival, key, path)
        trophy = rival.get("trophy")
        if not isinstance(trophy, dict) or not trophy:
            add_error(errors, f"{path}.trophy", "必须是非空对象")
            continue
        check_expected(errors, trophy, "icon", trophy_icon, f"{path}.trophy")
        require_locale_field(errors, trophy, "name", f"{path}.trophy")
        require_locale_field(errors, trophy, "desc", f"{path}.trophy")
        actual_effects = trophy.get("effects")
        if not isinstance(actual_effects, dict) or not actual_effects:
            add_error(errors, f"{path}.trophy.effects", "必须是非空对象")
            continue
        if set(actual_effects) != set(effects):
            add_error(errors, f"{path}.trophy.effects", f"效果键应为 {sorted(effects)}，实际为 {sorted(actual_effects)}")
        for key, expected in effects.items():
            check_expected(errors, actual_effects, key, expected, f"{path}.trophy.effects")


def validate_managers_and_unis(errors, data):
    filename = "managers_and_unis.json"
    name_pool = data.get("namePool")
    if not isinstance(name_pool, dict):
        add_error(errors, f"{filename}.namePool", "必须是对象")
        name_pool = {}
    for key in ("surnames", "nicknames"):
        entries = read_list(errors, name_pool, key, f"{filename}.namePool")
        if len(entries) != 24:
            add_error(errors, f"{filename}.namePool.{key}", f"应恰好 24 项，实际为 {len(entries)}")

    traits = read_list(errors, data, "traits", filename)
    if len(traits) != 12:
        add_error(errors, f"{filename}.traits", f"应恰好 12 个词条，实际为 {len(traits)}")
    trait_map = index_by_id(errors, traits, f"{filename}.traits")
    check_id_set(errors, trait_map, TRAIT_IDS, f"{filename}.traits", "天赋词条")
    regular_count = 0
    mythic_count = 0
    regular_rarities = set()
    for trait_id, trait in trait_map.items():
        path = f"{filename}.traits[{trait_id}]"
        in_gacha = trait.get("inGachaPool")
        rarity = trait.get("rarity")
        if type(in_gacha) is not bool:
            add_error(errors, f"{path}.inGachaPool", "必须是布尔值")
        elif in_gacha:
            regular_count += 1
            if rarity not in {"R", "SR", "SSR"}:
                add_error(errors, f"{path}.rarity", "常规词条必须为 R/SR/SSR")
            else:
                regular_rarities.add(rarity)
        else:
            mythic_count += 1
            if rarity != "MYTHIC":
                add_error(errors, f"{path}.rarity", "非抽卡词条必须为 MYTHIC")
        require_locale_field(errors, trait, "name", path)
        require_locale_field(errors, trait, "desc", path)
        if not isinstance(trait.get("effects"), dict) or not trait.get("effects"):
            add_error(errors, f"{path}.effects", "必须是非空对象")
    if regular_count != 10 or mythic_count != 2 or regular_rarities != {"R", "SR", "SSR"}:
        add_error(errors, f"{filename}.traits", "必须为 10 个 R/SR/SSR 抽卡词条 + 2 个 MYTHIC 事件词条")
    for trait_id in MYTHIC_TRAIT_IDS:
        trait = trait_map.get(trait_id)
        if trait is not None:
            check_expected(errors, trait, "inGachaPool", False, f"{filename}.traits[{trait_id}]")
            check_expected(errors, trait, "rarity", "MYTHIC", f"{filename}.traits[{trait_id}]")

    universities = read_list(errors, data, "universities", filename)
    if len(universities) != 5:
        add_error(errors, f"{filename}.universities", f"应有 5 所高校，实际为 {len(universities)}")
    university_map = index_by_id(errors, universities, f"{filename}.universities")
    check_id_set(errors, university_map, set(UNIVERSITY_SPECS), f"{filename}.universities", "高校")
    for university_id, spec in UNIVERSITY_SPECS.items():
        university = university_map.get(university_id)
        if university is None:
            continue
        cost, cooldown, boosts, ssr = spec
        path = f"{filename}.universities[{university_id}]"
        check_expected(errors, university, "lectureCost", cost, path)
        check_expected(errors, university, "cooldownDays", cooldown, path)
        check_expected(errors, university, "ssrRateBoostPct", ssr, path)
        actual_boosts = university.get("statFloorBoost")
        if not isinstance(actual_boosts, dict):
            add_error(errors, f"{path}.statFloorBoost", "必须是对象")
        else:
            for key, expected in boosts.items():
                check_expected(errors, actual_boosts, key, expected, f"{path}.statFloorBoost")
        require_locale_field(errors, university, "name", path)
        require_locale_field(errors, university, "campusJoke", path)
    return set(trait_map)


def validate_events_and_news(errors, data, trait_ids):
    filename = "events_and_news.json"
    environments = read_list(errors, data, "dailyEnvironments", filename)
    if len(environments) != 10:
        add_error(errors, f"{filename}.dailyEnvironments", f"应有 10 种环境，实际为 {len(environments)}")
    environment_map = index_by_id(errors, environments, f"{filename}.dailyEnvironments")
    check_id_set(errors, environment_map, ENVIRONMENT_IDS, f"{filename}.dailyEnvironments", "环境")
    for environment_id, environment in environment_map.items():
        path = f"{filename}.dailyEnvironments[{environment_id}]"
        for key in ("streetTrafficMult", "indoorTrafficMult", "stockLoungeMult"):
            check_number(errors, environment, key, path, minimum=0, exclusive_minimum=True)
        special_mult = environment.get("specialTagMult")
        if not isinstance(special_mult, dict):
            add_error(errors, f"{path}.specialTagMult", "必须是对象")
        else:
            for tag, value in special_mult.items():
                check_reference(errors, tag, SPECIAL_TAGS - {None}, f"{path}.specialTagMult", "特殊标签")
                if not is_number(value) or value <= 0:
                    add_error(errors, f"{path}.specialTagMult.{tag}", "倍率必须是有限正数")
        require_locale_field(errors, environment, "name", path)
        require_locale_field(errors, environment, "desc", path)
    southbound = environment_map.get("southbound_mega_wave")
    if southbound is not None:
        path = f"{filename}.dailyEnvironments[southbound_mega_wave]"
        for key, expected in (("streetTrafficMult", 1.22), ("indoorTrafficMult", 1.28), ("stockLoungeMult", 1.1)):
            check_expected(errors, southbound, key, expected, path)
        check_expected(errors, southbound, "specialTagMult", {"border_port": 2.35, "tourist_hub": 1.45}, path)
    northbound = environment_map.get("northbound_weekend")
    if northbound is not None:
        check_expected(
            errors, northbound, "specialTagMult",
            {"border_port": 1.35, "hkust": 1.05, "central_cbd": 0.88},
            f"{filename}.dailyEnvironments[northbound_weekend]",
        )

    events = read_list(errors, data, "interactiveEvents", filename)
    if len(events) != 30:
        add_error(errors, f"{filename}.interactiveEvents", f"应恰好 30 条事件，实际为 {len(events)}")
    event_map = index_by_id(errors, events, f"{filename}.interactiveEvents")
    type_counts = Counter(event.get("bubbleType") for event in event_map.values())
    expected_counts = {"opportunity": 15, "boom": 9, "crisis": 6}
    if type_counts != Counter(expected_counts):
        add_error(errors, f"{filename}.interactiveEvents", f"事件比例应为 {expected_counts}，实际为 {dict(type_counts)}")
    dispatch_boom_events = set()
    chain_failure_events = set()
    mutation_sources = Counter()
    for event_id, event in event_map.items():
        path = f"{filename}.interactiveEvents[{event_id}]"
        bubble_type = event.get("bubbleType")
        if bubble_type not in expected_counts:
            add_error(errors, f"{path}.bubbleType", "必须为 opportunity/boom/crisis")
        if not isinstance(event.get("bubbleIcon"), str) or not event.get("bubbleIcon", "").strip():
            add_error(errors, f"{path}.bubbleIcon", "必须是非空字符串")
        check_expected(errors, event, "durationDays", 14, path)
        cooldown = check_number(errors, event, "cooldownDays", path, minimum=1, integer=True)
        manager_pr = check_number(errors, event, "managerAutoResolvePr", path, minimum=0, integer=True)
        if bubble_type == "crisis":
            if cooldown is not None and cooldown < 38:
                add_error(errors, f"{path}.cooldownDays", f"危机事件必须 >= 38，实际为 {cooldown}")
            if manager_pr is not None and not 50 <= manager_pr <= 72:
                add_error(errors, f"{path}.managerAutoResolvePr", f"危机事件须在 50–72，实际为 {manager_pr}")
        require_locale_field(errors, event, "title", path)
        require_locale_field(errors, event, "story", path)

        trigger = event.get("trigger")
        if not isinstance(trigger, dict):
            add_error(errors, f"{path}.trigger", "必须是对象")
            trigger = {}
        for key in ("minStores", "region", "districtId", "shopType", "specialTag", "oneTimeOnly"):
            if key not in trigger:
                add_error(errors, f"{path}.trigger", f"缺少字段 {key}")
        check_number(errors, trigger, "minStores", f"{path}.trigger", minimum=1, integer=True)
        check_reference(errors, trigger.get("region"), REGIONS | {None}, f"{path}.trigger.region", "区域")
        check_reference(errors, trigger.get("districtId"), set(DISTRICT_SPECS) | {None}, f"{path}.trigger.districtId", "行政区 ID")
        check_reference(errors, trigger.get("shopType"), SHOP_IDS | {None}, f"{path}.trigger.shopType", "店型 ID")
        check_reference(errors, trigger.get("specialTag"), SPECIAL_TAGS, f"{path}.trigger.specialTag", "特殊标签")
        if type(trigger.get("oneTimeOnly")) is not bool:
            add_error(errors, f"{path}.trigger.oneTimeOnly", "必须是布尔值")

        choices = read_list(errors, event, "choices", path)
        if len(choices) < 2:
            add_error(errors, f"{path}.choices", "每条事件至少要有两个选择")
        choice_map = index_by_id(errors, choices, f"{path}.choices")
        auto_id = event.get("autoResolveChoiceId")
        if auto_id not in choice_map:
            add_error(errors, f"{path}.autoResolveChoiceId", f"必须指向合法 choices[].id，实际为 {auto_id!r}")
        for choice_id, choice in choice_map.items():
            choice_path = f"{path}.choices[{choice_id}]"
            require_locale_field(errors, choice, "label", choice_path)
            require_locale_field(errors, choice, "outcome", choice_path)
            req_pr = check_number(errors, choice, "reqPrStat", choice_path, minimum=0, integer=True)
            req_stores = check_number(errors, choice, "reqMinStores", choice_path, minimum=0, integer=True)
            effects = choice.get("effects")
            if not isinstance(effects, dict):
                add_error(errors, f"{choice_path}.effects", "必须是对象")
                continue
            effect_fields = (
                "cashDelta", "cashDeltaPctOfDailyRev", "repDelta", "chainDebuffDays",
                "chainRevMult", "storeBoostTodayMult", "managerMutation", "dispatchFromNearby",
            )
            for key in effect_fields:
                if key not in effects:
                    add_error(errors, f"{choice_path}.effects", f"缺少字段 {key}")
            for key in ("cashDelta", "cashDeltaPctOfDailyRev", "repDelta"):
                check_number(errors, effects, key, f"{choice_path}.effects")
            check_number(errors, effects, "chainDebuffDays", f"{choice_path}.effects", minimum=0, integer=True)
            check_number(errors, effects, "chainRevMult", f"{choice_path}.effects", minimum=0, exclusive_minimum=True)
            check_number(errors, effects, "storeBoostTodayMult", f"{choice_path}.effects", minimum=0, exclusive_minimum=True)
            check_reference(errors, effects.get("managerMutation"), trait_ids | {None}, f"{choice_path}.effects.managerMutation", "变异词条 ID")
            if type(effects.get("dispatchFromNearby")) is not bool:
                add_error(errors, f"{choice_path}.effects.dispatchFromNearby", "必须是布尔值")
            if effects.get("dispatchFromNearby") is True and bubble_type == "boom" and req_stores in (2, 3):
                dispatch_boom_events.add(event_id)
            if effects.get("chainDebuffDays") == 3 and effects.get("chainRevMult") in (0.78, 0.75):
                chain_failure_events.add(event_id)
            mutation = effects.get("managerMutation")
            if mutation in MYTHIC_TRAIT_IDS:
                mutation_sources[mutation] += 1
            if bubble_type == "crisis" and req_pr is not None and req_pr >= 50:
                positive_cash = any(is_number(effects.get(key)) and effects.get(key) > 0 for key in ("cashDelta", "cashDeltaPctOfDailyRev"))
                if not positive_cash or effects.get("repDelta", -1) < 0 or effects.get("chainDebuffDays") != 0:
                    add_error(errors, choice_path, "危机高稳场选项必须正向反杀：有正现金收益、无负口碑、无连坐")

        auto_choice = choice_map.get(auto_id)
        if isinstance(auto_choice, dict) and isinstance(auto_choice.get("effects"), dict):
            effects = auto_choice["effects"]
            if bubble_type in {"opportunity", "boom"}:
                for key in ("cashDelta", "cashDeltaPctOfDailyRev", "repDelta"):
                    if not is_number(effects.get(key)) or effects.get(key) < 0:
                        add_error(errors, f"{path}.autoResolveChoiceId", f"正向事件自动选项的 {key} 必须 >= 0")
                if effects.get("chainDebuffDays") != 0:
                    add_error(errors, f"{path}.autoResolveChoiceId", "正向事件自动选项不得有连坐减益")
            elif bubble_type == "crisis":
                loses = (
                    effects.get("cashDelta", 0) < 0 or effects.get("cashDeltaPctOfDailyRev", 0) < 0
                    or effects.get("repDelta", 0) < 0 or effects.get("chainDebuffDays", 0) > 0
                    or effects.get("storeBoostTodayMult", 1) < 1
                )
                if not loses:
                    add_error(errors, f"{path}.autoResolveChoiceId", "危机自动选项必须是超时未处理的吃亏选项")
        if bubble_type == "crisis" and not any(
            isinstance(choice, dict) and is_number(choice.get("reqPrStat")) and choice["reqPrStat"] >= 50
            for choice in choices
        ):
            add_error(errors, f"{path}.choices", "危机事件至少要有一个 reqPrStat >= 50 的反杀选项")

    if len(dispatch_boom_events) < 5:
        add_error(errors, f"{filename}.interactiveEvents", f"至少 5 条 boom 需含 reqMinStores=2/3 的跨店支援选项，实际 {len(dispatch_boom_events)}")
    if len(chain_failure_events) < 2:
        add_error(errors, f"{filename}.interactiveEvents", "至少 2 条事件需含 chainDebuffDays=3 且 chainRevMult=0.78/0.75 的失败选项")
    for mutation, event_id in (("alien_boost", "evt_saikung_alien"), ("matrix_neo", "evt_matrix_cheatcode")):
        event = event_map.get(event_id)
        if event is None:
            add_error(errors, f"{filename}.interactiveEvents", f"缺少指定事件 {event_id}")
            continue
        produces_mutation = any(
            isinstance(choice, dict)
            and isinstance(choice.get("effects"), dict)
            and choice["effects"].get("managerMutation") == mutation
            for choice in event.get("choices", [])
        )
        if not produces_mutation:
            add_error(errors, f"{filename}.interactiveEvents[{event_id}]", f"该事件必须能产出 {mutation}")
        if mutation_sources[mutation] < 1:
            add_error(errors, f"{filename}.interactiveEvents", f"缺少可产出 {mutation} 的选项")

    event_blobs = {
        event_id: json.dumps(event, ensure_ascii=False).casefold()
        for event_id, event in event_map.items()
    }
    theme_checks = (
        ("西贡飞碟脑开发", (("西贡", "西貢", "sai kung"), ("飞碟", "飛碟", "ufo", "alien"))),
        ("街机矩阵觉醒", (("↑↑↓↓←→←→", "矩阵", "矩陣", "matrix"),)),
        ("2036 穿越股民", (("2036",),)),
        ("TVB 豪门争产", (("tvb",), ("争产", "爭產", "inheritance", "family feud"))),
        ("长洲抢包山庆功", (("长洲", "長洲", "cheung chau"), ("抢包山", "搶包山", "bun festival", "bun scrambling"))),
        ("沙田头马马主买单", (("沙田", "sha tin"), ("头马", "頭馬", "winning horse", "horse owner"))),
        ("跨境旅游团大巴", (("跨境", "口岸", "border"), ("旅游团", "旅行團", "tour bus", "tour group"))),
        ("科大 AI 摇茶机器人", (("科大", "hkust"), ("摇茶", "搖茶", "tea"), ("机器人", "機械人", "robot"))),
        ("兰桂坊初恋奶茶", (("兰桂坊", "蘭桂坊", "lan kwai fong"), ("初恋", "初戀", "first love"))),
        ("彩虹邨时尚封面", (("彩虹", "choi hung"), ("时尚", "時尚", "fashion"), ("封面", "cover"))),
        ("昂坪云海锦鲤", (("昂坪", "ngong ping"), ("锦鲤", "錦鯉", "koi"))),
        ("春秧街电车下午茶", (("春秧街", "chun yeung"), ("电车", "電車", "tram"), ("下午茶", "afternoon tea"))),
        ("庙街塔罗旺财", (("庙街", "廟街", "temple street"), ("塔罗", "塔羅", "tarot"))),
        ("货柜码头船长手信", (("货柜", "貨櫃", "container"), ("船长", "船長", "captain"), ("手信", "souvenir"))),
        ("启德巨星外卖", (("启德", "啟德", "kai tak"), ("巨星", "superstar", "celebrity"), ("外卖", "外賣", "takeout", "delivery"))),
        ("顶流百米长龙", (("顶流", "頂流", "megastar", "superstar"), ("百米", "hundred-meter", "100-meter"))),
        ("口岸爆收银", (("罗湖", "羅湖", "lo wu", "落马洲", "落馬洲", "lok ma chau"), ("收银", "收銀", "checkout", "register"))),
        ("红馆启德安可散场", (("红馆", "紅館", "coliseum", "启德", "啟德", "kai tak"), ("安可", "encore"))),
        ("社交帖十万赞", (("小红书", "小紅書", "instagram", "ig"), ("十万", "十萬", "100,000", "100k"))),
        ("八号风球报复觅食", (("八号", "八號", "typhoon 8"), ("报复", "報復", "revenge"))),
        ("维港烟花海傍", (("维港", "維港", "victoria harbour"), ("烟花", "煙花", "fireworks"))),
        ("动漫书展扫货", (("动漫", "動漫", "anime", "comic", "书展", "書展", "book fair"), ("扫货", "掃貨", "shopping", "haul"))),
        ("夜马头奖包场", (("夜马", "夜馬", "night races"), ("头奖", "頭獎", "jackpot"), ("包场", "包場", "buy out", "private party"))),
        ("毕业谢师宴", (("毕业", "畢業", "graduation"), ("谢师", "謝師", "teacher"))),
        ("直播空杯碰瓷", (("空杯", "empty cup"), ("碰瓷", "scam", "livestream"))),
        ("亏钱大叔抱路由器", (("wi-fi", "wifi"), ("路由器", "router"))),
        ("黑心财团五折演员", (("五折", "5折", "half price", "50%"), ("演员", "演員", "actor", "fake queue"))),
        ("包租婆糖水加租", (("包租婆", "landlady"), ("糖水", "dessert"), ("加租", "rent hike", "rent increase"))),
        ("恶意剪辑黑暗料理", (("恶意剪辑", "惡意剪輯", "malicious edit", "deceptively edited"), ("黑暗料理", "dark cuisine", "cursed dish"))),
        ("对手高薪挖角", (("挖角", "poach"), ("高薪", "high salary", "big money", "double pay"))),
    )
    for label, token_groups in theme_checks:
        found = any(
            all(any(token.casefold() in blob for token in alternatives) for alternatives in token_groups)
            for blob in event_blobs.values()
        )
        if not found:
            add_error(errors, f"{filename}.interactiveEvents", f"缺少指定事件主题：{label}")

    news = read_list(errors, data, "newsTicker", filename)
    if len(news) < 40:
        add_error(errors, f"{filename}.newsTicker", f"至少 40 条快报，实际为 {len(news)}")
    for index, item in enumerate(news):
        path = f"{filename}.newsTicker[{index}]"
        if not isinstance(item, dict):
            add_error(errors, path, "必须是三语对象")
            continue
        for lang in LANG_KEYS:
            if not isinstance(item.get(lang), str) or not item.get(lang, "").strip():
                add_error(errors, f"{path}.{lang}", "快报必须是非空字符串")
        if all(isinstance(item.get(lang), str) for lang in LANG_KEYS):
            check_sc_tc(errors, item["sc"], item["tc"], path)


def compare_ui_locale_trees(errors, sc_node, tc_node, en_node, path):
    nodes = {"sc": sc_node, "tc": tc_node, "en": en_node}
    dict_flags = {key: isinstance(value, dict) for key, value in nodes.items()}
    if any(dict_flags.values()):
        if not all(dict_flags.values()):
            add_error(errors, path, "三语节点结构不一致")
            return
        key_sets = {key: set(value) for key, value in nodes.items()}
        union = set().union(*key_sets.values())
        for key in sorted(union):
            missing = [lang for lang in LANG_KEYS if key not in key_sets[lang]]
            if missing:
                add_error(errors, f"{path}.{key}", f"缺少语言键：{', '.join(missing)}")
                continue
            compare_ui_locale_trees(errors, sc_node[key], tc_node[key], en_node[key], f"{path}.{key}")
        return
    for lang, value in nodes.items():
        if not isinstance(value, str) or not value.strip():
            add_error(errors, f"{path}.{lang}", "UI 词条必须是非空字符串")
    if isinstance(sc_node, str) and isinstance(tc_node, str):
        check_sc_tc(errors, sc_node, tc_node, path)


def validate_ui_locales(errors, data):
    filename = "ui_locales.json"
    if set(data) != set(LANG_KEYS):
        add_error(errors, filename, f"根节点必须且只能包含 {LANG_KEYS}")
    roots = {}
    for lang in LANG_KEYS:
        value = data.get(lang)
        if not isinstance(value, dict):
            add_error(errors, f"{filename}.{lang}", "根语言节点必须是字典")
            value = {}
        roots[lang] = value
    sc_keys = set(roots["sc"])
    for lang in ("tc", "en"):
        if set(roots[lang]) != sc_keys:
            add_error(errors, f"{filename}.{lang}", "UI 键必须与 sc 100% 对称")
    for key in sorted(UI_REQUIRED_KEYS - sc_keys):
        add_error(errors, f"{filename}.sc", f"缺少必需 UI 键 {key}")
    compare_ui_locale_trees(errors, roots["sc"], roots["tc"], roots["en"], filename)


def main():
    print("《城市之王 v2.0：18 区 54 铺、四幕经济、气泡事件与三语数据体检报告》")
    errors = []
    loaded = {}
    for filename in (*DATA_FILES, GEOGRAPHY_FILE):
        loaded[filename], _ = load_json(errors, filename)
    for filename in DATA_FILES:
        decoded_text = json.dumps(loaded[filename], ensure_ascii=False)
        scan_forbidden_tokens(errors, filename, decoded_text)
        scan_locale_tree(errors, loaded[filename], filename, skip_root=(filename == "ui_locales.json"))

    validate_geography_and_plots(errors, loaded[GEOGRAPHY_FILE], loaded["districts_and_plots.json"])
    validate_shop_types(errors, loaded["shop_types.json"])
    validate_rivals(errors, loaded["rivals.json"])
    trait_ids = validate_managers_and_unis(errors, loaded["managers_and_unis.json"])
    validate_events_and_news(errors, loaded["events_and_news.json"], trait_ids)
    validate_ui_locales(errors, loaded["ui_locales.json"])

    if errors:
        print(f"\n共发现 {len(errors)} 个具体错误：")
        for index, message in enumerate(errors, start=1):
            print(f"{index:03d}. {message}")
        print("\nFAIL")
        return 1

    event_counts = Counter(event["bubbleType"] for event in loaded["events_and_news.json"]["interactiveEvents"])
    print("\n校验通过摘要：")
    print("- 真实地理：18 区 ID、区域与幕次一致；54 铺全部落在对应 svgPath 内，两两间距 >= 14.0px")
    print("- 四幕解锁：0 / 3,800,000 / 30,000,000 / 195,000,000 HKD 精确匹配")
    print("- 店型与打法：3 种经营策略、7 大店型及三级升级数值精确匹配")
    print("- 对手与人才：9 位对手及永久 trophy、24 姓氏、24 绰号、12 词条、5 所高校全部通过")
    print(f"- 气泡事件：{event_counts['opportunity']} opportunity + {event_counts['boom']} boom + {event_counts['crisis']} crisis；10 种环境；{len(loaded['events_and_news.json']['newsTicker'])} 条快报")
    print(f"- 三语 UI：{len(loaded['ui_locales.json']['sc'])} 个键，sc/tc/en 对称；六份 JSON 无说教违禁词")
    print("\nPASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
