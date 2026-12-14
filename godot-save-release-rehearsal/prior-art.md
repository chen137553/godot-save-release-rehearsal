# 发版前存档验证的已有覆盖

2026-12-14 核对公开文档、示例和可取得的实现。最接近的是 [Godot Release Lab 1.0.0 Free](https://y1uda.itch.io/godot-release-lab)。它可以让旧版实际写档，但会给各阶段复制一份冻结存档。这样拿到的新版即使找不到玩家原来的目录，也可能读到副本。它也不会重启新版来复查新版刚写的进度。

**决定只补默认路径交接和新版冷启动复查。** 所查单项方案中没有一项实质覆盖四栏。现成组合仍需写代码控制子进程、验证路径和安排二次启动，没找到能只靠配置跑通整条链的组合。原型使用现成的 Godot 发布模板、游戏自己的存读档函数和 Python 标准库。比较范围只用于这次开发取舍，不能说明需求规模、采用情况或首创性。

## 判定口径

① 同一任务接收两个已导出的游戏包，允许预埋薄入口。② 旧版进程在本轮实际写出进度。③ 两版自然解析到同一隔离存档目录，不能用两份副本替代。④ 新版实读、实存，进程退出后再次启动并断言指定进度。⑤ 有供发布流程使用的报告和退出码，这一栏可以只针对工具本身的检测对象。

“部分”表示有相关操作但缺关键步骤，“未见”限于下列公开版本与用法。能自行编程扩展不算已有覆盖。

| 方案 | ① 两包 | ② 旧写 | ③ 同目录 | ④ 新读存重启 | ⑤ 报告和退出码 |
|---|---|---|---|---|---|
| Godot Release Lab 1.0.0 Free | 有 | 有 | 未见，分阶段复制 | 部分，新版单次运行 | 有 |
| ContinuityLab 0.2.0-alpha | 有，按版配置启动命令 | 部分，可调用保存动作 | 未见，按版复制 | 部分，同进程重读 | 有 |
| Save Shape Check 0.2.0 | 未见 | 未见 | 未见 | 未见 | 有 |
| savegame-compat 0.1.1 | 未见 | 未见 | 未见 | 未见 | 有 |
| Godot Save Schema Guard 0.1.8 | 未见 | 未见 | 未见 | 未见 | 有 |
| Gua | 部分，可启动场景或连接游戏 | 未见 | 部分，可传环境变量 | 部分，有运行时断言 | 有，配合 NUnit |
| godot-e2e | 部分，启动项目 | 未见 | 未见 | 部分，有进程和状态断言 | 有，配合 pytest |
| godot-qa | 未见 | 未见 | 未见 | 部分，场景内断言 | 有 |
| Godot Save Compatibility Lab | 未见 | 未见 | 部分，单工程临时目录 | 未见 | 有，控制台与退出码 |

## 实现依据

- **Godot Release Lab**。查阅[发行页](https://y1uda.itch.io/godot-release-lab)和[作者说明](https://booth.pm/ja/items/9370526)，静态检查发行页公开提供的 `Godot-Release-Lab-1.0.0-Free.zip`。包内 `docs/protocol.md` 第 43–47 行说明每阶段的根和保存位置。`samples/orchard/game.gd` 与 `addons/release_lab/sample_bridge.gd` 将真实游戏函数指向阶段目录。`lab/core.py` 第 448–481 行由旧版 seed 写出，冻结后复制到各自的 save 目录，只有 candidate 跑新版，verify 也没有再次加载新版写出的档。`lab_cli.py` 第 62–63 行给 JSON 和 0、1、2。仅查阅免费版，未购入或推断 Pro 的内部能力，未再分发其代码和素材。
- **ContinuityLab**。[配置示例](https://github.com/kaykriz/continuitylab/blob/33652a16e01f0b40d8f0f0ce5210d3336eb27f3b/examples/demo-project/continuitylab.json)和[进程适配器](https://github.com/kaykriz/continuitylab/blob/33652a16e01f0b40d8f0f0ce5210d3336eb27f3b/src/continuitylab/adapters/process.py#L107-L131)允许为两个版本提供命令与环境。[协议](https://github.com/kaykriz/continuitylab/blob/33652a16e01f0b40d8f0f0ce5210d3336eb27f3b/docs/ADAPTER_PROTOCOL.md#L146-L167)向游戏传存档路径。[会话实现](https://github.com/kaykriz/continuitylab/blob/33652a16e01f0b40d8f0f0ce5210d3336eb27f3b/src/continuitylab/core/session.py#L465-L523)从已有样本分别复制两份。`_save_reload_check` 在同一会话调用保存动作后按返回路径重载，未重启候选版。[发布检查](https://github.com/kaykriz/continuitylab/blob/33652a16e01f0b40d8f0f0ce5210d3336eb27f3b/src/continuitylab/cli/main.py#L803)有退出码。即便给两个进程设相同 APPDATA，显式传入的副本路径仍跳过默认寻档。
- **Save Shape Check**。[商店说明](https://store.godotengine.org/asset/karrden/godot-save-shape-check/)、[v1 样本](https://github.com/karden335/godot-save-shape-check/blob/624b0742e997aaa1bf514247fe018e1db49dcc19/fixtures/v1.json)、[CLI](https://github.com/karden335/godot-save-shape-check/blob/624b0742e997aaa1bf514247fe018e1db49dcc19/save_shape_check.py#L54-L85)和[编辑器分析器](https://github.com/karden335/godot-save-shape-check/blob/624b0742e997aaa1bf514247fe018e1db49dcc19/addons/save_shape_check/save_shape_analyzer.gd#L93-L137)对比 JSON 路径与类型。项目改名不会引起两份 JSON 的形状差异。
- **savegame-compat**。[Skyfarer 配置](https://github.com/KanadeK/savegame-compat/blob/b1f825970eaa1a2d9f670b9cf40e3177b8e42f0a/examples/skyfarer/savegame.config.json)定义迁移和不变量。[校验代码](https://github.com/KanadeK/savegame-compat/blob/b1f825970eaa1a2d9f670b9cf40e3177b8e42f0a/src/migration.js#L241-L280)两次处理提交的样本，检验迁移确定性。[CLI](https://github.com/KanadeK/savegame-compat/blob/b1f825970eaa1a2d9f670b9cf40e3177b8e42f0a/src/cli.js#L156-L174)可写 JSON、HTML。两次迁移都没有发起游戏重启。
- **Godot Save Schema Guard**。[说明](https://pypi.org/project/godot-save-schema-guard/0.1.8/)、[链配置](https://github.com/NonniGB/godot-production-toolkit/blob/853277e26dfbb119bc14745c17efb97bf204c57f/godot-save-schema-guard/examples/migrations/chain.toml)及[实现](https://github.com/NonniGB/godot-production-toolkit/blob/853277e26dfbb119bc14745c17efb97bf204c57f/godot-save-schema-guard/src/godot_save_guard/migration.py#L93-L107)用输入输出文件串起外部迁移命令。[命令可启动子进程](https://github.com/NonniGB/godot-production-toolkit/blob/853277e26dfbb119bc14745c17efb97bf204c57f/godot-save-schema-guard/src/godot_save_guard/migration.py#L206-L249)，[CLI 按严重度退出](https://github.com/NonniGB/godot-production-toolkit/blob/853277e26dfbb119bc14745c17efb97bf204c57f/godot-save-schema-guard/src/godot_save_guard/cli.py#L347-L353)。把整条演练另写成外部命令依然需要开发。
- **Gua**。[文档](https://core.gua-project.dev/godot/testing/)、[真实 Godot 集成测试](https://github.com/gua-project/gua/blob/bc7cec365f09741d0e32a316cec700880e5ac576/bindings/dotnet/tests/Gua.Godot.Visual.Integration.Tests/GodotVisualIntegrationTests.cs#L194-L230)、[场景宿主](https://github.com/gua-project/gua/blob/bc7cec365f09741d0e32a316cec700880e5ac576/bindings/dotnet/src/Gua.Testing.Godot/GodotSceneTestHost.cs#L303-L339)和[选项](https://github.com/gua-project/gua/blob/bc7cec365f09741d0e32a316cec700880e5ac576/bindings/dotnet/src/Gua.Testing.Godot/GodotSceneTestHostOptions.cs)显示可选可执行文件、场景、环境和重置策略。仍需编写跨版本测试来实现存档交接和重启检查。
- **godot-e2e 与 godot-qa**。前者的[最小测试](https://github.com/RandallLiuXin/godot-e2e/blob/ae6219f6e758a0f29bd243c8f963417fe4d63c36/examples/minimal/tests/e2e/test_basics.py)通过 [Python 启动器](https://github.com/RandallLiuXin/godot-e2e/blob/ae6219f6e758a0f29bd243c8f963417fe4d63c36/python/godot_e2e/launcher.py#L107-L125)连接运行中的项目。后者的[场景示例](https://github.com/youichi-uda/godot-qa/blob/de2dad3f1a31ea3ad19dfd03132a562f4559a258/fixture/tests/qa/smoke.json)交给[场景运行器](https://github.com/youichi-uda/godot-qa/blob/de2dad3f1a31ea3ad19dfd03132a562f4559a258/addons/godot_qa/runner.gd#L151-L183)执行。两者都还需要编排发布包及磁盘交接。
- **Godot Save Compatibility Lab**。[四个示例](https://github.com/youdozi/godot-save-compatibility-lab/blob/f1310801f0cc233b90ef431bbb55f4057497128a/README.md)、[主程序](https://github.com/youdozi/godot-save-compatibility-lab/blob/f1310801f0cc233b90ef431bbb55f4057497128a/main.gd#L19-L65)和[迁移实现](https://github.com/youdozi/godot-save-compatibility-lab/blob/f1310801f0cc233b90ef431bbb55f4057497128a/migrate_save.gd)用新临时目录验证预制输入、输出和异常保护。`--verify` 在同一进程里跑两轮，输入来自工程资源。

另看过 [Godot Save Compatibility Guard](https://karrden.itch.io/godot-save-compatibility-guard) 的公开说明，涉及样本迁移和 CI。收费部分未取得源码，未作为已验证的实现计入表中。
