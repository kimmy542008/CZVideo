# CZVideo · 郴州广电视频转换器

郴州市广播电视台 AI 工作室开发的 Windows 桌面视频工具。素材在本机处理，无需上传。

## 旧电脑兼容测试版 1.1.0

运行旧版提示缺少 api-ms-win-core-path-l1-1-0.dll 时，请到 [Releases](https://github.com/kimmy542008/CZVideo/releases) 查看兼容测试包。64 位系统选 x64，32 位选 x86，建议先完整解压 ZIP 运行。兼容版使用 .NET Framework 3.5 或 4.x，无需 Python。未在 Windows 7 实机验收，旧系统建议仅离线处理可信素材。

## 使用

点击“添加视频”多选文件，在左侧调整顺序。拖动时间线定位原始画面，设置入点和出点。选择框选裁剪或去水印后，在画面上拖框，导出时应用。固定区域修补可能留痕，仅用于有权处理的素材。

- 批量转换支持 MPG、MP4、AVI、FLV、MKV、WebM、MOV、TS。同名文件自动编号。
- 合并使用第一段的画幅，按队列顺序输出 25 fps，缺少音轨的片段自动补静音。
- 音画分离生成无声视频和 WAV。只处理主视频及第一条音轨。
- MPG 采用 MPEG-2 PS，25 fps，有声时使用 MP2。播出前请按本台规范验收。

## 从源码运行

使用 Windows x64、Python 3.11（含 Tk）、FFmpeg Gyan 2025-06-08-git-5fea5e3e11 和 FFprobe。将两个可执行文件加入 PATH，确保 FFmpeg 支持 libx264、libvpx-vp9、libopus、libmp3lame 和 delogo。

```powershell
python -m pip install -r requirements.txt
python desk.py
```

用时长至少 2 秒、含音轨的 1080p 样片执行以下测试。测试文件在临时目录中自动清理。

```powershell
python test.py sample.mp4
```

## 构建

安装 WiX 5.0.2 后在源码目录运行以下命令。参数为包含 bin 和 LICENSE 的 FFmpeg 发行目录。

```powershell
python -m pip install pyinstaller==6.21.0
./build.ps1 -FFmpegRoot C:\ffmpeg
```

## 版权

© 2026 郴州市广播电视台。程序源码采用 MIT 许可。品牌名称、台标、brand.jpg 和 app.ico 不在源码许可范围内。第三方软件沿用各自许可，分发前请核对所用 [FFmpeg 构建](https://ffmpeg.org/) 的许可及对应源码。
