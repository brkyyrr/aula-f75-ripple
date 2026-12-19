# AULA F75 Su Dalgası

AULA F75 klavyede her tuşa bastığında, o tuştan suya atılan taş gibi halkalar yayılır.

*Press a key on an AULA F75 and ripples spread from it, like a stone dropped in water. [English summary](#english)*

![Tuşlardan yayılan su dalgası efekti](gorseller/dalga.gif)

> Görseller ürün fotoğrafı değildir. Programın kendi dalga hesabından kodla çizilmiş simülasyonlardır.

## Öne çıkanlar

- Dalga, bastığın tuşun fiziksel konumundan başlar ve iç içe üç halka hâlinde sönerek yayılır.
- Hızlı yazarken dalgalar üst üste biner.
- Renkler [pencereden seçilir](#renkleri-değiştirme): 8 hazır tema, kendi renklerin veya her tuşta farklı renk. Değişiklik anında klavyeye yansır.
- Python dışında hiçbir şey kurmaz; ek paket gerekmez.
- Klavyenin yazılımını (firmware) ve kayıtlı ayarlarını değiştirmez. Program kapanınca klavye kendi ışığına döner.
- Bastığın tuşları kaydetmez ve internete bağlanmaz.

![Tek bir tuş basışının dört aşaması](gorseller/asamalar.png)

## Gerekenler

- AULA F75, **USB kablosuyla** bağlı. Kablosuz modda (2.4 GHz ve Bluetooth) çalışmaz.
- 64 bit Windows 10 veya 11
- [Python](https://www.python.org/downloads/) 3.9 veya üstü. Kurarken "Add python.exe to PATH" seçeneğini işaretle.

Windows 10 ve Python 3.11 ile, Türkçe Q dizilimli bir F75 üzerinde geliştirildi.

## Kurulum

1. Bu sayfada **Code > Download ZIP** ile indir ve kalıcı bir klasöre çıkar.
2. O klasörde bir terminal açıp klavyenin tanındığını kontrol et. Bu komut ışığa dokunmaz:

   ```powershell
   python dalga.py --kontrol
   ```

   Son satırda `AULA F75 bulundu` yazmalı.
3. `Baslat.bat` dosyasını çalıştır ve bir tuşa bas.

Durdurmak için `Durdur.bat`, renkleri değiştirmek için `Renkler.bat` dosyasını çalıştır.

## Renkleri değiştirme

`Renkler.bat` dosyasını çalıştır. Açılan pencerede seçtiğin her şey kaydedilir ve çalışan efekte hemen uygulanır; yeniden başlatman gerekmez.

![Renk seçme penceresi](gorseller/renk_penceresi.png)

- **Hazır temalar:** Tek tıkla zemin, dalga ve parlak uç renklerini birlikte değiştirir.
- **Kendi renklerin:** Üç renk düğmesinden birine tıklayıp istediğin rengi seç.
- **Her tuşta farklı renk:** Her basışta dalga yeni bir renkle çıkar, üst üste binen dalgaların renkleri karışır.
- **Hareket:** Yayılma hızını, süreyi ve halka sayısını ayarlar.
- **Varsayılana dön:** Buz mavisi renklere ve ilk hız ayarlarına döner.

![Hazır temalar ve her tuşta farklı renk seçeneği](gorseller/temalar.png)

### Windows açılışında başlatma

```powershell
powershell -ExecutionPolicy Bypass -File .\acilisa_ekle.ps1
```

Kaldırmak için:

```powershell
powershell -ExecutionPolicy Bypass -File .\acilisa_ekle.ps1 -Kaldir
```

Kısayol bu klasörü gösterir. Klasörü taşırsan komutu yeniden çalıştır.

## Ayar dosyası

Pencere, ayarları `ayarlar.json` dosyasında tutar. İstersen bu dosyayı elle de düzenleyebilirsin; kaydettiğinde çalışan efekt yeni değerleri kendiliğinden alır. Geçersiz bir değer yazarsan onun yerine varsayılanı kullanılır.

| Ayar | Anlamı | Varsayılan |
|---|---|---|
| `renk_modu` | `sabit` veya `gokkusagi` (her tuşta farklı renk) | `sabit` |
| `zemin_rengi` | Dalga yokken tuşların rengi (kırmızı, yeşil, mavi; 0-255) | `[0, 10, 28]` |
| `dalga_rengi` | Halkaların rengi | `[90, 210, 255]` |
| `tepe_rengi` | Halkanın en parlak yerinin rengi | `[235, 250, 255]` |
| `hiz` | Yayılma hızı (saniyede tuş) | `10.0` |
| `halka_kalinligi` | Halkanın kalınlığı (tuş) | `0.75` |
| `halka_araligi` | Halkalar arası mesafe (tuş) | `2.6` |
| `halka_sayisi` | Bir basışta çıkan halka sayısı | `3` |
| `omur_saniye` | Dalganın sönme süresi | `1.5` |

Gökkuşağı modunda `dalga_rengi` ve `tepe_rengi` kullanılmaz. Zeminin tamamen sönük olması için `zemin_rengi` değerini `[0, 0, 0]` yap.

## Nasıl çalışır?

```mermaid
flowchart LR
    A[Tuşa basılır] --> B[Windows Raw Input<br>tuşun kodunu verir]
    B --> C[Tuşun klavyedeki<br>konumu bulunur]
    C --> D[80 tuşun rengi<br>hesaplanır]
    D --> E[Renkler USB'den<br>klavyeye gönderilir]
    E -->|dalga sürerken yaklaşık 46 ms'de bir| D
```

Klavye, bilgisayardan gelen renkleri geçici olarak gösteren bir "doğrudan mod" sunar. Program yalnızca bu modu kullanır. Renk akışı kesilince klavye kendi efektine döner.

Program ışığa dokunmadan önce klavyenin model kimliğini sorar ve F75 (`0xCD`) değilse çalışmaz. Aynı USB kimliğini (`258A:010C`) başka klavyeler de kullandığı için bu kontrolü kaldırma.

## AULA F75 hakkında

| Özellik | Değer |
|---|---|
| Düzen | %75, 80 tuş ve ses düğmesi |
| Yapı | Gasket montaj |
| Switch | Değiştirilebilir (hot-swap). Geliştirmede kullanılan sürüm: Graywood V4 |
| Bağlantı | USB-C kablo, 2.4 GHz, Bluetooth |
| Aydınlatma | Tuş başına RGB |
| Boyut | Yaklaşık 322,7 x 143,2 x 43,1 mm |
| Ağırlık | Yaklaşık 975 g |

F75, satıcıya ve sürüme göre farklı switch ve donanımla satılıyor; boyut ve ağırlık bir satıcının Graywood V3 sürümü için verdiği değerlerdir. Kendi ürününün kutusunu esas al.

Kaynaklar: [AULA Gear](https://aulagear.com/collections/types/products/aula-f75), [MediaMarkt](https://www.mediamarkt.com.tr/tr/product/_aula-f75-mekanik-rgb-tkl-gray-switch-makrolu-hot-swap-kablosuz-oyuncu-klavyesi-mavi-183179888.html)

## Sorun giderme

| Belirti | Çözüm |
|---|---|
| `AULA F75 bulunamadi` | Klavyeyi USB kablosuyla bağla ve kablolu moda al. |
| Işık titriyor veya efekt değişiyor | AULA'nın kendi programını, OpenRGB'yi ve SignalRGB'yi kapat. |
| Dalga yanlış tuştan başlıyor | Klavyenin dizilimi farklı olabilir. Hangi tuşta olduğunu yazarak bir issue aç. |

Görselleri yeniden üretmek için Pillow kurup `python araclar/gorsel_uret.py` komutunu çalıştır.

## English

A small Windows program that draws water ripples on the AULA F75, starting from each key you press.

- **Requirements:** AULA F75 connected by **USB cable**, 64-bit Windows 10/11, Python 3.9+. No extra packages.
- **Check the keyboard:** `python dalga.py --kontrol` (does not touch the lighting)
- **Start / stop:** run `Baslat.bat` / `Durdur.bat`
- **Start with Windows:** `powershell -ExecutionPolicy Bypass -File .\acilisa_ekle.ps1` (add `-Kaldir` to remove)
- **Change colors:** run `Renkler.bat`. Pick one of 8 themes, choose your own colors, or use a different color for every key press. Changes apply instantly.

It only streams temporary colors. It does not write to the keyboard's firmware or saved settings, log your keystrokes or use the network. The images above are simulations drawn by the program's own code.

## Teşekkür ve lisans

Klavyenin iletişim protokolü ve LED numaraları [OpenRGB](https://gitlab.com/CalcProgrammer1/OpenRGB) projesindeki [SinowealthKeyboard10c](https://gitlab.com/CalcProgrammer1/OpenRGB/-/tree/master/Controllers/SinowealthController/SinowealthKeyboard10cController) sürücüsünden alındı. Sürücüyü yazan Rodrigo Tavares'e ve OpenRGB katkıcılarına teşekkürler.

Kod ve görseller [GPL-2.0-or-later](LICENSE) lisansıyla paylaşılır; hiçbir garanti verilmez. Bu proje AULA ile bağlantılı değildir. AULA ve ürün adları sahiplerine aittir.
