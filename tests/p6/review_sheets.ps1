#Requires -Version 7
<# Make contact sheets from the game window samples taken by capture_moves.ps1.
   G labels show the sampled state range. The images are asynchronous. #>
param([Parameter(Mandatory)][ValidatePattern('^[a-zA-Z0-9_-]+$')][string]$Tag)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$dir = (Resolve-Path "$PSScriptRoot/../../logs/p6/$Tag").Path
$windows = Get-Content "$dir/windows.json" -Raw | ConvertFrom-Json
$trace = @(foreach ($line in Get-Content "$dir/run.csv") {
    if ($line -match '^KOF,(\d+),1,(-?\d+),') {
        [pscustomobject]@{Tick=[int]$Matches[1]; State=[int]$Matches[2]}
    }
})
$shots = @(Get-ChildItem "$dir/*.jpg" | Where-Object BaseName -Match '^\d+$' |
    ForEach-Object { [int]$_.BaseName } | Sort-Object)
$font = [System.Drawing.Font]::new('Microsoft YaHei', 10)
for ($i=0; $i -lt $windows.Count; $i+=6) {
    $page = [System.Drawing.Bitmap]::new(1400, [math]::Min(6,$windows.Count-$i)*234)
    $g = [System.Drawing.Graphics]::FromImage($page)
    $g.Clear([System.Drawing.Color]::FromArgb(18,25,42))
    $g.InterpolationMode = 'HighQualityBicubic'
    try {
        for ($j=0; $j -lt 6 -and $i+$j -lt $windows.Count; $j++) {
            $w = $windows[$i+$j]
            $times = @($trace[$w.From..$w.To] | Where-Object { $_.State -eq $w.State -or ($w.State -eq 800 -and $_.State -eq 810) } | ForEach-Object Tick)
            if (!$times) { throw "No trace for $($w.Idx)" }
            $sample = @($shots | Where-Object { $_ -ge ($times[0]-2) -and $_ -le $times[-1] })
            if (!$sample) { throw "No image for $($w.Idx)" }
            $y = $j * 234
            $g.DrawString("$($w.Idx)   $($w.Keys)    $($w.State)     G $($times[0])–$($times[-1])     $($sample.Count) shots", $font, [System.Drawing.Brushes]::White, 6, $y)
            for ($k=0; $k -lt 5; $k++) {
                $tick = $sample[[math]::Round(($sample.Count-1)*$k/4)]
                $pic = [System.Drawing.Image]::FromFile("$dir/$tick.jpg")
                try {
                    $rect = [System.Drawing.Rectangle]::new($k*280, $y+21, 278, 209)
                    # Stage0 is 4:3 with side bars in the widescreen client.
                    $h = $pic.Height-31
                    $w4 = [int]($h*4/3)
                    $g.DrawImage($pic, $rect, [int](($pic.Width-$w4)/2), 31, $w4, $h, [System.Drawing.GraphicsUnit]::Pixel)
                } finally { $pic.Dispose() }
            }
        }
        $page.Save("$dir/sheet-$i.jpg",[System.Drawing.Imaging.ImageFormat]::Jpeg)
    } finally { $g.Dispose(); $page.Dispose() }
}
$font.Dispose()
