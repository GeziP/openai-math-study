# 欧拉函数：哪些数会出现？

82 秒中文互动实验科普样片，包含 8 个自定义分镜、本机中文 SAPI 配音、原创合成氛围音、烧录字幕、SRT、封面与完整验收报告。

## 交付物

- `dist/totient.mp4`：1920×1080、30fps、H.264/AAC、48kHz 立体声。
- `dist/totient.srt`：与分镜时间轴一致的字幕。
- `dist/cover.png`：1920×1080 封面。
- `script.md`、`storyboard.md`、`math-notes.md`：旁白、分镜和数学口径。
- `verification.json`：FFprobe、解码、黑帧、音量、SRT 与逐镜抽帧证据。
- `episode.py`：确定性数学计算与全部动画源码。

## 重建

依赖：Python 3.14、Pillow、NumPy、PowerShell 中文 SAPI、FFmpeg/FFprobe 9。

```powershell
py video/lab-series/render_episode.py episodes/totient/episode.py --self-test
py video/lab-series/render_episode.py episodes/totient/episode.py
py video/lab-series/verify_episode.py episodes/totient
```

配音优先使用 `Microsoft Yaoyao Desktop`，缺失时回退到其他已安装中文声音。修改旁白后删除对应 `voice/scene-*.wav` 或运行 `py video/lab-series/make_voice.py episodes/totient/episode.py --force` 即可重新生成。固定随机种子为 `20261223`；数学表格和散点不依赖随机采样。

## 边界

本片展示 `n≤300` 的散点、`n≤12` 的四个原像例子和 `10^6` 以内的取值统计；最后一幅图按互动实验的口径筛到 `n≤6×10^6`。有限数据只用于观察趋势，不代替关于 totient 值渐近分布的证明。

## 验收记录

- 时长：82.000 秒；8 个分镜。
- 文件大小：4,813,636 字节（约 4.59 MiB）。
- SHA-256：`78fb62c287891ec9788eebe64347d597752c96f22775702e01414d323a84ca23`。
- FFprobe：1920×1080、30fps、H.264/yuv420p、AAC/48kHz/立体声。
- 完整解码：无错误；黑帧检测：无不少于 0.25 秒的黑段。
- 响度：综合 -16.5 LUFS，真峰值 -1.9 dBFS。
- SRT：8 条，时间、顺序和文本与分镜完全一致。
- 抽帧：8/8 分镜通过，字幕区域均检测到可读亮像素。
- 机器可读证据：`verification.json`、`dist/build.json`、`dist/audio-report.json`。
