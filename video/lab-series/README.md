# 互动实验科普视频系列

38 支中文互动实验科普短片，全部对标 `video/chaos-game/dist/chaos-game.mp4`。每支均为 1920×1080、30fps、H.264/AAC、48kHz 立体声，时长 75～90 秒，包含中文配音、原创合成音轨、烧录字幕、SRT、封面、旁白稿、分镜、数学说明和可复现源码。

## 观看

直接用浏览器打开 `index.html`。页面不依赖外部框架，可按标题或编号搜索，并按批次筛选。`<video>` 默认优先加载本地 `episodes/<id>/dist/<id>.mp4`，若本地未下载成片则回退至 GitHub Release `videos-v1` 直链播放。

## 分发与仓库瘦身

Git 仓库保留全部源码、旁白稿、分镜、数学说明、SRT 字幕、封面 PNG 与验收证据（`verification.json`、`dist/build.json`、`dist/audio-report.json`）。全部 39 支成片 MP4（含 `video/chaos-game` 参考样片）托管于 GitHub Release `videos-v1`，可复现的配音 `.wav` 不入库。

## 质量与数学边界

- 每支至少 6 个有意义分镜，并使用该实验专属的数学动画。
- 随机过程使用固定种子；确定性计算不伪装成随机实验。
- 数学说明明确参数、简化、有限数据范围和证明边界。
- 动画用于解释和实验演示，不代替数学证明。

## 重建

依赖：Python 3.14、Pillow、NumPy、PowerShell 中文 SAPI 语音、FFmpeg/FFprobe 9。

```powershell
py video/lab-series/render_episode.py episodes/<id>/episode.py --self-test
py video/lab-series/render_episode.py episodes/<id>/episode.py
py video/lab-series/verify_episode.py episodes/<id>
```

批次 7（`billiard`、`bernoulli`、`vdw`、`crossing`、`trianglerem`）在共享管线之后额外提供了 `finalize_audio.py`，用于对 AAC 音轨做 `-0.6 dB` 真峰值安全修剪；若完整重渲染上述 5 集，请在 `render_episode.py` 后执行对应目录的 `finalize_audio.py`，再运行 `verify_episode.py`。

生成目录与系列文档：

```powershell
py video/lab-series/build_catalog.py
```

## 验收

```powershell
py video/lab-series/verify_all.py
```

快速核对已有报告：

```powershell
py video/lab-series/verify_all.py --reuse-reports
```

仅校验仓库内受控源码、封面、字幕、文档与验收报告（不含本地 MP4/WAV 时使用）：

```powershell
py video/lab-series/verify_all.py --source-only
```

总体验收结果写入 `verification-summary.json`。每支的详细证据位于对应 episode 的 `verification.json`、`dist/audio-report.json` 和 `dist/build.json`。

## Episode 清单

