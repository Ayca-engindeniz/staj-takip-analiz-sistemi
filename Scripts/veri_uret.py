"""
veri_uret.py
============
Staj Takip ve Analiz Sistemi için gerçekçi (sentetik) veri üretir ve
Data/ klasörüne her tablo için bir CSV dosyası yazar.

Çalıştırma (proje klasöründeyken):
    python Scripts/veri_uret.py

Veri kaynakları:
  - Gerçek açık veri : Türkiye'nin 81 ili, plaka kodları ve coğrafi bölgeleri.
  - Sentetik veri    : Öğrenci, akademisyen, firma, ilan, başvuru, staj ve
                       değerlendirme kayıtları Faker kütüphanesiyle üretilir.
                       Gerçek kişilere ait hiçbir bilgi kullanılmaz.

Veriyi "gerçekçi" yapan kurallar:
  - Öğrenciler çoğunlukla kendi bölümüne uygun ilanlara başvurur.
  - Kabul edilme şansı; yetkinlik uyumu, GNO ve bölüm uyumuna bağlıdır.
  - Firmalar çoğunlukla büyük şehirlerdedir (İstanbul, Ankara, İzmir...).
  - Yaz stajı ilanları bahar aylarında yayınlanır, staj yazın yapılır.
  - Her firmanın gizli bir "kalite" puanı vardır; öğrenci memnuniyeti buna bağlıdır.

Temizleme adımını gösterebilmek için CSV'lere bilerek az sayıda "kirli" kayıt
eklenir (tekrarlanan satırlar, fazla boşluklar, farklı telefon biçimleri,
hatalı çalışan sayısı). Bunlar veri_aktar.py tarafından temizlenir.
"""

import csv
import random
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path

from faker import Faker

# ---------------------------------------------------------------------------
# GENEL AYARLAR
# ---------------------------------------------------------------------------
TOHUM = 2026                      # Aynı tohum = her çalıştırmada aynı veri
REFERANS_TARIH = date(2026, 12, 11)  # "Bugün" kabul edilen tarih
OGRENCI_SAYISI = 620
FIRMA_SAYISI = 120
ILAN_SAYISI = 350

random.seed(TOHUM)
fake = Faker("tr_TR")
Faker.seed(TOHUM)

PROJE_KLASORU = Path(__file__).resolve().parent.parent
DATA_KLASORU = PROJE_KLASORU / "Data"
DATA_KLASORU.mkdir(exist_ok=True)


# ---------------------------------------------------------------------------
# SABİT (GERÇEK) VERİLER
# ---------------------------------------------------------------------------
# Türkiye'nin 81 ili: (plaka kodu, il adı, coğrafi bölge)
SEHIRLER = [
    (1, "Adana", "Akdeniz"), (2, "Adıyaman", "Güneydoğu Anadolu"),
    (3, "Afyonkarahisar", "Ege"), (4, "Ağrı", "Doğu Anadolu"),
    (5, "Amasya", "Karadeniz"), (6, "Ankara", "İç Anadolu"),
    (7, "Antalya", "Akdeniz"), (8, "Artvin", "Karadeniz"),
    (9, "Aydın", "Ege"), (10, "Balıkesir", "Marmara"),
    (11, "Bilecik", "Marmara"), (12, "Bingöl", "Doğu Anadolu"),
    (13, "Bitlis", "Doğu Anadolu"), (14, "Bolu", "Karadeniz"),
    (15, "Burdur", "Akdeniz"), (16, "Bursa", "Marmara"),
    (17, "Çanakkale", "Marmara"), (18, "Çankırı", "İç Anadolu"),
    (19, "Çorum", "Karadeniz"), (20, "Denizli", "Ege"),
    (21, "Diyarbakır", "Güneydoğu Anadolu"), (22, "Edirne", "Marmara"),
    (23, "Elazığ", "Doğu Anadolu"), (24, "Erzincan", "Doğu Anadolu"),
    (25, "Erzurum", "Doğu Anadolu"), (26, "Eskişehir", "İç Anadolu"),
    (27, "Gaziantep", "Güneydoğu Anadolu"), (28, "Giresun", "Karadeniz"),
    (29, "Gümüşhane", "Karadeniz"), (30, "Hakkari", "Doğu Anadolu"),
    (31, "Hatay", "Akdeniz"), (32, "Isparta", "Akdeniz"),
    (33, "Mersin", "Akdeniz"), (34, "İstanbul", "Marmara"),
    (35, "İzmir", "Ege"), (36, "Kars", "Doğu Anadolu"),
    (37, "Kastamonu", "Karadeniz"), (38, "Kayseri", "İç Anadolu"),
    (39, "Kırklareli", "Marmara"), (40, "Kırşehir", "İç Anadolu"),
    (41, "Kocaeli", "Marmara"), (42, "Konya", "İç Anadolu"),
    (43, "Kütahya", "Ege"), (44, "Malatya", "Doğu Anadolu"),
    (45, "Manisa", "Ege"), (46, "Kahramanmaraş", "Akdeniz"),
    (47, "Mardin", "Güneydoğu Anadolu"), (48, "Muğla", "Ege"),
    (49, "Muş", "Doğu Anadolu"), (50, "Nevşehir", "İç Anadolu"),
    (51, "Niğde", "İç Anadolu"), (52, "Ordu", "Karadeniz"),
    (53, "Rize", "Karadeniz"), (54, "Sakarya", "Marmara"),
    (55, "Samsun", "Karadeniz"), (56, "Siirt", "Güneydoğu Anadolu"),
    (57, "Sinop", "Karadeniz"), (58, "Sivas", "İç Anadolu"),
    (59, "Tekirdağ", "Marmara"), (60, "Tokat", "Karadeniz"),
    (61, "Trabzon", "Karadeniz"), (62, "Tunceli", "Doğu Anadolu"),
    (63, "Şanlıurfa", "Güneydoğu Anadolu"), (64, "Uşak", "Ege"),
    (65, "Van", "Doğu Anadolu"), (66, "Yozgat", "İç Anadolu"),
    (67, "Zonguldak", "Karadeniz"), (68, "Aksaray", "İç Anadolu"),
    (69, "Bayburt", "Karadeniz"), (70, "Karaman", "İç Anadolu"),
    (71, "Kırıkkale", "İç Anadolu"), (72, "Batman", "Güneydoğu Anadolu"),
    (73, "Şırnak", "Güneydoğu Anadolu"), (74, "Bartın", "Karadeniz"),
    (75, "Ardahan", "Doğu Anadolu"), (76, "Iğdır", "Doğu Anadolu"),
    (77, "Yalova", "Marmara"), (78, "Karabük", "Karadeniz"),
    (79, "Kilis", "Güneydoğu Anadolu"), (80, "Osmaniye", "Akdeniz"),
    (81, "Düzce", "Karadeniz"),
]

