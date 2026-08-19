# 重新打包 store 官方扩展 zip（平级结构，供上传 extensions.blender.org）
$ErrorActionPreference = "Stop"
$src = "C:\Users\hasee\blender-fill-select\store"
$out = "C:\Users\hasee\blender-fill-select\store\fill_select_between.zip"
Add-Type -AssemblyName System.IO.Compression.FileSystem
if (Test-Path $out) { Remove-Item $out -Force }
$zip = [System.IO.Compression.ZipFile]::Open($out, 'Create')
foreach ($f in @('blender_manifest.toml','__init__.py','fill_select.py','README.md','LICENSE')) {
    $entry = $zip.CreateEntry($f)
    $es = $entry.Open()
    $bytes = [System.IO.File]::ReadAllBytes((Join-Path $src $f))
    $es.Write($bytes, 0, $bytes.Length)
    $es.Close()
}
$zip.Dispose()
Write-Output "已打包: $out"