# 验收 rubric｜#00018 电商店铺 · Visual Coding 网站开发 · 困难

> 每条都是**是/否**可判定的。阈值取自参考成品 `reference/` 的实测值（2026-12-23，macOS + Google Chrome 159 无头模式，1280/768/360 三档视口，`prefers-reduced-motion: reduce`），
> 自动校验命令：`cd task && python3 checks/verify.py`（逐项结果见 `checks/report.json` 与 `checks/verification.txt`）。

## A. 视觉（Visual）——观测方式：无头 Chromium 整页截图 + 计算样式/像素比对

| 编号 | 判据 | 观测方式 | 阈值（取参考成品实测） | 通过=是 |
|---|---|---|---|---|
| V-01 | 首页 4 张推荐卡在 1280 视口排成 4 列、768 排 2 列、360 排 1 列 | `getComputedStyle` 读 `grid-template-columns` 列数 | 列数 = 4 / 2 / 1，误差 0 | ☐ |
| V-02 | 主视觉区：深绿底、白字、主标题 40px、两按钮 | 计算样式 + 截图比对 | `.hero` 背景 = `rgb(47,93,80)`；`h1` 字号 40px；按钮 2 个 | ☐ |
| V-03 | 页面容器最大宽度 1200px，Header 高 64px | 计算样式 | `max-width:1200px`；高度 64px（±0.6px） | ☐ |
| V-04 | 商品卡 4 张套（首页/PDP 相关推荐）与基线一致 | `checks/golden/home-*.png`、`pdp-*.png` 与当前截图逐像素比对 | 不一致像素占比 ≤ 0.2%（单通道差值阈值 8/255，容忍抗锯齿） | ☐ |
| V-05 | 购物车、结算页版式与基线一致 | `checks/golden/cart-*.png`、`checkout-*.png` 像素比对 | 不一致像素占比 ≤ 0.2%；整页高度与基线一致 | ☐ |
| V-06 | 三档视口无横向溢出 | `document.documentElement.scrollWidth <= innerWidth` | 三档均成立（0 溢出） | ☐ |
| V-07 | 字号/间距来自设计令牌 | `inputs/design-tokens.json` 对照 CSS 变量 | 正文 16px；`--space-*` 8 档、`--radius-*` 4 档齐全 | ☐ |
| V-08 | 视觉层级：价格用警示色且 ≥20px，主按钮为陶土橙 | 计算样式 | `.price` 颜色 `#B3261E`、字号 ≥20px；加购/提交按钮背景 `#A94D26` | ☐ |

## B. 功能（Functional）——观测方式：无头 Chromium 脚本化操作序列 + DOM 断言

