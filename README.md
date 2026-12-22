# 口播视频 Skill

把中文口播稿交给 Claude Code，让它沿用你之前的配音工具和音色生成旁白，再按每句话的节奏设计动画、字幕、拟音和配乐。完整出片后默认接着做抖音和小红书发布包。已有成片和字幕也能直接补包。

[试听 15 秒原创样片](example/preview.mp4) · [看分镜代码](example/scenes.cjs) · [读制作规则](SKILL.md)

![同一件包裹经过退回、改地址和签收三个镜头](example/story.jpg)

样片没有人声。听到的器乐和动作音效都由本地代码生成。画面里同一件包裹先被退回，地址上的两位数字交换位置，最后送达。每期由 Claude 根据你的内容重写场景。

## 把这段话发给 Claude Code

~~~text
请安装或更新 https://github.com/xtqismydog/koubo-skill 到 ~/.claude/skills/koubo-skill。已安装就核对来源、分支和本地改动，在干净的 main 上 git pull --ff-only origin main。保留我的修改，不要强制重置。重新读 SKILL.md、references/run.md 和 references/publishing.md。检查依赖，跑通 15 秒样片和演示发布包，核对成片、两张封面和三个复制按钮。不要上传我的素材或发布。
~~~

## 从稿件直接做成片

~~~text
/koubo-skill 按本期最新版口播稿做完整竖屏解释动画。像前几期一样，由你用原来的配音工具、音色和参数生成干声，不用等我录音。保留原话，检查专名、数字、漏读和停顿，局部重配有问题的句子。按最终人声逐句对时，给每一镜单独设计物件和动作。先试开场、难点和跨镜交接，自己检查修好，再完成全片，配原创器乐和动作音效。做完直接生成抖音和小红书发布包，给我发布目录和复制页，另留音轨和工程。只做本地文件，不代发。
~~~

配音需要 Claude 能调用你已有的语音合成工具。仓库不附带语音合成模型、个人音色或参考录音。已有本期人声时，把提示词中的配音要求换成「直接用我指定的本期音频，不重新配音」。纯聊天环境需要另有文件和命令执行能力。安装位置可对照 [Claude Code 官方说明](https://code.claude.com/docs/en/skills)。

## 已有视频，只补发布包

~~~text
/koubo-skill 用本期最终 MP4 和同版 SRT 做发布包，保留定稿和最后选的音乐署名。按两个画幅分别做封面，给抖音和小红书各写一段，各找 5 个真实话题。给我发布目录和复制文案页，不改视频，不上传。
~~~

![包裹示例的竖封面和横封面，标题和主图分别排版](example/covers.png)

未压缩的 `publish_ready/片名/` 里只有同名 MP4 和 SRT、9:16 竖封面、4:3 横封面、发布文案。旁边的 `复制文案.html` 可离线分别复制标题、抖音和小红书正文。配乐署名和话题会随正文复制。

Claude 需要能访问平台话题或本期已有的核查记录。每端各 5 个已有话题，同样贴题时优先累计达到 200 万的词。查不到累计量时可用同平台明确带标签的作品核实。脚本会核对证据字段，阅读页面和判断相关性由 Claude 完成。详见[发布包流程](references/publishing.md)。

## 自己跑样片

需要 Python 3.9+、Node.js 18+、npm、FFmpeg、ffprobe 和中文字体。推荐 Python 3.12。首次安装使用网络，制作不需要云端渲染服务。默认不下载语音识别模型。

~~~sh
git clone https://github.com/xtqismydog/koubo-skill.git
cd koubo-skill
python scripts/setup.py
~~~

Windows PowerShell

~~~powershell
.\.venv\Scripts\python.exe scripts/produce.py example/film.json out/demo --width 540 --publish example/post.json --draw example/cover.cjs
~~~

macOS 或 Linux

~~~sh
.venv/bin/python scripts/produce.py example/film.json out/demo --width 540 --publish example/post.json --draw example/cover.cjs
~~~

打开 out/demo/sample.mp4 和 out/demo/delivery/复制文案.html。样例用 demo_only 隔开演示包，示例话题只用于排版测试。--publish 只在本地写文件。重跑时换一个尚不存在的输出路径。需要完整高清版时去掉 --width 540。工具会检查编码结果，实际听感与画面表达仍需复核。

## 深入使用

- [制作流程与命令](references/run.md)　从本地音频、已有 SRT 或本地 Whisper 模型开始。
- [逐镜设计](references/direction.md)　把同一个物件从生活类比带进专业解释，按词安排动作。
- [配音与口播节奏](references/voice.md)　复用配音流程、核对读音、局部重配、清剪、字幕和保音高变速。
- [配乐与拟音](references/sound.md)　原创器乐、已有音乐拼接、分轨和混音检查。
- [成片与发布包](references/publishing.md)　从整片或已有 MP4 开始，独立排两张封面、核实话题并生成复制页。

仓库没有打包录音、商业歌曲、字体或模型权重。已有曲目由你自行提供。成片取决于录音、每期的镜头设计以及实际复看修改。
