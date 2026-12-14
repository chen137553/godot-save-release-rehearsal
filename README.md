# Godot 发版存档演练

在 Windows x64 上跑两版游戏，检查更新后还能不能接着玩。旧版拿到潮汐罗盘并保存。新版读档、点亮灯塔、再保存并退出。重新启动新版后，罗盘和亮起的灯塔都要在。

## 从刚克隆的仓库复跑

以下 PowerShell 命令都在**仓库根目录**执行，也就是与 `LICENSE` 同级的目录。源码放在下一层同名子目录中。需要 Windows x64、Python 3.12 和 Godot 4.8 stable 标准版，无需安装 Python 第三方包。

1. 从 [Godot 官方归档](https://godotengine.org/download/archive/4.8-stable/) 下载 Windows x86_64 标准版编辑器 ZIP 和同版本的标准版导出模板 TPZ。两者都选非 .NET 版。
2. 用下面的命令创建工具目录。解压编辑器 ZIP，取出 `Godot_v4.8-stable_win64.exe`。以 ZIP 格式打开 TPZ，取出 `templates/windows_release_x86_64.exe`。将这两个 EXE **直接**放进刚创建的 `.tools` 目录。

```powershell
python --version
New-Item -ItemType Directory -Force -Path .\godot-save-release-rehearsal\.tools | Out-Null
```

3. 导出三个内嵌 PCK 的 Windows Release 包，然后跑五项检查。构建成功会列出 `v1`、`v2`、`renamed`，测试成功会显示 `Ran 5 tests` 和 `OK`。故障组按预期被拦截才算该项测试通过。

```powershell
python -B .\godot-save-release-rehearsal\build.py
if ($LASTEXITCODE -ne 0) { throw "Godot export failed" }
python -B .\godot-save-release-rehearsal\test_rehearsal.py -v
```

## 单独跑发布包

已有上一步生成的 EXE 时，可以跳过构建。每条命令都从空白临时目录开始，向标准输出写入一份 JSON 报告。在发布流程中读取对应的进程退出码。

```powershell
python -B .\godot-save-release-rehearsal\rehearse.py .\godot-save-release-rehearsal\build\v1\Tidewatch.exe .\godot-save-release-rehearsal\build\v2\Tidewatch.exe
$LASTEXITCODE
```

预期返回 **0**。在 [正常报告](godot-save-release-rehearsal/evidence/normal.json) 的 `v2.restart.load` 中，`has_compass` 和 `beacon_lit` 都为真。

```powershell
python -B .\godot-save-release-rehearsal\rehearse.py .\godot-save-release-rehearsal\build\v1\Tidewatch.exe .\godot-save-release-rehearsal\build\renamed\Tidewatch.exe
$LASTEXITCODE
```

预期返回 **1**。[改名报告](godot-save-release-rehearsal/evidence/renamed.json) 的 `failure_stage` 为 `v2.load`。故障包仅改变新版项目名，导致默认存档路径改变，游戏进程本身仍正常退出。

只运行可信、内置测试入口、启动时不自动读写且关闭云同步的包。环境变量隔离无法约束任意程序。参见[接入、隔离与退出码](godot-save-release-rehearsal/README.md)、[实测记录](godot-save-release-rehearsal/evidence/README.md)和[同类工具比较](godot-save-release-rehearsal/prior-art.md)。

## 许可证

本项目的脚本、示例和文档采用 [MIT 许可证](LICENSE)，署名为 Godot Save Release Rehearsal contributors。仓库不含 Godot 二进制文件。分发自行导出的游戏时，请一并遵守 [Godot 和第三方组件的许可要求](https://docs.godotengine.org/en/stable/about/complying_with_licenses.html)。
