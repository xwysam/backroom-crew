param([string]$Exe = (Join-Path $PSScriptRoot '..\dist\BackroomCrew-Setup.exe'))
# Draw every screen of the installer window in every language into tests/out/window-<screen>.png. Nothing is installed.
$ErrorActionPreference = 'Stop'
$env:BC_DIR = Join-Path $env:TEMP 'crew-window-test'; $env:KIT_PORT = '8857'
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$out = Join-Path $PSScriptRoot 'out'; [void](New-Item -ItemType Directory -Force $out)
$a = [Reflection.Assembly]::Load([IO.File]::ReadAllBytes($Exe)); $t = $a.GetType('App')
$any = [Reflection.BindingFlags]'Instance,Static,NonPublic,Public'; $codes = @($t.GetField('Lang', $any).GetValue($null).Keys)
function Get-Field($o, $n) { $t.GetField($n, $any).GetValue($o) }
foreach ($screen in 'hello', 'install', 'run', 'bad') {
  $sheet = $null; $i = 0
  foreach ($c in $codes) {
    $t.GetField('Code', $any).SetValue($null, $c); $f = [Activator]::CreateInstance($t, $true); $f.StartPosition = "Manual"; $f.ShowInTaskbar = $false; $f.Location = New-Object Drawing.Point(-9000, -9000); $f.Show()
    $f.GetType().GetField('state', $any).SetValue($f, $screen); $f.GetType().GetField('step', $any).SetValue($f, 3); $f.GetType().GetField('began', $any).SetValue($f, [DateTime]::Now.AddMinutes(-4))
    $w = $t.GetMethod('W', $any); $f.GetType().GetField('why', $any).SetValue($f, $w.Invoke($null, @('i_failed', [object[]]@())) + "`n" + 'C:\Users\someone\AppData\Local\BackroomCrew\install-log.txt')
    [void]$t.GetMethod('Draw', $any).Invoke($f, @())
    foreach ($n in 'head', 'text', 'main', 'files', 'link') { $l = Get-Field $f $n; $s = [Windows.Forms.TextRenderer]::MeasureText($l.Text, $l.Font, (New-Object Drawing.Size($l.Width, 9999)), [Windows.Forms.TextFormatFlags]::WordBreak); $h = if ($n -in 'files', 'link', 'main') { [Windows.Forms.TextRenderer]::MeasureText($l.Text, $l.Font).Width -gt $l.Width - 8 } else { $s.Height -gt $l.Height -or $s.Width -gt $l.Width }; if ($h) { "DOES NOT FIT $screen $c $n $($s.Width)x$($s.Height) in $($l.Width)x$($l.Height)" } }
    $b = New-Object Drawing.Bitmap($f.Width, $f.Height); $f.DrawToBitmap($b, (New-Object Drawing.Rectangle(0, 0, $f.Width, $f.Height)))
    if (!$sheet) { $sheet = New-Object Drawing.Bitmap(($f.Width * 3), ($f.Height * [Math]::Ceiling($codes.Count / 3))); $g = [Drawing.Graphics]::FromImage($sheet) }
    $g.DrawImage($b, ($i % 3) * $f.Width, [Math]::Floor($i / 3) * $f.Height); $i++; $f.Dispose() }
  $sheet.Save((Join-Path $out "window-$screen.png")) }
"checked $($codes.Count) languages"
