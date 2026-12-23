# 参考成品（reference/）— 怎么跑、怎么部署、结构

**零构建**：没有 npm、没有打包器、没有依赖安装。浏览器直接跑原生 ES Modules；把整个 `reference/` 目录放到任何静态托管（Nginx / OSS / GitHub Pages / `python3 -m http.server`）即可访问。

## 运行

```bash
cd reference
python3 serve.py 8000        # 等价于 python3 -m http.server 8000，带正确的 .js/.json/.svg MIME
# 终端会打印本机访问地址（默认端口 8000），把它粘贴到浏览器打开
```

> 必须走 http 协议（不要直接双击 index.html）：`file://` 下浏览器会拦截 `fetch('./data/*.json')` 与 ES Module。

## 目录

```
reference/
  index.html            单页外壳：skip link / header / main / footer / toast；挂载 js/app.js
  styles.css            设计令牌（CSS 变量）+ 布局 + 三档断点（<768 / ≥768 / ≥1280）
  js/pricing.js         价格引擎：纯函数，按 inputs/pricing_rules.json 契约算整单（整数分）
  js/app.js             hash 路由 + 全部视图（首页/分类/详情/购物车/结算/订单/404）+ 抽屉 + 表单校验 + a11y
  data/catalog.json     商品数据副本（与 inputs/catalog.json 字节一致）
  data/pricing_rules.json  价格规则副本（与 inputs/pricing_rules.json 字节一致）
  assets/img/*.svg      8 张商品插图（由 inputs/make_assets.py 生成）
  serve.py              零依赖静态服务器
```

## 路由（hash，刷新/直链均可）

| 路由 | 页面 | 备注 |
|---|---|---|
| `#/` | 首页 | hero、3 个品类入口、横幅、4 张推荐卡 |
| `#/c/:category` | 分类页 | 支持 `?sort=price_asc\|price_desc&instock=1&max=100`，可分享可刷新 |
| `#/p/:slug` | 商品详情 | 颜色 `role=radiogroup`（方向键）+ 规格 `role=radiogroup` + 数量步进器 |
| `#/cart` | 购物车 | 行编辑、券码、会员等级、8 行金额明细 |
| `#/checkout` | 结算 | 表单校验 + 错误摘要 + 订单摘要（随配送方式/省份/会员实时重算） |
| `#/order/:id` | 订单完成 | 订单只存本机 `localStorage.tw_last_order_v1`，刷新可回读 |
| 其它 | 404 | 有回首页按钮 |

## 本地状态（localStorage）

| key | 内容 | 自愈行为 |
|---|---|---|
| `tw_state_v1` | `{cart:[{sku,qty}], member, coupon, province, method, address}` | JSON 损坏回落默认值；未知 SKU 丢弃；数量夹到 `1..min(10, 库存)`；库存 0 的行清掉 |
| `tw_last_order_v1` | 最近一笔订单（含已掩码手机号） | 读取失败当无订单处理 |

## 价格引擎（`js/pricing.js`）

`priceCart({catalog, rules, lines, member, coupon, province, method})` 是纯函数（不读时钟、不用随机数），返回：

- `lines[]`：每行 `unit / lineBase / tierPct / tierOff / lineAfter / orderDiscountShare / discounted / taxRatePct / tax`
- 汇总：`subtotalBase / tierOffTotal / afterTier / campaigns[] / campaignOffTotal / afterCampaign / coupon{status,off,freeShipping,message} / afterCoupon / memberOff / merchandiseTotal / shipping{base,surcharge,amount} / taxTotal / total`

舍入一律 `roundHalfUp(x, pct) = Math.floor((x * pct + 50) / 100)`；订单级优惠（券 + 会员）按行占比用最大余数法分摊，余数相同给 SKU 字典序小的行；再按类目税率对每行折后金额计税。口径详见 `../inputs/pricing_rules.json` 与根目录 `README.md` 第三节。

## 自测

```bash
cd ..                                   # 回到 task/
python3 checks/pricing_ref.py           # 只用 Python 重算 8 个夹具用例（独立实现，用来对照 JS）
python3 checks/verify.py # 功能 + 定量 + 视觉 + 令牌全量校验（需 playwright + 本机 Chrome）
python3 checks/negative.py              # 负例：破坏后必须判不通过
```
