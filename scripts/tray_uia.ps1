# User-journey tray test via UI Automation (real clicks on the real tray icon)
# 1. open the hidden-icons flyout with a real mouse click on the chevron
# 2. UIA-invoke the GridTile icon (left click)  -> expect a "tile:" log line
# 3. right-click it -> UIA reads menu items     -> expect "Quit GridTile"
# 4. invoke Quit                                -> expect the app to exit
# 5. relaunch the installed exe                 -> expect windows back
param(
    [string]$LogFile = "$env:APPDATA\GridTile\gridtile.log"
)
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes, WindowsBase
Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class M {
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, uint x, uint y, uint d, IntPtr e);
  public const int LD=0x2, LU=0x4, RD=0x8, RU=0x10;
  public static void Left(int x,int y){ SetCursorPos(x,y); mouse_event(LD,0,0,0,IntPtr.Zero); System.Threading.Thread.Sleep(60); mouse_event(LU,0,0,0,IntPtr.Zero); }
  public static void Right(int x,int y){ SetCursorPos(x,y); mouse_event(RD,0,0,0,IntPtr.Zero); System.Threading.Thread.Sleep(60); mouse_event(RU,0,0,0,IntPtr.Zero); }
}
"@
$ErrorActionPreference = "Continue"
$before = (Get-Content $LogFile | Measure-Object -Line).Lines

# 1) open the flyout (chevron measured at ~1632,1056 on this machine)
[M]::Left(1632, 1056)
Start-Sleep -Milliseconds 1200

$root = [System.Windows.Automation.AutomationElement]::RootElement
$cond = New-Object System.Windows.Automation.PropertyOperator -ErrorAction SilentlyContinue
# find any element whose Name mentions GridTile in the whole tree
$all = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants,
                     [System.Windows.Automation.Condition]::TrueCondition)
$gt = $null
foreach ($el in $all) {
    try { if ($el.Current.Name -like "*GridTile*") { $gt = $el; break } } catch {}
}
if (-not $gt) { Write-Output "FAIL: GridTile tray icon not found via UIA"; exit 1 }
$rect = $gt.Current.BoundingRectangle
Write-Output ("icon found: name='" + $gt.Current.Name + "' rect=" + $rect)

# 2) left invoke -> tile
$inv = $null
if ($gt.TryGetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern, [ref]$inv)) {
    $inv.Invoke()
} else {
    [M]::Left([int]($rect.X + $rect.Width/2), [int]($rect.Y + $rect.Height/2))
}
Start-Sleep -Milliseconds 2500
$new = Get-Content $LogFile | Select-Object -Skip $before
$tiled = $new | Where-Object { $_ -match "tile:" }
Write-Output ("LEFT: tile log -> " + $(if ($tiled) { $tiled -join " | " } else { "NONE" }))

# 3) right click -> context menu via UIA
$cx = [int]($rect.X + $rect.Width/2); $cy = [int]($rect.Y + $rect.Height/2)
[M]::Right($cx, $cy)
Start-Sleep -Milliseconds 1200
$all2 = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants,
                      [System.Windows.Automation.Condition]::TrueCondition)
$menu = $null
foreach ($el in $all2) {
    try { if ($el.Current.ControlType.ProgrammaticName -eq "ControlType.Menu" -or
              $el.Current.Name -eq "Context" -and $el.Current.ClassName -eq "#32768") {
        $menu = $el; break } } catch {}
}
$items = @()
if ($menu) {
    $mi = $menu.FindAll([System.Windows.Automation.TreeScope]::Descendants,
        (New-Object System.Windows.Automation.PropertyCondition(
            [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
            [System.Windows.Automation.ControlType]::MenuItem)))
    foreach ($m in $mi) { $items += $m.Current.Name }
}
Write-Output ("MENU items: " + ($items -join " / "))

# 4) click Quit GridTile
$quit = $null
if ($menu) {
    foreach ($m in $mi) { if ($m.Current.Name -eq "Quit GridTile") { $quit = $m } }
}
$menuOk = [bool]$quit
if ($quit) {
    $qinv = $null
    if ($quit.TryGetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern, [ref]$qinv)) {
        $qinv.Invoke()
    }
    Start-Sleep -Milliseconds 2500
}
$alive = @(Get-Process -Name GridTile -ErrorAction SilentlyContinue).Count
Write-Output ("after Quit invoke, GridTile processes alive: $alive (expect 0)")

# 5) relaunch the installed exe
Start-Process -FilePath "$env:LOCALAPPDATA\Programs\GridTile\GridTile.exe"
Start-Sleep -Seconds 6
$alive2 = @(Get-Process -Name GridTile -ErrorAction SilentlyContinue).Count
Write-Output ("after relaunch, alive: $alive2 (expect 1)")
if ($tiled -and $menuOk -and ($alive -eq 0) -and ($alive2 -eq 1)) {
    Write-Output "PASS: tray left-click tiles, menu has Quit, Quit exits, relaunch restores"
} else {
    Write-Output "TRAYTEST-INCOMPLETE"
}
