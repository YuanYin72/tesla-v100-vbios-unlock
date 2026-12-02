# ---------------------------------------------------------------------------
# 用途: 层②+③ 一次跑完：起 RTCore64 → 写 HBM PLL strap → 写两个 xbar 分频 → -lgc 锁顶
# 动哪个字段/寄存器: BAR0 0x98BC98(N) / 0x136404(M) / 0x136E04(M) + nvidia-smi -lgc
# 输入: 见下面 param（默认值 = 本卡定稿值，换卡/换固件请自己重推，别照抄）
# 回退: nvidia-smi -rgc ； python mempll.py write 65 --go ； python xbset.py 27 ；或重启（掉电即回）
# 对应 docs: docs/01-injection.md · docs/04-xbar-domains.md · docs/06-memory-clock.md
# 注意: 需要管理员权限 + 已安装 MSI Afterburner（提供 RTCore64.sys；本仓库不打包驱动）。
# ---------------------------------------------------------------------------
param(
    [int]$MemN   = 82,      # HBM strap N：f = 27 * N / (M*P)，原厂 N=65 -> 877.5 MHz；82 -> 1107
    [int]$XbarM  = 22,      # xbar0 后分频 M（0x136404），原厂 27；22 -> ~1776 MHz
    [int]$XbarEM = 22,      # xbarE 后分频 M（0x136E04），原厂 27；22 -> ~1740 MHz
    [int]$SmCap  = 2197,    # nvidia-smi -lgc 上限（真跑顶 = 阶梯顶 2197）
    [string]$Python = 'python'
)

$ErrorActionPreference = 'Continue'
$root = $PSScriptRoot
$log  = Join-Path (Get-Location) 'apply_runtime.log'

function L($s) {
    $line = '{0}  {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $s
    Add-Content -Path $log -Value $line -Encoding UTF8
    Write-Host $line
}
function Run($script, [string[]]$args2) {
    $out = & $Python -I (Join-Path $root $script) @args2 2>&1 | Out-String
    L ("{0} {1} -> rc={2}" -f $script, ($args2 -join ' '), $LASTEXITCODE)
    foreach ($l in (($out -split "`r?`n") | Where-Object { $_.Trim() })) { L ("   | " + $l.Trim()) }
}

$ident = [Security.Principal.WindowsIdentity]::GetCurrent()
if (-not ([Security.Principal.WindowsPrincipal]$ident).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Host '需要管理员权限（RTCore64 / BAR0 写入）。请用管理员 PowerShell 重跑。' -ForegroundColor Red
    exit 2
}

L ('=== apply runtime: MemN={0} XbarM={1} XbarEM={2} SmCap={3}' -f $MemN, $XbarM, $XbarEM, $SmCap)

# 等卡上线（设备重启后 PnP 重新枚举需要时间）
$ok = $false
for ($i = 0; $i -lt 12; $i++) {
    $smi = ((& nvidia-smi --query-gpu=name --format=csv,noheader 2>&1 | Out-String).Trim())
    if ($smi -and ($smi -notmatch 'failed|err')) { $ok = $true; L "gpu ok after $($i*5)s: $smi"; break }
    Start-Sleep -Seconds 5
}
if (-not $ok) { L '❌ nvidia-smi 读不到卡：先解决驱动状态再跑这个脚本'; exit 3 }

L ('before: ' + ((& nvidia-smi --query-gpu=driver_version,vbios_version,clocks.sm,clocks.max.sm,clocks.max.memory,power.max_limit,clocks.mem --format=csv,noheader 2>&1 | Out-String).Trim() -replace '\s+', ' '))

# RTCore64（第三方签名驱动，本仓库只调用不打包）
$q = (& sc.exe query RTCore64 2>&1 | Out-String)
if ($q -match 'RUNNING') {
    L 'RTCore64 already running'
} elseif ($q -match 'STOPPED') {
    L ('RTCore64 start: ' + ((& sc.exe start RTCore64 2>&1 | Out-String).Trim() -replace '\s+', ' '))
} else {
    L '❌ 没有找到 RTCore64 服务：请自行安装来源可信的 MSI Afterburner（本仓库不分发驱动）。'
    exit 4
}

Run 'mempll.py' @('write', "$MemN", '--go', '--force')
Start-Sleep -Seconds 2
Run 'xbset.py'  @("$XbarM")
Run 'pllset.py' @('xbarE', "$XbarEM")

$lg = ((& nvidia-smi -lgc 0,$SmCap 2>&1 | Out-String).Trim() -replace '\s+', ' ')
L "lgc: $lg"

L ('after: ' + ((& nvidia-smi --query-gpu=clocks.sm,clocks.max.sm,clocks.mem,power.limit,temperature.gpu --format=csv,noheader 2>&1 | Out-String).Trim() -replace '\s+', ' '))
L 'DONE  验收请按 docs/09：nvidia-smi 读回 + ffma.py + memsoak.py'
Write-Host ''
Write-Host '回滚： nvidia-smi -rgc ; python tools\mempll.py write 65 --go ; python tools\xbset.py 27 ; python tools\pllset.py xbarE 27（或重启，掉电即回）' -ForegroundColor Yellow
