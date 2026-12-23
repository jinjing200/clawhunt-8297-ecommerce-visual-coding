// 价格引擎：严格按 inputs/pricing_rules.json 的契约，全部金额为整数「分」。
// 纯函数，不读时钟、不读随机数、不碰 DOM —— 同样的输入永远得到同样的输出。

export function roundHalfUp(x, pct) {
  // round_half_up(x * pct / 100) = (x * pct + 50) // 100
  return Math.floor((x * pct + 50) / 100);
}

export function indexCatalog(catalog) {
  const bySku = new Map();
  const bySlug = new Map();
  for (const p of catalog.products) {
    bySlug.set(p.slug, p);
    for (const v of p.variants) {
      bySku.set(v.sku, { product: p, variant: v, unit: p.base_price_cents + v.price_delta_cents });
    }
  }
  return { bySku, bySlug };
}

export function tierPctFor(rules, product, qty) {
  if (!product.tiered) return 0;
  let pct = 0;
  for (const [minQty, p] of Object.entries(rules.tiers.min_qty_to_pct)) {
    if (qty >= Number(minQty)) pct = Math.max(pct, p);
  }
  return pct;
}

export function maxQtyFor(rules, skuInfo) {
  return Math.max(0, Math.min(rules.limits.max_qty_per_line, skuInfo.variant.stock));
}

/**
 * 计算整单。
 * @param {object} ctx {catalog, rules, lines:[{sku, qty}], member, coupon, province, method}
 */
