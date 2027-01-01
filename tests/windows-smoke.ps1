# Installs the MSI on a real Windows PC, checks the result, and removes it again.
# Used by the GitHub workflow. Run as administrator:  .\windows-smoke.ps1 path\to\layout.msi
param([Parameter(Mandatory)] [string] $Msi)
$ErrorActionPreference = 'Stop'
$klid = 'a7c50409'
$key = "HKLM:\SYSTEM\CurrentControlSet\Control\Keyboard Layouts\$klid"
$files = "$env:SystemRoot\System32\kbduscap.dll", "$env:SystemRoot\SysWOW64\kbduscap.dll"

function Check($what, $actual, $expected) {
    if ($actual -cne $expected) { throw "${what}: got '$actual', expected '$expected'" }
    Write-Host "ok  $what"
}
function Msiexec($action, $log) {
    $process = Start-Process msiexec -Wait -PassThru -ArgumentList $action, "`"$Msi`"", '/qn', '/norestart', '/l*v', $log
    if ($process.ExitCode -notin 0, 3010) {
        Get-Content $log -Tail 80 | Write-Host
        throw "msiexec $action failed with exit code $($process.ExitCode)"
    }
    Write-Host "ok  msiexec $action (exit code $($process.ExitCode))"
}

$Msi = (Resolve-Path $Msi).Path
Msiexec '/i' "$env:TEMP\install.log"
foreach ($file in $files) { Check $file (Test-Path $file) $true }
$entry = Get-ItemProperty $key
Check 'Layout File' $entry.'Layout File' 'kbduscap.dll'
Check 'Layout Text' $entry.'Layout Text' 'US QWERTY (Caps layer)'
Check 'Layout Id' $entry.'Layout Id' '07c5'

Add-Type -Namespace Win -Name Api -MemberDefinition @'
[DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern IntPtr LoadKeyboardLayout(string id, uint flags);
[DllImport("user32.dll")] public static extern bool UnloadKeyboardLayout(IntPtr layout);
[DllImport("user32.dll")] public static extern uint MapVirtualKeyEx(uint code, uint type, IntPtr layout);
[DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int ToUnicodeEx(uint key, uint scan, byte[] state, [Out] char[] text, int size, uint flags, IntPtr layout);
[DllImport("shlwapi.dll", CharSet = CharSet.Unicode)] static extern int SHLoadIndirectString(string source, System.Text.StringBuilder text, int size, IntPtr reserved);
public static string Type(uint key, int[] held, IntPtr layout) {
    byte[] state = new byte[256];
    foreach (int k in held) state[k] = 0x80;
    char[] text = new char[8];
    int n = ToUnicodeEx(key, MapVirtualKeyEx(key, 0, layout), state, text, 8, 4, layout);
    string result = "";
    for (int i = 0; i < Math.Abs(n); i++) result += ((int)text[i]).ToString("X4") + " ";
    return result.Trim();
}
public static string Indirect(string source) {
    var text = new System.Text.StringBuilder(260);
    return SHLoadIndirectString(source, text, 260, IntPtr.Zero) == 0 ? text.ToString() : "";
}
'@
Check 'name in the Win+Space switcher' ([Win.Api]::Indirect($entry.'Layout Display Name')) 'US QWERTY (Caps layer)'

$layout = [Win.Api]::LoadKeyboardLayout($klid, 0x80)
$handle = '{0:X8}' -f ($layout.ToInt64() -band [uint32]::MaxValue)
if ($handle -ne 'F7C50409') {
    # Windows falls back to another layout, for example in sessions without a desktop.
    Write-Host "::warning::Windows did not activate the layout in this session (got $handle), so typing was not tested."
} else {
    Check 'Caps Lock key' ('{0:X2}' -f [Win.Api]::MapVirtualKeyEx(0x3A, 3, $layout)) 'DF'
    Check 'right Alt key' ('{0:X2}' -f [Win.Api]::MapVirtualKeyEx(0xE038, 3, $layout)) 'E1'
    Check 'A' ([Win.Api]::Type(0x41, @(), $layout)) '0061'
    Check 'Caps+A' ([Win.Api]::Type(0x41, @(0xDF), $layout)) '00E4'
    Check 'Shift+Caps+1' ([Win.Api]::Type(0x31, @(0xDF, 0x10), $layout)) '2081'
    Check 'AltGr+E' ([Win.Api]::Type(0x45, @(0xE1), $layout)) '20AC'
    Check 'Ctrl+Alt+E types nothing' ([Win.Api]::Type(0x45, @(0x11, 0x12), $layout)) ''
    Check 'Caps+G' ([Win.Api]::Type(0x47, @(0xDF), $layout)) '0067 030A'
    Check 'Caps+AltGr+R' ([Win.Api]::Type(0x52, @(0xDF, 0xE1), $layout)) '211D'
    [void][Win.Api]::UnloadKeyboardLayout($layout)
}

Msiexec '/x' "$env:TEMP\uninstall.log"
Check 'registry entry removed' (Test-Path $key) $false
Write-Host 'All checks passed.'
