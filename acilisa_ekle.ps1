# Dalga efektini Windows acilisina ekler. Kaldirmak icin: acilisa_ekle.ps1 -Kaldir
param([switch]$Kaldir)
$lnk = Join-Path ([Environment]::GetFolderPath('Startup')) 'Aula F75 Dalga.lnk'
if ($Kaldir) {
    if (Test-Path $lnk) { Remove-Item $lnk }
    "Acilistan kaldirildi"
    return
}
$base = python -c "import sys; print(sys.base_prefix)"
$s = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
$s.TargetPath = Join-Path $base 'pythonw.exe'
$s.Arguments = '"' + (Join-Path $PSScriptRoot 'dalga.py') + '"'
$s.WorkingDirectory = $PSScriptRoot
$s.Description = 'Aula F75 su dalgasi efekti'
$s.Save()
"Eklendi: $lnk"
"Hedef: $($s.TargetPath) $($s.Arguments)"
