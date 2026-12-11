"""
ogrenciler.py
=============
Öğrenci ekranları: listeleme (arama, filtreleme, sıralama, sayfalama),
detay, ekleme, düzenleme ve silme.

Adresler:
  /ogrenciler                 -> liste
  /ogrenciler/<id>            -> detay
  /ogrenciler/yeni            -> yeni öğrenci formu (GET) / kaydet (POST)
  /ogrenciler/<id>/duzenle    -> düzenleme formu (GET) / güncelle (POST)
  /ogrenciler/<id>/sil        -> sil (POST)
"""

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

import db
from sayfalar.yardimci import Sayfalama, bos_ise_none, sayiya_cevir

bp = Blueprint("ogrenciler", __name__, url_prefix="/ogrenciler")

# Kullanıcının seçebileceği sıralama seçenekleri. Sütun adı SQL'e doğrudan
# yazıldığı için SADECE bu listedekilere izin verilir (güvenlik).
SIRALAMALAR = {
    "no": "o.ogrenci_no",
    "ad": "o.soyad, o.ad",
    "gno_azalan": "o.gno DESC",
    "gno_artan": "o.gno",
    "sinif": "o.sinif DESC, o.ogrenci_no",
}

FORM_ALANLARI = ["ogrenci_no", "ad", "soyad", "eposta", "telefon", "bolum_id",
                 "sinif", "gno", "giris_yili", "durum"]


def bolumleri_getir():
    return db.sorgula("SELECT bolum_id, bolum_adi FROM bolumler ORDER BY bolum_adi")


# ---------------------------------------------------------------------------
# LİSTELEME
# ---------------------------------------------------------------------------
@bp.route("/")
def liste():
    # 1) Formdan gelen filtreleri oku
    f = {
        "arama": bos_ise_none(request.args.get("arama")),
        "bolum_id": sayiya_cevir(request.args.get("bolum_id")),
        "sinif": sayiya_cevir(request.args.get("sinif")),
        "durum": bos_ise_none(request.args.get("durum")),
        "gno_min": sayiya_cevir(request.args.get("gno_min"), float),
        "gno_max": sayiya_cevir(request.args.get("gno_max"), float),
        "sirala": request.args.get("sirala", "no"),
    }

    # 2) WHERE koşullarını ve parametreleri birlikte oluştur.
    #    Değerler SQL metnine yazılmaz, "?" ile ayrıca gönderilir (parametreli sorgu).
    kosullar, parametreler = [], []
    if f["arama"]:
        kosullar.append("(o.ogrenci_no LIKE ? OR o.ad LIKE ? OR o.soyad LIKE ? OR o.eposta LIKE ?)")
        parametreler += [f"%{f['arama']}%"] * 4
    if f["bolum_id"]:
        kosullar.append("o.bolum_id = ?")
        parametreler.append(f["bolum_id"])
    if f["sinif"]:
        kosullar.append("o.sinif = ?")
        parametreler.append(f["sinif"])
    if f["durum"]:
        kosullar.append("o.durum = ?")
        parametreler.append(f["durum"])
    if f["gno_min"] is not None:
        kosullar.append("o.gno >= ?")
        parametreler.append(f["gno_min"])
    if f["gno_max"] is not None:
        kosullar.append("o.gno <= ?")
        parametreler.append(f["gno_max"])
    where = ("WHERE " + " AND ".join(kosullar)) if kosullar else ""
    order_by = SIRALAMALAR.get(f["sirala"], SIRALAMALAR["no"])

    # 3) Toplam kayıt sayısı (sayfalama için) ve o sayfadaki kayıtlar
    toplam = db.tek_deger(f"SELECT COUNT(*) FROM ogrenciler o {where}", parametreler)
    sayfalama = Sayfalama(sayiya_cevir(request.args.get("sayfa")) or 1, toplam)

    ogrenciler = db.sorgula(f"""
        SELECT o.ogrenci_id, o.ogrenci_no, o.ad, o.soyad, o.eposta, b.bolum_adi,
               o.sinif, o.gno, o.durum,
               (SELECT COUNT(*) FROM basvurular x WHERE x.ogrenci_id = o.ogrenci_id) AS basvuru_sayisi
        FROM ogrenciler o
            INNER JOIN bolumler b ON b.bolum_id = o.bolum_id
        {where}
        ORDER BY {order_by}, o.ogrenci_id
        OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
    """, parametreler + [sayfalama.atla, sayfalama.boyut])

    return render_template("ogrenciler/liste.html", ogrenciler=ogrenciler, f=f,
                           sayfalama=sayfalama, bolumler=bolumleri_getir())


