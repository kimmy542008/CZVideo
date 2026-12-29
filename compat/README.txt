郴州广电视频转换器 1.1.0 兼容测试版
郴州市广播电视台AI工作室开发，© 郴州市广播电视台。程序源码 MIT，品牌素材保留版权。
先完整解压，双击 CZVideo.exe。需要 .NET Framework 3.5（含 CLR 2.0）或 4.x。32 位系统选 x86，64 位系统优先 x64。两个安装版任选其一。可与原版共存。
添加视频后可用时间线和入点、出点选段。拖框设置裁剪或固定区域修补，仅用于有权处理的素材。选合并按队列顺序生成 25fps 视频，音画分离生成无声视频和 WAV。旋转素材按原始编码画面处理。
本版不加载 Python。尚未在 Windows 7 实机验收。旧系统和旧解码器仅建议离线处理可信素材。
源码 https://github.com/kimmy542008/CZVideo
FFmpeg https://ffmpeg.org/  x64 使用 Gyan 2025-06-08-git-5fea5e3e11，x86 使用 @ffmpeg-installer/win32-ia32 4.1.0 和 @ffprobe-installer/win32-ia32 5.1.0，各组件依其原有许可。

构建环境：Windows，.NET Framework 3.5 与 4.x，WiX 5。将对应架构的 FFmpeg、FFprobe 和 LICENSE 放在同一目录。例如在项目根目录运行 PowerShell 命令：
./compat/package.ps1 x64 C:\ffmpeg\bin\ffmpeg.exe C:\ffmpeg\bin\ffprobe.exe -Package
32 位构建请改用 x86 和相应 32 位工具路径。
