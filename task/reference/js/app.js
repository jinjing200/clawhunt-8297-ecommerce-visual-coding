import { priceCart, indexCatalog, variantLabel, maxQtyFor, roundHalfUp } from "./pricing.js";

const BRAND = "晨汐器物 TIDEWARE";
const STORE_KEY = "tw_state_v1";
const ORDER_KEY = "tw_last_order_v1";
const PAGES_TITLE = { home: "首页", category: "商品列表", product: "商品详情", cart: "购物车", checkout: "结算", order: "订单已提交", notfound: "页面不存在" };

const PROVINCES = ["北京", "天津", "上海", "重庆", "河北", "山西", "辽宁", "吉林", "黑龙江", "江苏", "浙江", "安徽", "福建", "江西", "山东", "河南", "湖北", "湖南", "广东", "广西", "海南", "四川", "贵州", "云南", "西藏", "陕西", "甘肃", "青海", "宁夏", "新疆", "内蒙古", "香港", "澳门", "台湾"];

let catalog = null;
let rules = null;
let idx = null;
let state = loadState();
let lastRouteKey = null;
let toastTimer = null;
let drawer = null;

function loadState() {
  const base = { cart: [], member: "regular", coupon: "", province: "", method: "standard" };
  try {
    const raw = JSON.parse(localStorage.getItem(STORE_KEY) || "null");
    if (raw && Array.isArray(raw.cart)) {
      const s = { ...base, ...raw };
      // 校正：SKU 必须存在、数量夹在 1..min(10, 库存)
      return s;
    }
  } catch (e) { /* 忽略损坏的本地状态 */ }
  return base;
}
function saveState() {
  try { localStorage.setItem(STORE_KEY, JSON.stringify(state)); } catch (e) { /* 隐私模式下忽略 */ }
}

function fmt(cents) { return "¥" + (cents / 100).toFixed(2); }
function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }
function yuan(cents) {
  const v = cents / 100;
  return Number.isInteger(v) ? String(v) : v.toFixed(2);
}

/* ---------------- 购物车操作 ---------------- */
function cleanCart(cart) {
  const out = [];
  for (const ln of cart || []) {
    const info = idx.bySku.get(ln.sku);
    if (!info) continue;
    const max = maxQtyFor(rules, info);
    const qty = Math.max(0, Math.min(max, Math.floor(Number(ln.qty) || 0)));
    if (qty > 0) out.push({ sku: ln.sku, qty });
  }
  return out.slice(0, rules.limits.max_lines);
}
function cartCount() { return state.cart.reduce((a, x) => a + x.qty, 0); }
function addToCart(sku, qty) {
  state.cart = cleanCart(state.cart);
  const info = idx.bySku.get(sku);
  const max = maxQtyFor(rules, info);
  const line = state.cart.find((x) => x.sku === sku);
  if (line) line.qty = Math.min(max, line.qty + qty);
  else state.cart.push({ sku, qty: Math.min(max, qty) });
  saveState();
  syncBadge();
  showToast("已加入购物车");
}
function setQty(sku, qty) {
  const info = idx.bySku.get(sku);
  const max = maxQtyFor(rules, info);
  const line = state.cart.find((x) => x.sku === sku);
  if (!line) return;
  const q = Math.max(0, Math.min(max, Math.floor(Number(qty) || 0)));
  if (q === 0) state.cart = state.cart.filter((x) => x.sku !== sku);
  else line.qty = q;
  saveState();
  syncBadge();
}
function removeLine(sku) {
  state.cart = state.cart.filter((x) => x.sku !== sku);
  saveState();
  syncBadge();
}
function calc() {
  return priceCart({ catalog, rules, lines: cleanCart(state.cart), member: state.member, coupon: state.coupon, province: state.province || "浙江", method: state.method });
}

