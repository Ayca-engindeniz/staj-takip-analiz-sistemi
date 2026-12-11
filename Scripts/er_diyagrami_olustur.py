"""
er_diyagrami_olustur.py
=======================
Docs/ER_Diagram.pdf (ve .png) dosyasını Graphviz ile çizer.
Tablolar, sütunlar, veri tipleri, PK/FK/UQ işaretleri ve ilişkilerin
kardinaliteleri (Crow's Foot gösterimi) diyagramda yer alır.

Gereksinim: Graphviz (https://graphviz.org/download/) kurulu olmalı ve
"dot" komutu çalışmalı.
    python Scripts/er_diyagrami_olustur.py
"""

import subprocess
from pathlib import Path

PROJE = Path(__file__).resolve().parent.parent
HEDEF = PROJE / "Docs"

# Tablo -> [(sütun, tip, işaretler)]   işaretler: PK, FK, UQ, NN (NOT NULL)
TABLOLAR = {
    "fakulteler": [("fakulte_id", "INT IDENTITY", "PK"), ("fakulte_adi", "NVARCHAR(100)", "UQ NN")],
    "bolumler": [("bolum_id", "INT IDENTITY", "PK"), ("fakulte_id", "INT", "FK NN"),
                 ("bolum_adi", "NVARCHAR(100)", "NN"), ("koordinator_id", "INT", "FK UQ"),
                 ("zorunlu_staj_gunu", "SMALLINT", "NN")],
    "akademisyenler": [("akademisyen_id", "INT IDENTITY", "PK"), ("bolum_id", "INT", "FK NN"),
                       ("ad", "NVARCHAR(50)", "NN"), ("soyad", "NVARCHAR(50)", "NN"),
                       ("unvan", "NVARCHAR(20)", "NN"), ("eposta", "NVARCHAR(100)", "UQ NN")],
    "ogrenciler": [("ogrenci_id", "INT IDENTITY", "PK"), ("ogrenci_no", "CHAR(9)", "UQ NN"),
                   ("ad", "NVARCHAR(50)", "NN"), ("soyad", "NVARCHAR(50)", "NN"),
                   ("eposta", "NVARCHAR(100)", "UQ NN"), ("telefon", "VARCHAR(15)", ""),
                   ("bolum_id", "INT", "FK NN"), ("sinif", "TINYINT", "NN"), ("gno", "DECIMAL(3,2)", ""),
                   ("giris_yili", "SMALLINT", "NN"), ("durum", "NVARCHAR(10)", "NN"),
                   ("kayit_tarihi", "DATETIME2", "NN")],
    "sehirler": [("sehir_id", "TINYINT", "PK"), ("sehir_adi", "NVARCHAR(30)", "UQ NN"),
                 ("bolge", "NVARCHAR(25)", "NN")],
    "sektorler": [("sektor_id", "INT IDENTITY", "PK"), ("sektor_adi", "NVARCHAR(60)", "UQ NN")],
    "firmalar": [("firma_id", "INT IDENTITY", "PK"), ("firma_adi", "NVARCHAR(150)", "NN"),
                 ("vergi_no", "CHAR(10)", "UQ NN"), ("sektor_id", "INT", "FK NN"),
                 ("sehir_id", "TINYINT", "FK NN"), ("calisan_sayisi", "INT", "NN"),
                 ("eposta", "NVARCHAR(100)", "NN"), ("telefon", "VARCHAR(15)", ""),
                 ("web_sitesi", "NVARCHAR(150)", ""), ("aktif_mi", "BIT", "NN"),
                 ("kayit_tarihi", "DATETIME2", "NN")],
    "ilanlar": [("ilan_id", "INT IDENTITY", "PK"), ("firma_id", "INT", "FK NN"),
                ("baslik", "NVARCHAR(150)", "NN"), ("aciklama", "NVARCHAR(1000)", ""),
                ("staj_turu", "NVARCHAR(15)", "NN"), ("kontenjan", "SMALLINT", "NN"),
                ("ucretli_mi", "BIT", "NN"), ("yayin_tarihi", "DATE", "NN"),
                ("son_basvuru_tarihi", "DATE", "NN"), ("baslangic_tarihi", "DATE", "NN"),
                ("bitis_tarihi", "DATE", "NN"), ("durum", "NVARCHAR(10)", "NN")],
    "yetkinlikler": [("yetkinlik_id", "INT IDENTITY", "PK"), ("yetkinlik_adi", "NVARCHAR(60)", "UQ NN"),
                     ("kategori", "NVARCHAR(15)", "NN")],
    "ilan_yetkinlikleri": [("ilan_id", "INT", "PK FK"), ("yetkinlik_id", "INT", "PK FK"),
                           ("min_seviye", "TINYINT", "NN"), ("zorunlu_mu", "BIT", "NN")],
    "ogrenci_yetkinlikleri": [("ogrenci_id", "INT", "PK FK"), ("yetkinlik_id", "INT", "PK FK"),
                              ("seviye", "TINYINT", "NN")],
    "basvurular": [("basvuru_id", "INT IDENTITY", "PK"), ("ogrenci_id", "INT", "FK NN"),
                   ("ilan_id", "INT", "FK NN"), ("basvuru_tarihi", "DATETIME2", "NN"),
                   ("durum", "NVARCHAR(15)", "NN"), ("sonuc_tarihi", "DATETIME2", ""),
                   ("on_yazi", "NVARCHAR(1000)", "")],
    "stajlar": [("staj_id", "INT IDENTITY", "PK"), ("basvuru_id", "INT", "FK UQ NN"),
                ("danisman_id", "INT", "FK NN"), ("baslangic_tarihi", "DATE", "NN"),
                ("bitis_tarihi", "DATE", "NN"), ("is_gunu", "SMALLINT", "NN"),
                ("durum", "NVARCHAR(15)", "NN")],
    "staj_degerlendirmeleri": [("degerlendirme_id", "INT IDENTITY", "PK"), ("staj_id", "INT", "FK UQ NN"),
                               ("firma_puani", "TINYINT", "NN"), ("akademisyen_puani", "TINYINT", ""),
                               ("ogrenci_memnuniyeti", "TINYINT", ""), ("sonuc", "NVARCHAR(10)", ""),
                               ("aciklama", "NVARCHAR(500)", ""), ("degerlendirme_tarihi", "DATE", "NN")],
}
ARA_TABLOLAR = {"ilan_yetkinlikleri", "ogrenci_yetkinlikleri", "basvurular"}   # çoka çok

