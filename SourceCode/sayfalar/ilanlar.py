"""
ilanlar.py
==========
Staj ilanı ekranları: listeleme (tarih aralığı dahil filtreleme), detay,
ekleme, düzenleme, silme; ilana yetkinlik ekleme/çıkarma ve
"bu ilana uygun öğrenciler" listesi.

Adresler:
  /ilanlar                                  -> liste
  /ilanlar/<id>                             -> detay
  /ilanlar/yeni                             -> yeni ilan (?firma_id=... ile firma önceden seçili gelir)
  /ilanlar/<id>/duzenle                     -> düzenleme
  /ilanlar/<id>/sil                         -> silme (POST)
  /ilanlar/<id>/yetkinlik                   -> ilana yetkinlik ekle (POST)
  /ilanlar/<id>/yetkinlik/<yetkinlik>/sil   -> ilandan yetkinlik çıkar (POST)
"""

from datetime import date

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

import db
from sayfalar.yardimci import Sayfalama, bos_ise_none, sayiya_cevir

bp = Blueprint("ilanlar", __name__, url_prefix="/ilanlar")

STAJ_TURLERI = ["Yaz stajı", "Dönem içi", "Uzaktan"]
SIRALAMALAR = {
    "yeni": "i.yayin_tarihi DESC",
    "son_basvuru": "i.son_basvuru_tarihi",
    "basvuru": "basvuru_sayisi DESC",
    "kontenjan": "i.kontenjan DESC",
}


def tarihe_cevir(deger):
    """HTML tarih kutusundan gelen '2026-12-31' metnini tarihe çevirir."""
    deger = bos_ise_none(deger)
    try:
        return date.fromisoformat(deger) if deger else None
    except ValueError:
        return None


def secenekleri_getir():
    return {
        "firmalar": db.sorgula("SELECT firma_id, firma_adi FROM firmalar ORDER BY firma_adi"),
        "sektorler": db.sorgula("SELECT sektor_id, sektor_adi FROM sektorler ORDER BY sektor_adi"),
        "sehirler": db.sorgula("SELECT sehir_id, sehir_adi FROM sehirler ORDER BY sehir_adi"),
        "staj_turleri": STAJ_TURLERI,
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
        "staj_turu": bos_ise_none(request.args.get("staj_turu")),
        "durum": bos_ise_none(request.args.get("durum")),
        "ucretli": bos_ise_none(request.args.get("ucretli")),
        "tarih_bas": tarihe_cevir(request.args.get("tarih_bas")),
        "tarih_bit": tarihe_cevir(request.args.get("tarih_bit")),
        "sirala": request.args.get("sirala", "yeni"),
    }

    kosullar, parametreler = [], []
    if f["arama"]:
        kosullar.append("(i.baslik LIKE ? OR f.firma_adi LIKE ?)")
        parametreler += [f"%{f['arama']}%"] * 2
    if f["sektor_id"]:
        kosullar.append("f.sektor_id = ?")
        parametreler.append(f["sektor_id"])
    if f["sehir_id"]:
        kosullar.append("f.sehir_id = ?")
        parametreler.append(f["sehir_id"])
    if f["staj_turu"]:
        kosullar.append("i.staj_turu = ?")
        parametreler.append(f["staj_turu"])
    if f["durum"]:
        kosullar.append("i.durum = ?")
        parametreler.append(f["durum"])
    if f["ucretli"] in ("0", "1"):
        kosullar.append("i.ucretli_mi = ?")
        parametreler.append(int(f["ucretli"]))
    # Tarih aralığı: yayın tarihi bu iki tarih arasında olan ilanlar
    if f["tarih_bas"]:
        kosullar.append("i.yayin_tarihi >= ?")
        parametreler.append(f["tarih_bas"])
    if f["tarih_bit"]:
        kosullar.append("i.yayin_tarihi <= ?")
        parametreler.append(f["tarih_bit"])
    where = ("WHERE " + " AND ".join(kosullar)) if kosullar else ""
    order_by = SIRALAMALAR.get(f["sirala"], SIRALAMALAR["yeni"])

    toplam = db.tek_deger(f"""
        SELECT COUNT(*) FROM ilanlar i INNER JOIN firmalar f ON f.firma_id = i.firma_id {where}
    """, parametreler)
    sayfalama = Sayfalama(sayiya_cevir(request.args.get("sayfa")) or 1, toplam)

    ilanlar = db.sorgula(f"""
        SELECT i.ilan_id, i.baslik, f.firma_id, f.firma_adi, sh.sehir_adi, i.staj_turu,
               i.kontenjan, i.ucretli_mi, i.yayin_tarihi, i.son_basvuru_tarihi, i.durum,
               (SELECT COUNT(*) FROM basvurular b WHERE b.ilan_id = i.ilan_id) AS basvuru_sayisi
        FROM ilanlar i
            INNER JOIN firmalar  f ON f.firma_id  = i.firma_id
            INNER JOIN sehirler sh ON sh.sehir_id = f.sehir_id
        {where}
        ORDER BY {order_by}, i.ilan_id
        OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
    """, parametreler + [sayfalama.atla, sayfalama.boyut])

    return render_template("ilanlar/liste.html", ilanlar=ilanlar, f=f, sayfalama=sayfalama,
                           **secenekleri_getir())


