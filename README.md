# İstek çevirici

Aklına geldiği gibi yazdığın cümleyi, Qwen'in iyi cevap vereceği net bir isteğe çevirir. Çeviriyi bilgisayarındaki Qwen yapar; yazdıkların bilgisayarından çıkmaz.

![Ekran görüntüsü](ekran.png)

## Kurulum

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

## Kullanım

1. Cümleni yaz veya hazır düğmelerden birine bas.
2. **Etkili hâle getir** de.
3. Sarı alanları doldur. Bilmediğini boş bırakırsan Qwen sana sorar.
4. **Kopyala** ve Qwen'de yeni bir sohbete yapıştır.

Qwen'in cevabını beğenmezsen **Cevap kötü geldi** bölümü düzeltme mesajı yazar. **Derin düşün** daha iyi ama daha yavaş çevirir.

Kapatmak için açılan siyah pencereyi kapat.

## Sorun giderme

| Belirti | Çözüm |
| --- | --- |
| Qwen bulunamadı | LM Studio'da **Developer** bölümünden sunucuyu başlat ya da Ollama'yı aç, sonra **Yeniden dene**'ye bas |
| İlk istek çok yavaş | Model belleğe yükleniyor, sonraki istekler hızlanır |
| Çeviri yarım kalıyor | LM Studio'da modelin Context Length değerini 16384 veya üstü yap |
| Yanlış model seçili | Sayfanın üstündeki listeden değiştir |
| Port kullanımda | `ayarlar.json` içinde farklı bir `port` yaz |

## Ayarlar (isteğe bağlı)

Normalde gerekmez. Adresi, modeli veya portu sabitlemek için `ayarlar.ornek.json` dosyasını `ayarlar.json` adıyla kopyala ve düzenle. İstemediğin satırı sil.

## Nasıl çalışır

- `sunucu.py`: Yalnızca bu bilgisayardan erişilen küçük sunucu. Sayfayı gösterir, isteği Qwen'e iletir. Ek paket kullanmaz.
- `web/index.html`: Arayüzün tamamı. Çeviri kuralları `SYS` içinde.
- Geçmiş yalnızca tarayıcında saklanır.

Testler: `python -m unittest discover testler`
