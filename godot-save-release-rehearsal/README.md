# Godot 发版存档演练

第一次从源码运行请看[仓库根目录的复跑步骤](../README.md)。以下命令均在包含 `build.py` 的本目录执行。本项目采用 [MIT 许可证](../LICENSE)。

用两个带测试入口的 Windows x64 Release 包，检查老玩家能否在新版继续游戏。示例《Tidewatch》里，V1 拿到潮汐罗盘并保存，V2 读档后点亮灯塔、再次保存并退出。全新 V2 进程必须同时看到罗盘和亮起的灯塔。第二项能识别新版漏存后又读回旧档的情况。

## 从发布包复跑

在本目录用 Windows x64 和 Python 3.12 运行。只需标准库，执行发布包无需编辑器。

```powershell
python -B rehearse.py build/v1/Tidewatch.exe build/v2/Tidewatch.exe
```

第二个参数换成 `build/renamed/Tidewatch.exe` 即为故障组。在有三个包的目录中，`python -B -m unittest -v` 一次复查两组及启动失败、超时、隔离失败。需要留档时可把单组命令的标准输出重定向到 `report.json`。发布流程读单组命令的退出码，故障组预期为 1。

| 组合 | 本次实测 | 报告 |
|---|---|---|
| 1.0.0 → 2.0.0 | 退出 0。重启后罗盘在，灯塔亮 | [正常组](evidence/normal.json) |
| 1.0.0 → 2.0.0 只改项目名 | 退出 1。游戏进程全部返回 0，首次 `v2.load` 缺档、无罗盘 | [改名组](evidence/renamed.json) |

工具退出码为 0 通过、1 进度不符、2 启动或输入失败、3 超时、4 隔离失败、5 入口应答无效、6 游戏或存读档错误。每个进程默认限时 15 秒，`--timeout` 可指定秒数。

## 从源码导出示例

从 [Godot 4.8 stable 官方归档](https://godotengine.org/download/archive/4.8-stable/) 获取标准 Windows x86_64 编辑器和同版标准导出模板。从 TPZ 这个 ZIP 文件里取出 `templates/windows_release_x86_64.exe`。把它和 `Godot_v4.8-stable_win64.exe` 放在本目录的 `.tools/`，执行 `python -B build.py`。已有工具可通过 `--godot`、`--template` 传入各自的文件路径。导出脚本在临时工程中用同一份源码生成三个内嵌 PCK 的 EXE，产物留在 `build/`，不进 Git。

## 入口与隔离

只运行可信、关闭云同步、启动时不会自动读写的测试包。环境变量重定向无法约束任意 EXE。接入自己的游戏时，把 [入口](example/trial.gd) 的取物、点灯和读写调用接到正常游戏函数，并对应调整 [断言](rehearse.py)。[示例菜单](example/main.gd)与入口共用 [voyage.gd](example/voyage.gd)。入口只在带 `--rehearse` 的启动中执行，面向玩家分发时移除测试入口。

每次演练新建空目录，只给子进程设置临时 APPDATA 等环境变量。示例关闭桌面文件日志。两包先各启动一次，核对 `user://` 和 `OS.get_user_data_dir()`，父进程再检查目录边界、重解析点和零文件。通过后每次执行游戏动作前再次核对该版本的路径。两版路径在根内但不同时仍让 V2 实读，以定位缺档。工具不搬运、解析或上传存档，退出时清理临时目录。

详见[查重与取舍](prior-art.md)和[实测环境及证据](evidence/README.md)。下一轮最值得验证的是已发行游戏从默认路径切换到固定的自定义用户目录时，现有寻档逻辑能否接回旧进度。
