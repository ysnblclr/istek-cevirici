# Klasik Outlook'ta anahtar kelime arar. Yalnizca okur; hicbir postayi degistirmez.
# Girdi (stdin) ve cikti (stdout): base64 icinde UTF-8 JSON. Bu dosya ASCII kalmali.
$ErrorActionPreference = 'Stop'

function Cikti($o) {
    $j = $o | ConvertTo-Json -Depth 5 -Compress
    [Console]::Out.Write([Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($j)))
}

$p = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String([Console]::In.ReadToEnd().Trim())) | ConvertFrom-Json

try { $ol = New-Object -ComObject Outlook.Application }
catch { Cikti @{ hata = 'yok' }; exit 0 }

try {
    $ns = $ol.GetNamespace('MAPI')

    $kosul = @(foreach ($k in $p.kelimeler) {
        $k = ([string]$k).Replace('%', '').Replace("'", "''")
        '("urn:schemas:httpmail:subject" LIKE ''%' + $k + '%'' OR "urn:schemas:httpmail:textdescription" LIKE ''%' + $k +
        '%'' OR "urn:schemas:httpmail:fromname" LIKE ''%' + $k + '%'')'
    })
    $bag = ' OR '
    if ($p.hepsi) { $bag = ' AND ' }
    $sorgu = '@SQL=' + ($kosul -join $bag)

    $baslangic = $null
    if ($p.gun -gt 0) { $baslangic = [DateTime]::Today.AddDays(-[int]$p.gun) }

    # Silinmis (3), giden kutusu (4), taslak (16) ve istenmeyen (23) klasorleri atla
    $atla = @{}
    $kuyruk = [Collections.Queue]::new()
    foreach ($depo in $ns.Stores) {
        if ($depo.ExchangeStoreType -eq 2) { continue }
        foreach ($no in 3, 4, 16, 23) {
            try { $atla[[string]$depo.GetDefaultFolder($no).EntryID] = $true } catch { }
        }
        try { $kuyruk.Enqueue($depo.GetRootFolder()) } catch { }
    }

    $sure = [Diagnostics.Stopwatch]::StartNew()
    $bulunan = [Collections.ArrayList]::new()
    $eksik = $false
    while ($kuyruk.Count -gt 0) {
        if ($sure.Elapsed.TotalSeconds -gt 60) { $eksik = $true; break }
        $klasor = $kuyruk.Dequeue()
        if ($atla.ContainsKey([string]$klasor.EntryID)) { continue }
        try { foreach ($alt in $klasor.Folders) { $kuyruk.Enqueue($alt) } } catch { }
        if ($klasor.DefaultItemType -ne 0) { continue }
        try {
            $liste = $klasor.Items
            if ($baslangic) {
                try { $liste = $liste.Restrict("[ReceivedTime] >= '" + $baslangic.ToString('g') + "'") } catch { }
            }
            $liste = $liste.Restrict($sorgu)
            $liste.Sort('[ReceivedTime]', $true)
            $m = $liste.GetFirst()
            $n = 0
            while ($null -ne $m -and $n -lt 40) {
                if ($m.Class -eq 43) {
                    if ($baslangic -and $m.ReceivedTime -lt $baslangic) { break }
                    [void]$bulunan.Add(@{ t = $m.ReceivedTime; id = $m.EntryID; depo = $klasor.StoreID; klasor = [string]$klasor.Name })
                    $n++
                }
                $m = $liste.GetNext()
            }
        } catch { $eksik = $true }
    }

    $sonuc = @(foreach ($b in @($bulunan | Sort-Object { $_.t } -Descending | Select-Object -First 40)) {
        try {
            $m = $ns.GetItemFromID($b.id, $b.depo)
            $metin = ([string]$m.Body) -replace "`r", '' -replace '[ \t]+\n', "`n" -replace '\n{3,}', "`n`n"
            $metin = $metin.Trim()
            $kisaldi = $metin.Length -gt 6000
            if ($kisaldi) { $metin = $metin.Substring(0, 6000) }
            @{
                konu = [string]$m.Subject; kimden = [string]$m.SenderName; klasor = $b.klasor
                tarih = $b.t.ToString('yyyy-MM-dd HH:mm', [Globalization.CultureInfo]::InvariantCulture)
                metin = $metin; kisaldi = $kisaldi
            }
        } catch { $eksik = $true }
    })
    Cikti @{ sonuc = $sonuc; toplam = $bulunan.Count; eksik = $eksik }
} catch {
    Cikti @{ hata = 'diger'; ayrinti = [string]$_.Exception.Message }
}
