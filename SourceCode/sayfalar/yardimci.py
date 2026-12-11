"""Birden fazla sayfada kullanılan küçük yardımcı fonksiyonlar."""

import math
from datetime import date, timedelta

SAYFA_BOYUTU = 25   # Listelerde bir sayfada gösterilecek kayıt sayısı


def bos_ise_none(deger):
    """Formdan gelen boş metni NULL (None) yapar; doluysa baştaki/sondaki boşlukları siler."""
    if deger is None:
        return None
    deger = deger.strip()
    return deger if deger else None


def sayiya_cevir(deger, tur=int):
    """'3,25' veya '3.25' gibi metinleri sayıya çevirir. Boş veya hatalıysa None döner."""
    deger = bos_ise_none(deger)
    if deger is None:
        return None
    try:
        return tur(deger.replace(",", "."))
    except ValueError:
        return None


def tarihe_cevir(deger):
    """HTML tarih kutusundan gelen '2026-12-31' metnini tarihe çevirir. Hatalıysa None."""
    deger = bos_ise_none(deger)
    try:
        return date.fromisoformat(deger) if deger else None
    except ValueError:
        return None


def is_gunu_say(baslangic, bitis):
    """İki tarih arasındaki hafta içi gün sayısı (iki tarih de dahil)."""
    gun, sayi = baslangic, 0
    while gun <= bitis:
        if gun.weekday() < 5:      # 0=Pazartesi ... 4=Cuma
            sayi += 1
        gun += timedelta(days=1)
    return sayi


class Sayfalama:
    """Uzun listeleri sayfalara bölmek için gereken bilgileri tutar."""

    def __init__(self, sayfa, toplam):
        self.toplam = toplam
        self.sayfa_sayisi = max(1, math.ceil(toplam / SAYFA_BOYUTU))
        self.sayfa = min(max(1, sayfa), self.sayfa_sayisi)
        self.atla = (self.sayfa - 1) * SAYFA_BOYUTU     # SQL'deki OFFSET değeri
        self.boyut = SAYFA_BOYUTU                        # SQL'deki FETCH NEXT değeri
