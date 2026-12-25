# İstek çevirici

Aklına geldiği gibi yazdığın cümleyi, Qwen'in iyi cevap vereceği net bir isteğe çevirir. Mail, not ve SQL gibi dağınık bilgilerden döküman da yazdırır. İki şekilde kullanılır:

| | Visual Studio sohbeti | Ayrı sayfa |
| --- | --- | --- |
| Kime uygun | Qwen'i Visual Studio veya VS Code sohbetinden kullanana | Qwen bilgisayarında çalışana |
| İşi yapan | Sohbette seçili model | LM Studio, Ollama veya llama.cpp'deki model |
| Başlatan dosya | `VisualStudio-Kur.bat` (bir kez) | `Baslat.bat` (her kullanımda) |
| Yazılanlar nereye gider | Sohbetteki modelin sunucusuna | Bilgisayardan çıkmaz |

![Ekran görüntüsü](ekran.png)

## Visual Studio sohbetine kurulum

**Gereken:** Visual Studio 2026 veya VS Code, içinde GitHub Copilot sohbeti ve Agent modu.

1. **Code > Download ZIP** ile indir, ZIP'e sağ tıkla, **Tümünü ayıkla** de.
2. **VisualStudio-Kur.bat** dosyasına çift tıkla. Kurulumdan sonra klasörü silebilirsin.
3. Visual Studio'yu kapatıp aç.
4. Sohbette **Agent** modunu seç, **Tools** listesinden `istek-cevirici` altındaki üç kutuyu işaretle.
5. Model listesinden Qwen'i seç.

Sohbete şöyle yaz:

```text
İsteği netleştir: stok raporu kaynakla tutmuyor farkı bulmam lazım
```

```text
Outlook'ta "satış yüklemesi" ara, bulduklarından ETL dökümanı yaz
```

```text
Açık SQL dosyasından veri sözlüğü çıkar, istek-cevirici kurallarını kullan
```

Hazır kalıplar da var. Visual Studio'da **+ > Prompts > MCP prompts**, VS Code'da `/` ile açılır: istek, dokuman, outlook_dokuman, cevap_kotu.

**Gizlilik:** Outlook araması postaları bilgisayarında okur, ama bulunan metinler sohbetteki modele gönderilir. Model bulutta veya şirket sunucusundaysa postalar oraya gider. Şirket kuralını bilmiyorsan önce sor. Visual Studio araç çalışmadan önce onay ister; Outlook araması için "her zaman izin ver" seçme.

**Çalışmazsa:** Agent modu veya MCP şirket yöneticisi tarafından kapatılmış olabilir. Seçili modelin araç kullanımını (tool calling) desteklemesi de gerekir.

Kaldırmak için klasörde komut satırı aç ve `VisualStudio-Kur.bat --kaldir` yaz. Başka bir MCP destekli sohbet kullanıyorsan ayarına `python mcp_sunucu.py` komutunu stdio sunucusu olarak ekle.

## Ayrı sayfa olarak kurulum

**Gereken:** LM Studio, Ollama veya llama.cpp içinde çalışan bir Qwen modeli. Qwen 3.6 35B için yazıldı, başka modeller de seçilebilir.

### Windows

1. Bu sayfada **Code > Download ZIP** ile indir.
2. ZIP'e sağ tıkla, **Tümünü ayıkla** de.
3. Klasördeki **Baslat.bat** dosyasına çift tıkla.

Gerisi kendiliğinden olur: Python yoksa kurulur, masaüstüne kısayol eklenir, LM Studio'nun sunucusu kapalıysa açılır ve sayfa tarayıcıda açılır. Sonraki açılışlarda masaüstündeki **Istek cevirici** kısayolunu kullan.

Windows "bilgisayarınızı korudu" uyarısı verirse bu, dosyanın internetten inip imzasız olmasındandır. **Ek bilgi > Yine de çalıştır** ile devam edebilirsin.

### macOS ve Linux

Python 3.8 veya üstü gerekir. İndirdiğin klasörde:

```bash
sh baslat.sh
```

macOS'ta `Baslat.command` dosyasına çift tıklamak da yeter. macOS engellerse yukarıdaki komutu kullan.

### Git ile

```bash
git clone https://github.com/ysnblclr/istek-cevirici.git
```

