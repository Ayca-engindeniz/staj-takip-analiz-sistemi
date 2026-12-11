"""
app.py
======
Staj Takip ve Analiz Sistemi - web uygulamasının giriş noktası.

Çalıştırma (proje klasöründeyken):
    python SourceCode/app.py
Sonra tarayıcıda açın:  http://127.0.0.1:5000

Flask nasıl çalışır?
  - @app.route("/adres") ile işaretlenen her fonksiyon bir sayfadır.
  - Fonksiyon veritabanından veriyi alır, render_template ile bir HTML
    şablonuna (templates/ klasörü) gönderir ve tarayıcıya sayfa döner.
"""

import os

from flask import Flask, render_template, request

import db
from sayfalar import basvurular, dashboard, firmalar, ilanlar, ogrenciler, sorgular, stajlar

app = Flask(__name__)
# Flash mesajları (ör. "Kayıt eklendi") için gerekli gizli anahtar
app.secret_key = os.getenv("FLASK_GIZLI_ANAHTAR", "gelistirme-icin-gizli-anahtar")

# Sayfa gruplarını (Blueprint) uygulamaya ekle
app.register_blueprint(ogrenciler.bp)
app.register_blueprint(firmalar.bp)
app.register_blueprint(ilanlar.bp)
app.register_blueprint(basvurular.bp)
app.register_blueprint(stajlar.bp)
app.register_blueprint(sorgular.bp)

# Üst menüde görünecek sayfalar: (fonksiyon adı, başlık, ikon)
# Henüz yazılmamış sayfalar menüde otomatik olarak gizlenir.
MENU = [
    ("anasayfa", "Dashboard", "bi-speedometer2"),
    ("ogrenciler.liste", "Öğrenciler", "bi-mortarboard"),
    ("firmalar.liste", "Firmalar", "bi-building"),
    ("ilanlar.liste", "İlanlar", "bi-megaphone"),
    ("basvurular.liste", "Başvurular", "bi-send"),
    ("stajlar.liste", "Stajlar", "bi-briefcase"),
    ("sorgular.liste", "SQL Sorguları", "bi-code-square"),
]


@app.context_processor
def menuyu_sablonlara_gonder():
    """Her sayfa şablonuna 'menu' değişkenini otomatik ekler."""
    return {"menu": [m for m in MENU if m[0] in app.view_functions]}


@app.route("/")
def anasayfa():
    """Ana sayfa = Dashboard (KPI kartları ve grafikler). Veri sayfalar/dashboard.py'den gelir."""
    return render_template("anasayfa.html", veritabani=db.VERITABANI,
                           **dashboard.dashboard_verisi(request.args))


@app.errorhandler(Exception)
def hata_sayfasi(hata):
    """Beklenmeyen bir hata olursa (ör. veritabanına bağlanılamazsa) anlaşılır bir sayfa göster."""
    if getattr(hata, "code", None) == 404:
        return render_template("hata.html", baslik="Sayfa bulunamadı",
                               mesaj="Aradığınız sayfa mevcut değil."), 404
    app.logger.exception(hata)
    return render_template("hata.html", baslik="Bir hata oluştu",
                           mesaj=db.hata_mesaji(hata)), 500


if __name__ == "__main__":
    # debug=True: kodu değiştirip kaydedince sunucu kendini yeniden başlatır
    app.run(debug=True)
