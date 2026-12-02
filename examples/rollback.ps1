# ---------------------------------------------------------------------------
# 用途: 回滚骨架——撤销三层（锁频 / 运行期 strap / 注册表覆盖），最后重启
# 动哪个字段/寄存器: nvidia-smi -rgc；BAR0 0x98BC98(=原 N=65)；删注册表 vbios 覆盖
# 输入: 管理员权限；tools/ 与本脚本同目录；python 在 PATH
# 回退: 本身就是回退；终极是系统重启回原厂
# 对应 docs: docs/01-injection.md, docs/09-verification.md, docs/08-flashing-lessons.md
# 来源: 本项目实测清洗，占位骨架——按你的实例 id / 设备确认后再跑
# ---------------------------------------------------------------------------
# 注意：这是"把改动撤回"的骨架。逐段确认后再执行；不确定就直接系统重启（覆盖会失效）。
# 不改 flash；本脚本只撤销内存/注册表态的改动。

$ErrorActionPreference = 'Continue'
# 本脚本假设仓库结构：examples\rollback.ps1 与 tools\mempll.py 同仓库
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\tools')).Path
$py   = 'python'
if (-not (Test-Path (Join-Path $root 'mempll.py'))) {
    Write-Host "找不到 tools\mempll.py（推测路径 $root）。请把本脚本放在仓库的 examples\ 下再跑。" -ForegroundColor Red
    exit 2
}

Write-Host '[1/4] 撤销锁频 (-rgc)'
& nvidia-smi -rgc 2>&1 | ForEach-Object { Write-Host $_ }

Write-Host '[2/4] HBM strap 回原厂 N=65（877.5 MHz）'
# 仅在工具与 rtcore.py 同目录、且你知道自己在做什么时执行：
& $py -I (Join-Path $root 'mempll.py') write 65 --go --force 2>&1 | ForEach-Object { Write-Host $_ }

Write-Host '[3/4] 删除注册表 vBIOS 覆盖'
$cls = 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}'
foreach ($i in 0..49) {
    $p = Join-Path $cls ('{0:0000}' -f $i)
    if (-not (Test-Path $p)) { continue }
    $m = (Get-ItemProperty $p -Name MatchingDeviceId -ErrorAction SilentlyContinue).MatchingDeviceId
    if ($m -match 'ven_10de') {
        Remove-ItemProperty -Path $p -Name vbios -ErrorAction SilentlyContinue
        Write-Host "  cleared $p\vbios"
    }
}
Remove-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Services\nvlddmkm\Parameters' -Name vbios -ErrorAction SilentlyContinue
Write-Host '  cleared ...\nvlddmkm\Parameters\vbios'

Write-Host '[4/4] 设备重启让覆盖失效（或直接系统重启）'
# 按你的显示适配器 instance id 取消注释：
# pnputil /restart-device "<你的显示适配器 instance id>"
Write-Host '  完成。建议系统重启以确保回到原厂状态（300W / 1530 / 877）。'