| 编号 | 判据 | 观测方式 | 阈值 | 通过=是 |
|---|---|---|---|---|
| F-01 | 首页：主标题文案、4 张推荐卡、3 个品类入口、唯一 `h1` | DOM 计数与文本 | 4 / 3 / 1 完全相等 | ☐ |
| F-02 | 分类页排序（推荐/价升/价降）与筛选写入 URL 查询串，刷新/分享后保持 | 操作 `[data-testid=sort]` 后读 `location.hash` 与卡片顺序 | 2 件商品；价降 = 云岭→晨汐拼配，价升相反 | ☐ |
| F-03 | 筛选到空集显示空态 + 「清除筛选」可恢复 | `#/c/gear?max=50` → 空态；点按钮回到 4 件 | 结果数文案「0 件商品」；恢复后 4 件且 hash=`#/c/gear` | ☐ |
| F-04 | 详情页变体联动：换规格/颜色价格随之变化，缺货规格禁用加购并给出缺货提示 | 点选颜色/规格后读 `pdp-price[data-cents]` 与按钮 disabled | 26800 → 29800；墨黑 800ml 禁用且提示「缺货」；雾白 800ml 恢复「现货 6 件」 | ☐ |
| F-05 | 颜色单选组键盘可用：Tab 只停选中项，方向键切换并保持焦点 | `focus` + `ArrowRight/ArrowLeft` 后读 `aria-checked` 与 `activeElement` | 右移到墨黑、左移回雾白；`tabindex` 选中项为 0、其余 -1 | ☐ |
| F-06 | 数量步进器上限 = min(10, 库存)，到顶按钮禁用，手输越界被夹回 | 连点「＋」至禁用；填 99 失焦 | 上限 6（雾白 800ml 库存 6）；值 = 6 | ☐ |
| F-07 | 加购后角标累加，刷新不丢（localStorage），抽屉合计 = 契约现算 | 加购 2 件 → 刷新 → 打开抽屉读 `drawer-total[data-cents]` | 角标 2；合计 54150 分（= ¥541.50） | ☐ |
| F-08 | 迷你购物车是模态对话框：Tab 焦点锁在框内，Esc 关闭并把焦点还给打开按钮 | 连按 6 次 Tab 检查 `activeElement` 是否仍在框内；Esc 后读焦点 | 6/6 留在框内；关闭后焦点 = `mini-cart-open` | ☐ |
| F-09 | 购物车改数量/移除后金额立即重算 | 改行数量后读 `sum-total[data-cents]` | 与契约现算值逐分相等（C8 改数量后 = 契约值）；行数 4 → 3 | ☐ |
| F-10 | 清空后显示空态 | 逐行移除 | `cart-empty` 出现 | ☐ |
| F-11 | 券状态机：未达门槛 / 不存在 / 大小写空格容错 / FREESHIP 遇加急 | 输入不同券码读 `coupon-message` 与 `sum-coupon[data-cents]` | 三种提示互不相同；未生效时优惠 = 0；加急时 FREESHIP 优惠 0 且运费 = 4500 分 | ☐ |
| F-12 | 结算空表单提交：错误摘要 5 项、手机号 `aria-invalid=true`、焦点到第一处错误 | 点提交后读摘要条数、`aria-invalid`、`activeElement` | 5 项；`true`；焦点 = `f-name` | ☐ |
| F-13 | 错误摘要链接可把焦点送到对应字段 | 点摘要里「手机号」链接 | 焦点 = `f-phone` | ☐ |
| F-14 | 格式校验：非法手机号、4 位邮编各报一条 | 提交后读摘要文本 | 2 项且分别含「手机号」「邮编」 | ☐ |
| F-15 | 通过校验后生成订单：订单页合计 = 购物车合计 = 契约值；购物车清空；订单号 `TW-` 开头 | 提交 → 读 `order-total[data-cents]`、`order-id`、角标 | 102340 分（C2）；角标 0；订单号 `TW-…` | ☐ |
| F-16 | 订单页刷新仍在（深链可回读） | `reload()` 后读订单号 | 与提交后一致 | ☐ |
| F-17 | 深链：`#/p/山脊滤杯` 直接打开；未知路由给 404；窄屏汉堡菜单开合、Esc 关闭 | 直接 goto + 读 `not-found` 与 `aria-expanded` | 标题正确；404 计数 1；开=true 关=false | ☐ |
| F-18 | 语义与无障碍：skip link 第 1 个可聚焦；地标齐；全部 img 有 alt；全部控件有 label；路由变更后标题更新且焦点进 `main` | Tab、DOM 断言、`document.title` | 全为 0 违规；`activeElement.id=main` | ☐ |
| F-19 | 对比度：主按钮文字 ≥ 4.5:1，正文 ≥ 7:1 | 计算样式取色算 WCAG 对比度 | 实测 5.56:1 / 16.02:1 | ☐ |

## C. 定量（Quantitative）——观测方式：以 `inputs/pricing_rules.json` 现算期望值，与页面 `data-cents` 逐分比对

容差 **0 分**（整数分运算，任何一分钱不一致即不通过）。8 个夹具用例（`inputs/fixtures.json` → `cart_cases`，由 `checks/pricing_ref.py` 现算）：

