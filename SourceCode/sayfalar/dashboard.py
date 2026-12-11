"""
dashboard.py
============
Ana yönetim paneli (Dashboard): KPI kartları ve grafikler için veriyi
SQL Server'dan çeker. Grafikler tarayıcıda Chart.js ile çizilir.

Bütün sayılar her açılışta veritabanından CANLI hesaplanır; sabit yazılmış
hiçbir istatistik yoktur.

Filtreler (parametreli sorgularla uygulanır):
  yil      -> başvuru ve staj grafiklerini o yılla sınırlar
  bolum_id -> başvuru ve staj grafiklerini o bölümün öğrencileriyle sınırlar
"""

from decimal import Decimal

import db
from sayfalar.yardimci import sayiya_cevir

AY_ADLARI = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]


def _sayi(deger):
    """Decimal ve None değerleri grafik kütüphanesinin anlayacağı sayıya çevirir."""
    if deger is None:
        return None
    return float(deger) if isinstance(deger, Decimal) else deger


def _filtre(yil, bolum_id, tarih_sutunu, bolum_sutunu):
    """Seçilen filtrelere göre WHERE koşulu ve parametre listesi üretir."""
    kosullar, parametreler = [], []
    if yil:
        kosullar.append(f"YEAR({tarih_sutunu}) = ?")
        parametreler.append(yil)
    if bolum_id:
        kosullar.append(f"{bolum_sutunu} = ?")
        parametreler.append(bolum_id)
    return (" AND ".join(kosullar) or "1 = 1"), parametreler


