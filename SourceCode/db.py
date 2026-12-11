"""
db.py
=====
Veritabanı ile ilgili bütün işler bu dosyada. Sayfalar SQL Server'a doğrudan
bağlanmaz; buradaki fonksiyonları çağırır.

  sorgula(sql, parametreler)   -> SELECT sonucu: her satır bir sözlük (dict)
  tek_deger(sql, parametreler) -> tek bir değer (örn. COUNT(*) sonucu)
  calistir(sql, parametreler)  -> INSERT / UPDATE / DELETE; etkilenen satır sayısı
  hata_mesaji(hata)            -> SQL Server hatasını Türkçe ve anlaşılır mesaja çevirir

GÜVENLİK: Kullanıcıdan gelen değerler SQL metnine asla doğrudan yazılmaz.
Metinde "?" yer tutucusu kullanılır, değerler ayrıca gönderilir (parametreli
sorgu). Böylece SQL Injection saldırısı engellenir.
    YANLIŞ: f"SELECT * FROM ogrenciler WHERE ad = '{ad}'"
    DOĞRU : sorgula("SELECT * FROM ogrenciler WHERE ad = ?", (ad,))
"""

import os
from pathlib import Path

import pyodbc
from dotenv import load_dotenv

PROJE_KLASORU = Path(__file__).resolve().parent.parent
load_dotenv(PROJE_KLASORU / ".env")

SUNUCU = os.getenv("DB_SUNUCU", r".\SQLEXPRESS")
VERITABANI = os.getenv("DB_ADI", "StajTakipDB")


