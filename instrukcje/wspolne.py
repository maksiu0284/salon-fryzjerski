import os
from pathlib import Path

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    CondPageBreak,
    Image,
    KeepTogether,
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

KATALOG = Path(__file__).resolve().parent
ZRZUTY = KATALOG / "zrzuty"
FONTY = KATALOG / "fonty"

pdfmetrics.registerFont(TTFont("Noto", str(FONTY / "NotoSans-Regular.ttf")))
pdfmetrics.registerFont(TTFont("Noto-SemiBold", str(FONTY / "NotoSans-SemiBold.ttf")))
pdfmetrics.registerFont(TTFont("Noto-Bold", str(FONTY / "NotoSans-Bold.ttf")))
pdfmetrics.registerFontFamily("Noto", normal="Noto", bold="Noto-Bold", italic="Noto", boldItalic="Noto-Bold")

AKCENT = colors.HexColor("#4F7461")
AKCENT_JASNY = colors.HexColor("#DFE9E1")
TEKST = colors.HexColor("#1F2937")
SZARY = colors.HexColor("#5B6470")
LINIA = colors.HexColor("#D5DDE3")
OSTRZEZENIE_TLO = colors.HexColor("#FFF6E5")
OSTRZEZENIE_RAMKA = colors.HexColor("#C77700")
INFO_TLO = colors.HexColor("#EEF3EF")

SZEROKOSC = A4[0] - 36 * mm

S = {
    "tytul": ParagraphStyle("tytul", fontName="Noto-Bold", fontSize=26, leading=31, textColor=TEKST, spaceAfter=4),
    "podtytul": ParagraphStyle("podtytul", fontName="Noto", fontSize=12.5, leading=17, textColor=SZARY, spaceAfter=14),
    "h1": ParagraphStyle(
        "h1", fontName="Noto-Bold", fontSize=16, leading=20, textColor=AKCENT, spaceBefore=14, spaceAfter=6, keepWithNext=1
    ),
    "h2": ParagraphStyle(
        "h2", fontName="Noto-SemiBold", fontSize=12.5, leading=16, textColor=TEKST, spaceBefore=9, spaceAfter=3, keepWithNext=1
    ),
    "tekst": ParagraphStyle("tekst", fontName="Noto", fontSize=10, leading=14.2, textColor=TEKST, spaceAfter=5),
    "lista": ParagraphStyle("lista", fontName="Noto", fontSize=10, leading=14, textColor=TEKST),
    "podpis": ParagraphStyle(
        "podpis", fontName="Noto", fontSize=8.5, leading=11, textColor=SZARY, alignment=TA_LEFT, spaceBefore=2
    ),
    "ramka": ParagraphStyle("ramka", fontName="Noto", fontSize=9.6, leading=13.5, textColor=TEKST),
    "tab": ParagraphStyle("tab", fontName="Noto", fontSize=9, leading=12, textColor=TEKST),
    "tab_nag": ParagraphStyle("tab_nag", fontName="Noto-SemiBold", fontSize=9, leading=12, textColor=colors.white),
    "spis": ParagraphStyle("spis", fontName="Noto", fontSize=10.5, leading=16, textColor=TEKST),
}


def p(tekst, styl="tekst"):
    return Paragraph(tekst, S[styl])


def h1(tekst):
    return [CondPageBreak(118 * mm), Paragraph(tekst, S["h1"])]


def h2(tekst, obraz_dalej=False):
    return [CondPageBreak(110 * mm if obraz_dalej else 40 * mm), Paragraph(tekst, S["h2"])]


def punkty(elementy, numerowane=False):
    pozycje = [ListItem(Paragraph(e, S["lista"]), leftIndent=14) for e in elementy]
    if numerowane:
        return ListFlowable(
            pozycje,
            bulletType="1",
            bulletFormat="%s.",
            bulletFontName="Noto-SemiBold",
            bulletFontSize=10,
            bulletColor=AKCENT,
            leftIndent=16,
            spaceBefore=1,
            spaceAfter=6,
        )
    return ListFlowable(
        pozycje,
        bulletType="bullet",
        start="•",
        bulletFontName="Noto",
        bulletFontSize=10,
        bulletColor=AKCENT,
        leftIndent=14,
        spaceBefore=1,
        spaceAfter=6,
    )


def ramka(tekst, rodzaj="info", tytul=None):
    tlo, kreska = (OSTRZEZENIE_TLO, OSTRZEZENIE_RAMKA) if rodzaj == "uwaga" else (INFO_TLO, AKCENT)
    tresc = (f"<b>{tytul}</b><br/>" if tytul else "") + tekst
    t = Table([[Paragraph(tresc, S["ramka"])]], colWidths=[SZEROKOSC])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), tlo),
                ("LINEBEFORE", (0, 0), (0, -1), 3, kreska),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return KeepTogether([Spacer(1, 3), t, Spacer(1, 7)])


