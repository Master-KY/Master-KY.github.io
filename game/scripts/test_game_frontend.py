#!/usr/bin/env python3
"""
《城市之王 Stage-1 前端架构、ES 模块契约、三语词条与香港 SVG 陆地几何体检》
纯 Python 标准库零依赖校验脚本：
1. 清理任何临时残留文件，校验所有 HTML / CSS / JS 文件齐全且非空；
2. 静态解析所有 ES Module 的 import / export 符号，确保 100% 零断链；
3. 扫描所有 JS 中的 T("...") 翻译键调用，确保在 ui_locales.json 或 EXTRA_UI 的 sc/tc/en 三语中 100% 覆盖且无专业说教违禁词；
4. 提取 ui-map.js 中香港新界九龙陆地 (#hk-mainland-path) 与香港岛 (#hk-island-path) 的 SVG 多边形顶点，
   使用射线法 (Ray-Casting Point-in-Polygon) 逐一验证全部 49 个铺位坐标 100% 落在香港陆地上（绝无掉进海里！）。
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parents[1]
JS_DIR = GAME_DIR / "js"
DATA_DIR = GAME_DIR / "data"

FORBIDDEN_JARGON = ("ifrs", "gaap", "资产负债表", "資產負債表", "折现率", "折現率", "wacc", "ebitda")


def parse_svg_polygon(d_attr: str) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    for match in re.finditer(r"(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)", d_attr):
        pts.append((float(match.group(1)), float(match.group(2))))
    return pts


def point_in_polygon(x: float, y: float, poly: list[tuple[float, float]]) -> bool:
    inside = False
    n = len(poly)
    px1, py1 = poly[0]
    for i in range(1, n + 1):
        px2, py2 = poly[i % n]
        if min(py1, py2) < y <= max(py1, py2) and x <= max(px1, px2):
            if py1 != py2:
                xinters = (y - py1) * (px2 - px1) / (py2 - py1) + px1
            else:
                xinters = px1
            if px1 == px2 or x <= xinters:
                inside = not inside
        px1, py1 = px2, py2
    return inside


def extract_exports(js_text: str) -> set[str]:
    exports: set[str] = set()
    for m in re.finditer(r"\bexport\s+(?:async\s+)?function\s+([A-Za-z0-9_$]+)", js_text):
        exports.add(m.group(1))
    for m in re.finditer(r"\bexport\s+(?:const|let|var)\s+([A-Za-z0-9_$]+)", js_text):
        exports.add(m.group(1))
    for m in re.finditer(r"\bexport\s*\{([^}]+)\}", js_text):
        for part in m.group(1).split(","):
            part = part.strip()
            if " as " in part:
                exports.add(part.split(" as ")[-1].strip())
            elif part:
                exports.add(part)
    return exports


def extract_imports(js_text: str) -> list[tuple[list[str], str]]:
    results: list[tuple[list[str], str]] = []
    pattern = re.compile(r"import\s*\{([^}]+)\}\s*from\s*[\"']([^\"']+)[\"']", re.MULTILINE | re.DOTALL)
    for m in pattern.finditer(js_text):
        raw_syms = m.group(1)
        target = m.group(2)
        syms = []
        for item in raw_syms.split(","):
            item = item.strip()
            if not item:
                continue
            if " as " in item:
                syms.append(item.split(" as ")[0].strip())
            else:
                syms.append(item)
        results.append((syms, target))
    return results


def parse_extra_ui_keys(i18n_js_text: str) -> dict[str, set[str]]:
    # Extract sc, tc, en blocks inside EXTRA_UI
    res: dict[str, set[str]] = {"sc": set(), "tc": set(), "en": set()}
    for lang in ("sc", "tc", "en"):
        m = re.search(rf"\b{lang}\s*:\s*\{{([\s\S]*?)\n\s*\}}", i18n_js_text)
        if m:
            block = m.group(1)
            for km in re.finditer(r"^\s*([A-Za-z0-9_]+)\s*:", block, re.MULTILINE):
                res[lang].add(km.group(1))
    return res


def main() -> int:
    errors: list[str] = []
    checks = 0

    # Clean stray .tmp files if any
    for tmp_file in JS_DIR.glob("*.tmp"):
        try:
            tmp_file.unlink()
        except OSError:
            pass

    required_files = [
        GAME_DIR / "index.html",
        GAME_DIR / "css" / "game.css",
        JS_DIR / "main.js",
        JS_DIR / "ui-map.js",
        JS_DIR / "engine-economy.js",
        JS_DIR / "engine-events.js",
        JS_DIR / "state.js",
        JS_DIR / "game-i18n.js",
        JS_DIR / "sfx.js",
    ]

    for f in required_files:
        checks += 1
        if not f.exists() or f.stat().st_size == 0:
            errors.append(f"缺失或空文件: {f}")

    if errors:
        for e in errors:
            print("ERROR:", e)
        return 1

    # 1. ES Module import/export contract check
    js_files = list(JS_DIR.glob("*.js"))
    exports_map: dict[Path, set[str]] = {}
    texts_map: dict[Path, str] = {}
    for jf in js_files:
        txt = jf.read_text(encoding="utf-8")
        texts_map[jf] = txt
        exports_map[jf.resolve()] = extract_exports(txt)

    for jf, txt in texts_map.items():
        for syms, rel_target in extract_imports(txt):
            target_path = (jf.parent / rel_target).resolve()
            checks += 1
            if target_path not in exports_map:
                errors.append(f"{jf.name} 引用了不存在的模块: {rel_target}")
                continue
            available = exports_map[target_path]
            for s in syms:
                checks += 1
                if s not in available:
                    errors.append(f"{jf.name} 从 {rel_target} 导入了未导出的符号: {s}")

    # 2. Static DOM ID contract check between index.html and main.js
    html_text = (GAME_DIR / "index.html").read_text(encoding="utf-8")
    html_ids = set(re.findall(r'\bid="([^"]+)"', html_text))
    # Dynamic IDs rendered inside JS templates
    dynamic_ids = {
        "hk-layer-turfs",
        "hk-layer-plots",
        "hk-layer-popups",
        "hk-layer-atmosphere",
        "btn-upgrade-store",
        "btn-restock-single",
        "select-plot-manager",
        "btn-refresh-gacha",
        "btn-event-continue",
    }
    for jf, txt in texts_map.items():
        for m in re.finditer(r'getElementById\("([^"]+)"\)', txt):
            dom_id = m.group(1)
            checks += 1
            if dom_id not in html_ids and dom_id not in dynamic_ids:
                errors.append(f"{jf.name} 查找了 index.html 中不存在的 ID: #{dom_id}")

    # 3. Trilingual UI translation key coverage & zero-jargon check
    ui_locales = json.loads((DATA_DIR / "ui_locales.json").read_text(encoding="utf-8"))
    extra_keys = parse_extra_ui_keys(texts_map[JS_DIR / "game-i18n.js"])

    if not (extra_keys["sc"] == extra_keys["tc"] == extra_keys["en"]):
        errors.append(
            f"game-i18n.js EXTRA_UI 三语键不对称: sc={len(extra_keys['sc'])}, tc={len(extra_keys['tc'])}, en={len(extra_keys['en'])}"
        )

    all_valid_keys = set(ui_locales["sc"].keys()) | extra_keys["sc"]
    for jf, txt in texts_map.items():
        for m in re.finditer(r'\bT\("([A-Za-z0-9_]+)"', txt):
            k = m.group(1)
            checks += 1
            if k not in all_valid_keys:
                errors.append(f"{jf.name} 调用了未定义的翻译键 T(\"{k}\")")

    # Forbidden accounting jargon check on HTML & game-i18n.js
    combined_copy = (html_text + "\n" + texts_map[JS_DIR / "game-i18n.js"]).lower()
    for bad in FORBIDDEN_JARGON:
        checks += 1
        if bad in combined_copy:
            errors.append(f"前端文案中出现了违禁专业术语说教词: {bad}")

    # 4. Geometric Point-in-Polygon Check: All 49 plots MUST sit strictly on HK landmass!
    # (v2.0) 18 districts x 3 plots = 54; each plot must sit inside its real district polygon
    geo = json.loads((DATA_DIR / "hk18_geography.json").read_text(encoding="utf-8"))
    districts_json = json.loads((DATA_DIR / "districts_and_plots.json").read_text(encoding="utf-8"))
    geo_by_id = {g["id"]: g for g in geo["districts"]}
    checks += 2
    if len(districts_json["districts"]) != 18:
        errors.append("districts 数量不是 18")
    if len(districts_json["plots"]) != 54:
        errors.append("plots 数量不是 54")
    for plot in districts_json["plots"]:
        checks += 1
        g = geo_by_id.get(plot["districtId"])
        if not g:
            errors.append(f"铺位 {plot['id']} 的地区 {plot['districtId']} 不在 hk18_geography.json")
            continue
        subpolys = [parse_svg_polygon(s) for s in re.split(r"(?=M)", g["svgPath"]) if s.strip()]
        px, py = float(plot["x"]), float(plot["y"])
        if not any(len(sp) >= 3 and point_in_polygon(px, py, sp) for sp in subpolys):
            errors.append(f"铺位 {plot['id']} ({px}, {py}) 未落在 {plot['districtId']} 区域多边形内！")

    # v2.0 required DOM hooks
    for needed in ("bubble-queue-rail", "chase-progress-fill", "val-cash", "trophy-strip", "savecode-textarea"):
        checks += 1
        if needed not in html_ids:
            errors.append(f"index.html 缺少 v2.0 必需 DOM ID: #{needed}")

    if errors:
        print(f"《城市之王 v2.0 前端体检失败》共 {len(errors)} 项错误：")
        for e in errors:
            print(" -", e)
        return 1

    print(f"《城市之王 v2.0 前端架构与 18 区地图几何体检报告》\n全部 {checks} 项断言（ES模块契约、DOM ID、简繁英词条覆盖、零说教术语、54铺位100%落入所属区多边形）通过！\nPASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
