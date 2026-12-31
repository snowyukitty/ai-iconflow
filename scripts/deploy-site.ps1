#Requires -Version 7
<#
.SYNOPSIS
Deploy the launch site and its redirect shell to their own Pages projects.

.DESCRIPTION
The directory-to-project mapping is fixed here on purpose. Swapping the two
takes the production site down: the redirect shell's catch-all, served from the
apex, would redirect ai-iconflow.com to itself.

The content deploy runs with the working directory inside website/ because
Cloudflare Pages resolves functions/ relative to Wrangler's working directory.
Deploying from the repository root ships no Functions bundle and prints no
error, which silently restores content on iconflow.pages.dev.
#>
[CmdletBinding()]
param(
    [switch]$SkipVerify,
    # Optional per-invocation auth profile. Keep names and account IDs out of source control.
    [string]$WranglerProfile,
    # Deploy the content to a preview branch alias (https://preview.iconflow.pages.dev)
    # instead of production, skip the redirect shell, and verify only the film media.
    [switch]$Preview
)

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$canonical = 'https://ai-iconflow.com'

# Both paths are resolved from this script's own location, never from the
# caller's working directory. Run from inside website/ and the old relative
# form asked Wrangler for website/website, which fails with a bare "file or
# directory could not be found" and no hint that the cwd was the problem.
$contentDir = Join-Path $repoRoot 'website'
$redirectDir = Join-Path $repoRoot 'website-redirect'

# The film is not in git. Refuse to ship a page that references media this
# checkout does not have (restore it with: python scripts/film_publish.py fetch).
$python = Join-Path $repoRoot '.venv/Scripts/python.exe'
if (-not (Test-Path $python)) { $python = 'python' }
& $python (Join-Path $repoRoot 'scripts/film_publish.py') verify
if ($LASTEXITCODE -ne 0) { throw 'Film media is missing or does not match docs/promo/film-manifest.json.' }

$profileArgs = @()
if ($WranglerProfile) {
    if ($env:CLOUDFLARE_API_TOKEN) { throw 'A token overrides Wrangler profiles. Check the calling environment.' }
    if (-not $env:CLOUDFLARE_ACCOUNT_ID) { throw 'Pin CLOUDFLARE_ACCOUNT_ID when deploying with a profile.' }
    $profileArgs = @('--profile', $WranglerProfile)
}

$branch = if ($Preview) { 'preview' } else { 'main' }
Write-Host "==> Deploying site content to project ""iconflow"" (branch $branch)" -ForegroundColor Cyan
$contentLog = npx wrangler pages deploy . --cwd $contentDir --project-name iconflow --branch $branch --commit-dirty=true @profileArgs 2>&1
$contentLog | Write-Host
if ($LASTEXITCODE -ne 0) { throw "Content deployment failed with exit code $LASTEXITCODE." }
# Collapse to one string first: -notmatch against an array returns the
# non-matching elements, not a boolean, so the guard would always fire.
if (($contentLog | Out-String) -notmatch 'Uploading Functions bundle') {
    throw 'Content deploy shipped no Functions bundle. iconflow.pages.dev would serve content instead of redirecting.'
}

if (-not $Preview) {
    Write-Host '==> Deploying redirect shell to project "ai-iconflow"' -ForegroundColor Cyan
    npx wrangler pages deploy $redirectDir --project-name ai-iconflow --branch main --commit-dirty=true @profileArgs 2>&1 | Write-Host
    if ($LASTEXITCODE -ne 0) { throw "Redirect deployment failed with exit code $LASTEXITCODE." }
}

if ($SkipVerify) { return }

Write-Host '==> Verifying the host contract' -ForegroundColor Cyan
# Cloudflare needs a moment to promote the new deployment to the aliases.
Start-Sleep -Seconds 10

$failures = @()

# Invoke-WebRequest throws on a 3xx once redirects are disabled, and
# -SkipHttpErrorCheck only covers 4xx/5xx. Drive HttpClient directly so a
# redirect is an ordinary response to inspect.
$handler = [System.Net.Http.HttpClientHandler]::new()
$handler.AllowAutoRedirect = $false
$client = [System.Net.Http.HttpClient]::new($handler)
$client.Timeout = [TimeSpan]::FromSeconds(30)

