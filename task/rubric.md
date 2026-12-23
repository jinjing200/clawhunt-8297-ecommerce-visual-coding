# 验收 rubric｜#00018 电商店铺 · Visual Coding 网站开发 · 困难

> 每条都是**是/否**可判定的。**本文件的编号就是 `checks/report.json` 与 `checks/verification.txt` 里的自动校验项编号，一条对一条**（共 53 条：tree A1–A4、tokens D1–D6、functional F1–F23、quant Q-C1–Q-C8、visual V-<scene>-<viewport> 12 条），外加 3 条负例 N-1–N-3 与客户验收 AC-01–AC-05 的对应关系。
> 阈值取自参考成品实测（2026-12-23，macOS 26.6 + Google Chrome 159 无头模式，视口 360/768/1280，`prefers-reduced-motion: reduce`）。
> 自动校验命令：`cd task && python3 checks/verify.py`（逐项实测值见 `checks/report.json` 与 `checks/verification.txt`）。

## A. 视觉（Visual）——verify groups：`tokens`（6 条）+ `visual`（12 条）

### A-1 设计令牌与对比度（tokens，6 条）

| 编号 | 判据（是/否） | 观测方式 | 阈值（参考成品实测） | 通过=是 |
|---|---|---|---|---|
| D1 | 页面容器最大宽度 = 1200px | 1280 视口下 `getComputedStyle(.container).maxWidth` | 字符串等于 `1200px`（实测 1200px） | ☐ |
| D2 | Header 内容行高 = 64px | `[data-testid=header] .header-inner` 的 `getBoundingClientRect().height` | `abs(h − 64) < 0.6`（实测 64.0） | ☐ |
| D3 | 正文 16px 且主色 #2F5D50 | `getComputedStyle(document.body).fontSize`、`--color-primary` | `16px` 且 `#2f5d50`（不区分大小写） | ☐ |
| D4 | 主按钮最小高度 ≥ 44px | `.btn-primary` 的 `minHeight` | 数值 ≥ 44（实测 44px） | ☐ |
| D5 | 推荐网格列数 360 / 768 / 1280 视口 = 1 / 2 / 4 | `[data-testid=featured-grid]` 的 `gridTemplateColumns` 词数 | 三档精确相等（实测 `{"360":1,"768":2,"1280":4}`） | ☐ |
| D6 | 对比度：主按钮文字 ≥ 4.5:1、正文 ≥ 7:1 | 计算样式取 `color`/`backgroundColor` 算 WCAG 相对亮度比 | 实测 5.56:1（按钮）/ 16.02:1（正文），均达标 | ☐ |

### A-2 视觉基线（visual，12 条）

固定 4 个场景 × 3 档视口，整页截图与 `checks/golden/` 基线逐像素比对：

- 场景：`home` `#/`（空购物车）、`pdp` `#/p/mist-kettle-600`（空购物车）、`cart` `#/cart`（夹具 C2 状态）、`checkout` `#/checkout`（夹具 C2 状态）。
- 判定：整页高度必须与基线一致；单通道差值阈值 8/255；不一致像素占比 **≤ 0.20%**（`VISUAL_TOLERANCE = 0.002`）。参考成品最近一次实测 11 张 0.0000%、`V-checkout-360` 0.0038%（30 px，输入框光标所致，在容差内）；逐张实测值见 `checks/verification.txt`。

| 编号（4 场景 × 3 视口） | 判据（是/否） | 通过=是 |
|---|---|---|
| V-home-360 / V-home-768 / V-home-1280 | 首页截图与基线不一致像素占比 ≤ 0.20% 且高度一致 | ☐ |
| V-pdp-360 / V-pdp-768 / V-pdp-1280 | 详情页截图与基线不一致像素占比 ≤ 0.20% 且高度一致 | ☐ |
| V-cart-360 / V-cart-768 / V-cart-1280 | 购物车截图与基线不一致像素占比 ≤ 0.20% 且高度一致 | ☐ |
| V-checkout-360 / V-checkout-768 / V-checkout-1280 | 结算页截图与基线不一致像素占比 ≤ 0.20% 且高度一致 | ☐ |

