# -*- coding: utf-8 -*-
"""价格契约的独立 Python 实现（不引用参考成品的 JS）。

用途：verify.py 用它按 inputs/pricing_rules.json 现算每题期望值，再与页面 DOM 上的
data-cents 读数比对；两套实现在同一契约下互相校验。
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_json(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return json.load(f)


def rhu(x, pct):
    """round_half_up(x * pct / 100)，整数分为单位。"""
    return (x * pct + 50) // 100


def index_catalog(catalog):
    by_sku = {}
    by_slug = {}
    for p in catalog["products"]:
        by_slug[p["slug"]] = p
        for v in p["variants"]:
            by_sku[v["sku"]] = (p, v, p["base_price_cents"] + v["price_delta_cents"])
    return by_sku, by_slug


def tier_pct(rules, product, qty):
    if not product.get("tiered"):
        return 0
    pct = 0
    for k, v in rules["tiers"]["min_qty_to_pct"].items():
        if qty >= int(k):
            pct = max(pct, v)
    return pct


def price_cart(catalog, rules, lines, member="regular", coupon="", province="", method="standard"):
    by_sku, _ = index_catalog(catalog)
    mt = next((m for m in rules["member_tiers"] if m["code"] == member), rules["member_tiers"][0])

    rows = []
    errors = []
    for ln in lines:
        p, v, unit = by_sku[ln["sku"]]
        maxq = min(rules["limits"]["max_qty_per_line"], v["stock"])
        qty = int(ln["qty"])
        if qty < 1 or qty > maxq:
            errors.append("qty out of range: %s" % ln["sku"])
            continue
        base = unit * qty
        pct = tier_pct(rules, p, qty)
        off = rhu(base, pct)
        rows.append(dict(sku=ln["sku"], product=p, variant=v, unit=unit, qty=qty, base=base,
                         tier_pct=pct, tier_off=off, after=base - off, cat=p["category"]))

    subtotal = sum(r["base"] for r in rows)
    tier_off = sum(r["tier_off"] for r in rows)
    after_tier = subtotal - tier_off

    campaigns = []
    for cat in catalog["categories"]:
        rule = rules["campaigns"].get(cat["slug"])
        if not rule:
            continue
        cat_sum = sum(r["after"] for r in rows if r["cat"] == cat["slug"])
        applied = cat_sum > 0 and cat_sum >= rule["threshold_cents"]
        campaigns.append(dict(category=cat["slug"], cat_sum=cat_sum, applied=applied,
                              off=rule["off_cents"] if applied else 0, label=rule["label"]))
    camp_off = sum(c["off"] for c in campaigns)
    after_campaign = after_tier - camp_off

    code = "".join((coupon or "").split()).upper()
    cps = {c["code"]: c for c in rules["coupons"]}
    coup = dict(code=code, status="none", off=0, free_shipping=False, message="")
    if code:
        c = cps.get(code)
        if not c:
            coup.update(status="unknown", message=rules["error_messages"]["coupon_unknown"])
        elif c["type"] == "free_standard_shipping" and method == "express":
            coup.update(status="not_stackable", message=rules["error_messages"]["coupon_not_stackable"])
        elif after_campaign < c["min_spend_cents"]:
            coup.update(status="min_spend", message=rules["error_messages"]["coupon_min_spend"])
        else:
            coup["status"] = "applied"
            if c["type"] == "percent":
                coup["off"] = min(c["cap_cents"], rhu(after_campaign, c["pct"]))
            elif c["type"] == "fixed":
                coup["off"] = min(c["off_cents"], after_campaign)
            elif c["type"] == "free_standard_shipping":
                coup["free_shipping"] = True
    after_coupon = after_campaign - coup["off"]
    member_off = rhu(after_coupon, mt["pct"])
    merch = after_coupon - member_off

    # 订单级优惠（券 + 会员）按行占比分摊，最大余数法，余数相同给 sku 字典序小的
    order_disc = after_campaign - merch
    s = sum(r["after"] for r in rows)
    alloc = []
    for r in rows:
        num = order_disc * r["after"]
        alloc.append([num // s, num % s])
    residual = order_disc - sum(a[0] for a in alloc)
    for i in sorted(range(len(rows)), key=lambda i: (-alloc[i][1], rows[i]["sku"])):
        if residual <= 0:
            break
        alloc[i][0] += 1
        residual -= 1

    tax_total = 0
    for r, a in zip(rows, alloc):
        rate = rules["tax"]["rates_pct"].get(r["cat"], 0)
        disc = r["after"] - a[0]
        r["alloc"] = a[0]
        r["discounted"] = disc
        r["tax"] = rhu(disc, rate)
        tax_total += r["tax"]

    ship = rules["shipping"]
    remote = province in ship["remote_provinces"]
    if method == "express":
        ship_base = ship["express_cents"]
    else:
        free = coup["free_shipping"] or merch >= ship["free_standard_threshold_cents"]
        ship_base = 0 if free else ship["standard_cents"]
    sur = 0
    if remote:
        sur = ship["remote_surcharge_express_cents"] if method == "express" else ship["remote_surcharge_standard_cents"]
    shipping = ship_base + sur
    total = merch + shipping + tax_total

    return dict(lines=rows, subtotal=subtotal, tier_off=tier_off, after_tier=after_tier,
                campaigns=campaigns, campaign_off=camp_off, after_campaign=after_campaign,
                coupon=coup, coupon_off=coup["off"], after_coupon=after_coupon,
                member_pct=mt["pct"], member_off=member_off, merch=merch, order_disc=order_disc,
                shipping=shipping, shipping_base=ship_base, surcharge=sur, remote=remote,
                tax_total=tax_total, total=total, errors=errors)


if __name__ == "__main__":
    c = load_json("inputs", "catalog.json")
    ru = load_json("inputs", "pricing_rules.json")
    fx = load_json("inputs", "fixtures.json")
    for case in fx["cart_cases"]:
        r = price_cart(c, ru, case["lines"], case["member"], case["coupon"], case["province"], case["method"])
        print(case["id"], case["title"])
        print("   subtotal=%d tier=%d campaign=%d coupon=%d member=%d ship=%d tax=%d total=%d coupon_status=%s" % (
            r["subtotal"], r["tier_off"], r["campaign_off"], r["coupon_off"], r["member_off"],
            r["shipping"], r["tax_total"], r["total"], r["coupon"]["status"]))
