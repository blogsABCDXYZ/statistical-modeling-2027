$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot)
$dir=New-Item -Force -ItemType Directory "$env:TEMP\stats27gdp"
$excel=New-Object -ComObject Excel.Application
try{
$excel.Visible=$false
$excel.DisplayAlerts=$false
$excel.AutomationSecurity=3
$excel.EnableEvents=$false
Get-ChildItem 重建2013_2023/补充源/Z*.xls | ForEach-Object {
$book=$excel.Workbooks.Open($_.FullName,0,$true)
try{
foreach ($sheet in $book.Worksheets) {
$val=$sheet.UsedRange.Value2
if($val -isnot [array]){continue}
$rows=for($i=1;$i -le $val.GetLength(0);$i++){$line=for($j=1;$j -le $val.GetLength(1);$j++){([string]$val[$i,$j]) -replace '[\r\n]',' '};$line -join "`t"}
$rows | Set-Content -Encoding utf8 (Join-Path $dir.FullName ($book.Name+$sheet.Index+'.txt'))
Write-Output ($book.Name+$sheet.Name+$rows.Count)
}
}finally{$book.Close($false)}
}
}finally{$excel.Quit();[void][Runtime.Interopservices.Marshal]::ReleaseComObject($excel)}

