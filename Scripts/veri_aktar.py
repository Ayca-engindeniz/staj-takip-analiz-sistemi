"""
veri_aktar.py
=============
Data/ klasöründeki CSV dosyalarını okur, temizler ve SQL Server'daki
StajTakipDB veritabanına aktarır.

Çalıştırma (proje klasöründeyken):
    python Scripts/veri_aktar.py

Adımlar:
  1. CSV dosyalarını oku
  2. Temizle: boşlukları kırp, e-postaları küçült, telefonları tek biçime getir,
     isimleri düzelt, tekrarlanan kayıtları ve hatalı değerleri ayıkla
  3. Bağlantı kontrolü: başka tabloda karşılığı olmayan (yetim) kayıtları ayıkla
  4. Veritabanındaki eski verileri sil (script tekrar çalıştırılabilsin diye)
  5. Tabloları doğru sırayla doldur (önce ana tablolar, sonra bağlı tablolar)
  6. Her tablonun kayıt sayısını yazdır, Data/aktarim_raporu.txt dosyasına rapor yaz

Bütün aktarım tek bir "transaction" içinde yapılır: herhangi bir satırda hata
olursa hiçbir değişiklik kaydedilmez, veritabanı eski hâlinde kalır.
"""

import os
import re
from datetime import datetime
from pathlib import Path

import pandas as pd

PROJE_KLASORU = Path(__file__).resolve().parent.parent
DATA_KLASORU = PROJE_KLASORU / "Data"

# Bağlantı bilgileri .env dosyasından okunur (yoksa varsayılanlar kullanılır)
try:
    from dotenv import load_dotenv
    load_dotenv(PROJE_KLASORU / ".env")
except ImportError:
    pass
SUNUCU = os.getenv("DB_SUNUCU", r".\SQLEXPRESS")
VERITABANI = os.getenv("DB_ADI", "StajTakipDB")


# ---------------------------------------------------------------------------
# TABLO TANIMLARI
# Sıra önemli: bir tablo, bağlı olduğu tablolardan SONRA doldurulmalı.
# Sütun türleri: int, decimal, str, date, datetime
# ---------------------------------------------------------------------------
TABLOLAR = {
    "fakulteler": {"identity": True, "sutunlar": {
        "fakulte_id": "int", "fakulte_adi": "str"}},
    "bolumler": {"identity": True, "sutunlar": {
        "bolum_id": "int", "fakulte_id": "int", "bolum_adi": "str",
        "koordinator_id": "int", "zorunlu_staj_gunu": "int"}},
    "akademisyenler": {"identity": True, "sutunlar": {
        "akademisyen_id": "int", "bolum_id": "int", "ad": "str", "soyad": "str",
        "unvan": "str", "eposta": "str"}},
    "ogrenciler": {"identity": True, "sutunlar": {
        "ogrenci_id": "int", "ogrenci_no": "str", "ad": "str", "soyad": "str",
        "eposta": "str", "telefon": "str", "bolum_id": "int", "sinif": "int",
        "gno": "decimal", "giris_yili": "int", "durum": "str", "kayit_tarihi": "datetime"}},
    "sehirler": {"identity": False, "sutunlar": {
        "sehir_id": "int", "sehir_adi": "str", "bolge": "str"}},
    "sektorler": {"identity": True, "sutunlar": {
        "sektor_id": "int", "sektor_adi": "str"}},
    "firmalar": {"identity": True, "sutunlar": {
        "firma_id": "int", "firma_adi": "str", "vergi_no": "str", "sektor_id": "int",
        "sehir_id": "int", "calisan_sayisi": "int", "eposta": "str", "telefon": "str",
        "web_sitesi": "str", "aktif_mi": "int", "kayit_tarihi": "datetime"}},
    "ilanlar": {"identity": True, "sutunlar": {
        "ilan_id": "int", "firma_id": "int", "baslik": "str", "aciklama": "str",
        "staj_turu": "str", "kontenjan": "int", "ucretli_mi": "int", "yayin_tarihi": "date",
        "son_basvuru_tarihi": "date", "baslangic_tarihi": "date", "bitis_tarihi": "date",
        "durum": "str"}},
    "yetkinlikler": {"identity": True, "sutunlar": {
        "yetkinlik_id": "int", "yetkinlik_adi": "str", "kategori": "str"}},
    "ilan_yetkinlikleri": {"identity": False, "sutunlar": {
        "ilan_id": "int", "yetkinlik_id": "int", "min_seviye": "int", "zorunlu_mu": "int"}},
    "ogrenci_yetkinlikleri": {"identity": False, "sutunlar": {
        "ogrenci_id": "int", "yetkinlik_id": "int", "seviye": "int"}},
    "basvurular": {"identity": True, "sutunlar": {
        "basvuru_id": "int", "ogrenci_id": "int", "ilan_id": "int",
        "basvuru_tarihi": "datetime", "durum": "str", "sonuc_tarihi": "datetime",
        "on_yazi": "str"}},
    "stajlar": {"identity": True, "sutunlar": {
        "staj_id": "int", "basvuru_id": "int", "danisman_id": "int",
        "baslangic_tarihi": "date", "bitis_tarihi": "date", "is_gunu": "int", "durum": "str"}},
    "staj_degerlendirmeleri": {"identity": True, "sutunlar": {
        "degerlendirme_id": "int", "staj_id": "int", "firma_puani": "int",
        "akademisyen_puani": "int", "ogrenci_memnuniyeti": "int", "sonuc": "str",
        "aciklama": "str", "degerlendirme_tarihi": "date"}},
}

