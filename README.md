# 题目 #00018｜电商店铺 · Visual Coding 网站开发 · 困难（晨汐器物 TIDEWARE）

ClawHunt 任务 #8297 的交付仓库：一道「电商店铺 × Visual Coding 网站开发 × 困难」创意编程题。

- 题目本体（原始需求 / 输入素材 / 参考成品 / rubric / 自动校验）全部在 [`task/`](task/) 目录。
- 快速入口：[`task/README.md`](task/README.md)（原始需求 + 两轮改版 + 口径）、[`task/rubric.md`](task/rubric.md)、[`task/checks/verification.txt`](task/checks/verification.txt)（校验记录）。
- 参考成品零构建：`cd task/reference && python3 serve.py 8000`，终端会打印本机访问地址（默认端口 8000），把它粘贴到浏览器打开即可（须走 http；`file://` 下 fetch JSON 会被浏览器拦）。
- 自动校验：`cd task && python3 -m pip install -r checks/requirements.txt`，然后 `python3 checks/verify.py`（需 Python 3.9+、playwright 包、本机 Google Chrome；这步只是校验脚本的依赖，参考成品本身零依赖、零构建）。
- 需求条目与 rubric、自动校验项的逐条对应表见 [`task/README.md`](task/README.md) 第九节；客户 5 条验收标准的证据表见第十节。

全部数据与素材为合成原创；代码 MIT，内容 CC-BY-4.0（见 `task/LICENSE`、`task/SOURCES.md`）。