## B. 功能（Functional）——verify group：`functional`（23 条）

| 编号 | 判据（是/否） | 观测方式（无头 Chrome 脚本化操作 + DOM 断言） | 阈值（参考成品实测） | 通过=是 |
|---|---|---|---|---|
| F1 | 首页：主标题文本 =「慢一点，喝好一点」、推荐卡 4 张、品类入口 3 个、`h1` 恰好 1 个 | `inner_text` + `locator.count` | 文本完全相等；4 / 3 / 1 | ☐ |
| F2 | 语义地标：`header` 1 个、`main#main` 1 个、`footer` 1 个 | DOM 计数 | 1 / 1 / 1 | ☐ |
| F3 | 第一个可聚焦元素是 skip link | 首次 `Tab` 后 `document.activeElement.className` 含 `skip-link` | 含 `skip-link` | ☐ |
| F4 | 点品类卡跳分类页后：标题更新且焦点移到 `main` | 点第 2 张 `[data-testid=category-card]`；读 `document.title` 与 `activeElement.id` | 标题以「商品列表」开头且与首页不同；`activeElement.id = main` | ☐ |
| F5 | 分类页计数文案正确；`sort=price_desc/price_asc` 改顺序并写入 URL hash | `goto #/c/beans`；`select_option([data-testid=sort])` | 计数「2 件商品」；价降 = `[yunling-ethiopia, roast-blend-no1]`；价升相反；hash 含 `sort=` | ☐ |
| F6 | 筛到空集显示空态；点「清除筛选」恢复 | `goto #/c/gear?max=50` → 点 `[data-testid=clear-filters]` | 结果数「0 件商品」；恢复后 4 张卡且 hash = `#/c/gear` | ☐ |
| F7 | 详情页变体联动：换规格/颜色价格随之变；缺货 SKU 禁用加购并提示缺货 | `goto #/p/mist-kettle-600`；点 800ml → 点 墨黑 → 切回 雾白 | 价格 26800 → 29800（墨黑 29800、切回 29800）；墨黑时按钮 `disabled` 且提示含「缺货」；雾白 800ml 恢复可加购且提示含「现货 6 件」 | ☐ |
| F8 | 颜色单选组 roving tabindex：→ 键把选中项移到下一项并保持焦点 | 聚焦选中项按 `ArrowRight` | `aria-checked` = 墨黑、`activeElement` = 墨黑、选中项 `tabindex = 0` | ☐ |
| F9 | 颜色单选组：← 键回到上一项 | 按 `ArrowLeft` | `aria-checked` 回到 雾白 | ☐ |
| F10 | 数量步进器上限 = min(10, 库存)，到上限按钮禁用 | 选 800ml 后连点 `[data-testid=qty-inc]` 至禁用 | 输入值 = 6 且 `qty-inc` 禁用（库存 6） | ☐ |
| F11 | 加购后角标累加；刷新不丢（localStorage）；抽屉合计 = 契约现算值 | 选 800ml、数量 2、加购 → `reload` → 打开迷你购物车读 `drawer-total[data-cents]` | 角标 = 2；`drawer-total` = `checks/pricing_ref.py` 现算值（60981 分） | ☐ |
| F12 | 迷你购物车是模态对话框：Tab 焦点锁在框内，Esc 关闭并把焦点还给打开按钮 | 打开后连按 6 次 Tab 逐次查 `closest([data-testid=mini-cart])`；按 Esc | 6/6 仍在框内；关闭后 `activeElement` = `mini-cart-open` | ☐ |
| F13 | 购物车改数量 / 移除后金额立即按契约重算 | 以夹具 C8 状态开 `#/cart`；`EM380-WH` 连点 2 次 `line-inc`；移除 `MK600-WH-600` | 初始 4 行；加点后 `sum-total` = 重算值（89253 分）；移除后 3 行 | ☐ |
| F14 | 逐行移除到空后显示空态 | 再移除余下 3 行 | `[data-testid=cart-empty]` 出现 1 次 | ☐ |
| F15 | 券提示：未达门槛 / 不存在两种提示互不相同；输入容忍大小写与首尾空格；未达门槛时优惠 = 0 | 单件 `RB200` + `NEW15`；输 `badcode`；输 `  new15 ` | 提示含「未达该券的使用门槛」；提示含「不存在」；`sum-coupon` 两次均为 0 | ☐ |
| F16 | `FREESHIP` 在加急配送下不生效并给专用提示；运费 = 加急 + 偏远加收 | 夹具：`YL500`×2 + `CC220-CL-2`×1，普通会员，`FREESHIP`，新疆，加急 | 提示含「仅用于标准配送」；券优惠 0；`sum-shipping` = 契约值 = 4500 分 | ☐ |
| F17 | 空表单提交：错误摘要 5 项、手机号 `aria-invalid=true`、焦点落首个出错字段 | 空表单点 `[data-testid=submit-order]` | 摘要 `li` 数 = 5；`#f-phone aria-invalid = true`；`activeElement.id = f-name` | ☐ |
| F18 | 错误摘要里的链接能把焦点送到对应字段 | 点摘要内 `a[data-field=f-phone]` | `activeElement.id = f-phone` | ☐ |
| F19 | 格式校验：非法手机号、4 位邮编各报一条 | 手机号 `12345`、邮编 `3100`，其余合法后提交 | 摘要 2 条，分别含「手机号」「邮编」 | ☐ |
| F20 | 通过校验后下单：订单页金额 = 契约值、购物车清空、订单号以 `TW-` 开头且可读 | 填齐（手机号 `13800138000`，邮编 `310012`，浙江）提交 | `order-total` = 102340（C2）；`order-id` 以 `TW-` 开头；角标 = 0 | ☐ |
| F21 | 订单页刷新后仍可回读 | `reload()` 后读 `order-id` | 与提交后一致 | ☐ |
| F22 | 深链直达详情；未知路由给 404；360 视口汉堡菜单开合、Esc 关闭 | 360 视口 `goto #/p/ridge-dripper-v2` → `goto #/nope` → `goto #/` 点 `nav-toggle`，再按 Esc | `pdp-title` = 「山脊滤杯 V2」；`not-found` 出现 1 次；`aria-expanded` 开 `true`、Esc 后 `false` 且 `#primary-nav` 不可见 | ☐ |
| F23 | 无障碍基础：所有 `img` 有 `alt`；所有表单控件有 label 关联 | 首页统计无 alt 的 `img`；结算页统计无 label 关联的 `input/select` | 均 = 0 | ☐ |

