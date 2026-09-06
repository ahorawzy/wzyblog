param(
    [string]$Source,
    [string]$FrontMatter,
    [string]$ExtraCss,
    [string]$Out
)
# Convert a Pandoc/rmarkdown standalone HTML into a Hugo post content file:
#  front matter + <head> dependencies (style/script/link) + <body> content,
#  stripping the <!DOCTYPE>/<html>/<head>/<body> shells and the duplicated
#  <div id="header"> title block, then appending an extra stylesheet.
# All non-ASCII data must live in external UTF-8 files (fm.txt / overrides.css),
# because PowerShell 5.1 decodes .ps1 files as ANSI unless they carry a BOM.

$ErrorActionPreference = 'Stop'
$enc = New-Object System.Text.UTF8Encoding($false)

if (-not $Source)      { throw 'Parameter -Source is required.' }
if (-not $FrontMatter) { throw 'Parameter -FrontMatter is required.' }
if (-not $Out)         { $Out = $Source }

$sw = [System.Diagnostics.Stopwatch]::StartNew()

$sr = New-Object System.IO.StreamReader($Source, $enc)
$s  = $sr.ReadToEnd()
$sr.Close()

$fm = [System.IO.File]::ReadAllText($FrontMatter, $enc)

function SkipTag([string]$str, [int]$lt) {
    for ($k = $lt; $k -lt $str.Length; $k++) {
        $c = $str[$k]
        if ($c -eq '"') {
            $k = $str.IndexOf('"', $k + 1)
            if ($k -lt 0) { return $str.Length }
        } elseif ($c -eq "'") {
            $k = $str.IndexOf("'", $k + 1)
            if ($k -lt 0) { return $str.Length }
        } elseif ($c -eq '>') { return $k + 1 }
    }
    return $str.Length
}

# sanity: file must be a full HTML doc; otherwise abort
if (-not ($s -match '<!DOCTYPE') -or $s.TrimStart().StartsWith('---')) {
    throw "File does not look like a full standalone HTML document, or already has front matter. Refusing to run."
}

$headStart = $s.IndexOf('<head>') + 6
$headEnd   = $s.IndexOf('</head>')
$bodyStart = $s.IndexOf('<body>') + 6
$bodyEnd   = $s.IndexOf('</body>')
if ($headEnd -lt 0 -or $bodyEnd -lt 0) { throw 'Could not locate <head>/<body> tags.' }

# ---- collect head dependency blocks: style/script/link, original order ----
$sbDep = New-Object System.Text.StringBuilder
$i = 0; $len = $headEnd; $first = $true
while ($i -lt $len) {
    $lt = $s.IndexOf('<', $i)
    if ($lt -lt 0) { break }
    if ($lt + 4 -le $len -and $s.Substring($lt, 4) -eq '<!--') {
        $ci = $s.IndexOf('-->', $lt + 4)
        if ($ci -lt 0) { break }
        $i = $ci + 3
        continue
    }
    if ($lt + 1 -ge $len) { break }
    $ch = [char]::ToLowerInvariant($s[$lt + 1])
    if ($ch -eq '!') { $i = $s.IndexOf('>', $lt) + 1; continue }
    if ([char]::IsLetter($ch)) {
        $tag = [regex]::Match($s.Substring($lt), '^<([a-zA-Z0-9]+)').Groups[1].Value.ToLower()
        $gt = SkipTag $s $lt
        if ($tag -in @('style', 'script', 'link')) {
            if ($tag -in @('style', 'script')) {
                $close = '</' + $tag + '>'
                $ce = $s.IndexOf($close, $gt, $len - $gt)
                if ($ce -lt 0) { throw "unclosed $tag" }
                $blockEnd = $ce + $close.Length
            } else {
                $blockEnd = $gt
            }
            if ($first) { [void]$sbDep.Append("`r`n"); $first = $false }
            [void]$sbDep.Append($s.Substring($lt, $blockEnd - $lt))
            [void]$sbDep.Append("`r`n")
            $i = $blockEnd
            continue
        }
        $i = $gt
        continue
    }
    $i = $lt + 1
}

# ---- body content; drop duplicated <div id="header"> block (title is in front matter) ----
$body = $s.Substring($bodyStart, $bodyEnd - $bodyStart)
$hIdx = $body.IndexOf('<div id="header">')
if ($hIdx -ge 0) {
    $cIdx = $body.IndexOf('</div>', $hIdx)
    if ($cIdx -ge 0) {
        $cEnd = $cIdx + '</div>'.Length
        $body = $body.Substring(0, $hIdx) + $body.Substring($cEnd)
    }
}

$sb = New-Object System.Text.StringBuilder
[void]$sb.Append($fm)
[void]$sb.Append($sbDep.ToString())
[void]$sb.Append("`r`n")
[void]$sb.Append($body)
[void]$sb.Append("`r`n")
if ($ExtraCss) {
    if (-not (Test-Path -LiteralPath $ExtraCss)) { throw "ExtraCss file not found: $ExtraCss" }
    [void]$sb.Append([System.IO.File]::ReadAllText($ExtraCss, $enc))
    [void]$sb.Append("`r`n")
}
[System.IO.File]::WriteAllText($Out, $sb.ToString(), $enc)
Write-Host ("written {0} len={1} time={2}s" -f $Out, $sb.Length, [Math]::Round($sw.Elapsed.TotalSeconds, 1))
