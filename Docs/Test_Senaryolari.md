# Test Senaryoları

**Proje:** Staj Takip ve Analiz Sistemi
**Test ortamı:** Windows 11, SQL Server 2025 Express (`.\SQLEXPRESS`), Python 3.13, Flask 3.1, Google Chrome
**Test verisi:** `Scripts/veri_aktar.py` ile yüklenen 9.394 kayıtlık veri seti
**Test tarihi:** 11.12.2026

Testler web uygulaması üzerinden elle yapılmıştır. "İş kuralı" sütunu, testin hangi veritabanı kısıtını
veya uygulama kuralını doğruladığını gösterir.

## Özet

| Test türü | Senaryolar | Sonuç |
|---|---|---|
| CRUD (ekleme, güncelleme, silme, listeleme) | T01, T02, T05, T11, T15 | 5 / 5 başarılı |
| Filtreleme ve arama | T06, T13 | 2 / 2 başarılı |
| Sorgulama ve raporlama | T16, T17, T18 | 3 / 3 başarılı |
| Hatalı giriş ve iş kuralları | T03, T04, T07, T08, T09, T10, T12, T14, T19 | 9 / 9 başarılı |
| Boş sonuç | T20 | 1 / 1 başarılı |
| **Toplam** | **20 senaryo** | **20 / 20 başarılı** |

## Senaryolar