# Yabancı anahtar kontrolleri: (tablo, sütun, hedef tablo, hedef sütun)
BAGLANTILAR = [
    ("bolumler", "fakulte_id", "fakulteler", "fakulte_id"),
    ("akademisyenler", "bolum_id", "bolumler", "bolum_id"),
    ("ogrenciler", "bolum_id", "bolumler", "bolum_id"),
    ("firmalar", "sektor_id", "sektorler", "sektor_id"),
    ("firmalar", "sehir_id", "sehirler", "sehir_id"),
    ("ilanlar", "firma_id", "firmalar", "firma_id"),
    ("ilan_yetkinlikleri", "ilan_id", "ilanlar", "ilan_id"),
    ("ilan_yetkinlikleri", "yetkinlik_id", "yetkinlikler", "yetkinlik_id"),
    ("ogrenci_yetkinlikleri", "ogrenci_id", "ogrenciler", "ogrenci_id"),
    ("ogrenci_yetkinlikleri", "yetkinlik_id", "yetkinlikler", "yetkinlik_id"),
    ("basvurular", "ogrenci_id", "ogrenciler", "ogrenci_id"),
    ("basvurular", "ilan_id", "ilanlar", "ilan_id"),
    ("stajlar", "basvuru_id", "basvurular", "basvuru_id"),
    ("stajlar", "danisman_id", "akademisyenler", "akademisyen_id"),
    ("staj_degerlendirmeleri", "staj_id", "stajlar", "staj_id"),
]

rapor = []   # Temizleme sırasında yapılan her işlem buraya not edilir


def not_al(mesaj):
    print("  - " + mesaj)
    rapor.append(mesaj)


# ---------------------------------------------------------------------------
# 1) OKUMA
# ---------------------------------------------------------------------------
def csv_oku(tablo):
    """CSV'yi metin olarak okur (öğrenci no gibi baştaki sıfırlar kaybolmasın diye)."""
    df = pd.read_csv(DATA_KLASORU / f"{tablo}.csv", dtype=str,
                     keep_default_na=False, encoding="utf-8-sig")
    # Bütün metinlerde baştaki/sondaki boşlukları sil, birden fazla boşluğu teke indir
    for sutun in df.columns:
        df[sutun] = df[sutun].str.strip().str.replace(r"\s+", " ", regex=True)
    return df.replace({"": None})


