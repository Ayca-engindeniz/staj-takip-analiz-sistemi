"""
firmalar.py
===========
Firma ekranları: listeleme (arama, filtreleme, sıralama, sayfalama),
detay, ekleme, düzenleme ve silme.

Adresler:
  /firmalar                 -> liste
  /firmalar/<id>            -> detay
  /firmalar/yeni            -> yeni firma
  /firmalar/<id>/duzenle    -> düzenleme
  /firmalar/<id>/sil        -> silme (POST)
"""

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

import db
from sayfalar.yardimci import Sayfalama, bos_ise_none, sayiya_cevir

bp = Blueprint("firmalar", __name__, url_prefix="/firmalar")

SIRALAMALAR = {
    "ad": "f.firma_adi",
    "ilan": "ilan_sayisi DESC",
    "stajyer": "stajyer_sayisi DESC",
    "calisan": "f.calisan_sayisi DESC",
    "memnuniyet": "ortalama_memnuniyet DESC",
}


def secenekleri_getir():
    """Formlardaki açılır listeler için sektör ve şehirler."""
    return {
        "sektorler": db.sorgula("SELECT sektor_id, sektor_adi FROM sektorler ORDER BY sektor_adi"),
        "sehirler": db.sorgula("SELECT sehir_id, sehir_adi, bolge FROM sehirler ORDER BY sehir_adi"),
    }


# ---------------------------------------------------------------------------
# LİSTELEME
# ---------------------------------------------------------------------------
@bp.route("/")
def liste():
    f = {
        "arama": bos_ise_none(request.args.get("arama")),
        "sektor_id": sayiya_cevir(request.args.get("sektor_id")),
        "sehir_id": sayiya_cevir(request.args.get("sehir_id")),
        "bolge": bos_ise_none(request.args.get("bolge")),
        "aktif": bos_ise_none(request.args.get("aktif")),
        "sirala": request.args.get("sirala", "ad"),
    }

    kosullar, parametreler = [], []
    if f["arama"]:
        kosullar.append("(f.firma_adi LIKE ? OR f.vergi_no LIKE ?)")
        parametreler += [f"%{f['arama']}%"] * 2
    if f["sektor_id"]:
        kosullar.append("f.sektor_id = ?")
        parametreler.append(f["sektor_id"])
    if f["sehir_id"]:
        kosullar.append("f.sehir_id = ?")
        parametreler.append(f["sehir_id"])
    if f["bolge"]:
        kosullar.append("sh.bolge = ?")
        parametreler.append(f["bolge"])
    if f["aktif"] in ("0", "1"):
        kosullar.append("f.aktif_mi = ?")
        parametreler.append(int(f["aktif"]))
    where = ("WHERE " + " AND ".join(kosullar)) if kosullar else ""
    order_by = SIRALAMALAR.get(f["sirala"], SIRALAMALAR["ad"])

    toplam = db.tek_deger(f"""
        SELECT COUNT(*) FROM firmalar f INNER JOIN sehirler sh ON sh.sehir_id = f.sehir_id {where}
    """, parametreler)
    sayfalama = Sayfalama(sayiya_cevir(request.args.get("sayfa")) or 1, toplam)

    # Her firmanın ilan sayısı, stajyer sayısı ve öğrenci memnuniyeti ilişkili alt sorgularla hesaplanır
    firmalar = db.sorgula(f"""
        SELECT f.firma_id, f.firma_adi, se.sektor_adi, sh.sehir_adi, f.calisan_sayisi, f.aktif_mi,
               (SELECT COUNT(*) FROM ilanlar i WHERE i.firma_id = f.firma_id) AS ilan_sayisi,
               (SELECT COUNT(*) FROM vw_staj_ozet v WHERE v.firma_id = f.firma_id) AS stajyer_sayisi,
               (SELECT CAST(AVG(v.ogrenci_memnuniyeti * 1.0) AS DECIMAL(3,2))
                FROM vw_staj_ozet v WHERE v.firma_id = f.firma_id) AS ortalama_memnuniyet
        FROM firmalar f
            INNER JOIN sektorler se ON se.sektor_id = f.sektor_id
            INNER JOIN sehirler  sh ON sh.sehir_id  = f.sehir_id
        {where}
        ORDER BY {order_by}, f.firma_id
        OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
    """, parametreler + [sayfalama.atla, sayfalama.boyut])

    bolgeler = [r["bolge"] for r in db.sorgula("SELECT DISTINCT bolge FROM sehirler ORDER BY bolge")]
    return render_template("firmalar/liste.html", firmalar=firmalar, f=f, sayfalama=sayfalama,
                           bolgeler=bolgeler, **secenekleri_getir())