export function priceCart(ctx) {
  const { catalog, rules, lines, member, coupon, province, method } = ctx;
  const idx = indexCatalog(catalog);
  const errors = [];

  const memberTier = rules.member_tiers.find((m) => m.code === member) || rules.member_tiers[0];
  const memPct = memberTier.pct;

  const rows = [];
  for (const ln of lines) {
    const info = idx.bySku.get(ln.sku);
    if (!info) { errors.push(`未知 SKU: ${ln.sku}`); continue; }
    const maxQty = maxQtyFor(rules, info);
    let qty = Math.floor(Number(ln.qty) || 0);
    if (qty < 1 || qty > maxQty || maxQty === 0) {
      errors.push(`数量超出可售范围: ${ln.sku}`);
      continue;
    }
    const lineBase = info.unit * qty;
    const tierPct = tierPctFor(rules, info.product, qty);
    const tierOff = roundHalfUp(lineBase, tierPct);
    rows.push({
      sku: ln.sku, slug: info.product.slug, name: info.product.name, category: info.product.category,
      variantLabel: variantLabel(info.variant), unit: info.unit, qty,
      lineBase, tierPct, tierOff, lineAfter: lineBase - tierOff,
    });
  }

  const subtotalBase = sum(rows, "lineBase");
  const tierOffTotal = sum(rows, "tierOff");
  const afterTier = subtotalBase - tierOffTotal;

  // 品类满减
  const campaigns = [];
  for (const cat of catalog.categories) {
    const rule = rules.campaigns[cat.slug];
    if (!rule) continue;
    const catSum = sum(rows.filter((r) => r.category === cat.slug), "lineAfter");
    const applied = catSum >= rule.threshold_cents && catSum > 0;
    campaigns.push({ category: cat.slug, label: rule.label, catSum, threshold: rule.threshold_cents, applied, off: applied ? rule.off_cents : 0 });
  }
  const campaignOffTotal = sum(campaigns, "off");
  const afterCampaign = afterTier - campaignOffTotal;
  if (afterCampaign < 0) errors.push("满减后金额为负");

  // 优惠券
  const code = String(coupon || "").replace(/\s+/g, "").toUpperCase();
  const couponResult = { code, status: "none", off: 0, freeShipping: false, label: "", message: "" };
  if (code) {
    const c = rules.coupons.find((x) => x.code === code);
    if (!c) {
      couponResult.status = "unknown";
      couponResult.message = rules.error_messages.coupon_unknown;
    } else if (c.type === "free_standard_shipping" && method === "express") {
      couponResult.status = "not_stackable";
      couponResult.label = c.label;
      couponResult.message = rules.error_messages.coupon_not_stackable;
    } else if (afterCampaign < c.min_spend_cents) {
      couponResult.status = "min_spend";
      couponResult.label = c.label;
      couponResult.message = rules.error_messages.coupon_min_spend;
    } else {
      couponResult.status = "applied";
      couponResult.label = c.label;
      if (c.type === "percent") couponResult.off = Math.min(c.cap_cents, roundHalfUp(afterCampaign, c.pct));
      else if (c.type === "fixed") couponResult.off = Math.min(c.off_cents, afterCampaign);
      else if (c.type === "free_standard_shipping") couponResult.freeShipping = true;
    }
  }
  const couponOff = couponResult.off;
  const afterCoupon = afterCampaign - couponOff;

  // 会员折扣
  const memberOff = roundHalfUp(afterCoupon, memPct);
  const merchandiseTotal = afterCoupon - memberOff;

  // 订单级优惠按行分摊（最大余数法）
  const orderDiscount = afterCampaign - merchandiseTotal; // = 券 + 会员
  const lineAfterSum = rows.reduce((a, r) => a + r.lineAfter, 0);
  const alloc = rows.map((r) => {
    const num = orderDiscount * r.lineAfter;
    const base = Math.floor(num / lineAfterSum);
    return { base, rem: num % lineAfterSum };
  });
  let residual = orderDiscount - alloc.reduce((a, x) => a + x.base, 0);
  const order = rows.map((r, i) => i).sort((a, b) => {
    if (alloc[b].rem !== alloc[a].rem) return alloc[b].rem - alloc[a].rem;
    return rows[a].sku < rows[b].sku ? -1 : 1;
  });
  for (const i of order) {
    if (residual <= 0) break;
    alloc[i].base += 1;
    residual -= 1;
  }

  const taxRows = rows.map((r, i) => {
    const rate = rules.tax.rates_pct[r.category] || 0;
    const discounted = r.lineAfter - alloc[i].base;
    const tax = roundHalfUp(discounted, rate);
    return { sku: r.sku, rate, discounted, tax };
  });
  const taxTotal = sum(taxRows, "tax");

  // 运费
  const ship = rules.shipping;
  const remote = ship.remote_provinces.includes(province);
  let shipBase;
  if (method === "express") {
    shipBase = ship.express_cents;
  } else {
    const freeByThreshold = merchandiseTotal >= ship.free_standard_threshold_cents;
    shipBase = (couponResult.freeShipping || freeByThreshold) ? 0 : ship.standard_cents;
  }
  const surcharge = remote ? (method === "express" ? ship.remote_surcharge_express_cents : ship.remote_surcharge_standard_cents) : 0;
  const shipping = shipBase + surcharge;

  const total = merchandiseTotal + shipping + taxTotal;

  // 把分摊与税挂回行，便于展示
  const linesOut = rows.map((r, i) => ({ ...r, orderDiscountShare: alloc[i].base, discounted: taxRows[i].discounted, taxRatePct: taxRows[i].rate, tax: taxRows[i].tax }));

  return {
    lines: linesOut,
    subtotalBase, tierOffTotal, afterTier,
    campaigns, campaignOffTotal, afterCampaign,
    coupon: couponResult, couponOff, afterCoupon,
    memberTier, memberOff, merchandiseTotal,
    orderDiscount,
    shipping: { method: method === "express" ? "express" : "standard", remote, base: shipBase, surcharge, amount: shipping },
    taxTotal, taxRows,
    total, errors,
  };
}

function sum(arr, key) { return arr.reduce((a, x) => a + (x[key] || 0), 0); }

export function variantLabel(v) {
  const parts = [];
  if (v.color) parts.push(v.color);
  if (v.size) parts.push(v.size);
  return parts.join(" / ");
}
