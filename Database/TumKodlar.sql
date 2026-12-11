/* =====================================================================
   STAJ TAKİP VE ANALİZ SİSTEMİ - TÜM SQL KODLARI
   Dosya     : TumKodlar.sql
   Oluşturma : 11.12.2026 (Scripts/tumkodlar_olustur.py ile)
   Sunucu    : Microsoft SQL Server 2025 Express

   İÇİNDEKİLER
     BÖLÜM A - Veritabanı ve 14 tablonun oluşturulması
               (PK, FK, NOT NULL, UNIQUE, CHECK, DEFAULT kısıtları)
     BÖLÜM B - Temel veriler (INSERT): fakülte, bölüm, şehir, sektör, yetkinlik
     BÖLÜM C - Sorgular:
               3 View (V1-V3), 23 temel sorgu (S01-S23),
               15 ileri düzey analiz (A01-A15),
               6 INSERT (D01-D06), 6 UPDATE (U01-U06), 6 DELETE (X01-X06)

   DİKKAT: Bölüm A, StajTakipDB veritabanı varsa onu SİLİP yeniden oluşturur.
   Mevcut verileri korumak için sadece Bölüm C'yi çalıştırın.
   ===================================================================== */


/* #####################################################################
   BÖLÜM A - VERİTABANI VE TABLOLAR
   ##################################################################### */
/* =====================================================================
   STAJ TAKİP VE ANALİZ SİSTEMİ
   Dosya  : 01_Veritabani_ve_Tablolar.sql
   Amaç   : Veritabanını ve 14 tabloyu tüm kısıtlarıyla oluşturmak
   Sunucu : SQL Server 2025 Express (.\SQLEXPRESS)

   KISIT İSİMLENDİRME KURALI (her kısıta kendimiz isim veriyoruz):
     PK_tablo        -> Primary Key  (birincil anahtar)
     FK_tablo_hedef  -> Foreign Key  (yabancı anahtar)
     UQ_tablo_sutun  -> UNIQUE       (tekrar edemez)
     CK_tablo_sutun  -> CHECK        (değer kontrolü)
     DF_tablo_sutun  -> DEFAULT      (varsayılan değer)
   İsim vermezsek SQL Server "CK__ogrenci__sinif__3B75D760" gibi anlamsız
   isimler üretir. Kendi isimlerimiz sayesinde hata mesajlarında hangi
   kuralın çiğnendiğini hemen anlarız.
   ===================================================================== */


/* ---------------------------------------------------------------------
   0) VERİTABANINI OLUŞTURMA
   DİKKAT: Bu bölüm StajTakipDB zaten varsa onu SİLİP baştan oluşturur.
   Şu an içinde veri olmadığı için sorun yok. İleride veri ekledikten
   sonra bu dosyayı tekrar çalıştırırsanız bütün veriler silinir.
   --------------------------------------------------------------------- */
USE master;
GO

IF DB_ID(N'StajTakipDB') IS NOT NULL
BEGIN
    -- Veritabanına açık bağlantı varsa silinemez; önce herkesi çıkarıyoruz.
    ALTER DATABASE StajTakipDB SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
    DROP DATABASE StajTakipDB;
END
GO

-- Turkish_CI_AS: Türkçe sıralama kuralları (ç, ğ, ı, ö, ş, ü doğru sıralanır).
-- CI = büyük/küçük harf duyarsız (Ankara = ANKARA), AS = aksan duyarlı.
CREATE DATABASE StajTakipDB COLLATE Turkish_CI_AS;
GO

USE StajTakipDB;
GO


/* =====================================================================
   1) FAKÜLTELER
   Üniversitedeki fakülteler. En üst seviye tablo, kimseye bağlı değil.
   ===================================================================== */
CREATE TABLE fakulteler (
    -- IDENTITY(1,1): numara 1'den başlar, her yeni kayıtta 1 artar (otomatik).
    fakulte_id   INT IDENTITY(1,1) NOT NULL,
    -- NVARCHAR: Türkçe karakterleri (ş, ğ, İ...) doğru saklar. VARCHAR saklamaz.
    fakulte_adi  NVARCHAR(100)     NOT NULL,

    CONSTRAINT PK_fakulteler     PRIMARY KEY (fakulte_id),
    CONSTRAINT UQ_fakulteler_ad  UNIQUE (fakulte_adi)          -- Aynı fakülte iki kez eklenemez
);
GO


/* =====================================================================
   2) BÖLÜMLER
   Her bölüm bir fakülteye bağlıdır (fakülte 1 --- N bölüm).
   koordinator_id: bölümün staj koordinatörü olan akademisyen.
   Bu sütunun FK'si akademisyenler tablosu oluştuktan sonra eklenecek
   (bkz. bölüm 3), çünkü akademisyenler de bölümlere bağlı.
   ===================================================================== */
CREATE TABLE bolumler (
    bolum_id           INT IDENTITY(1,1) NOT NULL,
    fakulte_id         INT               NOT NULL,
    bolum_adi          NVARCHAR(100)     NOT NULL,
    koordinator_id     INT               NULL,      -- Henüz atanmamış olabilir
    zorunlu_staj_gunu  SMALLINT          NOT NULL
        CONSTRAINT DF_bolumler_staj_gunu DEFAULT 30,

    CONSTRAINT PK_bolumler            PRIMARY KEY (bolum_id),
    CONSTRAINT FK_bolumler_fakulteler FOREIGN KEY (fakulte_id)
        REFERENCES fakulteler (fakulte_id),
    -- Aynı fakültede aynı isimde iki bölüm olamaz
    CONSTRAINT UQ_bolumler_fakulte_ad UNIQUE (fakulte_id, bolum_adi),
    -- Zorunlu staj süresi 20 ile 120 iş günü arasında olmalı
    CONSTRAINT CK_bolumler_staj_gunu  CHECK (zorunlu_staj_gunu BETWEEN 20 AND 120)
);
GO


/* =====================================================================
   3) AKADEMİSYENLER
   Öğrencilere staj danışmanlığı yapan öğretim elemanları.
   Her akademisyen bir bölüme bağlıdır (bölüm 1 --- N akademisyen).
   ===================================================================== */
CREATE TABLE akademisyenler (
    akademisyen_id  INT IDENTITY(1,1) NOT NULL,
    bolum_id        INT               NOT NULL,
    ad              NVARCHAR(50)      NOT NULL,
    soyad           NVARCHAR(50)      NOT NULL,
    unvan           NVARCHAR(20)      NOT NULL,
    eposta          NVARCHAR(100)     NOT NULL,

    CONSTRAINT PK_akademisyenler          PRIMARY KEY (akademisyen_id),
    CONSTRAINT FK_akademisyenler_bolumler FOREIGN KEY (bolum_id)
        REFERENCES bolumler (bolum_id),
    CONSTRAINT UQ_akademisyenler_eposta   UNIQUE (eposta),
    -- Unvan sadece bu listeden biri olabilir
    CONSTRAINT CK_akademisyenler_unvan    CHECK (unvan IN
        (N'Prof. Dr.', N'Doç. Dr.', N'Dr. Öğr. Üyesi', N'Öğr. Gör.', N'Arş. Gör.')),
    -- Basit e-posta biçim kontrolü: en az "x@y.z" şeklinde olmalı
    CONSTRAINT CK_akademisyenler_eposta   CHECK (eposta LIKE N'%_@_%._%')
);
GO

-- Şimdi bölümler -> akademisyenler bağlantısını ekleyebiliriz (koordinatör).
ALTER TABLE bolumler
    ADD CONSTRAINT FK_bolumler_koordinator FOREIGN KEY (koordinator_id)
        REFERENCES akademisyenler (akademisyen_id);
GO

-- BİRE BİR İLİŞKİ: Bir akademisyen en fazla BİR bölümün koordinatörü olabilir.
-- Normal UNIQUE kısıtı SQL Server'da yalnızca tek bir NULL'a izin verir;
-- koordinatörü henüz atanmamış birden fazla bölüm olabileceği için
-- "filtreli benzersiz indeks" kullanıyoruz: sadece NULL olmayanlar benzersiz olmalı.
CREATE UNIQUE INDEX UX_bolumler_koordinator
    ON bolumler (koordinator_id)
    WHERE koordinator_id IS NOT NULL;
GO


/* =====================================================================
   4) ÖĞRENCİLER
   Her öğrenci bir bölüme bağlıdır (bölüm 1 --- N öğrenci).
   ===================================================================== */