# Firmaların hangi şehirlerde olacağının ağırlıkları (verilmeyen iller: 0.2)
SEHIR_AGIRLIKLARI = {
    34: 40, 6: 15, 35: 10, 16: 6, 41: 6, 26: 3, 7: 3, 42: 3, 54: 2, 38: 2,
    27: 2, 1: 1.5, 33: 1.5, 55: 1.5, 59: 1.5, 61: 1, 20: 1, 45: 1,
}

# Fakülteler -> (bölüm adı, öğrenci no'daki bölüm kodu, zorunlu staj günü, öğrenci sayısı ağırlığı)
FAKULTELER = [
    ("Mühendislik Fakültesi", [
        ("Bilgisayar Mühendisliği", "104", 40, 90),
        ("Elektrik-Elektronik Mühendisliği", "105", 40, 70),
        ("Makine Mühendisliği", "106", 40, 70),
        ("İnşaat Mühendisliği", "107", 40, 60),
        ("Endüstri Mühendisliği", "108", 40, 60),
    ]),
    ("İktisadi ve İdari Bilimler Fakültesi", [
        ("İşletme", "201", 20, 70),
        ("İktisat", "202", 20, 50),
    ]),
    ("Mimarlık ve Tasarım Fakültesi", [
        ("Mimarlık", "301", 40, 50),
        ("İç Mimarlık", "302", 30, 40),
    ]),
    ("Fen Fakültesi", [
        ("Matematik", "401", 20, 30),
        ("Kimya", "402", 30, 30),
    ]),
]

# Yetkinlikler: (ad, kategori)
YETKINLIKLER = [
    ("Python", "Teknik"), ("Java", "Teknik"), ("C#", "Teknik"), ("SQL", "Teknik"),
    ("JavaScript", "Teknik"), ("Web Geliştirme", "Teknik"), ("Veri Analizi", "Teknik"),
    ("Makine Öğrenmesi", "Teknik"), ("Gömülü Sistemler", "Teknik"),
    ("PLC Programlama", "Teknik"), ("Devre Tasarımı", "Teknik"), ("MATLAB", "Teknik"),
    ("AutoCAD", "Teknik"), ("SolidWorks", "Teknik"), ("Revit", "Teknik"),
    ("SAP2000", "Teknik"), ("3D Modelleme", "Teknik"), ("Photoshop", "Teknik"),
    ("Excel", "Teknik"), ("Power BI", "Teknik"), ("Muhasebe", "Teknik"),
    ("Finansal Analiz", "Teknik"), ("Laboratuvar Teknikleri", "Teknik"),
    ("Kalite Yönetimi", "Teknik"), ("Üretim Planlama", "Teknik"),
    ("Proje Yönetimi", "Kişisel"),
    ("İngilizce", "Yabancı dil"), ("Almanca", "Yabancı dil"),
    ("Takım Çalışması", "Kişisel"), ("İletişim", "Kişisel"),
    ("Problem Çözme", "Kişisel"), ("Sunum Becerisi", "Kişisel"),
]
GENEL_YETKINLIKLER = ["İngilizce", "Almanca", "Takım Çalışması", "İletişim",
                      "Problem Çözme", "Sunum Becerisi"]

# Her bölümün öğrencilerinin tipik olarak sahip olduğu teknik yetkinlikler
BOLUM_YETKINLIKLERI = {
    "Bilgisayar Mühendisliği": ["Python", "Java", "C#", "SQL", "JavaScript",
                                "Web Geliştirme", "Veri Analizi", "Makine Öğrenmesi"],
    "Elektrik-Elektronik Mühendisliği": ["Gömülü Sistemler", "Devre Tasarımı",
                                         "PLC Programlama", "MATLAB", "Python", "C#"],
    "Makine Mühendisliği": ["SolidWorks", "AutoCAD", "MATLAB", "Üretim Planlama",
                            "Kalite Yönetimi", "PLC Programlama"],
    "İnşaat Mühendisliği": ["AutoCAD", "SAP2000", "Revit", "Proje Yönetimi", "Excel"],
    "Endüstri Mühendisliği": ["Excel", "Üretim Planlama", "Kalite Yönetimi", "SQL",
                              "Power BI", "Proje Yönetimi", "Veri Analizi", "Python"],
    "İşletme": ["Excel", "Muhasebe", "Power BI", "Finansal Analiz", "Proje Yönetimi"],
    "İktisat": ["Excel", "Finansal Analiz", "Veri Analizi", "Power BI", "Python"],
    "Mimarlık": ["AutoCAD", "Revit", "3D Modelleme", "Photoshop", "Proje Yönetimi"],
    "İç Mimarlık": ["AutoCAD", "3D Modelleme", "Photoshop", "Revit"],
    "Matematik": ["Python", "MATLAB", "Veri Analizi", "SQL", "Excel", "Makine Öğrenmesi"],
    "Kimya": ["Laboratuvar Teknikleri", "Kalite Yönetimi", "Excel"],
}

# Sektörler: (ad, firma sayısı ağırlığı, firma adında kullanılacak kelimeler)
SEKTORLER = [
    ("Yazılım ve Bilişim", 22, ["Yazılım", "Bilişim", "Teknoloji", "Dijital"]),
    ("Telekomünikasyon", 6, ["Telekom", "İletişim", "Network"]),
    ("Bankacılık ve Finans", 10, ["Yatırım", "Finans", "Katılım Bankası"]),
    ("Otomotiv", 10, ["Otomotiv", "Oto Yan Sanayi"]),
    ("İnşaat", 12, ["İnşaat", "Yapı", "Taahhüt"]),
    ("Enerji", 8, ["Enerji", "Elektrik", "Güneş Enerjisi"]),
    ("Savunma Sanayi", 7, ["Savunma", "Havacılık", "Elektronik"]),
    ("Üretim ve İmalat", 12, ["Makine", "Metal", "Plastik", "Endüstri"]),
    ("Danışmanlık", 8, ["Danışmanlık", "Denetim", "Mali Müşavirlik"]),
    ("Perakende ve E-ticaret", 9, ["Mağazacılık", "E-Ticaret", "Ticaret"]),
    ("Mimarlık ve Tasarım", 7, ["Mimarlık", "Tasarım", "Proje"]),
    ("Kimya ve İlaç", 6, ["İlaç", "Kimya", "Kozmetik"]),
    ("Lojistik", 6, ["Lojistik", "Taşımacılık", "Depolama"]),
    ("Eğitim", 3, ["Eğitim", "Akademi"]),
]