# ---------------------------------------------------------------------------
# DETAY
# ---------------------------------------------------------------------------
@bp.route("/<int:ogrenci_id>")
def detay(ogrenci_id):
    ogrenci = db.sorgula("""
        SELECT o.*, b.bolum_adi, fa.fakulte_adi, b.zorunlu_staj_gunu
        FROM ogrenciler o
            INNER JOIN bolumler   b  ON b.bolum_id    = o.bolum_id
            INNER JOIN fakulteler fa ON fa.fakulte_id = b.fakulte_id
        WHERE o.ogrenci_id = ?
    """, (ogrenci_id,))
    if not ogrenci:
        abort(404)

    yetkinlikler = db.sorgula("""
        SELECT y.yetkinlik_adi, y.kategori, oy.seviye
        FROM ogrenci_yetkinlikleri oy
            INNER JOIN yetkinlikler y ON y.yetkinlik_id = oy.yetkinlik_id
        WHERE oy.ogrenci_id = ?
        ORDER BY oy.seviye DESC, y.yetkinlik_adi
    """, (ogrenci_id,))

    basvurular = db.sorgula("""
        SELECT basvuru_id, baslik, firma_adi, sehir_adi, staj_turu,
               basvuru_tarihi, basvuru_durumu
        FROM vw_basvuru_detay
        WHERE ogrenci_id = ?
        ORDER BY basvuru_tarihi DESC
    """, (ogrenci_id,))

    stajlar = db.sorgula("""
        SELECT staj_id, firma_adi, baslik, baslangic_tarihi, bitis_tarihi, is_gunu,
               staj_durumu, genel_puan, sonuc
        FROM vw_staj_ozet
        WHERE ogrenci_id = ?
        ORDER BY baslangic_tarihi DESC
    """, (ogrenci_id,))

    tamamlanan_gun = sum(s["is_gunu"] for s in stajlar if s["staj_durumu"] == "tamamlandı")
    return render_template("ogrenciler/detay.html", o=ogrenci[0], yetkinlikler=yetkinlikler,
                           basvurular=basvurular, stajlar=stajlar, tamamlanan_gun=tamamlanan_gun)


# ---------------------------------------------------------------------------
# EKLEME ve DÜZENLEME (aynı form kullanılır)
# ---------------------------------------------------------------------------
def formu_oku():
    """Formdaki değerleri okur; boş alanları None yapar, sayıları çevirir."""
    v = {alan: bos_ise_none(request.form.get(alan)) for alan in FORM_ALANLARI}
    v["bolum_id"] = sayiya_cevir(v["bolum_id"])
    v["sinif"] = sayiya_cevir(v["sinif"])
    v["giris_yili"] = sayiya_cevir(v["giris_yili"])
    v["gno_hatali"] = v["gno"] is not None and sayiya_cevir(v["gno"], float) is None
    v["gno"] = sayiya_cevir(v["gno"], float)
    if v["eposta"]:
        v["eposta"] = v["eposta"].lower()
    return v


def zorunlu_alan_kontrolu(v):
    eksik = [ad for alan, ad in [("ogrenci_no", "Öğrenci no"), ("ad", "Ad"), ("soyad", "Soyad"),
                                 ("eposta", "E-posta"), ("bolum_id", "Bölüm"), ("sinif", "Sınıf"),
                                 ("giris_yili", "Giriş yılı")] if v[alan] is None]
    if eksik:
        flash("Lütfen zorunlu alanları doldurun: " + ", ".join(eksik), "warning")
        return False
    if v["gno_hatali"]:
        flash("GNO bir sayı olmalı (örnek: 3.25).", "warning")
        return False
    return True