| ID | 标题 | 批次 | 时长 | 文件大小 | 场数 | 响度 |
|---|---|---:|---:|---:|---:|---:|
| primes | 素数与素数间隔 | 1 | 82.000s | 4,799,100 B | 7 | -16.9 LUFS |
| liouville | 刘维尔函数：抛硬币般的符号 | 1 | 82.000s | 5,624,083 B | 7 | -16.8 LUFS |
| convergents | 连分数：最佳分数逼近 | 1 | 82.000s | 3,484,757 B | 7 | -16.6 LUFS |
| egyptian | 埃及分数分解器 | 1 | 82.000s | 3,384,828 B | 7 | -16.7 LUFS |
| gaussian | 高斯素数护城河 | 1 | 82.000s | 5,239,133 B | 7 | -16.7 LUFS |
| modpow | 原根与模幂转圈 | 2 | 80.000s | 3,168,073 B | 7 | -16.8 LUFS |
| elliptic | 椭圆曲线上的弦切法加法 | 2 | 84.000s | 3,309,202 B | 8 | -16.9 LUFS |
| totient | 欧拉函数的散点图 | 2 | 82.000s | 4,813,636 B | 8 | -16.5 LUFS |
| ramsey | 拉姆齐游戏 | 2 | 80.000s | 3,225,901 B | 7 | -16.9 LUFS |
| heilbronn | 海尔布朗三角形 | 2 | 80.000s | 3,248,257 B | 7 | -17.0 LUFS |
| maxcut | 最大割游戏 | 3 | 82.000s | 4,181,390 B | 7 | -16.5 LUFS |
| ap3 | 没有三项等差数列的集合 | 3 | 84.000s | 3,755,385 B | 7 | -16.9 LUFS |
| editdist | 编辑距离计算器 | 3 | 82.000s | 3,687,407 B | 7 | -16.7 LUFS |
| subsetsum | 子集和：折半相遇 | 3 | 84.000s | 3,845,863 B | 7 | -16.8 LUFS |
| courtade | 噪声里的信息 | 3 | 84.000s | 3,984,230 B | 7 | -17.0 LUFS |
| matmul | 矩阵乘法：Strassen 的 7 次乘法 | 4 | 80.000s | 4,169,827 B | 7 | -16.8 LUFS |
| wl | 颜色细化：Weisfeiler–Leman | 4 | 80.000s | 4,364,632 B | 7 | -16.7 LUFS |
| superstring | 最短公共超串 | 4 | 80.000s | 3,910,268 B | 7 | -17.2 LUFS |
| sat | 随机 3-SAT | 4 | 80.000s | 4,349,521 B | 7 | -17.2 LUFS |
| shuffle | 洗牌：几次才算洗匀？ | 4 | 80.000s | 4,138,306 B | 7 | -17.2 LUFS |
| fourier | 傅里叶合成器 | 5 | 80.000s | 4,424,760 B | 8 | -16.7 LUFS |
| littlewood | ±1 序列的平坦度 | 5 | 82.000s | 4,898,708 B | 8 | -16.6 LUFS |
| mahler | 正多边形与它的对偶 | 5 | 80.000s | 4,475,053 B | 8 | -16.8 LUFS |
| latticeenergy | 格点能量地图 | 5 | 82.000s | 4,079,217 B | 8 | -16.9 LUFS |
| propeller | 螺旋桨游戏 | 5 | 80.000s | 4,395,868 B | 8 | -16.8 LUFS |
| randomwalk | 随机游走 | 6 | 82.000s | 4,172,372 B | 7 | -16.7 LUFS |
| ising | 伊辛模型：磁铁与温度 | 6 | 82.000s | 4,511,597 B | 7 | -16.7 LUFS |
| vdp | 极限环：范德波尔振子 | 6 | 82.000s | 4,410,391 B | 7 | -16.5 LUFS |
| catmap | 猫映射 | 6 | 82.000s | 5,815,702 B | 7 | -16.8 LUFS |
| standardmap | 标准映射 | 6 | 82.000s | 6,649,840 B | 7 | -16.7 LUFS |
| billiard | 台球桌 | 7 | 82.000s | 5,818,315 B | 8 | -17.2 LUFS |
| bernoulli | 伯努利卷积 | 7 | 84.000s | 5,948,707 B | 8 | -17.5 LUFS |
| vdw | 范德瓦尔登游戏 | 7 | 82.000s | 3,917,314 B | 8 | -17.6 LUFS |
| crossing | 交叉数游戏 | 7 | 84.000s | 5,159,355 B | 8 | -17.4 LUFS |
| trianglerem | 随机删三角形 | 7 | 84.000s | 5,089,768 B | 8 | -17.4 LUFS |
| percolation | 渗流 | 8 | 82.000s | 6,416,917 B | 8 | -16.7 LUFS |
| fpp | 首次通过渗流 | 8 | 82.000s | 6,823,693 B | 8 | -16.7 LUFS |
| signmatrix | ±1 矩阵什么时候奇异？ | 8 | 82.000s | 4,091,012 B | 8 | -16.8 LUFS |

## 配音与随机种子

配音由本机中文 SAPI 生成，优先使用 `Microsoft Yaoyao Desktop` 或 `Microsoft Huihui Desktop`。各集随机种子记录在 `episode.py` 和 `dist/build.json` 中；无随机过程的 episode 使用固定元数据种子或明确标注不适用。

## 文件说明

- `framework.py`：共享绘图、图表、字幕和转场 primitives。
- `render_episode.py`：单集加载、配音、渲染、混音、编码与打包。
- `verify_episode.py`：FFprobe、完整解码、黑帧、音量、SRT、封面和抽帧检查。
- `verify_all.py`：38 集总体验收。
- `build_catalog.py`：从 manifest 和验收报告生成本 README 与 `index.html`。