# (ana tablo, bağlı tablo, bağlı taraftaki sütun, tür)  tür: 1N = bire çok, 11 = bire bir
ILISKILER = [
    ("fakulteler", "bolumler", "fakulte_id", "1N"),
    ("bolumler", "akademisyenler", "bolum_id", "1N"),
    ("bolumler", "ogrenciler", "bolum_id", "1N"),
    ("akademisyenler", "bolumler", "koordinator_id", "11"),
    ("sektorler", "firmalar", "sektor_id", "1N"),
    ("sehirler", "firmalar", "sehir_id", "1N"),
    ("firmalar", "ilanlar", "firma_id", "1N"),
    ("ilanlar", "ilan_yetkinlikleri", "ilan_id", "1N"),
    ("yetkinlikler", "ilan_yetkinlikleri", "yetkinlik_id", "1N"),
    ("ogrenciler", "ogrenci_yetkinlikleri", "ogrenci_id", "1N"),
    ("yetkinlikler", "ogrenci_yetkinlikleri", "yetkinlik_id", "1N"),
    ("ogrenciler", "basvurular", "ogrenci_id", "1N"),
    ("ilanlar", "basvurular", "ilan_id", "1N"),
    ("basvurular", "stajlar", "basvuru_id", "11"),
    ("akademisyenler", "stajlar", "danisman_id", "1N"),
    ("stajlar", "staj_degerlendirmeleri", "staj_id", "11"),
]

MAVI, MAVI_ACIK = "#1757ac", "#e8f1fc"
TURUNCU, TURUNCU_ACIK = "#b4521a", "#fdeee5"
MOR = "#6a4ce2"
GRI = "#555555"


def tablo_etiketi(ad, sutunlar):
    ara = ad in ARA_TABLOLAR
    baslik_renk, zemin = (TURUNCU, TURUNCU_ACIK) if ara else (MAVI, MAVI_ACIK)
    satirlar = [f'<TR><TD COLSPAN="3" BGCOLOR="{baslik_renk}" ALIGN="CENTER">'
                f'<FONT COLOR="white"><B>{ad}</B></FONT></TD></TR>']
    for sutun, tip, isaret in sutunlar:
        etiketler = [i for i in isaret.split() if i in ("PK", "FK", "UQ")]
        ad_yazi = f"<B>{sutun}</B>" if "PK" in etiketler else sutun
        if "NN" not in isaret and "PK" not in etiketler:
            ad_yazi += ' <FONT COLOR="#888888">(null)</FONT>'
        satirlar.append(
            f'<TR><TD ALIGN="LEFT" PORT="{sutun}" BGCOLOR="{zemin if "PK" in etiketler else "white"}">'
            + (f'<FONT POINT-SIZE="9" COLOR="{baslik_renk}"><B>{" ".join(etiketler)}</B></FONT>' if etiketler else " ")
            + '</TD>'
            f'<TD ALIGN="LEFT">{ad_yazi}</TD>'
            f'<TD ALIGN="LEFT"><FONT COLOR="{GRI}" POINT-SIZE="9">{tip}</FONT></TD></TR>')
    return ('<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="4" COLOR="#9aa5b1">'
            + "".join(satirlar) + "</TABLE>>")