@bp.route("/yeni", methods=["GET", "POST"])
def yeni():
    if request.method == "POST":
        v = formu_oku()
        if zorunlu_alan_kontrolu(v):
            try:
                db.calistir("""
                    INSERT INTO ogrenciler (ogrenci_no, ad, soyad, eposta, telefon, bolum_id,
                                            sinif, gno, giris_yili, durum)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ISNULL(?, N'aktif'))
                """, (v["ogrenci_no"], v["ad"], v["soyad"], v["eposta"], v["telefon"],
                      v["bolum_id"], v["sinif"], v["gno"], v["giris_yili"], v["durum"]))
                yeni_id = db.tek_deger("SELECT ogrenci_id FROM ogrenciler WHERE ogrenci_no = ?",
                                       (v["ogrenci_no"],))
                flash(f"{v['ad']} {v['soyad']} başarıyla eklendi.", "success")
                return redirect(url_for("ogrenciler.detay", ogrenci_id=yeni_id))
            except Exception as hata:
                flash(db.hata_mesaji(hata), "danger")
        # Hata varsa form, kullanıcının girdiği değerlerle tekrar gösterilir
        return render_template("ogrenciler/form.html", v=v, bolumler=bolumleri_getir(), yeni=True)

    return render_template("ogrenciler/form.html", v={"durum": "aktif"},
                           bolumler=bolumleri_getir(), yeni=True)


@bp.route("/<int:ogrenci_id>/duzenle", methods=["GET", "POST"])
def duzenle(ogrenci_id):
    if request.method == "POST":
        v = formu_oku()
        if zorunlu_alan_kontrolu(v):
            try:
                db.calistir("""
                    UPDATE ogrenciler
                    SET ogrenci_no = ?, ad = ?, soyad = ?, eposta = ?, telefon = ?,
                        bolum_id = ?, sinif = ?, gno = ?, giris_yili = ?, durum = ?
                    WHERE ogrenci_id = ?
                """, (v["ogrenci_no"], v["ad"], v["soyad"], v["eposta"], v["telefon"],
                      v["bolum_id"], v["sinif"], v["gno"], v["giris_yili"], v["durum"],
                      ogrenci_id))
                flash("Öğrenci bilgileri güncellendi.", "success")
                return redirect(url_for("ogrenciler.detay", ogrenci_id=ogrenci_id))
            except Exception as hata:
                flash(db.hata_mesaji(hata), "danger")
        v["ogrenci_id"] = ogrenci_id
        return render_template("ogrenciler/form.html", v=v, bolumler=bolumleri_getir(), yeni=False)

    kayit = db.sorgula("SELECT * FROM ogrenciler WHERE ogrenci_id = ?", (ogrenci_id,))
    if not kayit:
        abort(404)
    return render_template("ogrenciler/form.html", v=kayit[0], bolumler=bolumleri_getir(), yeni=False)


# ---------------------------------------------------------------------------
# SİLME
# ---------------------------------------------------------------------------
@bp.route("/<int:ogrenci_id>/sil", methods=["POST"])
def sil(ogrenci_id):
    try:
        # Öğrencinin yetkinlik satırları ON DELETE CASCADE ile otomatik silinir.
        # Başvurusu varsa FK_basvurular_ogrenciler kuralı silmeyi engeller.
        etkilenen = db.calistir("DELETE FROM ogrenciler WHERE ogrenci_id = ?", (ogrenci_id,))
        if etkilenen:
            flash("Öğrenci silindi.", "success")
        else:
            flash("Silinecek öğrenci bulunamadı.", "warning")
        return redirect(url_for("ogrenciler.liste"))
    except Exception as hata:
        flash(db.hata_mesaji(hata), "danger")
        return redirect(url_for("ogrenciler.detay", ogrenci_id=ogrenci_id))