# ---------------------------------------------------------------------------
# 2) TEMİZLEME YARDIMCILARI
# ---------------------------------------------------------------------------
def tr_buyuk_harfle_baslat(metin):
    """'ayşe nur' -> 'Ayşe Nur'. Türkçe i/İ ve ı/I harflerini doğru çevirir."""
    if metin is None:
        return None

    def kelime(k):
        if not k:
            return k
        ilk = {"i": "İ", "ı": "I"}.get(k[0], k[0].upper())
        geri = k[1:].replace("I", "ı").replace("İ", "i").lower()
        return ilk + geri

    return " ".join(kelime(k) for k in metin.split(" "))


def telefon_duzelt(telefon):
    """'0532 123 45 67', '+90 532 1234567', '5321234567' -> '05321234567'."""
    if telefon is None:
        return None
    rakamlar = re.sub(r"\D", "", telefon)
    if rakamlar.startswith("90") and len(rakamlar) == 12:
        rakamlar = "0" + rakamlar[2:]
    elif len(rakamlar) == 10 and not rakamlar.startswith("0"):
        rakamlar = "0" + rakamlar
    return rakamlar if len(rakamlar) == 11 and rakamlar.startswith("0") else None


# ---------------------------------------------------------------------------
# 3) TABLOLARA ÖZEL TEMİZLEME
# ---------------------------------------------------------------------------
def ogrencileri_temizle(df):
    eski_ad = df["ad"].copy()
    df["ad"] = df["ad"].map(tr_buyuk_harfle_baslat)
    df["soyad"] = df["soyad"].map(tr_buyuk_harfle_baslat)
    not_al(f"ogrenciler: {(eski_ad != df['ad']).sum()} öğrencinin adı büyük harfle başlayacak şekilde düzeltildi")

    df["eposta"] = df["eposta"].str.lower()

    eski_tel = df["telefon"].copy()
    df["telefon"] = df["telefon"].map(telefon_duzelt)
    degisen = ((eski_tel != df["telefon"]) & eski_tel.notna()).sum()
    not_al(f"ogrenciler: {degisen} telefon numarası 05XXXXXXXXX biçimine getirildi")

    tekrar = df.duplicated(subset=["ogrenci_no"], keep="first")
    if tekrar.any():
        not_al(f"ogrenciler: {tekrar.sum()} tekrarlanan öğrenci numarası silindi")
        df = df[~tekrar]
    return df


def firmalari_temizle(df):
    # a) Tekrarlanan firmalar: aynı vergi numarası = aynı firma. İlk kayıt tutulur.
    tekrar = df.duplicated(subset=["vergi_no"], keep="first")
    if tekrar.any():
        silinen = ", ".join(df.loc[tekrar, "firma_id"])
        not_al(f"firmalar: {tekrar.sum()} tekrarlanan firma kaydı silindi (aynı vergi no; firma_id: {silinen})")
        df = df[~tekrar].copy()

    # b) E-postalar küçük harfe
    eski = df["eposta"].copy()
    df["eposta"] = df["eposta"].str.lower()
    not_al(f"firmalar: {(eski != df['eposta']).sum()} e-posta adresi küçük harfe çevrildi")

    # c) Çalışan sayısı: negatifse işaret hatası kabul edilip mutlak değer alınır,
    #    boşsa aynı sektördeki firmaların ortanca (medyan) değeri yazılır
    sayi = pd.to_numeric(df["calisan_sayisi"], errors="coerce")
    negatif = sayi < 0
    if negatif.any():
        not_al(f"firmalar: {negatif.sum()} negatif çalışan sayısı pozitife çevrildi")
        sayi = sayi.abs()
    bos = sayi.isna() | (sayi == 0)
    if bos.any():
        sektor_medyan = sayi.groupby(df["sektor_id"]).transform("median")
        sayi = sayi.where(~bos, sektor_medyan.round())
        not_al(f"firmalar: {bos.sum()} boş çalışan sayısı sektör ortancasıyla dolduruldu")
    df["calisan_sayisi"] = sayi.astype(int).astype(str)
    return df