CREATE TABLE ogrenciler (
    ogrenci_id    INT IDENTITY(1,1) NOT NULL,
    ogrenci_no    CHAR(9)           NOT NULL,   -- Örn: 241041117 (her zaman 9 hane)
    ad            NVARCHAR(50)      NOT NULL,
    soyad         NVARCHAR(50)      NOT NULL,
    eposta        NVARCHAR(100)     NOT NULL,
    telefon       VARCHAR(15)       NULL,       -- Zorunlu değil
    bolum_id      INT               NOT NULL,
    sinif         TINYINT           NOT NULL,   -- TINYINT: 0-255 arası küçük sayı
    gno           DECIMAL(3,2)      NULL,       -- Örn: 3.25 (toplam 3 hane, 2'si virgülden sonra)
    giris_yili    SMALLINT          NOT NULL,
    durum         NVARCHAR(10)      NOT NULL
        CONSTRAINT DF_ogrenciler_durum DEFAULT N'aktif',
    kayit_tarihi  DATETIME2(0)      NOT NULL
        CONSTRAINT DF_ogrenciler_kayit_tarihi DEFAULT SYSDATETIME(),

    CONSTRAINT PK_ogrenciler          PRIMARY KEY (ogrenci_id),
    CONSTRAINT FK_ogrenciler_bolumler FOREIGN KEY (bolum_id)
        REFERENCES bolumler (bolum_id),
    CONSTRAINT UQ_ogrenciler_no       UNIQUE (ogrenci_no),
    CONSTRAINT UQ_ogrenciler_eposta   UNIQUE (eposta),
    -- Öğrenci numarası sadece rakamlardan oluşmalı ([^0-9] = rakam olmayan karakter)
    CONSTRAINT CK_ogrenciler_no       CHECK (ogrenci_no NOT LIKE '%[^0-9]%'),
    CONSTRAINT CK_ogrenciler_eposta   CHECK (eposta LIKE N'%_@_%._%'),
    CONSTRAINT CK_ogrenciler_sinif    CHECK (sinif BETWEEN 1 AND 4),
    CONSTRAINT CK_ogrenciler_gno      CHECK (gno BETWEEN 0 AND 4),
    -- Giriş yılı gelecekte olamaz
    CONSTRAINT CK_ogrenciler_giris    CHECK (giris_yili BETWEEN 2000 AND YEAR(GETDATE())),
    CONSTRAINT CK_ogrenciler_durum    CHECK (durum IN (N'aktif', N'mezun', N'pasif'))
);
GO


/* =====================================================================
   5) ŞEHİRLER
   Türkiye'nin 81 ili ve bulunduğu coğrafi bölge (gerçek açık veri).
   IDENTITY kullanmıyoruz: şehir numarası = plaka kodu (Ankara = 6).
   ===================================================================== */
CREATE TABLE sehirler (
    sehir_id   TINYINT       NOT NULL,     -- Plaka kodu
    sehir_adi  NVARCHAR(30)  NOT NULL,
    bolge      NVARCHAR(25)  NOT NULL,

    CONSTRAINT PK_sehirler       PRIMARY KEY (sehir_id),
    CONSTRAINT UQ_sehirler_ad    UNIQUE (sehir_adi),
    CONSTRAINT CK_sehirler_plaka CHECK (sehir_id BETWEEN 1 AND 81),
    CONSTRAINT CK_sehirler_bolge CHECK (bolge IN
        (N'Marmara', N'Ege', N'Akdeniz', N'İç Anadolu', N'Karadeniz',
         N'Doğu Anadolu', N'Güneydoğu Anadolu'))
);
GO


/* =====================================================================
   6) SEKTÖRLER
   Firmaların faaliyet alanı: Yazılım, İnşaat, Sağlık, Bankacılık...
   ===================================================================== */
CREATE TABLE sektorler (
    sektor_id   INT IDENTITY(1,1) NOT NULL,
    sektor_adi  NVARCHAR(60)      NOT NULL,

    CONSTRAINT PK_sektorler     PRIMARY KEY (sektor_id),
    CONSTRAINT UQ_sektorler_ad  UNIQUE (sektor_adi)
);
GO


/* =====================================================================
   7) FİRMALAR
   Staj imkânı sunan firmalar.
   sektör 1 --- N firma, şehir 1 --- N firma
   ===================================================================== */
CREATE TABLE firmalar (
    firma_id        INT IDENTITY(1,1) NOT NULL,
    firma_adi       NVARCHAR(150)     NOT NULL,
    vergi_no        CHAR(10)          NOT NULL,
    sektor_id       INT               NOT NULL,
    sehir_id        TINYINT           NOT NULL,
    calisan_sayisi  INT               NOT NULL,
    eposta          NVARCHAR(100)     NOT NULL,
    telefon         VARCHAR(15)       NULL,
    web_sitesi      NVARCHAR(150)     NULL,
    aktif_mi        BIT               NOT NULL      -- BIT: 1 = evet, 0 = hayır
        CONSTRAINT DF_firmalar_aktif DEFAULT 1,
    kayit_tarihi    DATETIME2(0)      NOT NULL
        CONSTRAINT DF_firmalar_kayit_tarihi DEFAULT SYSDATETIME(),

    CONSTRAINT PK_firmalar           PRIMARY KEY (firma_id),
    CONSTRAINT FK_firmalar_sektorler FOREIGN KEY (sektor_id)
        REFERENCES sektorler (sektor_id),
    CONSTRAINT FK_firmalar_sehirler  FOREIGN KEY (sehir_id)
        REFERENCES sehirler (sehir_id),
    -- Aynı firma iki kez kaydedilemez (vergi numarası benzersizdir)
    CONSTRAINT UQ_firmalar_vergi_no  UNIQUE (vergi_no),
    -- Vergi numarası tam 10 rakam olmalı
    CONSTRAINT CK_firmalar_vergi_no  CHECK (LEN(vergi_no) = 10 AND vergi_no NOT LIKE '%[^0-9]%'),
    CONSTRAINT CK_firmalar_calisan   CHECK (calisan_sayisi > 0),
    CONSTRAINT CK_firmalar_eposta    CHECK (eposta LIKE N'%_@_%._%')
);
GO


/* =====================================================================
   8) İLANLAR
   Firmaların yayınladığı staj ilanları (firma 1 --- N ilan).
   ===================================================================== */
CREATE TABLE ilanlar (
    ilan_id             INT IDENTITY(1,1) NOT NULL,
    firma_id            INT               NOT NULL,
    baslik              NVARCHAR(150)     NOT NULL,
    aciklama            NVARCHAR(1000)    NULL,
    staj_turu           NVARCHAR(15)      NOT NULL,
    kontenjan           SMALLINT          NOT NULL,
    ucretli_mi          BIT               NOT NULL
        CONSTRAINT DF_ilanlar_ucretli DEFAULT 0,
    yayin_tarihi        DATE              NOT NULL
        CONSTRAINT DF_ilanlar_yayin_tarihi DEFAULT CAST(GETDATE() AS DATE),
    son_basvuru_tarihi  DATE              NOT NULL,
    baslangic_tarihi    DATE              NOT NULL,
    bitis_tarihi        DATE              NOT NULL,
    durum               NVARCHAR(10)      NOT NULL
        CONSTRAINT DF_ilanlar_durum DEFAULT N'açık',

    CONSTRAINT PK_ilanlar          PRIMARY KEY (ilan_id),
    CONSTRAINT FK_ilanlar_firmalar FOREIGN KEY (firma_id)
        REFERENCES firmalar (firma_id),
    CONSTRAINT CK_ilanlar_staj_turu CHECK (staj_turu IN (N'Yaz stajı', N'Dönem içi', N'Uzaktan')),
    CONSTRAINT CK_ilanlar_kontenjan CHECK (kontenjan > 0),
    CONSTRAINT CK_ilanlar_durum     CHECK (durum IN (N'açık', N'kapalı')),
    -- Tarih mantığı: yayın <= son başvuru < staj başlangıcı < staj bitişi
    CONSTRAINT CK_ilanlar_son_basvuru CHECK (son_basvuru_tarihi >= yayin_tarihi),
    CONSTRAINT CK_ilanlar_baslangic   CHECK (baslangic_tarihi > son_basvuru_tarihi),
    CONSTRAINT CK_ilanlar_bitis       CHECK (bitis_tarihi > baslangic_tarihi)
);
GO


/* =====================================================================
   9) YETKİNLİKLER
   Python, SQL, AutoCAD, İngilizce, Takım çalışması gibi beceriler.
   ===================================================================== */
CREATE TABLE yetkinlikler (
    yetkinlik_id   INT IDENTITY(1,1) NOT NULL,
    yetkinlik_adi  NVARCHAR(60)      NOT NULL,
    kategori       NVARCHAR(15)      NOT NULL,

    CONSTRAINT PK_yetkinlikler          PRIMARY KEY (yetkinlik_id),
    CONSTRAINT UQ_yetkinlikler_ad       UNIQUE (yetkinlik_adi),
    CONSTRAINT CK_yetkinlikler_kategori CHECK (kategori IN (N'Teknik', N'Yabancı dil', N'Kişisel'))
);
GO


/* =====================================================================
   10) İLAN YETKİNLİKLERİ  (ÇOKA ÇOK: ilan <-> yetkinlik)
   Bir ilan birden çok yetkinlik ister, bir yetkinlik birçok ilanda istenir.
   Bu "ara tablo" iki tarafı birbirine bağlar.
   ===================================================================== */
CREATE TABLE ilan_yetkinlikleri (
    ilan_id       INT      NOT NULL,
    yetkinlik_id  INT      NOT NULL,
    min_seviye    TINYINT  NOT NULL            -- 1 = başlangıç ... 5 = uzman
        CONSTRAINT DF_ilan_yetkinlikleri_seviye DEFAULT 1,
    zorunlu_mu    BIT      NOT NULL            -- 1 = şart, 0 = tercih sebebi
        CONSTRAINT DF_ilan_yetkinlikleri_zorunlu DEFAULT 1,

    -- Bileşik birincil anahtar: aynı ilana aynı yetkinlik iki kez eklenemez
    CONSTRAINT PK_ilan_yetkinlikleri PRIMARY KEY (ilan_id, yetkinlik_id),
    -- ON DELETE CASCADE: ilan silinirse, o ilanın yetkinlik satırları da otomatik silinir
    CONSTRAINT FK_ilan_yetkinlikleri_ilanlar FOREIGN KEY (ilan_id)
        REFERENCES ilanlar (ilan_id) ON DELETE CASCADE,
    CONSTRAINT FK_ilan_yetkinlikleri_yetkinlikler FOREIGN KEY (yetkinlik_id)
        REFERENCES yetkinlikler (yetkinlik_id),
    CONSTRAINT CK_ilan_yetkinlikleri_seviye CHECK (min_seviye BETWEEN 1 AND 5)
);
GO


/* =====================================================================
   11) ÖĞRENCİ YETKİNLİKLERİ  (ÇOKA ÇOK: öğrenci <-> yetkinlik)
   Hangi öğrencinin hangi beceriye hangi seviyede sahip olduğu.
   İlan yetkinlikleriyle karşılaştırılarak "ilana uygun öğrenciler" bulunur.
   ===================================================================== */
CREATE TABLE ogrenci_yetkinlikleri (
    ogrenci_id    INT      NOT NULL,
    yetkinlik_id  INT      NOT NULL,
    seviye        TINYINT  NOT NULL,

    CONSTRAINT PK_ogrenci_yetkinlikleri PRIMARY KEY (ogrenci_id, yetkinlik_id),
    CONSTRAINT FK_ogrenci_yetkinlikleri_ogrenciler FOREIGN KEY (ogrenci_id)
        REFERENCES ogrenciler (ogrenci_id) ON DELETE CASCADE,
    CONSTRAINT FK_ogrenci_yetkinlikleri_yetkinlikler FOREIGN KEY (yetkinlik_id)
        REFERENCES yetkinlikler (yetkinlik_id),
    CONSTRAINT CK_ogrenci_yetkinlikleri_seviye CHECK (seviye BETWEEN 1 AND 5)
);
GO


/* =====================================================================
   12) BAŞVURULAR  (ÇOKA ÇOK: öğrenci <-> ilan)
   Bir öğrenci birçok ilana, bir ilana birçok öğrenci başvurabilir.
   ===================================================================== */
CREATE TABLE basvurular (
    basvuru_id      INT IDENTITY(1,1) NOT NULL,
    ogrenci_id      INT               NOT NULL,
    ilan_id         INT               NOT NULL,
    basvuru_tarihi  DATETIME2(0)      NOT NULL
        CONSTRAINT DF_basvurular_tarih DEFAULT SYSDATETIME(),
    durum           NVARCHAR(15)      NOT NULL
        CONSTRAINT DF_basvurular_durum DEFAULT N'beklemede',
    sonuc_tarihi    DATETIME2(0)      NULL,     -- Sonuçlanınca doldurulur
    on_yazi         NVARCHAR(1000)    NULL,

    CONSTRAINT PK_basvurular             PRIMARY KEY (basvuru_id),
    CONSTRAINT FK_basvurular_ogrenciler  FOREIGN KEY (ogrenci_id)
        REFERENCES ogrenciler (ogrenci_id),
    CONSTRAINT FK_basvurular_ilanlar     FOREIGN KEY (ilan_id)
        REFERENCES ilanlar (ilan_id),
    -- Bir öğrenci aynı ilana iki kez başvuramaz (tekrarlanan kayıt engeli)
    CONSTRAINT UQ_basvurular_ogrenci_ilan UNIQUE (ogrenci_id, ilan_id),
    CONSTRAINT CK_basvurular_durum       CHECK (durum IN
        (N'beklemede', N'kabul', N'red', N'geri çekildi')),
    -- Sonuç tarihi, başvuru tarihinden önce olamaz
    CONSTRAINT CK_basvurular_sonuc_tarihi CHECK (sonuc_tarihi IS NULL OR sonuc_tarihi >= basvuru_tarihi)
);
GO


/* =====================================================================
   13) STAJLAR  (BİRE BİR: başvuru -> staj)
   Kabul edilen bir başvurudan en fazla bir staj doğar.
   basvuru_id üzerindeki UNIQUE kısıtı bire bir ilişkiyi sağlar.
   ===================================================================== */
CREATE TABLE stajlar (
    staj_id           INT IDENTITY(1,1) NOT NULL,
    basvuru_id        INT               NOT NULL,
    danisman_id       INT               NOT NULL,   -- Stajı takip eden akademisyen
    baslangic_tarihi  DATE              NOT NULL,
    bitis_tarihi      DATE              NOT NULL,
    is_gunu           SMALLINT          NOT NULL,
    durum             NVARCHAR(15)      NOT NULL
        CONSTRAINT DF_stajlar_durum DEFAULT N'devam ediyor',

    CONSTRAINT PK_stajlar                PRIMARY KEY (staj_id),
    CONSTRAINT FK_stajlar_basvurular     FOREIGN KEY (basvuru_id)
        REFERENCES basvurular (basvuru_id),
    CONSTRAINT FK_stajlar_akademisyenler FOREIGN KEY (danisman_id)
        REFERENCES akademisyenler (akademisyen_id),
    CONSTRAINT UQ_stajlar_basvuru        UNIQUE (basvuru_id),      -- Bire bir
    CONSTRAINT CK_stajlar_tarih          CHECK (bitis_tarihi > baslangic_tarihi),
    CONSTRAINT CK_stajlar_is_gunu        CHECK (is_gunu >= 20),
    CONSTRAINT CK_stajlar_durum          CHECK (durum IN
        (N'devam ediyor', N'tamamlandı', N'iptal'))
);
GO


/* =====================================================================
   14) STAJ DEĞERLENDİRMELERİ  (BİRE BİR: staj -> değerlendirme)
   Firmanın ve danışmanın verdiği puanlar, öğrencinin firma memnuniyeti.
   ===================================================================== */
CREATE TABLE staj_degerlendirmeleri (
    degerlendirme_id      INT IDENTITY(1,1) NOT NULL,
    staj_id               INT               NOT NULL,
    firma_puani           TINYINT           NOT NULL,   -- 0-100
    akademisyen_puani     TINYINT           NULL,       -- 0-100, sonradan girilebilir
    ogrenci_memnuniyeti   TINYINT           NULL,       -- 1-5 yıldız
    sonuc                 NVARCHAR(10)      NULL,       -- geçti / kaldı
    aciklama              NVARCHAR(500)     NULL,
    degerlendirme_tarihi  DATE              NOT NULL
        CONSTRAINT DF_staj_degerlendirmeleri_tarih DEFAULT CAST(GETDATE() AS DATE),

    CONSTRAINT PK_staj_degerlendirmeleri         PRIMARY KEY (degerlendirme_id),
    CONSTRAINT FK_staj_degerlendirmeleri_stajlar FOREIGN KEY (staj_id)
        REFERENCES stajlar (staj_id),
    CONSTRAINT UQ_staj_degerlendirmeleri_staj    UNIQUE (staj_id),   -- Bire bir
    CONSTRAINT CK_staj_degerlendirmeleri_firma   CHECK (firma_puani BETWEEN 0 AND 100),
    CONSTRAINT CK_staj_degerlendirmeleri_akademisyen CHECK (akademisyen_puani BETWEEN 0 AND 100),
    CONSTRAINT CK_staj_degerlendirmeleri_memnuniyet  CHECK (ogrenci_memnuniyeti BETWEEN 1 AND 5),
    CONSTRAINT CK_staj_degerlendirmeleri_sonuc   CHECK (sonuc IN (N'geçti', N'kaldı'))
);
GO


/* =====================================================================
   KONTROL: Oluşan tabloları ve her tablodaki kısıt sayılarını listele.
   Sonuçta 14 satır görmelisiniz.
   ===================================================================== */
SELECT
    t.name AS tablo,
    (SELECT COUNT(*) FROM sys.columns c WHERE c.object_id = t.object_id)               AS sutun_sayisi,
    (SELECT COUNT(*) FROM sys.foreign_keys f WHERE f.parent_object_id = t.object_id)   AS fk_sayisi,
    (SELECT COUNT(*) FROM sys.check_constraints k WHERE k.parent_object_id = t.object_id) AS check_sayisi,
    (SELECT COUNT(*) FROM sys.default_constraints d WHERE d.parent_object_id = t.object_id) AS default_sayisi
FROM sys.tables t
ORDER BY t.create_date;
GO


/* #####################################################################
   BÖLÜM B - TEMEL VERİLER (INSERT)
   Sabit/tanım tabloları: fakülteler, bölümler, şehirler (81 il, gerçek veri),
   sektörler ve yetkinlikler. Öğrenci, firma, ilan, başvuru ve staj kayıtları
   (yaklaşık 9.400 kayıt) Scripts/veri_aktar.py ile CSV dosyalarından aktarılır
   ya da veritabanı yedeği (Database/StajTakipDB.bak) geri yüklenerek gelir.
   ##################################################################### */
USE StajTakipDB;
GO

-- fakulteler (4 kayıt)
SET IDENTITY_INSERT fakulteler ON;
INSERT INTO fakulteler (fakulte_id, fakulte_adi) VALUES
    (1, N'Mühendislik Fakültesi'),
    (2, N'İktisadi ve İdari Bilimler Fakültesi'),
    (3, N'Mimarlık ve Tasarım Fakültesi'),
    (4, N'Fen Fakültesi');
SET IDENTITY_INSERT fakulteler OFF;
GO

-- bolumler (11 kayıt)
SET IDENTITY_INSERT bolumler ON;
INSERT INTO bolumler (bolum_id, fakulte_id, bolum_adi, zorunlu_staj_gunu) VALUES
    (1, 1, N'Bilgisayar Mühendisliği', 40),
    (2, 1, N'Elektrik-Elektronik Mühendisliği', 40),
    (3, 1, N'Makine Mühendisliği', 40),
    (4, 1, N'İnşaat Mühendisliği', 40),
    (5, 1, N'Endüstri Mühendisliği', 40),
    (6, 2, N'İşletme', 20),
    (7, 2, N'İktisat', 20),
    (8, 3, N'Mimarlık', 40),
    (9, 3, N'İç Mimarlık', 30),
    (10, 4, N'Matematik', 20),
    (11, 4, N'Kimya', 30);
SET IDENTITY_INSERT bolumler OFF;
GO

-- sehirler (81 kayıt)
INSERT INTO sehirler (sehir_id, sehir_adi, bolge) VALUES
    (1, N'Adana', N'Akdeniz'),
    (2, N'Adıyaman', N'Güneydoğu Anadolu'),
    (3, N'Afyonkarahisar', N'Ege'),
    (4, N'Ağrı', N'Doğu Anadolu'),
    (5, N'Amasya', N'Karadeniz'),
    (6, N'Ankara', N'İç Anadolu'),
    (7, N'Antalya', N'Akdeniz'),
    (8, N'Artvin', N'Karadeniz'),
    (9, N'Aydın', N'Ege'),
    (10, N'Balıkesir', N'Marmara'),
    (11, N'Bilecik', N'Marmara'),
    (12, N'Bingöl', N'Doğu Anadolu'),
    (13, N'Bitlis', N'Doğu Anadolu'),
    (14, N'Bolu', N'Karadeniz'),
    (15, N'Burdur', N'Akdeniz'),
    (16, N'Bursa', N'Marmara'),
    (17, N'Çanakkale', N'Marmara'),
    (18, N'Çankırı', N'İç Anadolu'),
    (19, N'Çorum', N'Karadeniz'),
    (20, N'Denizli', N'Ege'),
    (21, N'Diyarbakır', N'Güneydoğu Anadolu'),
    (22, N'Edirne', N'Marmara'),
    (23, N'Elazığ', N'Doğu Anadolu'),
    (24, N'Erzincan', N'Doğu Anadolu'),
    (25, N'Erzurum', N'Doğu Anadolu'),
    (26, N'Eskişehir', N'İç Anadolu'),
    (27, N'Gaziantep', N'Güneydoğu Anadolu'),
    (28, N'Giresun', N'Karadeniz'),
    (29, N'Gümüşhane', N'Karadeniz'),
    (30, N'Hakkari', N'Doğu Anadolu'),
    (31, N'Hatay', N'Akdeniz'),
    (32, N'Isparta', N'Akdeniz'),
    (33, N'Mersin', N'Akdeniz'),
    (34, N'İstanbul', N'Marmara'),
    (35, N'İzmir', N'Ege'),
    (36, N'Kars', N'Doğu Anadolu'),
    (37, N'Kastamonu', N'Karadeniz'),
    (38, N'Kayseri', N'İç Anadolu'),
    (39, N'Kırklareli', N'Marmara'),
    (40, N'Kırşehir', N'İç Anadolu'),
    (41, N'Kocaeli', N'Marmara'),
    (42, N'Konya', N'İç Anadolu'),
    (43, N'Kütahya', N'Ege'),
    (44, N'Malatya', N'Doğu Anadolu'),
    (45, N'Manisa', N'Ege'),
    (46, N'Kahramanmaraş', N'Akdeniz'),
    (47, N'Mardin', N'Güneydoğu Anadolu'),
    (48, N'Muğla', N'Ege'),
    (49, N'Muş', N'Doğu Anadolu'),
    (50, N'Nevşehir', N'İç Anadolu'),
    (51, N'Niğde', N'İç Anadolu'),
    (52, N'Ordu', N'Karadeniz'),
    (53, N'Rize', N'Karadeniz'),
    (54, N'Sakarya', N'Marmara'),
    (55, N'Samsun', N'Karadeniz'),
    (56, N'Siirt', N'Güneydoğu Anadolu'),
    (57, N'Sinop', N'Karadeniz'),
    (58, N'Sivas', N'İç Anadolu'),
    (59, N'Tekirdağ', N'Marmara'),
    (60, N'Tokat', N'Karadeniz'),
    (61, N'Trabzon', N'Karadeniz'),
    (62, N'Tunceli', N'Doğu Anadolu'),
    (63, N'Şanlıurfa', N'Güneydoğu Anadolu'),
    (64, N'Uşak', N'Ege'),
    (65, N'Van', N'Doğu Anadolu'),
    (66, N'Yozgat', N'İç Anadolu'),
    (67, N'Zonguldak', N'Karadeniz'),
    (68, N'Aksaray', N'İç Anadolu'),
    (69, N'Bayburt', N'Karadeniz'),
    (70, N'Karaman', N'İç Anadolu'),
    (71, N'Kırıkkale', N'İç Anadolu'),
    (72, N'Batman', N'Güneydoğu Anadolu'),
    (73, N'Şırnak', N'Güneydoğu Anadolu'),
    (74, N'Bartın', N'Karadeniz'),
    (75, N'Ardahan', N'Doğu Anadolu'),
    (76, N'Iğdır', N'Doğu Anadolu'),
    (77, N'Yalova', N'Marmara'),
    (78, N'Karabük', N'Karadeniz'),
    (79, N'Kilis', N'Güneydoğu Anadolu'),
    (80, N'Osmaniye', N'Akdeniz'),
    (81, N'Düzce', N'Karadeniz');
GO

-- sektorler (14 kayıt)
SET IDENTITY_INSERT sektorler ON;
INSERT INTO sektorler (sektor_id, sektor_adi) VALUES
    (1, N'Yazılım ve Bilişim'),
    (2, N'Telekomünikasyon'),
    (3, N'Bankacılık ve Finans'),
    (4, N'Otomotiv'),
    (5, N'İnşaat'),
    (6, N'Enerji'),
    (7, N'Savunma Sanayi'),
    (8, N'Üretim ve İmalat'),
    (9, N'Danışmanlık'),
    (10, N'Perakende ve E-ticaret'),
    (11, N'Mimarlık ve Tasarım'),
    (12, N'Kimya ve İlaç'),
    (13, N'Lojistik'),
    (14, N'Eğitim');
SET IDENTITY_INSERT sektorler OFF;
GO

-- yetkinlikler (32 kayıt)
SET IDENTITY_INSERT yetkinlikler ON;
INSERT INTO yetkinlikler (yetkinlik_id, yetkinlik_adi, kategori) VALUES
    (1, N'Python', N'Teknik'),
    (2, N'Java', N'Teknik'),
    (3, N'C#', N'Teknik'),
    (4, N'SQL', N'Teknik'),
    (5, N'JavaScript', N'Teknik'),
    (6, N'Web Geliştirme', N'Teknik'),
    (7, N'Veri Analizi', N'Teknik'),
    (8, N'Makine Öğrenmesi', N'Teknik'),
    (9, N'Gömülü Sistemler', N'Teknik'),
    (10, N'PLC Programlama', N'Teknik'),
    (11, N'Devre Tasarımı', N'Teknik'),
    (12, N'MATLAB', N'Teknik'),
    (13, N'AutoCAD', N'Teknik'),
    (14, N'SolidWorks', N'Teknik'),
    (15, N'Revit', N'Teknik'),
    (16, N'SAP2000', N'Teknik'),
    (17, N'3D Modelleme', N'Teknik'),
    (18, N'Photoshop', N'Teknik'),
    (19, N'Excel', N'Teknik'),
    (20, N'Power BI', N'Teknik'),
    (21, N'Muhasebe', N'Teknik'),
    (22, N'Finansal Analiz', N'Teknik'),
    (23, N'Laboratuvar Teknikleri', N'Teknik'),
    (24, N'Kalite Yönetimi', N'Teknik'),
    (25, N'Üretim Planlama', N'Teknik'),
    (26, N'Proje Yönetimi', N'Kişisel'),
    (27, N'İngilizce', N'Yabancı dil'),
    (28, N'Almanca', N'Yabancı dil'),
    (29, N'Takım Çalışması', N'Kişisel'),
    (30, N'İletişim', N'Kişisel'),
    (31, N'Problem Çözme', N'Kişisel'),
    (32, N'Sunum Becerisi', N'Kişisel');
SET IDENTITY_INSERT yetkinlikler OFF;
GO


/* #####################################################################
   BÖLÜM C - SORGULAR
   ##################################################################### */
/* =====================================================================
   STAJ TAKİP VE ANALİZ SİSTEMİ
   Dosya : 02_Sorgular.sql
   İçerik: 3 View, 23 temel sorgu, 15 ileri düzey analiz,
           6 INSERT, 6 UPDATE, 6 DELETE

   KULLANIM
   - Önce 01_Veritabani_ve_Tablolar.sql çalıştırılmış ve veriler
     Scripts/veri_aktar.py ile yüklenmiş olmalı.
   - Bölüm 1'i (View'lar) bir kez çalıştırın.
   - Diğer sorguları tek tek çalıştırmak için sorguyu fareyle seçip F5'e basın.
   - Bölüm 4 (INSERT/UPDATE/DELETE) baştan sona birlikte çalıştırılmalıdır.
     Örnek kayıtları ekler, günceller ve sonunda siler; veritabanı eski
     hâline döner.

   SQL TEKNİKLERİ ÖZETİ  (hocanın istediği minimum -> bu dosyada kullanılan)
   ---------------------------------------------------------------------
   INSERT                5  -> D01-D06
   UPDATE                5  -> U01-U06
   DELETE                5  -> X01-X06
   WHERE                 5  -> S01, S05, S06, S07, S08, S15, S16, S17, S19, S20, S21, A06, A11, A15 ...
   ORDER BY              3  -> S01, S02, S03, S07, S10, S11, S12 ... (neredeyse hepsi)
   DISTINCT              3  -> S02, S03, S04, V3
   LIKE, BETWEEN, IN     5  -> LIKE: S05, S09 | BETWEEN: S06, S08 | IN: S06, S07, S16, S17
   INNER JOIN            5  -> S01, S02, S04, S07, S10, S11, S12, V1, V2 ...
   LEFT JOIN             3  -> S14, V2, V3, A06, A09, A11
   3+ tablo JOIN         3  -> S02, S04, S07, S11, V1, V2, V3, A14
   GROUP BY              5  -> S04, S09, S10, S11, S12, S13, S22, A02-A04, A07-A10, A12-A14
   HAVING                3  -> S12, S13, S18, A07
   COUNT/SUM/AVG/MIN/MAX    -> COUNT: S04 | SUM: S11 | AVG: S09, S10 | MIN/MAX: S10
   Subquery              5  -> S13, S15, S16, S17, S18, A07
   Correlated Subquery   2  -> S19, S20, S21, A05
   CASE WHEN             3  -> S09, S22, S23, V2, A03, A04, A08
   View                  3  -> V1 vw_basvuru_detay, V2 vw_staj_ozet, V3 vw_bolum_istatistik
   ===================================================================== */

USE StajTakipDB;
GO


/* #####################################################################
   BÖLÜM 1 - VIEW'LAR
   View = kayıtlı bir SELECT sorgusu. Sık kullanılan çok tablolu
   birleştirmeleri bir kez yazıp sonra tablo gibi kullanmamızı sağlar.
   CREATE OR ALTER: View yoksa oluşturur, varsa günceller.
   ##################################################################### */

/* ---------------------------------------------------------------------
   V1 | vw_basvuru_detay
   Amaç  : Her başvuruyu öğrenci, bölüm, ilan, firma, sektör ve şehir
           bilgileriyle tek satırda göstermek.
   Teknik: VIEW, INNER JOIN (7 tablo)
   --------------------------------------------------------------------- */
CREATE OR ALTER VIEW vw_basvuru_detay AS
SELECT
    b.basvuru_id, b.basvuru_tarihi, b.durum AS basvuru_durumu, b.sonuc_tarihi,
    o.ogrenci_id, o.ogrenci_no, CONCAT(o.ad, N' ', o.soyad) AS ogrenci_adi,
    o.sinif, o.gno, o.durum AS ogrenci_durumu,
    bo.bolum_id, bo.bolum_adi,
    i.ilan_id, i.baslik, i.staj_turu, i.ucretli_mi,
    i.yayin_tarihi, i.son_basvuru_tarihi, i.baslangic_tarihi,
    f.firma_id, f.firma_adi, se.sektor_adi, sh.sehir_adi, sh.bolge
FROM basvurular b
    INNER JOIN ogrenciler o ON o.ogrenci_id = b.ogrenci_id
    INNER JOIN bolumler  bo ON bo.bolum_id  = o.bolum_id
    INNER JOIN ilanlar    i ON i.ilan_id    = b.ilan_id
    INNER JOIN firmalar   f ON f.firma_id   = i.firma_id
    INNER JOIN sektorler se ON se.sektor_id = f.sektor_id
    INNER JOIN sehirler  sh ON sh.sehir_id  = f.sehir_id;
GO

/* ---------------------------------------------------------------------
   V2 | vw_staj_ozet
   Amaç  : Her stajı öğrenci, firma, danışman ve değerlendirme puanlarıyla
           birlikte göstermek. Değerlendirmesi henüz girilmemiş stajlar da
           listelensin diye değerlendirme tablosu LEFT JOIN ile bağlanır.
   Teknik: VIEW, INNER JOIN (9 tablo), LEFT JOIN, CASE WHEN
   --------------------------------------------------------------------- */
CREATE OR ALTER VIEW vw_staj_ozet AS
SELECT
    s.staj_id, s.baslangic_tarihi, s.bitis_tarihi, s.is_gunu, s.durum AS staj_durumu,
    o.ogrenci_id, o.ogrenci_no, CONCAT(o.ad, N' ', o.soyad) AS ogrenci_adi,
    bo.bolum_adi, bo.zorunlu_staj_gunu,
    i.ilan_id, i.baslik, i.staj_turu,
    f.firma_id, f.firma_adi, se.sektor_adi, sh.sehir_adi,
    a.akademisyen_id AS danisman_id, CONCAT(a.unvan, N' ', a.ad, N' ', a.soyad) AS danisman,
    d.firma_puani, d.akademisyen_puani, d.ogrenci_memnuniyeti, d.sonuc,
    -- Genel puan: firma ve danışman puanlarının ortalaması (danışman puanı yoksa hesaplanmaz)
    CASE WHEN d.akademisyen_puani IS NULL THEN NULL
         ELSE CAST((CAST(d.firma_puani AS INT) + d.akademisyen_puani) / 2.0 AS DECIMAL(5,2))
    END AS genel_puan
FROM stajlar s
    INNER JOIN basvurular     b ON b.basvuru_id     = s.basvuru_id
    INNER JOIN ogrenciler     o ON o.ogrenci_id     = b.ogrenci_id
    INNER JOIN bolumler      bo ON bo.bolum_id      = o.bolum_id
    INNER JOIN ilanlar        i ON i.ilan_id        = b.ilan_id
    INNER JOIN firmalar       f ON f.firma_id       = i.firma_id
    INNER JOIN sektorler     se ON se.sektor_id     = f.sektor_id
    INNER JOIN sehirler      sh ON sh.sehir_id      = f.sehir_id
    INNER JOIN akademisyenler a ON a.akademisyen_id = s.danisman_id
    LEFT  JOIN staj_degerlendirmeleri d ON d.staj_id = s.staj_id;
GO

/* ---------------------------------------------------------------------
   V3 | vw_bolum_istatistik
   Amaç  : Her bölüm için öğrenci sayısı, başvuru yapan, staj bulan öğrenci
           sayısı ve staj bulma oranı. Hiç başvurusu olmayan öğrenciler de
           sayılsın diye LEFT JOIN kullanılır.
   Teknik: VIEW, LEFT JOIN, COUNT(DISTINCT), CASE WHEN, GROUP BY
   --------------------------------------------------------------------- */
CREATE OR ALTER VIEW vw_bolum_istatistik AS
SELECT
    bo.bolum_id, bo.bolum_adi, fa.fakulte_adi,
    COUNT(DISTINCT o.ogrenci_id) AS ogrenci_sayisi,
    COUNT(DISTINCT b.ogrenci_id) AS basvuru_yapan,
    COUNT(DISTINCT CASE WHEN b.durum = N'kabul' THEN b.ogrenci_id END) AS staj_bulan,
    CAST(100.0 * COUNT(DISTINCT CASE WHEN b.durum = N'kabul' THEN b.ogrenci_id END)
         / NULLIF(COUNT(DISTINCT b.ogrenci_id), 0) AS DECIMAL(5,2)) AS staj_bulma_orani
FROM bolumler bo
    INNER JOIN fakulteler fa ON fa.fakulte_id = bo.fakulte_id
    LEFT  JOIN ogrenciler  o ON o.bolum_id    = bo.bolum_id
    LEFT  JOIN basvurular  b ON b.ogrenci_id  = o.ogrenci_id
GROUP BY bo.bolum_id, bo.bolum_adi, fa.fakulte_adi;
GO


/* #####################################################################
   BÖLÜM 2 - TEMEL SORGULAR (S01 - S23)
   ##################################################################### */

/* S01 | Bilgisayar Mühendisliği'nin aktif öğrencileri
   Amaç  : Bir bölümün aktif öğrencilerini en yüksek GNO'dan başlayarak listelemek
   Teknik: INNER JOIN, WHERE (AND), ORDER BY (iki sütun) */
SELECT o.ogrenci_no, o.ad, o.soyad, o.sinif, o.gno
FROM ogrenciler o
    INNER JOIN bolumler b ON b.bolum_id = o.bolum_id
WHERE b.bolum_adi = N'Bilgisayar Mühendisliği'
  AND o.durum = N'aktif'
ORDER BY o.gno DESC, o.soyad;

/* S02 | Başvuru yapılan farklı sektörler
   Amaç  : Öğrencilerin hangi sektörlere başvurduğunu tekrarsız listelemek
   Teknik: DISTINCT, INNER JOIN (4 tablo), ORDER BY */
SELECT DISTINCT se.sektor_adi
FROM basvurular b
    INNER JOIN ilanlar    i ON i.ilan_id    = b.ilan_id
    INNER JOIN firmalar   f ON f.firma_id   = i.firma_id
    INNER JOIN sektorler se ON se.sektor_id = f.sektor_id
ORDER BY se.sektor_adi;

/* S03 | Firmaların bulunduğu farklı bölge ve şehirler
   Amaç  : Staj imkânı sunulan şehirleri bölgeleriyle birlikte görmek
   Teknik: DISTINCT (iki sütun), INNER JOIN, ORDER BY */
SELECT DISTINCT sh.bolge, sh.sehir_adi
FROM firmalar f
    INNER JOIN sehirler sh ON sh.sehir_id = f.sehir_id
ORDER BY sh.bolge, sh.sehir_adi;

/* S04 | Her bölümün öğrencilerinin kaç farklı firmada staj yaptığı
   Amaç  : Bölümlerin firma çeşitliliğini ölçmek
   Teknik: COUNT(DISTINCT), INNER JOIN (5 tablo), GROUP BY, ORDER BY */
SELECT bo.bolum_adi,
       COUNT(*)                   AS staj_sayisi,
       COUNT(DISTINCT i.firma_id) AS farkli_firma_sayisi
FROM stajlar s
    INNER JOIN basvurular  b ON b.basvuru_id = s.basvuru_id
    INNER JOIN ogrenciler  o ON o.ogrenci_id = b.ogrenci_id
    INNER JOIN bolumler   bo ON bo.bolum_id  = o.bolum_id
    INNER JOIN ilanlar     i ON i.ilan_id    = b.ilan_id
GROUP BY bo.bolum_adi
ORDER BY farkli_firma_sayisi DESC;

/* S05 | Başlığında "Yazılım" veya "Veri" geçen açık ilanlar
   Amaç  : Yazılım ve veri alanındaki güncel staj fırsatlarını bulmak
   Teknik: LIKE (% joker karakteri), WHERE (OR ve AND birlikte), INNER JOIN */
SELECT i.ilan_id, i.baslik, f.firma_adi, i.staj_turu, i.son_basvuru_tarihi
FROM ilanlar i
    INNER JOIN firmalar f ON f.firma_id = i.firma_id
WHERE (i.baslik LIKE N'%Yazılım%' OR i.baslik LIKE N'%Veri%')
  AND i.durum = N'açık'
ORDER BY i.son_basvuru_tarihi;

/* S06 | GNO'su 3.00 - 4.00 arasında olan 3. ve 4. sınıf aktif öğrenciler
   Amaç  : Staj için önerilebilecek başarılı son sınıf öğrencilerini bulmak
   Teknik: BETWEEN, IN, WHERE, INNER JOIN */
SELECT o.ogrenci_no, o.ad, o.soyad, b.bolum_adi, o.sinif, o.gno
FROM ogrenciler o
    INNER JOIN bolumler b ON b.bolum_id = o.bolum_id
WHERE o.gno BETWEEN 3.00 AND 4.00
  AND o.sinif IN (3, 4)
  AND o.durum = N'aktif'
ORDER BY o.gno DESC;

/* S07 | İstanbul, Ankara ve İzmir'deki firmalar
   Amaç  : Büyük şehirlerdeki firmaları sektörleriyle listelemek
   Teknik: IN, INNER JOIN (3 tablo), ORDER BY */
SELECT sh.sehir_adi, f.firma_adi, se.sektor_adi, f.calisan_sayisi
FROM firmalar f
    INNER JOIN sehirler  sh ON sh.sehir_id  = f.sehir_id
    INNER JOIN sektorler se ON se.sektor_id = f.sektor_id
WHERE sh.sehir_adi IN (N'İstanbul', N'Ankara', N'İzmir')
ORDER BY sh.sehir_adi, f.calisan_sayisi DESC;

/* S08 | 2026 yazında başlayan stajlar
   Amaç  : Belirli bir tarih aralığında başlayan stajları görmek
   Teknik: BETWEEN (tarih), View kullanımı (V2), ORDER BY */
SELECT ogrenci_adi, bolum_adi, firma_adi, baslangic_tarihi, bitis_tarihi, is_gunu
FROM vw_staj_ozet
WHERE baslangic_tarihi BETWEEN '2026-06-01' AND '2026-08-31'
ORDER BY baslangic_tarihi;

/* S09 | Şirket türüne göre firma sayısı ve ortalama çalışan sayısı
   Amaç  : Anonim ve limited şirketlerin büyüklüğünü karşılaştırmak
   Teknik: LIKE, CASE WHEN, GROUP BY, COUNT, AVG, alt sorgu (FROM içinde) */
SELECT sirket_turu,
       COUNT(*)            AS firma_sayisi,
       AVG(calisan_sayisi) AS ortalama_calisan
FROM (
    SELECT calisan_sayisi,
           CASE WHEN firma_adi LIKE N'%A.Ş.%'    THEN N'Anonim Şirket'
                WHEN firma_adi LIKE N'%Ltd.%' THEN N'Limited Şirket'
                ELSE N'Diğer'
           END AS sirket_turu
    FROM firmalar
) AS t
GROUP BY sirket_turu
ORDER BY firma_sayisi DESC;

/* S10 | Bölümlere göre öğrenci sayısı ve GNO istatistikleri
   Amaç  : Bölümlerin akademik başarısını karşılaştırmak
   Teknik: GROUP BY, COUNT, MIN, MAX, AVG, INNER JOIN, ORDER BY */
SELECT b.bolum_adi,
       COUNT(*)                         AS ogrenci_sayisi,
       MIN(o.gno)                       AS en_dusuk_gno,
       MAX(o.gno)                       AS en_yuksek_gno,
       CAST(AVG(o.gno) AS DECIMAL(3,2)) AS ortalama_gno
FROM ogrenciler o
    INNER JOIN bolumler b ON b.bolum_id = o.bolum_id
GROUP BY b.bolum_adi
ORDER BY ortalama_gno DESC;

/* S11 | Sektörlere göre ilan sayısı ve toplam kontenjan
   Amaç  : Hangi sektörün en çok stajyer alabildiğini görmek
   Teknik: SUM, COUNT, GROUP BY, INNER JOIN (3 tablo), ORDER BY */
SELECT se.sektor_adi,
       COUNT(i.ilan_id) AS ilan_sayisi,
       SUM(i.kontenjan) AS toplam_kontenjan
FROM ilanlar i
    INNER JOIN firmalar   f ON f.firma_id   = i.firma_id
    INNER JOIN sektorler se ON se.sektor_id = f.sektor_id
GROUP BY se.sektor_adi
ORDER BY toplam_kontenjan DESC;

/* S12 | 5'ten fazla ilan yayınlamış firmalar
   Amaç  : En aktif staj veren firmaları bulmak
   Teknik: GROUP BY, HAVING, COUNT, INNER JOIN */
SELECT f.firma_adi, COUNT(*) AS ilan_sayisi
FROM ilanlar i
    INNER JOIN firmalar f ON f.firma_id = i.firma_id
GROUP BY f.firma_id, f.firma_adi
HAVING COUNT(*) > 5
ORDER BY ilan_sayisi DESC;

/* S13 | Ortalama firma puanı genel ortalamanın üzerinde olan sektörler
   Amaç  : Stajyerlerine yüksek puan veren sektörleri bulmak
   Teknik: HAVING + alt sorgu, AVG, GROUP BY, View kullanımı (V2) */
SELECT sektor_adi,
       COUNT(firma_puani)                            AS degerlendirme_sayisi,
       CAST(AVG(firma_puani * 1.0) AS DECIMAL(5,2)) AS ortalama_firma_puani
FROM vw_staj_ozet
WHERE firma_puani IS NOT NULL
GROUP BY sektor_adi
HAVING AVG(firma_puani * 1.0) > (SELECT AVG(firma_puani * 1.0) FROM staj_degerlendirmeleri)
ORDER BY ortalama_firma_puani DESC;

/* S14 | Her firmanın ilan sayısı (hiç ilan açmayanlar dahil)
   Amaç  : İlan açmayan firmaları da görebilmek
   Teknik: LEFT JOIN (eşleşmeyen satırlar NULL gelir), COUNT, GROUP BY */
SELECT f.firma_adi, COUNT(i.ilan_id) AS ilan_sayisi
FROM firmalar f
    LEFT JOIN ilanlar i ON i.firma_id = f.firma_id
GROUP BY f.firma_id, f.firma_adi
ORDER BY ilan_sayisi, f.firma_adi;

/* S15 | GNO'su okul ortalamasının üzerinde olan öğrenciler
   Amaç  : Başarılı öğrencileri belirlemek
   Teknik: Alt sorgu (WHERE içinde tek değer döndüren), INNER JOIN */
SELECT o.ogrenci_no, o.ad, o.soyad, b.bolum_adi, o.gno
FROM ogrenciler o
    INNER JOIN bolumler b ON b.bolum_id = o.bolum_id
WHERE o.gno > (SELECT AVG(gno) FROM ogrenciler)
ORDER BY o.gno DESC;

/* S16 | En az bir staj yapmış öğrenciler
   Amaç  : Staj deneyimi olan öğrencileri listelemek
   Teknik: Alt sorgu + IN */
SELECT o.ogrenci_no, o.ad, o.soyad, o.sinif, o.durum
FROM ogrenciler o
WHERE o.ogrenci_id IN (SELECT b.ogrenci_id
                       FROM basvurular b
                           INNER JOIN stajlar s ON s.basvuru_id = b.basvuru_id)
ORDER BY o.soyad, o.ad;

/* S17 | Hiç başvuru yapmamış 3. ve 4. sınıf aktif öğrenciler
   Amaç  : Staj danışmanlarının ulaşması gereken öğrencileri bulmak
   Teknik: Alt sorgu + NOT IN, IN, INNER JOIN */
SELECT o.ogrenci_no, o.ad, o.soyad, b.bolum_adi, o.sinif
FROM ogrenciler o
    INNER JOIN bolumler b ON b.bolum_id = o.bolum_id
WHERE o.sinif IN (3, 4)
  AND o.durum = N'aktif'
  AND o.ogrenci_id NOT IN (SELECT ogrenci_id FROM basvurular)
ORDER BY b.bolum_adi, o.sinif DESC;

/* S18 | En çok başvuru alan ilan(lar)
   Amaç  : En popüler staj ilanını bulmak (eşitlik varsa hepsi listelenir)
   Teknik: İç içe alt sorgu, HAVING, MAX, COUNT, GROUP BY */
SELECT i.ilan_id, i.baslik, f.firma_adi, COUNT(*) AS basvuru_sayisi
FROM basvurular b
    INNER JOIN ilanlar  i ON i.ilan_id  = b.ilan_id
    INNER JOIN firmalar f ON f.firma_id = i.firma_id
GROUP BY i.ilan_id, i.baslik, f.firma_adi
HAVING COUNT(*) = (SELECT MAX(sayi)
                   FROM (SELECT COUNT(*) AS sayi FROM basvurular GROUP BY ilan_id) AS t);

/* S19 | Kendi bölüm ortalamasının üzerinde GNO'ya sahip öğrenciler
   Amaç  : Her öğrenciyi kendi bölümüyle kıyaslamak
   Teknik: İLİŞKİLİ (correlated) alt sorgu: alt sorgu dıştaki o.bolum_id'yi
           kullanır ve her öğrenci için yeniden çalışır */
SELECT o.ogrenci_no, o.ad, o.soyad, b.bolum_adi, o.gno
FROM ogrenciler o
    INNER JOIN bolumler b ON b.bolum_id = o.bolum_id
WHERE o.gno > (SELECT AVG(o2.gno)
               FROM ogrenciler o2
               WHERE o2.bolum_id = o.bolum_id)
ORDER BY b.bolum_adi, o.gno DESC;

/* S20 | Her firmanın en son yayınladığı ilan
   Amaç  : Firmaların güncel ilanlarını görmek
   Teknik: İLİŞKİLİ alt sorgu, MAX */
SELECT f.firma_adi, i.baslik, i.yayin_tarihi, i.durum
FROM ilanlar i
    INNER JOIN firmalar f ON f.firma_id = i.firma_id
WHERE i.yayin_tarihi = (SELECT MAX(i2.yayin_tarihi)
                        FROM ilanlar i2
                        WHERE i2.firma_id = i.firma_id)
ORDER BY i.yayin_tarihi DESC;

/* S21 | Stajyerlerinden en az birine 90 ve üzeri puan vermiş firmalar
   Amaç  : Stajyerlerini çok başarılı bulan firmaları listelemek
   Teknik: İLİŞKİLİ alt sorgu + EXISTS */
SELECT f.firma_adi, f.calisan_sayisi
FROM firmalar f
WHERE EXISTS (SELECT 1
              FROM vw_staj_ozet v
              WHERE v.firma_id = f.firma_id
                AND v.firma_puani >= 90)
ORDER BY f.firma_adi;

/* S22 | Öğrencilerin başarı gruplarına göre dağılımı
   Amaç  : Kaç öğrencinin onur, yüksek onur veya riskli grupta olduğunu görmek
   Teknik: CASE WHEN (çok koşullu), GROUP BY, alt sorgu (FROM içinde) */
SELECT basari_grubu, COUNT(*) AS ogrenci_sayisi
FROM (
    SELECT CASE WHEN gno IS NULL  THEN N'5 - Henüz GNO yok'
                WHEN gno >= 3.50  THEN N'1 - Yüksek onur (3.50+)'
                WHEN gno >= 3.00  THEN N'2 - Onur (3.00 - 3.49)'
                WHEN gno >= 2.00  THEN N'3 - Normal (2.00 - 2.99)'
                ELSE                   N'4 - Riskli (2.00 altı)'
           END AS basari_grubu
    FROM ogrenciler
    WHERE durum = N'aktif'
) AS t
GROUP BY basari_grubu
ORDER BY basari_grubu;

/* S23 | Tamamlanan stajların başarı derecesi
   Amaç  : Değerlendirilen stajları puana göre derecelendirmek
   Teknik: CASE WHEN, View kullanımı (V2), ORDER BY */
SELECT ogrenci_adi, firma_adi, firma_puani, akademisyen_puani, genel_puan,
       CASE WHEN genel_puan IS NULL THEN N'Danışman notu bekleniyor'
            WHEN genel_puan >= 85    THEN N'Pekiyi'
            WHEN genel_puan >= 70    THEN N'İyi'
            WHEN genel_puan >= 60    THEN N'Orta'
            ELSE                          N'Başarısız'
       END AS derece
FROM vw_staj_ozet
WHERE staj_durumu = N'tamamlandı'
ORDER BY genel_puan DESC;


/* #####################################################################
   BÖLÜM 3 - İLERİ DÜZEY ANALİZLER (A01 - A15)
   ##################################################################### */

/* A01 | Bölümlere göre staj bulma oranı
   Problem: Hangi bölümün öğrencileri staj bulmakta zorlanıyor?
   Teknik : View kullanımı (V3), oran hesabı, ORDER BY */
SELECT bolum_adi, fakulte_adi, ogrenci_sayisi, basvuru_yapan, staj_bulan,
       staj_bulma_orani AS staj_bulma_orani_yuzde
FROM vw_bolum_istatistik
ORDER BY staj_bulma_orani DESC;

/* A02 | Her şehirde en çok stajyer alan ilk 3 firma
   Problem: Her kategoride (şehirde) en başarılı ilk üç kayıt
   Teknik : CTE (WITH), ROW_NUMBER() OVER (PARTITION BY ...), GROUP BY */
WITH firma_stajyer AS (
    SELECT sehir_adi, firma_adi, COUNT(*) AS stajyer_sayisi
    FROM vw_staj_ozet
    GROUP BY sehir_adi, firma_adi
),
sirali AS (
    SELECT sehir_adi, firma_adi, stajyer_sayisi,
           ROW_NUMBER() OVER (PARTITION BY sehir_adi
                              ORDER BY stajyer_sayisi DESC, firma_adi) AS sira
    FROM firma_stajyer
)
SELECT sehir_adi, sira, firma_adi, stajyer_sayisi
FROM sirali
WHERE sira <= 3
ORDER BY sehir_adi, sira;

/* A03 | Yıllara göre başvuru, kabul ve bir önceki yıla göre değişim
   Problem: Yıllık değişim oranları
   Teknik : CTE, LAG() (önceki satırın değeri), CASE WHEN, YEAR() */
WITH yillik AS (
    SELECT YEAR(basvuru_tarihi) AS yil,
           COUNT(*) AS basvuru_sayisi,
           SUM(CASE WHEN durum = N'kabul' THEN 1 ELSE 0 END) AS kabul_sayisi
    FROM basvurular
    GROUP BY YEAR(basvuru_tarihi)
)
SELECT yil, basvuru_sayisi, kabul_sayisi,
       CAST(100.0 * kabul_sayisi / basvuru_sayisi AS DECIMAL(5,2)) AS kabul_orani_yuzde,
       CAST(100.0 * (basvuru_sayisi - LAG(basvuru_sayisi) OVER (ORDER BY yil))
            / LAG(basvuru_sayisi) OVER (ORDER BY yil) AS DECIMAL(6,2)) AS basvuru_degisim_yuzde
FROM yillik
ORDER BY yil;

/* A04 | Sektörlere göre kabul oranı ve toplam başvurular içindeki payı
   Problem: Bir grubun toplam içindeki payı, yüzdelik dağılım
   Teknik : SUM() OVER () (tüm satırların toplamı), CASE WHEN, View (V1) */
SELECT sektor_adi,
       COUNT(*) AS sonuclanan_basvuru,
       SUM(CASE WHEN basvuru_durumu = N'kabul' THEN 1 ELSE 0 END) AS kabul,
       CAST(100.0 * SUM(CASE WHEN basvuru_durumu = N'kabul' THEN 1 ELSE 0 END)
            / COUNT(*) AS DECIMAL(5,2)) AS kabul_orani_yuzde,
       CAST(100.0 * COUNT(*) / SUM(COUNT(*)) OVER () AS DECIMAL(5,2)) AS basvuru_payi_yuzde
FROM vw_basvuru_detay
WHERE basvuru_durumu <> N'beklemede'
GROUP BY sektor_adi
ORDER BY kabul_orani_yuzde DESC;

/* A05 | Bir ilanın zorunlu yetkinliklerinin TAMAMINI karşılayan öğrenciler
   Problem: Birden fazla kriteri aynı anda sağlayan kayıtlar
   Teknik : Değişken (DECLARE), iç içe NOT EXISTS (ilişkisel bölme),
            İLİŞKİLİ alt sorgu
   Mantık : "İlanın istediği ama öğrencide (yeterli seviyede) olmayan
            hiçbir yetkinlik yoksa" öğrenci uygundur.
   Not    : @ilan_id değerini değiştirerek başka ilanlar için çalıştırılabilir. */
DECLARE @ilan_id INT = 114;

SELECT o.ogrenci_no, o.ad, o.soyad, b.bolum_adi, o.sinif, o.gno
FROM ogrenciler o
    INNER JOIN bolumler b ON b.bolum_id = o.bolum_id
WHERE o.durum = N'aktif'
  AND NOT EXISTS (
        SELECT 1
        FROM ilan_yetkinlikleri iy
        WHERE iy.ilan_id = @ilan_id
          AND iy.zorunlu_mu = 1
          AND NOT EXISTS (
                SELECT 1
                FROM ogrenci_yetkinlikleri oy
                WHERE oy.ogrenci_id   = o.ogrenci_id
                  AND oy.yetkinlik_id = iy.yetkinlik_id
                  AND oy.seviye      >= iy.min_seviye))
ORDER BY o.gno DESC;

/* A06 | Hiç başvuru almadan kapanan ilanlar
   Problem: Hiç işlem yapılmamış kayıtlar
   Teknik : LEFT JOIN + IS NULL, DATEDIFF */
SELECT i.ilan_id, i.baslik, f.firma_adi, i.staj_turu, i.yayin_tarihi, i.son_basvuru_tarihi,
       DATEDIFF(DAY, i.yayin_tarihi, i.son_basvuru_tarihi) AS yayinda_kalma_gun
FROM ilanlar i
    INNER JOIN firmalar   f ON f.firma_id = i.firma_id
    LEFT  JOIN basvurular b ON b.ilan_id  = i.ilan_id
WHERE b.basvuru_id IS NULL
  AND i.durum = N'kapalı'
ORDER BY i.son_basvuru_tarihi DESC;

/* A07 | Öğrenci memnuniyeti genel ortalamanın üzerinde olan firmalar
   Problem: Kategori ortalamasının üzerindeki kayıtlar
   Teknik : HAVING (iki koşul) + alt sorgu, AVG, View (V2) */
SELECT firma_adi, sektor_adi,
       COUNT(ogrenci_memnuniyeti)                            AS degerlendirme_sayisi,
       CAST(AVG(ogrenci_memnuniyeti * 1.0) AS DECIMAL(3,2)) AS ortalama_memnuniyet
FROM vw_staj_ozet
GROUP BY firma_id, firma_adi, sektor_adi
HAVING COUNT(ogrenci_memnuniyeti) >= 3
   AND AVG(ogrenci_memnuniyeti * 1.0) > (SELECT AVG(ogrenci_memnuniyeti * 1.0)
                                        FROM staj_degerlendirmeleri)
ORDER BY ortalama_memnuniyet DESC, degerlendirme_sayisi DESC;

/* A08 | GNO dilimlerine göre kabul oranı
   Problem: Yüzdelik dağılımlar ve oranlar (GNO kabul şansını etkiliyor mu?)
   Teknik : CTE, CASE WHEN ile gruplama, oran hesabı */
WITH dilimli AS (
    SELECT CASE WHEN o.gno >= 3.50 THEN N'3.50 - 4.00'
                WHEN o.gno >= 3.00 THEN N'3.00 - 3.49'
                WHEN o.gno >= 2.50 THEN N'2.50 - 2.99'
                WHEN o.gno >= 2.00 THEN N'2.00 - 2.49'
                ELSE                    N'0.00 - 1.99'
           END AS gno_dilimi,
           b.durum
    FROM basvurular b
        INNER JOIN ogrenciler o ON o.ogrenci_id = b.ogrenci_id
    WHERE b.durum IN (N'kabul', N'red')
      AND o.gno IS NOT NULL
)
SELECT gno_dilimi,
       COUNT(*) AS sonuclanan_basvuru,
       SUM(CASE WHEN durum = N'kabul' THEN 1 ELSE 0 END) AS kabul,
       CAST(100.0 * SUM(CASE WHEN durum = N'kabul' THEN 1 ELSE 0 END) / COUNT(*)
            AS DECIMAL(5,2)) AS kabul_orani_yuzde
FROM dilimli
GROUP BY gno_dilimi
ORDER BY gno_dilimi DESC;

/* A09 | Yetkinlik arz-talep analizi
   Problem: İlanlarda en çok istenen 10 yetkinlik ve aktif öğrencilerin kaçında var?
   Teknik : İki CTE, LEFT JOIN, ISNULL, TOP, oran hesabı */
WITH talep AS (
    SELECT yetkinlik_id, COUNT(*) AS ilan_sayisi
    FROM ilan_yetkinlikleri
    GROUP BY yetkinlik_id
),
arz AS (
    SELECT oy.yetkinlik_id, COUNT(*) AS ogrenci_sayisi
    FROM ogrenci_yetkinlikleri oy
        INNER JOIN ogrenciler o ON o.ogrenci_id = oy.ogrenci_id
    WHERE o.durum = N'aktif'
    GROUP BY oy.yetkinlik_id
)
SELECT TOP 10
       y.yetkinlik_adi, y.kategori,
       t.ilan_sayisi                     AS isteyen_ilan,
       ISNULL(a.ogrenci_sayisi, 0)       AS sahip_ogrenci,
       CAST(1.0 * ISNULL(a.ogrenci_sayisi, 0) / t.ilan_sayisi AS DECIMAL(6,2)) AS ilan_basina_ogrenci
FROM talep t
    INNER JOIN yetkinlikler y ON y.yetkinlik_id = t.yetkinlik_id
    LEFT  JOIN arz          a ON a.yetkinlik_id = t.yetkinlik_id
ORDER BY t.ilan_sayisi DESC, y.yetkinlik_adi;

/* A10 | 2025 ve 2026 yaz stajı dönemlerinin karşılaştırılması
   Problem: İki farklı dönemin karşılaştırılması
   Teknik : Üç CTE, JOIN, LEFT JOIN, YEAR(), CAST */
WITH ilan_ozet AS (
    SELECT YEAR(baslangic_tarihi) AS yil,
           COUNT(*)               AS ilan_sayisi,
           SUM(kontenjan)         AS toplam_kontenjan,
           CAST(100.0 * SUM(CAST(ucretli_mi AS INT)) / COUNT(*) AS DECIMAL(5,2)) AS ucretli_ilan_yuzde
    FROM ilanlar
    WHERE staj_turu = N'Yaz stajı' AND YEAR(baslangic_tarihi) IN (2025, 2026)
    GROUP BY YEAR(baslangic_tarihi)
),
basvuru_ozet AS (
    SELECT YEAR(baslangic_tarihi) AS yil,
           COUNT(*) AS basvuru_sayisi,
           SUM(CASE WHEN basvuru_durumu = N'kabul' THEN 1 ELSE 0 END) AS kabul_sayisi
    FROM vw_basvuru_detay
    WHERE staj_turu = N'Yaz stajı' AND YEAR(baslangic_tarihi) IN (2025, 2026)
    GROUP BY YEAR(baslangic_tarihi)
),
puan_ozet AS (
    SELECT YEAR(baslangic_tarihi) AS yil,
           CAST(AVG(genel_puan) AS DECIMAL(5,2)) AS ortalama_genel_puan
    FROM vw_staj_ozet
    WHERE staj_turu = N'Yaz stajı' AND YEAR(baslangic_tarihi) IN (2025, 2026)
    GROUP BY YEAR(baslangic_tarihi)
)
SELECT io.yil, io.ilan_sayisi, io.toplam_kontenjan, io.ucretli_ilan_yuzde,
       bo.basvuru_sayisi, bo.kabul_sayisi,
       CAST(1.0 * bo.basvuru_sayisi / io.toplam_kontenjan AS DECIMAL(5,2)) AS kontenjan_basina_basvuru,
       po.ortalama_genel_puan
FROM ilan_ozet io
    INNER JOIN basvuru_ozet bo ON bo.yil = io.yil
    LEFT  JOIN puan_ozet    po ON po.yil = io.yil
ORDER BY io.yil;

/* A11 | Zorunlu staj gününü tamamlamamış 4. sınıf öğrenciler
   Problem: Eşik değerin altındaki kayıtlar (mezuniyet riski taşıyanlar)
   Teknik : CTE, LEFT JOIN, ISNULL, SUM, hesaplanan sütun */
WITH tamamlanan AS (
    SELECT b.ogrenci_id, SUM(s.is_gunu) AS toplam_is_gunu
    FROM stajlar s
        INNER JOIN basvurular b ON b.basvuru_id = s.basvuru_id
    WHERE s.durum = N'tamamlandı'
    GROUP BY b.ogrenci_id
)
SELECT o.ogrenci_no, o.ad, o.soyad, bo.bolum_adi,
       bo.zorunlu_staj_gunu,
       ISNULL(t.toplam_is_gunu, 0)                        AS tamamlanan_gun,
       bo.zorunlu_staj_gunu - ISNULL(t.toplam_is_gunu, 0) AS eksik_gun
FROM ogrenciler o
    INNER JOIN bolumler   bo ON bo.bolum_id  = o.bolum_id
    LEFT  JOIN tamamlanan  t ON t.ogrenci_id = o.ogrenci_id
WHERE o.sinif = 4
  AND o.durum = N'aktif'
  AND ISNULL(t.toplam_is_gunu, 0) < bo.zorunlu_staj_gunu
ORDER BY eksik_gun DESC, bo.bolum_adi;

/* A12 | Danışman akademisyenlerin staj yükü ve başarı oranları
   Problem: Üç veya daha fazla tablodan anlamlı sonuçlar
   Teknik : View (V2: 10 tablo), GROUP BY, COUNT, SUM + CASE, AVG */
SELECT danisman, bolum_adi,
       COUNT(*) AS staj_sayisi,
       SUM(CASE WHEN sonuc = N'geçti' THEN 1 ELSE 0 END) AS gecen,
       SUM(CASE WHEN sonuc = N'kaldı' THEN 1 ELSE 0 END) AS kalan,
       CAST(AVG(genel_puan) AS DECIMAL(5,2))            AS ortalama_genel_puan
FROM vw_staj_ozet
GROUP BY danisman_id, danisman, bolum_adi
ORDER BY staj_sayisi DESC, ortalama_genel_puan DESC;

/* A13 | Bölgelere göre ilan sayısı, ücretli ilan oranı ve ortalama staj süresi
   Problem: Bölgesel performans karşılaştırması
   Teknik : GROUP BY, AVG + DATEDIFF, SUM + CAST, INNER JOIN (3 tablo) */
SELECT sh.bolge,
       COUNT(*) AS ilan_sayisi,
       CAST(100.0 * SUM(CAST(i.ucretli_mi AS INT)) / COUNT(*) AS DECIMAL(5,2)) AS ucretli_ilan_yuzde,
       AVG(DATEDIFF(DAY, i.baslangic_tarihi, i.bitis_tarihi)) AS ortalama_staj_suresi_gun
FROM ilanlar i
    INNER JOIN firmalar  f ON f.firma_id  = i.firma_id
    INNER JOIN sehirler sh ON sh.sehir_id = f.sehir_id
GROUP BY sh.bolge
ORDER BY ilan_sayisi DESC;

/* A14 | İlanlarda en sık birlikte istenen yetkinlik çiftleri
   Problem: En sık birlikte görülen özellikler
   Teknik : SELF JOIN (tablonun kendisiyle birleştirilmesi), TOP, GROUP BY */
SELECT TOP 10
       y1.yetkinlik_adi AS yetkinlik_1,
       y2.yetkinlik_adi AS yetkinlik_2,
       COUNT(*)         AS birlikte_istenme_sayisi
FROM ilan_yetkinlikleri a
    INNER JOIN ilan_yetkinlikleri b ON b.ilan_id = a.ilan_id
                                   AND a.yetkinlik_id < b.yetkinlik_id
    INNER JOIN yetkinlikler y1 ON y1.yetkinlik_id = a.yetkinlik_id
    INNER JOIN yetkinlikler y2 ON y2.yetkinlik_id = b.yetkinlik_id
GROUP BY y1.yetkinlik_adi, y2.yetkinlik_adi
ORDER BY birlikte_istenme_sayisi DESC, yetkinlik_1, yetkinlik_2;

/* A15 | Firma ve danışman puanı arasında 20 puandan fazla fark olan stajlar
   Problem: Ortalamadan / beklenenden farklılaşan kayıtlar (tutarsız değerlendirmeler)
   Teknik : ABS(), CAST, WHERE, View (V2)
   Not    : Puan sütunları TINYINT (0-255). İki TINYINT'in farkı negatif olunca
            taşma hatası verir; bu yüzden önce INT'e çeviriyoruz. */
SELECT ogrenci_adi, firma_adi, danisman, firma_puani, akademisyen_puani,
       ABS(CAST(firma_puani AS INT) - akademisyen_puani) AS puan_farki
FROM vw_staj_ozet
WHERE ABS(CAST(firma_puani AS INT) - akademisyen_puani) > 20
ORDER BY puan_farki DESC;


/* #####################################################################
   BÖLÜM 4 - INSERT / UPDATE / DELETE SENARYOSU
   Senaryo: Yeni bir sektör ve firma sisteme katılır, ilan açar, yeni bir
   öğrenci başvurur ve kabul edilir. Ardından yapılan bütün örnek kayıtlar
   silinir; veritabanı eski hâline döner.
   Bu bölümü baştan sona tek seferde çalıştırın.
   ##################################################################### */

/* D01 | Yeni sektör ekleme
   Teknik: INSERT INTO ... VALUES (sektor_id IDENTITY ile otomatik verilir) */
INSERT INTO sektorler (sektor_adi)
VALUES (N'Oyun ve Eğlence');

/* D02 | Yeni firma ekleme
   Teknik: INSERT INTO ... SELECT (sektör numarası alt sorguyla bulunur);
           aktif_mi ve kayit_tarihi yazılmadığı için DEFAULT değer alır */
INSERT INTO firmalar (firma_adi, vergi_no, sektor_id, sehir_id, calisan_sayisi, eposta, telefon)
SELECT N'Örnek Oyun Stüdyosu A.Ş.', '9999999901', sektor_id, 35, 40,
       N'ik@ornekoyun.com.tr', '02321234567'
FROM sektorler
WHERE sektor_adi = N'Oyun ve Eğlence';

/* D03 | Yeni ilan ekleme
   Teknik: INSERT ... SELECT, DATEADD ile bugünden itibaren tarih hesaplama;
           yayin_tarihi, durum ve ucretli_mi DEFAULT değer alır */
INSERT INTO ilanlar (firma_id, baslik, aciklama, staj_turu, kontenjan,
                     son_basvuru_tarihi, baslangic_tarihi, bitis_tarihi)
SELECT firma_id, N'Oyun Geliştirme Stajyeri', N'Unity ile oyun geliştirme stajı.',
       N'Uzaktan', 2,
       DATEADD(DAY, 30,  CAST(GETDATE() AS DATE)),
       DATEADD(DAY, 60,  CAST(GETDATE() AS DATE)),
       DATEADD(DAY, 110, CAST(GETDATE() AS DATE))
FROM firmalar
WHERE vergi_no = '9999999901';

/* D04 | İlana istenen yetkinlikleri ekleme (tek komutla birden çok satır)
   Teknik: INSERT ... SELECT, IN, CROSS JOIN mantığı */
INSERT INTO ilan_yetkinlikleri (ilan_id, yetkinlik_id, min_seviye, zorunlu_mu)
SELECT i.ilan_id, y.yetkinlik_id, 2, 1
FROM ilanlar i, yetkinlikler y
WHERE i.baslik = N'Oyun Geliştirme Stajyeri'
  AND y.yetkinlik_adi IN (N'C#', N'3D Modelleme', N'Takım Çalışması');

/* D05 | Yeni öğrenci ekleme
   Teknik: INSERT ... SELECT; durum ve kayit_tarihi DEFAULT değer alır */
INSERT INTO ogrenciler (ogrenci_no, ad, soyad, eposta, bolum_id, sinif, giris_yili)
SELECT '261049999', N'Deniz', N'Örnekoğlu', N'261049999@ogr.universite.edu.tr',
       bolum_id, 1, 2026
FROM bolumler
WHERE bolum_adi = N'Bilgisayar Mühendisliği';

/* D06 | Öğrencinin ilana başvurması
   Teknik: INSERT ... SELECT (iki tablodan değer); basvuru_tarihi ve
           durum ('beklemede') DEFAULT değer alır */
INSERT INTO basvurular (ogrenci_id, ilan_id, on_yazi)
SELECT o.ogrenci_id, i.ilan_id, N'Oyun geliştirmeye çok ilgiliyim.'
FROM ogrenciler o, ilanlar i
WHERE o.ogrenci_no = '261049999'
  AND i.baslik = N'Oyun Geliştirme Stajyeri';

-- Kontrol: eklenen başvuru
SELECT ogrenci_adi, baslik, firma_adi, basvuru_durumu, basvuru_tarihi
FROM vw_basvuru_detay
WHERE ogrenci_no = '261049999';

/* U01 | Başvuruyu kabul etme
   Teknik: UPDATE ... SET (iki sütun), WHERE + alt sorgu */
UPDATE basvurular
SET durum = N'kabul',
    sonuc_tarihi = SYSDATETIME()
WHERE ogrenci_id = (SELECT ogrenci_id FROM ogrenciler WHERE ogrenci_no = '261049999');

/* U02 | Firma bilgilerini güncelleme
   Teknik: UPDATE, birden fazla sütun */
UPDATE firmalar
SET calisan_sayisi = 55,
    web_sitesi = N'www.ornekoyun.com.tr'
WHERE vergi_no = '9999999901';

/* U03 | İlan kontenjanını artırma
   Teknik: UPDATE, sütunun eski değeri üzerinden hesaplama */
UPDATE ilanlar
SET kontenjan = kontenjan + 2
WHERE baslik = N'Oyun Geliştirme Stajyeri';

/* U04 | Öğrencinin iletişim bilgisini güncelleme
   Teknik: UPDATE, WHERE */
UPDATE ogrenciler
SET telefon = '05321112233'
WHERE ogrenci_no = '261049999';

/* U05 | Son başvuru tarihi geçmiş ilanları otomatik kapatma (bakım işlemi)
   Teknik: UPDATE, WHERE (iki koşul), GETDATE()
   Not   : Gerçek veriler üzerinde çalışır; zaten kapalı olanlara dokunmaz. */
UPDATE ilanlar
SET durum = N'kapalı'
WHERE durum = N'açık'
  AND son_basvuru_tarihi < CAST(GETDATE() AS DATE);

/* U06 | Bitiş tarihi geçmiş stajları "tamamlandı" yapma (bakım işlemi)
   Teknik: UPDATE, WHERE (iki koşul), GETDATE() */
UPDATE stajlar
SET durum = N'tamamlandı'
WHERE durum = N'devam ediyor'
  AND bitis_tarihi < CAST(GETDATE() AS DATE);

-- Kontrol: güncellenen başvuru, ilan ve firma
SELECT ogrenci_adi, baslik, firma_adi, basvuru_durumu, sonuc_tarihi
FROM vw_basvuru_detay
WHERE ogrenci_no = '261049999';

/* X01 | Başvuruyu silme
   Teknik: DELETE, WHERE + alt sorgu */
DELETE FROM basvurular
WHERE ogrenci_id = (SELECT ogrenci_id FROM ogrenciler WHERE ogrenci_no = '261049999');

/* X02 | İlandan bir yetkinlik şartını kaldırma
   Teknik: DELETE, WHERE + iki alt sorgu */
DELETE FROM ilan_yetkinlikleri
WHERE ilan_id      = (SELECT ilan_id FROM ilanlar WHERE baslik = N'Oyun Geliştirme Stajyeri')
  AND yetkinlik_id = (SELECT yetkinlik_id FROM yetkinlikler WHERE yetkinlik_adi = N'Takım Çalışması');

/* X03 | İlanı silme
   Teknik: DELETE. İlanın kalan yetkinlik satırları ON DELETE CASCADE
           sayesinde otomatik silinir (FK_ilan_yetkinlikleri_ilanlar). */
DELETE FROM ilanlar
WHERE baslik = N'Oyun Geliştirme Stajyeri';

/* X04 | Öğrenciyi silme
   Teknik: DELETE, WHERE */
DELETE FROM ogrenciler
WHERE ogrenci_no = '261049999';

/* X05 | Firmayı silme
   Teknik: DELETE. Firmanın ilanı kalmadığı için FK kuralına takılmaz. */
DELETE FROM firmalar
WHERE vergi_no = '9999999901';

/* X06 | Sektörü silme
   Teknik: DELETE, WHERE */
DELETE FROM sektorler
WHERE sektor_adi = N'Oyun ve Eğlence';

-- Kontrol: örnek kayıtların hepsi silindi mi? (Hepsi 0 olmalı)
SELECT
    (SELECT COUNT(*) FROM sektorler  WHERE sektor_adi = N'Oyun ve Eğlence')         AS sektor,
    (SELECT COUNT(*) FROM firmalar   WHERE vergi_no   = '9999999901')                AS firma,
    (SELECT COUNT(*) FROM ilanlar    WHERE baslik     = N'Oyun Geliştirme Stajyeri') AS ilan,
    (SELECT COUNT(*) FROM ogrenciler WHERE ogrenci_no = '261049999')                 AS ogrenci;
GO
