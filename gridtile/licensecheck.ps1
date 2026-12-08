# Prints one token: licensed | trial | unlicensed | unpackaged | error
$ErrorActionPreference = "Stop"
try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    $asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() |
        Where-Object { $_.Name -eq "AsTask" -and
                       $_.GetParameters().Count -eq 1 -and
                       $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
    function Await($op, $t) {
        $m = $asTask.MakeGenericMethod($t)
        $task = $m.Invoke($null, @($op))
        if (-not $task.Wait(15000)) {
            throw "Store license check timed out"
        }
        return $task.Result
    }
    [Windows.Services.Store.StoreContext, Windows.Services.Store, ContentType=WindowsRuntime] | Out-Null
    [Windows.Services.Store.StoreAppLicense, Windows.Services.Store, ContentType=WindowsRuntime] | Out-Null
    $ctx = [Windows.Services.Store.StoreContext]::GetDefault()
    $lic = Await ($ctx.GetAppLicenseAsync()) ([Windows.Services.Store.StoreAppLicense])
    if ($null -eq $lic) { "unpackaged" }
    elseif ($lic.IsActive -and $lic.IsTrial) { "trial" }
    elseif ($lic.IsActive) { "licensed" }
    else { "unlicensed" }
} catch {
    $msg = "$_"
    if ($msg -match "APPMODEL|not packaged|0x800704F6|0x80073CF6") { "unpackaged" }
    else { "error" }
}
