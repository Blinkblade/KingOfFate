#Requires -Version 5.1
<# Rebuild Archer's sprite container from the licensed source and asset map. #>
[CmdletBinding()]
param([string]$Python = 'python')
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).ProviderPath
$source = Join-Path $repo 'assets\imports\archer_hires\Nameless_Archer\Archer.sff'
$mapping = Join-Path $repo 'design\characters\archer\asset_map.csv'
$output = Join-Path $repo 'game\chars\archer\archer.sff'
$packer = Join-Path $repo 'tools\sffpack\sffpack.py'
$selection = @()
$paletteDir = Split-Path -Parent $source
# Bank 1 is the source red. Banks 2-12 repeat official charcoal, blue and red
# variants so the engine's mirror-match selection never picks an effect bank.
foreach ($name in @('uc2p', 'fsd2p', 'FGO', 'Archer', 'uc2p', 'fsd2p', 'FGO', 'Archer', 'uc2p', 'fsd2p', 'FGO')) {
    $selection += '--selection-palette'
    $selection += Join-Path $paletteDir ($name + '.act')
}
& $Python $packer transcode $source --out $output --remap $mapping --force-palette 0 @selection
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# Composite group 2690 while all body sprites still use the indexed palette.
& $Python (Join-Path $repo 'tools\build_air_bow.py')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# ★ 2026-12-06：transcode 从源包重建整个容器，**特效改色会被冲掉**，必须重跑。
#   改色把 7190~7280 从蓝紫/青/粉统一到角色主题色（绯红/金/暖白），
#   写成 PNG RGBA 后不再依赖色板槽。详见 tools/recolor_effects.py。
& $Python (Join-Path $repo 'tools\recolor_effects.py')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# ★ 2026-12-10：265 的 45° 斜向箭是程序绘制、用 set-sprite **追加**的
#   （2700,0 不在 asset_map.csv 里），transcode 重建同样会冲掉它。
#   引擎 projectile 没有角度参数，箭身只能自己画成飞行方向。
& $Python (Join-Path $repo 'tools\make_arrow_sprite.py')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host 'Archer art rebuilt and verified. Sync game content before launching.'
exit 0
