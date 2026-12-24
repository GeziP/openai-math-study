# 内容质量与溯源试点报告

## 范围与方法

- 审校基线：`main` 工作树起点 `7a75b0bb179ea1d5ed706bc840a458fe687f26b0`，分支 `GeziP/content-audit-pilot`。
- 上游快照：`data/upstream.json` 记录的 `openai/math@d8a83e95f2784780115951f4e26343f0de305676`，同步日期 2026-12-16。
- 本轮逐页审校 29 页：唯一带撤回提醒的 032；8 个首页精选 025、028、100、109、128、143、158、238；其余为门槛 1～2、关联实验或路线页入门页。
- 方法：逐块提取 `zh/tl/ask/ana/need/why/how`，对照上游家族摘要和论文元数据，检查定义、量词、参数范围、计算模型、例子、常数与结论强度；对可直接复算的内容独立计算。
- 证据边界：上游摘要是“稿件宣称什么”的来源，不是证明正确性的来源。本轮没有独立证明各前沿论文，也没有核验全部 Lean 工程；自动构建、链接和公式检查只分别证明结构、链接与渲染，不证明数学正确。

## 结果分级

| 级别 | 页数 | 编号 | 含义 |
|---|---:|---|---|
| A 已修正 | 11 | 013、017、025、028、109、128、138、143、158、166、183 | 原文存在可复现的数学或范围错误，或需补齐精确定义，已直接修正选定问题块 |
| B 待人工确认 | 0 | — | 原 4 项 B 级疑点（032、121、143、385）已于二轮复核对照固定提交 `d8a83e9` 原文全部结案 |
| C 无需修改 | 18 | 026、032、100、121、159、160、165、167、171、179、181、187、188、189、191、238、239、385 | 逐项核对后未发现需要改写的数学或范围问题 |

## 证据索引

- `U(ID)`：`data/families.json` 的 `families` 数组中 `id=<ID>` 对象的 `desc` 字段；对应论文地址为同一对象的 `papers[0].url`。例如 `U(028)` 指 `id=028` 的家族摘要及其第一篇论文元数据，不是泛指“上游”。
- `G158`：正六边形边长 `s` 的直径为 `2s`。七染色要求每个同色小块直径小于 1，因此 `s<1/2`；原文 `s<1` 会允许同色点距离达到 1。
- `E239`：独立枚举对称符号矩阵。对每个 `n` 枚举全部 `2^{n(n+1)/2}` 个上三角含对角线的符号选择，用 Bareiss 整数消元计算行列式，统计 `det=0` 的个数。

## A 级：已修正

### 013

- 原句：“能不能找到元素各至少两个的 $A,B$，使 $A+B$ 恰好是素数集合（允许相差有限个元素）？”
- 问题类型：定义域与有限修改表述不精确。
- 依据：`U(013)` 明确写的是 `A,B⊆Z_{\ge0}`，且结论是“素数的任何有限修改都不能写成这样的和集”。原文还把例子中的“全体偶数”与“全体非负整数”混用。
- 处理结果：改为非负整数集的子集、各至少两个元素，并明确是“与素数集合只相差有限个元素”；例子改为全体非负偶数；删去“有结构的集合”这一摘要之外且过强的解释。

### 017

- 原句：“说明 $\pi$ 与‘随机数’在逼近性质上没有任何区别。”
- 问题类型：结论强度过大。
- 依据：`U(017)` 只宣称无理指数等于 2，并推出 Flint Hills 级数收敛；无理指数相同不表示所有逼近性质相同。
- 处理结果：把标题句和 `why` 改为“在这个指标上”与“和绝大多数实数一致”，不改变指数结论。

### 025

- 原句：“任何分数都能写成 $O(\log\log b)$ 个单位分数。”
- 问题类型：参数范围遗漏。
- 依据：`U(025)` 明确限定 `1≤a<b`，即正真分数。
- 处理结果：标题、一句话和问题陈述改为“真分数”，并在 `ask` 写明 `1≤a<b`。

### 028

- 原句：“只踩高斯素数，一路走到任意远的地方。”
- 问题类型：遗漏“不重复”这一关键条件。
- 依据：`U(028)` 明确写的是 `no infinite walk through distinct Gaussian primes`。若允许重复，两点往返已使原陈述平凡地为假。
- 处理结果：标题、一句话和 `ask` 均改为“不重复地只踩高斯素数”。

### 109

