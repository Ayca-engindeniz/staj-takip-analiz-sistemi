# Staj Takip ve Analiz Sistemi

Veritabanı Yönetim Sistemleri dersi dönem projesi.

Üniversitelerin staj sürecini (firma → ilan → başvuru → staj → değerlendirme) tek bir ilişkisel
veritabanında toplayan; staj komisyonuna veri ekleme, güncelleme, silme, listeleme, arama,
analiz, görselleştirme ve raporlama imkânı sunan web tabanlı bir uygulamadır.

![Dashboard](Docs/ekran_goruntuleri/01_dashboard.png)

## Proje Sahibi

| Ad Soyad | Öğrenci No | GitHub |
|---|---|---|
| Ayça Engindeniz | 241041117 | [@Ayca-engindeniz](https://github.com/Ayca-engindeniz) |

## Projenin Amacı

Staj süreci çoğu bölümde e-posta, Excel dosyaları ve kâğıt formlarla yürütülür. Bu durumda
"Hangi bölümün öğrencileri staj bulmakta zorlanıyor?", "Hangi sektörler daha çok stajyer alıyor?",
"Bu ilana en uygun öğrenciler kimler?" gibi sorulara hızlıca cevap vermek mümkün olmaz.

Bu proje:
- Fakülte, bölüm, akademisyen, öğrenci, firma, ilan, yetkinlik, başvuru, staj ve değerlendirme
  bilgilerini **14 tablolu, 3NF'e uygun** bir SQL Server veritabanında toplar,
- Bütün kayıtların web arayüzünden yönetilmesini sağlar,
- **Dashboard** ve **SQL Sorgu Paneli** ile veriyi analiz edip raporlar.

## Özellikler

- **Yönetim ekranları:** Öğrenci, firma, ilan, başvuru ve staj için listeleme, arama, çoklu filtre,
  sıralama, sayfalama, ekleme, güncelleme ve silme
- **Staj süreci:** Başvuru → kabul/red → kabulde staj kaydının otomatik oluşması (transaction) → değerlendirme
- **Yetkinlik eşleştirme:** İlanın zorunlu yetkinliklerinin tamamını karşılayan öğrencilerin listelenmesi
- **Dashboard:** 8 KPI ve 7 grafik; yıl ve bölüm filtresi; her grafik için tablo görünümü
- **SQL Sorgu Paneli:** 59 sorgunun numarası, adı, amacı, tekniği ve kodu; SELECT sorgularını ve
  View'ları çalıştırma, parametre girişi, sonuç tablosu ve kayıt sayısı
- **İş kuralları:** 20'den fazla kural veritabanı kısıtları ve uygulama kontrolleriyle canlı uygulanır
- **Güvenlik:** Bütün kullanıcı girdileri parametreli SQL sorgularıyla işlenir (SQL Injection koruması)

## Kullanılan Teknolojiler

| Katman | Teknoloji |
|---|---|
| Veritabanı | Microsoft SQL Server 2025 Express |
| Backend | Python 3.13, Flask 3.1, pyodbc |
| Frontend | HTML, Jinja2 şablonları, Bootstrap 5.3, Bootstrap Icons |
| Veri işleme | Python, Pandas, Faker |
| Görselleştirme | Chart.js 4.4 |
| Diğer | Graphviz (ER diyagramı), highlight.js (SQL kodu renklendirme) |

## Klasör Yapısı

```
staj-takip-analiz-sistemi/
├── Database/
│   ├── 01_Veritabani_ve_Tablolar.sql   Veritabanı, 14 tablo, PK/FK/UNIQUE/CHECK/DEFAULT
│   ├── 02_Sorgular.sql                 3 View, 23 sorgu, 15 analiz, 18 INSERT/UPDATE/DELETE
│   ├── TumKodlar.sql                   Bütün SQL kodları tek dosyada
│   └── StajTakipDB.bak                 Veritabanı yedeği (veriler dahil)
├── Data/                               Veritabanına aktarılan 14 CSV dosyası ve aktarım raporu
├── Scripts/
│   ├── veri_uret.py                    Sentetik veriyi üretir (CSV)
│   ├── veri_aktar.py                   CSV'leri temizler ve SQL Server'a aktarır
│   ├── tumkodlar_olustur.py            TumKodlar.sql dosyasını oluşturur
│   └── er_diyagrami_olustur.py         ER diyagramını çizer
├── SourceCode/
│   ├── app.py                          Flask uygulamasının giriş noktası
│   ├── db.py                           Veritabanı bağlantısı, parametreli sorgular, hata mesajları
│   ├── sayfalar/                       Sayfa grupları (öğrenciler, firmalar, ilanlar, başvurular,
│   │                                   stajlar, dashboard, sorgular)
│   ├── templates/                      HTML şablonları
│   └── static/                         CSS
├── Docs/
│   ├── Project_Report.pdf              Proje raporu
│   ├── ER_Diagram.pdf                  ER diyagramı
│   ├── Test_Senaryolari.md             20 test senaryosu
│   └── ekran_goruntuleri/              Uygulama ekran görüntüleri
├── requirements.txt                    Python paketleri
└── .env.example                        Bağlantı ayarları örneği
```

## Veritabanı

14 tablo, 16 yabancı anahtar, 32 CHECK ve 14 DEFAULT kısıtı. Üç ilişki türü de kullanılmıştır:

- **Bire bir:** başvuru → staj, staj → değerlendirme, akademisyen → bölüm koordinatörlüğü
- **Bire çok:** fakülte → bölüm, bölüm → öğrenci, firma → ilan, sektör → firma ...
- **Çoka çok:** öğrenci ↔ ilan (`basvurular`), ilan ↔ yetkinlik (`ilan_yetkinlikleri`),
  öğrenci ↔ yetkinlik (`ogrenci_yetkinlikleri`)

![ER Diyagramı](Docs/ER_Diagram.png)

## Veri Kaynakları

| Veri | Kaynak | Kayıt |
|---|---|---|
| 81 il, plaka kodları ve 7 coğrafi bölge | Gerçek, kamuya açık bilgi ([Türkiye'nin illeri](https://tr.wikipedia.org/wiki/T%C3%BCrkiye%27nin_illeri)) | 81 |
| Fakülte, bölüm, sektör, yetkinlik tanımları | Proje kapsamında tanımlandı | 61 |
| Öğrenci, akademisyen, firma, ilan, başvuru, staj, değerlendirme, yetkinlik ilişkileri | [Faker](https://faker.readthedocs.io/) kütüphanesiyle üretilen **sentetik** veri (`Scripts/veri_uret.py`) | 9.252 |
| **Toplam** | | **9.394** |

Veriler gerçek kişilere ait değildir; KVKK kapsamında kişisel veri kullanılmamıştır.
Sentetik veri gerçekçi kurallarla üretilmiştir: öğrenciler çoğunlukla kendi bölümüne uygun ilanlara
başvurur, kabul şansı yetkinlik uyumuna ve GNO'ya bağlıdır, yaz stajı ilanları bahar aylarında yayınlanır.
Aynı tohum değeri (2026) kullanıldığı için script her çalıştırıldığında aynı veri üretilir.

Temizleme adımını göstermek için CSV'lere bilerek tekrarlanan firma ve başvuru kayıtları, farklı biçimde
yazılmış telefonlar, küçük harfli isimler ve boş/negatif değerler eklenmiştir. `Scripts/veri_aktar.py`
bunları tespit edip düzeltir ve yaptığı işlemleri `Data/aktarim_raporu.txt` dosyasına yazar.

## Kurulum

### Gereksinimler
- Windows 10/11
- [SQL Server 2019 veya üzeri](https://www.microsoft.com/sql-server/sql-server-downloads) (Express sürümü yeterli)
- [SQL Server Management Studio (SSMS)](https://learn.microsoft.com/ssms/install/install)
- [Python 3.11 veya üzeri](https://www.python.org/downloads/)
- ODBC Driver 17 veya 18 for SQL Server (SSMS ile birlikte genellikle kuruludur)

### 1. Depoyu indirin
```
git clone https://github.com/Ayca-engindeniz/staj-takip-analiz-sistemi.git
cd staj-takip-analiz-sistemi
```

### 2. Veritabanını kurun

**Yol A — Yedekten geri yükleme (önerilen, verilerle birlikte):**
1. `Database/StajTakipDB.bak` dosyasını SQL Server'ın yedek klasörüne kopyalayın
   (örn. `C:\Program Files\Microsoft SQL Server\MSSQL17.SQLEXPRESS\MSSQL\Backup`).
2. SSMS'te **Databases** → sağ tık → **Restore Database...**
3. **Device** → **...** → **Add** → `StajTakipDB.bak` dosyasını seçin → **OK**.

**Yol B — Scriptlerle sıfırdan kurulum:**
1. SSMS'te `Database/01_Veritabani_ve_Tablolar.sql` dosyasını açıp çalıştırın (F5).
2. Python paketlerini kurun (3. adım) ve verileri aktarın:
   ```
   python Scripts/veri_aktar.py
   ```
3. SSMS'te `Database/02_Sorgular.sql` dosyasını açıp çalıştırın (View'lar oluşur).

### 3. Python paketlerini kurun
```
python -m pip install -r requirements.txt
```

### 4. Bağlantı ayarlarını yapın
```
copy .env.example .env
```
SQL Server sunucu adınız `.\SQLEXPRESS` değilse `.env` dosyasındaki `DB_SUNUCU` değerini değiştirin.
Bağlantı Windows kimlik doğrulamasıyla yapılır; şifre gerekmez.

## Çalıştırma

```
python SourceCode/app.py
```
Tarayıcıda açın: **http://127.0.0.1:5000**

## Ekran Görüntüleri

| | |
|---|---|
| **Öğrenci listesi (çoklu filtre)** ![](Docs/ekran_goruntuleri/02_ogrenci_listesi.png) | **Öğrenci detayı** ![](Docs/ekran_goruntuleri/03_ogrenci_detay.png) |
| **İş kuralı mesajı** ![](Docs/ekran_goruntuleri/04_is_kurali_mesaji.png) | **Firma listesi** ![](Docs/ekran_goruntuleri/05_firma_listesi.png) |
| **İlan detayı ve uygun öğrenciler** ![](Docs/ekran_goruntuleri/06_ilan_detay_uygun_ogrenciler.png) | **Başvurular** ![](Docs/ekran_goruntuleri/07_basvurular.png) |
| **Staj değerlendirmesi** ![](Docs/ekran_goruntuleri/08_staj_degerlendirme.png) | **SQL Sorgu Paneli** ![](Docs/ekran_goruntuleri/09_sql_paneli.png) |
| **SQL sorgusu ve sonucu** ![](Docs/ekran_goruntuleri/10_sql_sorgu_sonucu.png) | |

## SQL Sorguları

Bütün sorgular `Database/02_Sorgular.sql` dosyasındadır ve uygulamadaki **SQL Sorguları** sayfasından
kodlarıyla birlikte görüntülenip çalıştırılabilir. Her sorgunun numarası, amacı ve kullandığı teknik
yorum satırı olarak yazılmıştır.

| Grup | Adet | Örnek |
|---|---|---|
| View | 3 | `vw_basvuru_detay`, `vw_staj_ozet`, `vw_bolum_istatistik` |
| Temel sorgular (S01-S23) | 23 | JOIN, GROUP BY, HAVING, alt sorgu, ilişkili alt sorgu, CASE WHEN |
| İleri düzey analizler (A01-A15) | 15 | Her şehirde en çok stajyer alan ilk 3 firma, yıllık değişim oranı, yetkinlik arz-talebi |
| INSERT / UPDATE / DELETE | 6 / 6 / 6 | Yeni firma, ilan, öğrenci, başvuru senaryosu |

## İş Kuralları (seçme)

| Kural | Uygulandığı yer |
|---|---|
| Aynı öğrenci numarası, e-posta veya vergi numarası tekrar edemez | UNIQUE kısıtları |
| Aynı öğrenci aynı ilana iki kez başvuramaz | `UQ_basvurular_ogrenci_ilan` |
| GNO 0-4, sınıf 1-4, puanlar 0-100 arasında olmalı | CHECK kısıtları |
| İlan tarihleri sıralı olmalı (yayın ≤ son başvuru < başlangıç < bitiş) | CHECK kısıtları |
| Staj en az 20 iş günü olmalı | `CK_stajlar_is_gunu` |
| Başvurusu olan öğrenci, ilanı olan firma, stajı olan başvuru silinemez | FOREIGN KEY kısıtları |
| Sadece aktif öğrenciler, sadece açık ilanlara başvurabilir | Uygulama kontrolü |
| Kontenjan dolunca kabul yapılamaz; öğrenci aynı tarihlerde iki staj yapamaz | Uygulama kontrolü |
| Kabul edilen başvurudan staj kaydı otomatik oluşur (tek transaction) | Uygulama (`db.islem`) |
| Firma ve danışman puanı ortalaması 60 ve üzeriyse staj "geçti" sayılır | Uygulama kontrolü |

## Testler

20 test senaryosu (CRUD, filtreleme, sorgulama, raporlama, hatalı giriş, boş sonuç) ve sonuçları:
[Docs/Test_Senaryolari.md](Docs/Test_Senaryolari.md)

## Proje Raporu

[Docs/Project_Report.pdf](Docs/Project_Report.pdf)