# Staj pozisyonları: (ilan başlığı, hangi sektörler açar, hedef bölümler, istenen yetkinlikler)
POZISYONLAR = [
    ("Yazılım Geliştirme Stajyeri",
     ["Yazılım ve Bilişim", "Bankacılık ve Finans", "Telekomünikasyon",
      "Perakende ve E-ticaret", "Savunma Sanayi"],
     ["Bilgisayar Mühendisliği", "Matematik"],
     ["Python", "Java", "C#", "SQL", "JavaScript", "Web Geliştirme"]),
    ("Veri Analisti Stajyeri",
     ["Yazılım ve Bilişim", "Bankacılık ve Finans", "Perakende ve E-ticaret",
      "Danışmanlık", "Telekomünikasyon"],
     ["Bilgisayar Mühendisliği", "Endüstri Mühendisliği", "İktisat", "Matematik"],
     ["Python", "SQL", "Veri Analizi", "Power BI", "Excel", "Makine Öğrenmesi"]),
    ("Gömülü Yazılım Stajyeri",
     ["Savunma Sanayi", "Otomotiv", "Telekomünikasyon", "Enerji"],
     ["Elektrik-Elektronik Mühendisliği", "Bilgisayar Mühendisliği"],
     ["Gömülü Sistemler", "Devre Tasarımı", "MATLAB", "C#"]),
    ("Elektrik Saha Stajyeri",
     ["Enerji", "İnşaat", "Üretim ve İmalat"],
     ["Elektrik-Elektronik Mühendisliği"],
     ["PLC Programlama", "Devre Tasarımı", "AutoCAD"]),
    ("Otomasyon Stajyeri",
     ["Üretim ve İmalat", "Otomotiv", "Enerji", "Kimya ve İlaç"],
     ["Elektrik-Elektronik Mühendisliği", "Makine Mühendisliği"],
     ["PLC Programlama", "MATLAB", "Üretim Planlama"]),
    ("Tasarım Mühendisi Stajyeri",
     ["Otomotiv", "Savunma Sanayi", "Üretim ve İmalat"],
     ["Makine Mühendisliği"],
     ["SolidWorks", "AutoCAD", "MATLAB"]),
    ("Üretim Stajyeri",
     ["Üretim ve İmalat", "Otomotiv", "Kimya ve İlaç"],
     ["Makine Mühendisliği", "Endüstri Mühendisliği", "Kimya"],
     ["Üretim Planlama", "Kalite Yönetimi", "Excel"]),
    ("Şantiye Stajyeri",
     ["İnşaat"],
     ["İnşaat Mühendisliği"],
     ["AutoCAD", "Proje Yönetimi", "Excel"]),
    ("Statik Proje Stajyeri",
     ["İnşaat", "Mimarlık ve Tasarım"],
     ["İnşaat Mühendisliği"],
     ["SAP2000", "AutoCAD", "Revit"]),
    ("Süreç İyileştirme Stajyeri",
     ["Üretim ve İmalat", "Lojistik", "Perakende ve E-ticaret", "Otomotiv", "Danışmanlık"],
     ["Endüstri Mühendisliği", "İşletme"],
     ["Excel", "Üretim Planlama", "Proje Yönetimi", "Power BI", "SQL"]),
    ("Lojistik Stajyeri",
     ["Lojistik", "Perakende ve E-ticaret"],
     ["Endüstri Mühendisliği", "İşletme"],
     ["Excel", "Üretim Planlama", "SQL"]),
    ("Finans Stajyeri",
     ["Bankacılık ve Finans", "Danışmanlık"],
     ["İşletme", "İktisat", "Matematik"],
     ["Excel", "Finansal Analiz", "Muhasebe", "Power BI"]),
    ("Muhasebe Stajyeri",
     ["Danışmanlık", "Perakende ve E-ticaret", "Üretim ve İmalat", "Bankacılık ve Finans"],
     ["İşletme", "İktisat"],
     ["Muhasebe", "Excel"]),
    ("İnsan Kaynakları Stajyeri",
     ["Perakende ve E-ticaret", "Danışmanlık", "Bankacılık ve Finans", "Telekomünikasyon"],
     ["İşletme"],
     ["İletişim", "Excel", "Sunum Becerisi"]),
    ("Pazarlama Stajyeri",
     ["Perakende ve E-ticaret", "Telekomünikasyon", "Bankacılık ve Finans"],
     ["İşletme", "İktisat"],
     ["Sunum Becerisi", "İletişim", "Photoshop", "Veri Analizi"]),
    ("Mimari Proje Stajyeri",
     ["Mimarlık ve Tasarım", "İnşaat"],
     ["Mimarlık", "İç Mimarlık"],
     ["AutoCAD", "Revit", "3D Modelleme"]),
    ("İç Mekân Tasarım Stajyeri",
     ["Mimarlık ve Tasarım", "Perakende ve E-ticaret"],
     ["İç Mimarlık", "Mimarlık"],
     ["3D Modelleme", "AutoCAD", "Photoshop"]),
    ("Laboratuvar Stajyeri",
     ["Kimya ve İlaç"],
     ["Kimya"],
     ["Laboratuvar Teknikleri", "Kalite Yönetimi"]),
    ("Kalite Kontrol Stajyeri",
     ["Kimya ve İlaç", "Üretim ve İmalat", "Otomotiv"],
     ["Kimya", "Makine Mühendisliği", "Endüstri Mühendisliği"],
     ["Kalite Yönetimi", "Laboratuvar Teknikleri", "Excel"]),
    ("Ağ ve Sistem Stajyeri",
     ["Telekomünikasyon", "Yazılım ve Bilişim", "Savunma Sanayi"],
     ["Bilgisayar Mühendisliği", "Elektrik-Elektronik Mühendisliği"],
     ["Python", "SQL", "Problem Çözme"]),
    ("Eğitim Teknolojileri Stajyeri",
     ["Eğitim"],
     ["Matematik", "Bilgisayar Mühendisliği"],
     ["Python", "Sunum Becerisi", "Web Geliştirme"]),
]