- 原句：“两个 $n$ 位整数相乘”；“在标准的多带图灵机模型下”。
- 问题类型：位长单位与计算模型条件不精确。
- 依据：`U(109)` 明确是 `n-bit integers`，模型为 `one fixed finite-alphabet Turing machine with finitely many one-dimensional tapes`。
- 处理结果：把核心陈述改为 `n` 比特，补全固定有限字母表、有限条一维带的条件；后续 Lean 说明中的乘积位长也统一为比特。

### 128

- 原句：“这里给出确定性的多项式时间算法，所得串的长度至多是最优解的 2 倍。”
- 问题类型：输入长度计量条件遗漏。
- 依据：`U(128)` 明确运行时间按 `full encoded input length, including symbol labels` 计算。
- 处理结果：补上“包括符号表在内的完整输入编码长度”，不改变近似比结论。

### 138

- 原句：“你有 $n$ 张面值不同的钞票。”
- 问题类型：实例范围被例子无意缩小。
- 依据：`U(138)` 明确 `Inputs may repeat positive integers`，`n` 是整数个数。
- 处理结果：例子改为“面值可以相同”，保留最坏情形、字长 RAM 和成功概率条件。
- 补充原句：“时间 $O(2^{0.49n})$（字长 RAM 模型，成功概率至少 $2/3$）。”
- 补充问题类型：遗漏多项式位长输入、字长和每次执行时间界。
- 补充依据：`U(138)` 明确要求 `polynomial-bit inputs`、最大输入位长为 $b$ 时 `words have O(n+b) bits`，且 `The time bound holds on every execution`。
- 补充处理：`ask` 补上多项式位长输入、$O(n+b)$ 比特字长和每次执行时间界；`need` 的字长 RAM 解释同步补上 $O(n+b)$ 比特。

### 143

- 原句：“对经典的五次 Liénard 系统，最大个数恰好是 2。”
- 问题类型：未展开“经典的五次 Liénard 系统”的精确方程定义与系数限制。
- 依据：上游固定提交 `d8a83e9` 的 `preprints/two-limit-cycles-for-quintic-lienard-systems-September-24-2026/two-limit-cycles-for-quintic-lienard-systems-September-24-2026.pdf` 第 1 页 Abstract 与 Theorem 1.1 明确写明：系统为 $\dot x=y-F(x),\ \dot y=-x$，其中 $F(x)$ 是任意次数不超过 5 的实多项式（等价于标量方程 $x''+F'(x)x'+x=0$），且明言 `No parity or coefficient-sign assumption is imposed on F`。
- 处理结果：在 `src/06-dynamics.txt` 中 `## 143` 的 `ask` 与 `need` 补齐上述精确定义与无奇偶/符号限制说明；二轮复核由 B 级转入 A 级。

### 158

- 原句：“用边长略小于 1 的正六边形铺满平面，并按‘七色’排布。”
- 问题类型：几何参数错误。
- 依据：`G158`。正六边形边长为 `s` 时直径为 `2s`；同色区域直径必须小于 1，故应写直径略小于 1，或边长略小于 `1/2`。
- 处理结果：`ask` 与 `need` 均改为“直径略小于 1 的正六边形”。上游五色不可着色claim仍按 `U(158)` 标为稿件宣称。

### 166

- 原句：“任意 $n$ 个点至少决定 $c_dn^{2/d}$ 个不同距离。”
- 问题类型：漏掉 `n≥2`。
- 依据：`U(166)` 明确限定 `n≥2`；`n=1` 时没有点对，不同距离数为 0。
- 处理结果：标题句与 `ask` 补上 `n≥2`。

### 183

- 原句：“可被一条直线与其余点严格分开的 $k$ 点子集至多 $O(n(k+1)^{1/3-\varepsilon_0})$ 个。”
- 问题类型：`k` 的参数范围与“严格”条件在 `ask` 中不一致。
- 依据：`U(183)` 明确 `1≤k≤n/2`，且要求 `strictly separable`。
- 处理结果：标题句补上 `1≤k≤n/2`，`ask` 的 `k`-集定义补上“严格”。

## B 级：待人工确认

原 4 项 B 级疑点（`032`、`121`、`143`、`385`）已于 2026-12-24 二轮复核时通过 `gh api` 直接读取固定提交 `d8a83e95f2784780115951f4e26343f0de305676` 的一手源文件全部结案：`143` 补齐定义后转入 A 级，`032`、`121`、`385` 原文核验无误后转入 C 级。

