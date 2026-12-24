# 互动实验科普视频系列设计

## 目标

以已完成的《混沌游戏》为质量基准，为剩余 38 个互动实验各制作一支中文科普短片。每支视频必须独立成片，不能降级为幻灯片、录屏讲解或通用模板拼接。

## 质量基准

- 时长：75～90 秒，不低于 75 秒。
- 画面：1920×1080，30fps，H.264。
- 声音：中文配音、原创合成氛围音、轻量音效，AAC 48kHz 立体声。
- 字幕：中文烧录字幕，同时交付 SRT。
- 视觉：每支有独立分镜、自定义数学动画、固定随机种子、统一视觉语言。
- 内容：对照 `labs_src/lab-<id>.html`、`tools/build.py` 的 `LAB_META` 和相关 `src/` 条目，保留“实验演示，不代替证明”的边界。
- 交付：MP4、SRT、封面、旁白稿、分镜、数学说明、可复现渲染源码。

## 视频工厂

新增 `video/lab-series/` 作为共享制作框架：

- `framework.py`：画布、字体、颜色、字幕、进度条、转场、图形与图表 primitives。
- `render_episode.py`：加载单集模块、生成配音、渲染帧、混音、编码。
- `verify_episode.py`：FFprobe、黑帧、解码、音量、抽帧和 SRT 检查。
- `make_voice.py`：通过本机中文 SAPI 生成旁白。
- `make_audio.py`：原创氛围音、旁白混音、双遍响度归一化。
- `template.py`：参考实现，供各批次复制结构而非复制内容。
- `manifest.json`：38 支视频的编号、标题、批次和状态。

单集模块统一接口：

```python
EPISODE = {
    "id": "primes",
    "title": "素数像随机撒在数轴上吗？",
    "duration": 82,
    "scenes": [
        {"start": 0, "end": 8, "subtitle": "...", "narration": "..."},
    ],
    "render": render_frame,
}
```

`render_frame(t)` 返回 1920×1080 RGB Pillow 图像。每支视频必须至少有 6 个有意义的分镜，不能只换标题和数据。

## 批次划分

| 批次 | 实验 |
|---|---|
| 1 | primes、liouville、convergents、egyptian、gaussian |
| 2 | modpow、elliptic、totient、ramsey、heilbronn |
| 3 | maxcut、ap3、editdist、subsetsum、courtade |
| 4 | matmul、wl、superstring、sat、shuffle |
| 5 | fourier、littlewood、mahler、latticeenergy、propeller |
| 6 | randomwalk、ising、vdp、catmap、standardmap |
| 7 | billiard、bernoulli、vdw、crossing、trianglerem |
| 8 | percolation、fpp、signmatrix |

## 制作流程

1. 主 Agent 创建 Run，先启动“视频工厂”worker。
2. 视频工厂 worker 交付共享框架、模板和一支样片，主 Agent 验收后合入集成分支。
3. 主 Agent 从集成分支并行启动 8 个批次 worker，每批 3～5 支。
4. 每个批次 worker 必须逐支阅读实验页面和相关数学内容，独立写分镜、旁白和渲染器。
5. 主 Agent 按批次审阅 diff，抽查数学画面、字幕、时长和配音，不合格则退回对应 worker。
6. 所有批次完成后，主 Agent 合并分支，生成视频目录和静态画廊页面。
7. 主 Agent 运行全量验收，输出 38 支视频的清单、证据和阻塞项。

## 文件所有权

### 视频工厂 worker

可修改：

- `video/lab-series/framework.py`
- `video/lab-series/render_episode.py`
- `video/lab-series/verify_episode.py`
- `video/lab-series/make_voice.py`
- `video/lab-series/make_audio.py`
- `video/lab-series/template.py`
- `video/lab-series/episodes/totient/`

### 批次 worker

可修改：

- `video/lab-series/episodes/< assigned-id >/`

不得修改共享框架、其他批次、`src/`、`labs_src/`、`tools/`、`.github/`。确需共享 helper 时，向主 Agent 提交需求，由主 Agent 统一合并。

### 主 Agent

负责：

- Run、Task、Dispatch 和消息管理。
- 共享框架集成与冲突解决。
- 数学口径和质量门槛。
- `manifest.json`、`index.html`、`README.md` 和总体验收。

## 验收标准

- 38 支视频全部存在，编号与 manifest 一致。
- 每支时长 ≥75 秒，1920×1080，30fps，H.264/AAC，48kHz 立体声。
- 每支都有中文配音、烧录字幕、SRT、封面、旁白稿、分镜和数学说明。
- 每支至少 6 个分镜，数学动画与实验主题一致。
- 每支通过 FFprobe、黑帧检测、完整解码、音量与抽帧检查。
- 随机过程使用固定种子。
- 数学陈述不夸大，实验画面不冒充证明。
- 所有源码可重复渲染。

## 风险与控制

- 工作量大：共享框架吸收重复劳动，8 个批次并行，主 Agent 分批验收。
- 质量漂移：以《混沌游戏》为基准，主 Agent 每批抽帧并核对数学口径。
- 数学错误：每支必须写 `math-notes.md`，对照实验页面和可靠来源。
- 文件冲突：批次只写自己的 episode 目录，共享改动由主 Agent 独占。
- 渲染耗时：使用 FFmpeg 管道编码和预计算点云/图表，不保存全部中间帧。
- 失败重做：主 Agent 保留 worker 证据，退回具体批次，不把失败标记为完成。