## C. 定量（Quantitative）——verify group：`quant`（8 条）

对 `inputs/fixtures.json` 的 8 组 `cart_cases`，每组的 **8 个金额读数**（`sum-subtotal / sum-tier / sum-campaign / sum-coupon / sum-member / sum-shipping / sum-tax / sum-total` 的 `data-cents`）必须与 `checks/pricing_ref.py` 独立现算结果**逐分相等，容差 0 分**（整数「分」运算，每步 half-up 舍入，汇总不二次舍入）。

| 编号 | 场景 | 期望合计（分） | 判据（是/否） | 通过=是 |
|---|---|---|---|---|
| Q-C1 | 单件、无折扣、标准运费（¥8） | 11874 | 8 个金额读数全等（容差 0） | ☐ |
| Q-C2 | 阶梯价 + 器具满减 + NEW15 + 金卡 + 满额免邮 | 102340 | 8 个金额读数全等（容差 0） | ☐ |
| Q-C3 | FREESHIP 低于免邮门槛（银卡） | 9745 | 8 个金额读数全等（容差 0） | ☐ |
| Q-C4 | 偏远（新疆）+ 加急，FREESHIP 不生效 | 63704 | 8 个金额读数全等（容差 0） | ☐ |
| Q-C5 | SPOON20 跨类目 + 银卡 | 47027 | 8 个金额读数全等（容差 0） | ☐ |
| Q-C6 | NEW15 未达门槛（优惠 0） | 9302 | 8 个金额读数全等（容差 0） | ☐ |
| Q-C7 | 咖啡豆 3 件 9 折 + 满 150 减 15 | 25576 | 8 个金额读数全等（容差 0） | ☐ |
| Q-C8 | 四行混合，税费按最大余数法分摊 | 70166 | 8 个金额读数全等（容差 0） | ☐ |