## C 级：无需修改

| 编号 | 原句（代表） | 核验依据与结果 |
|---|---|---|
| 026 | “对任何固定的 $C$……始终有一个正的比例。” | `U(026)` 给出相同比例下密度结论，且说明比例可依赖 `C`；页面未误写成绝对常数。 |
| 032 | “上游在 2026 年 10 月 7 日撤回了三篇相关稿件……另外两篇依赖它。” | 二轮核验固定提交 `d8a83e9` 的 `history.md`（October 7, 2026 / Withdrawals）：确因 *Algebraicity of Weil classes on split abelian eightfolds* 的符号错误导致迹相消论证失效，并连带撤回 *Algebraicity of Kuga–Satake Correspondences for K3 Surfaces* 与 *The rational Hodge conjecture for products of K3 surfaces* 两篇依赖稿。页面 `warn` 与事实完全一致，保留原文。 |
| 100 | “总面积小于它最小正交投影面积的一半。” | `U(100)` 明确是闭正四面体、有限个紧三角截面柱体，页面保留这些条件。 |
| 121 | “$(1+\varepsilon)$ 近似｜算出的数不小于真实值，且不超过真实值的 $(1+\varepsilon)$ 倍。” | 二轮核验固定提交 `d8a83e9` 的 `preprints/An-Almost-Linear-Approximation-Scheme-for-Edit-Distance-September-24-2026/paper.pdf` 第 3 页 Theorem 1.1：明确陈述为 $\Pr[\mathrm{ED}(x,y)\le \hat D\le (1+\varepsilon)\mathrm{ED}(x,y)]\ge 2/3$，确为单边近似保证。页面 `need` 原文准确，保留原文。 |
| 159 | “倒数之和发散……含有任意长的等差数列。” | `U(159)` 与页面定量界 `C_kN\exp[-c_k(\log N)^{\varepsilon_k}]` 一致。 |
| 160 | “$W_r(k)>k^{ck\lfloor\log_2r\rfloor}$。” | `U(160)` 的常数、`r≥2`、充分大 `k` 和固定 `r` 的推论均一致。 |
| 165 | “$\mathrm{cr}(K_n)=\frac14\lfloor\frac n2\rfloor\lfloor\frac{n-1}2\rfloor\lfloor\frac{n-2}2\rfloor\lfloor\frac{n-3}2\rfloor$。” | `U(165)` 宣称两类交叉数公式；页面给出的 Harary–Hill 与 Zarankiewicz 公式及连续边弧条件相符。 |
| 167 | “$O(n^{4/3-\delta})$”；“除去 $o(n)$ 个点外……” | `U(167)` 分别给出单位距离幂次节省与弱钉住距离结论，页面没有混淆两个命题。 |
| 171 | “$r(Q_n)=\Theta(2^n)$。” | `U(171)` 与 Burr–Erdős 猜想陈述一致；下界 `2^n` 来自二部图色数，页面未把常数说成 1。 |
| 179 | “实循环 Hadamard 矩阵恰好只在阶数 1 与 4 时存在。” | `U(179)` 还给出 Barker 长度集合 `{2,3,4,5,7,11,13}`，与页面一致。 |
| 181 | “至多 $Cn$ 个简单圈与单边。” | `U(181)` 明确有限简单无向图和绝对常数 `C`；页面的最优匹配下界例子正确。 |
| 187 | “用自己的至多 21 步……六格的 Snaky 图形。” | `U(187)` 明确无限空棋盘、Maker 先手、每步一格及平移旋转镜像，页面条件齐全。 |
| 188 | “剩下的边数 $\sim n^{3/2}/(2\sqrt2)$。” | `U(188)` 还给出归一化均方收敛；页面例子“适当 `n` 可三角形分解”与 Steiner 三元系条件不冲突。 |
| 189 | “$R(C_m,K_n)=(m-1)(n-1)+1$”，唯一例外 `R(C_3,K_3)=6`。 | `U(189)` 的参数 `m≥n≥3` 与例外一致；页面下界构造正确。 |
| 191 | “$\Delta(n)\ge n^{-2+c}$。” | `U(191)` 的充分大 `n`、单位正方形和绝对常数 `c>0` 均保留；页面没有把下界写成精确值。 |
| 238 | “$\Theta(\log N)$ 次物理洗牌。” | `U(238)` 明确 `N=2^d`、最坏初始排列、全变差和整个排列；页面四项齐全，信息量下界计算正确。 |
| 239 | “$n=2,3,4$ 时奇异的概率都恰好是 $1/2$；$n=5$ 时是 $15872/32768$……” | `E239` 得到 `n=2,3,4,5,6` 的奇异计数依次为 `4/8、32/64、512/1024、15872/32768、907008/2097152`，与页面一致；偏置速率与 `U(239)` 一致。 |
| 385 | “Lean 里证明了 Beal 猜想与费马大定理，但 Lean 的证明与第一篇论文的论证不同……” | 二轮核验固定提交 `d8a83e9` 的 `lean/docs/385.md`（Scope 与 Comparator links）：明确写明 Lean 证明了 Beal 猜想与费马大定理，其证明与第一篇论文不同，且形式化不覆盖其余三篇主结果（Comparator 指向 `../ComparatorChallenges/Beal.lean#L22-L26` 与 `FermatLastTheorem.lean#L22`，实现指向 `../OAI/NumberTheory/Beal/Main.lean`、`GCD.lean`、`FermatLastTheorem.lean`）。页面边界表述一致，保留原文。 |