/* ---------------- 路由 ---------------- */
function parseRoute() {
  const h = location.hash.replace(/^#/, "") || "/";
  const [path, qs] = h.split("?");
  const q = new URLSearchParams(qs || "");
  const seg = path.split("/").filter(Boolean);
  if (seg.length === 0) return { name: "home" };
  if (seg[0] === "c" && seg[1]) return { name: "category", cat: seg[1], q };
  if (seg[0] === "p" && seg[1]) return { name: "product", slug: seg[1] };
  if (seg[0] === "cart") return { name: "cart" };
  if (seg[0] === "checkout") return { name: "checkout" };
  if (seg[0] === "order" && seg[1]) return { name: "order", id: seg[1] };
  return { name: "404" };
}
function go(hash) { location.hash = hash; }

/* ---------------- 页面骨架（header / footer 一次渲染） ---------------- */
function renderShell() {
  const header = document.getElementById("site-header");
  header.innerHTML = `
    <div class="header-inner">
      <a class="brand" href="#/">晨汐器物<small>TIDEWARE</small></a>
      <button class="icon-btn nav-toggle" type="button" aria-expanded="false" aria-controls="primary-nav" data-testid="nav-toggle">
        <span aria-hidden="true">☰</span><span class="sr-only">菜单</span>
      </button>
      <nav class="primary-nav" id="primary-nav" aria-label="商品分类" data-testid="primary-nav">
        <a href="#/" data-nav="home">首页</a>
        ${catalog.categories.map((c) => `<a href="#/c/${c.slug}" data-nav="${c.slug}">${esc(c.name)}</a>`).join("")}
      </nav>
      <div class="header-actions">
        <a class="icon-btn" href="#/cart" data-testid="cart-link" aria-label="购物车">
          <span aria-hidden="true">🛒</span>
          <span class="cart-badge" data-testid="cart-count" aria-live="polite" aria-atomic="true">${cartCount()}</span>
        </a>
        <button class="icon-btn" type="button" data-testid="mini-cart-open" aria-haspopup="dialog">购物车</button>
      </div>
    </div>`;
  header.querySelector("[data-testid=mini-cart-open]").addEventListener("click", openDrawer);
  const navToggle = header.querySelector("[data-testid=nav-toggle]");
  navToggle.addEventListener("click", () => {
    const nav = document.getElementById("primary-nav");
    const open = nav.classList.toggle("open");
    navToggle.setAttribute("aria-expanded", String(open));
  });
  document.getElementById("site-footer").innerHTML = `
    <div class="container">
      <p><strong>${BRAND}</strong> — ${esc("演示用合成店铺 · 商品、价格与库存均为合成数据")}</p>
      <p><a href="#/">回到首页</a> · <a href="#/cart">购物车</a> · 客服时间 10:00–18:00（演示）</p>
    </div>`;
}

function syncBadge() {
  const b = document.querySelector("[data-testid=cart-count]");
  if (b) b.textContent = String(cartCount());
  if (drawer) renderDrawerBody();
}

function setNav(section) {
  document.querySelectorAll(".primary-nav a").forEach((a) => {
    if (a.dataset.nav === section) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
}

function showToast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove("show"), 1800);
}

/* ---------------- 卡片 ---------------- */
function minUnit(p) { return Math.min(...p.variants.map((v) => p.base_price_cents + v.price_delta_cents)); }
function inStock(p) { return p.variants.some((v) => v.stock > 0); }

function productCard(p) {
  const out = !inStock(p);
  return `<article class="product-card" data-testid="product-card" data-slug="${p.slug}">
    <div class="thumb-wrap">
      <a href="#/p/${p.slug}"><img src="./assets/img/${p.slug}.svg" alt="${esc(p.name)} 示意图" width="800" height="800"></a>
      ${p.badge ? `<span class="card-badge">${esc(p.badge)}</span>` : ""}
    </div>
    <div class="card-body">
      <h3><a href="#/p/${p.slug}">${esc(p.name)}</a></h3>
      <p class="card-sub">${esc(p.subtitle)}</p>
      <div class="card-foot">
        <span class="price" data-testid="card-price" data-cents="${minUnit(p)}">${fmt(minUnit(p))}<small>起</small></span>
        ${out ? `<span class="sold-out-tag">暂时缺货</span>` : ""}
      </div>
    </div>
  </article>`;
}

/* ---------------- 首页 ---------------- */
function viewHome() {
  const featured = catalog.products.filter((p) => p.featured);
  return `
    <div class="container">
      <section class="hero" aria-labelledby="hero-title">
        <div>
          <h1 id="hero-title" data-testid="hero-title">慢一点，喝好一点</h1>
          <p>小批器具与当周烘焙的豆子，一件件挑过的</p>
          <div class="hero-actions">
            <a class="btn btn-primary" href="#/c/gear">逛手冲器具</a>
            <a class="btn btn-ghost" href="#/c/beans">看当周咖啡豆</a>
          </div>
        </div>
        <div class="hero-art" aria-hidden="true">
          <svg viewBox="0 0 400 300" role="presentation">
            <circle cx="170" cy="120" r="86" fill="#FFFFFF" opacity="0.14"/>
            <rect x="120" y="70" width="100" height="120" rx="18" fill="#FFFFFF" opacity="0.88"/>
            <path d="M225 100 q46 22 0 62" fill="none" stroke="#FFFFFF" stroke-width="10" stroke-linecap="round" opacity="0.88"/>
            <rect x="150" y="48" width="40" height="22" rx="8" fill="#FFFFFF" opacity="0.88"/>
            <ellipse cx="300" cy="222" rx="70" ry="18" fill="#FFFFFF" opacity="0.16"/>
            <circle cx="318" cy="150" r="30" fill="#FFFFFF" opacity="0.28"/>
          </svg>
        </div>
      </section>

      <nav class="category-row" aria-label="按分类逛">
        ${catalog.categories.map((c) => `<a class="category-card" href="#/c/${c.slug}" data-testid="category-card"><strong>${esc(c.name)}</strong><span>${esc(c.tagline)}</span></a>`).join("")}
      </nav>

      <p class="banner" data-testid="promo-banner">满 ¥199 标准配送免运费 · 新客码 NEW15</p>

      <h2 class="section-title">店长推荐</h2>
      <div class="grid" data-testid="featured-grid">
        ${featured.map(productCard).join("")}
      </div>
    </div>`;
}

/* ---------------- 分类页 ---------------- */
function viewCategory(route) {
  const cat = catalog.categories.find((c) => c.slug === route.cat);
  if (!cat) return view404("没有这个分类");
  const q = route.q;
  const sort = q.get("sort") || "recommend";
  const onlyStock = q.get("instock") === "1";
  const max = q.get("max") ? Number(q.get("max")) : null;

  let list = catalog.products.filter((p) => p.category === cat.slug);
  if (onlyStock) list = list.filter(inStock);
  if (max && Number.isFinite(max)) list = list.filter((p) => minUnit(p) <= max * 100);
  if (sort === "price_asc") list = [...list].sort((a, b) => minUnit(a) - minUnit(b));
  else if (sort === "price_desc") list = [...list].sort((a, b) => minUnit(b) - minUnit(a));

  const body = list.length
    ? `<div class="grid" data-testid="product-grid">${list.map(productCard).join("")}</div>`
    : `<div class="empty-state" data-testid="empty-state">
         <p>没有符合条件的商品</p>
         <button class="btn btn-primary" type="button" data-testid="clear-filters">清除筛选</button>
       </div>`;

  return `
    <div class="container">
      <nav class="crumbs" aria-label="面包屑"><a href="#/">首页</a><span aria-hidden="true">/</span><a href="#/c/${cat.slug}">${esc(cat.name)}</a></nav>
      <h1 class="page-title">${esc(cat.name)}</h1>
      <p class="muted">${esc(cat.tagline)}</p>
      <div class="toolbar">
        <label>排序
          <select data-testid="sort" aria-label="排序方式">
            <option value="recommend" ${sort === "recommend" ? "selected" : ""}>推荐</option>
            <option value="price_asc" ${sort === "price_asc" ? "selected" : ""}>价格从低到高</option>
            <option value="price_desc" ${sort === "price_desc" ? "selected" : ""}>价格从高到低</option>
          </select>
        </label>
        <label><input type="checkbox" data-testid="filter-instock" ${onlyStock ? "checked" : ""}> 仅看有货</label>
        <label><input type="checkbox" data-testid="filter-under100" ${max === 100 ? "checked" : ""}> ¥100 以内</label>
        <span class="result-count" data-testid="result-count" role="status" aria-live="polite">${list.length} 件商品</span>
      </div>
      ${body}
    </div>`;
}

function bindCategory(main, route) {
  const base = "#/c/" + route.cat;
  const apply = (over) => {
    const p = new URLSearchParams(route.q.toString());
    for (const [k, v] of Object.entries(over)) {
      if (v === null || v === "" || v === false) p.delete(k); else p.set(k, v);
    }
    const s = p.toString();
    go(base + (s ? "?" + s : ""));
  };
  main.querySelector("[data-testid=sort]").addEventListener("change", (e) => apply({ sort: e.target.value === "recommend" ? null : e.target.value }));
  main.querySelector("[data-testid=filter-instock]").addEventListener("change", (e) => apply({ instock: e.target.checked ? "1" : null }));
  main.querySelector("[data-testid=filter-under100]").addEventListener("change", (e) => apply({ max: e.target.checked ? "100" : null }));
  const cf = main.querySelector("[data-testid=clear-filters]");
  if (cf) cf.addEventListener("click", () => go(base));
}

/* ---------------- 商品详情 ---------------- */
function viewProduct(route) {
  const p = idx.bySlug.get(route.slug);
  if (!p) return view404("没有这件商品");
  const colors = [...new Set(p.variants.map((v) => v.color))];
  const sizes = [...new Set(p.variants.map((v) => v.size))];
  const firstStock = p.variants.find((v) => v.stock > 0) || p.variants[0];
  let selColor = firstStock.color;
  let selSize = firstStock.size;
  let qty = 1;

  const wrap = document.createElement("div");
  wrap.className = "container";

  function current() {
    return p.variants.find((v) => v.color === selColor && v.size === selSize) || null;
  }
  function radioGroup(name, label, values, isSelected, stockOf, kind) {
    const sel = values.find(isSelected) || values[0];
    return `<div class="option-group">
      <span class="label" id="grp-${name}">${label}：<strong data-testid="sel-${name}">${esc(sel)}</strong></span>
      <div class="swatches ${kind === "size" ? "chips" : ""}" role="radiogroup" aria-labelledby="grp-${name}" data-testid="group-${name}">
        ${values.map((val) => {
          const chosen = val === sel;
          const disabled = stockOf(val) <= 0;
          const hexDot = kind === "color" ? p.variants.find((v) => v.color === val).color_hex : null;
          return `<button type="button" class="choice ${kind === "size" ? "chip" : "swatch"}" role="radio"
            aria-checked="${chosen}" aria-disabled="${disabled}" tabindex="${chosen ? 0 : -1}"
            data-value="${esc(val)}" ${disabled ? "" : ""}>
            ${hexDot ? `<span class="dot" style="background:${hexDot}" aria-hidden="true"></span>` : ""}${esc(val)}
          </button>`;
        }).join("")}
      </div>
    </div>`;
  }

  function render() {
    const v = current();
    const unit = v ? p.base_price_cents + v.price_delta_cents : minUnit(p);
    const stock = v ? v.stock : 0;
    const maxQty = v ? Math.max(0, Math.min(rules.limits.max_qty_per_line, v.stock)) : 0;
    if (qty > maxQty) qty = Math.max(1, maxQty);
    const out = stock <= 0;
    wrap.innerHTML = `
      <nav class="crumbs" aria-label="面包屑">
        <a href="#/">首页</a><span aria-hidden="true">/</span>
        <a href="#/c/${p.category}">${esc(catalog.categories.find((c) => c.slug === p.category).name)}</a><span aria-hidden="true">/</span>
        <span aria-current="page">${esc(p.name)}</span>
      </nav>
      <div class="pdp">
        <div class="gallery">
          <div class="gallery-main"><img data-testid="gallery-main" src="./assets/img/${p.slug}.svg" alt="${esc(p.name)} 示意图 第 1 张（共 3 张）" width="800" height="800"></div>
          <div class="thumbs" role="group" aria-label="商品图片">
            ${[0, 1, 2].map((i) => `<button type="button" class="thumb" data-testid="thumb" data-i="${i}" aria-pressed="${i === 0}" aria-label="查看第 ${i + 1} 张图（共 3 张）"><img src="./assets/img/${p.slug}.svg" alt="" style="object-position:${["20% 30%", "50% 50%", "80% 70%"][i]}" width="76" height="76"></button>`).join("")}
          </div>
        </div>
        <div class="pdp-info">
          <h1 data-testid="pdp-title">${esc(p.name)}</h1>
          <p class="pdp-sub">${esc(p.subtitle)}</p>
          <div class="pdp-price" data-testid="pdp-price" data-cents="${unit}">${fmt(unit)}</div>
          ${radioGroup("color", "颜色", colors, (x) => x === selColor, (val) => Math.max(...p.variants.filter((v) => v.color === val).map((v) => v.stock)), "color")}
          ${radioGroup("size", "规格", sizes, (x) => x === selSize, (val) => Math.max(...p.variants.filter((v) => v.size === val && v.color === selColor).map((v) => v.stock)), "size")}
          <div class="qty-row">
            <label for="qty" class="muted">数量</label>
            <div class="stepper">
              <button type="button" data-testid="qty-dec" aria-label="减少数量" ${maxQty <= 1 ? "disabled" : ""}>−</button>
              <input id="qty" data-testid="qty-input" type="text" inputmode="numeric" value="${qty}" aria-label="数量" ${out ? "disabled" : ""}>
              <button type="button" data-testid="qty-inc" aria-label="增加数量" ${qty >= maxQty ? "disabled" : ""}>＋</button>
            </div>
            <span class="stock-note ${out ? "out" : stock <= 3 ? "low" : ""}" data-testid="stock-note">${out ? "该规格暂时缺货" : stock <= 3 ? `仅剩 ${stock} 件` : `现货 ${stock} 件`}</span>
          </div>
          <button class="btn btn-accent" type="button" data-testid="add-to-cart" ${out ? "disabled" : ""}>${out ? "暂时缺货" : "加入购物车"}</button>
          <p class="muted" style="font-size:14px;margin-top:16px">满 ¥199 标准配送免运费 · 48 小时内发出 · 7 天无理由退换（演示）</p>
        </div>
      </div>

      <h2 class="section-title">商品描述</h2>
      <p>${esc(p.description)}</p>
      <table class="spec-table" aria-label="规格参数">
        <tbody>${p.specs.map(([k, v2]) => `<tr><th scope="row">${esc(k)}</th><td>${esc(v2)}</td></tr>`).join("")}</tbody>
      </table>

      <h2 class="section-title">相关推荐</h2>
      <div class="grid" data-testid="related-grid">
        ${catalog.products.filter((x) => x.slug !== p.slug).slice(0, 4).map(productCard).join("")}
      </div>`;

    // —— 事件 ——
    wrap.querySelectorAll(".choice").forEach((btn) => {
      btn.addEventListener("click", () => select(btn));
      btn.addEventListener("keydown", (e) => onChoiceKey(e, btn));
    });
    wrap.querySelector("[data-testid=qty-dec]").addEventListener("click", () => { qty = Math.max(1, qty - 1); render(); });
    wrap.querySelector("[data-testid=qty-inc]").addEventListener("click", () => { qty = Math.min(maxQty, qty + 1); render(); });
    const qi = wrap.querySelector("[data-testid=qty-input]");
    qi.addEventListener("change", () => { qty = Math.max(1, Math.min(maxQty, parseInt(qi.value, 10) || 1)); render(); });
    wrap.querySelector("[data-testid=add-to-cart]").addEventListener("click", () => { if (!out) addToCart(v.sku, qty); });
    wrap.querySelectorAll("[data-testid=thumb]").forEach((t) => {
      t.addEventListener("click", () => setThumb(Number(t.dataset.i)));
      t.addEventListener("keydown", (e) => {
        const i = Number(t.dataset.i);
        if (e.key === "ArrowRight") { e.preventDefault(); setThumb(Math.min(2, i + 1)); }
        if (e.key === "ArrowLeft") { e.preventDefault(); setThumb(Math.max(0, i - 1)); }
      });
    });
  }

  function setThumb(i) {
    const img = wrap.querySelector("[data-testid=gallery-main]");
    img.style.objectPosition = ["20% 30%", "50% 50%", "80% 70%"][i];
    img.alt = `${p.name} 示意图 第 ${i + 1} 张（共 3 张）`;
    wrap.querySelectorAll("[data-testid=thumb]").forEach((t) => t.setAttribute("aria-pressed", String(Number(t.dataset.i) === i)));
    const t = wrap.querySelector(`[data-testid=thumb][data-i="${i}"]`);
    if (t) t.focus();
  }

  function select(btn) {
    const group = btn.closest("[role=radiogroup]");
    const val = btn.dataset.value;
    if (group.dataset.testid === "group-color") selColor = val; else selSize = val;
    // 若当前组合缺货，而另一维度存在有货组合，则自动切到最近的有货组合
    const cur = current();
    if (!cur || cur.stock <= 0) {
      const alt = p.variants.find((v) => v.color === selColor && v.size === selSize);
      if (!alt) {
        const fallback = p.variants.find((v) => (group.dataset.testid === "group-color" ? v.color === selColor : v.size === selSize) && v.stock > 0);
        if (fallback) { selColor = fallback.color; selSize = fallback.size; }
      }
    }
    render();
    const again = wrap.querySelector(`[data-testid=${group.dataset.testid}] .choice[aria-checked="true"]`);
    if (again) again.focus();
  }

  function onChoiceKey(e, btn) {
    const group = btn.closest("[role=radiogroup]");
    const btns = [...group.querySelectorAll(".choice")];
    const i = btns.indexOf(btn);
    let n = null;
    if (e.key === "ArrowRight" || e.key === "ArrowDown") n = btns[(i + 1) % btns.length];
    if (e.key === "ArrowLeft" || e.key === "ArrowUp") n = btns[(i - 1 + btns.length) % btns.length];
    if (e.key === "Home") n = btns[0];
    if (e.key === "End") n = btns[btns.length - 1];
    if (e.key === " " || e.key === "Enter") { e.preventDefault(); select(btn); return; }
    if (n) { e.preventDefault(); select(n); }
  }

  render();
  return wrap;
}

/* ---------------- 金额明细 ---------------- */
function breakdown(r, prefix) {
  const t = (name) => `data-testid="${prefix}${name}"`;
  const campLabels = r.campaigns.filter((c) => c.applied).map((c) => c.label).join("；") || "未达品类满减门槛";
  const couponNote = r.coupon.status === "applied" ? r.coupon.label : r.coupon.status === "none" ? "未使用" : r.coupon.label || "未生效";
  return `
    <div class="sum-row" ${t("subtotal")} data-cents="${r.subtotalBase}"><span class="label">商品小计</span><span class="value">${fmt(r.subtotalBase)}</span></div>
    <div class="sum-row off"><span class="label">阶梯价优惠 <small>同 SKU 2 件 95 折 / 3 件 9 折</small></span><span class="value" ${t("tier")} data-cents="${r.tierOffTotal}">−${fmt(r.tierOffTotal)}</span></div>
    <div class="sum-row off"><span class="label">品类满减 <small>${esc(campLabels)}</small></span><span class="value" ${t("campaign")} data-cents="${r.campaignOffTotal}">−${fmt(r.campaignOffTotal)}</span></div>
    <div class="sum-row off"><span class="label">优惠券 <small>${esc(couponNote)}</small></span><span class="value" ${t("coupon")} data-cents="${r.couponOff}">−${fmt(r.couponOff)}</span></div>
    <div class="sum-row off"><span class="label">会员折扣 <small>${esc(r.memberTier.label)} ${r.memberTier.pct}%</small></span><span class="value" ${t("member")} data-cents="${r.memberOff}">−${fmt(r.memberOff)}</span></div>
    <div class="sum-row"><span class="label">运费 <small>${r.shipping.method === "express" ? "加急" : "标准"}${r.shipping.remote ? " · 偏远地区加收" : ""}</small></span><span class="value" ${t("shipping")} data-cents="${r.shipping.amount}">${fmt(r.shipping.amount)}</span></div>
    <div class="sum-row"><span class="label">税费 <small>器具/杯具 13% · 咖啡豆 9%，按折后行金额</small></span><span class="value" ${t("tax")} data-cents="${r.taxTotal}">${fmt(r.taxTotal)}</span></div>
    <div class="sum-row total"><span class="label">应付合计</span><span class="value" ${t("total")} data-cents="${r.total}">${fmt(r.total)}</span></div>`;
}

/* ---------------- 购物车页 ---------------- */
function lineControls(sku, qty, max, testid) {
  return `<div class="stepper">
    <button type="button" data-testid="${testid}-dec" data-sku="${sku}" aria-label="减少 ${sku} 数量" ${qty <= 1 ? "disabled" : ""}>−</button>
    <input data-testid="${testid}-qty" data-sku="${sku}" type="text" inputmode="numeric" value="${qty}" aria-label="${sku} 数量">
    <button type="button" data-testid="${testid}-inc" data-sku="${sku}" aria-label="增加 ${sku} 数量" ${qty >= max ? "disabled" : ""}>＋</button>
  </div>`;
}

function viewCart() {
  const r = calc();
  const wrap = document.createElement("div");
  wrap.className = "container";
  if (r.lines.length === 0) {
    wrap.innerHTML = `
      <h1 class="page-title">购物车</h1>
      <div class="empty-state" data-testid="cart-empty">
        <p>购物车还是空的，去看看今天上新</p>
        <a class="btn btn-primary" href="#/">去逛逛</a>
      </div>`;
    return wrap;
  }
  wrap.innerHTML = `
    <h1 class="page-title">购物车（${cartCount()} 件）</h1>
    <div class="cart-layout">
      <section class="panel" aria-label="购物车商品">
        ${r.lines.map((l) => `
          <div class="cart-line" data-testid="cart-line" data-sku="${l.sku}">
            <img src="./assets/img/${l.slug}.svg" alt="${esc(l.name)} 示意图">
            <div>
              <div class="name"><a href="#/p/${l.slug}" style="color:inherit;text-decoration:none">${esc(l.name)}</a></div>
              <div class="meta">${esc(l.variantLabel)} · 单价 ${fmt(l.unit)}${l.tierPct ? ` · 已享 ${l.tierPct}% 阶梯价` : ""}</div>
              <div style="margin-top:8px">${lineControls(l.sku, l.qty, Math.min(rules.limits.max_qty_per_line, idx.bySku.get(l.sku).variant.stock), "line")}</div>
            </div>
            <div class="line-right">
              <span class="price" data-testid="line-total" data-cents="${l.lineAfter}">${fmt(l.lineAfter)}</span>
              <button type="button" class="link-btn" data-testid="line-remove" data-sku="${l.sku}">移除</button>
            </div>
          </div>`).join("")}
      </section>
      <aside class="panel summary" aria-label="金额明细">
        <h2>金额明细</h2>
        <div class="coupon-row">
          <label class="sr-only" for="coupon-input">优惠券码</label>
          <input id="coupon-input" data-testid="coupon-input" type="text" placeholder="输入优惠券码（如 NEW15）" value="${esc(state.coupon)}" autocomplete="off">
          <button class="btn btn-ghost" type="button" data-testid="coupon-apply">应用</button>
        </div>
        <p class="muted" role="status" aria-live="polite" data-testid="coupon-message" style="font-size:13px;margin:0 0 8px">${esc(couponMessage(r))}</p>
        <div class="form-field" style="margin-bottom:12px">
          <label for="member-select">会员等级</label>
          <select id="member-select" data-testid="member-select">
            ${rules.member_tiers.map((m) => `<option value="${m.code}" ${state.member === m.code ? "selected" : ""}>${esc(m.label)}（${m.pct}%）</option>`).join("")}
          </select>
        </div>
        ${breakdown(r, "sum-")}
        <a class="btn btn-primary" href="#/checkout" data-testid="go-checkout" style="width:100%;margin-top:16px">去结算</a>
      </aside>
    </div>`;

  wrap.querySelectorAll("[data-testid=line-dec]").forEach((b) => b.addEventListener("click", () => { const sku = b.dataset.sku; setQty(sku, (state.cart.find((x) => x.sku === sku) || {}).qty - 1); rerender(); }));
  wrap.querySelectorAll("[data-testid=line-inc]").forEach((b) => b.addEventListener("click", () => { const sku = b.dataset.sku; setQty(sku, (state.cart.find((x) => x.sku === sku) || {}).qty + 1); rerender(); }));
  wrap.querySelectorAll("[data-testid=line-qty]").forEach((inp) => inp.addEventListener("change", () => { setQty(inp.dataset.sku, parseInt(inp.value, 10) || 0); rerender(); }));
  wrap.querySelectorAll("[data-testid=line-remove]").forEach((b) => b.addEventListener("click", () => { removeLine(b.dataset.sku); rerender(); }));
  wrap.querySelector("[data-testid=coupon-apply]").addEventListener("click", () => {
    state.coupon = wrap.querySelector("[data-testid=coupon-input]").value.trim().toUpperCase();
    saveState(); rerender();
  });
  wrap.querySelector("[data-testid=coupon-input]").addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); wrap.querySelector("[data-testid=coupon-apply]").click(); } });
  wrap.querySelector("[data-testid=member-select]").addEventListener("change", (e) => { state.member = e.target.value; saveState(); rerender(); });
  return wrap;
}