def tabela(naglowki, wiersze, szerokosci):
    dane = [[Paragraph(n, S["tab_nag"]) for n in naglowki]]
    dane += [[Paragraph(str(k), S["tab"]) for k in w] for w in wiersze]
    suma = sum(szerokosci)
    t = Table(dane, colWidths=[SZEROKOSC * s / suma for s in szerokosci], repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), AKCENT),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F8FA")]),
                ("GRID", (0, 0), (-1, -1), 0.4, LINIA),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return [t, Spacer(1, 8)]


def obraz(plik, szerokosc_mm, podpis=None, przyciecie=None, max_wys_mm=None):
    sciezka = ZRZUTY / plik
    im = PILImage.open(sciezka)
    if przyciecie:
        im = im.crop(przyciecie)
        sciezka = ZRZUTY / f"_c_{przyciecie[0]}_{przyciecie[1]}_{przyciecie[2]}_{przyciecie[3]}_{plik}"
        im.save(sciezka)
    w, h = im.size
    szer = szerokosc_mm * mm
    wys = szer * h / w
    if max_wys_mm and wys > max_wys_mm * mm:
        wys = max_wys_mm * mm
        szer = wys * w / h
    img = Image(str(sciezka), width=szer, height=wys)
    img.hAlign = "CENTER"
    ramka_obrazu = Table([[img]], colWidths=[szer + 2])
    ramka_obrazu.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.6, LINIA),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    elementy = [Spacer(1, 4), ramka_obrazu]
    if podpis:
        st = ParagraphStyle("pc", parent=S["podpis"], alignment=1)
        elementy.append(Paragraph(podpis, st))
    elementy.append(Spacer(1, 8))
    return KeepTogether(elementy)


def obrazy_obok(pozycje, wys_mm):
    komorki, podpisy, szer = [], [], []
    for pozycja in pozycje:
        plik, podpis, przyciecie = pozycja[:3]
        wys_el = pozycja[3] if len(pozycja) > 3 else wys_mm
        sciezka = ZRZUTY / plik
        im = PILImage.open(sciezka)
        if przyciecie:
            im = im.crop(przyciecie)
            sciezka = ZRZUTY / f"_c_{przyciecie[0]}_{przyciecie[1]}_{przyciecie[2]}_{przyciecie[3]}_{plik}"
            im.save(sciezka)
        w, h = im.size
        wys = wys_el * mm
        s_ = wys * w / h
        komorki.append(Image(str(sciezka), width=s_, height=wys))
        podpisy.append(Paragraph(podpis, ParagraphStyle("pc2", parent=S["podpis"], alignment=1)))
        szer.append(s_ + 8)
    suma = sum(szer)
    if suma > SZEROKOSC:
        skala = SZEROKOSC / suma
        for img in komorki:
            img.drawWidth *= skala
            img.drawHeight *= skala
        szer = [s_ * skala for s_ in szer]
    t = Table([komorki, podpisy], colWidths=szer)
    t.setStyle(
        TableStyle(
            [
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, 0), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
            ]
        )
    )
    return KeepTogether([Spacer(1, 4), t, Spacer(1, 8)])


def zbuduj(plik_pdf, tytul_dok, podtytul, odbiorca, tresc):
    def stopka(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(LINIA)
        canvas.setLineWidth(0.5)
        canvas.line(18 * mm, 14 * mm, A4[0] - 18 * mm, 14 * mm)
        canvas.setFont("Noto", 8)
        canvas.setFillColor(SZARY)
        canvas.drawString(18 * mm, 9.5 * mm, f"Salon Fryzjerski · {tytul_dok}")
        canvas.drawRightString(A4[0] - 18 * mm, 9.5 * mm, f"Strona {doc.page}")
        canvas.restoreState()

    def pierwsza(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(AKCENT)
        canvas.rect(0, A4[1] - 9 * mm, A4[0], 9 * mm, stroke=0, fill=1)
        canvas.restoreState()
        stopka(canvas, doc)

    doc = SimpleDocTemplate(
        str(plik_pdf),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
        title=f"Salon Fryzjerski – {tytul_dok}",
        author="Maksymilian Staszewski",
        subject=podtytul,
    )
    naglowek = [
        Spacer(1, 6 * mm),
        Paragraph(f"<font color='#4F7461'>SALON FRYZJERSKI</font>", ParagraphStyle("nad", parent=S["podtytul"], fontName="Noto-SemiBold", fontSize=10, spaceAfter=2)),
        Paragraph(tytul_dok, S["tytul"]),
        Paragraph(podtytul, S["podtytul"]),
        Paragraph(f"<b>Dla kogo:</b> {odbiorca}", S["tekst"]),
        Paragraph("<b>Wersja programu:</b> 4.0.1 (listopad 2026) · autor: Maksymilian Staszewski · licencja GPL-3.0", S["tekst"]),
        Spacer(1, 4),
    ]
    doc.build(naglowek + tresc, onFirstPage=pierwsza, onLaterPages=stopka)


__all__ = [
    "PageBreak",
    "Spacer",
    "p",
    "h1",
    "h2",
    "punkty",
    "ramka",
    "tabela",
    "obraz",
    "obrazy_obok",
    "zbuduj",
    "KATALOG",
    "os",
]
