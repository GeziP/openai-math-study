# 随机丢点，为什么长出数学分形？

一支 75 秒的中文零基础科普短片，用混沌游戏解释谢尔宾斯基三角形和自相似结构。

## 成片

- 文件：`dist/chaos-game.mp4`
- 时长：75.000 秒
- 画面：1920×1080，30fps，H.264
- 声音：中文配音，AAC，48kHz，立体声
- 字幕：已烧录，另附 `dist/chaos-game.srt`
- 封面：`dist/cover.png`
- 文件大小：7,392,684 字节（约 7.05 MiB）
- SHA-256：`4e60fa7f16e33f22600a2e4261811267a34c75c4631ee6c5f2df67cf46d08cf5`

## 数学口径

视频中的 `c` 是“停留比例”，每一步按 `P → cP + (1-c)V` 更新：

- `c = 1/2`：经典谢尔宾斯基三角形。
- `c = 1/3`：三个副本更小，空洞更细。
- `c = 0.55`：副本开始重叠。

画面只演示经典小规模情形，不代替证明。

## 重建

依赖：Python 3.14、Pillow、NumPy、PowerShell 中文 SAPI 语音、FFmpeg/FFprobe 9。

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File video/chaos-game/make_voice.ps1
py video/chaos-game/render.py --self-test
py video/chaos-game/render.py
py video/chaos-game/make_audio.py --self-test
py video/chaos-game/make_audio.py
```

随机种子固定为 `11`。配音优先使用 `Microsoft Yaoyao Desktop`，缺失时回退到其他已安装中文声音。

## 验收记录

- FFprobe：75.000 秒，1920×1080，30fps，H.264/AAC，48kHz 立体声。
- 黑帧检测：无意外黑帧。
- 解码检查：完整解码无错误。
- 响度：约 -17 LUFS，真峰值 -1.5 dBFS。
- 抽帧检查：7 个分镜画面均正常，字幕可读且不遮挡主体。

## 文件

- `script.md`：旁白与画面字。
- `storyboard.md`：分镜时间表。
- `render.py`：确定性点云、动画、字幕和视频渲染。
- `make_voice.ps1`：离线中文配音生成。
- `make_audio.py`：原创氛围音、旁白混音和最终编码。
- `voice/scene-*.wav`：七段中文旁白。
- `dist/`：最终交付物。
