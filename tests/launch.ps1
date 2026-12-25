param([string]$Exe = (Join-Path $PSScriptRoot '..\dist\BackroomCrew-Setup.exe'), [switch]$OpenOnly)
# Open the finished installer the way a person does, press its button and wait for the desk. Own folder and port; no shortcuts. -OpenOnly: only see that the window opens.
$ErrorActionPreference = 'Stop'; $Exe = (Resolve-Path $Exe).Path
$dir = Join-Path $env:LOCALAPPDATA 'bc-launch'; if (Test-Path $dir) { throw "$dir already exists" }
$env:BC_DIR = $dir; $env:BC_FRESH = '1'; $env:KIT_PORT = '8871'; $env:KIT_API_PORT = '8711'; $env:KIT_WORK = Join-Path $dir 'work'; $env:KIT_NO_BROWSER = '1'
Add-Type @'
using System;using System.Text;using System.Collections.Generic;using System.Runtime.InteropServices;
public static class Btn{ delegate bool P(IntPtr h,IntPtr l);[DllImport("user32.dll")]static extern bool EnumChildWindows(IntPtr h,P p,IntPtr l);[DllImport("user32.dll",CharSet=CharSet.Unicode)]static extern int GetClassName(IntPtr h,StringBuilder s,int n);[DllImport("user32.dll",CharSet=CharSet.Unicode)]static extern int GetWindowText(IntPtr h,StringBuilder s,int n);
[DllImport("user32.dll")]static extern bool IsWindowVisible(IntPtr h);[DllImport("user32.dll")]static extern bool GetWindowRect(IntPtr h,out R r);struct R{public int a,b,c,d;}[DllImport("user32.dll")]static extern bool PostMessage(IntPtr h,int m,IntPtr w,IntPtr l);
static string T(IntPtr h){var s=new StringBuilder(500);GetWindowText(h,s,500);return s.ToString();}
public static string Texts(IntPtr w){var o=new List<string>();EnumChildWindows(w,(h,l)=>{if(IsWindowVisible(h)&&T(h)!="")o.Add(T(h));return true;},IntPtr.Zero);return string.Join(" | ",o.ToArray());}
public static int Click0(IntPtr w){int n=0;EnumChildWindows(w,(h,l)=>{var c=new StringBuilder(200);GetClassName(h,c,200);if(c.ToString().ToUpper().Contains(".BUTTON."))n++;return true;},IntPtr.Zero);return n;}
public static string Click(IntPtr w){IntPtr best=IntPtr.Zero;int area=0;EnumChildWindows(w,(h,l)=>{var c=new StringBuilder(200);GetClassName(h,c,200);R r;GetWindowRect(h,out r);int a=(r.c-r.a)*(r.d-r.b);if(c.ToString().ToUpper().Contains(".BUTTON.")&&IsWindowVisible(h)&&a>area){area=a;best=h;}return true;},IntPtr.Zero);if(best==IntPtr.Zero)return "no button";PostMessage(best,0xF5,IntPtr.Zero,IntPtr.Zero);return T(best);}}
'@
$bad = 0
function Check($n, $ok) { if ($ok) { "ok   $n" } else { "FAIL $n"; $script:bad++ } }
function Open-Kit { $p = Start-Process $Exe -PassThru; for ($i = 0; $i -lt 40 -and !$p.HasExited; $i++) { $p.Refresh(); if ($p.MainWindowHandle -ne 0) { break }; Start-Sleep -Milliseconds 250 }; Start-Sleep 2; $p }
Add-Type -ReferencedAssemblies System.Drawing @'
using System;using System.Drawing;using System.Text;using System.Collections.Generic;using System.Runtime.InteropServices;
public static class Win{ delegate bool P(IntPtr h,IntPtr l);[DllImport("user32.dll")]static extern bool EnumWindows(P p,IntPtr l);[DllImport("user32.dll")]static extern uint GetWindowThreadProcessId(IntPtr h,out uint p);[DllImport("user32.dll")]public static extern bool IsWindowVisible(IntPtr h);[DllImport("user32.dll",CharSet=CharSet.Unicode)]static extern int GetWindowText(IntPtr h,StringBuilder s,int n);
[DllImport("user32.dll")]static extern bool GetWindowRect(IntPtr h,out R r);public struct R{public int a,b,c,d;}[DllImport("user32.dll")]static extern bool PrintWindow(IntPtr h,IntPtr dc,uint f);[DllImport("user32.dll")]public static extern bool PostMessage(IntPtr h,int m,IntPtr w,IntPtr l);
public static string T(IntPtr h){var s=new StringBuilder(300);GetWindowText(h,s,300);return s.ToString();}
public static IntPtr[] Of(int pid){var o=new List<IntPtr>();EnumWindows((h,l)=>{uint p;GetWindowThreadProcessId(h,out p);R r;GetWindowRect(h,out r);if(p==pid&&IsWindowVisible(h)&&r.c-r.a>300&&r.d-r.b>200)o.Add(h);return true;},IntPtr.Zero);return o.ToArray();}
public static string Shot(IntPtr h,string f){R r;GetWindowRect(h,out r);using(var b=new Bitmap(r.c-r.a,r.d-r.b)){using(var g=Graphics.FromImage(b)){var d=g.GetHdc();PrintWindow(h,d,2);g.ReleaseHdc(d);}b.Save(f);}return (r.c-r.a)+"x"+(r.d-r.b);}}
'@
[Reflection.Assembly]::LoadWithPartialName('System.Drawing') | Out-Null; $out = Join-Path $PSScriptRoot 'out'; [void](New-Item -ItemType Directory -Force $out)
function App-Window($p, $sec) { $t = (Get-Date).AddSeconds($sec); while ((Get-Date) -lt $t -and !$p.HasExited) { foreach ($h in [Win]::Of($p.Id)) { if ([Btn]::Click0($h) -eq 0) { return $h } }; Start-Sleep -Milliseconds 400 }; [IntPtr]::Zero }
function Press($p) { [void][Btn]::Click($p.MainWindowHandle) }
function Say($p) { $p.Refresh(); if ($p.HasExited) { 'the window is gone' } else { [Btn]::Texts($p.MainWindowHandle) } }
function Desk($sec) { $t = (Get-Date).AddSeconds($sec); while ((Get-Date) -lt $t) { try { return (Invoke-WebRequest "http://127.0.0.1:8871/setup" -UseBasicParsing -TimeoutSec 2).StatusCode -eq 200 } catch { Start-Sleep 2 } }; $false }
function Close-Kit($p) { if (!$p.HasExited) { Start-Process $Exe '--quit' -Wait; if (!$p.WaitForExit(40000)) { Stop-Process -Id $p.Id -Force; Check 'it quits when asked' $false } } }
try {
  $p = Open-Kit; Check 'the window opens' (!$p.HasExited -and $p.MainWindowHandle -ne 0)
  if ($OpenOnly -or $p.HasExited) { Close-Kit $p; return }
  Press $p; Check 'a first installation reaches the desk' (Desk 540); $w = App-Window $p 40; Start-Sleep 3; Check 'the desk opens in its own window' ($w -ne [IntPtr]::Zero); if ($w -ne [IntPtr]::Zero) { [void][Win]::Shot($w, (Join-Path $out 'app-window.png')); [void][Win]::PostMessage($w, 0x10, [IntPtr]::Zero, [IntPtr]::Zero); Start-Sleep 2; Check 'closing it leaves the crew working' (![Win]::IsWindowVisible($w) -and (Desk 3)); Start-Process $Exe -Wait; Start-Sleep 1; Check 'starting again shows the same window' ([Win]::IsWindowVisible($w)) }; Check 'the guide came along' (Test-Path (Join-Path $dir 'lang\guide\zh.json')); Close-Kit $p; Check 'quitting ends the desk' (!(Desk 3))
  $p = Open-Kit; Check 'the second start opens the desk by itself' (Desk 90); Close-Kit $p
  Check 'the desk is gone before the update' (!(Desk 3))
  Set-Content (Join-Path $dir 'version.txt') 'older'; Remove-Item (Join-Path $dir 'guide.html'); $p = Open-Kit; "     before: $(Say $p)"; Press $p; Start-Sleep 3; "     after: $(Say $p)"; $up = Desk 90; "     desk: $up, version: $(Get-Content (Join-Path $dir 'version.txt')), now: $(Say $p)"
  Check 'an older version is brought up to date' ($up -and (Test-Path (Join-Path $dir 'guide.html')) -and (Get-Content (Join-Path $dir 'version.txt')) -ne 'older'); if ($bad) { Get-Content (Join-Path $dir 'install-log.txt') -Tail 8 }; Close-Kit $p
} finally { Start-Sleep 2; if (Test-Path $dir) { Remove-Item -Recurse -Force $dir -Confirm:$false } }
exit $bad
