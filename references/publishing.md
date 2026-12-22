# 从成片到发布包

做整片时默认做到这一步。用户有成片时直接接手。你负责读稿、写文案、画封面、核实话题和运行工具，别让用户填 JSON。全过程只在本地组包。只用必要的通用关键词在平台查话题，禁止上传素材、试发或改动草稿。

## 先看本期最终版

1. 核对最终声音、画面、字幕、用户锁定的标题和手改。用用户原话写下一句「这条到底在讲什么」，从片中找 3 至 8 个能支持它的词。标题、封面、两段简介和话题都要能对应回来。类比只是入口，别让它抢了主题。
2. 看开头、证据、结尾和音乐接点。用同版 SRT。外部 MP4 缺字幕时，按[配音流程](voice.md)从最终声音对时并复查，有歧义才问。不要重做用户已定的声音。
3. 读最终混音记录、音乐来源和署名要求。换过配乐就清掉试用曲目。保留曲名、版本、作者或演奏者、必要出处及指定署名。把来源和使用条件留在工程里，授权状态不明时单独提醒用户。署名不能证明已获授权。

## 写出能直接贴的两段话

用 [post.json](../example/post.json) 理解字段，在本期 PROJECT/edit 下新写 post.json，正式项目删掉 demo 或设为 false。stem 是无扩展名的成片文件名，和展示标题可以不同。

- 标题只给一个，含空格标点最多 20 个字符。已有定稿直接用。如果锁定标题超限，说明冲突并保留原稿。
- 抖音从片里最具体的一问或一个动作切入。小红书把问题放回真实使用场景，写清当时怎么判断。每端两三句、一段、只讲一件事。保留本人语气，不添虚构经历、引导关注、备选标题、制作备注或长摘要。
- 两端共用 music.credit，单独一行，开头用「配乐」「音乐」或「BGM」。有配乐时 mode 为 file 或 compose，必须给出署名。由本工程混音时也可把同一行写进 film.json 的 music.credit，工具将两者比对。无配乐用 `{"mode":"off"}`，不输出署名行。
- 两端 tags 各写 5 个不带井号、空格的短词。脚本生成最后一行的井号和半角空格。最终文件顺序为标题、空行、抖音块、空行、小红书块。平台名单独一行，正文、署名和标签分别成行。

## 先查同平台的话题

1. 分开查两端。先搜片中的概念、任务和方法，再用通俗说法、上位词、使用场景或目标人群扩展。优先让前三个词直接命中本期，另外一两个可稍远。例如讲 AI 处理办公表格，也可以查 AI 办公、数据分析、工作流。别拿只有形式相似的宽泛词凑数。
2. 每端恰好 5 个不同的已有话题。**优先选满 5 个贴题的词，相关性相当时优先累计播放或浏览达 200 万的词。** 细分词可以低于这个量。避免同义堆叠、自造话题和大小写变体。一个平台的数据不能替另一个平台作证。
3. 抖音可从创作者中心的抖音指数查话题，选择抖音、累计总量、播放量，按同名话题核对，w 表示万。小红书看话题页或笔记灵感中该话题的「次浏览」。留意界面变化，别将近期趋势、参与人数、作品点赞或播放量填成话题累计量。
4. 无累计量时，打开同平台公开作品，确认正文里确实带有完整的目标话题，记录作品主题和原链接，views 填 null。只有正文提到关键词不够。保存干净链接，移除登录态、令牌和追踪信息。
5. 用浏览器或已有可核查的记录完成上述工作。优先复核项目已有来源并按真实核查日期记录。如果仍不够，继续查近义词和相邻场景。确实无法访问且无可复用证据时，先做好影片、字幕、双封面和两段文案草稿，列出还缺哪些来源。不要编造数据或用 demo 绕过检查。恢复访问后只补证据和组包。

在 post.json 同目录写 topic-metrics.json。下面仅示范两种证据的结构。替换占位符，默认每端各 5 行，每个入选词对应同平台一行。可以保留额外候选。脚本只查字段、域名、链接形态与对应关系，页面内容和语义由你核实。

