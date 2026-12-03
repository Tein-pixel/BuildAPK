param([string]$AppName = "Tein Demo", [int]$BuildNumber = 1)
$slug = $AppName.ToLowerInvariant() -replace '[^a-z0-9]+', '-'
Write-Output "BuildAPK · $slug-$BuildNumber.apk"
