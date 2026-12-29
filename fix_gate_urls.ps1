$good = "https://" + "gate" + ".parkforai.com/?visitor="
$utf8NoBom = New-Object System.Text.UTF8Encoding $false

Get-ChildItem -Recurse -Include *.md | ForEach-Object {
    $text = Get-Content -Path $_.FullName -Raw -Encoding UTF8
    if ($text -match "DIRECT-GATE-BOX") {
        $fixed = $text
        $fixed = $fixed -replace 'https://gateabout:sanitized\?visitor=', $good
        $fixed = $fixed -replace 'about:sanitized\?visitor=', $good
        $fixed = $fixed -replace '(?m)^> ``=YourName', ("> ````" + $good + "YourName")
        $fixed = $fixed -replace '(?m)^> `=YourName', ("> ``" + $good + "YourName")
        [System.IO.File]::WriteAllText($_.FullName, $fixed, $utf8NoBom)
        Write-Host "Fixed: $($_.FullName)"
    }
}

Write-Host "`nDone! All direct gate URLs fixed."
