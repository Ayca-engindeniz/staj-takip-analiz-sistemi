"""
basvurular.py
=============
Başvuru ekranları: listeleme ve filtreleme, yeni başvuru, kabul, red, silme.

Staj süreci:
  Öğrenci başvurur (beklemede) -> kabul edilirse staj kaydı OTOMATİK oluşur
                               -> reddedilirse süreç biter

Adresler:
  /basvurular                -> liste
  /basvurular/yeni           -> yeni başvuru (?ilan_id=..., ?ogrenci_no=... ile önceden doldurulabilir)
  /basvurular/<id>/kabul     -> kabul et + staj oluştur (POST)
  /basvurular/<id>/red       -> reddet (POST)
  /basvurular/<id>/sil       -> sil (POST)

Bu ekranda uygulanan iş kuralları:
  - Aynı öğrenci aynı ilana iki kez başvuramaz              (veritabanı: UQ_basvurular_ogrenci_ilan)
  - Kapalı veya son başvuru tarihi geçmiş ilana başvurulamaz (uygulama kontrolü)
  - Sadece aktif öğrenciler başvurabilir                     (uygulama kontrolü)
  - Kontenjanı dolan ilanda yeni kabul yapılamaz             (uygulama kontrolü)
  - Öğrenci aynı tarihlerde iki staj yapamaz                 (uygulama kontrolü)
  - Sadece "beklemede" olan başvuru kabul/red edilebilir     (uygulama kontrolü)
  - Staj en az 20 iş günü olmalı                             (veritabanı: CK_stajlar_is_gunu)
  - Stajı oluşmuş başvuru silinemez                          (veritabanı: FK_stajlar_basvurular)
"""

from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for

import db
from sayfalar.yardimci import Sayfalama, bos_ise_none, is_gunu_say, sayiya_cevir, tarihe_cevir

bp = Blueprint("basvurular", __name__, url_prefix="/basvurular")

DURUMLAR = ["beklemede", "kabul", "red", "geri çekildi"]
SIRALAMALAR = {
    "yeni": "basvuru_tarihi DESC",
    "eski": "basvuru_tarihi",
    "gno": "gno DESC",
    "ogrenci": "ogrenci_adi",
}


def geri_don(varsayilan):
    """İşlemden sonra kullanıcıyı geldiği sayfaya geri gönderir."""
    return redirect(request.form.get("geri") or varsayilan)


# ---------------------------------------------------------------------------
# LİSTELEME (vw_basvuru_detay View'ı üzerinden)
# ---------------------------------------------------------------------------
@bp.route("/")
def liste():
    f = {
        "arama": bos_ise_none(request.args.get("arama")),
        "durum": bos_ise_none(request.args.get("durum")),
        "bolum_id": sayiya_cevir(request.args.get("bolum_id")),
        "sektor": bos_ise_none(request.args.get("sektor")),
        "staj_turu": bos_ise_none(request.args.get("staj_turu")),
        "tarih_bas": tarihe_cevir(request.args.get("tarih_bas")),
        "tarih_bit": tarihe_cevir(request.args.get("tarih_bit")),
        "sirala": request.args.get("sirala", "yeni"),
    }

    kosullar, parametreler = [], []
    if f["arama"]:
        kosullar.append("(ogrenci_no LIKE ? OR ogrenci_adi LIKE ? OR firma_adi LIKE ? OR baslik LIKE ?)")
        parametreler += [f"%{f['arama']}%"] * 4
    if f["bolum_id"]:
        kosullar.append("bolum_id = ?")
        parametreler.append(f["bolum_id"])
    if f["sektor"]:
        kosullar.append("sektor_adi = ?")
        parametreler.append(f["sektor"])
    if f["staj_turu"]:
        kosullar.append("staj_turu = ?")
        parametreler.append(f["staj_turu"])
    if f["tarih_bas"]:
        kosullar.append("CAST(basvuru_tarihi AS DATE) >= ?")
        parametreler.append(f["tarih_bas"])
    if f["tarih_bit"]:
        kosullar.append("CAST(basvuru_tarihi AS DATE) <= ?")
        parametreler.append(f["tarih_bit"])
    # Üstteki özet kartları durum filtresinden bağımsızdır (diğer filtreleri dikkate alır)
    ozet_where = ("WHERE " + " AND ".join(kosullar)) if kosullar else ""
    ozet_parametreler = list(parametreler)
    if f["durum"]:
        kosullar.append("basvuru_durumu = ?")
        parametreler.append(f["durum"])
    where = ("WHERE " + " AND ".join(kosullar)) if kosullar else ""
    order_by = SIRALAMALAR.get(f["sirala"], SIRALAMALAR["yeni"])

    toplam = db.tek_deger(f"SELECT COUNT(*) FROM vw_basvuru_detay {where}", parametreler)
    sayfalama = Sayfalama(sayiya_cevir(request.args.get("sayfa")) or 1, toplam)
    basvurular = db.sorgula(f"""
        SELECT basvuru_id, basvuru_tarihi, basvuru_durumu, ogrenci_id, ogrenci_no, ogrenci_adi,
               bolum_adi, gno, ilan_id, baslik, firma_id, firma_adi, staj_turu
        FROM vw_basvuru_detay
        {where}
        ORDER BY {order_by}, basvuru_id DESC
        OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
    """, parametreler + [sayfalama.atla, sayfalama.boyut])

    # Üstteki özet: başvuruların durumlara göre dağılımı
    ozet = {r["basvuru_durumu"]: r["sayi"] for r in db.sorgula(f"""
        SELECT basvuru_durumu, COUNT(*) AS sayi FROM vw_basvuru_detay {ozet_where} GROUP BY basvuru_durumu
    """, ozet_parametreler)}

    return render_template(
        "basvurular/liste.html", basvurular=basvurular, f=f, sayfalama=sayfalama, ozet=ozet,
        durumlar=DURUMLAR,
        bolumler=db.sorgula("SELECT bolum_id, bolum_adi FROM bolumler ORDER BY bolum_adi"),
        sektorler=[r["sektor_adi"] for r in db.sorgula("SELECT sektor_adi FROM sektorler ORDER BY sektor_adi")])