UNVANLAR = ["Prof. Dr.", "Doç. Dr.", "Dr. Öğr. Üyesi", "Öğr. Gör.", "Arş. Gör."]
UNVAN_AGIRLIK = [20, 20, 35, 10, 15]


# ---------------------------------------------------------------------------
# YARDIMCI FONKSİYONLAR
# ---------------------------------------------------------------------------
def ascii_yap(metin):
    """'Ayşe Çağlar' -> 'ayse.caglar' gibi e-posta için Türkçe harfleri sadeleştirir."""
    tablo = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    metin = metin.translate(tablo)
    metin = unicodedata.normalize("NFKD", metin).encode("ascii", "ignore").decode()
    return "".join(ch for ch in metin.lower() if ch.isalnum() or ch in ".-")


def sinirla(deger, alt, ust):
    return max(alt, min(ust, deger))


def rastgele_tarih(baslangic, bitis):
    """İki tarih arasında rastgele bir gün döndürür (ikisi dahil)."""
    if bitis < baslangic:
        return None
    return baslangic + timedelta(days=random.randint(0, (bitis - baslangic).days))


def rastgele_saat(gun, ilk_saat=8, son_saat=23):
    return datetime(gun.year, gun.month, gun.day,
                    random.randint(ilk_saat, son_saat - 1), random.randint(0, 59))


def is_gunu_say(baslangic, bitis):
    """Hafta sonları hariç gün sayısı (iki tarih de dahil)."""
    gun, sayi = baslangic, 0
    while gun <= bitis:
        if gun.weekday() < 5:
            sayi += 1
        gun += timedelta(days=1)
    return sayi


def telefon_uret():
    return "05" + str(random.choice([30, 31, 32, 33, 34, 35, 36, 38, 39, 41, 42,
                                     43, 44, 45, 46, 50, 51, 52, 53, 54, 55])) \
        + "".join(str(random.randint(0, 9)) for _ in range(7))


def csv_yaz(dosya_adi, satirlar, sutunlar):
    """Satırları UTF-8 (Excel'de Türkçe karakterler bozulmasın diye BOM'lu) CSV'ye yazar."""
    yol = DATA_KLASORU / dosya_adi
    with open(yol, "w", newline="", encoding="utf-8-sig") as f:
        yazici = csv.DictWriter(f, fieldnames=sutunlar)
        yazici.writeheader()
        for satir in satirlar:
            yazici.writerow({s: ("" if satir.get(s) is None else satir.get(s)) for s in sutunlar})
    print(f"  {dosya_adi:<32} {len(satirlar):>6} satır")


# ---------------------------------------------------------------------------
# 1) FAKÜLTE, BÖLÜM, AKADEMİSYEN
# ---------------------------------------------------------------------------
fakulteler, bolumler, akademisyenler = [], [], []
bolum_bilgi = {}          # bolum_id -> {"ad":..., "kod":..., "agirlik":...}
kullanilan_epostalar = set()

for f_id, (fakulte_adi, bolum_listesi) in enumerate(FAKULTELER, start=1):
    fakulteler.append({"fakulte_id": f_id, "fakulte_adi": fakulte_adi})
    for bolum_adi, kod, staj_gunu, agirlik in bolum_listesi:
        b_id = len(bolumler) + 1
        bolumler.append({"bolum_id": b_id, "fakulte_id": f_id, "bolum_adi": bolum_adi,
                         "koordinator_id": None, "zorunlu_staj_gunu": staj_gunu})
        bolum_bilgi[b_id] = {"ad": bolum_adi, "kod": kod, "agirlik": agirlik,
                             "staj_gunu": staj_gunu}

bolum_akademisyenleri = {}   # bolum_id -> [akademisyen_id, ...]
for b in bolumler:
    bolum_akademisyenleri[b["bolum_id"]] = []
    for _ in range(random.randint(5, 8)):
        a_id = len(akademisyenler) + 1
        ad, soyad = fake.first_name(), fake.last_name()
        eposta = f"{ascii_yap(ad)}.{ascii_yap(soyad)}@universite.edu.tr"
        sayac = 2
        while eposta in kullanilan_epostalar:
            eposta = f"{ascii_yap(ad)}.{ascii_yap(soyad)}{sayac}@universite.edu.tr"
            sayac += 1
        kullanilan_epostalar.add(eposta)
        akademisyenler.append({
            "akademisyen_id": a_id, "bolum_id": b["bolum_id"], "ad": ad, "soyad": soyad,
            "unvan": random.choices(UNVANLAR, UNVAN_AGIRLIK)[0], "eposta": eposta})
        bolum_akademisyenleri[b["bolum_id"]].append(a_id)

# Her bölüme, kendi kadrosundan bir koordinatör (Doç. veya Dr. Öğr. Üyesi tercih edilir)
for b in bolumler:
    adaylar = [a["akademisyen_id"] for a in akademisyenler
               if a["bolum_id"] == b["bolum_id"] and a["unvan"] in ("Doç. Dr.", "Dr. Öğr. Üyesi")]
    if not adaylar:
        adaylar = bolum_akademisyenleri[b["bolum_id"]]
    b["koordinator_id"] = random.choice(adaylar)


# ---------------------------------------------------------------------------
# 2) ŞEHİR, SEKTÖR, YETKİNLİK
# ---------------------------------------------------------------------------
sehirler = [{"sehir_id": p, "sehir_adi": ad, "bolge": bolge} for p, ad, bolge in SEHIRLER]
sektorler = [{"sektor_id": i, "sektor_adi": s[0]} for i, s in enumerate(SEKTORLER, start=1)]
sektor_id = {s["sektor_adi"]: s["sektor_id"] for s in sektorler}
yetkinlikler = [{"yetkinlik_id": i, "yetkinlik_adi": ad, "kategori": kat}
                for i, (ad, kat) in enumerate(YETKINLIKLER, start=1)]
yetkinlik_id = {y["yetkinlik_adi"]: y["yetkinlik_id"] for y in yetkinlikler}


# ---------------------------------------------------------------------------
# 3) ÖĞRENCİLER ve ÖĞRENCİ YETKİNLİKLERİ
# ---------------------------------------------------------------------------
# 2026-2027 öğretim yılı: 2026 girişli = 1. sınıf ... 2023 girişli = 4. sınıf.
# 2022 girişlilerin bir kısmı okulu uzatmış 4. sınıf öğrencisi.
# 2020-2022 girişlilerin çoğu mezun oldu; geçmiş yılların staj kayıtları onlara ait.
GIRIS_YILLARI = [2026, 2025, 2024, 2023, 2022, 2021, 2020]
GIRIS_AGIRLIK = [17, 18, 18, 17, 12, 10, 8]

