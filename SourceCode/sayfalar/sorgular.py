"""
sorgular.py
===========
SQL Sorgu Paneli. Database/02_Sorgular.sql dosyasını okuyup içindeki her
sorguyu numarası, adı, amacı, tekniği ve koduyla listeler; seçilen sorguyu
çalıştırıp sonucunu gösterir.

Neden dosyadan okuyoruz?
  Sorguların TEK kaynağı 02_Sorgular.sql dosyasıdır. Panel, SSMS ve rapor
  hep aynı kodu gösterir; dosyada bir sorgu düzeltilince panel de otomatik
  güncellenir.

Güvenlik ("kontrolsüz SQL çalıştırılmamalı" şartı):
  - Kullanıcı SQL yazamaz; sadece dosyadaki hazır sorgulardan birini seçer.
  - Sadece SELECT sorguları (S, A) ve View'lar (V) çalıştırılabilir.
    INSERT/UPDATE/DELETE örnekleri (D, U, X) yalnızca kod olarak gösterilir;
    bu işlemler yönetim ekranlarında yapılır.
  - Parametreli sorgularda (DECLARE @degisken) kullanıcının girdiği değer
    SQL metnine yazılmaz, "?" ile ayrıca gönderilir.
  - Sorgular db.sorgula() ile çalışır; bu fonksiyon commit yapmadığı için
    yanlışlıkla bir değişiklik olsa bile kaydedilmez.

Adresler:
  /sorgular            -> bütün sorguların listesi
  /sorgular/<kod>      -> sorgunun ayrıntısı, kodu ve (?calistir=1 ile) sonucu
"""

import re
import time
from pathlib import Path

from flask import Blueprint, abort, render_template, request

import db

bp = Blueprint("sorgular", __name__, url_prefix="/sorgular")

SORGU_DOSYASI = Path(db.PROJE_KLASORU) / "Database" / "02_Sorgular.sql"
GOSTERILECEK_EN_FAZLA_SATIR = 500

GRUPLAR = {
    "V": "View'lar",
    "S": "Temel sorgular",
    "A": "İleri düzey analizler",
    "D": "INSERT (ekleme) örnekleri",
    "U": "UPDATE (güncelleme) örnekleri",
    "X": "DELETE (silme) örnekleri",
}
CALISTIRILABILIR = {"V", "S", "A"}
ANAHTARLAR = ["Amaç", "Problem", "Teknik", "Mantık", "Not"]


# ---------------------------------------------------------------------------
# 02_Sorgular.sql DOSYASINI AYRIŞTIRMA
# ---------------------------------------------------------------------------
def _aciklamayi_ayristir(yorum):
    """'/* S01 | Ad  Amaç: ...  Teknik: ... */' bloğundan başlık ve alanları çıkarır."""
    satirlar = [s.strip() for s in yorum.splitlines()]
    bilgi, son_anahtar = {}, None
    for satir in satirlar:
        if not satir or set(satir) <= set("-#"):
            continue
        eslesme = re.match(r"^(" + "|".join(ANAHTARLAR) + r")\s*:\s*(.*)$", satir)
        if eslesme:
            son_anahtar = eslesme.group(1)
            bilgi[son_anahtar] = eslesme.group(2)
        elif son_anahtar:
            bilgi[son_anahtar] += " " + satir
    return bilgi


def sorgulari_oku():
    """Dosyadaki bütün numaralı sorguları sırayla döndürür."""
    metin = SORGU_DOSYASI.read_text(encoding="utf-8")
    yorumlar = list(re.finditer(r"/\*(.*?)\*/", metin, flags=re.S))
    sorgular = []
    for sira, yorum in enumerate(yorumlar):
        baslik = re.search(r"^\s*([VSADUX])(\d{1,2}) \| ([^\n]+)", yorum.group(1), flags=re.M)
        if not baslik:
            continue
        # Sorgu kodu: bu yorumun bitişinden bir sonraki yoruma kadar olan kısım
        bitis = yorumlar[sira + 1].start() if sira + 1 < len(yorumlar) else len(metin)
        kod = metin[yorum.end():bitis]
        kod = kod.split("-- Kontrol")[0]                                  # DML bölümündeki kontrol sorgularını alma
        kod = re.sub(r"^\s*GO\s*$", "", kod, flags=re.M).strip()

        # Parametreler: "DECLARE @ilan_id INT = 114;" satırları
        parametreler = []
        for p in re.finditer(r"DECLARE\s+@(\w+)\s+(\w+)\s*=\s*([^;]+);", kod):
            parametreler.append({"ad": p.group(1), "tur": p.group(2).upper(), "varsayilan": p.group(3).strip()})
        calisacak_kod = re.sub(r"DECLARE\s+@\w+\s+\w+\s*=\s*[^;]+;\s*", "", kod).strip()

        harf = baslik.group(1)
        sorgular.append({
            "kod": harf + baslik.group(2),
            "grup": harf,
            "ad": baslik.group(3).strip(),
            "bilgi": _aciklamayi_ayristir(yorum.group(1)),
            "sql": kod,
            "calisacak_sql": calisacak_kod,
            "parametreler": parametreler,
            "calistirilabilir": harf in CALISTIRILABILIR,
        })
    return sorgular