# ---------------------------------------------------------------------------
# DETAY
# ---------------------------------------------------------------------------
@bp.route("/<int:ilan_id>")
def detay(ilan_id):
    ilan = db.sorgula("""
        SELECT i.*, f.firma_adi, se.sektor_adi, sh.sehir_adi
        FROM ilanlar i
            INNER JOIN firmalar   f ON f.firma_id   = i.firma_id
            INNER JOIN sektorler se ON se.sektor_id = f.sektor_id
            INNER JOIN sehirler  sh ON sh.sehir_id  = f.sehir_id
        WHERE i.ilan_id = ?
    """, (ilan_id,))
    if not ilan:
        abort(404)

    yetkinlikler = db.sorgula("""
        SELECT iy.yetkinlik_id, y.yetkinlik_adi, y.kategori, iy.min_seviye, iy.zorunlu_mu
        FROM ilan_yetkinlikleri iy
            INNER JOIN yetkinlikler y ON y.yetkinlik_id = iy.yetkinlik_id
        WHERE iy.ilan_id = ?
        ORDER BY iy.zorunlu_mu DESC, y.yetkinlik_adi
    """, (ilan_id,))

    # İlana eklenebilecek (henüz eklenmemiş) yetkinlikler
    eklenebilir = db.sorgula("""
        SELECT yetkinlik_id, yetkinlik_adi FROM yetkinlikler
        WHERE yetkinlik_id NOT IN (SELECT yetkinlik_id FROM ilan_yetkinlikleri WHERE ilan_id = ?)
        ORDER BY yetkinlik_adi
    """, (ilan_id,))

    basvurular = db.sorgula("""
        SELECT basvuru_id, ogrenci_id, ogrenci_no, ogrenci_adi, bolum_adi, sinif, gno,
               basvuru_tarihi, basvuru_durumu
        FROM vw_basvuru_detay
        WHERE ilan_id = ?
        ORDER BY basvuru_tarihi
    """, (ilan_id,))

    # UYGUN ÖĞRENCİLER: İlanın zorunlu yetkinliklerinin HEPSİNİ istenen seviyede
    # karşılayan ve bu ilana henüz başvurmamış aktif öğrenciler (iç içe NOT EXISTS).
    uygun_ogrenciler = db.sorgula("""
        SELECT TOP 15 o.ogrenci_id, o.ogrenci_no, CONCAT(o.ad, N' ', o.soyad) AS ogrenci_adi,
               b.bolum_adi, o.sinif, o.gno
        FROM ogrenciler o
            INNER JOIN bolumler b ON b.bolum_id = o.bolum_id
        WHERE o.durum = N'aktif'
          AND NOT EXISTS (SELECT 1 FROM basvurular x
                          WHERE x.ogrenci_id = o.ogrenci_id AND x.ilan_id = ?)
          AND NOT EXISTS (
                SELECT 1 FROM ilan_yetkinlikleri iy
                WHERE iy.ilan_id = ? AND iy.zorunlu_mu = 1
                  AND NOT EXISTS (SELECT 1 FROM ogrenci_yetkinlikleri oy
                                  WHERE oy.ogrenci_id = o.ogrenci_id
                                    AND oy.yetkinlik_id = iy.yetkinlik_id
                                    AND oy.seviye >= iy.min_seviye))
        ORDER BY o.gno DESC
    """, (ilan_id, ilan_id))

    zorunlu_var = any(y["zorunlu_mu"] for y in yetkinlikler)
    return render_template("ilanlar/detay.html", i=ilan[0], yetkinlikler=yetkinlikler,
                           eklenebilir=eklenebilir, basvurular=basvurular,
                           uygun_ogrenciler=uygun_ogrenciler, zorunlu_var=zorunlu_var)