function Test-Host {
    param([string]$Url, [int]$Expect, [string]$ExpectLocation)
    $response = $client.GetAsync($Url).GetAwaiter().GetResult()
    $status = [int]$response.StatusCode
    $location = if ($response.Headers.Location) { $response.Headers.Location.AbsoluteUri } else { '' }
    $ok = $status -eq $Expect -and ($ExpectLocation -eq '' -or $location -eq $ExpectLocation)
    $mark = if ($ok) { 'ok  ' } else { 'FAIL' }
    Write-Host ("  {0} {1} -> {2} {3}" -f $mark, $Url, $status, $location)
    if (-not $ok) { return "$Url expected $Expect $ExpectLocation, got $status $location" }
    return $null
}

# Film media must answer byte ranges with 206 or seeking breaks, carry its real
# MIME type, and stay out of Functions (_routes.json excludes /media/*).
# Only the zone in front of ai-iconflow.com serves ranges: *.pages.dev answers a
# Range request with 200 and the whole file (observed 2026-10-02), so a preview
# accepts 200 and production requires 206.
function Test-Media {
    param([string]$Url, [string]$ExpectType, [switch]$AllowWhole)
    $request = [System.Net.Http.HttpRequestMessage]::new([System.Net.Http.HttpMethod]::Get, $Url)
    $request.Headers.Range = [System.Net.Http.Headers.RangeHeaderValue]::new(0, 1)
    # Only the headers are inspected. Waiting for the body would download the
    # whole 14 MB film wherever Range is ignored (*.pages.dev), and on a slow
    # link that alone outlasted the 30 s timeout (2026-10-05).
    $response = $client.SendAsync($request, [System.Net.Http.HttpCompletionOption]::ResponseHeadersRead).GetAwaiter().GetResult()
    $status = [int]$response.StatusCode
    $type = "$($response.Content.Headers.ContentType)"
    $range = "$($response.Content.Headers.ContentRange)"
    $ranged = $status -eq 206 -and $range -like 'bytes 0-1/*'
    $ok = ($ranged -or ($AllowWhole -and $status -eq 200)) -and $type -like "$ExpectType*"
    $mark = if ($ok) { 'ok  ' } else { 'FAIL' }
    Write-Host ("  {0} {1} -> {2} {3} {4}" -f $mark, $Url, $status, $type, $range)
    if (-not $ok) { return "$Url expected 206 $ExpectType with Content-Range, got $status $type '$range'" }
    return $null
}

$manifest = Get-Content (Join-Path $repoRoot 'docs/promo/film-manifest.json') -Raw | ConvertFrom-Json
$base = if ($Preview) { 'https://preview.iconflow.pages.dev' } else { $canonical }
$failures += Test-Media -Url "$base/media/film/$($manifest.files.mp4)" -ExpectType 'video/mp4' -AllowWhole:$Preview
$failures += Test-Media -Url "$base/media/film/$($manifest.files.webm)" -ExpectType 'video/webm' -AllowWhole:$Preview
# A caption track is a 1 KB file read whole, and .vtt is outside the zone's default
# cache, so the origin answers its Range request with 200: only the type matters.
$failures += Test-Media -Url "$base/media/film/$($manifest.captions.en.file)" -ExpectType 'text/vtt' -AllowWhole

if ($Preview) {
    $failures = $failures | Where-Object { $_ }
    if ($failures) { $failures | ForEach-Object { Write-Error $_ }; throw 'Preview media verification failed.' }
    Write-Host "Preview verified: $base/#film" -ForegroundColor Green
    return
}

$failures += Test-Host -Url "$canonical/" -Expect 200
$failures += Test-Host -Url "$canonical/gallery/" -Expect 200
$failures += Test-Host -Url 'https://iconflow.pages.dev/gallery/' -Expect 301 -ExpectLocation "$canonical/gallery/"
$failures += Test-Host -Url 'https://www.ai-iconflow.com/gallery/' -Expect 301 -ExpectLocation "$canonical/gallery/"
$failures += Test-Host -Url 'https://ai-iconflow.pages.dev/' -Expect 301 -ExpectLocation "$canonical/"

$failures = $failures | Where-Object { $_ }
if ($failures) {
    $failures | ForEach-Object { Write-Error $_ }
    throw 'Host contract verification failed.'
}
Write-Host 'Host contract verified.' -ForegroundColor Green
