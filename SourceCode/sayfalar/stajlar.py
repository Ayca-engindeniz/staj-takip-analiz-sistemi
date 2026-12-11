"""
stajlar.py
==========
Staj ekranları: listeleme ve filtreleme, detay, durum güncelleme,
değerlendirme girme/güncelleme ve silme.
Stajlar elle eklenmez; başvuru kabul edildiğinde otomatik oluşur (basvurular.py).

Adresler:
  /stajlar                      -> liste
  /stajlar/<id>                 -> detay + değerlendirme formu
  /stajlar/<id>/durum           -> durumu değiştir (POST)
  /stajlar/<id>/degerlendirme   -> değerlendirmeyi kaydet (POST)
  /stajlar/<id>/sil             -> sil (POST)

Bu ekranda uygulanan iş kuralları:
  - Sadece tamamlanmış staj değerlendirilebilir                (uygulama kontrolü)
  - Puanlar 0-100, memnuniyet 1-5 arasında olmalı               (veritabanı: CHECK kısıtları)
  - Firma ve danışman puanı ortalaması 60 ve üzeriyse "geçti"   (uygulama kuralı)
  - Bir stajın yalnızca bir değerlendirmesi olabilir            (veritabanı: UQ_staj_degerlendirmeleri_staj)
  - Değerlendirmesi olan staj silinemez                         (veritabanı: FK_staj_degerlendirmeleri_stajlar)
"""

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

import db
from sayfalar.yardimci import Sayfalama, bos_ise_none, sayiya_cevir, tarihe_cevir

bp = Blueprint("stajlar", __name__, url_prefix="/stajlar")

DURUMLAR = ["devam ediyor", "tamamlandı", "iptal"]
GECME_NOTU = 60
SIRALAMALAR = {
    "yeni": "baslangic_tarihi DESC",
    "eski": "baslangic_tarihi",
    "puan": "genel_puan DESC",
    "ogrenci": "ogrenci_adi",
}


# ---------------------------------------------------------------------------
# LİSTELEME (vw_staj_ozet View'ı üzerinden)
# ---------------------------------------------------------------------------
@bp.route("/")
def liste():
    f = {
        "arama": bos_ise_none(request.args.get("arama")),
        "bolum": bos_ise_none(request.args.get("bolum")),
        "sektor": bos_ise_none(request.args.get("sektor")),
        "durum": bos_ise_none(request.args.get("durum")),
        "sonuc": bos_ise_none(request.args.get("sonuc")),
        "puan_min": sayiya_cevir(request.args.get("puan_min"), float),
        "tarih_bas": tarihe_cevir(request.args.get("tarih_bas")),
        "tarih_bit": tarihe_cevir(request.args.get("tarih_bit")),
        "sirala": request.args.get("sirala", "yeni"),
    }

    kosullar, parametreler = [], []
    if f["arama"]:
        kosullar.append("(ogrenci_no LIKE ? OR ogrenci_adi LIKE ? OR firma_adi LIKE ? OR danisman LIKE ?)")
        parametreler += [f"%{f['arama']}%"] * 4
    if f["bolum"]:
        kosullar.append("bolum_adi = ?")
        parametreler.append(f["bolum"])
    if f["sektor"]:
        kosullar.append("sektor_adi = ?")
        parametreler.append(f["sektor"])
    if f["durum"]:
        kosullar.append("staj_durumu = ?")
        parametreler.append(f["durum"])
    if f["sonuc"] == "bekliyor":
        kosullar.append("sonuc IS NULL AND staj_durumu = N'tamamlandı'")
    elif f["sonuc"]:
        kosullar.append("sonuc = ?")
        parametreler.append(f["sonuc"])
    if f["puan_min"] is not None:
        kosullar.append("genel_puan >= ?")
        parametreler.append(f["puan_min"])
    if f["tarih_bas"]:
        kosullar.append("baslangic_tarihi >= ?")
        parametreler.append(f["tarih_bas"])
    if f["tarih_bit"]:
        kosullar.append("baslangic_tarihi <= ?")
        parametreler.append(f["tarih_bit"])
    where = ("WHERE " + " AND ".join(kosullar)) if kosullar else ""
    order_by = SIRALAMALAR.get(f["sirala"], SIRALAMALAR["yeni"])

    toplam = db.tek_deger(f"SELECT COUNT(*) FROM vw_staj_ozet {where}", parametreler)
    sayfalama = Sayfalama(sayiya_cevir(request.args.get("sayfa")) or 1, toplam)
    stajlar = db.sorgula(f"""
        SELECT staj_id, ogrenci_id, ogrenci_no, ogrenci_adi, bolum_adi, firma_id, firma_adi,
               baslik, baslangic_tarihi, bitis_tarihi, is_gunu, staj_durumu, genel_puan, sonuc
        FROM vw_staj_ozet
        {where}
        ORDER BY {order_by}, staj_id DESC
        OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
    """, parametreler + [sayfalama.atla, sayfalama.boyut])

    return render_template(
        "stajlar/liste.html", stajlar=stajlar, f=f, sayfalama=sayfalama, durumlar=DURUMLAR,
        bolumler=[r["bolum_adi"] for r in db.sorgula("SELECT bolum_adi FROM bolumler ORDER BY bolum_adi")],
        sektorler=[r["sektor_adi"] for r in db.sorgula("SELECT sektor_adi FROM sektorler ORDER BY sektor_adi")])


