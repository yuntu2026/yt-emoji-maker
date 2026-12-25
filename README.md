# 云途表情工坊 · yt-emoji-maker

把人物、宠物或原创角色做成一套微信静态表情。Agent 看图、编动作、调用可用的生图工具。脚本在本地切图、加字、压缩和打包。

[下载 yt-emoji-maker.zip](https://github.com/yuntu2026/yt-emoji-maker/releases/latest/download/yt-emoji-maker.zip) · [版本记录和校验值](https://github.com/yuntu2026/yt-emoji-maker/releases/latest)

[MIT 协议](LICENSE.txt) · v2.3.0 · 约 18 MB · 含泡芙 24 种画风图卡与离线演示。建议使用支持看图和生图的 Codex。依赖 Python 3.10 以上、Pillow、NumPy 和本机中文字体。已在 Windows 上测试本地导出。包中不含模型、字体或 Python 环境。

![泡芙在呢 · 深浅底预览](examples/preview.png)

## 第一次使用

上传照片，输入「做一套表情包」。助手会结合照片推荐一款画风。回复数字即可开始，回复「更多」看其他 18 种，回复「你挑」交给助手。默认 16 张日常反应，有字、无字各一份。想先确认形象可以说「3，先看一张」。已经指定画风会直接做。

![六种常用画风对照，示例角色为泡芙](examples/styles.png)

<details>
<summary>更多画风 · 展开查看泡芙的另外 18 种画法</summary>

![泡芙 7–12](examples/styles-07-12.png)

![泡芙 13–18](examples/styles-13-18.png)

![泡芙 19–24](examples/styles-19-24.png)

</details>

聊天包完成后，选 A 只做微信投稿材料，选 B 只做小红书宣传套图，选 C 两项都做，选 D 就此结束。未选时不制作额外材料。已经明确说过的选项不用再确认。由本人决定是否上传。

## 安装和使用

解压后把 yt-emoji-maker 整个目录放进 ~/.codex/skills/，确保 SKILL.md 在该目录第一层。重新打开会话，附上照片后输入以下请求。

> 用 $yt-emoji-maker 把泡芙做成一套日常表情包。先看一张定妆图。

> 第 2 张改成“笑出声”，第 8 张换成泡芙趴着打哈欠，其他不动。再出两页分享图。

支持多张参考图，最终还原度取决于生图工具。脚本不会主动联网，生图会使用当前会话的模型能力和相应额度。生成新图时，参考照片会提供给当前会话使用的图像服务。离线导出演示无需发送照片。只需读取素材和写入作品目录，无需微信或小红书登录权限。仅使用有权处理的素材。

升级前保留旧版和自己的修改，再替换同名 Skill 目录。卸载时移走该目录，作品仍留在原工作目录。

## 离线演示

在本目录使用 Python 3.10+ 和中文字体。Windows 可用 py 代替 python。建议使用虚拟环境。

```sh
python -m pip install -r requirements.txt
python scripts/pack.py examples/paofu.json demo
python scripts/test_pack.py
```

打开 demo/合集.png 和 demo/深浅底对照.png。聊天目录是 240 像素透明单图。复制 examples/paofu.json 到同目录，修改 labels 后换一个输出目录再次运行即可。输出不覆盖已有成果。找不到中文字体时追加 --font "字体文件路径"。脚本需要透明底或可指定色键的纯色底，实拍照片需先经生图工具绘制。更多用法见 [SKILL.md](SKILL.md)。

示例为 AI 生成，演示用。第三方模型、字体、个人肖像及输入素材的授权需另行确认。投稿包为草稿，见[复核说明](references/submission.md)。

## 画风与宣传

[24 种画风](references/styles.md) · [微信投稿教程](references/submission.md) · [小红书 3:4 套图](references/social.md)

直接说「用泡芙的这三张照片做 16 张写实照片贴纸，微信专辑用无字版，另做一套可爱的小红书宣传图」。助手负责按角色编排场景、拟文案和核对画面。只需本包、Python 依赖、中文字体以及会话中的生图能力。已有成品可离线排版。示例 paofu.json 使用泡芙的 16 张表情和专属横幅、封面、图标，可直接离线导出。示例署名仅供教学，请勿将演示素材作为自己的作品投稿。

需要微信投稿示例时运行 python scripts/pack.py examples/paofu.json album-demo --submit。需要小红书套图时运行 python scripts/social.py examples/paofu.json demo social-demo。教学时展示无字原画、聊天成品、单独设计的横幅封面图标、投稿包内的打开我.html、单独的宣传图 ZIP。提交审核由作者自行完成。

## 使用与分享

这个项目采用 [MIT 协议](LICENSE.txt)，你可以免费使用、修改，也可以用它接单赚钱。

如果它真的帮你赚到了钱，欢迎回来告诉我一声。我也挺想知道，大家用它做出了什么有意思的东西。

如果觉得好用，欢迎给项目点个 Star。

接单不用事先申请，也不用在主页挂我的名字。分发软件副本或实质性部分时，请保留版权声明和 MIT 许可全文。第三方内容按各自许可使用。
