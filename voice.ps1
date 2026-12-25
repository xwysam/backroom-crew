param([string]$Job)
# Windows' own voices read texts aloud, nothing leaves this computer. Job file: {"lang":"en","voice":"","rate":1.0,"items":[{"text":"","out":""}]}. Prints one JSON line.
$ErrorActionPreference = 'Stop'; [Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Media.SpeechSynthesis.SpeechSynthesizer, Windows.Media, ContentType = WindowsRuntime]
$op = [WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | Select-Object -First 1
function Wait-Op($x, $t) { $k = $op.MakeGenericMethod($t).Invoke($null, @($x)); $k.Wait(); $k.Result }
$j = [IO.File]::ReadAllText($Job) | ConvertFrom-Json; $all = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices
$fit = @($all | Where-Object { $_.Language -like "$($j.lang)*" }); $v = @($fit | Where-Object { $j.voice -and $_.DisplayName -like "*$($j.voice)*" }) + $fit | Select-Object -First 1
if (!$v) { @{ voice = ''; voices = @($all | ForEach-Object { $_.Language + ' ' + $_.DisplayName }) } | ConvertTo-Json -Compress; exit }
$s = New-Object Windows.Media.SpeechSynthesis.SpeechSynthesizer; $s.Voice = $v; try { $s.Options.SpeakingRate = [double]$j.rate } catch { }
foreach ($i in $j.items) {
  $r = Wait-Op ($s.SynthesizeTextToStreamAsync($i.text)) ([Windows.Media.SpeechSynthesis.SpeechSynthesisStream]); $f = [IO.File]::Create($i.out)
  try { [IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($r).CopyTo($f) } finally { $f.Dispose(); $r.Dispose() }
}
@{ voice = $v.DisplayName; voices = @($fit | ForEach-Object { $_.DisplayName }) } | ConvertTo-Json -Compress