ogrenciler, ogrenci_yetkinlikleri = [], []
ogrenci_bilgi = {}     # ogrenci_id -> {...} (sonraki adımlar için)
sira_sayaci = {}       # (giriş yılı, bölüm kodu) -> sıradaki numara

bolum_idleri = list(bolum_bilgi)
bolum_agirliklari = [bolum_bilgi[b]["agirlik"] for b in bolum_idleri]

for o_id in range(1, OGRENCI_SAYISI + 1):
    b_id = random.choices(bolum_idleri, bolum_agirliklari)[0]
    giris = random.choices(GIRIS_YILLARI, GIRIS_AGIRLIK)[0]
    sinif = min(4, 2026 - giris + 1)
    anahtar = (giris, bolum_bilgi[b_id]["kod"])
    sira_sayaci[anahtar] = sira_sayaci.get(anahtar, random.randint(1001, 1050)) + random.randint(1, 4)
    ogrenci_no = f"{giris % 100:02d}{bolum_bilgi[b_id]['kod']}{sira_sayaci[anahtar]:04d}"

    # GNO: ortalama 2.75, standart sapma 0.5 (1. sınıfların henüz GNO'su yok)
    gno = None if sinif == 1 and random.random() < 0.85 else round(sinirla(random.gauss(2.75, 0.5), 1.20, 4.00), 2)

    # Mezuniyet: 2020-2021 girişliler 4-5 yılda, 2022 girişlilerin %60'ı 4 yılda mezun oldu
    mezuniyet = None
    if giris <= 2021 or (giris == 2022 and random.random() < 0.6):
        mezuniyet_yili = giris + 4 if random.random() < 0.75 else giris + 5
        mezuniyet = date(min(mezuniyet_yili, 2026), 6, 30)
    if mezuniyet:
        durum = "mezun"
        gno = round(sinirla(random.gauss(2.85, 0.45), 2.00, 4.00), 2)  # Mezunların GNO'su >= 2.00
    else:
        durum = random.choices(["aktif", "pasif"], [96, 4])[0]

    ad = fake.first_name()
    soyad = fake.last_name()
    ogrenciler.append({
        "ogrenci_id": o_id, "ogrenci_no": ogrenci_no, "ad": ad, "soyad": soyad,
        "eposta": f"{ogrenci_no}@ogr.universite.edu.tr",
        "telefon": telefon_uret() if random.random() < 0.9 else None,
        "bolum_id": b_id, "sinif": sinif, "gno": gno, "giris_yili": giris,
        "durum": durum, "kayit_tarihi": rastgele_saat(date(giris, 9, random.randint(1, 20)), 9, 17)})

    # Yetkinlikler: bölüm havuzundan + genel beceriler. Seviye sınıf ve GNO ile artar.
    seviye_bazi = 1.0 + 0.55 * sinif + 0.8 * ((gno or 2.75) - 2.75)
    havuz = BOLUM_YETKINLIKLERI[bolum_bilgi[b_id]["ad"]]
    secilen = set(random.sample(havuz, k=min(len(havuz), random.randint(1, 2) + sinif)))
    if random.random() < 0.85:
        secilen.add("İngilizce")
    if random.random() < 0.10:
        secilen.add("Almanca")
    secilen.update(random.sample(GENEL_YETKINLIKLER[2:], k=random.randint(0, 3)))
    seviyeler = {}
    for y in sorted(secilen):   # sıralı: her çalıştırmada aynı sonuç
        seviye = int(round(sinirla(random.gauss(seviye_bazi, 0.8), 1, 5)))
        seviyeler[yetkinlik_id[y]] = seviye
        ogrenci_yetkinlikleri.append({"ogrenci_id": o_id, "yetkinlik_id": yetkinlik_id[y],
                                      "seviye": seviye})

    ogrenci_bilgi[o_id] = {"bolum_id": b_id, "bolum_ad": bolum_bilgi[b_id]["ad"], "sinif": sinif,
                           "gno": gno or 2.5, "giris": giris, "durum": durum,
                           "mezuniyet": mezuniyet, "yetkinlik": seviyeler}


# ---------------------------------------------------------------------------
# 4) FİRMALAR
# ---------------------------------------------------------------------------
firmalar, firma_bilgi = [], {}
kullanilan_isimler, kullanilan_vergi = set(), set()
sehir_listesi = [s[0] for s in SEHIRLER]
sehir_agirlik = [SEHIR_AGIRLIKLARI.get(p, 0.2) for p in sehir_listesi]

for f_id in range(1, FIRMA_SAYISI + 1):
    sektor_adi, _, kelimeler = random.choices(SEKTORLER, [s[1] for s in SEKTORLER])[0]
    while True:
        firma_adi = f"{fake.last_name()} {random.choice(kelimeler)} {random.choice(['A.Ş.', 'A.Ş.', 'Ltd. Şti.'])}"
        if firma_adi not in kullanilan_isimler:
            break
    kullanilan_isimler.add(firma_adi)
    while True:
        vergi_no = str(random.randint(1, 9)) + "".join(str(random.randint(0, 9)) for _ in range(9))
        if vergi_no not in kullanilan_vergi:
            break
    kullanilan_vergi.add(vergi_no)

    # Çalışan sayısı: çoğu KOBİ, az sayıda büyük firma
    calisan = int(sinirla(random.lognormvariate(4.3, 1.2), 5, 15000))
    alan_adi = ascii_yap(firma_adi.split(" A.Ş.")[0].split(" Ltd.")[0]).replace(".", "")
    firmalar.append({
        "firma_id": f_id, "firma_adi": firma_adi, "vergi_no": vergi_no,
        "sektor_id": sektor_id[sektor_adi],
        "sehir_id": random.choices(sehir_listesi, sehir_agirlik)[0],
        "calisan_sayisi": calisan, "eposta": f"ik@{alan_adi}.com.tr",
        "telefon": "0" + str(random.choice([212, 216, 312, 232, 224, 262, 242])) +
                   "".join(str(random.randint(0, 9)) for _ in range(7)) if random.random() < 0.85 else None,
        "web_sitesi": f"www.{alan_adi}.com.tr" if random.random() < 0.8 else None,
        "aktif_mi": 1 if random.random() < 0.95 else 0,
        "kayit_tarihi": rastgele_saat(rastgele_tarih(date(2023, 6, 1), date(2025, 12, 31)), 9, 18)})
    firma_bilgi[f_id] = {"sektor": sektor_adi, "calisan": calisan,
                         "kalite": random.gauss(0, 1)}   # gizli kalite puanı