# ---------------------------------------------------------------------------
# YENİ BAŞVURU
# ---------------------------------------------------------------------------
def acik_ilanlar():
    return db.sorgula("""
        SELECT i.ilan_id, i.baslik, f.firma_adi, i.son_basvuru_tarihi
        FROM ilanlar i INNER JOIN firmalar f ON f.firma_id = i.firma_id
        WHERE i.durum = N'açık' AND i.son_basvuru_tarihi >= CAST(GETDATE() AS DATE)
        ORDER BY i.son_basvuru_tarihi
    """)


@bp.route("/yeni", methods=["GET", "POST"])
def yeni():
    v = {"ogrenci_no": bos_ise_none(request.values.get("ogrenci_no")),
         "ilan_id": sayiya_cevir(request.values.get("ilan_id")),
         "on_yazi": bos_ise_none(request.values.get("on_yazi"))}

    if request.method == "POST":
        ogrenci = db.sorgula("SELECT ogrenci_id, ad, soyad, durum FROM ogrenciler WHERE ogrenci_no = ?",
                             (v["ogrenci_no"] or "",))
        ilan = db.sorgula("SELECT ilan_id, baslik, durum, son_basvuru_tarihi FROM ilanlar WHERE ilan_id = ?",
                          (v["ilan_id"] or 0,))
        if not v["ogrenci_no"] or not v["ilan_id"]:
            flash("Lütfen öğrenci numarasını yazın ve bir ilan seçin.", "warning")
        elif not ogrenci:
            flash("Bu numarayla kayıtlı öğrenci bulunamadı.", "warning")
        elif ogrenci[0]["durum"] != "aktif":
            flash(f"Sadece aktif öğrenciler başvurabilir (bu öğrencinin durumu: {ogrenci[0]['durum']}).", "danger")
        elif not ilan:
            flash("Seçilen ilan bulunamadı.", "warning")
        elif ilan[0]["durum"] != "açık" or ilan[0]["son_basvuru_tarihi"] < date.today():
            flash("Bu ilanın başvuru süresi dolmuş; kapalı ilana başvuru yapılamaz.", "danger")
        else:
            try:
                # basvuru_tarihi ve durum ('beklemede') veritabanındaki DEFAULT değerlerle dolar
                db.calistir("INSERT INTO basvurular (ogrenci_id, ilan_id, on_yazi) VALUES (?, ?, ?)",
                            (ogrenci[0]["ogrenci_id"], v["ilan_id"], v["on_yazi"]))
                flash(f"{ogrenci[0]['ad']} {ogrenci[0]['soyad']} adına başvuru yapıldı.", "success")
                return redirect(url_for("ilanlar.detay", ilan_id=v["ilan_id"]))
            except Exception as hata:
                flash(db.hata_mesaji(hata), "danger")

    return render_template("basvurular/form.html", v=v, ilanlar=acik_ilanlar())


