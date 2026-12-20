"""Podgląd realnego zapisu w transakcji, zawsze wycofanej przed pokazaniem użytkownikowi."""
from ..baza import transakcja, wiersze
from ..narzedzia import dzisiaj, kwota


class _WycofajPodglad(Exception):
    def __init__(self,wynik):
        self.wynik=wynik


def stan(conn):
    from .rozliczenia import miesiace_z_danymi, raport_miesiaca
    from .wynagrodzenia import nastepny_miesiac
    miesiace=set(miesiace_z_danymi(conn)) | {dzisiaj().isoformat()[:7],nastepny_miesiac()}
    raporty={}
    for m in sorted(miesiace):
        r=raport_miesiaca(conn,m)
        raporty[m]={k:r["Salon"][k] for k in ("Przychód brutto","Koszty razem","Wynagrodzenia razem","Wynik salonu")}
        raporty[m]["Zaliczki i wypłaty"]=kwota(sum(p["Zaliczki"]+p["Wypłacono"] for p in r["Pracownicy"]))
    partie={p["id"]:{k:p[k] for k in ("produkt_id","pozostalo","cena_brutto","dokument_id")}
            for p in wiersze(conn,"SELECT * FROM partie")}
    return {"raporty":raporty,"partie":partie}


def roznice(przed,po):
    rows=[]
    for obszar in ("raporty","partie"):
        for ident in sorted(set(przed[obszar])|set(po[obszar]),key=str):
            a,b=przed[obszar].get(ident,{}),po[obszar].get(ident,{})
            for pole in sorted(set(a)|set(b)):
                if a.get(pole)!=b.get(pole):
                    rows.append({"obszar":obszar,"id":ident,"pole":pole,"przed":a.get(pole,"brak"),"po":b.get(pole,"brak")})
    return rows


def zapisu(conn,akcja):
    if conn.in_transaction:
        raise ValueError("Podgląd wymaga osobnej transakcji.")
    try:
        with transakcja(conn):
            przed=stan(conn)
            akcja()
            raise _WycofajPodglad(roznice(przed,stan(conn)))
    except _WycofajPodglad as e:
        return e.wynik
