# Runs the G-1, G-2 and G-3 probes headless, one after another, and prints the results.
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\run_probes.ps1            (from the repo root)
#   ... -Windowed   (watch them play in a game window)
param([switch]$Windowed, [int]$Seed = 7)
$godot = "C:\Users\ethan\Incremental\tools\godot\Godot_v4.7.2-stable_win64_console.exe"
$game = Join-Path $PSScriptRoot "..\game"
$mode = @("--headless")
if ($Windowed) { $mode = @() }
$summary = @()
foreach ($p in @(@{n = "G-1"; flag = "--g1-probe"; tag = "G1 "}, @{n = "G-2"; flag = "--g2-probe"; tag = "G2 "}, @{n = "G-3"; flag = "--g3-probe"; tag = "G3 "})) {
	Write-Host ""
	Write-Host "=== $($p.n) probe (seed $Seed) ===" -ForegroundColor Cyan
	$lines = & $godot @mode --path $game -- --run $p.flag "--run-seed=$Seed" 2>&1 | ForEach-Object { "$_" } | Where-Object { $_.StartsWith($p.tag) -or $_ -match "SCRIPT ERROR" }
	$pass = 0; $fail = 0
	foreach ($l in $lines) {
		if ($l -match "FAIL|ERROR") { Write-Host $l -ForegroundColor Red; $fail++ }
		elseif ($l -match "PASS") { Write-Host $l -ForegroundColor Green; $pass++ }
		else { Write-Host $l }
	}
	$summary += "$($p.n): $pass passed, $fail failed"
}
Write-Host ""
Write-Host "=== Summary ===" -ForegroundColor Cyan
$summary | ForEach-Object { Write-Host $_ }