# ---------------------------------------------------------------------------
# EKLEME ve DÜZENLEME
# ---------------------------------------------------------------------------
def formu_oku():
    v = {a: bos_ise_none(request.form.get(a)) for a in
         ["firma_id", "baslik", "aciklama", "staj_turu", "kontenjan", "durum"]}
    v["firma_id"] = sayiya_cevir(v["firma_id"])
    v["kontenjan"] = sayiya_cevir(v["kontenjan"])
    v["ucretli_mi"] = 1 if request.form.get("ucretli_mi") else 0
    for alan in ["yayin_tarihi", "son_basvuru_tarihi", "baslangic_tarihi", "bitis_tarihi"]:
        v[alan] = tarihe_cevir(request.form.get(alan))
    v["yayin_tarihi"] = v["yayin_tarihi"] or date.today()
    v["durum"] = v["durum"] or "açık"
    return v


def zorunlu_alan_kontrolu(v):
    eksik = [ad for alan, ad in [("firma_id", "Firma"), ("baslik", "Başlık"), ("staj_turu", "Staj türü"),
                                 ("kontenjan", "Kontenjan"), ("son_basvuru_tarihi", "Son başvuru tarihi"),
                                 ("baslangic_tarihi", "Başlangıç tarihi"), ("bitis_tarihi", "Bitiş tarihi")]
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
                    INSERT INTO ilanlar (firma_id, baslik, aciklama, staj_turu, kontenjan, ucretli_mi,
                                         yayin_tarihi, son_basvuru_tarihi, baslangic_tarihi,
                                         bitis_tarihi, durum)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (v["firma_id"], v["baslik"], v["aciklama"], v["staj_turu"], v["kontenjan"],
                      v["ucretli_mi"], v["yayin_tarihi"], v["son_basvuru_tarihi"],
                      v["baslangic_tarihi"], v["bitis_tarihi"], v["durum"]))
                yeni_id = db.tek_deger("SELECT MAX(ilan_id) FROM ilanlar WHERE firma_id = ?", (v["firma_id"],))
                flash("İlan yayınlandı. Şimdi ilanın istediği yetkinlikleri ekleyebilirsiniz.", "success")
                return redirect(url_for("ilanlar.detay", ilan_id=yeni_id))
            except Exception as hata:
                flash(db.hata_mesaji(hata), "danger")
        return render_template("ilanlar/form.html", v=v, yeni=True, **secenekleri_getir())

    v = {"firma_id": sayiya_cevir(request.args.get("firma_id")), "durum": "açık",
         "yayin_tarihi": date.today(), "kontenjan": 1}
    return render_template("ilanlar/form.html", v=v, yeni=True, **secenekleri_getir())