def _baglanti_metni():
    tercih = ["ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "SQL Server"]
    surucu = next((s for s in tercih if s in pyodbc.drivers()), "SQL Server")
    metin = f"DRIVER={{{surucu}}};SERVER={SUNUCU};DATABASE={VERITABANI};Trusted_Connection=yes;"
    if surucu != "SQL Server":
        metin += "TrustServerCertificate=yes;"
    return metin


def baglanti_al():
    return pyodbc.connect(_baglanti_metni())


def sorgula(sql, parametreler=()):
    """SELECT sorgusunu çalıştırır, sonucu sözlük listesi olarak döndürür."""
    baglanti = baglanti_al()
    try:
        imlec = baglanti.cursor()
        imlec.execute(sql, parametreler)
        sutunlar = [s[0] for s in imlec.description]
        return [dict(zip(sutunlar, satir)) for satir in imlec.fetchall()]
    finally:
        baglanti.close()


def tek_deger(sql, parametreler=()):
    """Tek hücrelik sonuç döndüren sorgular için (örn. SELECT COUNT(*) ...)."""
    sonuc = sorgula(sql, parametreler)
    return next(iter(sonuc[0].values())) if sonuc else None


def calistir(sql, parametreler=()):
    """INSERT, UPDATE veya DELETE çalıştırır ve kaydeder (commit).
    Hata olursa hiçbir değişiklik kaydedilmez (rollback) ve hata yukarı iletilir."""
    baglanti = baglanti_al()
    try:
        imlec = baglanti.cursor()
        imlec.execute(sql, parametreler)
        etkilenen = imlec.rowcount
        baglanti.commit()
        return etkilenen
    except Exception:
        baglanti.rollback()
        raise
    finally:
        baglanti.close()


def islem(komutlar):
    """Birden fazla INSERT/UPDATE/DELETE komutunu TEK BİR TRANSACTION içinde çalıştırır.
    komutlar: [(sql, parametreler), (sql, parametreler), ...]
    Ya hepsi birden kaydedilir ya da biri hata verirse hiçbiri kaydedilmez.
    Örnek: başvuruyu kabul etmek + staj kaydı oluşturmak birlikte olmalı;
    biri olup diğeri olmazsa veri tutarsız kalır."""
    baglanti = baglanti_al()
    try:
        imlec = baglanti.cursor()
        for sql, parametreler in komutlar:
            imlec.execute(sql, parametreler)
        baglanti.commit()
    except Exception:
        baglanti.rollback()
        raise
    finally:
        baglanti.close()


# ---------------------------------------------------------------------------
# İŞ KURALLARI: Veritabanındaki kısıtların kullanıcıya gösterilecek mesajları.
# Kısıt isimleri 01_Veritabani_ve_Tablolar.sql dosyasındakilerle aynıdır.
# ---------------------------------------------------------------------------
HATA_MESAJLARI = {
    # Tekrarlanan kayıtlar (UNIQUE)
    "UQ_ogrenciler_no": "Bu öğrenci numarası zaten kayıtlı.",
    "UQ_ogrenciler_eposta": "Bu e-posta adresi başka bir öğrenciye ait.",
    "UQ_firmalar_vergi_no": "Bu vergi numarasıyla kayıtlı bir firma zaten var.",
    "UQ_akademisyenler_eposta": "Bu e-posta adresi başka bir akademisyene ait.",
    "UQ_basvurular_ogrenci_ilan": "Bu öğrenci bu ilana zaten başvurmuş.",
    "UQ_stajlar_basvuru": "Bu başvuru için zaten bir staj kaydı var.",
    "UQ_staj_degerlendirmeleri_staj": "Bu staj zaten değerlendirilmiş.",
    "UQ_sektorler_ad": "Bu sektör zaten kayıtlı.",
    "UQ_yetkinlikler_ad": "Bu yetkinlik zaten kayıtlı.",
    "PK_ilan_yetkinlikleri": "Bu yetkinlik ilana zaten eklenmiş.",
    "PK_ogrenci_yetkinlikleri": "Bu yetkinlik öğrenciye zaten eklenmiş.",
    # Değer kontrolleri (CHECK)
    "CK_ogrenciler_no": "Öğrenci numarası sadece rakamlardan oluşmalı.",
    "CK_ogrenciler_eposta": "Geçerli bir e-posta adresi girin.",
    "CK_ogrenciler_sinif": "Sınıf 1 ile 4 arasında olmalı.",
    "CK_ogrenciler_gno": "GNO 0.00 ile 4.00 arasında olmalı.",
    "CK_ogrenciler_giris": "Giriş yılı 2000 ile bu yıl arasında olmalı.",
    "CK_ogrenciler_durum": "Öğrenci durumu aktif, mezun veya pasif olmalı.",
    "CK_firmalar_vergi_no": "Vergi numarası tam 10 rakamdan oluşmalı.",
    "CK_firmalar_calisan": "Çalışan sayısı 0'dan büyük olmalı.",
    "CK_firmalar_eposta": "Geçerli bir e-posta adresi girin.",
    "CK_ilanlar_kontenjan": "Kontenjan 0'dan büyük olmalı.",
    "CK_ilanlar_son_basvuru": "Son başvuru tarihi, yayın tarihinden önce olamaz.",
    "CK_ilanlar_baslangic": "Staj başlangıcı, son başvuru tarihinden sonra olmalı.",
    "CK_ilanlar_bitis": "Staj bitiş tarihi, başlangıç tarihinden sonra olmalı.",
    "CK_ilanlar_staj_turu": "Staj türü geçersiz.",
    "CK_ilanlar_durum": "İlan durumu açık veya kapalı olmalı.",
    "CK_basvurular_sonuc_tarihi": "Sonuç tarihi, başvuru tarihinden önce olamaz.",
    "CK_stajlar_tarih": "Staj bitiş tarihi, başlangıç tarihinden sonra olmalı.",
    "CK_stajlar_is_gunu": "Staj en az 20 iş günü olmalı.",
    "CK_staj_degerlendirmeleri_firma": "Firma puanı 0 ile 100 arasında olmalı.",
    "CK_staj_degerlendirmeleri_akademisyen": "Danışman puanı 0 ile 100 arasında olmalı.",
    "CK_staj_degerlendirmeleri_memnuniyet": "Memnuniyet puanı 1 ile 5 arasında olmalı.",
    "CK_ilan_yetkinlikleri_seviye": "Yetkinlik seviyesi 1 ile 5 arasında olmalı.",
    "CK_ogrenci_yetkinlikleri_seviye": "Yetkinlik seviyesi 1 ile 5 arasında olmalı.",
    # İlişkili kayıtlar (FOREIGN KEY)
    "FK_basvurular_ogrenciler": "Bu öğrencinin başvuruları var; önce başvuruları silinmeli.",
    "FK_basvurular_ilanlar": "Bu ilana yapılmış başvurular var; ilan silinemez.",
    "FK_ilanlar_firmalar": "Bu firmanın ilanları var; önce ilanları silinmeli.",
    "FK_stajlar_basvurular": "Bu başvurudan doğmuş bir staj var; başvuru silinemez.",
    "FK_staj_degerlendirmeleri_stajlar": "Bu stajın değerlendirmesi var; staj silinemez.",
    "FK_stajlar_akademisyenler": "Bu akademisyen danışmanlık yapıyor; silinemez.",
    "FK_firmalar_sektorler": "Bu sektörde kayıtlı firmalar var; sektör silinemez.",
    "FK_ogrenciler_bolumler": "Seçilen bölüm bulunamadı.",
}


def hata_mesaji(hata):
    """SQL Server hata metninde geçen kısıt adına göre anlaşılır mesaj döndürür."""
    metin = str(hata)
    for kisit, mesaj in HATA_MESAJLARI.items():
        if kisit in metin:
            return mesaj
    if "NULL" in metin and "insert" in metin.lower():
        return "Zorunlu alanlardan biri boş bırakılmış."
    return "Beklenmeyen bir veritabanı hatası oluştu: " + metin[:200]
