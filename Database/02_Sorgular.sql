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
