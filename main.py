import pymupdf
import re


def turkce_mi(metin):
    return bool(re.search(r"[çğıöşüÇĞİÖŞÜ]", metin))


def fiyat_bul(metin):
    sonuc = re.search(r"(\d+(?:[.,]\d{2})?)\s*₺", metin)

    if sonuc:
        return float(sonuc.group(1).replace(",", "."))

    return None


def get_meals():
    pdf = pymupdf.open("menu.pdf")
    urunler = []

    for sayfa_no, sayfa in enumerate(pdf, start=1):
        kelimeler = sayfa.get_text("words")

        fiyatlar = []
        satirlar = {}

        for kelime in kelimeler:
            x0, y0, x1, y1, metin = kelime[:5]
            blok, satir = kelime[5], kelime[6]

            anahtar = (blok, satir)

            satirlar.setdefault(anahtar, {
                "x": x0,
                "y": y0,
                "kelimeler": []
            })

            satirlar[anahtar]["kelimeler"].append(metin)

        for bilgi in satirlar.values():
            metin = " ".join(bilgi["kelimeler"])
            fiyat = fiyat_bul(metin)

            if fiyat is not None:
                fiyatlar.append({
                    "x": bilgi["x"],
                    "y": bilgi["y"],
                    "fiyat": fiyat
                })

        for fiyat in fiyatlar:
            adaylar = []

            for bilgi in satirlar.values():
                metin = " ".join(bilgi["kelimeler"]).strip()

                if fiyat_bul(metin) is not None:
                    continue

                if not turkce_mi(metin):
                    continue

                if bilgi["y"] >= fiyat["y"]:
                    continue

                if abs(bilgi["x"] - fiyat["x"]) > 45:
                    continue

                mesafe = fiyat["y"] - bilgi["y"]

                if mesafe <= 100:
                    adaylar.append((mesafe, metin))

            if not adaylar:
                continue

            adaylar.sort(key=lambda x: x[0])
            isim = adaylar[0][1]

            if len(isim) < 3:
                continue

            urunler.append({
                "isim": isim,
                "fiyat": fiyat["fiyat"],
                "sayfa": sayfa_no
            })

    pdf.close()
    return urunler


def main():
    urunler = get_meals()

    print("\nPDF ÜRÜN LİSTESİ")
    print("=" * 55)

    for urun in urunler:
        print(
            f'{urun["isim"]} | '
            f'{urun["fiyat"]:.2f} TL | '
            f'Sayfa {urun["sayfa"]}'
        )

    print("=" * 55)
    print("Toplam ürün:", len(urunler))


if __name__ == "__main__":
    main()