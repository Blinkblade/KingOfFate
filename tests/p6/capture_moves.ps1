#Requires -Version 7
<# Sample the IKEMEN client during verify_moves. A screenshot is asynchronous
   with the probe. Use run.csv for exact ticks, positions and damage. #>
param([ValidatePattern('^[a-zA-Z0-9_-]+$')][string]$Tag = 'review',
      [int]$Only = 0)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot/../..").Path
$dest = Join-Path $root "logs/p6/$Tag"
$verify = Join-Path $root 'logs/p6/verify'
if ($dest -eq $verify -or (Test-Path "$dest/*.jpg")) {
    throw 'Use a fresh -Tag to keep screenshots from different runs separate.'
}
New-Item -ItemType Directory -Force -Path $dest | Out-Null
Add-Type -AssemblyName System.Drawing
Add-Type -Namespace Review -Name Capture -MemberDefinition @'
[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr window,IntPtr context,uint flags);
[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr window,out System.Drawing.Rectangle bounds);
'@ -ReferencedAssemblies System.Drawing.Primitives
$argsList = @('-NoProfile','-File','tests/p6/verify_moves.ps1','-Pass','moves')
if ($Only) { $argsList += @('-Only',$Only) }
$runner = Start-Process pwsh -WindowStyle Hidden -WorkingDirectory $root -ArgumentList $argsList -PassThru -RedirectStandardOutput "$dest/moves.log" -RedirectStandardError "$dest/error.log"
$window = [IntPtr]::Zero
$count = 0
try {
    while (!$runner.HasExited) {
        if ($window -eq [IntPtr]::Zero) {
            Start-Sleep -Milliseconds 150
            $child = Get-CimInstance Win32_Process -Filter "ParentProcessId=$($runner.Id) AND Name='Ikemen_GO.exe'" | Select-Object -First 1
            if (!$child) { continue }
            $game = Get-Process -Id $child.ProcessId -ErrorAction SilentlyContinue
            if (!$game -or $game.ProcessName -ne 'Ikemen_GO') { continue }
            $window = $game.MainWindowHandle
            continue
        }
        if ($game.HasExited) { break }
        $line = Get-Content "$verify/run.csv" -Tail 2 | Where-Object { $_ -match '^KOF,' } | Select-Object -Last 1
        if ($line -and $line -match '^KOF,(\d+),') {
            $tick = [int]$Matches[1]
            $rect = [System.Drawing.Rectangle]::Empty
            if ([Review.Capture]::GetWindowRect($window,[ref]$rect)) {
                $bmp = [System.Drawing.Bitmap]::new(($rect.Width-$rect.X),($rect.Height-$rect.Y))
                $g = [System.Drawing.Graphics]::FromImage($bmp)
                $hdc = $g.GetHdc()
                try { $ok = [Review.Capture]::PrintWindow($window,$hdc,2) }
                finally { $g.ReleaseHdc($hdc); $g.Dispose() }
                try {
                    if ($ok) {
                        $bmp.Save("$dest/$tick.jpg",[System.Drawing.Imaging.ImageFormat]::Jpeg)
                        $count++
                    }
                } finally { $bmp.Dispose() }
            }
        }
        Start-Sleep -Milliseconds 6
    }
} finally {
    # Let the driver's own finally restore the character and player keymap.
    $runner.WaitForExit()
}
Write-Host "$count samples in $dest"
Get-Content "$dest/moves.log" -Tail 4
Get-Content "$dest/error.log" -Tail 4
if ($runner.ExitCode -ne 0) { exit $runner.ExitCode }
if (!$count) { throw 'No IKEMEN window samples captured.' }
foreach ($file in 'report.md','run.csv','windows.json') {
    Copy-Item "$verify/$file" -Destination $dest
}
