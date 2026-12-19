# Pełna aktualizacja portalu krotko.co z komputera Bartosza (Harmonogram zadań Windows).
# Pobiera wszystkie filmy, opisy i napisy z YouTube, dopasowuje artykuły z katalogów produkcji
# i wysyła zmiany na GitHub. GitHub Actions buduje i publikuje stronę.
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$ErrorActionPreference = 'Continue'
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo
$log = Join-Path $repo '_pobrane\odswiez.log'
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
"=== $(Get-Date -Format 'yyyy-MM-dd HH:mm') ===" | Out-File -Append -Encoding utf8 $log
git pull --rebase -X theirs origin main 2>&1 | Out-File -Append -Encoding utf8 $log
python -X utf8 narzedzia\pelne.py 2>&1 | Out-File -Append -Encoding utf8 $log
python -X utf8 narzedzia\zbuduj.py 2>&1 | Out-File -Append -Encoding utf8 $log
if ($LASTEXITCODE -ne 0) { "budowa nieudana, nic nie wysyłam" | Out-File -Append -Encoding utf8 $log; exit 1 }
git add dane artykuly static/yt 2>&1 | Out-Null
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) {
  $msg = Join-Path $repo "_pobrane\commit.txt"; [IO.File]::WriteAllText($msg, "Aktualizacja filmów, napisów i artykułów", (New-Object Text.UTF8Encoding $false)); git commit -F $msg 2>&1 | Out-File -Append -Encoding utf8 $log
  git pull --rebase -X theirs origin main 2>&1 | Out-File -Append -Encoding utf8 $log
  git push origin main 2>&1 | Out-File -Append -Encoding utf8 $log
} else { "bez zmian" | Out-File -Append -Encoding utf8 $log }

# Po zmianie DNS przez Bartosza (rekordy A na GitHub Pages) jednorazowo podpinamy domenę krotko.co.
try {
  $ip = (Resolve-DnsName krotko.co -Type A -Server 1.1.1.1 -ErrorAction Stop | Where-Object { $_.IPAddress }).IPAddress
  if ($ip -and ($ip | Where-Object { $_ -like '185.199.10*.153' -or $_ -like '185.199.11*.153' })) {
    $cname = gh api repos/ma1orek/krotko-portal/pages --jq .cname 2>$null
    if ($cname -ne 'krotko.co') {
      gh variable delete BAZA --repo ma1orek/krotko-portal 2>&1 | Out-File -Append -Encoding utf8 $log
      gh api -X PUT repos/ma1orek/krotko-portal/pages -f cname=krotko.co 2>&1 | Out-File -Append -Encoding utf8 $log
      gh workflow run strona.yml --repo ma1orek/krotko-portal 2>&1 | Out-File -Append -Encoding utf8 $log
      "domena krotko.co podpięta do GitHub Pages" | Out-File -Append -Encoding utf8 $log
    }
    $https = gh api repos/ma1orek/krotko-portal/pages --jq .https_enforced 2>$null
    if ($https -ne 'true') {
      gh api -X PUT repos/ma1orek/krotko-portal/pages -F https_enforced=true 2>&1 | Out-File -Append -Encoding utf8 $log
    }
  }
} catch { "sprawdzenie DNS: $_" | Out-File -Append -Encoding utf8 $log }
