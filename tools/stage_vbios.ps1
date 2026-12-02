# ---------------------------------------------------------------------------
# 用途: 写 vBIOS 覆盖（层①）：Class\...\NNNN\vbios (REG_BINARY)
#        + Services\nvlddmkm\Parameters\vbios = 1，然后需要「设备重启」才生效
# 动哪个字段/寄存器: 只动注册表，不动 BAR0、不动物理 flash
# 输入: -Payload <你的 payload 镜像路径>（327,680 字节的 payload，不是完整 .rom）
# 回退: Remove-ItemProperty 删掉这两处 vbios，再 pnputil /restart-device；或直接系统重启
# 对应 docs: docs/01-injection.md · examples/windows-final-repro.md
# 注意: 需要管理员权限。写错镜像会让驱动起不来——先按 docs/09 备份你的原厂镜像。
# ---------------------------------------------------------------------------
param(
    [Parameter(Mandatory = $true)]
    [string]$Payload,
    [int[]]$OnlyIndexes = @(),          # 只写指定 0000..0049 子键；留空=所有 NVIDIA 子键
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
$log = Join-Path (Get-Location) 'stage_vbios.log'
$cls = 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}'
$prm = 'HKLM:\SYSTEM\CurrentControlSet\Services\nvlddmkm\Parameters'

function L($s) {
    $line = '{0}  {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $s
    Add-Content -Path $log -Value $line -Encoding UTF8
    Write-Host $line
}

function Sha($bytes) {
    ([BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($bytes)) -replace '-', '').ToLower()
}

# --- 前置检查 ---
$ident = [Security.Principal.WindowsIdentity]::GetCurrent()
if (-not ([Security.Principal.WindowsPrincipal]$ident).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Host '需要管理员权限（HKLM 写入）。请用管理员 PowerShell 重跑。' -ForegroundColor Red
    exit 2
}
if (-not (Test-Path $Payload)) { Write-Host "找不到 payload: $Payload" -ForegroundColor Red; exit 2 }

$b = [IO.File]::ReadAllBytes((Resolve-Path $Payload))
$sb = Sha $b
L ('=== stage {0}  len={1}  sha256={2}' -f (Split-Path $Payload -Leaf), $b.Length, $sb)
if ($b.Length -ne 327680) {
    L ("⚠️ payload 长度 {0} != 327680（本项目用的 payload = rom[0x0A00:0x50A00]）。" -f $b.Length)
    L '    如果你确实用别的切片/别的卡，确认过再继续；否则中止。'
    if (-not $DryRun) { Write-Host '已中止（长度不符）。确认可继续就自己改这条检查。' -ForegroundColor Red; exit 3 }
}
if ($DryRun) { L 'DryRun: 不写入'; exit 0 }

# --- 写 Class\NNNN\vbios ---
$written = @()
foreach ($i in 0..49) {
    $n = '{0:0000}' -f $i
    $p = Join-Path $cls $n
    if (-not (Test-Path $p)) { continue }
    if ($OnlyIndexes.Count -gt 0 -and ($OnlyIndexes -notcontains $i)) { continue }
    $m = (Get-ItemProperty $p -Name MatchingDeviceId -ErrorAction SilentlyContinue).MatchingDeviceId
    if ($m -match 'ven_10de') {
        Set-ItemProperty $p -Name vbios -Type Binary -Value $b
        $v = (Get-ItemProperty $p -Name vbios).vbios
        $written += $n
        L ('staged {0} device={1} len={2} sha_ok={3}' -f $n, $m, $v.Length, ((Sha $v) -eq $sb))
    }
}
if ($written.Count -eq 0) {
    L '❌ 没有任何 NVIDIA Class 子键被写入：确认这台机器上装了 NVIDIA 显示驱动。'
    exit 4
}

# --- 打开驱动侧开关 ---
if (-not (Test-Path $prm)) { New-Item -Path $prm -Force | Out-Null; L "created $prm" }
New-ItemProperty -Path $prm -Name vbios -PropertyType DWord -Value 1 -Force | Out-Null
L 'nvlddmkm\Parameters\vbios = 1'

# --- 下一步 ---
L ('DONE  staged=' + ($written -join ','))
Write-Host ''
Write-Host '下一步（设备重启即可生效，不用重启系统）：' -ForegroundColor Green
Write-Host '  Get-PnpDevice -Class Display | Select-Object FriendlyName,InstanceId'
Write-Host '  pnputil /restart-device "<上面 V100 的 InstanceId>"'
Write-Host '回滚：' -ForegroundColor Yellow
Write-Host ('  Remove-ItemProperty "' + $prm + '" -Name vbios')
Write-Host "  对每个写过的子键：Remove-ItemProperty `"$cls\NNNN`" -Name vbios  （然后再次设备重启）"
