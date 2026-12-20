"""Wznawialny kreator właścicielki. Każda decyzja jest zapisywana w historii."""
import json
import sqlite3
from fastapi import APIRouter, Depends, Request
from ..baza import wiersz, wiersze, transakcja, zapisz_historie
from ..konfiguracja import KATEGORIE_KOSZTOW
from ..logika import aktualizacja, wynagrodzenia, koszty
from ..narzedzia import kwota, liczba, teraz_tekst, data_iso
from .wspolne import baza, wymagaj, formularz, strona, komunikat, przekieruj, pobranie

trasy = APIRouter()
TABELE = {"usluga":"wizyty_uslugi","koszt":"koszty","skladnik":"skladniki_wynagrodzen","partia":"partie","rezerwacja":"rezerwacje",
          "pracownik":"pracownicy","fifo":"wizyty","faktura":"dokumenty_zakupu","raport":"rozliczenia_miesieczne"}


def dane_pozycji(conn,u):
    t = TABELE.get(u["typ"])
    if not t:
        return {}
    d = wiersz(conn,f"SELECT * FROM {t} WHERE rowid=?", (u["obiekt_id"],)) or {}
    # Nie ujawniamy skrótów haseł/PIN ani pełnych XML na stronie.
    for k in ("pin","oryginal_xml","raport_json"):
        d.pop(k,None)
    return d


@trasy.get("/uzgodnienie")
async def lista(request: Request, conn=Depends(baza)):
    u = wymagaj(request,conn,wlascicielka=True)
    lista = wiersze(conn,"SELECT * FROM uzgodnienia ORDER BY decyzja!='',id")
    ident = int(request.query_params.get("id") or 0)
    teraz = next((x for x in lista if x["id"]==ident),None) or next((x for x in lista if not x["decyzja"]),None)
    d = dane_pozycji(conn,teraz) if teraz else {}
    stawki = wiersze(conn,"SELECT * FROM stawki_historia WHERE pracownik_id=? ORDER BY od_miesiaca",
                    (d.get("id"),)) if teraz and teraz["typ"]=="pracownik" else []
    fifo = []
    if teraz and teraz["typ"]=="fifo":
        for t in ("wizyty_materialy","wizyty_sprzedaz"):
            for x in wiersze(conn,f"SELECT a.*,p.nazwa FROM {t} a JOIN produkty p ON p.id=a.produkt_id WHERE wizyta_id=?", (d["id"],)):
                x["tabela"] = t
                fifo.append(x)
    return strona(request,"uzgodnienie.html",conn,{"uzytkownik":u,"lista":lista,"teraz":teraz,"d":d,
                  "stawki":stawki,"fifo":fifo,"kategorie":KATEGORIE_KOSZTOW,
                  "pozostalo":sum(not x["decyzja"] for x in lista),"wymagane":aktualizacja.wymagane(conn),
                  "zespol":wiersze(conn,"SELECT id,nazwa FROM pracownicy ORDER BY nazwa"),
                  "powiazane_wizyty":wiersze(conn,"SELECT * FROM wizyty WHERE rezerwacja_id=?", (d.get("id"),))
                    if teraz and teraz["typ"]=="rezerwacja" else []})