# ---------------------------------------------------------------------------
# 5) İLANLAR ve İLAN YETKİNLİKLERİ
# ---------------------------------------------------------------------------
def ilan_tarihleri(staj_turu):
    """Staj türüne göre (yayın, son başvuru, başlangıç, bitiş) tarihlerini üretir."""
    for _ in range(50):
        if staj_turu == "Yaz stajı":
            yil = random.choices([2024, 2025, 2026, 2027], [25, 30, 33, 12])[0]
            baslangic = date(yil, random.choice([6, 7]), random.randint(1, 20))
            if yil == 2027:   # gelecek yazın ilanları şu an yayında
                yayin = rastgele_tarih(date(2026, 10, 15), REFERANS_TARIH)
            else:
                yayin = rastgele_tarih(date(yil, 1, 15), date(yil, 4, 15))
            son = min(yayin + timedelta(days=random.randint(25, 75)),
                      baslangic - timedelta(days=random.randint(10, 25)))
            bitis = baslangic + timedelta(days=random.randint(35, 60))
        elif staj_turu == "Dönem içi":
            yil = random.choice([2024, 2025, 2026, 2027])
            ay = 10 if yil < 2027 and random.random() < 0.5 else 2
            if yil == 2024 and ay == 2:
                ay = 10
            baslangic = date(yil, ay, random.randint(1, 15))
            yayin = baslangic - timedelta(days=random.randint(60, 100))
            son = baslangic - timedelta(days=random.randint(14, 30))
            bitis = baslangic + timedelta(days=random.randint(80, 110))
        else:  # Uzaktan
            baslangic = rastgele_tarih(date(2024, 3, 1), date(2027, 3, 1))
            yayin = baslangic - timedelta(days=random.randint(45, 90))
            son = baslangic - timedelta(days=random.randint(10, 25))
            bitis = baslangic + timedelta(days=random.randint(30, 70))
        if yayin <= REFERANS_TARIH and yayin <= son < baslangic < bitis:
            return yayin, son, baslangic, bitis
    raise RuntimeError("Uygun ilan tarihi üretilemedi")


ilanlar, ilan_yetkinlikleri, ilan_bilgi = [], [], {}
# Büyük firmalar daha çok ilan açar
firma_idleri = list(firma_bilgi)
firma_ilan_agirligi = [1 + min(firma_bilgi[f]["calisan"], 3000) ** 0.4 for f in firma_idleri]

for i_id in range(1, ILAN_SAYISI + 1):
    f_id = random.choices(firma_idleri, firma_ilan_agirligi)[0]
    sektor = firma_bilgi[f_id]["sektor"]
    uygun_pozisyonlar = [p for p in POZISYONLAR if sektor in p[1]]
    baslik, _, hedef_bolumler, istenen_havuz = random.choice(uygun_pozisyonlar)
    staj_turu = random.choices(["Yaz stajı", "Dönem içi", "Uzaktan"], [60, 25, 15])[0]
    yayin, son, baslangic, bitis = ilan_tarihleri(staj_turu)
    buyuk = firma_bilgi[f_id]["calisan"] > 250
    kontenjan = random.choices([1, 2, 3, 4, 5, 8], [25, 30, 20, 10, 10, 5] if buyuk else [45, 35, 12, 5, 3, 0])[0]
    firma_adi = firmalar[f_id - 1]["firma_adi"]

    ilanlar.append({
        "ilan_id": i_id, "firma_id": f_id, "baslik": baslik,
        "aciklama": f"{firma_adi} bünyesinde {staj_turu.lower()} kapsamında "
                    f"{baslik.lower()} alınacaktır. Başvuranların "
                    f"{', '.join(hedef_bolumler[:2])} öğrencisi olması tercih sebebidir.",
        "staj_turu": staj_turu, "kontenjan": kontenjan,
        "ucretli_mi": 1 if random.random() < (0.65 if buyuk else 0.3) else 0,
        "yayin_tarihi": yayin, "son_basvuru_tarihi": son,
        "baslangic_tarihi": baslangic, "bitis_tarihi": bitis,
        "durum": "açık" if son >= REFERANS_TARIH else "kapalı"})

    istenenler = {}
    for y in random.sample(istenen_havuz, k=min(len(istenen_havuz), random.randint(2, 4))):
        istenenler[yetkinlik_id[y]] = (random.choices([1, 2, 3, 4], [20, 40, 30, 10])[0],
                                       1 if random.random() < 0.7 else 0)
    if random.random() < 0.5:   # İlanların yarısı İngilizce de ister
        istenenler[yetkinlik_id["İngilizce"]] = (random.choice([2, 3]), random.choice([0, 1]))
    for y_id, (seviye, zorunlu) in istenenler.items():
        ilan_yetkinlikleri.append({"ilan_id": i_id, "yetkinlik_id": y_id,
                                   "min_seviye": seviye, "zorunlu_mu": zorunlu})

    ilan_bilgi[i_id] = {"firma_id": f_id, "hedef": hedef_bolumler, "istenen": istenenler,
                        "yayin": yayin, "son": son, "baslangic": baslangic, "bitis": bitis,
                        "kontenjan": kontenjan}


# ---------------------------------------------------------------------------
# 6) BAŞVURULAR
# ---------------------------------------------------------------------------
def uyum_puani(o_id, i_id):
    """Öğrencinin ilana uygunluğu: istenen yetkinlikleri karşılama oranı (0-1)."""
    istenen = ilan_bilgi[i_id]["istenen"]
    if not istenen:
        return 0.5
    sahip = ogrenci_bilgi[o_id]["yetkinlik"]
    karsilanan = sum(1 for y, (sev, _) in istenen.items() if sahip.get(y, 0) >= sev)
    return karsilanan / len(istenen)


basvurular, basvuru_bilgi = [], {}
ilan_listesi = list(ilan_bilgi)
BASVURU_SAYISI_ARALIGI = {1: (0, 2), 2: (1, 6), 3: (2, 9), 4: (1, 7)}

