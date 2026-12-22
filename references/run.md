# 本地运行与工程接口

## 安装与检查

在仓库根目录运行。需要 Git、Python 3.9+（推荐 3.12）、Node.js 18+、npm、带 libx264 的 FFmpeg 和 ffprobe、可用中文字体。优先沿用项目里可工作的环境。新环境先运行以下命令。

~~~sh
python scripts/setup.py
~~~

安装脚本使用当前目录下的 .venv 和 node_modules。首次联网安装依赖，之后用 python scripts/setup.py --check 检查。无需登录或配置模型密钥。下文的 PY 换成上一步实际输出的 Python 路径，Windows 一般为 .venv/Scripts/python.exe，macOS、Linux 一般为 .venv/bin/python。路径有空格请加引号，在 PowerShell 用 & 调用带引号的程序路径。

~~~sh
PY -B -m unittest discover -s tests
PY -B scripts/produce.py example/film.json out/check --width 360 --publish example/post.json --draw example/cover.cjs
~~~

每次指定**尚不存在**的工作目录。脚本不会覆盖上次产物。示例用模拟时轴，只有器乐、音效和字幕，无真人。检查 out/check/sample.mp4、review.json、delivery/demo_only 下的五个文件和 delivery/复制文案.html。没有中文字体时安装适用的字体或把 film.json 和 post.json 的 font 设为本机确实安装的中文字体家族名。实际检查文字，避免方框。

## 本期素材

把 PROJECT 替换成本期项目的绝对路径，避免将素材放进公共仓库。需要你配音时，先按[配音流程](voice.md)调用已有的语音合成工具，把最终干声保存到 PROJECT/clean.wav。也可以直接使用用户指定的本期音频。prepare.py 用于转写和对时，不能合成旁白。下列三种方法任选一种。

1. 已有与该版干声对齐的锁定字幕，执行 `PY scripts/prepare.py PROJECT/clean.wav PROJECT/edit --srt PROJECT/locked.srt`。此命令原样复制字幕，不重写时间和文本。
2. 有音频和本地 faster-whisper 模型目录，执行 `python scripts/setup.py --asr` 安装可选包，再执行 `PY scripts/prepare.py PROJECT/clean.wav PROJECT/edit --model MODEL_DIR --terms "本期专名"`。优先单独 Python 3.12 环境。安装脚本不下载模型。
3. 已有可用的 OpenAI Whisper 和 torch 环境时，用该环境的 Python 跑同一条 prepare 命令，--model 指向可信的本地 .pt 权重。没有可用模型时可以从用户已有的带时间字幕接手，也可在已获准的环境准备本地 ASR。不要把素材发送到外部服务。

prepare 按最终人声解码长度生成 film.json、speech.srt 和 pace.json。ASR 分支另有 words.json，每词按开始秒、结束秒、文本和置信度排列。长句按真实语音重新断句。识别异常时保留现有输出排查，在新目录重试。只有在人声尚不可用且需要预演时，才使用 demo 为 true 且 voice 为 null 的模拟时间轴。生成旁白后按实际音频重新对时，正式工程使用 demo 为 false 和有效的 voice 路径。

## 为本期写代码

对照 [film.json](../example/film.json) 及 [scenes.cjs](../example/scenes.cjs)。在 PROJECT/edit 里完善 film.json，编写本期 scenes.cjs。

- 时间均为正片绝对秒，音乐内部 sections 和 cuts 见[声音说明](sound.md)。素材路径相对于 film.json。voice 可指向有音轨的清版视频，画面仍由场景代码绘制。voice_db 默认为 0。duration 保留 prepare 读取的实际值。srt 指向 UTF-8 文本，每条只在起止区间显示。已锁定的字幕过长时改布局或字号，勿拆改原时间轴。
- chapters 按时间递增，从 0 开始，每项填 start 和简短的 title。shots 同样从 0 开始，每项有 id、start 和 marks。后一项的起点为上一项终点。marks 用动作名映射到本镜内人声触发点的绝对秒数，跨镜要在新镜延续状态。响声落点用 sounds 逐项设置。
- scenes.cjs 导出绘图函数。传入 c 为 Canvas 2D 上下文，sec 为绝对秒，t 为镜内秒，shot 为本镜记录，frame 为全片帧号，font 为实际字体。at('hit') 返回触发词的镜内秒数，progress('hit',0.36,-0.08) 从触发前 0.08 秒起，在 0.36 秒内从 0 缓动到 1。传入 pen 的方法见 [画笔](../scripts/pen.cjs)。每帧由时间直接计算，不能依赖上一帧或真实系统时间。
- 逻辑画布 540 × 960，内容层裁剪在 y=106–741，顶部画章题和真实进度，字幕起点 y=770，最多两行。自定义画面要预留右侧和底部空间，按实际平台复看。需要更换画幅、真人叠加、透明层、镜头合成时，把渲染器复制到本期项目调整。不要改全局 Skill 迁就一个项目。

## 先试再出片

~~~sh
PY scripts/produce.py PROJECT/edit/film.json PROJECT/work/opening --width 540 --range 0 12
PY scripts/produce.py PROJECT/edit/film.json PROJECT/work/master
~~~

试片时间范围不得超过最终人声时长。局部样片使用绝对时间渲染，再截取对应混音。完整分轨和日志仍从零开始。可选宽度 360、540、720、1080。默认 CPU 编码，验证硬件可用后可指定 --encoder h264_nvenc。渲染时的场景文件是本地可执行代码，只运行可信版本。多分钟视频会在内存中处理整轨。

- 完整人声且全长 1080 输出 film.mp4，示范、局部或低分辨率输出 sample.mp4。picture.mp4 为带字幕的无声画面，不用于最终交付。
- 整片有 captions.srt。voice.wav、effects.wav、music.wav 从零对齐，mix.wav 为混音母带。关闭音轨时对应分轨为静音。music-placement.md、mix.json 和 timeline.json 留给下一轮修订。
- review.json 写入实际解码帧数、流时长、编码前后音频采样相关、响度、真峰、可疑闪帧和单色画面。frames-*.jpg 按 frame_numbers_in_order 抽样检查。高相关只能证明编码后与混音母带一致，不能说明字幕或动作跟准了发音。检测到异常先检查实际视频。
- 仅保留验证通过的文件作为当前交付。把失败重试和检查片留在工作目录。不要提交本期人声、参考音频、个人预设、真实工程、字幕和诊断日志。

整片检查后继续按[发布包流程](publishing.md)运行 publish.py。已备好文案、话题证据和封面时，可在全片命令末尾加 `--publish PROJECT/edit/post.json --draw PROJECT/edit/cover.cjs`。该参数只写本地文件。组包失败时已经渲染的影片仍可用，修好后单跑 publish.py。