function couponMessage(r) {
  const c = r.coupon;
  if (c.status === "none") return "未使用优惠券";
  if (c.status === "applied") return c.off ? `已应用：${c.label}，减 ${fmt(c.off)}` : `已应用：${c.label}`;
  return c.message;
}

/* ---------------- 结算页 ---------------- */
const FIELDS = [
  { id: "f-name", key: "name", label: "收货人", hint: "至少 2 个字符" },
  { id: "f-phone", key: "phone", label: "手机号", hint: "11 位大陆手机号，1 开头第二位 3–9" },
  { id: "f-province", key: "province", label: "省份", hint: "决定是否偏远地区加收" },
  { id: "f-city", key: "city", label: "城市", hint: "必填" },
  { id: "f-detail", key: "detail", label: "详细地址", hint: "街道门牌，至少 5 个字符" },
  { id: "f-postal", key: "postal", label: "邮编（选填）", hint: "填写时为 6 位数字" },
];

function validateAddress(a) {
  const errs = [];
  if (!a.name || a.name.trim().length < 2) errs.push({ field: "f-name", msg: "请填写收货人（至少 2 个字符）" });
  if (!/^1[3-9]\d{9}$/.test(a.phone || "")) errs.push({ field: "f-phone", msg: "请填写正确的 11 位手机号" });
  if (!a.province) errs.push({ field: "f-province", msg: "请选择省份" });
  if (!a.city || a.city.trim().length < 2) errs.push({ field: "f-city", msg: "请填写城市" });
  if (!a.detail || a.detail.trim().length < 5) errs.push({ field: "f-detail", msg: "请填写详细地址（至少 5 个字符）" });
  if (a.postal && !/^\d{6}$/.test(a.postal)) errs.push({ field: "f-postal", msg: "邮编应为 6 位数字" });
  return errs;
}