# ---------------------------------------------------------------------------
# KABUL: başvuruyu kabul et ve staj kaydını oluştur (tek transaction)
# ---------------------------------------------------------------------------
@bp.route("/<int:basvuru_id>/kabul", methods=["POST"])
def kabul(basvuru_id):
    kayit = db.sorgula("""
        SELECT b.basvuru_id, b.durum, b.ilan_id, b.ogrenci_id, o.bolum_id,
               i.kontenjan, i.baslangic_tarihi, i.bitis_tarihi
        FROM basvurular b
            INNER JOIN ogrenciler o ON o.ogrenci_id = b.ogrenci_id
            INNER JOIN ilanlar    i ON i.ilan_id    = b.ilan_id
        WHERE b.basvuru_id = ?
    """, (basvuru_id,))
    if not kayit:
        flash("Başvuru bulunamadı.", "warning")
        return geri_don(url_for("basvurular.liste"))
    b = kayit[0]

    # İş kuralı 1: sadece bekleyen başvuru kabul edilebilir
    if b["durum"] != "beklemede":
        flash(f"Bu başvuru zaten sonuçlanmış (durum: {b['durum']}).", "warning")
        return geri_don(url_for("basvurular.liste"))

    # İş kuralı 2: kontenjan dolduysa kabul yapılamaz
    kabul_sayisi = db.tek_deger("SELECT COUNT(*) FROM basvurular WHERE ilan_id = ? AND durum = N'kabul'",
                                (b["ilan_id"],))
    if kabul_sayisi >= b["kontenjan"]:
        flash(f"İlanın kontenjanı dolu ({kabul_sayisi}/{b['kontenjan']}); yeni kabul yapılamaz.", "danger")
        return geri_don(url_for("basvurular.liste"))

    # İş kuralı 3: öğrencinin bu tarihlerle çakışan başka bir stajı olamaz
    cakisan = db.tek_deger("""
        SELECT COUNT(*)
        FROM stajlar s INNER JOIN basvurular x ON x.basvuru_id = s.basvuru_id
        WHERE x.ogrenci_id = ? AND s.durum <> N'iptal'
          AND s.baslangic_tarihi <= ? AND s.bitis_tarihi >= ?
    """, (b["ogrenci_id"], b["bitis_tarihi"], b["baslangic_tarihi"]))
    if cakisan:
        flash("Öğrencinin bu tarihlerle çakışan başka bir stajı var; kabul edilemez.", "danger")
        return geri_don(url_for("basvurular.liste"))

    # Danışman: öğrencinin bölümünün staj koordinatörü
    danisman_id = db.tek_deger("""
        SELECT COALESCE(b.koordinator_id,
                        (SELECT MIN(a.akademisyen_id) FROM akademisyenler a WHERE a.bolum_id = b.bolum_id))
        FROM bolumler b WHERE b.bolum_id = ?
    """, (b["bolum_id"],))
    is_gunu = is_gunu_say(b["baslangic_tarihi"], b["bitis_tarihi"])

    try:
        # İki işlem birlikte: ya ikisi de olur ya hiçbiri (transaction)
        db.islem([
            ("UPDATE basvurular SET durum = N'kabul', sonuc_tarihi = SYSDATETIME() WHERE basvuru_id = ?",
             (basvuru_id,)),
            ("""INSERT INTO stajlar (basvuru_id, danisman_id, baslangic_tarihi, bitis_tarihi, is_gunu)
                VALUES (?, ?, ?, ?, ?)""",
             (basvuru_id, danisman_id, b["baslangic_tarihi"], b["bitis_tarihi"], is_gunu)),
        ])
        flash(f"Başvuru kabul edildi ve {is_gunu} iş günlük staj kaydı oluşturuldu.", "success")
    except Exception as hata:
        flash(db.hata_mesaji(hata), "danger")
    return geri_don(url_for("basvurular.liste"))


@bp.route("/<int:basvuru_id>/red", methods=["POST"])
def red(basvuru_id):
    etkilenen = db.calistir("""
        UPDATE basvurular SET durum = N'red', sonuc_tarihi = SYSDATETIME()
        WHERE basvuru_id = ? AND durum = N'beklemede'
    """, (basvuru_id,))
    if etkilenen:
        flash("Başvuru reddedildi.", "success")
    else:
        flash("Sadece beklemedeki başvurular reddedilebilir.", "warning")
    return geri_don(url_for("basvurular.liste"))


@bp.route("/<int:basvuru_id>/sil", methods=["POST"])
def sil(basvuru_id):
    try:
        if db.calistir("DELETE FROM basvurular WHERE basvuru_id = ?", (basvuru_id,)):
            flash("Başvuru silindi.", "success")
    except Exception as hata:
        flash(db.hata_mesaji(hata), "danger")
    return geri_don(url_for("basvurular.liste"))
