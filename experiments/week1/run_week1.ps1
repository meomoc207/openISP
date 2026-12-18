param([string]$Upstream = "", [string]$Cr2 = "", [string]$Out = "")
$ErrorActionPreference = "Stop"
$Here = $PSScriptRoot
$Fork = (Resolve-Path "$Here\..\..").Path
if (-not $Out) { $Out = "$Here\results" }
$Raw = "$Fork\raw\test.RAW"
function Run($argsList) { & python @argsList; if ($LASTEXITCODE -ne 0) { throw "loi: python $argsList" } }

if ($Upstream) { Run @("$Here\openisp_runner.py", "--root", $Upstream, "--raw", $Raw, "--out", $Out, "--upstream") }
Run @("$Here\openisp_runner.py", "--root", $Fork, "--raw", $Raw, "--out", $Out)
Run @("$Here\openisp_runner.py", "--root", $Fork, "--raw", $Raw, "--out", $Out, "--fcs-gain", "256", "--tag", "fork_fcs256")
$timing = @("$Out\test_1080x1920_fork.json"); if ($Upstream) { $timing = @("$Out\test_1080x1920_upstream.json") + $timing }
Run (@("$Here\plot_results.py", "timing", "$Out\timing_test_1080p.png") + $timing)
$imgs = @("$Out\test_1080x1920_fork.png", "$Out\test_1080x1920_fork_fcs256.png"); if ($Upstream) { $imgs = @("$Out\test_1080x1920_upstream.png") + $imgs }
Run (@("$Here\plot_results.py", "grid", "$Out\test_1080p_compare.png") + $imgs)

if ($Cr2) {
  $tags = @()
  if ($Upstream) { Run @("$Here\openisp_runner.py", "--root", $Upstream, "--raw", $Cr2, "--out", $Out, "--crop", "512", "768", "--upstream"); $tags += "upstream" }
  Run @("$Here\openisp_runner.py", "--root", $Fork, "--raw", $Cr2, "--out", $Out, "--crop", "512", "768"); $tags += "fork"
  Run @("$Here\openisp_runner.py", "--root", $Fork, "--raw", $Cr2, "--out", $Out, "--crop", "512", "768", "--fcs-gain", "256", "--tag", "fork_fcs256"); $tags += "fork_fcs256"
  $pngs = $tags | ForEach-Object { "$Out\RAW_CANON_5DMARK2_PREPROD_512x768_$_.png" }
  & python "$Here\compare_ref.py" $Cr2 512 768 @pngs | Out-File -Encoding utf8 "$Out\cr2_psnr_vs_libraw.json"
  Run (@("$Here\plot_results.py", "grid", "$Out\cr2_compare.png") + $pngs + @("$Out\RAW_CANON_5DMARK2_PREPROD_512x768_libraw_ref.png"))
}
Write-Host "Xong. Ket qua trong $Out"