for o_id, o in ogrenci_bilgi.items():
    if o["durum"] == "pasif" or random.random() < 0.08:   # %8 hiç başvuru yapmaz
        continue
    alt, ust = BASVURU_SAYISI_ARALIGI[o["sinif"]]
    hedef_sayi = random.randint(alt, ust)
    kayit_gunu = date(o["giris"], 9, 15)
    son_gecerli_gun = o["mezuniyet"] or REFERANS_TARIH
    # Öğrenci okula kayıtlıyken (kayıttan sonra, mezuniyetten önce) yayında olan ilanlar
    aday_ilanlar = [i for i in ilan_listesi
                    if ilan_bilgi[i]["son"] >= kayit_gunu
                    and ilan_bilgi[i]["yayin"] <= son_gecerli_gun - timedelta(days=30)
                    and (o["mezuniyet"] is None or ilan_bilgi[i]["baslangic"] <= o["mezuniyet"])]
    uygun = [i for i in aday_ilanlar if o["bolum_ad"] in ilan_bilgi[i]["hedef"]]
    diger = [i for i in aday_ilanlar if o["bolum_ad"] not in ilan_bilgi[i]["hedef"]]
    secilenler = set()
    for _ in range(hedef_sayi):
        havuz = uygun if (uygun and random.random() < 0.85) else diger
        if havuz:
            secilenler.add(random.choice(havuz))

    for i_id in secilenler:
        ilan = ilan_bilgi[i_id]
        ilk_gun = max(ilan["yayin"], kayit_gunu)
        son_gun = min(ilan["son"], REFERANS_TARIH, son_gecerli_gun)
        gun = rastgele_tarih(ilk_gun, son_gun)
        if gun is None:
            continue
        b_id = len(basvurular) + 1
        basvurular.append({
            "basvuru_id": b_id, "ogrenci_id": o_id, "ilan_id": i_id,
            "basvuru_tarihi": rastgele_saat(gun), "durum": "beklemede", "sonuc_tarihi": None,
            "on_yazi": random.choice([None, None, "Bu pozisyonda kendimi geliştirmek istiyorum.",
                                      "Bölümümle ilgili alanda tecrübe kazanmak istiyorum.",
                                      "Firmanızın projelerini yakından takip ediyorum."])})
        basvuru_bilgi[b_id] = {"ogrenci_id": o_id, "ilan_id": i_id}


# ---------------------------------------------------------------------------
# 7) DEĞERLENDİRME SÜRECİ: KABUL / RED ve STAJLAR
# ---------------------------------------------------------------------------
# Sadece başvuru süresi bitmiş VE stajı başlamış ilanlar sonuçlandırılır.
# İlanlar tarih sırasıyla işlenir; bir öğrenci aynı dönemde iki staj yapamaz.
ogrenci_staj_donemleri = {}    # ogrenci_id -> [(baslangic, bitis), ...]
stajlar, staj_bilgi = [], {}

ilan_basvurulari = {}
for b in basvurular:
    ilan_basvurulari.setdefault(b["ilan_id"], []).append(b)

for i_id in sorted(ilan_bilgi, key=lambda i: ilan_bilgi[i]["son"]):
    ilan = ilan_bilgi[i_id]
    if not (ilan["son"] < REFERANS_TARIH and ilan["baslangic"] <= REFERANS_TARIH):
        continue
    adaylar = ilan_basvurulari.get(i_id, [])
    # Puan = yetkinlik uyumu + GNO + bölüm uyumu + biraz şans
    puanlar = []
    for b in adaylar:
        o = ogrenci_bilgi[b["ogrenci_id"]]
        puan = (0.5 * uyum_puani(b["ogrenci_id"], i_id) + 0.35 * (o["gno"] / 4)
                + (0.25 if o["bolum_ad"] in ilan["hedef"] else 0) + random.gauss(0, 0.12))
        puanlar.append((puan, b))
    puanlar.sort(key=lambda x: x[0], reverse=True)

    kabul_sayisi = 0
    for puan, b in puanlar:
        o_id = b["ogrenci_id"]
        sonuc_gunu = min(ilan["son"] + timedelta(days=random.randint(3, 15)),
                         ilan["baslangic"] - timedelta(days=1))
        sonuc_zamani = max(rastgele_saat(sonuc_gunu, 9, 18), b["basvuru_tarihi"] + timedelta(hours=1))
        b["sonuc_tarihi"] = sonuc_zamani
        cakisma = any(not (ilan["bitis"] < bas or ilan["baslangic"] > bit)
                      for bas, bit in ogrenci_staj_donemleri.get(o_id, []))
        if kabul_sayisi < ilan["kontenjan"] and puan > 0.55 and random.random() < 0.9:
            if cakisma:
                b["durum"] = "geri çekildi"     # Başka bir staja kabul edilmiş
                continue
            b["durum"] = "kabul"
            kabul_sayisi += 1
            ogrenci_staj_donemleri.setdefault(o_id, []).append((ilan["baslangic"], ilan["bitis"]))

            # Staj kaydı
            s_id = len(stajlar) + 1
            if ilan["bitis"] < REFERANS_TARIH:
                durum = "tamamlandı" if random.random() < 0.94 else "iptal"
            else:
                durum = "devam ediyor"
            o_bolum = ogrenci_bilgi[o_id]["bolum_id"]
            stajlar.append({
                "staj_id": s_id, "basvuru_id": b["basvuru_id"],
                "danisman_id": random.choice(bolum_akademisyenleri[o_bolum]),
                "baslangic_tarihi": ilan["baslangic"], "bitis_tarihi": ilan["bitis"],
                "is_gunu": is_gunu_say(ilan["baslangic"], ilan["bitis"]), "durum": durum})
            staj_bilgi[s_id] = {"ogrenci_id": o_id, "ilan_id": i_id, "durum": durum,
                                "uyum": uyum_puani(o_id, i_id), "bitis": ilan["bitis"]}
        else:
            b["durum"] = "red" if random.random() < 0.92 else "geri çekildi"