def dashboard_verisi(istek_args):
    yil = sayiya_cevir(istek_args.get("yil"))
    bolum_id = sayiya_cevir(istek_args.get("bolum_id"))

    # Staj View'ında bölüm adı olduğu için bölüm filtresini ada göre uygularız
    bolum_adi = db.tek_deger("SELECT bolum_adi FROM bolumler WHERE bolum_id = ?", (bolum_id,)) if bolum_id else None

    b_where, b_par = _filtre(yil, bolum_id, "basvuru_tarihi", "bolum_id")
    s_where, s_par = _filtre(yil, bolum_adi, "baslangic_tarihi", "bolum_adi")

    # ---------------------------------------------------------------- KPI'lar
    genel = db.sorgula("""
        SELECT (SELECT COUNT(*) FROM ogrenciler WHERE durum = N'aktif') AS aktif_ogrenci,
               (SELECT COUNT(*) FROM firmalar   WHERE aktif_mi = 1)    AS aktif_firma,
               (SELECT COUNT(*) FROM ilanlar    WHERE durum = N'açık')  AS acik_ilan
    """)[0]
    basvuru_kpi = db.sorgula(f"""
        SELECT COUNT(*) AS basvuru,
               SUM(CASE WHEN basvuru_durumu = N'kabul' THEN 1 ELSE 0 END) AS kabul,
               SUM(CASE WHEN basvuru_durumu IN (N'kabul', N'red') THEN 1 ELSE 0 END) AS sonuclanan
        FROM vw_basvuru_detay WHERE {b_where}
    """, b_par)[0]
    staj_kpi = db.sorgula(f"""
        SELECT COUNT(*) AS staj,
               CAST(AVG(genel_puan) AS DECIMAL(5,2))                       AS ort_puan,
               CAST(AVG(ogrenci_memnuniyeti * 1.0) AS DECIMAL(3,2))        AS ort_memnuniyet
        FROM vw_staj_ozet WHERE {s_where}
    """, s_par)[0]
    kabul_orani = (100.0 * basvuru_kpi["kabul"] / basvuru_kpi["sonuclanan"]
                   if basvuru_kpi["sonuclanan"] else None)

    kpiler = [
        {"ad": "Aktif öğrenci", "deger": genel["aktif_ogrenci"], "ikon": "bi-mortarboard", "filtreli": False},
        {"ad": "Aktif firma", "deger": genel["aktif_firma"], "ikon": "bi-building", "filtreli": False},
        {"ad": "Başvurusu açık ilan", "deger": genel["acik_ilan"], "ikon": "bi-megaphone", "filtreli": False},
        {"ad": "Başvuru", "deger": basvuru_kpi["basvuru"], "ikon": "bi-send", "filtreli": True},
        {"ad": "Kabul oranı", "deger": f"%{kabul_orani:.1f}" if kabul_orani is not None else "—",
         "ikon": "bi-check2-circle", "filtreli": True, "not": "kabul / (kabul + red)"},
        {"ad": "Staj", "deger": staj_kpi["staj"], "ikon": "bi-briefcase", "filtreli": True},
        {"ad": "Ortalama staj puanı", "deger": _sayi(staj_kpi["ort_puan"]) or "—",
         "ikon": "bi-award", "filtreli": True, "not": "firma + danışman ortalaması"},
        {"ad": "Öğrenci memnuniyeti", "deger": f"{staj_kpi['ort_memnuniyet']} / 5" if staj_kpi["ort_memnuniyet"] else "—",
         "ikon": "bi-star", "filtreli": True},
    ]

    # ---------------------------------------------------------------- GRAFİKLER
    grafikler = {}

    # 1) Aylara göre başvuru sayısı (zaman serisi)
    aylik = db.sorgula(f"""
        SELECT YEAR(basvuru_tarihi) AS yil, MONTH(basvuru_tarihi) AS ay, COUNT(*) AS sayi
        FROM vw_basvuru_detay WHERE {b_where}
        GROUP BY YEAR(basvuru_tarihi), MONTH(basvuru_tarihi)
        ORDER BY yil, ay
    """, b_par)
    sayilar = {(r["yil"], r["ay"]): r["sayi"] for r in aylik}
    yillar = [yil] if yil else sorted({r["yil"] for r in aylik})
    etiketler, degerler = [], []
    for y in yillar:
        for a in range(1, 13):
            etiketler.append(f"{AY_ADLARI[a - 1]} {y}" if len(yillar) > 1 else AY_ADLARI[a - 1])
            degerler.append(sayilar.get((y, a), 0))
    grafikler["aylik"] = {"etiketler": etiketler, "seriler": [{"ad": "Başvuru", "veri": degerler}]}

    # 2) Bölümlere göre staj bulma oranı (başvuru yapan öğrencilerden kabul alanların yüzdesi)
    bolum = db.sorgula(f"""
        SELECT bolum_adi,
               CAST(100.0 * COUNT(DISTINCT CASE WHEN basvuru_durumu = N'kabul' THEN ogrenci_id END)
                    / COUNT(DISTINCT ogrenci_id) AS DECIMAL(5,1)) AS oran
        FROM vw_basvuru_detay WHERE {_filtre(yil, None, "basvuru_tarihi", "")[0]}
        GROUP BY bolum_adi
        ORDER BY oran DESC
    """, _filtre(yil, None, "basvuru_tarihi", "")[1])
    grafikler["bolum"] = {"etiketler": [r["bolum_adi"] for r in bolum],
                          "seriler": [{"ad": "Staj bulma oranı (%)", "veri": [_sayi(r["oran"]) for r in bolum]}]}

    # 3) Başvuruların durumlara göre dağılımı
    durum_sirasi = ["kabul", "beklemede", "red", "geri çekildi"]
    durum = {r["basvuru_durumu"]: r["sayi"] for r in db.sorgula(f"""
        SELECT basvuru_durumu, COUNT(*) AS sayi FROM vw_basvuru_detay WHERE {b_where}
        GROUP BY basvuru_durumu
    """, b_par)}
    grafikler["durum"] = {"etiketler": [d.capitalize() for d in durum_sirasi],
                          "seriler": [{"ad": "Başvuru", "veri": [durum.get(d, 0) for d in durum_sirasi]}]}

    # 4) Sektörlere göre kabul oranı
    sektor = db.sorgula(f"""
        SELECT sektor_adi,
               CAST(100.0 * SUM(CASE WHEN basvuru_durumu = N'kabul' THEN 1 ELSE 0 END) / COUNT(*)
                    AS DECIMAL(5,1)) AS oran
        FROM vw_basvuru_detay
        WHERE {b_where} AND basvuru_durumu IN (N'kabul', N'red')
        GROUP BY sektor_adi
        ORDER BY oran DESC
    """, b_par)
    grafikler["sektor"] = {"etiketler": [r["sektor_adi"] for r in sektor],
                           "seriler": [{"ad": "Kabul oranı (%)", "veri": [_sayi(r["oran"]) for r in sektor]}]}

    # 5) GNO dilimlerine göre kabul oranı
    gno = db.sorgula(f"""
        SELECT gno_dilimi,
               CAST(100.0 * SUM(CASE WHEN basvuru_durumu = N'kabul' THEN 1 ELSE 0 END) / COUNT(*)
                    AS DECIMAL(5,1)) AS oran
        FROM (SELECT basvuru_durumu,
                     CASE WHEN gno >= 3.50 THEN N'3.50 - 4.00'
                          WHEN gno >= 3.00 THEN N'3.00 - 3.49'
                          WHEN gno >= 2.50 THEN N'2.50 - 2.99'
                          WHEN gno >= 2.00 THEN N'2.00 - 2.49'
                          ELSE N'0.00 - 1.99' END AS gno_dilimi
              FROM vw_basvuru_detay
              WHERE {b_where} AND gno IS NOT NULL AND basvuru_durumu IN (N'kabul', N'red')) AS t
        GROUP BY gno_dilimi
        ORDER BY gno_dilimi
    """, b_par)
    grafikler["gno"] = {"etiketler": [r["gno_dilimi"] for r in gno],
                        "seriler": [{"ad": "Kabul oranı (%)", "veri": [_sayi(r["oran"]) for r in gno]}]}

    # 6) Yetkinlik arz-talep: en çok istenen 8 yetkinlik (filtreden bağımsız)
    yetkinlik = db.sorgula("""
        SELECT TOP 8 y.yetkinlik_adi,
               (SELECT COUNT(*) FROM ilan_yetkinlikleri iy WHERE iy.yetkinlik_id = y.yetkinlik_id) AS talep,
               (SELECT COUNT(*) FROM ogrenci_yetkinlikleri oy
                    INNER JOIN ogrenciler o ON o.ogrenci_id = oy.ogrenci_id
                WHERE oy.yetkinlik_id = y.yetkinlik_id AND o.durum = N'aktif') AS arz
        FROM yetkinlikler y
        ORDER BY talep DESC, y.yetkinlik_adi
    """)
    grafikler["yetkinlik"] = {
        "etiketler": [r["yetkinlik_adi"] for r in yetkinlik],
        "seriler": [{"ad": "İsteyen ilan sayısı", "veri": [r["talep"] for r in yetkinlik]},
                    {"ad": "Sahip aktif öğrenci", "veri": [r["arz"] for r in yetkinlik]}]}

    # 7) Firma puanı dağılımı (histogram, 10'luk aralıklar)
    puan = {r["aralik"]: r["sayi"] for r in db.sorgula(f"""
        SELECT CAST(firma_puani AS INT) - CAST(firma_puani AS INT) % 10 AS aralik, COUNT(*) AS sayi
        FROM vw_staj_ozet WHERE {s_where} AND firma_puani IS NOT NULL
        GROUP BY CAST(firma_puani AS INT) - CAST(firma_puani AS INT) % 10
    """, s_par)}
    # 100 puan, 90-100 aralığına dahil edilir
    puan[90] = puan.get(90, 0) + puan.pop(100, 0)
    araliklar = list(range(20, 100, 10))
    grafikler["puan"] = {"etiketler": [f"{a}-{a + 9 if a < 90 else 100}" for a in araliklar],
                         "seriler": [{"ad": "Staj", "veri": [puan.get(a, 0) for a in araliklar]}]}

    secenekler = {
        "yillar": [r["yil"] for r in db.sorgula(
            "SELECT DISTINCT YEAR(basvuru_tarihi) AS yil FROM basvurular ORDER BY yil")],
        "bolumler": db.sorgula("SELECT bolum_id, bolum_adi FROM bolumler ORDER BY bolum_adi"),
    }
    return {"kpiler": kpiler, "grafikler": grafikler, "f": {"yil": yil, "bolum_id": bolum_id},
            "secenekler": secenekler}