def zapisz_decyzje(conn,ident,f,kto):
    u = wiersz(conn,"SELECT * FROM uzgodnienia WHERE id=?", (ident,))
    if not u or not aktualizacja.wymagane(conn):
        raise ValueError("Brak otwartej pozycji uzgodnienia.")
    if not (f.get("uwagi") or "").strip():
        raise ValueError("Podaj uzasadnienie lub dokument, na podstawie którego potwierdzasz dane.")
    t,oid = u["typ"],u["obiekt_id"]
    before = dane_pozycji(conn,u)
    with transakcja(conn):
        if not before and t in TABELE:
            if not f.get("zatwierdz"):
                raise ValueError("Potwierdź, że pozycja została zarchiwizowana.")
        elif t=="rezerwacja":
            from ..logika import wizyty, magazyn
            rows=wiersze(conn,"SELECT id FROM wizyty WHERE rezerwacja_id=?", (oid,))
            keep=int(f.get("wlasciwa_wizyta") or 0)
            action=f.get("pozostale")
            if keep not in [r["id"] for r in rows] or action not in ("odlacz","archiwizuj"):
                raise ValueError("Wybierz właściwą wizytę i sposób uzgodnienia pozostałych.")
            conn.execute("UPDATE rezerwacje SET wizyta_id=? WHERE id=?", (keep,oid))
            for row in rows:
                wid=row["id"]
                if wid==keep:
                    continue
                if action=="odlacz":
                    conn.execute("UPDATE wizyty SET rezerwacja_id=NULL WHERE id=?", (wid,))
                else:
                    w=wizyty.pobierz(conn,wid)
                    conn.execute("INSERT INTO wizyty_archiwalne VALUES(?,?,?,?,?)",
                                 (wid,json.dumps(w,ensure_ascii=False),f["uwagi"],kto,teraz_tekst()))
                    magazyn.cofnij_wydania_wizyty(conn,wid,kto)
                    conn.execute("DELETE FROM wizyty WHERE id=?", (wid,))
                    conn.execute("UPDATE uzgodnienia SET decyzja='archiwum',uwagi=?,kto=?,czas=? "
                                 "WHERE (typ='fifo' AND obiekt_id=?)",
                                 (f"Zarchiwizowano duplikat wizyty w uzgodnieniu #{ident}",kto,teraz_tekst(),wid))
        elif t=="usluga":
            rodzaj = f.get("rodzaj")
            if rodzaj not in ("Damska","Męska"):
                raise ValueError("Wybierz rodzaj usługi.")
            conn.execute("UPDATE wizyty_uslugi SET rodzaj=? WHERE id=?", (rodzaj,oid))
            for r,pole in (("Damska","suma_damskie"),("Męska","suma_meskie")):
                conn.execute(f"UPDATE wizyty SET {pole}=(SELECT COALESCE(SUM(cena),0) FROM wizyty_uslugi WHERE wizyta_id=? AND rodzaj=?) WHERE id=?",
                             (before["wizyta_id"],r,before["wizyta_id"]))
        elif t=="koszt":
            status = f.get("status")
            if status not in ("zachowaj","anuluj","rozrachunek"):
                raise ValueError("Wybierz, czy koszt pozostaje w rozliczeniu.")
            dt = data_iso(f.get("data"))
            val = kwota(liczba(f.get("kwota")))
            if not dt or f.get("kategoria") not in KATEGORIE_KOSZTOW:
                raise ValueError("Sprawdź datę i kategorię.")
            conn.execute("UPDATE koszty SET data=?,kwota=?,kwota_netto=?,kategoria=?,anulowany=? WHERE id=?",
                         (dt,val,val,f["kategoria"],int(status!="zachowaj"),oid))
            token=f"uzgodnienie-koszt-{oid}"
            conn.execute("DELETE FROM skladniki_wynagrodzen WHERE formularz_id=?", (token,))
            if status=="rozrachunek":
                pid=int(f.get("pracownik_id") or 0)
                m=wynagrodzenia.miesiac_poprawny(f.get("miesiac"))
                typ=f.get("rozrachunek_typ")
                if typ not in ("Zaliczka","Wypłata") or not wiersz(conn,"SELECT id FROM pracownicy WHERE id=?", (pid,)):
                    raise ValueError("Wskaż osobę, miesiąc i rodzaj rozrachunku.")
                conn.execute("INSERT INTO skladniki_wynagrodzen(pracownik_id,miesiac,typ,opis,kwota,utworzono,formularz_id,data_platnosci) VALUES(?,?,?,?,?,?,?,?)",
                             (pid,m,typ,f"Uzgodnienie kosztu #{oid}: {f['uwagi']}",val,teraz_tekst(),token,dt))
            if f.get("faktura") and status=="zachowaj":
                if before.get("dokument_id"):
                    raise ValueError("Ten koszt ma dokument. Dane faktury uzgodnij w jego osobnej pozycji.")
                key = koszty.klucz_faktury(f.get("wystawca"),f.get("numer"))
                if koszty.dokument_istnieje(conn,f.get("wystawca"),f.get("numer")):
                    raise ValueError("Dokument już istnieje. Powiąż koszt w pozycji faktury, nie twórz drugiego.")
                did = conn.execute("INSERT INTO dokumenty_zakupu(numer,sprzedawca,nip_sprzedawcy,data,kwota_brutto,kwota_netto,klucz,koszt_id,przyjeto) VALUES(?,?,?,?,?,?,?,?,?)",
                                   (f["numer"],f["wystawca"],f["wystawca"],dt,val,val,key,oid,teraz_tekst())).lastrowid
                conn.execute("UPDATE koszty SET dokument_id=? WHERE id=?", (did,oid))
        elif t=="skladnik":
            typ = f.get("typ")
            if typ not in ("Dodatek","Potrącenie","Zaliczka","Wypłata"):
                raise ValueError("Wybierz poprawny typ.")
            val = kwota(liczba(f.get("kwota")))
            m = wynagrodzenia.miesiac_poprawny(f.get("miesiac"))
            if val<=0:
                raise ValueError("Kwota musi być dodatnia.")
            conn.execute("UPDATE skladniki_wynagrodzen SET typ=?,kwota=?,miesiac=? WHERE id=?", (typ,val,m,oid))
        elif t=="pracownik":
            if f.get("od_miesiaca"):
                wynagrodzenia.zapisz_stawki(conn,oid,f["od_miesiaca"],liczba(f.get("podstawa")),
                                          liczba(f.get("damskie")),liczba(f.get("meskie")),liczba(f.get("sprzedaz")),kto)
            if f.get("zatrudniony_od"):
                dt = data_iso(f["zatrudniony_od"])
                if not dt:
                    raise ValueError("Sprawdź datę zatrudnienia.")
                conn.execute("UPDATE pracownicy SET utworzono=? WHERE id=?", (dt,oid))
            if not before["aktywny"]:
                dt = data_iso(f.get("nieaktywny_od"))
                if not dt:
                    raise ValueError("Podaj datę zakończenia pracy nieaktywnej osoby.")
                conn.execute("UPDATE pracownicy SET nieaktywny_od=? WHERE id=?", (dt,oid))
        elif t=="fifo":
            sums = []
            for table in ("wizyty_materialy","wizyty_sprzedaz"):
                suma = 0
                for x in wiersze(conn,f"SELECT * FROM {table} WHERE wizyta_id=?", (oid,)):
                    val = kwota(liczba(f.get(f"{table}_{x['id']}")))
                    if val < 0:
                        raise ValueError("Koszt FIFO nie może być ujemny.")
                    conn.execute(f"UPDATE {table} SET koszt=? WHERE id=?", (val,x["id"]))
                    suma += val
                sums.append(kwota(suma))
            conn.execute("UPDATE wizyty SET koszt_materialow=?,koszt_sprzedanych=?,platnik_vat=0 WHERE id=?", (*sums,oid))
        elif t=="partia":
            pozostalo=liczba(f.get("pozostalo")); cena=liczba(f.get("cena_brutto"))
            import math
            if not all(math.isfinite(v) and v>=0 for v in (pozostalo,cena)):
                raise ValueError("Stan i cena muszą być skończone i nieujemne.")
            conn.execute("UPDATE partie SET pozostalo=?,cena_brutto=? WHERE id=?", (pozostalo,cena,oid))
            conn.execute("INSERT INTO ruchy_magazynu(czas,produkt_id,partia_id,ilosc,cena_netto,cena_brutto,typ,opis,uzytkownik) VALUES(?,?,?,?,?,?,?,?,?)",
                         (teraz_tekst(),before["produkt_id"],oid,pozostalo-before["pozostalo"],cena,cena,
                          "uzgodnienie",f["uwagi"],kto))
        elif t=="faktura" and f.get("duplikat_id"):
            original=wiersz(conn,"SELECT * FROM dokumenty_zakupu WHERE id=?",(int(f["duplikat_id"]),))
            if not original or original["id"]==oid or original["rodzaj"]=="DUPLIKAT_ARCHIWALNY":
                raise ValueError("Wskaż inny, właściwy dokument.")
            conn.execute("UPDATE dokumenty_zakupu SET klucz=NULL,rodzaj='DUPLIKAT_ARCHIWALNY',pierwotna_id=?,magazyn_przyjety=1 WHERE id=?",
                         (original["id"],oid))
            if before["koszt_id"] and before["koszt_id"]!=original["koszt_id"]:
                conn.execute("UPDATE koszty SET anulowany=1 WHERE id=?", (before["koszt_id"],))
        elif t=="faktura":
            kid = int(f.get("koszt_id") or 0)
            koszt = wiersz(conn,"SELECT * FROM koszty WHERE id=? AND anulowany=0", (kid,))
            if not koszt or kwota(koszt["kwota"]) != kwota(before["kwota_brutto"]):
                raise ValueError("Wskaż nieanulowany koszt o pełnej kwocie brutto faktury.")
            if koszt["data"]!=before["data"]:
                raise ValueError("Koszt XML KSeF musi mieć datę dokumentu. Popraw datę w pozycji kosztu.")
            if koszt["dokument_id"] not in (None,oid):
                raise ValueError("Koszt powiązano już z innym dokumentem. Uzgodnij duplikaty przed kontynuacją.")
            key = koszty.klucz_faktury(f.get("wystawca"),f.get("numer"))
            duplicate = koszty.dokument_istnieje(conn,f.get("wystawca"),f.get("numer"))
            if duplicate and duplicate["id"] != oid:
                raise ValueError("Istnieje drugi dokument o tym wystawcy i numerze. Nie można automatycznie scalić dokumentów.")
            conn.execute("UPDATE dokumenty_zakupu SET klucz=?,numer=?,nip_sprzedawcy=?,koszt_id=?,magazyn_przyjety=1 WHERE id=?",
                         (key,f["numer"],f["wystawca"],kid,oid))
            conn.execute("UPDATE koszty SET dokument_id=? WHERE id=?", (oid,kid))
            conn.execute("UPDATE partie SET dokument_id=? WHERE dokument=? OR (?!='' AND dokument=?)",
                         (oid,before["numer"],before["numer_ksef"] or "",before["numer_ksef"] or ""))
        elif t=="raport":
            conn.execute("UPDATE rozliczenia_miesieczne SET nieaktualne=1 WHERE rowid=?", (oid,))
        elif t!="zasady":
            raise ValueError("Nierozpoznany rodzaj uzgodnienia.")
        decyzja = "potwierdzono" if f.get("zatwierdz") else ""
        conn.execute("UPDATE uzgodnienia SET decyzja=?,uwagi=?,kto=?,czas=? WHERE id=?",
                     (decyzja,f["uwagi"].strip(),kto,teraz_tekst(),ident))
        zapisz_historie(conn,kto,"uzgodnienie",ident,"Uzgodnienie danych 4.1",{"przed":before,"formularz":f})