function viewCheckout() {
  if (cleanCart(state.cart).length === 0) { location.hash = "#/cart"; return document.createElement("div"); }
  const wrap = document.createElement("div");
  wrap.className = "container";

  function summaryHtml() {
    const r = calc();
    return `<h2>订单摘要</h2>
        <div id="ck-lines">${r.lines.map((l) => `<div class="sum-row"><span class="label">${esc(l.name)} <small>${esc(l.variantLabel)} × ${l.qty}</small></span><span class="value">${fmt(l.lineAfter)}</span></div>`).join("")}</div>
        <hr style="border:0;border-top:1px solid var(--color-border);margin:8px 0">
        <div id="ck-breakdown">${breakdown(r, "ck-")}</div>
        <button class="btn btn-accent" type="button" data-testid="submit-order" style="width:100%;margin-top:16px">提交订单</button>
        <p class="muted" style="font-size:12px;margin-top:8px">这是演示店铺，不会真实扣款与发货</p>`;
  }

  wrap.innerHTML = `
    <div class="steps" aria-label="结算步骤"><span>购物车</span><span aria-hidden="true">→</span><span class="on" aria-current="step">填写收货</span><span aria-hidden="true">→</span><span>完成</span></div>
    <h1 class="page-title">结算</h1>
    <div class="cart-layout">
      <section class="panel" aria-label="收货信息">
        <div data-testid="error-host"></div>
        <form data-testid="checkout-form" novalidate>
          <div class="form-field">
            <label for="f-name">收货人</label>
            <input id="f-name" name="name" type="text" autocomplete="name" aria-describedby="hint-f-name" value="${esc(state.address ? state.address.name : "")}">
            <span class="hint" id="hint-f-name">至少 2 个字符</span>
          </div>
          <div class="form-field">
            <label for="f-phone">手机号</label>
            <input id="f-phone" name="phone" type="tel" inputmode="numeric" autocomplete="tel" aria-describedby="hint-f-phone" value="${esc(state.address ? state.address.phone : "")}">
            <span class="hint" id="hint-f-phone">11 位大陆手机号，1 开头第二位 3–9</span>
          </div>
          <div class="form-field">
            <label for="f-province">省份</label>
            <select id="f-province" name="province" aria-describedby="hint-f-province">
              <option value="">请选择省份</option>
              ${PROVINCES.map((p) => `<option value="${p}" ${state.province === p ? "selected" : ""}>${p}</option>`).join("")}
            </select>
            <span class="hint" id="hint-f-province">决定是否偏远地区加收（新疆/西藏/青海/宁夏/内蒙古/甘肃/海南）</span>
          </div>
          <div class="form-field">
            <label for="f-city">城市</label>
            <input id="f-city" name="city" type="text" autocomplete="address-level2" value="${esc(state.address ? state.address.city : "")}">
          </div>
          <div class="form-field">
            <label for="f-detail">详细地址</label>
            <input id="f-detail" name="detail" type="text" autocomplete="street-address" aria-describedby="hint-f-detail" value="${esc(state.address ? state.address.detail : "")}">
            <span class="hint" id="hint-f-detail">街道门牌，至少 5 个字符</span>
          </div>
          <div class="form-field">
            <label for="f-postal">邮编（选填）</label>
            <input id="f-postal" name="postal" type="text" inputmode="numeric" autocomplete="postal-code" value="${esc(state.address ? state.address.postal : "")}">
          </div>
          <fieldset class="form-field" style="border:0;padding:0;margin:0 0 16px">
            <legend style="font-size:14px;font-weight:600;margin-bottom:8px">配送方式</legend>
            <div class="radio-row">
              <label class="radio-card"><input type="radio" name="method" value="standard" data-testid="method-standard" ${state.method !== "express" ? "checked" : ""}> 标准配送（¥8，满 ¥199 免）</label>
              <label class="radio-card"><input type="radio" name="method" value="express" data-testid="method-express" ${state.method === "express" ? "checked" : ""}> 加急配送（¥20）</label>
            </div>
          </fieldset>
          <div class="form-field">
            <label for="ck-member">会员等级</label>
            <select id="ck-member" data-testid="ck-member">
              ${rules.member_tiers.map((m) => `<option value="${m.code}" ${state.member === m.code ? "selected" : ""}>${esc(m.label)}（${m.pct}%）</option>`).join("")}
            </select>
          </div>
        </form>
      </section>
      <aside class="panel summary" id="ck-summary" aria-label="订单摘要">${summaryHtml()}</aside>
    </div>`;

  const $ = (sel) => wrap.querySelector(sel);
  const form = $("[data-testid=checkout-form]");
  const collect = () => ({
    name: form.querySelector("#f-name").value.trim(),
    phone: form.querySelector("#f-phone").value.trim(),
    province: form.querySelector("#f-province").value,
    city: form.querySelector("#f-city").value.trim(),
    detail: form.querySelector("#f-detail").value.trim(),
    postal: form.querySelector("#f-postal").value.trim(),
    method: form.querySelector("input[name=method]:checked")?.value || "standard",
  });

  // 只更新右侧摘要，不重建表单（避免丢失焦点/输入）
  function refreshSummary() {
    const r = calc();
    const lines = document.getElementById("ck-lines");
    const bd = document.getElementById("ck-breakdown");
    if (lines) lines.innerHTML = r.lines.map((l) => `<div class="sum-row"><span class="label">${esc(l.name)} <small>${esc(l.variantLabel)} × ${l.qty}</small></span><span class="value">${fmt(l.lineAfter)}</span></div>`).join("");
    if (bd) bd.innerHTML = breakdown(r, "ck-");
  }

  wrap.addEventListener("change", () => {
    const a = collect();
    state.method = a.method;
    state.province = a.province;
    state.member = form.querySelector("#ck-member").value;
    state.address = a;
    saveState();
    refreshSummary();
  });

  wrap.addEventListener("click", (e) => {
    if (e.target.closest("[data-testid=submit-order]")) submit();
  });

  function submit() {
    const a = collect();
    state.method = a.method; state.province = a.province; state.address = a; state.member = form.querySelector("#ck-member").value;
    saveState();
    const errs = validateAddress(a);
    const host = $("[data-testid=error-host]");
    FIELDS.forEach((f) => {
      const el = wrap.querySelector("#" + f.id);
      el.removeAttribute("aria-invalid");
      const old = wrap.querySelector(`[data-testid=err-${f.key}]`);
      if (old) old.remove();
      el.setAttribute("aria-describedby", "hint-" + f.id);
    });
    if (errs.length) {
      host.innerHTML = `<div class="error-summary" role="alert" tabindex="-1" data-testid="error-summary">
        <h2>有 ${errs.length} 项需要修正</h2>
        <ul>${errs.map((e) => `<li><a href="#${e.field}" data-field="${e.field}">${esc(e.msg)}</a></li>`).join("")}</ul>
      </div>`;
      errs.forEach((e) => {
        const el = wrap.querySelector("#" + e.field);
        el.setAttribute("aria-invalid", "true");
        el.setAttribute("aria-describedby", "hint-" + e.field + " err-" + e.field);
        const p = document.createElement("p");
        p.className = "field-error";
        p.id = "err-" + e.field;
        p.dataset.testid = "err-" + e.field.slice(2);
        p.textContent = e.msg;
        el.closest(".form-field").appendChild(p);
      });
      host.querySelectorAll(".error-summary a").forEach((link) => link.addEventListener("click", (ev) => {
        ev.preventDefault();
        const target = wrap.querySelector("#" + link.dataset.field);
        if (target) target.focus();
      }));
      const first = wrap.querySelector("#" + errs[0].field);
      if (first) first.focus();
      return;
    }
    const order = createOrder(a);
    go("#/order/" + order.id);
  }
  return wrap;
}

