# YT 微信表情工坊

![泡芙挥手 · 微信表情工坊](docs/images/cover.q90.webp)

给 Codex 一张人物、宠物或原创角色的照片，选一种画风，就能做出 **16 张微信静态表情，有字、无字各一套**。

## [📖 查看文字版教程 ↗](https://www.yuntuagi.cn/learning/tools/yt-emoji-maker)

| 想做什么 | 从这里开始 |
| --- | --- |
| 直接用视频里的表情 | [泡芙 ZIP · 写实和手绘](https://github.com/yuntu2026/yt-emoji-maker/releases/download/v2.5.0/yt-emoji-maker-paofu.zip) · [灰灰 ZIP · 写实](https://github.com/yuntu2026/yt-emoji-maker/releases/download/v2.5.0/yt-emoji-maker-huihui.zip) |
| 用自己的照片做 | [下载 yt-emoji-maker.zip](https://github.com/yuntu2026/yt-emoji-maker/releases/latest/download/yt-emoji-maker.zip) · [安装和使用](#安装和使用) |
| 看泡芙的 24 种画风 | [选画风](#第一次使用) · [离线演示](#离线演示) |
| 准备发布 | [微信投稿和小红书套图](#画风与宣传) · [版本与校验值](https://github.com/yuntu2026/yt-emoji-maker/releases/latest) |

解压后，按画风打开「有字」或「无字」文件夹，挑喜欢的 PNG 添加到微信自定义表情即可。每种画风各有 16 个表情，无需安装 Skill。[成品包校验值](https://github.com/yuntu2026/yt-emoji-maker/releases/download/v2.5.0/yt-emoji-maker-examples-SHA256SUMS.txt)

![泡芙在呢 · 深浅底预览](docs/images/preview.q90.webp)

## 第一次使用

上传照片，输入「做一套表情包」。助手会结合照片推荐一款画风。回复数字即可开始，回复「更多」看其他 18 种，回复「你挑」交给助手。默认 16 张日常反应，有字、无字各一份。想先确认形象可以说「3，先看一张」。已经指定画风会直接做。

![六种常用画风对照，示例角色为泡芙](docs/images/styles.q90.webp)

<details>
<summary>更多画风 · 展开查看泡芙的另外 18 种画法</summary>

![泡芙 7–12](docs/images/styles-07-12.q90.webp)

![泡芙 13–18](docs/images/styles-13-18.q90.webp)

![泡芙 19–24](docs/images/styles-19-24.q90.webp)

</details>

聊天包完成后，选 A 只做微信投稿材料，选 B 只做小红书宣传套图，选 C 两项都做，选 D 就此结束。A 和 C 的投稿默认有字，也可回复「C，无字版」。未选时不制作额外材料。已经明确说过的选项不用再确认。由本人决定是否上传。

## 安装和使用

从 v2.5.0 起，正式版 Skill ZIP 自带更新检查。旧用户先备份并换装一次新版，保留自己的作品目录。支持执行命令的助手每次使用前可用 Python 3.9+ 检查 GitHub 正式版，校验下载后备份并更新。无需额外安装云途工具，不发送照片或作品。离线、缺少 Python 或本地文件有改动时沿用现有版本。可在安装目录创建 `.no-update` 关闭检查。备份在 skills 同级的 `.yt-backups` 下。此功能仅更新 Skill。

v2.5.0。建议使用支持看图和生图的 Codex。本地导出已在 Windows 测试，需要 Python 3.10+、Pillow、NumPy 和中文字体。下载包不含模型、字体或 Python 环境。

[新版用法与续做](references/workflow.md) · [逐图复核](references/anatomy-check.md) · [本地回归测试](scripts/test_regression.py)

解压后把 yt-emoji-maker 整个目录放进 ~/.codex/skills/，确保 SKILL.md 在该目录第一层。重新打开会话，附上照片后输入以下请求。

> 用 $yt-emoji-maker 把泡芙做成一套日常表情包。先看一张定妆图。

> 第 2 张改成“笑出声”，第 8 张换成泡芙趴着打哈欠，其他不动。再出两页分享图。

支持多张参考图，最终还原度取决于生图工具。本地切图和打包不联网，生图会使用当前会话的模型能力和相应额度。生成新图时，参考照片会提供给当前会话使用的图像服务。离线导出演示无需发送照片。只需读取素材和写入作品目录，无需微信或小红书登录权限。仅使用有权处理的素材。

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

![泡芙的微信专辑横幅](docs/images/album.q90.webp)

![泡芙的小红书套图](docs/images/social.q90.webp)

[24 种画风](references/styles.md) · [微信投稿教程](references/submission.md) · [小红书 3:4 套图](references/social.md)

直接说「用泡芙的这三张照片做 16 张写实照片贴纸，微信专辑用无字版，另做一套可爱的小红书宣传图」。助手负责按角色编排场景、拟文案和核对画面。只需本包、Python 依赖、中文字体以及会话中的生图能力。已有成品可离线排版。示例 paofu.json 使用泡芙的 16 张表情和专属横幅、封面、图标，可直接离线导出。示例署名仅供教学，请勿将演示素材作为自己的作品投稿。

需要微信投稿示例时运行 python scripts/pack.py examples/paofu.json album-demo --submit。需要小红书套图时运行 python scripts/social.py examples/paofu.json demo social-demo。教学时展示无字原画、聊天成品、单独设计的横幅封面图标、投稿包内的打开我.html、单独的宣传图 ZIP。提交审核由作者自行完成。

## 常见问题

<details>
<summary>想先看一张，再决定整套的画风，怎么说？</summary>

上传照片后回复「先看一张定妆图」。要对比其他画法，回复「更多」，看完泡芙的示例再选编号。

</details>

<details>
<summary>为什么本地导出时找不到中文字体？</summary>

先确认本机有可用的中文字体，在导出命令后追加 --font "字体文件路径"，换一个输出目录重试，再打开深浅底对照图检查文字。

</details>

<details>
<summary>只想在聊天里用，会自动上传照片或投稿吗？</summary>

生成新图时参考照片会交给当前会话的图像服务。聊天包完成后选 D 即可结束，不会自动投稿。只跑内置离线示例无需发送照片。

</details>

## 使用与分享

这个项目采用 [MIT 协议](LICENSE.txt)，你可以免费使用、修改，也可以用它接单赚钱。

如果它真的帮你赚到了钱，欢迎回来告诉我一声。我也挺想知道，大家用它做出了什么有意思的东西。

如果觉得好用，欢迎给项目点个 Star。

---

想学 AI，欢迎来社群一起做项目。想聊工具开发或企业培训，可以加微信 `TQwendao`（云途本人）。

<p align="center"><a href="https://www.yuntuagi.cn/learning"><picture><source media="(max-width: 740px)" srcset="https://raw.githubusercontent.com/YuntuTech/.github/main/profile/links/study-small.q90.webp"><img src="https://raw.githubusercontent.com/YuntuTech/.github/main/profile/links/study.q90.webp" width="24%" alt="免费AI学习"></picture></a> <a href="https://www.yuntuagi.cn/software/skills"><picture><source media="(max-width: 740px)" srcset="https://raw.githubusercontent.com/YuntuTech/.github/main/profile/links/download-small.q90.webp"><img src="https://raw.githubusercontent.com/YuntuTech/.github/main/profile/links/download.q90.webp" width="24%" alt="开源项目下载"></picture></a> <a href="https://www.yuntuagi.cn/enterprise?tab=services"><picture><source media="(max-width: 740px)" srcset="https://raw.githubusercontent.com/YuntuTech/.github/main/profile/links/services-small.q90.webp"><img src="https://raw.githubusercontent.com/YuntuTech/.github/main/profile/links/services.q90.webp" width="24%" alt="企业服务"></picture></a> <a href="https://www.yuntuagi.cn/community"><picture><source media="(max-width: 740px)" srcset="https://raw.githubusercontent.com/YuntuTech/.github/main/profile/links/join-small.q90.webp"><img src="https://raw.githubusercontent.com/YuntuTech/.github/main/profile/links/join.q90.webp" width="24%" alt="加入云途"></picture></a></p>
