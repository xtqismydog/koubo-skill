# 口播视频 Skill

把中文口播稿交给 Claude Code，让它沿用你之前的配音工具和音色生成旁白，再按每句话的节奏设计动画、字幕、拟音和配乐。已有本期音频也能直接开工。交付后每个镜头和每条声音都能继续改。

[试听 15 秒原创样片](example/preview.mp4) · [看分镜代码](example/scenes.cjs) · [读制作规则](SKILL.md)

![同一件包裹经过退回、改地址和签收三个镜头](example/story.jpg)

样片没有人声。听到的器乐和动作音效都由本地代码生成。画面里同一件包裹先被退回，地址上的两位数字交换位置，最后送达。每期由 Claude 根据你的内容重写场景。

## 把这段话发给 Claude Code

~~~text
请把 https://github.com/xtqismydog/koubo-skill 克隆到我的个人 Skill 目录 ~/.claude/skills/koubo-skill。已有同名目录就先核对来源和本地修改，保留我的改动。阅读 SKILL.md 和 references/run.md，在独立环境安装依赖并跑通 15 秒样片。请打开实际导出的关键帧，核对音轨、时长和字幕，报告验证结果。不要上传我的素材。
~~~

## 从稿件直接做成片

~~~text
/koubo-skill 按本期最新版口播稿做完整竖屏解释动画。像前几期一样，由你用原来的配音工具、音色和参数生成干声，不用等我录音。保留原话，检查专名、数字、漏读和停顿，局部重配有问题的句子。按最终人声逐句对时，给每一镜单独设计物件和动作。先试开场、难点和跨镜交接，自己检查修好，再完成全片，配原创器乐和动作音效。交付 MP4、可编辑字幕、三条从零对齐的 WAV、工程和复核记录。只在本地制作。
~~~

配音需要 Claude 能调用你已有的语音合成工具。仓库不附带语音合成模型、个人音色或参考录音。已有本期人声时，把提示词中的配音要求换成「直接用我指定的本期音频，不重新配音」。纯聊天环境需要另有文件和命令执行能力。安装位置可对照 [Claude Code 官方说明](https://code.claude.com/docs/en/skills)。

## 自己跑样片

需要 Python 3.9+、Node.js 18+、npm、FFmpeg、ffprobe 和中文字体。推荐 Python 3.12。首次安装使用网络，制作不需要云端渲染服务。默认不下载语音识别模型。

~~~sh
git clone https://github.com/xtqismydog/koubo-skill.git
cd koubo-skill
python scripts/setup.py
~~~

Windows PowerShell

~~~powershell
.\.venv\Scripts\python.exe scripts/produce.py example/film.json out/demo --width 540
~~~

macOS 或 Linux

~~~sh
.venv/bin/python scripts/produce.py example/film.json out/demo --width 540
~~~

打开 out/demo/sample.mp4。重跑时换一个空路径。需要看完整高清版时去掉 --width 540。工具会检查编码结果，实际听感与画面表达仍需复核。

## 深入使用

- [制作流程与命令](references/run.md)　从本地音频、已有 SRT 或本地 Whisper 模型开始。
- [逐镜设计](references/direction.md)　把同一个物件从生活类比带进专业解释，按词安排动作。
- [配音与口播节奏](references/voice.md)　复用配音流程、核对读音、局部重配、清剪、字幕和保音高变速。
- [配乐与拟音](references/sound.md)　原创器乐、已有音乐拼接、分轨和混音检查。

仓库没有打包录音、商业歌曲、字体或模型权重。已有曲目由你自行提供。成片取决于录音、每期的镜头设计以及实际复看修改。
