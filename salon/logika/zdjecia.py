import io
from pathlib import Path

from PIL import Image, ImageOps

from ..konfiguracja import JAKOSC_ZDJECIA, MAKS_ROZMIAR_ZDJECIA, MAKS_WIELKOSC_PLIKU, katalog_zdjec


DOZWOLONE_FORMATY = ("JPEG", "PNG", "WEBP")  # JPEG obejmuje też MPO (odmiana JPG z części telefonów)
MAKS_PIKSELI = 50_000_000  # po zmniejszeniu JPEG przy odczycie; PNG i WEBP od razu


class BladZdjecia(ValueError):
    pass


def zapisz_zdjecie(dane: bytes, data_wizyty: str, wizyta_id: int, rodzaj: str) -> str:
    if rodzaj not in ("przed", "po"):
        raise BladZdjecia("Nieznany rodzaj zdjęcia.")
    if not dane:
        raise BladZdjecia("Plik zdjęcia jest pusty.")
    if len(dane) > MAKS_WIELKOSC_PLIKU:
        raise BladZdjecia("Zdjęcie jest za duże (maksymalnie 25 MB).")
    try:
        obraz = Image.open(io.BytesIO(dane), formats=DOZWOLONE_FORMATY)
        if obraz.format in ("JPEG", "MPO"):
            obraz.draft("RGB", (MAKS_ROZMIAR_ZDJECIA * 2, MAKS_ROZMIAR_ZDJECIA * 2))
        if obraz.size[0] * obraz.size[1] > MAKS_PIKSELI:
            raise BladZdjecia("Zdjęcie ma zbyt dużą rozdzielczość – zmniejsz je i spróbuj ponownie.")
        obraz = ImageOps.exif_transpose(obraz)
        obraz = obraz.convert("RGB")
    except BladZdjecia:
        raise
    except Exception as blad:
        raise BladZdjecia("Nie udało się odczytać zdjęcia – wybierz plik JPG lub PNG.") from blad
    obraz.thumbnail((MAKS_ROZMIAR_ZDJECIA, MAKS_ROZMIAR_ZDJECIA))
    rok, miesiac = data_wizyty[:4], data_wizyty[5:7]
    wzgledna = f"{rok}/{miesiac}/wizyta_{int(wizyta_id)}_{rodzaj}.jpg"
    sciezka = katalog_zdjec() / wzgledna
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    obraz.save(sciezka, "JPEG", quality=JAKOSC_ZDJECIA, optimize=True)
    return wzgledna


def sciezka_zdjecia(wzgledna: str | None) -> Path | None:
    if not wzgledna:
        return None
    baza = katalog_zdjec().resolve()
    pelna = (baza / wzgledna).resolve()
    if baza not in pelna.parents or not pelna.is_file():
        return None
    return pelna


def usun_zdjecie(wzgledna: str | None) -> None:
    sciezka = sciezka_zdjecia(wzgledna)
    if sciezka:
        sciezka.unlink(missing_ok=True)