## 独立复算记录：239

Bareiss 消元在整数矩阵上保持精确行列式，不使用浮点误差判断。枚举结果：

```text
n=2: 4/8       = 1/2
n=3: 32/64     = 1/2
n=4: 512/1024  = 1/2
n=5: 15872/32768 = 31/64
n=6: 907008/2097152 = 3543/8192
```

这只复核页面中的小规模数值，不证明渐近速率。

复算代码（只使用标准库）：

```python
from itertools import product

def det(a):
    a = [r[:] for r in a]
    sign, prev = 1, 1
    for k in range(len(a) - 1):
        if a[k][k] == 0:
            for i in range(k + 1, len(a)):
                if a[i][k]:
                    a[k], a[i] = a[i], a[k]
                    sign = -sign
                    break
            else:
                return 0
        pivot = a[k][k]
        for i in range(k + 1, len(a)):
            for j in range(k + 1, len(a)):
                a[i][j] = (a[i][j] * pivot - a[i][k] * a[k][j]) // prev
        prev = pivot
    return sign * a[-1][-1]

for n in range(2, 7):
    singular = 0
    for values in product((-1, 1), repeat=n * (n + 1) // 2):
        values = iter(values)
        a = [[0] * n for _ in range(n)]
        for i in range(n):
            for j in range(i, n):
                a[i][j] = a[j][i] = next(values)
        singular += det(a) == 0
    print(n, singular, 2 ** (n * (n + 1) // 2))
```

## 验收记录

所有命令均在 `E:\gezi\orca\openai-math-study\content-audit-pilot` 运行；以下为补充任务后的最终重跑结果。

| 命令 | 退出码 | 关键结果 |
|---|---:|---|
| `py -m unittest discover -s tools -p "test_*.py" -v` | 0 | 101 tests，OK |
| `py tools/build.py --strict --out _site --site-url auto` | 0 | 380 问题页、17 学科页、284 词条、39 实验；构建警告 0，待写指导 0 |
| `py tools/check_site.py _site` | 0 | 444 页面，其中 380 问题页；15016 条内部链接；0 问题 |
| `node tools/check_math.js _site` | 0 | 444 页面、1140 段卡片文字、14826 处公式；失败 0 |

## 改动与留存

- 修正内容：`src/01-number-theory-a.txt`、`src/01-number-theory-b.txt`、`src/05-tcs-a.txt`、`src/05-tcs-b.txt`、`src/07-comb-a.txt`、`src/07-comb-c.txt`。
- 新增审校文档：`docs/content-audit/report.md`、`docs/content-review-checklist.md`。
- 未修改 `tools/`、`assets/`、`data/`、`labs_src/`、`.github/`，未切换或合并其他分支，未推送。
- 当前分支：`GeziP/content-audit-pilot`；起始 HEAD：`7a75b0bb179ea1d5ed706bc840a458fe687f26b0`。本轮提交 SHA 与最终干净状态见任务完成报告。
- 已知边界：原 4 项 B 级疑点（032、121、143、385）已于二轮复核对照固定提交 `d8a83e9` 一手源文件结案；所有前沿论文的证明正确性与 Lean 工程本体仍未在本轮独立重证或重跑验证。
