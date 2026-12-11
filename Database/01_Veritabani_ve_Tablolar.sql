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