function createOrder(a) {
  const r = calc();
  const now = new Date();
  const pad = (n) => String(n).padStart(2, "0");
  const id = "TW-" + now.getFullYear() + pad(now.getMonth() + 1) + pad(now.getDate()) + "-" + Math.random().toString(36).slice(2, 6).toUpperCase();
  const order = {
    id, createdAt: now.toISOString(),
    address: { ...a, phone: a.phone.slice(0, 3) + "****" + a.phone.slice(7) },
    lines: r.lines, subtotalBase: r.subtotalBase, tierOffTotal: r.tierOffTotal, campaignOffTotal: r.campaignOffTotal,
    couponOff: r.couponOff, coupon: r.coupon, memberTier: r.memberTier, memberOff: r.memberOff,
    shipping: r.shipping, taxTotal: r.taxTotal, total: r.total, campaigns: r.campaigns,
  };
  try { localStorage.setItem(ORDER_KEY, JSON.stringify(order)); } catch (e) { /* ignore */ }
  state.cart = []; state.coupon = ""; saveState();
  syncBadge();
  return order;
}

function viewOrder(route) {
  let o = null;
  try { o = JSON.parse(localStorage.getItem(ORDER_KEY) || "null"); } catch (e) { o = null; }
  if (!o || o.id !== route.id) return view404("未找到该订单（订单只保存在本机浏览器）");
  const wrap = document.createElement("div");
  wrap.className = "container order-box";
  wrap.innerHTML = `
    <h1 data-testid="order-title">订单已提交</h1>
    <p>订单号：<span class="order-id" data-testid="order-id">${esc(o.id)}</span></p>
    <p class="muted">这是演示店铺，不会真实扣款与发货</p>
    <div class="panel" style="margin:16px 0">
      <h2 style="font-size:18px;margin:0 0 8px">收货信息</h2>
      <p style="margin:0">${esc(o.address.name)} · ${esc(o.address.phone)}<br>${esc(o.address.province)} ${esc(o.address.city)} ${esc(o.address.detail)}</p>
      <p class="muted" style="margin:8px 0 0">配送方式：${o.shipping.method === "express" ? "加急配送" : "标准配送"}${o.shipping.remote ? "（偏远地区）" : ""}</p>
    </div>
    <div class="panel" data-testid="order-lines">
      ${o.lines.map((l) => `<div class="sum-row"><span class="label">${esc(l.name)} <small>${esc(l.variantLabel)} × ${l.qty}</small></span><span class="value">${fmt(l.lineAfter)}</span></div>`).join("")}
    </div>
    <div class="panel" style="margin-top:16px">
      <div class="sum-row" data-testid="order-subtotal" data-cents="${o.subtotalBase}"><span class="label">商品小计</span><span class="value">${fmt(o.subtotalBase)}</span></div>
      <div class="sum-row off"><span class="label">阶梯价优惠</span><span class="value" data-testid="order-tier" data-cents="${o.tierOffTotal}">−${fmt(o.tierOffTotal)}</span></div>
      <div class="sum-row off"><span class="label">品类满减</span><span class="value" data-testid="order-campaign" data-cents="${o.campaignOffTotal}">−${fmt(o.campaignOffTotal)}</span></div>
      <div class="sum-row off"><span class="label">优惠券</span><span class="value" data-testid="order-coupon" data-cents="${o.couponOff}">−${fmt(o.couponOff)}</span></div>
      <div class="sum-row off"><span class="label">会员折扣（${esc(o.memberTier.label)} ${o.memberTier.pct}%）</span><span class="value" data-testid="order-member" data-cents="${o.memberOff}">−${fmt(o.memberOff)}</span></div>
      <div class="sum-row"><span class="label">运费</span><span class="value" data-testid="order-shipping" data-cents="${o.shipping.amount}">${fmt(o.shipping.amount)}</span></div>
      <div class="sum-row"><span class="label">税费</span><span class="value" data-testid="order-tax" data-cents="${o.taxTotal}">${fmt(o.taxTotal)}</span></div>
      <div class="sum-row total"><span class="label">应付合计</span><span class="value" data-testid="order-total" data-cents="${o.total}">${fmt(o.total)}</span></div>
    </div>
    <p style="margin-top:24px"><a class="btn btn-primary" href="#/">继续逛逛</a></p>`;
  return wrap;
}

