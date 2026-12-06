# Tray journey part 2: right-click menu + Quit via keyboard, then relaunch.
$ErrorActionPreference = "Continue"
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes, WindowsBase
Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class M2 {
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, uint x, uint y, uint d, IntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern IntPtr FindWindowW(string c, string n);
  [DllImport("user32.dll")] public static extern void keybd_event(byte k, byte s, uint f, IntPtr e);
  public static void Right(int x,int y){ SetCursorPos(x,y); mouse_event(0x8,0,0,0,IntPtr.Zero); System.Threading.Thread.Sleep(60); mouse_event(0x10,0,0,0,IntPtr.Zero); }
  public static void Key(byte k){ keybd_event(k,0,0,IntPtr.Zero); System.Threading.Thread.Sleep(40); keybd_event(k,0,2,IntPtr.Zero); }
}
"@
$log = "$env:APPDATA\GridTile\gridtile.log"

# open flyout
[M2]::Right(1632, 1056)   # any click on chevron toggles; use right-safe? use left via M from part1 fallback
# (chevron opens on left click; right-click may do nothing, click left too)
Add-Type -MemberDefinition '
using System; using System.Runtime.InteropServices;
public static class M3 { [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
 [DllImport("user32.dll")] public static extern void mouse_event(uint f,uint x,uint y,uint d,IntPtr e);
 public static void Left(int x,int y){ SetCursorPos(x,y); mouse_event(2,0,0,0,IntPtr.Zero); System.Threading.Thread.Sleep(50); mouse_event(4,0,0,0,IntPtr.Zero);} }' -NameSpace U3 -Name M3
[U3.M3]::Left(1632, 1056)
Start-Sleep -Milliseconds 1200

# locate the GridTile icon again via UIA
$root = [System.Windows.Automation.AutomationElement]::RootElement
$all = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
$gt = $null
foreach ($el in $all) { try { if ($el.Current.Name -like "*GridTile*") { $gt = $el; break } } catch {} }
if (-not $gt) { Write-Output "FAIL: icon not found"; exit 1 }
$r = $gt.Current.BoundingRectangle
$cx = [int]($r.X + $r.Width/2); $cy = [int]($r.Y + $r.Height/2)
Write-Output ("icon center: $cx,$cy")

# right click -> menu
[M2]::Right($cx, $cy)
Start-Sleep -Milliseconds 1200
$hmenu = [U3.M3]::SetCursorPos(1,1) | Out-Null
$fg = [IntPtr]::Zero
# menu is a popup with class #32768 owned by the GridTile process; navigate keyboard
# TrackPopupMenu menus are modal: keys go to whatever owns the message loop
[M2]::Key(0x26); Start-Sleep -Milliseconds 200  # UP once -> last item = Quit GridTile
Start-Sleep -Milliseconds 250
# screenshot the menu for evidence before Enter
Add-Type -AssemblyName System.Drawing
$screen = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$bmp = New-Object System.Drawing.Bitmap 1920,1080
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen(0,0,0,0,$bmp.Size)
$bmp.Save("$env:APPDATA\GridTile\traymenu-uia.png")
$g.Dispose(); $bmp.Dispose()
[M2]::Key(0x1D)   # Enter
Start-Sleep -Milliseconds 2500
$alive = @(Get-Process -Name GridTile -ErrorAction SilentlyContinue).Count
Write-Output ("after menu Enter, alive: $alive (expect 0)")
Write-Output "menu screenshot: $env:APPDATA\GridTile\traymenu-uia.png"