@bp.route("/<int:ilan_id>/duzenle", methods=["GET", "POST"])
def duzenle(ilan_id):
    if request.method == "POST":
        v = formu_oku()
        if zorunlu_alan_kontrolu(v):
            try:
                db.calistir("""
                    UPDATE ilanlar
                    SET firma_id = ?, baslik = ?, aciklama = ?, staj_turu = ?, kontenjan = ?,
                        ucretli_mi = ?, yayin_tarihi = ?, son_basvuru_tarihi = ?,
                        baslangic_tarihi = ?, bitis_tarihi = ?, durum = ?
                    WHERE ilan_id = ?
                """, (v["firma_id"], v["baslik"], v["aciklama"], v["staj_turu"], v["kontenjan"],
                      v["ucretli_mi"], v["yayin_tarihi"], v["son_basvuru_tarihi"],
                      v["baslangic_tarihi"], v["bitis_tarihi"], v["durum"], ilan_id))
                flash("İlan güncellendi.", "success")
                return redirect(url_for("ilanlar.detay", ilan_id=ilan_id))
            except Exception as hata:
                flash(db.hata_mesaji(hata), "danger")
        v["ilan_id"] = ilan_id
        return render_template("ilanlar/form.html", v=v, yeni=False, **secenekleri_getir())

    kayit = db.sorgula("SELECT * FROM ilanlar WHERE ilan_id = ?", (ilan_id,))
    if not kayit:
        abort(404)
    return render_template("ilanlar/form.html", v=kayit[0], yeni=False, **secenekleri_getir())


@bp.route("/<int:ilan_id>/sil", methods=["POST"])
def sil(ilan_id):
    try:
        # Başvurusu olan ilan FK_basvurular_ilanlar kuralı nedeniyle silinemez.
        # Başvurusu yoksa, ilanın yetkinlik satırları ON DELETE CASCADE ile kendiliğinden silinir.
        if db.calistir("DELETE FROM ilanlar WHERE ilan_id = ?", (ilan_id,)):
            flash("İlan silindi.", "success")
        return redirect(url_for("ilanlar.liste"))
    except Exception as hata:
        flash(db.hata_mesaji(hata), "danger")
        return redirect(url_for("ilanlar.detay", ilan_id=ilan_id))


# ---------------------------------------------------------------------------
# İLAN YETKİNLİKLERİ (çoka çok ilişkinin ekrandan yönetimi)
# ---------------------------------------------------------------------------
@bp.route("/<int:ilan_id>/yetkinlik", methods=["POST"])
def yetkinlik_ekle(ilan_id):
    yetkinlik_id = sayiya_cevir(request.form.get("yetkinlik_id"))
    min_seviye = sayiya_cevir(request.form.get("min_seviye")) or 1
    zorunlu = 1 if request.form.get("zorunlu_mu") else 0
    if not yetkinlik_id:
        flash("Lütfen bir yetkinlik seçin.", "warning")
    else:
        try:
            db.calistir("""
                INSERT INTO ilan_yetkinlikleri (ilan_id, yetkinlik_id, min_seviye, zorunlu_mu)
                VALUES (?, ?, ?, ?)
            """, (ilan_id, yetkinlik_id, min_seviye, zorunlu))
            flash("Yetkinlik ilana eklendi.", "success")
        except Exception as hata:
            flash(db.hata_mesaji(hata), "danger")
    return redirect(url_for("ilanlar.detay", ilan_id=ilan_id))


@bp.route("/<int:ilan_id>/yetkinlik/<int:yetkinlik_id>/sil", methods=["POST"])
def yetkinlik_sil(ilan_id, yetkinlik_id):
    db.calistir("DELETE FROM ilan_yetkinlikleri WHERE ilan_id = ? AND yetkinlik_id = ?",
                (ilan_id, yetkinlik_id))
    flash("Yetkinlik ilandan çıkarıldı.", "success")
    return redirect(url_for("ilanlar.detay", ilan_id=ilan_id))
