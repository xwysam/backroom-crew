# Backroom Crew from the command line:  irm https://raw.githubusercontent.com/xwysam/backroom-crew/main/get.ps1 | iex
# Gets the installer of the newest release, compares it with the published checksum and opens it. It changes no Windows setting; your virus scanner checks the file as usual.
& {
  $ErrorActionPreference = 'Stop'; $ProgressPreference = 'SilentlyContinue'
  $from = 'https://github.com/xwysam/backroom-crew/releases/latest/download'; $name = 'BackroomCrew-Setup.exe'
  [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
  $dir = Join-Path $env:TEMP ('backroom-crew-' + [Guid]::NewGuid().ToString('N').Substring(0, 8)); [void](New-Item -ItemType Directory $dir); $file = Join-Path $dir $name
  Write-Host 'Backroom Crew: downloading...'
  Invoke-WebRequest "$from/$name" -OutFile $file -UseBasicParsing; Invoke-WebRequest "$from/SHA256SUMS.txt" -OutFile "$dir\sums.txt" -UseBasicParsing
  $want = ((Get-Content "$dir\sums.txt") | Where-Object { $_ -match "^([0-9a-f]{64})\s+\*?$([regex]::Escape($name))\s*$" } | Select-Object -First 1) -replace '\s.*$', ''
  if (!$want -or (Get-FileHash $file -Algorithm SHA256).Hash -ne $want) { Remove-Item $dir -Recurse -Force; throw 'The download is damaged. Please try again.' }
  Write-Host 'Checked. The installer opens now: press its big button.'
  Start-Process $file
}