# ---------------------------------------------------------------------------
# DETAY
# ---------------------------------------------------------------------------
@bp.route("/<int:staj_id>")
def detay(staj_id):
    staj = db.sorgula("SELECT * FROM vw_staj_ozet WHERE staj_id = ?", (staj_id,))
    if not staj:
        abort(404)
    degerlendirme = db.sorgula("SELECT * FROM staj_degerlendirmeleri WHERE staj_id = ?", (staj_id,))
    return render_template("stajlar/detay.html", s=staj[0], durumlar=DURUMLAR, gecme_notu=GECME_NOTU,
                           d=degerlendirme[0] if degerlendirme else None)


@bp.route("/<int:staj_id>/durum", methods=["POST"])
def durum(staj_id):
    yeni_durum = request.form.get("durum")
    try:
        db.calistir("UPDATE stajlar SET durum = ? WHERE staj_id = ?", (yeni_durum, staj_id))
        flash(f"Staj durumu '{yeni_durum}' olarak güncellendi.", "success")
    except Exception as hata:
        flash(db.hata_mesaji(hata), "danger")
    return redirect(url_for("stajlar.detay", staj_id=staj_id))


# ---------------------------------------------------------------------------
# DEĞERLENDİRME: yoksa ekle (INSERT), varsa güncelle (UPDATE)
# ---------------------------------------------------------------------------
@bp.route("/<int:staj_id>/degerlendirme", methods=["POST"])
def degerlendirme(staj_id):
    staj_durumu = db.tek_deger("SELECT durum FROM stajlar WHERE staj_id = ?", (staj_id,))
    if staj_durumu != "tamamlandı":
        flash("Sadece tamamlanmış stajlar değerlendirilebilir. Önce staj durumunu 'tamamlandı' yapın.", "danger")
        return redirect(url_for("stajlar.detay", staj_id=staj_id))

    firma = sayiya_cevir(request.form.get("firma_puani"))
    akademisyen = sayiya_cevir(request.form.get("akademisyen_puani"))
    memnuniyet = sayiya_cevir(request.form.get("ogrenci_memnuniyeti"))
    aciklama = bos_ise_none(request.form.get("aciklama"))
    if firma is None:
        flash("Firma puanı zorunludur ve sayı olmalıdır.", "warning")
        return redirect(url_for("stajlar.detay", staj_id=staj_id))

    # Sonuç kuralı: danışman puanı girilmişse ortalamaya göre geçti/kaldı; girilmemişse sonuç bekler
    sonuc = None
    if akademisyen is not None:
        sonuc = "geçti" if (firma + akademisyen) / 2 >= GECME_NOTU else "kaldı"

    try:
        var_mi = db.tek_deger("SELECT COUNT(*) FROM staj_degerlendirmeleri WHERE staj_id = ?", (staj_id,))
        if var_mi:
            db.calistir("""
                UPDATE staj_degerlendirmeleri
                SET firma_puani = ?, akademisyen_puani = ?, ogrenci_memnuniyeti = ?,
                    sonuc = ?, aciklama = ?, degerlendirme_tarihi = CAST(GETDATE() AS DATE)
                WHERE staj_id = ?
            """, (firma, akademisyen, memnuniyet, sonuc, aciklama, staj_id))
        else:
            db.calistir("""
                INSERT INTO staj_degerlendirmeleri
                    (staj_id, firma_puani, akademisyen_puani, ogrenci_memnuniyeti, sonuc, aciklama)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (staj_id, firma, akademisyen, memnuniyet, sonuc, aciklama))
        mesaj = f"Değerlendirme kaydedildi. Sonuç: {sonuc}." if sonuc else \
                "Değerlendirme kaydedildi. Danışman puanı girilince sonuç hesaplanacak."
        flash(mesaj, "success")
    except Exception as hata:
        flash(db.hata_mesaji(hata), "danger")
    return redirect(url_for("stajlar.detay", staj_id=staj_id))


@bp.route("/<int:staj_id>/sil", methods=["POST"])
def sil(staj_id):
    try:
        if db.calistir("DELETE FROM stajlar WHERE staj_id = ?", (staj_id,)):
            flash("Staj kaydı silindi. (Başvuru 'kabul' durumunda kalır.)", "success")
        return redirect(url_for("stajlar.liste"))
    except Exception as hata:
        flash(db.hata_mesaji(hata), "danger")
        return redirect(url_for("stajlar.detay", staj_id=staj_id))