## Ayrı sayfanın kullanımı

1. Cümleni yaz veya hazır düğmelerden birine bas.
2. **Etkili hâle getir** de.
3. Sarı alanları doldur. Bilmediğini boş bırakırsan Qwen sana sorar.
4. **Kopyala** ve Qwen'de yeni bir sohbete yapıştır.

### Döküman yazdırma

![Döküman bölümü, örnek postalarla](ekran-dokuman.png)

1. Üstten **Döküman yaz**'ı seç, neyin dökümanı yazılacağını yaz.
2. Yapılacak işi seç: Sıfırdan yaz, Eskisini güncelle, Eksikleri bul, Mailden kararları çıkar, SQL'den döküman, Tek sayfa özet.
3. Döküman türünü ve okuyucuyu seç. Türler: veri sözlüğü, ETL, rapor/KPI, iş analizi, operasyon, karar kaydı, iş devri, kullanım kılavuzu.
4. Kaynak ekle: **Outlook'ta ara**, metin yapıştır veya dosya seç.
5. **Qwen'e yazdır** dökümanı sayfada yazar. **Promptu hazırla** ise başka yere yapıştırabileceğin promptu verir.

Qwen her bilginin yanına kaynağını yazması, bulamadığına "BİLGİ YOK" demesi için yönlendirilir. Yine de yayımlamadan önce kontrol et.

**Outlook araması** Windows'taki klasik Outlook ile çalışır. Kelimeleri virgülle ayır; konu, metin ve gönderende arar. Postaları yalnızca okur. Yeni Outlook dışarıdan aramaya izin vermediği için orada metni yapıştırman gerekir. Eklerin içi aranmaz.

Kaynaklar yalnızca sayfa açıkken bellekte durur. Promptu veya dökümanı kopyalarsan içindeki posta metinleri de gider; şirket dışı bir araca yapıştırırken dikkat et.

### Kötü cevabı düzeltme

Qwen'in cevabını beğenmezsen **Cevap kötü geldi** bölümü düzeltme mesajı yazar. **Derin düşün** daha iyi ama daha yavaş çevirir.

Kapatmak için açılan siyah pencereyi kapat.

## Sorun giderme

| Belirti | Çözüm |
| --- | --- |
| Qwen bulunamadı | LM Studio'da **Developer** bölümünden sunucuyu başlat ya da Ollama'yı aç, sonra **Yeniden dene**'ye bas |
| İlk istek çok yavaş | Model belleğe yükleniyor, sonraki istekler hızlanır |
| Çeviri yarım kalıyor | LM Studio'da modelin Context Length değerini 16384 veya üstü yap |
| Yanlış model seçili | Sayfanın üstündeki listeden değiştir |
| Outlook bulunamadı | Klasik Outlook kurulu ve açık olmalı. Yeni Outlook'ta metni yapıştır |
| Outlook aramasını şirket ayarı engelliyor | Metni yapıştır veya postayı metin olarak kaydedip **Dosya seç** ile ekle |
| Döküman yarım kalıyor | Context Length'i 32768 yap veya kaynak sayısını azalt |
| Port kullanımda | `ayarlar.json` içinde farklı bir `port` yaz |

## Ayarlar (isteğe bağlı)

Normalde gerekmez. Adresi, modeli veya portu sabitlemek için `ayarlar.ornek.json` dosyasını `ayarlar.json` adıyla kopyala ve düzenle. İstemediğin satırı sil.

## Nasıl çalışır

- `sunucu.py`: Yalnızca bu bilgisayardan erişilen küçük sunucu. Sayfayı gösterir, isteği Qwen'e iletir. Ek paket kullanmaz.
- `outlook.ps1`: Klasik Outlook'ta anahtar kelime arar, yalnızca okur.
- `mcp_sunucu.py`: Kuralları ve Outlook aramasını Visual Studio sohbetine açar. Kendi modeli yoktur.
- `vs_kur.py`: Visual Studio ve VS Code ayarına ekler, diğer kayıtlara dokunmaz ve eskisini yedekler.
- `web/index.html`: Arayüzün tamamı. Çeviri kuralları `SYS` içinde.
- Geçmiş yalnızca tarayıcında saklanır.

Testler: `python -m unittest discover testler`