# ---------------------------------------------------------------------------
# DETAY
# ---------------------------------------------------------------------------
@bp.route("/<int:firma_id>")
def detay(firma_id):
    firma = db.sorgula("""
        SELECT f.*, se.sektor_adi, sh.sehir_adi, sh.bolge
        FROM firmalar f
            INNER JOIN sektorler se ON se.sektor_id = f.sektor_id
            INNER JOIN sehirler  sh ON sh.sehir_id  = f.sehir_id
        WHERE f.firma_id = ?
    """, (firma_id,))
    if not firma:
        abort(404)

    ilanlar = db.sorgula("""
        SELECT i.ilan_id, i.baslik, i.staj_turu, i.kontenjan, i.yayin_tarihi,
               i.son_basvuru_tarihi, i.durum,
               COUNT(b.basvuru_id) AS basvuru_sayisi,
               SUM(CASE WHEN b.durum = N'kabul' THEN 1 ELSE 0 END) AS kabul_sayisi
        FROM ilanlar i
            LEFT JOIN basvurular b ON b.ilan_id = i.ilan_id
        WHERE i.firma_id = ?
        GROUP BY i.ilan_id, i.baslik, i.staj_turu, i.kontenjan, i.yayin_tarihi,
                 i.son_basvuru_tarihi, i.durum
        ORDER BY i.yayin_tarihi DESC
    """, (firma_id,))

    istatistik = db.sorgula("""
        SELECT COUNT(*) AS stajyer_sayisi,
               CAST(AVG(firma_puani * 1.0)         AS DECIMAL(5,2)) AS ortalama_firma_puani,
               CAST(AVG(ogrenci_memnuniyeti * 1.0) AS DECIMAL(3,2)) AS ortalama_memnuniyet,
               COUNT(DISTINCT bolum_adi) AS farkli_bolum
        FROM vw_staj_ozet
        WHERE firma_id = ?
    """, (firma_id,))[0]

    return render_template("firmalar/detay.html", fi=firma[0], ilanlar=ilanlar, ist=istatistik)


# ---------------------------------------------------------------------------
# EKLEME ve DÜZENLEME
# ---------------------------------------------------------------------------
def formu_oku():
    v = {a: bos_ise_none(request.form.get(a)) for a in
         ["firma_adi", "vergi_no", "sektor_id", "sehir_id", "calisan_sayisi",
          "eposta", "telefon", "web_sitesi"]}
    v["sektor_id"] = sayiya_cevir(v["sektor_id"])
    v["sehir_id"] = sayiya_cevir(v["sehir_id"])
    v["calisan_sayisi"] = sayiya_cevir(v["calisan_sayisi"])
    v["aktif_mi"] = 1 if request.form.get("aktif_mi") else 0
    if v["eposta"]:
        v["eposta"] = v["eposta"].lower()
    return v


def zorunlu_alan_kontrolu(v):
    eksik = [ad for alan, ad in [("firma_adi", "Firma adı"), ("vergi_no", "Vergi no"),
                                 ("sektor_id", "Sektör"), ("sehir_id", "Şehir"),
                                 ("calisan_sayisi", "Çalışan sayısı"), ("eposta", "E-posta")]
             if v[alan] is None]
    if eksik:
        flash("Lütfen zorunlu alanları doldurun: " + ", ".join(eksik), "warning")
        return False
    return True


@bp.route("/yeni", methods=["GET", "POST"])
def yeni():
    if request.method == "POST":
        v = formu_oku()
        if zorunlu_alan_kontrolu(v):
            try:
                db.calistir("""
                    INSERT INTO firmalar (firma_adi, vergi_no, sektor_id, sehir_id, calisan_sayisi,
                                          eposta, telefon, web_sitesi, aktif_mi)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (v["firma_adi"], v["vergi_no"], v["sektor_id"], v["sehir_id"],
                      v["calisan_sayisi"], v["eposta"], v["telefon"], v["web_sitesi"], v["aktif_mi"]))
                yeni_id = db.tek_deger("SELECT firma_id FROM firmalar WHERE vergi_no = ?", (v["vergi_no"],))
                flash(f"{v['firma_adi']} başarıyla eklendi.", "success")
                return redirect(url_for("firmalar.detay", firma_id=yeni_id))
            except Exception as hata:
                flash(db.hata_mesaji(hata), "danger")
        return render_template("firmalar/form.html", v=v, yeni=True, **secenekleri_getir())

    return render_template("firmalar/form.html", v={"aktif_mi": 1}, yeni=True, **secenekleri_getir())


@bp.route("/<int:firma_id>/duzenle", methods=["GET", "POST"])
def duzenle(firma_id):
    if request.method == "POST":
        v = formu_oku()
        if zorunlu_alan_kontrolu(v):
            try:
                db.calistir("""
                    UPDATE firmalar
                    SET firma_adi = ?, vergi_no = ?, sektor_id = ?, sehir_id = ?, calisan_sayisi = ?,
                        eposta = ?, telefon = ?, web_sitesi = ?, aktif_mi = ?
                    WHERE firma_id = ?
                """, (v["firma_adi"], v["vergi_no"], v["sektor_id"], v["sehir_id"],
                      v["calisan_sayisi"], v["eposta"], v["telefon"], v["web_sitesi"],
                      v["aktif_mi"], firma_id))
                flash("Firma bilgileri güncellendi.", "success")
                return redirect(url_for("firmalar.detay", firma_id=firma_id))
            except Exception as hata:
                flash(db.hata_mesaji(hata), "danger")
        v["firma_id"] = firma_id
        return render_template("firmalar/form.html", v=v, yeni=False, **secenekleri_getir())

    kayit = db.sorgula("SELECT * FROM firmalar WHERE firma_id = ?", (firma_id,))
    if not kayit:
        abort(404)
    return render_template("firmalar/form.html", v=kayit[0], yeni=False, **secenekleri_getir())


# ---------------------------------------------------------------------------
# SİLME
# ---------------------------------------------------------------------------
@bp.route("/<int:firma_id>/sil", methods=["POST"])
def sil(firma_id):
    try:
        # İlanı olan firma FK_ilanlar_firmalar kuralı nedeniyle silinemez
        if db.calistir("DELETE FROM firmalar WHERE firma_id = ?", (firma_id,)):
            flash("Firma silindi.", "success")
        return redirect(url_for("firmalar.liste"))
    except Exception as hata:
        flash(db.hata_mesaji(hata), "danger")
        return redirect(url_for("firmalar.detay", firma_id=firma_id))