# ---------------------------------------------------------------------------
# 8) STAJ DEĞERLENDİRMELERİ
# ---------------------------------------------------------------------------
staj_degerlendirmeleri = []
for s_id, s in staj_bilgi.items():
    if s["durum"] != "tamamlandı":
        continue
    tarih = s["bitis"] + timedelta(days=random.randint(7, 30))
    if tarih > REFERANS_TARIH:      # Henüz değerlendirilmemiş
        continue
    o = ogrenci_bilgi[s["ogrenci_id"]]
    kalite = firma_bilgi[ilan_bilgi[s["ilan_id"]]["firma_id"]]["kalite"]
    firma_puani = int(round(sinirla(random.gauss(50 + 7 * o["gno"] + 10 * s["uyum"], 11), 20, 100)))
    akademisyen_puani = (int(round(sinirla(0.5 * firma_puani + random.gauss(36, 10), 20, 100)))
                         if random.random() < 0.92 else None)
    memnuniyet = (int(round(sinirla(3.4 + 0.9 * kalite + random.gauss(0, 0.7), 1, 5)))
                  if random.random() < 0.9 else None)
    if akademisyen_puani is None:
        sonuc = None                        # Danışman notu girilmeden sonuç çıkmaz
    else:
        sonuc = "geçti" if (firma_puani + akademisyen_puani) / 2 >= 60 else "kaldı"
    if firma_puani >= 85:
        aciklama = "Stajyer beklentilerin üzerinde performans gösterdi."
    elif firma_puani >= 65:
        aciklama = "Stajyer verilen görevleri başarıyla tamamladı."
    elif firma_puani >= 50:
        aciklama = "Stajyerin bazı konularda gelişmesi gerekiyor."
    else:
        aciklama = "Stajyer devamsızlık yaptı ve görevlerini tamamlayamadı."
    staj_degerlendirmeleri.append({
        "degerlendirme_id": len(staj_degerlendirmeleri) + 1, "staj_id": s_id,
        "firma_puani": firma_puani, "akademisyen_puani": akademisyen_puani,
        "ogrenci_memnuniyeti": memnuniyet, "sonuc": sonuc, "aciklama": aciklama,
        "degerlendirme_tarihi": tarih})


# ---------------------------------------------------------------------------
# 9) BİLEREK EKLENEN "KİRLİ" KAYITLAR (temizleme adımını göstermek için)
# ---------------------------------------------------------------------------
# a) Tekrarlanan firma kayıtları: aynı vergi numarası, farklı yazım
for kaynak in random.sample(firmalar, 4):
    kopya = dict(kaynak)
    kopya["firma_id"] = len(firmalar) + 1
    kopya["firma_adi"] = "  " + kaynak["firma_adi"].upper() + " "
    firmalar.append(kopya)

# b) Biçim bozuklukları: fazla boşluk, büyük harfli e-posta, farklı telefon yazımları
for f in random.sample(firmalar[:FIRMA_SAYISI], 8):
    f["eposta"] = " " + f["eposta"].upper() + "  "
for o in random.sample(ogrenciler, 25):
    if o["telefon"]:
        t = o["telefon"]
        o["telefon"] = random.choice([f"{t[:4]} {t[4:7]} {t[7:9]} {t[9:]}",
                                      f"+90 {t[1:4]} {t[4:7]} {t[7:]}", t[1:]])
for o in random.sample(ogrenciler, 12):
    o["ad"] = "  " + o["ad"].lower() + " "

# c) Hatalı değer: negatif veya boş çalışan sayısı
for f in random.sample(firmalar[:FIRMA_SAYISI], 3):
    f["calisan_sayisi"] = random.choice([-abs(f["calisan_sayisi"]), ""])

# d) Tekrarlanan başvurular: aynı öğrenci aynı ilana iki kez
for kaynak in random.sample([b for b in basvurular if b["durum"] in ("beklemede", "red")], 6):
    kopya = dict(kaynak)
    kopya["basvuru_id"] = len(basvurular) + 1
    basvurular.append(kopya)


# ---------------------------------------------------------------------------
# 10) CSV DOSYALARINI YAZ
# ---------------------------------------------------------------------------
print(f"Veriler üretiliyor (referans tarih: {REFERANS_TARIH}) -> {DATA_KLASORU}")
csv_yaz("fakulteler.csv", fakulteler, ["fakulte_id", "fakulte_adi"])
csv_yaz("bolumler.csv", bolumler,
        ["bolum_id", "fakulte_id", "bolum_adi", "koordinator_id", "zorunlu_staj_gunu"])
csv_yaz("akademisyenler.csv", akademisyenler,
        ["akademisyen_id", "bolum_id", "ad", "soyad", "unvan", "eposta"])
csv_yaz("ogrenciler.csv", ogrenciler,
        ["ogrenci_id", "ogrenci_no", "ad", "soyad", "eposta", "telefon", "bolum_id",
         "sinif", "gno", "giris_yili", "durum", "kayit_tarihi"])
csv_yaz("sehirler.csv", sehirler, ["sehir_id", "sehir_adi", "bolge"])
csv_yaz("sektorler.csv", sektorler, ["sektor_id", "sektor_adi"])
csv_yaz("firmalar.csv", firmalar,
        ["firma_id", "firma_adi", "vergi_no", "sektor_id", "sehir_id", "calisan_sayisi",
         "eposta", "telefon", "web_sitesi", "aktif_mi", "kayit_tarihi"])
csv_yaz("ilanlar.csv", ilanlar,
        ["ilan_id", "firma_id", "baslik", "aciklama", "staj_turu", "kontenjan", "ucretli_mi",
         "yayin_tarihi", "son_basvuru_tarihi", "baslangic_tarihi", "bitis_tarihi", "durum"])
csv_yaz("yetkinlikler.csv", yetkinlikler, ["yetkinlik_id", "yetkinlik_adi", "kategori"])
csv_yaz("ilan_yetkinlikleri.csv", ilan_yetkinlikleri,
        ["ilan_id", "yetkinlik_id", "min_seviye", "zorunlu_mu"])
csv_yaz("ogrenci_yetkinlikleri.csv", ogrenci_yetkinlikleri,
        ["ogrenci_id", "yetkinlik_id", "seviye"])
csv_yaz("basvurular.csv", basvurular,
        ["basvuru_id", "ogrenci_id", "ilan_id", "basvuru_tarihi", "durum", "sonuc_tarihi", "on_yazi"])
csv_yaz("stajlar.csv", stajlar,
        ["staj_id", "basvuru_id", "danisman_id", "baslangic_tarihi", "bitis_tarihi",
         "is_gunu", "durum"])
csv_yaz("staj_degerlendirmeleri.csv", staj_degerlendirmeleri,
        ["degerlendirme_id", "staj_id", "firma_puani", "akademisyen_puani",
         "ogrenci_memnuniyeti", "sonuc", "aciklama", "degerlendirme_tarihi"])
print("Tamamlandı.")
