"""
tumkodlar_olustur.py
====================
Hocanın istediği Database/TumKodlar.sql dosyasını oluşturur. Dosya üç parçanın
birleşimidir:

  BÖLÜM A - Veritabanı ve tablolar   (Database/01_Veritabani_ve_Tablolar.sql)
  BÖLÜM B - Temel veriler (INSERT)    (Data/*.csv dosyalarından üretilir:
                                       fakülte, bölüm, şehir, sektör, yetkinlik)
  BÖLÜM C - Sorgular                  (Database/02_Sorgular.sql: View'lar, SELECT'ler,
                                       analizler, INSERT/UPDATE/DELETE)

01 veya 02 dosyasında bir değişiklik yaptığınızda bu scripti yeniden çalıştırın:
    python Scripts/tumkodlar_olustur.py
"""

import csv
from datetime import date
from pathlib import Path

PROJE = Path(__file__).resolve().parent.parent
DATABASE = PROJE / "Database"
DATA = PROJE / "Data"

# Bölüm B'ye INSERT olarak eklenecek temel tablolar: (tablo, sütunlar, IDENTITY mi?)
TEMEL_TABLOLAR = [
    ("fakulteler", ["fakulte_id", "fakulte_adi"], True),
    ("bolumler", ["bolum_id", "fakulte_id", "bolum_adi", "zorunlu_staj_gunu"], True),
    ("sehirler", ["sehir_id", "sehir_adi", "bolge"], False),
    ("sektorler", ["sektor_id", "sektor_adi"], True),
    ("yetkinlikler", ["yetkinlik_id", "yetkinlik_adi", "kategori"], True),
]


def sql_degeri(deger):
    """CSV'deki değeri SQL'e uygun yazar: sayılar olduğu gibi, metinler N'...' içinde."""
    if deger == "":
        return "NULL"
    if deger.lstrip("-").isdigit():
        return deger
    return "N'" + deger.replace("'", "''") + "'"


def insert_bolumu():
    satirlar = [
        "/* #####################################################################",
        "   BÖLÜM B - TEMEL VERİLER (INSERT)",
        "   Sabit/tanım tabloları: fakülteler, bölümler, şehirler (81 il, gerçek veri),",
        "   sektörler ve yetkinlikler. Öğrenci, firma, ilan, başvuru ve staj kayıtları",
        "   (yaklaşık 9.400 kayıt) Scripts/veri_aktar.py ile CSV dosyalarından aktarılır",
        "   ya da veritabanı yedeği (Database/StajTakipDB.bak) geri yüklenerek gelir.",
        "   ##################################################################### */",
        "USE StajTakipDB;",
        "GO",
        "",
    ]
    for tablo, sutunlar, identity in TEMEL_TABLOLAR:
        with open(DATA / f"{tablo}.csv", encoding="utf-8-sig", newline="") as f:
            kayitlar = list(csv.DictReader(f))
        satirlar.append(f"-- {tablo} ({len(kayitlar)} kayıt)")
        if identity:
            satirlar.append(f"SET IDENTITY_INSERT {tablo} ON;")
        satirlar.append(f"INSERT INTO {tablo} ({', '.join(sutunlar)}) VALUES")
        degerler = ["    (" + ", ".join(sql_degeri(k[s].strip()) for s in sutunlar) + ")" for k in kayitlar]
        satirlar.append(",\n".join(degerler) + ";")
        if identity:
            satirlar.append(f"SET IDENTITY_INSERT {tablo} OFF;")
        satirlar += ["GO", ""]
    return "\n".join(satirlar)


def main():
    tablolar = (DATABASE / "01_Veritabani_ve_Tablolar.sql").read_text(encoding="utf-8")
    sorgular = (DATABASE / "02_Sorgular.sql").read_text(encoding="utf-8")

    ust_bilgi = f"""/* =====================================================================
   STAJ TAKİP VE ANALİZ SİSTEMİ - TÜM SQL KODLARI
   Dosya     : TumKodlar.sql
   Oluşturma : {date.today():%d.%m.%Y} (Scripts/tumkodlar_olustur.py ile)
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
"""
    icerik = ust_bilgi + tablolar.strip() + "\n\n\n" + insert_bolumu() + "\n\n" + \
        "/* #####################################################################\n" \
        "   BÖLÜM C - SORGULAR\n" \
        "   ##################################################################### */\n" + sorgular.strip() + "\n"
    hedef = DATABASE / "TumKodlar.sql"
    hedef.write_text(icerik, encoding="utf-8-sig")   # BOM: SSMS Türkçe karakterleri doğru okusun
    print(f"Oluşturuldu: {hedef.relative_to(PROJE)}  ({len(icerik.splitlines())} satır)")


if __name__ == "__main__":
    main()