function view404(msg) {
  const d = document.createElement("div");
  d.className = "container not-found";
  d.innerHTML = `<h1 class="page-title">页面不存在</h1><p class="muted" data-testid="not-found">${esc(msg || "没有这个页面")}</p><p><a class="btn btn-primary" href="#/">回到首页</a></p>`;
  return d;
}

/* ---------------- 迷你购物车（对话框 + 焦点陷阱） ---------------- */
function openDrawer() {
  if (drawer) return;
  const opener = document.querySelector("[data-testid=mini-cart-open]");
  const backdrop = document.createElement("div");
  backdrop.className = "drawer-backdrop";
  backdrop.dataset.testid = "drawer-backdrop";
  const d = document.createElement("div");
  d.className = "drawer";
  d.setAttribute("role", "dialog");
  d.setAttribute("aria-modal", "true");
  d.setAttribute("aria-labelledby", "drawer-title");
  d.dataset.testid = "mini-cart";
  d.innerHTML = `<div class="drawer-head"><h2 id="drawer-title">购物车</h2><button type="button" class="icon-btn" data-testid="mini-cart-close" aria-label="关闭购物车">✕</button></div><div data-testid="drawer-body"></div>`;
  document.body.appendChild(backdrop);
  document.body.appendChild(d);
  drawer = { d, backdrop, opener };
  backdrop.addEventListener("click", closeDrawer);
  d.querySelector("[data-testid=mini-cart-close]").addEventListener("click", closeDrawer);
  d.addEventListener("keydown", trapKey);
  renderDrawerBody();
  d.querySelector("[data-testid=mini-cart-close]").focus();
}

