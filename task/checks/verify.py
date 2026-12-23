#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""题目自动校验：四部分齐全 → 起静态服务 → 无头 Chromium 跑功能 / 定量 / 视觉 / 令牌。

用法（在 task/ 目录下）：
    python3 checks/verify.py                 # 全量校验，写 checks/report.json 与 checks/verification.txt
    python3 checks/verify.py --write-golden  # 仅重新冻结视觉基线（checks/golden/*.png）
    python3 checks/verify.py --no-visual     # 跳过像素比对（只跑功能/定量/令牌/清单）

依赖：Python 3.9+、playwright（pip install playwright）与本机 Google Chrome（无需下载浏览器）。
"""
import argparse
import hashlib
import json
import os
import platform
import socket
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TASK = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import pricing_ref as pr  # noqa: E402
from pngutil import diff_ratio  # noqa: E402

GOLDEN = os.path.join(HERE, "golden")
REPORT = os.path.join(HERE, "report.json")
VERIFY_TXT = os.path.join(HERE, "verification.txt")
VISUAL_TOLERANCE = 0.002  # 不一致像素占比上限 0.2%

REQUIRED = [
    "README.md", "rubric.md", "SOURCES.md", "LICENSE", "meta.json",
    "inputs/catalog.json", "inputs/pricing_rules.json", "inputs/design-tokens.json",
    "inputs/fixtures.json", "inputs/copy-deck.md", "inputs/make_assets.py",
    "inputs/wireframes/home.svg", "inputs/wireframes/pdp.svg", "inputs/wireframes/checkout.svg",
    "reference/index.html", "reference/styles.css", "reference/js/app.js", "reference/js/pricing.js",
    "reference/serve.py", "reference/README.md", "reference/data/catalog.json", "reference/data/pricing_rules.json",
    "checks/verify.py", "checks/pricing_ref.py", "checks/pngutil.py", "checks/negative.py",
    "checks/golden/home-1280.png", "checks/golden/home-768.png", "checks/golden/home-360.png",
]

VIEWPORTS = [(360, 800), (768, 1024), (1280, 900)]
CART_C2 = {"cart": [{"sku": "MK600-WH-800", "qty": 3}, {"sku": "RD2-GY-02", "qty": 2}],
           "member": "gold", "coupon": "NEW15", "province": "浙江", "method": "standard",
           "address": {"name": "林小满", "phone": "13800138000", "province": "浙江", "city": "杭州",
                       "detail": "西湖区文三路 88 号 3 幢 502 室", "postal": "310012"}}
SCENES = [("home", "#/", {"cart": []}), ("pdp", "#/p/mist-kettle-600", {"cart": []}),
          ("cart", "#/cart", CART_C2), ("checkout", "#/checkout", CART_C2)]


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


class Recorder:
    def __init__(self):
        self.checks = []

    def add(self, group, cid, name, ok, detail=""):
        self.checks.append({"group": group, "id": cid, "name": name, "ok": bool(ok), "detail": str(detail)[:400]})
        if not os.environ.get("VERIFY_QUIET"):
            print(("PASS " if ok else "FAIL ") + cid + " " + name + (" | " + str(detail)[:200] if detail else ""))
        return bool(ok)


def seed_script(state):
    return "try{if(!localStorage.getItem('tw_state_v1'))localStorage.setItem('tw_state_v1', %s);}catch(e){}" % json.dumps(json.dumps(state, ensure_ascii=False))


def new_ctx(browser, w=1280, h=900, state=None):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, locale="zh-CN",
                              reduced_motion="reduce")
    if state is not None:
        ctx.add_init_script(seed_script(state))
    page = ctx.new_page()
    page.set_default_timeout(8000)
    if os.environ.get("VERIFY_DEBUG"):
        page.on("pageerror", lambda e: print("  [pageerror]", e))
        page.on("console", lambda m: print("  [console]", m.type, m.text) if m.type == "error" else None)
    return ctx, page


# ------------------------------------------------------------------ A. 清单 / 树
def check_tree(rec):
    missing = [p for p in REQUIRED if not os.path.exists(os.path.join(TASK, p))]
    rec.add("tree", "A1", "四部分文件齐全（原始需求/输入素材/参考成品/rubric/校验脚本）", not missing, "missing=%s" % missing)
    # 数据副本与输入素材字节一致
    same = True
    detail = []
    for name in ("catalog.json", "pricing_rules.json"):
        a = sha256(os.path.join(TASK, "inputs", name))
        b = sha256(os.path.join(TASK, "reference", "data", name))
        same = same and a == b
        detail.append("%s:%s" % (name, "same" if a == b else "DIFF"))
    rec.add("tree", "A2", "reference/data 与 inputs 数据字节一致（防止两份数据漂移）", same, " ".join(detail))
    # meta.json 清单 sha256
    meta_path = os.path.join(TASK, "meta.json")
    ok = False
    det = "meta.json 缺失"
    if os.path.exists(meta_path):
        meta = json.load(open(meta_path, encoding="utf-8"))
        files = meta.get("files", {})
        bad = []
        for rel, h in files.items():
            fp = os.path.join(TASK, rel)
            if not os.path.exists(fp) or sha256(fp) != h:
                bad.append(rel)
        ok = (not bad) and len(files) >= 15 and meta.get("task_no") == "00018" and meta.get("scene") == "电商店铺"
        det = "files=%d bad=%s task_no=%s scene=%s" % (len(files), bad[:5], meta.get("task_no"), meta.get("scene"))
    rec.add("tree", "A3", "meta.json 题号/场景与全文件 sha256 对得上", ok, det)
    # 参考成品自包含：无外链资源
    ext = []
    ref = os.path.join(TASK, "reference")
    for dp, _, fn in os.walk(ref):
        for f in fn:
            if f.endswith((".html", ".css", ".js")):
                txt = open(os.path.join(dp, f), encoding="utf-8").read()
                for bad in ("http://", "https://", "//cdn", "fonts.googleapis"):
                    if bad in txt:
                        ext.append("%s:%s" % (f, bad))
    rec.add("tree", "A4", "参考成品零外链资源（可离线/静态托管）", not ext, "external=%s" % ext)


# ------------------------------------------------------------------ B. 令牌 / 视觉
def check_tokens(rec, browser, base):
    cols = {}
    for w, h in VIEWPORTS:
        ctx, pg = new_ctx(browser, w, h, {"cart": []})
        pg.goto(base + "/#/")
        pg.wait_for_selector("[data-testid=featured-grid] .product-card")
        cols[w] = len(pg.eval_on_selector("[data-testid=featured-grid]", "el => getComputedStyle(el).gridTemplateColumns.split(' ').filter(Boolean)"))
        if w == 1280:
            cw = pg.eval_on_selector(".container", "el => getComputedStyle(el).maxWidth")
            hh = pg.eval_on_selector("[data-testid=header]", "el => el.querySelector('.header-inner').getBoundingClientRect().height")
            fs = pg.evaluate("getComputedStyle(document.body).fontSize")
            primary = pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--color-primary').trim()")
            btn = pg.eval_on_selector(".btn-primary", "el => [getComputedStyle(el).minHeight, getComputedStyle(el).borderRadius]")
            rec.add("tokens", "D1", "容器最大宽度 1200px", cw == "1200px", cw)
            rec.add("tokens", "D2", "Header 高度 64px", abs(hh - 64) < 0.6, "%.1f" % hh)
            rec.add("tokens", "D3", "正文 16px / 主色 #2F5D50", fs == "16px" and primary.lower() == "#2f5d50", "%s %s" % (fs, primary))
            rec.add("tokens", "D4", "主按钮最小高度 ≥44px", float(btn[0].replace("px", "")) >= 44, btn[0])
        ctx.close()
    rec.add("tokens", "D5", "商品网格列数 1 / 2 / 4（360 / 768 / 1280）", cols.get(360) == 1 and cols.get(768) == 2 and cols.get(1280) == 4, json.dumps(cols))


def check_contrast(rec, browser, base):
    ctx, pg = new_ctx(browser, 1280, 900, {"cart": []})
    pg.goto(base + "/#/p/mist-kettle-600")
    pg.wait_for_selector("[data-testid=add-to-cart]")

    dark = []
    for _ in range(95):
        dark.append({"cart": [], "dark": True})
    # 只用系统配色，无害；下面是真正取色
    def lum(rgb):
        def f(c):
            c = c / 255.0
            return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        r, g, b = rgb
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)

    def parse(css):
        nums = css[css.index("(") + 1:css.index(")")].split(",")
        return tuple(int(float(x)) for x in nums[:3])

    def ratio(a, b):
        la, lb = lum(parse(a)), lum(parse(b))
        hi, lo = max(la, lb), min(la, lb)
        return (hi + 0.05) / (lo + 0.05)

    vals = pg.evaluate("""() => {
      const g = (sel, prop) => getComputedStyle(document.querySelector(sel))[prop];
      return {
        btnFg: g('[data-testid=add-to-cart]', 'color'), btnBg: g('[data-testid=add-to-cart]', 'backgroundColor'),
        bodyFg: g('body', 'color'), bodyBg: g('body', 'backgroundColor'),
        mutedFg: g('.pdp-sub', 'color')
      };
    }""")
    r_btn = ratio(vals["btnFg"], vals["btnBg"])
    r_body = ratio(vals["bodyFg"], vals["bodyBg"])
    rec.add("tokens", "D6", "对比度：主按钮文字 ≥4.5:1、正文 ≥7:1", r_btn >= 4.5 and r_body >= 7.0,
            "btn=%.2f body=%.2f muted=%s" % (r_btn, r_body, vals["mutedFg"]))
    ctx.close()


def shoot_all(browser, base, outdir, golden_mode=False):
    os.makedirs(outdir, exist_ok=True)
    shots = []
    for name, route, state in SCENES:
        for w, h in VIEWPORTS:
            ctx, pg = new_ctx(browser, w, h, state)
            pg.goto(base + "/" + route)
            pg.wait_for_selector("[data-testid=main] > *")
            pg.wait_for_function("Array.from(document.images).every(i => i.complete && i.naturalWidth > 0)")
            pg.wait_for_timeout(250)
            path = os.path.join(outdir, "%s-%d.png" % (name, w))
            pg.screenshot(path=path, full_page=True)
            shots.append({"scene": name, "width": w, "path": path, "height": pg.evaluate("document.documentElement.scrollHeight")})
            ctx.close()
    return shots


def check_visual(rec, browser, base):
    tmp = os.path.join(HERE, "_shots")
    shots = shoot_all(browser, base, tmp)
    for s in shots:
        gold = os.path.join(GOLDEN, "%s-%d.png" % (s["scene"], s["width"]))
        if not os.path.exists(gold):
            rec.add("visual", "V-%s-%d" % (s["scene"], s["width"]), "视觉基线存在", False, "缺少 " + gold)
            continue
        ratio, bad, total, same_size = diff_ratio(gold, s["path"], tolerance=8)
        ok = same_size and ratio <= VISUAL_TOLERANCE
        rec.add("visual", "V-%s-%d" % (s["scene"], s["width"]), "截图与基线一致（%s @ %dpx）" % (s["scene"], s["width"]), ok,
                "diff=%.4f%% (%d/%d px) size_ok=%s tol=%.2f%%" % (ratio * 100, bad, total, same_size, VISUAL_TOLERANCE * 100))
    # 清掉临时截图（基线已在 checks/golden）
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)


# ------------------------------------------------------------------ C. 功能
def check_functional(rec, browser, base):
    cat = pr.load_json("inputs", "catalog.json")
    rules = pr.load_json("inputs", "pricing_rules.json")
    fx = pr.load_json("inputs", "fixtures.json")

    # F1 首页
    ctx, pg = new_ctx(browser, 1280, 900, {"cart": []})
    pg.goto(base + "/#/")
    pg.wait_for_selector("[data-testid=hero-title]")
    cards = pg.eval_on_selector_all("[data-testid=featured-grid] [data-testid=product-card]", "els => els.map(e => e.dataset.slug)")
    cats = pg.locator("[data-testid=category-card]").count()
    h1s = pg.locator("h1").count()
    rec.add("functional", "F1", "首页：主标题/4 张推荐卡/3 个品类入口/单一 h1",
            pg.inner_text("[data-testid=hero-title]") == "慢一点，喝好一点" and len(cards) == 4 and cats == 3 and h1s == 1,
            "cards=%s cats=%d h1=%d" % (cards, cats, h1s))
    rec.add("functional", "F2", "页面语义地标 header/main/footer 齐备",
            pg.locator("header").count() == 1 and pg.locator("main#main").count() == 1 and pg.locator("footer").count() == 1, "")
    # 跳过链接
    pg.keyboard.press("Tab")
    first = pg.evaluate("document.activeElement.className")
    rec.add("functional", "F3", "Skip link 是第一个可聚焦元素", "skip-link" in first, first)
    # 导航 → 标题/焦点
    before = pg.title()
    pg.click("[data-testid=category-card] >> nth=1")  # cups
    pg.wait_for_function("location.hash.startsWith('#/c/')")
    pg.wait_for_selector("[data-testid=product-grid]")
    rec.add("functional", "F4", "路由跳转后标题更新且焦点移到 main",
            pg.title() != before and pg.title().startswith("商品列表") and pg.evaluate("document.activeElement.id") == "main",
            "title=%s focus=%s" % (pg.title(), pg.evaluate("document.activeElement.id")))
    ctx.close()

    # F5 分类：排序 / 计数 / 空态 / 清除筛选
    ctx, pg = new_ctx(browser, 1280, 900, {"cart": []})
    pg.goto(base + "/#/c/beans")
    pg.wait_for_selector("[data-testid=product-grid]")
    order0 = pg.eval_on_selector_all("[data-testid=product-grid] [data-testid=product-card]", "els => els.map(e => e.dataset.slug)")
    cnt = pg.inner_text("[data-testid=result-count]")
    pg.select_option("[data-testid=sort]", "price_desc")
    pg.wait_for_function("location.hash.includes('sort=price_desc')")
    pg.wait_for_selector("[data-testid=product-grid] .product-card")
    order1 = pg.eval_on_selector_all("[data-testid=product-grid] [data-testid=product-card]", "els => els.map(e => e.dataset.slug)")
    pg.select_option("[data-testid=sort]", "price_asc")
    pg.wait_for_function("location.hash.includes('sort=price_asc')")
    pg.wait_for_selector("[data-testid=product-grid] .product-card")
    order2 = pg.eval_on_selector_all("[data-testid=product-grid] [data-testid=product-card]", "els => els.map(e => e.dataset.slug)")
    rec.add("functional", "F5", "分类页：计数文案、价格升降序、筛选写入可分享的 URL",
            cnt == "2 件商品" and order1 == ["yunling-ethiopia", "roast-blend-no1"] and order2 == ["roast-blend-no1", "yunling-ethiopia"],
            "count=%s desc=%s asc=%s" % (cnt, order1, order2))
    pg.goto(base + "/#/c/gear?max=50")
    pg.wait_for_selector("[data-testid=empty-state]")
    cnt0 = pg.inner_text("[data-testid=result-count]")
    pg.click("[data-testid=clear-filters]")
    pg.wait_for_selector("[data-testid=product-grid] .product-card")
    n_after = pg.locator("[data-testid=product-grid] .product-card").count()
    rec.add("functional", "F6", "空态：0 件提示 + 清除筛选恢复", cnt0 == "0 件商品" and n_after == 4 and pg.evaluate("location.hash") == "#/c/gear",
            "cnt0=%s n_after=%d hash=%s" % (cnt0, n_after, pg.evaluate("location.hash")))
    ctx.close()

    # F7 详情：变体联动价格/库存/缺货按钮
    ctx, pg = new_ctx(browser, 1280, 900, {"cart": []})
    pg.goto(base + "/#/p/mist-kettle-600")
    pg.wait_for_selector("[data-testid=pdp-price]")
    p0 = int(pg.get_attribute("[data-testid=pdp-price]", "data-cents"))
    s0 = pg.inner_text("[data-testid=stock-note]")
    pg.click('[data-testid=group-size] .choice[data-value="800ml"]')
    pg.wait_for_selector('[data-testid=group-size] .choice[data-value="800ml"][aria-checked="true"]')
    p1 = int(pg.get_attribute("[data-testid=pdp-price]", "data-cents"))
    pg.click('[data-testid=group-color] .choice[data-value="墨黑"]')
    pg.wait_for_selector('[data-testid=group-color] .choice[data-value="墨黑"][aria-checked="true"]')
    p2 = int(pg.get_attribute("[data-testid=pdp-price]", "data-cents"))
    dis = pg.is_disabled("[data-testid=add-to-cart]")
    s2 = pg.inner_text("[data-testid=stock-note]")
    pg.click('[data-testid=group-color] .choice[data-value="雾白"]')
    pg.wait_for_function("document.querySelector('[data-testid=add-to-cart]').disabled === false")
    p3 = int(pg.get_attribute("[data-testid=pdp-price]", "data-cents"))
    rec.add("functional", "F7", "详情页：换规格/颜色价格联动，缺货规格禁用加购",
            p0 == 26800 and p1 == 29800 and p2 == 29800 and dis and "缺货" in s2 and p3 == 29800 and "现货 6 件" in pg.inner_text("[data-testid=stock-note]"),
            "p0=%d p1=%d p2=%d p3=%d disabled=%s note=%s|%s" % (p0, p1, p2, p3, dis, s0, s2))
    # F8 键盘单选组（roving tabindex + 方向键）
    pg.focus("[data-testid=group-color] .choice[aria-checked=true]")
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(120)
    checked = pg.eval_on_selector("[data-testid=group-color] .choice[aria-checked=true]", "el => el.dataset.value")
    focused = pg.evaluate("document.activeElement.dataset.value")
    t0 = pg.get_attribute("[data-testid=group-color] .choice[aria-checked=true]", "tabindex")
    rec.add("functional", "F8", "颜色单选组：方向键移动选中项并保持焦点（roving tabindex）",
            checked == "墨黑" and focused == "墨黑" and t0 == "0", "checked=%s focused=%s tabindex=%s" % (checked, focused, t0))
    pg.keyboard.press("ArrowLeft")
    pg.wait_for_timeout(120)
    checked2 = pg.eval_on_selector("[data-testid=group-color] .choice[aria-checked=true]", "el => el.dataset.value")
    rec.add("functional", "F9", "颜色单选组：左方向键回到上一项", checked2 == "雾白", checked2)
    ctx.close()

    # F10 数量夹取 + 加购 + 刷新保持 + 抽屉合计
    ctx, pg = new_ctx(browser, 1280, 900, {"cart": []})
    pg.goto(base + "/#/p/mist-kettle-600")
    pg.wait_for_selector("[data-testid=qty-input]")
    pg.click('[data-testid=group-size] .choice[data-value="800ml"]')
    pg.wait_for_function("document.querySelector('[data-testid=pdp-price]').dataset.cents === '29800'")
    for _ in range(9):
        if pg.is_disabled("[data-testid=qty-inc]"):
            break
        pg.click("[data-testid=qty-inc]")
    v = pg.input_value("[data-testid=qty-input]")
    inc_dis = pg.is_disabled("[data-testid=qty-inc]")
    rec.add("functional", "F10", "数量步进器上限 = min(10, 库存)=6", v == "6" and inc_dis, "value=%s inc_disabled=%s" % (v, inc_dis))
    pg.fill("[data-testid=qty-input]", "2")
    pg.keyboard.press("Tab")
    pg.wait_for_timeout(150)
    pg.click("[data-testid=add-to-cart]")
    pg.wait_for_function("document.querySelector('[data-testid=cart-count]').textContent.trim() === '2'")
    pg.reload()
    pg.wait_for_selector("[data-testid=cart-count]")
    after_reload = pg.inner_text("[data-testid=cart-count]").strip()
    exp = pr.price_cart(cat, rules, [{"sku": "MK600-WH-800", "qty": 2}], "regular", "", "浙江", "standard")
    pg.click("[data-testid=mini-cart-open]")
    pg.wait_for_selector("[data-testid=mini-cart]")
    dt = int(pg.get_attribute("[data-testid=drawer-total]", "data-cents"))
    rec.add("functional", "F11", "加购计数、刷新后保持（localStorage）、抽屉合计=契约现算值",
            after_reload == "2" and dt == exp["total"], "badge=%s drawer_total=%d expected=%d" % (after_reload, dt, exp["total"]))
    # F12 抽屉焦点陷阱 + Esc 归还焦点
    pg.wait_for_function("document.activeElement.dataset.testid === 'mini-cart-close'")
    inside = True
    for _ in range(6):
        pg.keyboard.press("Tab")
        inside = inside and pg.evaluate("!!document.activeElement.closest('[data-testid=mini-cart]')")
    pg.keyboard.press("Escape")
    pg.wait_for_function("!document.querySelector('[data-testid=mini-cart]')")
    back = pg.evaluate("document.activeElement.dataset.testid")
    rec.add("functional", "F12", "迷你购物车：Tab 焦点锁在对话框内，Esc 关闭并归还焦点",
            inside and back == "mini-cart-open", "inside=%s focus=%s" % (inside, back))
    ctx.close()

    # F13 购物车：数量与移除 + 空态
    case8 = [c for c in fx["cart_cases"] if c["id"] == "C8"][0]
    st = {"cart": case8["lines"], "member": case8["member"], "coupon": case8["coupon"], "province": case8["province"], "method": case8["method"]}
    ctx, pg = new_ctx(browser, 1280, 900, st)
    pg.goto(base + "/#/cart")
    pg.wait_for_selector("[data-testid=sum-total]")
    nl = pg.locator("[data-testid=cart-line]").count()
    lines2 = [dict(x) for x in case8["lines"]]
    for ln in lines2:
        if ln["sku"] == "EM380-WH":
            ln["qty"] += 2
    exp2 = pr.price_cart(cat, rules, lines2, case8["member"], case8["coupon"], case8["province"], case8["method"])
    pg.click('[data-testid=line-inc][data-sku="EM380-WH"]')
    pg.wait_for_timeout(200)
    pg.click('[data-testid=line-inc][data-sku="EM380-WH"]')
    pg.wait_for_timeout(200)
    t2 = int(pg.get_attribute("[data-testid=sum-total]", "data-cents"))
    pg.click('[data-testid=line-remove][data-sku="MK600-WH-600"]')
    pg.wait_for_timeout(200)
    nl2 = pg.locator("[data-testid=cart-line]").count()
    rec.add("functional", "F13", "购物车：行数量增减与移除后金额随契约重算",
            nl == 4 and t2 == exp2["total"] and nl2 == 3, "lines=%d/%d total_after_inc=%d expected=%d" % (nl, nl2, t2, exp2["total"]))
    for sku in ("CC220-BL-1", "YL500", "EM380-WH"):
        pg.click('[data-testid=line-remove][data-sku="%s"]' % sku)
        pg.wait_for_timeout(150)
    pg.wait_for_selector("[data-testid=cart-empty]")
    rec.add("functional", "F14", "清空购物车后显示空态", pg.locator("[data-testid=cart-empty]").count() == 1, "")
    ctx.close()

    # F15 优惠券提示（未达门槛 / 不存在 / 大小写与空格容错 / FREESHIP 与加急）
    ctx, pg = new_ctx(browser, 1280, 900, {"cart": [{"sku": "RB200", "qty": 1}], "member": "regular", "coupon": "NEW15", "province": "浙江", "method": "standard"})
    pg.goto(base + "/#/cart")
    pg.wait_for_selector("[data-testid=coupon-message]")
    m1 = pg.inner_text("[data-testid=coupon-message]")
    c1 = int(pg.get_attribute("[data-testid=sum-coupon]", "data-cents"))
    pg.fill("[data-testid=coupon-input]", "badcode")
    pg.click("[data-testid=coupon-apply]")
    pg.wait_for_timeout(250)
    m2 = pg.inner_text("[data-testid=coupon-message]")
    pg.fill("[data-testid=coupon-input]", "  new15 ")
    pg.click("[data-testid=coupon-apply]")
    pg.wait_for_timeout(250)
    c3 = int(pg.get_attribute("[data-testid=sum-coupon]", "data-cents"))
    rec.add("functional", "F15", "优惠券：未达门槛/不存在各有提示；大小写与空格容错；未达门槛时优惠为 0",
            "未达该券的使用门槛" in m1 and c1 == 0 and "不存在" in m2 and c3 == 0, "m1=%s m2=%s c=%d/%d" % (m1, m2, c1, c3))
    ctx.close()

    ctx, pg = new_ctx(browser, 1280, 900, {"cart": [{"sku": "YL500", "qty": 2}, {"sku": "CC220-CL-2", "qty": 1}], "member": "regular", "coupon": "FREESHIP", "province": "新疆", "method": "express"})
    pg.goto(base + "/#/cart")
    pg.wait_for_selector("[data-testid=coupon-message]")
    m4 = pg.inner_text("[data-testid=coupon-message]")
    off4 = int(pg.get_attribute("[data-testid=sum-coupon]", "data-cents"))
    free4 = int(pg.get_attribute("[data-testid=sum-shipping]", "data-cents"))
    exp4 = pr.price_cart(cat, rules, [{"sku": "YL500", "qty": 2}, {"sku": "CC220-CL-2", "qty": 1}], "regular", "FREESHIP", "新疆", "express")
    rec.add("functional", "F16", "FREESHIP 在加急配送下不生效并给出专用提示，运费=加急+偏远",
            "仅用于标准配送" in m4 and off4 == 0 and free4 == exp4["shipping"] and free4 == 4500, "msg=%s off=%d ship=%d" % (m4, off4, free4))
    ctx.close()

    # F17 结算校验（从空表单开始）
    empty_form = {"cart": CART_C2["cart"], "member": CART_C2["member"], "coupon": CART_C2["coupon"], "province": "", "method": CART_C2["method"]}
    ctx, pg = new_ctx(browser, 1280, 900, empty_form)
    pg.goto(base + "/#/checkout")
    pg.wait_for_selector("[data-testid=submit-order]")
    pg.fill("#f-name", "")
    pg.click("[data-testid=submit-order]")
    pg.wait_for_selector("[data-testid=error-summary]")
    n_err = pg.locator("[data-testid=error-summary] li").count()
    inv = pg.get_attribute("#f-phone", "aria-invalid")
    focused = pg.evaluate("document.activeElement.id || document.activeElement.dataset.testid")
    rec.add("functional", "F17", "结算：空表单提交 → 错误摘要列出 5 项、手机号 aria-invalid=true、焦点落到首个出错字段",
            n_err == 5 and inv == "true" and focused == "f-name", "errors=%d invalid=%s focus=%s" % (n_err, inv, focused))
    f18_focus = ""
    if pg.locator("[data-testid=error-summary] a[data-field=f-phone]").count() > 0:
        pg.click("[data-testid=error-summary] a[data-field=f-phone]")
        pg.wait_for_timeout(100)
        f18_focus = pg.evaluate("document.activeElement.id")
    rec.add("functional", "F18", "错误摘要里的链接把焦点送到对应字段",
            f18_focus == "f-phone", f18_focus or "摘要里没有手机号错误链接")
    pg.fill("#f-name", "林小满")
    pg.fill("#f-phone", "12345")
    pg.fill("#f-city", "杭州")
    pg.fill("#f-detail", "西湖区文三路 88 号 3 幢 502 室")
    pg.fill("#f-postal", "3100")
    pg.select_option("#f-province", "浙江")
    pg.click("[data-testid=submit-order]")
    pg.wait_for_selector("[data-testid=error-summary]")
    errs = pg.eval_on_selector_all("[data-testid=error-summary] li", "els => els.map(e => e.textContent)")
    rec.add("functional", "F19", "格式校验：手机号/邮编格式错误被拦下（2 项）",
            len(errs) == 2 and any("手机号" in e for e in errs) and any("邮编" in e for e in errs), str(errs))
    pg.fill("#f-phone", "13800138000")
    pg.fill("#f-postal", "310012")
    pg.click("[data-testid=submit-order]")
    pg.wait_for_function("location.hash.startsWith('#/order/')")
    pg.wait_for_selector("[data-testid=order-total]")
    exp = pr.price_cart(cat, rules, CART_C2["cart"], "gold", "NEW15", "浙江", "standard")
    ot = int(pg.get_attribute("[data-testid=order-total]", "data-cents"))
    oid = pg.inner_text("[data-testid=order-id]")
    badge = pg.inner_text("[data-testid=cart-count]").strip()
    rec.add("functional", "F20", "通过校验后下单：订单页金额=契约现算值、购物车清空、订单号可回读",
            ot == exp["total"] and oid.startswith("TW-") and badge == "0", "total=%d expected=%d id=%s badge=%s" % (ot, exp["total"], oid, badge))
    pg.reload()
    pg.wait_for_selector("[data-testid=order-total]")
    rec.add("functional", "F21", "订单页刷新后仍在（深链可回读）", pg.inner_text("[data-testid=order-id]") == oid, oid)
    ctx.close()

    # F22 深链 / 404 / 移动端导航
    ctx, pg = new_ctx(browser, 360, 800, {"cart": []})
    pg.goto(base + "/#/p/ridge-dripper-v2")
    pg.wait_for_selector("[data-testid=pdp-title]")
    t_ok = pg.inner_text("[data-testid=pdp-title]")
    pg.goto(base + "/#/nope")
    pg.wait_for_selector("[data-testid=not-found]")
    nf = pg.locator("[data-testid=not-found]").count()
    pg.goto(base + "/#/")
    pg.wait_for_selector("[data-testid=nav-toggle]")
    vis = pg.is_visible("[data-testid=nav-toggle]")
    pg.click("[data-testid=nav-toggle]")
    opened = pg.get_attribute("[data-testid=nav-toggle]", "aria-expanded")
    nav_open = pg.is_visible("#primary-nav")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(150)
    closed = pg.get_attribute("[data-testid=nav-toggle]", "aria-expanded") == "false" and not pg.is_visible("#primary-nav")
    rec.add("functional", "F22", "深链直达详情、未知路由 404、窄屏汉堡菜单开合（Esc 关闭）",
            t_ok == "山脊滤杯 V2" and nf == 1 and vis and opened == "true" and nav_open and closed,
            "title=%s 404=%d toggle=%s opened=%s closed=%s" % (t_ok, nf, vis, opened, closed))
    ctx.close()

    # F23 图像 alt / 表单标签
    ctx, pg = new_ctx(browser, 1280, 900, {"cart": [{"sku": "YL200", "qty": 1}]})
    pg.goto(base + "/#/")
    pg.wait_for_selector("[data-testid=product-card]")
    noalt = pg.eval_on_selector_all("img", "els => els.filter(i => !i.hasAttribute('alt')).length")
    pg.goto(base + "/#/checkout")
    pg.wait_for_selector("[data-testid=checkout-form]")
    unlabeled = pg.evaluate("""() => Array.from(document.querySelectorAll('input, select')).filter(el => {
        if (el.type === 'radio' || el.type === 'checkbox') return !el.closest('label') && !el.getAttribute('aria-label');
        return !(el.id && document.querySelector('label[for="' + el.id + '"]')) && !el.getAttribute('aria-label');
      }).length""")
    rec.add("functional", "F23", "所有 img 有 alt；所有表单控件有 label 关联", noalt == 0 and unlabeled == 0,
            "img_without_alt=%s unlabeled=%s" % (noalt, unlabeled))
    ctx.close()


def check_quant(rec, browser, base):
    cat = pr.load_json("inputs", "catalog.json")
    rules = pr.load_json("inputs", "pricing_rules.json")
    fx = pr.load_json("inputs", "fixtures.json")
    keys = ["subtotal", "tier", "campaign", "coupon", "member", "shipping", "tax", "total"]
    ctx, pg = new_ctx(browser, 1280, 900, {})
    for case in fx["cart_cases"]:
        exp = pr.price_cart(cat, rules, case["lines"], case["member"], case["coupon"], case["province"], case["method"])
        want = {"subtotal": exp["subtotal"], "tier": exp["tier_off"], "campaign": exp["campaign_off"], "coupon": exp["coupon_off"],
                "member": exp["member_off"], "shipping": exp["shipping"], "tax": exp["tax_total"], "total": exp["total"]}
        st = {"cart": case["lines"], "member": case["member"], "coupon": case["coupon"], "province": case["province"], "method": case["method"]}
        pg.goto(base + "/#/cart")
        pg.evaluate("s => localStorage.setItem('tw_state_v1', JSON.stringify(s))", st)
        pg.reload()
        pg.wait_for_selector("[data-testid=sum-total]")
        got = {k: int(pg.get_attribute("[data-testid=sum-%s]" % k, "data-cents")) for k in keys}
        diffs = ["%s got=%s want=%s" % (k, got[k], want[k]) for k in keys if got[k] != want[k]]
        rec.add("quant", "Q-" + case["id"], "%s：%s" % (case["id"], case["title"]), got == want,
                ("全部一致 total=%d" % want["total"]) if not diffs else "; ".join(diffs))
    ctx.close()


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-golden", action="store_true")
    ap.add_argument("--no-visual", action="store_true")
    ap.add_argument("--groups", default="", help="逗号分隔：tree,tokens,functional,quant,visual（默认全部）")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    from playwright.sync_api import sync_playwright
    port = free_port()
    base = "http://127.0.0.1:%d" % port
    srv = subprocess.Popen([sys.executable, os.path.join(TASK, "reference", "serve.py"), str(port)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.0)
    started = time.time()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            version = browser.version
            if args.write_golden:
                shots = shoot_all(browser, base, GOLDEN)
                print("golden written: %d png in %s" % (len(shots), GOLDEN))
                browser.close()
                return 0
            rec = Recorder()
            groups = set(x for x in args.groups.split(",") if x) or {"tree", "tokens", "functional", "quant", "visual"}
            if args.no_visual:
                groups.discard("visual")
            steps = []
            if "tree" in groups:
                steps.append(("tree", lambda: check_tree(rec)))
            if "tokens" in groups:
                steps.append(("tokens", lambda: check_tokens(rec, browser, base)))
                steps.append(("tokens", lambda: check_contrast(rec, browser, base)))
            if "functional" in groups:
                steps.append(("functional", lambda: check_functional(rec, browser, base)))
            if "quant" in groups:
                steps.append(("quant", lambda: check_quant(rec, browser, base)))
            if "visual" in groups:
                steps.append(("visual", lambda: check_visual(rec, browser, base)))
            for gname, fn in steps:
                try:
                    fn()
                except Exception as ex:  # 候选实现偏离契约时，记一条失败并把已有结果写进报告
                    rec.add(gname, "X-ERR", "校验在 %s 组中断（实现未满足契约，后续用例跳过）" % gname, False, repr(ex)[:300])
                    break
            browser.close()
    finally:
        srv.terminate()

    by = {}
    for c in rec.checks:
        by.setdefault(c["group"], {"pass": 0, "fail": 0})
        by[c["group"]]["pass" if c["ok"] else "fail"] += 1
    total = len(rec.checks)
    passed = sum(1 for c in rec.checks if c["ok"])
    report = {"task_no": "00018", "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "passed": passed, "total": total,
              "by_group": by, "visual_tolerance": VISUAL_TOLERANCE, "checks": rec.checks}
    with open(REPORT, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    lines = [
        "task #00018 自动校验记录 (verification.txt)",
        "时间: " + time.strftime("%Y-%m-%d %H:%M:%S %z"),
        "环境: macOS %s / Python %s / Google Chrome %s (headless via playwright)" % (platform.mac_ver()[0], platform.python_version(), version),
        "命令: cd task && python3 checks/verify.py",
        "耗时: %.1fs" % (time.time() - started),
        "",
        "分组合计:",
    ]
    for g, v in by.items():
        lines.append("  %-11s pass=%d fail=%d" % (g, v["pass"], v["fail"]))
    lines.append("")
    lines.append("逐项结果:")
    for c in rec.checks:
        lines.append("[%s] %-10s %s" % ("PASS" if c["ok"] else "FAIL", c["id"], c["name"]))
        if c["detail"]:
            lines.append("            " + c["detail"])
    lines.append("")
    lines.append("结论: %d/%d 通过%s" % (passed, total, "" if passed == total else "（有未通过项，见上）"))
    with open(VERIFY_TXT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n== %d/%d passed; report=%s ==" % (passed, total, REPORT))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