def dot_metni():
    s = ['digraph ER {',
         '  graph [rankdir=LR, splines=spline, nodesep=0.45, ranksep=1.3, pad=0.4, fontname="Helvetica",',
         '         label=<<B>Staj Takip ve Analiz Sistemi - ER Diyagramı</B><BR/>'
         '<FONT POINT-SIZE="10">14 tablo · Crow\'s Foot gösterimi · '
         'mavi: varlık tabloları, turuncu: çoka çok ara tablolar, mor çizgi: bire bir ilişki</FONT>>,',
         '         labelloc=t, fontsize=18];',
         '  node [shape=plain, fontname="Helvetica", fontsize=10];',
         '  edge [fontname="Helvetica", fontsize=9, color="#5f6b7a", penwidth=1.2, dir=both];']
    for ad, sutunlar in TABLOLAR.items():
        s.append(f"  {ad} [label={tablo_etiketi(ad, sutunlar)}];")
    for ana, bagli, sutun, tur in ILISKILER:
        if tur == "1N":
            # ana tarafta "bir ve yalnız bir" (||), bağlı tarafta "sıfır veya çok" (o<)
            s.append(f'  {ana} -> {bagli}:{sutun} [arrowtail=teetee, arrowhead=crowodot];')
        else:
            # bire bir: ana tarafta "bir", bağlı tarafta "sıfır veya bir"
            s.append(f'  {ana} -> {bagli}:{sutun} [arrowtail=teetee, arrowhead=teeodot, '
                     f'color="{MOR}", penwidth=1.6];')

    # Açıklama kutusu
    s.append(f'''  aciklama [label=<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="4" COLOR="#9aa5b1">
      <TR><TD COLSPAN="2" BGCOLOR="#f0f0f0"><B>Açıklama</B></TD></TR>
      <TR><TD ALIGN="LEFT"><B>PK</B></TD><TD ALIGN="LEFT">Birincil anahtar</TD></TR>
      <TR><TD ALIGN="LEFT"><B>FK</B></TD><TD ALIGN="LEFT">Yabancı anahtar</TD></TR>
      <TR><TD ALIGN="LEFT"><B>UQ</B></TD><TD ALIGN="LEFT">Benzersiz (UNIQUE)</TD></TR>
      <TR><TD ALIGN="LEFT">(null)</TD><TD ALIGN="LEFT">Boş bırakılabilir; diğerleri NOT NULL</TD></TR>
      <TR><TD ALIGN="LEFT">|| ──── o&lt;</TD><TD ALIGN="LEFT">Bire çok (1 - 0..N)</TD></TR>
      <TR><TD ALIGN="LEFT"><FONT COLOR="{MOR}">|| ──── o|</FONT></TD><TD ALIGN="LEFT">Bire bir (1 - 0..1)</TD></TR>
      <TR><TD ALIGN="LEFT"><FONT COLOR="{TURUNCU}">■</FONT> ara tablo</TD><TD ALIGN="LEFT">Çoka çok ilişkiyi çözer</TD></TR>
    </TABLE>>];''')
    s.append("  { rank=same; fakulteler; sektorler; sehirler; yetkinlikler; aciklama; }")
    s.append("}")
    return "\n".join(s)


def main():
    HEDEF.mkdir(exist_ok=True)
    dot_dosyasi = HEDEF / "ER_Diagram.dot"
    dot_dosyasi.write_text(dot_metni(), encoding="utf-8")
    for tur in ("pdf", "png"):
        ek = ["-Gdpi=150"] if tur == "png" else []
        subprocess.run(["dot", f"-T{tur}", *ek, str(dot_dosyasi), "-o", str(HEDEF / f"ER_Diagram.{tur}")],
                       check=True)
    print("Oluşturuldu: Docs/ER_Diagram.pdf ve Docs/ER_Diagram.png")


if __name__ == "__main__":
    main()
