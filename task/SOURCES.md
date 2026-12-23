# 来源与授权（SOURCES）

**一句话**：本题目（原始需求文本、输入素材、参考成品代码、rubric、校验脚本、线框与商品插图）**全部原创、全部合成**，不含任何真实客户数据、真实商户信息、第三方图库/字体文件或付费素材；授权覆盖 AI 模型训练与评测并允许改写。

## 逐件来源

| 文件 / 目录 | 内容 | 作者 / 生成方式 | 许可证 | 备注 |
|---|---|---|---|---|
| `README.md` | 原始需求（真实委托口吻 + 两轮改版 + 口径 + 验收条目） | 原创文本 | CC-BY-4.0 | 品牌「晨汐器物 TIDEWARE」为虚构，与任何真实商标无关 |
| `inputs/catalog.json` | 8 个商品 / 25 个 SKU / 分类 / 规格 / 库存 | `inputs/make_assets.py` 中以 Python 字面量手工编写后生成 | CC-BY-4.0 | 价格、库存、评分均为合成占位值；风味与参数为通用描述，不构成真实商品宣称 |
| `inputs/pricing_rules.json` | 价格契约（阶梯价、品类满减、券、会员、运费、税费、舍入） | 原创规则 | CC-BY-4.0 | 规则为本题自定，非任何真实平台促销条款 |
| `inputs/design-tokens.json` | 设计令牌（颜色、字号、间距、断点、网格） | 原创 | CC-BY-4.0 | 颜色对比度按 WCAG AA 自查（主色 #2F5D50 on #FFFFFF = 7.49:1） |
| `inputs/fixtures.json` | 合成地址 4 条 + 非法地址 3 条 + 金额夹具 8 组 | 原创合成数据 | CC-BY-4.0 | 姓名、手机号（13800138000 等）均为经典占位号，不对应真实个人 |
| `inputs/copy-deck.md` | 文案表 | 原创 | CC-BY-4.0 | 不含绝对化用语 |
| `inputs/wireframes/*.svg` | 首页 / 详情 / 结算三张线框参考图 | `inputs/make_assets.py` 脚本生成（矢量） | CC-BY-4.0 | 自绘，无外部素材 |
| `inputs/make_assets.py` | 素材生成脚本 | 原创代码 | MIT | 可复跑：`python3 inputs/make_assets.py` |
| `reference/**`（代码） | 参考成品（HTML/CSS/原生 JS 模块 + 静态服务器） | 原创代码 | MIT | 零第三方运行时依赖；CSS 字体栈只引用系统字体名，**未打包任何字体文件** |
| `reference/assets/img/*.svg` | 8 张商品插图 | `inputs/make_assets.py` 脚本生成（SVG 形状 + 文字） | CC-BY-4.0 | 自绘，无外部图片 |
| `rubric.md` | 验收 rubric（视觉/功能/定量/负例） | 原创文本，阈值取自参考成品实测 | CC-BY-4.0 | — |
| `checks/verify.py`、`checks/pricing_ref.py`、`checks/pngutil.py`、`checks/negative.py` | 自动校验脚本（含独立 Python 价算器与纯标准库 PNG 解码） | 原创代码 | MIT | — |
| `checks/golden/*.png` | 12 张视觉基线截图 | 参考成品在本机 Chrome 159 无头模式下的整页截图 | CC-BY-4.0 | 由 `python3 checks/verify.py --write-golden` 复现（同版本浏览器像素一致） |
| `meta.json` | 题号、场景、题型、文件清单与 sha256 | 脚本生成 | CC0-1.0 | — |

## 第三方组件（只在验收阶段用到，不在题目交付物内）

| 组件 | 用途 | 许可证 | 是否随题目分发 |
|---|---|---|---|
| Google Chrome（本机 159.0.8154.113） | 无头运行参考成品、截图基线、功能操作 | 专有（仅本地验收工具） | 否 |
| Playwright for Python 1.60 | 驱动本机 Chrome 做 DOM 断言与截图 | Apache-2.0 | 否（只写进校验脚本的依赖说明） |
| Python 标准库 | 静态服务器、PNG 解码、独立价算器 | PSF-2.0 | 否 |

## 合成数据与隐私声明

- 无真实客户数据：所有商品、价格、库存、订单、姓名、手机号、地址都是脚本里写死的合成值。
- 参考成品不发起任何网络请求（无外链、无统计、无支付接口）；表单内容只写入浏览器 `localStorage`，手机号在订单页显示时做掩码（`138****8000`）。
- 不包含真实支付机构、快递公司、真实品牌名称。

## 可复现

```bash
cd task
python3 inputs/make_assets.py     # 重新生成 inputs / reference 数据与插图（确定性输出）
python3 checks/verify.py          # 重新跑全部校验（得到 checks/report.json 与 verification.txt）
python3 checks/negative.py        # 负例校验（得到 checks/negative.json）
```
