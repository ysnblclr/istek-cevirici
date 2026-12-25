# outlook.ps1 dosyasini gercek Outlook olmadan calistirmak icin sahte nesneler (ASCII kalmali)
class Posta {
    [int]$Class = 43; [string]$EntryID; [string]$Subject; [string]$Body; [string]$SenderName = 'Ay' + [char]0x15F + 'e'; [DateTime]$ReceivedTime
    Posta($i, $s, $b, $d) { $this.EntryID = $i; $this.Subject = $s; $this.Body = $b; $this.ReceivedTime = $d }
}
class Liste {
    [object[]]$L; [int]$I = 0
    Liste($l) { $this.L = $l }
    [Liste] Restrict([string]$q) {
        $global:Sorgular += $q
        if (-not $q.StartsWith('@SQL=')) { return $this }
        $k = [regex]::Match($q, "%(.+?)%").Groups[1].Value.Replace("''", "'")
        return [Liste]::new(@($this.L | Where-Object { ($_.Subject + $_.Body).ToLower().Contains($k.ToLower()) }))
    }
    [void] Sort([string]$a, [bool]$d) { $this.L = @($this.L | Sort-Object ReceivedTime -Descending) }
    [object] GetFirst() { $this.I = 0; return $this.GetNext() }
    [object] GetNext() { if ($this.I -ge $this.L.Count) { return $null }; $x = $this.L[$this.I]; $this.I++; return $x }
}
$global:Sorgular = @()
$b = [DateTime]::Now
$global:Gelen = @(
    [Posta]::new('1', 'Mutabakat raporu', "Tablo: O'Brien`r`n`r`n`r`n`r`nSon", $b.AddDays(-2)),
    [Posta]::new('2', 'Yemek', 'Alakasiz', $b.AddDays(-1)),
    [Posta]::new('3', 'Eski mutabakat', 'x', $b.AddDays(-400)))
$global:Cop = @([Posta]::new('4', 'Silinen mutabakat', 'x', $b))
function Klasor($id, $ad, $l, $alt) {
    [pscustomobject]@{ EntryID = $id; Name = $ad; StoreID = 'S'; DefaultItemType = 0; Items = [Liste]::new($l); Folders = $alt }
}
$global:CopK = Klasor 'cop' 'Silinmis' $global:Cop @()
$global:Kok = Klasor 'kok' 'Kok' @() @((Klasor 'gelen' 'Gelen Kutusu' $global:Gelen @()), $global:CopK)
function New-Object {
    param($ComObject)
    $depo = [pscustomobject]@{ ExchangeStoreType = 0 }
    $depo | Add-Member ScriptMethod GetDefaultFolder { param($n) if ($n -eq 3) { $global:CopK } else { throw 'yok' } }
    $depo | Add-Member ScriptMethod GetRootFolder { $global:Kok }
    $ns = [pscustomobject]@{ Stores = @($depo) }
    $ns | Add-Member ScriptMethod GetItemFromID { param($id, $s) $global:Gelen | Where-Object { $_.EntryID -eq $id } }
    $ol = [pscustomobject]@{ N = $ns }
    $ol | Add-Member ScriptMethod GetNamespace { param($x) $this.N }
    $ol
}
. (Join-Path $PSScriptRoot '..\outlook.ps1')