def basvurulari_temizle(df):
    # Aynı öğrencinin aynı ilana ikinci başvurusu silinir (veritabanında UNIQUE kuralı var)
    tekrar = df.duplicated(subset=["ogrenci_id", "ilan_id"], keep="first")
    if tekrar.any():
        not_al(f"basvurular: {tekrar.sum()} tekrarlanan başvuru silindi (aynı öğrenci + aynı ilan)")
        df = df[~tekrar]
    return df


def yetim_kayitlari_ayikla(veriler):
    """Bağlı olduğu kaydı olmayan satırları siler (örn. silinmiş firmaya ait ilan)."""
    for tablo, sutun, hedef, hedef_sutun in BAGLANTILAR:
        df = veriler[tablo]
        gecerli = set(veriler[hedef][hedef_sutun])
        yetim = df[sutun].notna() & ~df[sutun].isin(gecerli)
        if yetim.any():
            not_al(f"{tablo}: {yetim.sum()} kaydın {sutun} değeri {hedef} tablosunda yok, kayıtlar ayıklandı")
            veriler[tablo] = df[~yetim]


# ---------------------------------------------------------------------------
# 4) TÜR DÖNÜŞÜMÜ
# ---------------------------------------------------------------------------
def deger_cevir(deger, tur):
    if deger is None or pd.isna(deger):
        return None
    if tur == "int":
        return int(float(deger))
    if tur == "decimal":
        return float(deger)
    if tur == "date":
        return datetime.strptime(deger[:10], "%Y-%m-%d").date()
    if tur == "datetime":
        return datetime.strptime(deger[:19], "%Y-%m-%d %H:%M:%S")
    return str(deger)


def satirlara_cevir(tablo, df):
    sutunlar = TABLOLAR[tablo]["sutunlar"]
    return [tuple(deger_cevir(satir[s], t) for s, t in sutunlar.items())
            for _, satir in df.iterrows()]


def veriyi_hazirla():
    """CSV'leri okur ve temizler. Veritabanına dokunmaz (test edilebilsin diye ayrı)."""
    print("1) CSV dosyaları okunuyor ve temizleniyor...")
    veriler = {tablo: csv_oku(tablo) for tablo in TABLOLAR}
    veriler["ogrenciler"] = ogrencileri_temizle(veriler["ogrenciler"])
    veriler["firmalar"] = firmalari_temizle(veriler["firmalar"])
    veriler["basvurular"] = basvurulari_temizle(veriler["basvurular"])
    for tablo in ("akademisyenler",):
        veriler[tablo]["eposta"] = veriler[tablo]["eposta"].str.lower()
    yetim_kayitlari_ayikla(veriler)
    return veriler


