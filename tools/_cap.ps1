Add-Type -AssemblyName System.Drawing
$sig = @"
using System;
using System.Runtime.InteropServices;
public class Win {
 [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr hWnd, IntPtr hdcBlt, uint nFlags);
 [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT lpRect);
 [DllImport("user32.dll")] public static extern bool MoveWindow(IntPtr hWnd, int X, int Y, int nWidth, int nHeight, bool bRepaint);
 [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
 public struct RECT { public int Left, Top, Right, Bottom; }
}
"@
Add-Type -TypeDefinition $sig

$p = Get-Process | Where-Object { $_.MainWindowHandle -ne 0 -and $_.ProcessName -match 'DeepSeek' } | Select-Object -First 1
if (-not $p) { Write-Output "NO_WINDOW"; exit 1 }
$h = $p.MainWindowHandle
Write-Output "PID $($p.Id) hwnd $h"

$orig = New-Object Win+RECT
[Win]::GetWindowRect($h, [ref]$orig) | Out-Null
$ow = $orig.Right - $orig.Left
$oh = $orig.Bottom - $orig.Top
Write-Output "orig ${ow}x${oh}"

function Capture([string]$path, [int]$w, [int]$hgt) {
  [Win]::ShowWindow($h, 9) | Out-Null
  [Win]::MoveWindow($h, 40, 30, $w, $hgt, $true) | Out-Null
  Start-Sleep -Milliseconds 1300
  $r = New-Object Win+RECT
  [Win]::GetWindowRect($h, [ref]$r) | Out-Null
  $ww = $r.Right - $r.Left
  $hh = $r.Bottom - $r.Top
  $bmp = New-Object System.Drawing.Bitmap $ww, $hh
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $hdc = $g.GetHdc()
  [Win]::PrintWindow($h, $hdc, 2) | Out-Null
  $g.ReleaseHdc($hdc)
  $g.Dispose()
  $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
  $bmp.Dispose()
  Write-Output "$path ${ww}x${hh}"
}

$out = "C:/Users/admin/Desktop/Code/DSH-theme-deepsea/assets/_debug"
Capture "$out/real_window.png" 1282 821
foreach ($s in @(@(1100,760),@(1440,900),@(1920,1080))) {
  Capture "$out/real_$($s[0])x$($s[1]).png" $s[0] $s[1]
}
# restore original geometry
[Win]::MoveWindow($h, $orig.Left, $orig.Top, $ow, $oh, $true) | Out-Null
Write-Output "restored"