def _calistir(sorgu, girilen):
    """Sorguyu çalıştırır; parametreleri "?" yer tutucularıyla güvenli şekilde gönderir."""
    if sorgu["grup"] == "V":
        sql, parametreler = f"SELECT TOP {GOSTERILECEK_EN_FAZLA_SATIR} * FROM {sorgu['ad']}", []
    else:
        sql, parametreler = sorgu["calisacak_sql"], []
        # @degisken geçtiği her yer için "?" koy ve değeri sırasıyla listeye ekle
        desen = r"@(" + "|".join(p["ad"] for p in sorgu["parametreler"]) + r")\b" if sorgu["parametreler"] else None
        if desen:
            def yer_tutucu(eslesme):
                deger = girilen[eslesme.group(1)]
                parametreler.append(deger)
                return "?"
            sql = re.sub(desen, yer_tutucu, sql)
        sql = sql.rstrip().rstrip(";")
    baslangic = time.perf_counter()
    satirlar = db.sorgula(sql, parametreler)
    sure_ms = (time.perf_counter() - baslangic) * 1000
    return satirlar, sure_ms


# ---------------------------------------------------------------------------
# SAYFALAR
# ---------------------------------------------------------------------------
@bp.route("/")
def liste():
    sorgular = sorgulari_oku()
    gruplu = [(harf, ad, [s for s in sorgular if s["grup"] == harf]) for harf, ad in GRUPLAR.items()]
    return render_template("sorgular/liste.html", gruplu=gruplu, toplam=len(sorgular),
                           dosya=SORGU_DOSYASI.name)


@bp.route("/<kod>")
def detay(kod):
    sorgular = sorgulari_oku()
    sorgu = next((s for s in sorgular if s["kod"] == kod.upper()), None)
    if not sorgu:
        abort(404)
    sira = sorgular.index(sorgu)
    onceki = sorgular[sira - 1]["kod"] if sira > 0 else None
    sonraki = sorgular[sira + 1]["kod"] if sira + 1 < len(sorgular) else None

    # Parametre değerleri: formdan gelen ya da dosyadaki varsayılan değer
    girilen, hata = {}, None
    for p in sorgu["parametreler"]:
        deger = request.args.get(p["ad"], p["varsayilan"]).strip()
        if p["tur"] in ("INT", "SMALLINT", "TINYINT", "BIGINT"):
            if not re.fullmatch(r"-?\d+", deger):
                hata = f"@{p['ad']} bir tam sayı olmalı."
            else:
                deger = int(deger)
        girilen[p["ad"]] = deger

    sonuc = None
    if request.args.get("calistir") and sorgu["calistirilabilir"] and not hata:
        try:
            satirlar, sure_ms = _calistir(sorgu, girilen)
            sutunlar = list(satirlar[0].keys()) if satirlar else []
            sonuc = {"sutunlar": sutunlar, "satirlar": satirlar[:GOSTERILECEK_EN_FAZLA_SATIR],
                     "sayi": len(satirlar), "sure_ms": sure_ms}
        except Exception as e:
            hata = db.hata_mesaji(e)

    return render_template("sorgular/detay.html", s=sorgu, girilen=girilen, sonuc=sonuc, hata=hata,
                           onceki=onceki, sonraki=sonraki, grup_adi=GRUPLAR[sorgu["grup"]],
                           en_fazla=GOSTERILECEK_EN_FAZLA_SATIR)