# ---------------------------------------------------------------------------
# 5) VERİTABANI İŞLEMLERİ
# ---------------------------------------------------------------------------
def baglan():
    import pyodbc
    # Bilgisayarda kurulu en yeni SQL Server sürücüsünü seç
    tercih = ["ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "SQL Server"]
    kurulu = pyodbc.drivers()
    surucu = next((s for s in tercih if s in kurulu), None)
    if surucu is None:
        raise SystemExit("HATA: SQL Server ODBC sürücüsü bulunamadı. 'ODBC Driver 18 for SQL Server' kurun.")
    baglanti_metni = (f"DRIVER={{{surucu}}};SERVER={SUNUCU};DATABASE={VERITABANI};"
                      "Trusted_Connection=yes;")
    if surucu != "SQL Server":
        baglanti_metni += "TrustServerCertificate=yes;"
    print(f"2) Veritabanına bağlanılıyor: {SUNUCU} / {VERITABANI}  (sürücü: {surucu})")
    return pyodbc.connect(baglanti_metni, autocommit=False)


def eski_verileri_sil(imlec):
    print("3) Eski veriler siliniyor...")
    imlec.execute("UPDATE bolumler SET koordinator_id = NULL;")
    for tablo in reversed(list(TABLOLAR)):
        imlec.execute(f"DELETE FROM {tablo};")


def tablo_doldur(imlec, tablo, satirlar):
    sutunlar = list(TABLOLAR[tablo]["sutunlar"])
    if tablo == "bolumler":
        # Koordinatörler akademisyenler eklendikten sonra ayrıca güncellenir
        koordinator_sira = sutunlar.index("koordinator_id")
        satirlar = [s[:koordinator_sira] + (None,) + s[koordinator_sira + 1:] for s in satirlar]
    sql = (f"INSERT INTO {tablo} ({', '.join(sutunlar)}) "
           f"VALUES ({', '.join('?' for _ in sutunlar)})")
    identity = TABLOLAR[tablo]["identity"]
    if identity:
        # CSV'deki numaraları korumak için otomatik numaralandırmayı geçici olarak kapat
        imlec.execute(f"SET IDENTITY_INSERT {tablo} ON;")
    if satirlar:
        imlec.executemany(sql, satirlar)
    if identity:
        imlec.execute(f"SET IDENTITY_INSERT {tablo} OFF;")
    print(f"     {tablo:<26} {len(satirlar):>6} satır eklendi")


def main():
    baslangic = datetime.now()
    veriler = veriyi_hazirla()

    baglanti = baglan()
    imlec = baglanti.cursor()
    try:
        eski_verileri_sil(imlec)
        print("4) Tablolar dolduruluyor...")
        for tablo in TABLOLAR:
            tablo_doldur(imlec, tablo, satirlara_cevir(tablo, veriler[tablo]))

        koordinatorler = [(deger_cevir(r["koordinator_id"], "int"), deger_cevir(r["bolum_id"], "int"))
                          for _, r in veriler["bolumler"].iterrows() if r["koordinator_id"]]
        imlec.executemany("UPDATE bolumler SET koordinator_id = ? WHERE bolum_id = ?;", koordinatorler)
        print(f"     bolumler                   {len(koordinatorler):>6} koordinatör atandı")

        baglanti.commit()
    except Exception as hata:
        baglanti.rollback()
        print("\nHATA! Hiçbir değişiklik kaydedilmedi (rollback yapıldı).")
        print(f"Ayrıntı: {hata}")
        raise SystemExit(1)

    print("5) Kontrol: veritabanındaki kayıt sayıları")
    toplam = 0
    sayilar = []
    for tablo in TABLOLAR:
        sayi = imlec.execute(f"SELECT COUNT(*) FROM {tablo};").fetchone()[0]
        toplam += sayi
        sayilar.append(f"{tablo:<26} {sayi:>6}")
        print(f"     {tablo:<26} {sayi:>6}")
    print(f"     {'TOPLAM':<26} {toplam:>6}")
    baglanti.close()

    # Rapor dosyası: ne zaman, hangi kaynaktan, hangi temizlikler yapıldı
    rapor_yolu = DATA_KLASORU / "aktarim_raporu.txt"
    with open(rapor_yolu, "w", encoding="utf-8") as f:
        f.write("VERİ AKTARIM RAPORU\n")
        f.write(f"Aktarım tarihi : {baslangic:%d.%m.%Y %H:%M:%S}\n")
        f.write(f"Kaynak         : {DATA_KLASORU.name}/*.csv (Scripts/veri_uret.py ile üretildi)\n")
        f.write(f"Hedef          : {SUNUCU} / {VERITABANI}\n\n")
        f.write("Temizleme işlemleri:\n")
        f.writelines(f"  - {r}\n" for r in rapor)
        f.write("\nAktarılan kayıt sayıları:\n")
        f.writelines(f"  {s}\n" for s in sayilar)
        f.write(f"  {'TOPLAM':<26} {toplam:>6}\n")
    print(f"\nTamamlandı. Rapor: {rapor_yolu.relative_to(PROJE_KLASORU)}")


if __name__ == "__main__":
    main()
