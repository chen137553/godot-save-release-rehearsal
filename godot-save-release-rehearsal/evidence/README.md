# Windows 发布包实测记录

2026-12-14，Windows 11 家庭版 26H2 x64（10.0.26300.10253），Python 3.12.10，演练脚本 0.1.0，PowerShell 7.7.0，Git 2.55.0.windows.2。Godot 标准编辑器 `4.8.stable.official.6b1d9928d`，同版 Windows x86_64 Release 模板，渲染模式 GL Compatibility。三包均由 `--export-release` 导出，测试启动的是独立 EXE，`--headless` 只用于无窗口运行。

## 两轮结果

| 检查 | [正常](normal.json) | [只改新版项目名](renamed.json) |
|---|---|---|
| V1 与 V2 预检 | 均在新根内，0 文件，同一路径 | 均在另一新根内，0 文件，不同路径 |
| V1 正常保存 | 有罗盘，灯塔未亮，产生 1 个文件 | 同左 |
| V2 首次加载 | 有罗盘，灯塔未亮 | 预期读到罗盘，实际缺档、无罗盘 |
| V2 点灯并保存 | 成功 | 停在首次读取，避免用空进度覆盖 |
| V2 退出后新进程加载 | 有罗盘，灯塔亮 | 未执行 |
| 子进程退出码，含预检 | 0、0、0、0、0 | 0、0、0、0 |
| 命令实际退出码 | 0，全部通过 | 1，`progress_mismatch`，`v2.load` |

两份 JSON 是命令输出，已另核对操作系统收到的退出码。每轮独立生成 `run_id`，进程按启动顺序列出，先等待退出再启动下一进程。记录只包含包摘要、版本、阶段、进程信息、路径检查结论与进度断言。原始 stdout、stderr、用户目录、文件名和存档数据均未保存。重新导出可能产生新的资源 UID 和包摘要。

## 如何复核

在项目根目录运行下列两条命令，分别检查紧随其后的 `$LASTEXITCODE`。

```powershell
python -B rehearse.py build/v1/Tidewatch.exe build/v2/Tidewatch.exe
$LASTEXITCODE
python -B rehearse.py build/v1/Tidewatch.exe build/renamed/Tidewatch.exe
$LASTEXITCODE
```

[导出脚本](../build.py)复用同一临时工程。另逐项比对本批内嵌 PCK 的 11 个条目，只有 `project.binary` 有变化。拆分其中 8 个设置后，V1 与正常 V2 仅 `application/config/version` 不同。两份 V2 均为 2.0.0，只有 `application/config/name` 从 `Tidewatch` 变成 `TidewatchRenamed`。三个包内的场景、游戏和入口脚本字节一致。Windows [默认存档路径](https://docs.godotengine.org/en/stable/tutorials/io/data_paths.html)随项目名改变。

[五项集成检查](../test_rehearsal.py)全部通过。缺失 V2 包返回 2，极短期限触发超时返回 3。只把 V2 收到的预期根改成另一个测试路径时，实际 APPDATA 仍在隔离目录内，返回 4，执行到 `v2.probe` 即停止，V1 尚未写入。

还用一次性工程做了反向验证。让 V2 游戏函数在灯亮时直接回报保存成功却不写盘。五个进程仍都返回 0，命令在 `v2.restart.load` 返回 1，实际罗盘仍在、灯塔未亮。这个临时负例已清理，未改动上述两组包或示例。

## 来源和边界

- [Godot 官方 4.8 stable](https://github.com/godotengine/godot/releases/tag/4.8-stable) 使用 [MIT 许可证](https://github.com/godotengine/godot/blob/4.8-stable/LICENSE.txt)，依赖见[第三方声明](https://github.com/godotengine/godot/blob/4.8-stable/COPYRIGHT.txt)。编辑器 ZIP 的 SHA-256 与官方发布摘要一致。仅从官方 TPZ 分段提取 Windows Release 成员，校验该成员 ZIP CRC，解压后 SHA-256 为 `582330ed96d4981bc408e6db5cf2c46033c5e46c43254f229a6ab1ee1711f9eb`。
- Python 仅用[标准库](https://docs.python.org/3.12/license.html)（PSF License）。提交只含自写源码、说明和脱敏结果，未复制竞品代码、示例或资产。另行分发引擎二进制时按 [Godot 许可指南](https://docs.godotengine.org/en/stable/about/complying_with_licenses.html)附上声明。
- 本次只验证自有最小示例的指定路径，不涉及真实玩家数据或第三方采用。没有公开发布、扶持申请或外部使用量数据。
