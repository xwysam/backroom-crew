param([string]$Job)
# Windows' own readers, nothing leaves this computer. Job file: {"langs":[..],"pictures":[..],"pdf":"","out":"","max":30}. Prints one JSON line.
$ErrorActionPreference = 'Stop'; [Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]; [void][Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]; [void][Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime]; [void][Windows.Data.Pdf.PdfDocument, Windows.Data.Pdf, ContentType = WindowsRuntime]
$m = [WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 }
$op = $m | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | Select-Object -First 1; $ac = $m | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' } | Select-Object -First 1
function Wait-Op($x, $t) { $k = $op.MakeGenericMethod($t).Invoke($null, @($x)); $k.Wait(); $k.Result }
function Wait-Act($x) { $ac.Invoke($null, @($x)).Wait() }
$j = [IO.File]::ReadAllText($Job) | ConvertFrom-Json; $r = @{ pages = 0; pictures = @(); text = @{} }
if ($j.pdf) {
  $d = Wait-Op ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync((Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($j.pdf)) ([Windows.Storage.StorageFile])))) ([Windows.Data.Pdf.PdfDocument]); $r.pages = $d.PageCount
  for ($i = 0; $i -lt [Math]::Min($d.PageCount, $j.max); $i++) {
    $p = $d.GetPage($i); $f = Join-Path $j.out ('page-{0:000}.png' -f ($i + 1)); $o = New-Object Windows.Data.Pdf.PdfPageRenderOptions; $k = 1500 / [Math]::Max($p.Size.Width, $p.Size.Height); $o.DestinationWidth = [uint32]($p.Size.Width * $k)
    $s = [IO.File]::Open($f, 'Create', 'ReadWrite'); try { Wait-Act ($p.RenderToStreamAsync([IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($s), $o)) } finally { $s.Dispose(); $p.Dispose() }; $r.pictures += $f } }
$have = [Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages; $e = $null
foreach ($l in $j.langs) { if (!$e) { $x = $have | Where-Object { $_.LanguageTag -like "$l*" } | Select-Object -First 1; if ($x) { $e = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($x) } } }
if (!$e) { $e = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages() }
if ($e) { $join = if ($e.RecognizerLanguage.LanguageTag -match '^(zh|ja)') { '' } else { ' ' }
  foreach ($f in @($j.pictures) + @($r.pictures)) { if (!$f) { continue }; try {
      $q = Wait-Op ((Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($f)) ([Windows.Storage.StorageFile])).OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
      $b = Wait-Op ((Wait-Op ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($q)) ([Windows.Graphics.Imaging.BitmapDecoder])).GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
      $t = Wait-Op ($e.RecognizeAsync($b)) ([Windows.Media.Ocr.OcrResult]); $r.text[$f] = (@($t.Lines | ForEach-Object { $w = @($_.Words | ForEach-Object { $_.Text }); $o = ''; foreach ($c in $w) { if ($o -and ($join -or ($o[-1] -match '[\x21-\x7e]' -and $c[0] -match '[\x21-\x7e]'))) { $o += ' ' }; $o += $c }; $o }) -join "`n"); $q.Dispose() } catch { } } }
$r | ConvertTo-Json -Compress -Depth 5
