#Requires -Version 5.1
<#
    键位守卫 —— 任何会临时改写 [Keys_P1] 的 harness 启动前都应该先跑这个。

    背景：verify_moves.ps1 / inject_phases.ps1 / framestep_probe.ps1 会把
    engine/ikemen-go/save/config.ini 的 [Keys_P1] 临时换成注入键位
    （x=SPACE / y=RETURN / a=TAB / b=BACKSPACE / c=LSHIFT / z=LCTRL），
    因为本机只有这 6 个键能注进引擎。还原靠 try/finally。

    ★ 脚本被打断时 finally 不会执行（Ctrl+C、进程被杀、工具层拦截），
      键位就**永久停在测试态**，玩家的 A/S/Z/X/C/D 全部失效，
      只能手工改回 config.ini —— 2026-12-06 真实发生过一次。

    本脚本做两件事：
      1) 检测到注入键位 → 从 logs/keys_p1.snapshot.txt 自动还原；
         没有快照就**报错并给出改法**，绝不把注入键位当成"用户自定义键位"
         继续跑（那样会用快照覆盖掉用户真实的键位）。
      2) 键位正常 → 写一份快照，供下一次被打断后还原。

    用法： pwsh -File scripts\guard_keys.ps1
#>
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).ProviderPath
$config = Join-Path $repo 'engine\ikemen-go\save\config.ini'
$snapshot = Join-Path $repo 'logs\keys_p1.snapshot.txt'
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

# 与各 harness 的 $InjectKeyForButton 一致
$injectButtons = @('x', 'y', 'a', 'b', 'c', 'z')
$injectKeys = @('SPACE', 'RETURN', 'TAB', 'BACKSPACE', 'LSHIFT', 'LCTRL')

function Read-KeysP1 {
    $map = @{}
    $inSection = $false
    $seen = $false
    foreach ($line in ([System.IO.File]::ReadAllText($config) -split "`r?`n")) {
        $hdr = [regex]::Match($line, '^\s*\[(.+?)\]\s*$')
        if ($hdr.Success) {
            $inSection = ($hdr.Groups[1].Value.Trim() -eq 'Keys_P1')
            if ($inSection) { $seen = $true }
            continue
        }
        if (-not $inSection) { continue }
        $kv = [regex]::Match($line, '^\s*([A-Za-z_]+)\s*=\s*(.*?)\s*$')
        if ($kv.Success) { $map[$kv.Groups[1].Value] = $kv.Groups[2].Value }
    }
    if (-not $seen) { throw "no [Keys_P1] section in $config" }
    return $map
}

function Write-KeysP1([hashtable]$map) {
    $lines = ([System.IO.File]::ReadAllText($config)) -split "`r?`n"
    $inSection = $false
    $patched = 0
    for ($i = 0; $i -lt $lines.Count; $i++) {
        $hdr = [regex]::Match($lines[$i], '^\s*\[(.+?)\]\s*$')
        if ($hdr.Success) { $inSection = ($hdr.Groups[1].Value.Trim() -eq 'Keys_P1'); continue }
        if (-not $inSection) { continue }
        $kv = [regex]::Match($lines[$i], '^\s*([A-Za-z_]+)\s*=')
        if (-not $kv.Success) { continue }
        $name = $kv.Groups[1].Value
        if ($map.ContainsKey($name)) {
            $lines[$i] = ('{0,-8} = {1}' -f $name, $map[$name])
            $patched++
        }
    }
    [System.IO.File]::WriteAllText($config, ($lines -join "`r`n"), $utf8NoBom)
    return $patched
}

if (-not (Test-Path -LiteralPath $config)) {
    throw "key config not found: $config"
}

$cur = Read-KeysP1
$hits = @()
foreach ($b in $injectButtons) {
    if ($injectKeys -contains $cur[$b]) { $hits += ("{0}={1}" -f $b, $cur[$b]) }
}

if ($hits.Count -gt 0) {
    # 上一次运行被打断，键位还停在注入态
    if (Test-Path -LiteralPath $snapshot) {
        $saved = @{}
        foreach ($line in (Get-Content -LiteralPath $snapshot)) {
            if ($line -match '^\s*([A-Za-z_]+)\s*=\s*(.*?)\s*$') {
                $saved[$Matches[1]] = $Matches[2]
            }
        }
        $n = Write-KeysP1 $saved
        $after = Read-KeysP1
        $stillBad = @()
        foreach ($b in $injectButtons) {
            if ($injectKeys -contains $after[$b]) { $stillBad += $b }
        }
        if ($stillBad.Count -gt 0) {
            throw ("snapshot restore incomplete; still injected: {0}" -f ($stillBad -join ','))
        }
        Write-Host ("[keys] 检测到残留注入键位（{0}），已从快照还原 {1} 项。" -f ($hits -join ', '), $n) -ForegroundColor Yellow
        exit 0
    }

    $msg = @"
[Keys_P1] 仍是注入用的测试键位： $($hits -join ', ')
上一次 harness 运行被打断，try/finally 没有执行，键位没还原。
而且没有快照可还原（logs/keys_p1.snapshot.txt 不存在），所以拒绝继续跑。

手工修复：编辑 $config 的 [Keys_P1] 段，把
    x = a    y = s    a = z    b = x    c = c    z = d    start = RETURN
改回去（引擎按钮 -> 键盘字母：x/y/a/b/c/z = a/s/z/x/c/d）。
"@
    Write-Host $msg -ForegroundColor Red
    exit 1
}

# 键位正常 -> 写快照
$dir = Split-Path -Parent $snapshot
if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
$out = foreach ($k in ($cur.Keys | Sort-Object)) { "{0}={1}" -f $k, $cur[$k] }
[System.IO.File]::WriteAllText($snapshot, ($out -join "`r`n"), $utf8NoBom)
Write-Host ("[keys] [Keys_P1] 正常，快照已更新（{0} 项）-> {1}" -f $out.Count, $snapshot) -ForegroundColor Green
exit 0