@trasy.post("/uzgodnienie/{ident}")
async def decyzja(ident: int, request: Request, conn=Depends(baza)):
    u = wymagaj(request,conn,wlascicielka=True)
    f = await formularz(request)
    try:
        if not f.get("potwierdz_podglad"):
            from ..logika.podglad import zapisu
            zmiany=zapisu(conn,lambda:zapisz_decyzje(conn,ident,f,u["nazwa"]))
            return strona(request,"podglad_zmian.html",conn,{"uzytkownik":u,"tytul":f"Uzgodnienie #{ident}",
                          "dane":f,"zmiany":zmiany,"akcja":f"/uzgodnienie/{ident}","powrot":f"/uzgodnienie?id={ident}"})
        zapisz_decyzje(conn,ident,f,u["nazwa"])
        komunikat(request,"Zapisano decyzję. Możesz wrócić do niej przed zakończeniem kreatora.")
    except (ValueError, sqlite3.IntegrityError) as e:
        komunikat(request,str(e),"blad")
        return przekieruj(f"/uzgodnienie?id={ident}")
    return przekieruj("/uzgodnienie")


@trasy.get("/uzgodnienie/archiwum/wizyty")
async def archiwum(request: Request, conn=Depends(baza)):
    wymagaj(request,conn,wlascicielka=True)
    rows=wiersze(conn,"SELECT * FROM wizyty_archiwalne")
    return pobranie(json.dumps(rows,ensure_ascii=False,indent=2).encode("utf-8"),
                    "archiwum-duplikatow-wizyt.json","application/json")


@trasy.post("/uzgodnienie/koniec/zatwierdz")
async def koniec(request: Request, conn=Depends(baza)):
    u = wymagaj(request,conn,wlascicielka=True)
    f = await formularz(request)
    try:
        if not f.get("potwierdz"):
            raise ValueError("Potwierdź kompletność i poprawność uzgodnienia.")
        aktualizacja.zakoncz(conn,u["nazwa"])
        komunikat(request,"Uzgodnienie zakończone. Historyczne raporty wymagają jawnego przeliczenia.")
        return przekieruj("/finanse")
    except ValueError as e:
        komunikat(request,str(e),"blad")
        return przekieruj("/uzgodnienie")
