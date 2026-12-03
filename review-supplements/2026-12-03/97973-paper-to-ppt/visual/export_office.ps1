$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$out = Join-Path $root 'output'
$archivedDeck = (Resolve-Path (Join-Path $root '../evidence/archived-deck.pptx')).Path
$jobs = @(
  @{style='archived'; input=$archivedDeck; selected=@(5)}
  @{style='journal'; input=(Join-Path $out 'academic-deck-journal.pptx')}
  @{style='screen'; input=(Join-Path $out 'academic-deck-screen.pptx')}
)
$previous = @(Get-Process POWERPNT,wpp -ErrorAction SilentlyContinue)
$app = New-Object -ComObject PowerPoint.Application
$report = @()
try {
  $application = @{name=$app.Name; version=$app.Version; path=$app.Path}
  foreach ($job in $jobs) {
    $pres = $null
    try {
      $folder = Join-Path $out $job.style
      New-Item -ItemType Directory -Path $folder -Force | Out-Null
      $before = (Get-FileHash -LiteralPath $job.input).Hash
      $pres = $app.Presentations.Open($job.input,-1,0,0)
      $pages = $pres.Slides.Count
      $requested = if($job.selected){$job.selected}else{1..$pages}
      $exports = @(
        foreach($i in $requested){
          $name = 'slide-{0:D2}.png' -f $i
          $target = Join-Path $folder $name
          $pres.Slides.Item($i).Export($target,'PNG',1600,900)
          if(!(Test-Path -LiteralPath $target)){throw "Missing exported page $i"}
          @{page=$i; filename=$name; sha256=(Get-FileHash -LiteralPath $target).Hash.ToLowerInvariant()}
        }
      )
      $pres.Close()
      $pres = $null
      $unchanged = (Get-FileHash -LiteralPath $job.input).Hash -eq $before
      if(!$unchanged){throw "Preview export changed the source"}
      $report += @{style=$job.style; input=[IO.Path]::GetFileName($job.input); source_sha256=$before.ToLowerInvariant();
                   pages=$pages; source_unchanged=$unchanged; exports=$exports}
    } finally { if($null -ne $pres){$pres.Close()} }
  }
} finally {
  try {
    if(!$previous.Count -and $app.Presentations.Count -eq 0){$app.Quit()}
  } catch {
    # Some Office hosts close their automation server with the final document.
  }
}
@{renderer=$application; dimensions=@(1600,900); jobs=$report} | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $out 'office-receipt.json') -Encoding utf8NoBOM
$report | ForEach-Object { "$($_.style): $($_.exports.Count)/$($_.pages) exported" }
