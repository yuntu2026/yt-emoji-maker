# 从新建到续做

先读本项目 SKILL.md。检查参考图能打开、看图和生图工具可用。切到安装目录，运行以下命令。只有本地导出时无需生图能力。

```sh
python -B -c "import sys,PIL,numpy; assert sys.version_info >= (3,10); sys.path.insert(0,'scripts'); import pack; print(pack.font_path(None))"
python -B scripts/test_pack.py
python -B scripts/test_regression.py
```

## 私有计划

参照 examples/paofu.json。在自己的工作目录保留原画和 plan.json。建议增加如下字段，按实际选项修改。角色、参考图分工、动作、口吻备选、额外交付的确认状态均放入计划，程序会保存在 project.json。使用独立的 project 标识，每次修订增加 version。

```json
{
  "project": "paofu-daily",
  "version": 1,
  "style": "写实",
  "character": {"mode":"原貌","refs":{"正脸":"A","全身":"B"},"features":["白胸","银黑背纹"]},
  "choices": {"album":"未确认","social":"未确认","photo":"未授权"},
  "typography": {"preset":"realistic","position":"bottom","size":68,"color":"#232B32","border":6}
}
```

写实用 realistic 简洁粗体，手绘用 rounded 配圆体，像素用 pixel 配像素字，保留原版 classic。position 可选 top 或 bottom。字体由用户提供并核实使用权限。typography.font 指定贴纸字体相对路径，或用 fallback 数组依次查找本地文件。没有匹配文件时使用可用的系统中文粗体。--font 可指定基础字体。预设调节字号、字色和描边，不附带字库。缺字或越界按报错换字体或缩短文字。

## 命令示例

```sh
python -B scripts/pack.py examples/paofu.json chat
python -B scripts/workflow.py chat 聊天/01.png 待复核 需要检查眼睛
python -B scripts/pack.py examples/paofu.json album --submit --variant 有字
python -B scripts/social.py examples/paofu.json chat promo --layout magazine --copy
python -B scripts/resume.py chat next 10 patch.png 2 --promo promo --text 就一口嘛
```

前三种产物按用户选择运行。需要联动投稿和宣传时，用 album 作为 social 和 resume 的来源，勿混用两个目录。resume 继承来源的投稿开关，--promo 指向旧宣传输出，--meaning 可改该张含义词。先看 project.json 的 plan、review、redraw、options 和 files，检查原画路径。原画、授权或字库变化时先核对。补画单图用透明 PNG。新目录内是计划、成品和可选宣传。复核新版本，避免再次使用旧 ZIP。

手改计划可用 pack.py 加 --previous chat --only 10。在新版本计划中设置 replace 对应编号，未指定编号不能偷偷变动。用新计划和新来源重做关联套图。旧版无清单时从原计划重新导出。发现错序须核对原图和计划再导出，禁止直接改清单摘要。首次计划里的语义需人工逐图配对。

聊天 ZIP 只有三套单图和两张预览。微信投稿.zip 单独解压，打开「打开我.html」。宣传 ZIP 只有页面。无字复核、文案、版本记录、失败日志和原画留在本机，不打包整个工作目录。脚本暂存完成后再移动文件，普通异常可重试，遇断电需检查临时目录及同名文件。不要并发写同一目标。