| 编号 | 场景 | 期望合计（分） | 通过=是 |
|---|---|---|---|
| Q-C1 | 单件、无折扣、标准运费（¥8） | 11874 | ☐ |
| Q-C2 | 阶梯价 + 器具满减 + NEW15 + 金卡 + 满额免邮 | 102340 | ☐ |
| Q-C3 | FREESHIP 低于免邮门槛（银卡） | 9745 | ☐ |
| Q-C4 | 偏远（新疆）+ 加急，FREESHIP 不生效 | 63704 | ☐ |
| Q-C5 | SPOON20 跨类目 + 银卡 | 47027 | ☐ |
| Q-C6 | NEW15 未达门槛（优惠 0、券状态=min_spend） | 9302 | ☐ |
| Q-C7 | 咖啡豆 3 件 9 折 + 满 150 减 15 | 25576 | ☐ |
| Q-C8 | 四行混合，税费按最大余数法分摊 | 70166 | ☐ |

| 编号 | 判据 | 观测方式 | 阈值 | 通过=是 |
|---|---|---|---|---|
| Q-01 | 8 行金额明细齐全且每行 `data-cents` 与期望一致 | 读 `sum-subtotal / sum-tier / sum-campaign / sum-coupon / sum-member / sum-shipping / sum-tax / sum-total` | 8×8 = 64 个数全部相等 | ☐ |
| Q-02 | 舍入规则：每步 half-up，汇总不二次舍入 | C2 的会员折扣 3759、税费 12119 对得上 | 差值 0 | ☐ |
| Q-03 | 税费分摊用最大余数法、余数相同给 SKU 字典序小者 | C8 的税费合计 7747 对得上 | 差值 0 | ☐ |
| Q-04 | 阶梯价只对 `tiered=true` 且按「同 SKU 行数量」取档 | C1（1 件）= 0；C2/C7/C8 逐分一致 | 差值 0 | ☐ |

## D. 题目本身的验收（交付给客户的 5 条）

| 编号 | 客户原文 | 证据 | 通过=是 |
|---|---|---|---|
| AC-01 | 一道完整的「电商店铺·Visual Coding 网站开发·困难」题：四部分齐全 | `README.md`（原始需求）+ `inputs/`（素材）+ `reference/`（参考成品）+ `rubric.md`（rubric）；`verify.py` A1–A3 | ☐ |
| AC-02 | 参考成品能在干净环境启动运行，与原始需求逐条对应 | `reference/README.md` + `verify.py` 功能/令牌/视觉全过（`checks/verification.txt`） | ☐ |
| AC-03 | rubric 对视觉、功能、定量结果各有可判定（是/否）条件 | 本文件 A/B/C 三张表，每条含观测方式 + 阈值 | ☐ |
| AC-04 | 附素材来源与授权说明（覆盖训练并允许改写） | `SOURCES.md` + `LICENSE`（MIT + CC-BY-4.0） | ☐ |
| AC-05 | 属指定场景与题型，不与其他单重复 | `meta.json`：`task_no=00018`、`scene=电商店铺`、`type=Visual Coding 网站开发`、`difficulty=hard` | ☐ |

## E. 负例（rubric 必须能区分对错）

`python3 checks/negative.py` 会复制参考成品并做 3 处定向破坏，逐项期望**判不通过**（结果写入 `checks/negative.json`）：

| 编号 | 破坏 | 期望失败的组 |
|---|---|---|
| N-1 | 把阶梯价折扣率改成 0（`pricing.js` 里阶梯表置空） | 定量 Q-C2 / Q-C7 / Q-C8 |
| N-2 | 删掉手机号校验（`validateAddress` 里跳过手机号） | 功能 F17 / F19 |
| N-3 | 改小卡片间距（`--space-4` 16px → 4px） | 视觉 V-04 / V-05 |

三条负例都被判不通过才是「rubric 可区分」= 是；任一条仍通过，说明对应 rubric 失效。