## D. 题目交付验收（verify group：`tree`，4 条；对应客户 5 条 AC）

| 编号 | 判据（是/否） | 观测方式 | 通过=是 |
|---|---|---|---|
| A1 | 四部分齐全：README（原始需求）、inputs/（素材）、reference/（参考成品）、rubric.md、checks/（校验）与 meta.json 等 29 个必需路径全部存在 | `checks/verify.py` 的 `REQUIRED` 清单逐路径 `os.path.exists` | `missing = []` | ☐ |
| A2 | `reference/data` 与 `inputs` 两份数据字节一致（防止漂移） | 两边 `catalog.json`、`pricing_rules.json` 的 sha256 比对 | 两个文件 sha256 均相等 | ☐ |
| A3 | `meta.json`：`task_no = 00018`、`scene = 电商店铺`，且 `files` 清单每个文件 sha256 对得上 | 重算 sha256 与清单逐项比对 | 清单非空且 `bad = []` | ☐ |
| A4 | 参考成品零外链资源（可离线/任意静态托管） | 扫 `reference/` 下 `.html/.css/.js` 不含 `http://`、`https://`、`//cdn`、`fonts.googleapis` | 命中为空 | ☐ |

客户 5 条验收标准与证据的对应：

| 客户条目 | 对应证据 | 通过=是 |
|---|---|---|
| AC-01 四部分齐全、一个目录/仓库 | 本仓 `task/` 目录 + A1–A3 | ☐ |
| AC-02 参考成品干净环境可运行、与原始需求逐条对应 | `python3 reference/serve.py 8000` 起服务；`python3 checks/verify.py` 53/53（D/F/Q/V 各组） | ☐ |
| AC-03 rubric 视觉/功能/定量各有是/否判据 | 本文件 A（D1–D6 + 12 张截图）/ B（F1–F23）/ C（Q-C1–Q-C8）；负例 N-1–N-3 全部判不通过 | ☐ |
| AC-04 素材来源与授权 | `SOURCES.md` 逐件来源 + `LICENSE`（代码 MIT、内容 CC-BY-4.0，覆盖 AI 训练与评测并允许改写） | ☐ |
| AC-05 场景与题型不重复 | `meta.json`：`task_no=00018`、`scene=电商店铺`、`type=Visual Coding 网站开发`、`difficulty=hard`、合成品牌 晨汐器物 TIDEWARE | ☐ |

## E. 负例（rubric 必须能区分对错）——`python3 checks/negative.py`

对参考成品做 3 处定向破坏，逐项期望**判不通过**（实际失败项写入 `checks/negative.json`）：

| 编号 | 破坏 | 期望失败项（实测命中的） | 通过=是 |
|---|---|---|---|
| N-1 | 阶梯价折扣率置 0（`pricing.js` 的 `tierPctFor` 恒返回 0） | 定量 Q-C2 / Q-C7 / Q-C8（实测还命中 Q-C4） | ☐ |
| N-2 | 删掉手机号校验（`app.js` 的 `validateAddress` 手机号条件恒假） | 功能 F17 / F19（实测还命中 F18） | ☐ |
| N-3 | 卡片间距改小（`styles.css` 的 `--space-4` 16px → 4px） | 视觉 12 张截图全部失败 | ☐ |

三条负例都被判不通过（`checks/negative.json` 的 `all_caught = true`）才是「rubric 可区分」= 是；任一条仍通过，说明对应 rubric 失效。