| No | Tür | Amaç | İşlem | Beklenen sonuç | Gerçekleşen sonuç | Durum |
|---|---|---|---|---|---|---|
| T01 | CRUD - Ekleme | Yeni öğrenci kaydı eklenebilmeli | Öğrenciler → Yeni öğrenci → no `241041117`, Bilgisayar Mühendisliği, 3. sınıf, giriş yılı 2024 → Kaydet | Kayıt eklenir, "başarıyla eklendi" mesajı ve öğrencinin detay sayfası açılır | Kayıt eklendi, mesaj ve detay sayfası görüntülendi | ✅ Başarılı |
| T02 | CRUD - Güncelleme | Öğrenci bilgileri güncellenebilmeli | Öğrenci detayı → Düzenle → GNO'yu geçerli bir değerle değiştir → Kaydet | "Öğrenci bilgileri güncellendi" mesajı, yeni değer detayda görünür | Güncelleme yapıldı, yeni GNO görüntülendi | ✅ Başarılı |
| T03 | Hatalı giriş | Aynı öğrenci numarası iki kez kaydedilememeli | T01'deki numarayla ikinci kez öğrenci eklemeye çalış | "Bu öğrenci numarası zaten kayıtlı." hatası; form değerleri korunur | Hata mesajı gösterildi, kayıt eklenmedi | ✅ Başarılı |
| T04 | Hatalı giriş | GNO 0.00-4.00 aralığı dışında olamaz | Öğrenci düzenle → GNO `5` → Kaydet | "GNO 0.00 ile 4.00 arasında olmalı." hatası (`CK_ogrenciler_gno`) | Hata mesajı gösterildi, değer kaydedilmedi | ✅ Başarılı |
| T05 | CRUD - Silme | Başvurusu olmayan öğrenci silinebilmeli | T01'de eklenen öğrencinin detayı → Sil → onayla | "Öğrenci silindi." mesajı, öğrenci listeden kalkar | Öğrenci silindi | ✅ Başarılı |
| T06 | Filtreleme | Çoklu filtre ve sıralama birlikte çalışmalı | Öğrenciler → Bölüm: Bilgisayar Müh., GNO min: `3`, Sırala: GNO (yüksekten) → Filtrele | Sadece GNO ≥ 3 olan Bilgisayar Müh. öğrencileri, büyükten küçüğe sıralı | Doğru kayıtlar doğru sırayla listelendi | ✅ Başarılı |
| T07 | İş kuralı (ilişkili kayıt) | Başvurusu olan öğrenci silinememeli | Başvurusu olan bir öğrenciyi (Aşhan Çamurcuoğlu) silmeye çalış | "Bu öğrencinin başvuruları var; önce başvuruları silinmeli." (`FK_basvurular_ogrenciler`) | Hata mesajı gösterildi, öğrenci silinmedi | ✅ Başarılı |
| T08 | Hatalı giriş | Vergi numarası tam 10 rakam olmalı | Firmalar → Yeni firma → vergi no `123` → Kaydet | "Vergi numarası tam 10 rakamdan oluşmalı." (`CK_firmalar_vergi_no`) | Hata mesajı gösterildi | ✅ Başarılı |
| T09 | İş kuralı (ilişkili kayıt) | İlanı olan firma silinememeli | İlanı olan bir firmanın detayında Sil | "Bu firmanın ilanları var; önce ilanları silinmeli." (`FK_ilanlar_firmalar`) | Hata mesajı gösterildi, firma silinmedi | ✅ Başarılı |
| T10 | Hatalı giriş | Staj başlangıcı son başvuru tarihinden sonra olmalı | İlan düzenle → başlangıcı son başvuru tarihinden önceye al → Kaydet | "Staj başlangıcı, son başvuru tarihinden sonra olmalı." (`CK_ilanlar_baslangic`) | Hata mesajı gösterildi | ✅ Başarılı |
| T11 | CRUD - Çoka çok | İlana yetkinlik eklenebilmeli; uygun öğrenci listesi daralmalı | Yeni ilan → Python (seviye 3, zorunlu) ekle → SQL (seviye 3, zorunlu) ekle | Her eklemede "Bu ilana uygun öğrenciler" listesi daralır | Liste her eklemede daraldı | ✅ Başarılı |
| T12 | İş kuralı | Mezun öğrenci başvuru yapamamalı | Başvurular → Yeni başvuru → öğrenci no `201041005` | "Sadece aktif öğrenciler başvurabilir (bu öğrencinin durumu: mezun)." | Hata mesajı gösterildi, başvuru oluşmadı | ✅ Başarılı |
| T13 | Filtreleme | Tarih aralığı filtresi çalışmalı | İlanlar → Yayın tarihi 01.01.2026 - 30.06.2026 → Filtrele | Sadece bu aralıkta yayınlanan ilanlar listelenir | Doğru ilanlar listelendi | ✅ Başarılı |
| T14 | Hatalı giriş | Aynı öğrenci aynı ilana iki kez başvuramamalı | Aynı öğrenciyle aynı ilana ikinci başvuru | "Bu öğrenci bu ilana zaten başvurmuş." (`UQ_basvurular_ogrenci_ilan`) | Hata mesajı gösterildi | ✅ Başarılı |
| T15 | CRUD - Transaction | Başvuru kabul edilince staj kaydı otomatik oluşmalı | Bekleyen başvurunun ✓ (kabul) butonu | "Başvuru kabul edildi ve X iş günlük staj kaydı oluşturuldu." Başvuru "kabul", staj "devam ediyor" | Başvuru kabul edildi, staj kaydı oluştu | ✅ Başarılı |
| T16 | Raporlama | Dashboard KPI ve grafikleri filtreye göre güncellenmeli | Dashboard → Yıl: 2025 → Bölüm: Bilgisayar Müh. | KPI'lar ve grafikler seçilen yıl ve bölüme göre yeniden hesaplanır | Değerler ve grafikler değişti | ✅ Başarılı |
| T17 | Sorgulama | SQL panelinden analiz sorgusu çalıştırılabilmeli | SQL Sorguları → A08 → Çalıştır | Kod, açıklama ve 5 satırlık sonuç tablosu ile kayıt sayısı gösterilir | Sonuç tablosu ve kayıt sayısı görüntülendi | ✅ Başarılı |
| T18 | Sorgulama | Parametreli sorgu farklı değerle çalışmalı | SQL Sorguları → A05 → `@ilan_id` = `157` → Çalıştır | Bu ilana uygun öğrenciler listelenir | Farklı öğrenci listesi geldi | ✅ Başarılı |
| T19 | Hatalı giriş | Kontenjan dolunca yeni kabul yapılamamalı; hatalı parametre reddedilmeli | (a) Kontenjanı 1 olan ilanda ikinci başvuruyu kabul et (b) A05'te `@ilan_id` = `abc` | (a) "İlanın kontenjanı dolu (1/1)..." (b) "@ilan_id bir tam sayı olmalı." | İki hata mesajı da gösterildi | ✅ Başarılı |
| T20 | Boş sonuç | Kriterlere uyan kayıt yoksa bilgi mesajı gösterilmeli | Öğrenciler → Ara: `zzzz` → Filtrele | "Aradığınız kriterlere uygun öğrenci bulunamadı." | Bilgi mesajı gösterildi | ✅ Başarılı |