function renderDrawerBody() {
  if (!drawer) return;
  const r = calc();
  const body = drawer.d.querySelector("[data-testid=drawer-body]");
  if (r.lines.length === 0) {
    body.innerHTML = `<p class="muted">购物车还是空的，去看看今天上新</p><a class="btn btn-primary" href="#/" data-testid="drawer-shop">去逛逛</a>`;
  } else {
    body.innerHTML = `
      ${r.lines.map((l) => `<div class="drawer-line"><span>${esc(l.name)} · ${esc(l.variantLabel)} × ${l.qty}</span><span>${fmt(l.lineAfter)}</span></div>`).join("")}
      <div class="drawer-foot">
        <div class="sum-row total"><span class="label">应付合计</span><span class="value" data-testid="drawer-total" data-cents="${r.total}">${fmt(r.total)}</span></div>
        <a class="btn btn-primary" href="#/cart" data-testid="drawer-to-cart">查看购物车</a>
        <a class="btn btn-ghost" href="#/checkout" data-testid="drawer-to-checkout">去结算</a>
      </div>`;
  }
}

function trapKey(e) {
  if (e.key === "Escape") { e.preventDefault(); closeDrawer(); return; }
  if (e.key !== "Tab") return;
  const focusables = [...drawer.d.querySelectorAll('a[href], button:not([disabled]), input, select, [tabindex]:not([tabindex="-1"])')];
  if (!focusables.length) return;
  const first = focusables[0], last = focusables[focusables.length - 1];
  if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
  else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
}

