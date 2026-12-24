# 参与贡献

谢谢你愿意帮忙！这套指导由 AI 辅助撰写，**没有人工逐篇审校**，所以读者的纠错和改进是它最需要的东西。

## 最快的方式

- **发现讲错了、讲得不清楚、链接失效**：在任何问题页底部点“报告问题”，会带着页面信息打开一个 [Issue](https://github.com/GeziP/openai-math-study/issues/new?template=correction.yml)。
- **你知道怎么讲得更好**：在问题页底部点“在 GitHub 上直接改”，编辑对应的源文件，GitHub 会替你建好分支和 PR。
- **论文本身的问题**（证明是否正确、Lean 覆盖范围）：这不归本站管，请看上游 [openai/math](https://github.com/openai/math)。

## 仓库里有什么

| 路径 | 内容 |
|---|---|
| `src/NN-*.txt` | 每个问题的学习指导，按学科分文件（纯文本块，见下） |
| `src/00-glossary-*.txt` | 词汇表条目（问题页里的“先备积木”会链到这里） |
| `src/18-primers.txt` | 每个学科的“它在研究什么”导读 |
| `src/roadmap.html` | 学习路线图（整页 HTML 片段；里面的数字写成 `{{n}}`、`{{count:13}}` 这样的占位符，构建时按数据现算，占位符列表见 `tools/build.py` 的 `roadmap_numbers`） |
| `labs_src/lab-<id>.html` | 互动实验的中间部分（HTML + 脚本） |
| `data/families.json`、`data/upstream.json` | 上游的家族与论文清单，由 `tools/sync_upstream.py` 生成，**不要手改** |
| `data/learning-graph.json` | 问题之间的学习关系，手工维护，构建时自动校验 |
| `docs/img/` | README 里的 4 张截图，和记录拍摄时数字的 `shots.json`，由 `tools/shots.py` 生成，**不要手改** |
| `tools/` | 生成器与检查脚本（只用 Python 标准库；检查公式需要 Node） |
| `assets/` | 样式、脚本、KaTeX（离线收录） |

## 改一个问题的指导

源文件是一块一块的纯文本，每块以 `## 编号` 开头，后面是 `字段: 内容`（一个字段写在一行里）：

```text
## 025
zh: 埃及分数要多短：任何分数都能写成 $O(\log\log b)$ 个单位分数
lv: 3
tl: 古埃及人只用 $1/2, 1/3, 1/7$ 这样的“单位分数”写分数；这里证明：……
ask: 在问什么，用大白话 + 一个小例子
ana: 打个比方（类比不严格时要写明）
need: @prime ;; @mod ;; 单位分数｜分子是 1 的分数，如 $1/7$
why: 结果是什么、为什么重要
how: （可选）证明的大方向
path: 初中高中｜…… ;; 大一大二｜…… ;; 大三大四｜…… ;; 研究生｜…… ;; 前沿｜……
kw: 埃及分数 Egyptian fraction, 连分数, 丢番图逼近
lab: egyptian
warn: （可选）这一页顶部要显示的醒目提醒，用于上游撤回/更正过的结果
```

- `lv` 是门槛：读懂**问题陈述**需要的数学水平（1 初高中 ～ 5 专家级），不是证明的难度。
- `need` 里 `@key` 引用词汇表条目；`术语｜解释` 是就地给出的解释；项与项之间用 ` ;; ` 隔开。
- `path` 用 `阶段｜内容` 的形式，同样用 ` ;; ` 隔开；`kw` 用逗号隔开，会生成搜索链接。
- 公式写 `$...$`（行内）或 `$$...$$`（行间），由 KaTeX 渲染。一个字段里的 `$` 必须成对。
- 字段内不要换行。` ;; ` 和 `｜` 是分隔符，只在 `need`、`path` 里按上面的方式使用，其他字段里避免出现。
- `ask`、`why`、`how` 比较长时可以分段：在段与段之间写 `¶`（每段会渲染成一个段落），不要真的换行。其他字段里不要出现 `¶`。

### 写作约定

1. **读者是零基础。** 先用一句不含术语的话讲清楚在问什么，再给例子，再上术语。
2. **不夸大。** 摘要宣称了什么就写“摘要宣称”，不要替论文背书；类比要写明“类比，不严格”。
3. **数学陈述要有依据。** 来自摘要、公认的教材结论或可靠来源；拿不准的写“据我所知”，别编。
4. **时间说法。** “至今”“目前”“近年”这类说法以页面底部的同步日期为准，尽量少用。
5. 上游撤回或更正了的结论，在对应块里加 `warn:`，页面会出现醒目提醒。

## 本地构建与预览

```bash
python tools/build.py --strict          # 生成 _site/；有任何警告都会失败
python tools/preview.py                 # 在 http://127.0.0.1:8770/openai-math-study/ 预览（模拟 GitHub Pages 的子路径；改了源文件却没重新构建，它会提醒）
python tools/check_site.py _site        # 检查链接、锚点、页面结构（含“链接/按钮里不能再套链接”）
node tools/check_math.js _site          # 把所有公式用 KaTeX 渲染一遍
python -m unittest discover -s tools -p "test_*.py"    # 单元测试
python tools/learning_graph.py data/learning-graph.json    # 校验学习关系
node tools/test_lab_math.js           # 互动实验公共数学函数测试
python tools/check_lab_scripts.py     # 检查所有实验内联脚本语法
python tools/shots.py                   # 重拍 README 截图（上游更新后才需要；要本机有 Chrome 或 Edge）
```

提交 PR 前请至少跑通 `build.py --strict`。CI 会再把上面的检查全部跑一遍。

## 新增学习关系

编辑 `data/learning-graph.json`，为问题页添加 `prereq`（先备）、`next`（下一步）或 `related`（相关）关系，并写清学习理由。每个节点保持 1～3 条关系；先备与下一步关系不能形成循环。改完运行 `python tools/learning_graph.py data/learning-graph.json`，再重新构建检查页面展示。

## 同步上游

上游 [openai/math](https://github.com/openai/math) 更新后，仓库会自动开一个带 `upstream-sync` 标签的 Issue，附上变更报告。处理步骤：

1. `python tools/sync_upstream.py` 更新 `data/`，读一遍报告；
2. 核对受影响的指导（报告末尾的“需要人工处理的导览（按文件）”已经按 `src/*.txt` 列好了）：标题或摘要变了要重新核对；论文被撤回的，在对应块加 `warn:`；新增的家族要写新的指导块（没写会有警告）；
3. 把 `README.md` 里手写的数字和上游提交号（“内容一览”那段）改成这次的值——`build.py --strict` 会检查，对不上就失败；
4. README 的截图上也印着这些数字：运行 `python tools/shots.py` 重拍（约半分钟，会顺手更新 `docs/img/shots.json`；构建时拿它判断截图有没有过期，问题总数、学科数或上游提交对不上就失败）；
5. `python tools/build.py --strict`，提交。

## 新增一个互动实验

1. 写 `labs_src/lab-<id>.html`：页面中间部分的 HTML 和脚本，可以用 `assets/lab.js` 里的 `Lab.*` 辅助函数（画布、滑块、下拉框等），照着现有实验改最省事。
2. 在 `tools/build.py` 的 `LAB_META` 里登记 `id: (标题, 图标, 一句话)`。
3. 在相关问题的指导块里加 `lab: <id>`。
4. 实验只演示很小规模的情形，帮助建立直觉，**不能代替证明**；页面上已经有统一的免责提示。
5. 照顾读屏软件和低视力的读者：控件用 `Lab.slider / select / number / text`（会自动把文字标签和控件关联起来），小标题用 `Lab.heading`；用作文字的颜色取 `--good-ink`、`--bad-ink`、`--muted` 这些主题变量，不要在浅色底上直接用 `--good`、`--bad`（对比度不够 4.5:1）。

## 许可

提交贡献即表示你同意按本仓库的许可发布：文字与图片 [CC BY 4.0](LICENSE-CONTENT)，代码 [MIT](LICENSE)。