~~~json
{
  "as_of": "YYYY-MM-DD",
  "douyin": [
    {
      "tag": "实际话题名",
      "fit": "对应片中哪一步",
      "evidence": "topic_count",
      "views": 0,
      "source": "https://creator.douyin.com/creator-micro/creator-count/arithmetic-index/analysis?topic=实际话题ID"
    }
  ],
  "xiaohongshu": [
    {
      "tag": "实际话题名",
      "fit": "对应片中哪一步",
      "evidence": "explicit_hashtag",
      "subject": "带此话题的作品主题",
      "views": null,
      "source": "https://www.xiaohongshu.com/explore/替换成实际笔记ID"
    }
  ]
}
~~~

两种证据可在两端混用。topic_count 填实际非负整数，示例中的 0 只在确实显示零时使用。作品证据接受抖音 /video/数字ID 和小红书 /explore/、/discovery/item/ 或 /search_result/ 后接 24 位笔记 ID。短链先打开核对最终地址。

## 两张封面分开排

- 9:16 竖图 1080 × 1920，重要信息留在居中 3:4 区域。4:3 横图 1440 × 1080，单独摆放主体和文字。禁止横向拉伸、给竖图补边或只截中间一条。
- 真人优先从无字幕清版、原片或原照片选有相关表情或动作的清晰帧。看几帧再定，两版可以换帧。保留头顶、下巴、眼睛、关键手势和演示物。横版可把标题放在脸旁留白处。只有带字幕的版本时，选能自然避开字幕的帧。
- 图解从可编辑源挑出最能说明问题的物件和动作。参考 [cover.cjs](../example/cover.cjs) 单独设计本期两套构图。模块按 portrait 和 landscape 各执行一次，传入 c、pen、width、height、layout、font、title 和 loadImage。坐标单位为实际像素。可用异步函数和 `await loadImage(require("node:path").join(__dirname, "frame.png"))` 读本地照片。只运行自己编写或已审查的代码。
- 已有定稿时直接把 cover.final.png 和 cover.landscape.png 放到 post.json 旁，省略 --draw。需要单独试封面时先建一个新的空目录，执行 `node scripts/covers.cjs PROJECT/edit/post.json PROJECT/edit/cover.cjs PROJECT/work/cover-proof`。
- 看原图，再看工作区的 portrait-3x4.png 和 landscape-112x84.png。缩小后标题、脸或物件仍要一眼可辨。压脸或字太小就重排。

## 运行和交付

在 Skill 目录运行，PY 含义见[运行说明](run.md)。PROJECT 用本期项目绝对路径，输出指定尚不存在的目录。下列命令选一条。

~~~sh
# 全片渲染、检查和本地组包连着跑，输出在 master/delivery
PY scripts/produce.py PROJECT/edit/film.json PROJECT/work/master --publish PROJECT/edit/post.json --draw PROJECT/edit/cover.cjs

# 已有本工具的完整 master，或只改文案和封面
PY scripts/publish.py PROJECT/work/master PROJECT/edit/post.json PROJECT/delivery --draw PROJECT/edit/cover.cjs

# 外部成片和已定稿的两张 PNG，默认找同名字幕
PY scripts/publish.py PROJECT/movie.mp4 PROJECT/edit/post.json PROJECT/delivery --srt PROJECT/locked.srt
~~~

只有明确要单个平台时给 publish.py 加 `--platform douyin` 或 `--platform xiaohongshu`。要复用其他位置的证据，可在 post.json 设 evidence 相对路径。组包失败时修正输入，单跑 publish.py 即可。完整演示工程只输出 demo_only，不作正式交付。

~~~text
delivery/
  复制文案.html
  publish_ready/本期片名/
    本期片名.mp4
    本期片名.srt
    cover.final.png
    cover.landscape.png
    publishing-package.md
  work/
    checks.json
    topic-metrics.json
    portrait-3x4.png
    landscape-112x84.png
~~~

打开实际包内文件比对版本。点复制标题、复制抖音、复制小红书，逐字核对，正文不带平台名。测试时用隔离浏览器模拟剪贴板或保留用户剪贴板内容。无法实测要说清。离线页支持手动复制。将发布目录和复制页直链给用户，默认不压缩。

后续修订先读当前文案和手改，在工作目录生成候选，连同复制页一起复核。备份旧版后沿用用户原路径，保留不明文件和独立成果。不要把调研、音乐记录、操作说明或技术检查混进五个文件。