function closeDrawer() {
  if (!drawer) return;
  const { d, backdrop, opener } = drawer;
  d.remove(); backdrop.remove();
  drawer = null;
  if (opener) opener.focus();
}

/* ---------------- 渲染调度 ---------------- */
function render() {
  const route = parseRoute();
  const main = document.getElementById("main");
  let node;
  let section = null;
  if (route.name === "home") { node = viewHome(); section = "home"; }
  else if (route.name === "category") { node = viewCategory(route); section = route.cat; }
  else if (route.name === "product") { node = viewProduct(route); const pp = idx.bySlug.get(route.slug); section = pp ? pp.category : null; }
  else if (route.name === "cart") node = viewCart();
  else if (route.name === "checkout") node = viewCheckout();
  else if (route.name === "order") node = viewOrder(route);
  else node = view404("没有这个页面");

  if (typeof node === "string") main.innerHTML = node;
  else main.replaceChildren(node);
  if (route.name === "category") bindCategory(main, route);
  setNav(section);
  document.title = `${PAGES_TITLE[route.name === "404" ? "notfound" : route.name]} · ${BRAND}`;
  const key = location.hash || "#/";
  if (lastRouteKey !== null && key !== lastRouteKey) {
    window.scrollTo(0, 0);
    main.focus({ preventScroll: true });
  }
  lastRouteKey = key;
}

function rerender() {
  const route = parseRoute();
  const main = document.getElementById("main");
  const active = document.activeElement;
  let focusSel = null;
  if (active && active.dataset && active.dataset.testid) focusSel = `[data-testid="${active.dataset.testid}"]`;
  if (active && active.id) focusSel = "#" + active.id;
  render();
  if (focusSel) {
    const el = main.querySelector(focusSel);
    if (el && !el.disabled) el.focus({ preventScroll: true });
  }
}

/* ---------------- 启动 ---------------- */
async function boot() {
  const [c, r] = await Promise.all([
    fetch("./data/catalog.json").then((x) => x.json()),
    fetch("./data/pricing_rules.json").then((x) => x.json()),
  ]);
  catalog = c; rules = r; idx = indexCatalog(c);
  state.cart = cleanCart(state.cart);
  saveState();
  renderShell();
  render();
  window.addEventListener("hashchange", () => { render(); });
  document.addEventListener("keydown", (e) => {
    const nav = document.getElementById("primary-nav");
    if (e.key === "Escape" && nav && nav.classList.contains("open")) {
      nav.classList.remove("open");
      document.querySelector("[data-testid=nav-toggle]").setAttribute("aria-expanded", "false");
      document.querySelector("[data-testid=nav-toggle]").focus();
    }
  });
}
boot().catch((e) => {
  document.getElementById("main").innerHTML = `<div class="container"><p role="alert">加载失败：${esc(e.message)}。请通过 http 服务器访问（python3 -m http.server）。</p></div>`;
});
