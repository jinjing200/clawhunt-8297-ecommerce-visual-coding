#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""题目输入素材生成器（合成数据，全部原创）。

运行： python3 inputs/make_assets.py
输出（相对 task/）：
  inputs/catalog.json          合成商品目录（8 商品 / 25 SKU / 库存）
  inputs/pricing_rules.json    价格引擎契约（阶梯价、品类满减、券、运费、税费、舍入）
  inputs/design-tokens.json    设计令牌（色/字号/间距/断点/布局）
  inputs/fixtures.json         合成收货地址与结算夹具
  inputs/copy-deck.md          文案表
  inputs/wireframes/*.svg      首页 / 商品详情 / 结算 三张线框参考图（矢量源）
  reference/data/*.json        上述数据在参考成品里的副本（字节一致）
  reference/assets/img/*.svg   参考成品用的商品插图（脚本生成）
"""
import hashlib
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CATEGORIES = [
    {"slug": "gear", "name": "手冲器具", "tagline": "壶、滤杯、磨与分享壶"},
    {"slug": "cups", "name": "杯具", "tagline": "每天握在手里的那一只"},
    {"slug": "beans", "name": "咖啡豆", "tagline": "小批烘焙，按周上新"},
]


def v(sku, color, hex_, size, delta, stock):
    return {"sku": sku, "color": color, "color_hex": hex_, "size": size,
            "price_delta_cents": delta, "stock": stock}


PRODUCTS = [
    {
        "id": "p01", "slug": "mist-kettle-600", "name": "山雾细口手冲壶", "category": "gear",
        "base_price_cents": 26800, "tiered": True, "featured": True, "badge": "店长推荐",
        "subtitle": "600 / 800ml · 细口稳流 · 哑光釉面",
        "description": "细口壶嘴做了 6mm 收口，低水位也好控流；壶身哑光釉面，握柄留了两指宽的隔热空隙。600ml 适合一人份，800ml 适合一次冲两杯。",
        "specs": [["材质", "304 不锈钢内胆 + 哑光釉面外层"], ["壶嘴口径", "6 mm"], ["适用热源", "电磁炉 / 电陶炉（不含明火直烧）"], ["净重", "600ml 约 480g / 800ml 约 560g"]],
        "variants": [
            v("MK600-WH-600", "雾白", "#E8E4DA", "600ml", 0, 14),
            v("MK600-WH-800", "雾白", "#E8E4DA", "800ml", 3000, 6),
            v("MK600-BK-600", "墨黑", "#232323", "600ml", 0, 9),
            v("MK600-BK-800", "墨黑", "#232323", "800ml", 3000, 0),
        ],
    },
    {
        "id": "p02", "slug": "ridge-dripper-v2", "name": "山脊滤杯 V2", "category": "gear",
        "base_price_cents": 9800, "tiered": True, "featured": True, "badge": None,
        "subtitle": "01 / 02 号 · 螺旋导流筋 · 陶瓷",
        "description": "内壁 12 条螺旋导流筋，排气更顺；底部单孔加大，流速比 V1 快约 15%。01 号适合 1–2 杯，02 号适合 2–4 杯。",
        "specs": [["材质", "高温瓷"], ["导流筋", "12 条螺旋"], ["适用滤纸", "01 号 / 02 号锥形滤纸"], ["洗碗机", "可"]],
        "variants": [
            v("RD2-WH-01", "陶瓷白", "#F4F1EC", "01 号", 0, 20),
            v("RD2-WH-02", "陶瓷白", "#F4F1EC", "02 号", 1000, 20),
            v("RD2-GY-01", "炭灰", "#5B5F63", "01 号", 0, 11),
            v("RD2-GY-02", "炭灰", "#5B5F63", "02 号", 1000, 7),
        ],
    },
    {
        "id": "p03", "slug": "nightfall-grinder", "name": "夜航手摇磨豆机", "category": "gear",
        "base_price_cents": 42800, "tiered": False, "featured": True, "badge": "新品",
        "subtitle": "38mm 六芯大刀盘 · 外置调节 60 档",
        "description": "菱形刀盘 38mm，外置调节环 60 档，手冲从 18 档到 36 档都能覆盖。双轴承定中，摇起来不晃。",
        "specs": [["刀盘", "38mm 六芯合金刀盘"], ["调节", "外置 60 档，每档约 33µm"], ["轴承", "双滚珠定中"], ["净重", "约 520g"]],
        "variants": [
            v("NG-BK-STD", "曜黑", "#1E1E20", "标准", 0, 8),
            v("NG-SV-STD", "砂银", "#B9BDC2", "标准", 0, 5),
            v("NG-MOSS-STD", "苔绿", "#4F6B57", "标准", 0, 2),
        ],
    },
    {
        "id": "p04", "slug": "decanter-600", "name": "澄光分享壶", "category": "gear",
        "base_price_cents": 15800, "tiered": False, "featured": False, "badge": None,
        "subtitle": "600ml · 高硼硅玻璃 · 刻度线",
        "description": "高硼硅玻璃，耐冷热冲击；壶身单侧刻度 200/400/600ml，可直接上桌。",
        "specs": [["材质", "高硼硅玻璃"], ["容量", "600 ml"], ["耐温", "-20℃ 至 150℃"], ["洗碗机", "可"]],
        "variants": [
            v("DC600-CL", "透明", "#DDEAF0", "标准", 0, 16),
            v("DC600-SM", "烟灰", "#6E7A80", "标准", 0, 6),
        ],
    },
    {
        "id": "p05", "slug": "cloud-cup-220", "name": "云朵杯 220ml", "category": "cups",
        "base_price_cents": 6800, "tiered": True, "featured": False, "badge": None,
        "subtitle": "220ml · 单只 / 两只装 · 三色",
        "description": "杯口外翻，杯壁 2.5mm，拿铁和手冲都装得下。陶土色为限定釉，每只会有细微窑变。",
        "specs": [["容量", "220 ml"], ["材质", "炻器"], ["杯口直径", "82 mm"], ["洗碗机", "可，建议手洗"]],
        "variants": [
            v("CC220-WH-1", "雪白", "#F4F1EC", "单只", 0, 30),
            v("CC220-WH-2", "雪白", "#F4F1EC", "两只装", 5800, 12),
            v("CC220-BL-1", "雾蓝", "#A9BFD2", "单只", 0, 18),
            v("CC220-BL-2", "雾蓝", "#A9BFD2", "两只装", 5800, 6),
            v("CC220-CL-1", "陶土", "#B5714E", "单只", 800, 9),
            v("CC220-CL-2", "陶土", "#B5714E", "两只装", 6600, 4),
        ],
    },
    {
        "id": "p06", "slug": "ember-mug-380", "name": "炉火马克杯 380ml", "category": "cups",
        "base_price_cents": 8800, "tiered": False, "featured": False, "badge": None,
        "subtitle": "380ml · 加厚杯壁 · 双色",
        "description": "加厚 4mm 杯壁，保温更久；杯底一整圈防滑釉。",
        "specs": [["容量", "380 ml"], ["杯壁", "4 mm"], ["材质", "炻器"], ["微波炉", "可"]],
        "variants": [
            v("EM380-BK", "炭黑", "#2B2B2B", "标准", 0, 13),
            v("EM380-WH", "奶白", "#F1E9DA", "标准", 0, 10),
        ],
    },
    {
        "id": "p07", "slug": "yunling-ethiopia", "name": "云岭·耶加雪菲 浅烘", "category": "beans",
        "base_price_cents": 9200, "tiered": True, "featured": True, "badge": "当周烘焙",
        "subtitle": "200g / 500g · 水洗 · 浅烘",
        "description": "合成风味描述：白花、青柠皮、红茶尾韵。周一、周四小批烘焙，下单后 48 小时内发货。",
        "specs": [["产区", "云岭 高海拔地块（合成）"], ["处理法", "水洗"], ["烘焙度", "浅烘"], ["建议赏味期", "烘焙后 7–30 天"]],
        "variants": [
            v("YL200", "标准", "#7A8B5A", "200g", 0, 40),
            v("YL500", "标准", "#7A8B5A", "500g", 12800, 18),
        ],
    },
    {
        "id": "p08", "slug": "roast-blend-no1", "name": "晨汐拼配 No.1", "category": "beans",
        "base_price_cents": 7800, "tiered": True, "featured": False, "badge": None,
        "subtitle": "200g / 500g · 中烘 · 坚果可可",
        "description": "合成风味描述：烤榛子、黑可可、焦糖收尾。适合手冲，也扛得住拿铁。",
        "specs": [["拼配", "南美 60% + 非洲 40%（合成）"], ["烘焙度", "中烘"], ["建议用途", "手冲 / 意式 / 冷萃"], ["建议赏味期", "烘焙后 7–45 天"]],
        "variants": [
            v("RB200", "标准", "#8A5A3B", "200g", 0, 50),
            v("RB500", "标准", "#8A5A3B", "500g", 10200, 22),
        ],
    },
]

PRICING_RULES = {
    "version": "pricing-v2.1",
    "currency": "CNY",
    "order": ["line_base", "tier_discount", "category_campaign", "coupon", "member_discount",
              "shipping", "tax", "total"],
    "rounding": "全部金额用整数「分」计算；每个百分比折扣按 half-up 舍入到分：round_half_up(x * pct / 100) = (x * pct + 50) // 100。汇总不再二次舍入。",
    "tiers": {"min_qty_to_pct": {"2": 5, "3": 10}, "note": "按同一 SKU 的行数量取档；只对 product.tiered=true 的商品生效；line_promo = round_half_up(line_base * pct / 100)。"},
    "campaigns": {
        "gear": {"threshold_cents": 30000, "off_cents": 3000, "label": "手冲器具满 ¥300 减 ¥30"},
        "beans": {"threshold_cents": 15000, "off_cents": 1500, "label": "咖啡豆满 ¥150 减 ¥15"},
        "cups": {"threshold_cents": 20000, "off_cents": 2000, "label": "杯具满 ¥200 减 ¥20"}
    },
    "campaign_note": "按类目内「阶梯价后金额」合计判断门槛；每个类目每单最多减一次；不同类目分别判断、分别叠加。",
    "coupons": [
        {"code": "NEW15", "type": "percent", "pct": 15, "cap_cents": 4000, "min_spend_cents": 19900,
         "label": "新客 85 折（满 ¥199 可用，最高减 ¥40）"},
        {"code": "SPOON20", "type": "fixed", "off_cents": 2000, "min_spend_cents": 12000,
         "label": "满 ¥120 减 ¥20"},
        {"code": "FREESHIP", "type": "free_standard_shipping", "min_spend_cents": 0,
         "label": "标准配送免运费（不与加急同用）"}
    ],
    "coupon_note": "门槛 min_spend 按「品类满减后金额」（= Σ阶梯价后金额 − Σ品类满减）判断；percent 券 off = min(cap, round_half_up(base * pct / 100))；fixed 券 off = min(off, base)；只收一个券码，大写去空格后匹配；不存在 / 未达门槛 / 已免运费仍输入百分券等情形要给出不同提示。",
    "member_tiers": [
        {"code": "regular", "label": "普通会员", "pct": 0},
        {"code": "silver", "label": "银卡会员", "pct": 2},
        {"code": "gold", "label": "金卡会员", "pct": 4}
    ],
    "member_note": "member_off = round_half_up((品类满减后金额 − 券优惠) * pct / 100)。",
    "shipping": {
        "standard_cents": 800, "express_cents": 2000, "free_standard_threshold_cents": 19900,
        "remote_provinces": ["新疆", "西藏", "青海", "宁夏", "内蒙古", "甘肃", "海南"],
        "remote_surcharge_standard_cents": 1200, "remote_surcharge_express_cents": 2500
    },
    "shipping_note": "标准配送：会员折扣后商品金额 ≥ ¥199 则基础运费 0，否则 800；券码 FREESHIP 时标准配送基础运费直接为 0。加急 2000，不参与满额免邮，也不被 FREESHIP 免除，只按加急价收。偏远省份加收：标准 +1200 / 加急 +2500。",
    "tax": {
        "rates_pct": {"gear": 13, "beans": 9, "cups": 13},
        "note": "先把「订单级优惠总额」= 品类满减后金额 − 会员折扣后商品金额，按各行「阶梯价后金额」占比分摊到行（最大余数法，分到「分」，余分依次给余数最大的行，余数相同给 sku 字典序小的行）；再按类目税率对每行折后金额算 round_half_up(行折后金额 * rate / 100) 后求和。"
    },
    "totals": {
        "merchandise_total": "品类满减后金额 − 券优惠 − 会员折扣",
        "total": "会员折扣后商品金额 + 运费 + 税费"
    },
    "limits": {"max_qty_per_line": 10, "max_lines": 20},
    "error_messages": {
        "coupon_unknown": "券码不存在，请检查后重试",
        "coupon_min_spend": "未达该券的使用门槛",
        "coupon_not_stackable": "该券仅用于标准配送，当前已选加急配送，未生效"
    }
}

DESIGN_TOKENS = {
    "color": {"bg": "#FAF7F2", "surface": "#FFFFFF", "surfaceAlt": "#F1ECE3", "text": "#1F1B16",
              "muted": "#6B6257", "border": "#E3DCD0", "primary": "#2F5D50", "primaryInk": "#FFFFFF",
              "accent": "#A94D26", "sale": "#B3261E", "focus": "#1A5FB4"},
    "font": {"family": "'Noto Sans SC', 'PingFang SC', 'Hiragino Sans GB', system-ui, sans-serif",
             "size": {"xs": 12, "sm": 14, "base": 16, "lg": 20, "xl": 28, "xxl": 40},
             "lineHeight": {"tight": 1.25, "base": 1.6}},
    "space": {"1": 4, "2": 8, "3": 12, "4": 16, "5": 24, "6": 32, "7": 48, "8": 64},
    "radius": {"sm": 4, "md": 8, "lg": 16, "pill": 999},
    "breakpoints": {"sm": 480, "md": 768, "lg": 1280},
    "layout": {"containerMax": 1200, "headerHeight": 64, "cardMin": 240, "touchMin": 44,
               "grid": {"mobile": 1, "tablet": 2, "desktop": 4}}
}

FIXTURES = {
    "addresses": [
        {"id": "a1", "name": "林小满", "phone": "13800138000", "province": "浙江", "city": "杭州",
         "detail": "西湖区文三路 88 号 3 幢 502 室", "postal": "310012", "remote": False},
        {"id": "a2", "name": "周远", "phone": "18612345678", "province": "新疆", "city": "乌鲁木齐",
         "detail": "天山区解放北路 12 号 2 单元 901", "postal": "830001", "remote": True},
        {"id": "a3", "name": "陆青", "phone": "15966668888", "province": "西藏", "city": "拉萨",
         "detail": "城关区北京东路 5 号", "postal": "850000", "remote": True},
        {"id": "a4", "name": "陈默", "phone": "13700009999", "province": "上海", "city": "上海",
         "detail": "徐汇区漕溪北路 100 号 1201", "postal": "200030", "remote": False}
    ],
    "invalid_addresses": [
        {"why": "手机号段非法", "name": "测试", "phone": "12345678901", "province": "浙江", "city": "杭州", "detail": "西湖区文三路 88 号", "postal": "310012"},
        {"why": "详细地址过短", "name": "测试", "phone": "13800138000", "province": "浙江", "city": "杭州", "detail": "文三路", "postal": "310012"},
        {"why": "缺收货人", "name": "", "phone": "13800138000", "province": "浙江", "city": "杭州", "detail": "西湖区文三路 88 号", "postal": "310012"}
    ],
    "cart_cases": [
        {"id": "C1", "title": "单件，无折扣，标准运费", "member": "regular", "province": "浙江", "method": "standard", "coupon": "",
         "lines": [{"sku": "RD2-WH-01", "qty": 1}]},
        {"id": "C2", "title": "阶梯+器具满减+NEW15+金卡+标准免邮", "member": "gold", "province": "浙江", "method": "standard", "coupon": "NEW15",
         "lines": [{"sku": "MK600-WH-800", "qty": 3}, {"sku": "RD2-GY-02", "qty": 2}]},
        {"id": "C3", "title": "FREESHIP 低于免邮门槛", "member": "silver", "province": "浙江", "method": "standard", "coupon": "FREESHIP",
         "lines": [{"sku": "EM380-BK", "qty": 1}]},
        {"id": "C4", "title": "偏远+加急，FREESHIP 不生效", "member": "regular", "province": "新疆", "method": "express", "coupon": "FREESHIP",
         "lines": [{"sku": "YL500", "qty": 2}, {"sku": "CC220-CL-2", "qty": 1}]},
        {"id": "C5", "title": "SPOON20 满减跨类目，银卡", "member": "silver", "province": "上海", "method": "standard", "coupon": "SPOON20",
         "lines": [{"sku": "CC220-WH-2", "qty": 1}, {"sku": "RB500", "qty": 1}, {"sku": "DC600-CL", "qty": 1}]},
        {"id": "C6", "title": "NEW15 未达门槛", "member": "regular", "province": "浙江", "method": "standard", "coupon": "NEW15",
         "lines": [{"sku": "RB200", "qty": 1}]},
        {"id": "C7", "title": "咖啡豆 3 件 9 折 + 满 150 减 15", "member": "regular", "province": "浙江", "method": "standard", "coupon": "",
         "lines": [{"sku": "YL200", "qty": 3}]},
        {"id": "C8", "title": "多行税费分摊（器具/杯具/咖啡豆混合）", "member": "gold", "province": "浙江", "method": "standard", "coupon": "SPOON20",
         "lines": [{"sku": "MK600-WH-600", "qty": 1}, {"sku": "CC220-BL-1", "qty": 2}, {"sku": "YL500", "qty": 1}, {"sku": "EM380-WH", "qty": 1}]}
    ]
}

COPY = """# 文案表（copy-deck）

品牌：**晨汐器物 TIDEWARE**（合成品牌，非真实商户）。

| 位置 | 文案 |
|---|---|
| 首页主标题 | 慢一点，喝好一点 |
| 首页副标题 | 小批器具与当周烘焙的豆子，一件件挑过的 |
| 首页主按钮 | 逛手冲器具 |
| 首页次按钮 | 看当周咖啡豆 |
| 首页横幅 | 满 ¥199 标准配送免运费 · 新客码 NEW15 |
| 品类：手冲器具 | 手冲器具 — 壶、滤杯、磨与分享壶 |
| 品类：杯具 | 杯具 — 每天握在手里的那一只 |
| 品类：咖啡豆 | 咖啡豆 — 小批烘焙，按周上新 |
| 商品卡片缺货标 | 暂时缺货 |
| 加购按钮 | 加入购物车 |
| 加购成功提示 | 已加入购物车 |
| 购物车空态 | 购物车还是空的，去看看今天上新 |
| 结算主按钮 | 提交订单 |
| 下单成功标题 | 订单已提交 |
| 下单成功说明 | 这是演示店铺，不会真实扣款与发货 |
| 页脚声明 | 演示用合成店铺 · 商品、价格与库存均为合成数据 |
| 结算改版提示（二轮） | 新会员体系上线：银卡 98 折 / 金卡 96 折 |

禁用词：不得出现“最”“第一”“全网最低”等绝对化用语；不得出现真实支付机构、快递公司名称。
"""


def w(path, text):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)
    return full


def dump(path, obj):
    return w(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


# ---------------- 商品插图（SVG，脚本生成） ----------------
def product_svg(p):
    pal = {"gear": ("#E7EFEA", "#2F5D50"), "cups": ("#F5EDE3", "#A94D26"), "beans": ("#EFE7DA", "#7A5A3B")}[p["category"]]
    bg, ink = pal
    hex_ = p["variants"][0]["color_hex"]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 800" role="img" aria-label="{p['name']} 示意图">
  <rect width="800" height="800" fill="{bg}"/>
  <circle cx="400" cy="360" r="230" fill="#ffffff" opacity="0.55"/>
  <rect x="275" y="215" width="250" height="290" rx="42" fill="{hex_}" stroke="{ink}" stroke-width="10"/>
  <rect x="345" y="180" width="110" height="52" rx="18" fill="{ink}"/>
  <path d="M525 300 q95 40 0 120" fill="none" stroke="{ink}" stroke-width="22" stroke-linecap="round"/>
  <rect x="315" y="560" width="170" height="18" rx="9" fill="{ink}" opacity="0.75"/>
  <text x="400" y="690" text-anchor="middle" textLength="660" lengthAdjust="spacingAndGlyphs" font-family="'PingFang SC','Noto Sans SC',sans-serif" font-size="34" fill="{ink}">{p['name']}</text>
  <text x="400" y="736" text-anchor="middle" font-family="sans-serif" font-size="22" fill="{ink}" opacity="0.7">TIDEWARE · 合成插图</text>
</svg>
"""


def wireframe(title, blocks, width=1280, height=1400):
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" font-family="sans-serif">',
             f'<rect width="{width}" height="{height}" fill="#FFFFFF"/>',
             f'<text x="40" y="46" font-size="24" font-weight="700" fill="#1F1B16">{title}</text>']
    for x, y, bw, bh, label in blocks:
        parts.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="10" fill="#F4F1EC" stroke="#9A9186" stroke-width="2" stroke-dasharray="8 6"/>')
        parts.append(f'<text x="{x + 14}" y="{y + 30}" font-size="18" fill="#4A443C">{label}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def main():
    dump("inputs/catalog.json", {"brand": "晨汐器物 TIDEWARE", "currency": "CNY", "synthetic": True,
                                "categories": CATEGORIES, "products": PRODUCTS})
    dump("inputs/pricing_rules.json", PRICING_RULES)
    dump("inputs/design-tokens.json", DESIGN_TOKENS)
    dump("inputs/fixtures.json", FIXTURES)
    w("inputs/copy-deck.md", COPY)

    w("inputs/wireframes/home.svg", wireframe("首页 wireframe（≥1280 桌面）", [
        (40, 80, 1200, 64, "Header：品牌 / 导航（器具·杯具·咖啡豆）/ 搜索 / 购物车按钮（角标）"),
        (40, 168, 1200, 340, "Hero：主标题 + 副标题 + 两个按钮 + 右侧装饰插画"),
        (40, 532, 380, 96, "品类卡 1"), (450, 532, 380, 96, "品类卡 2"), (860, 532, 380, 96, "品类卡 3"),
        (40, 656, 1200, 40, "横幅：满 ¥199 标准配送免运费 · 新客码 NEW15"),
        (40, 720, 1200, 40, "区块标题：店长推荐"),
        (40, 776, 285, 420, "商品卡 1"), (345, 776, 285, 420, "商品卡 2"), (650, 776, 285, 420, "商品卡 3"), (945, 776, 285, 420, "商品卡 4"),
        (40, 1230, 1200, 120, "Footer：演示声明 / 链接"),
    ]))
    w("inputs/wireframes/pdp.svg", wireframe("商品详情 wireframe（≥1280 桌面）", [
        (40, 80, 1200, 64, "Header"),
        (40, 168, 1200, 32, "面包屑：首页 / 手冲器具 / 山雾细口手冲壶"),
        (40, 220, 560, 560, "Gallery：主图 + 3 张缩略图（键盘左右切换）"),
        (640, 220, 600, 120, "标题 + 副标题 + 评分/标签"),
        (640, 356, 600, 64, "价格（随变体联动）"),
        (640, 436, 600, 92, "颜色（swatch 单选组，左右键移动）/ 规格（chip 单选组）"),
        (640, 544, 600, 64, "数量步进器（1–min(10,库存)）+ 库存提示"),
        (640, 624, 600, 64, "主按钮：加入购物车"),
        (640, 704, 600, 76, "服务承诺三条"),
        (40, 820, 1200, 220, "描述 + 规格表"),
        (40, 1060, 1200, 40, "相关推荐"),
        (40, 1108, 285, 240, "相关 1"), (345, 1108, 285, 240, "相关 2"), (650, 1108, 285, 240, "相关 3"), (945, 1108, 285, 240, "相关 4"),
    ]))
    w("inputs/wireframes/checkout.svg", wireframe("结算 wireframe（≥1280 桌面）", [
        (40, 80, 1200, 64, "Header（结算页隐藏购物车抽屉入口）"),
        (40, 168, 1200, 32, "步骤条：购物车 → 填写收货 → 完成"),
        (40, 220, 760, 700, "左：收货表单（收货人/手机/省/市/详细地址/邮编 + 配送方式 + 会员等级）；错误摘要置顶"),
        (830, 220, 410, 520, "右：订单摘要（行项目 + 8 行金额明细 + 合计 + 提交按钮）"),
        (830, 760, 410, 160, "优惠券输入 + 应用按钮 + 提示（成功/未达门槛/不存在）"),
        (40, 952, 1200, 120, "Footer"),
    ]))

    # 参考成品的数据副本 + 商品插图
    os.makedirs(os.path.join(ROOT, "reference", "data"), exist_ok=True)
    for name, obj in [("catalog.json", {"brand": "晨汐器物 TIDEWARE", "currency": "CNY", "synthetic": True,
                                        "categories": CATEGORIES, "products": PRODUCTS}),
                      ("pricing_rules.json", PRICING_RULES)]:
        dump("reference/data/" + name, obj)
    for p in PRODUCTS:
        w("reference/assets/img/%s.svg" % p["slug"], product_svg(p))

    # 清单（供 meta.json 与 check_tree.py 对照）
    files = []
    for base in ("inputs", "reference", "checks"):
        d = os.path.join(ROOT, base)
        if not os.path.isdir(d):
            continue
        for dp, dn, fn in os.walk(d):
            dn[:] = [x for x in dn if x not in ("__pycache__",)]
            for f in fn:
                if os.path.basename(dp) == "golden" or f in ("report.json", "verification.txt", "negative.json"):
                    continue  # 基线截图与运行产物不进 meta 清单
                rel = os.path.relpath(os.path.join(dp, f), ROOT).replace(os.sep, "/")
                files.append(rel)
    files.sort()
    listed = {}
    for rel in files:
        with open(os.path.join(ROOT, rel), "rb") as fh:
            listed[rel] = hashlib.sha256(fh.read()).hexdigest()
    dump("meta-files.json", listed)
    print("assets ok: files=%d" % len(files))


if __name__ == "__main__":
    main()
