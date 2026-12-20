"""Regresje specyfikacji 1.2; wyłącznie syntetyczne bazy w tmp_path."""
from datetime import date
import copy
import sqlite3
import pytest
from fastapi.testclient import TestClient
from salon.baza import wiersz, wartosc, zapisz_ustawienie
from salon.konfiguracja import KATEGORIE_KOSZTOW
from salon.logika import wizyty, magazyn, rozliczenia, wynagrodzenia, koszty, ksef, aktualizacja
from salon.narzedzia import zakres_miesiaca, kwota
from test_nowe_moduly import FAKTURA

D = date.today().isoformat()
M = D[:7]


def dane(s, **extra):
    d = dict(data=D,godzina="10:00",pracownik_id=s["anna"]["id"],anonimowy=True,platnosc="Gotówka",
             uslugi=[dict(usluga_id=s["uslugi"]["m"],nazwa="Strzyżenie męskie",rodzaj="Męska",cena=100,czas_min=30)])
    d.update(extra)
    return d


@pytest.fixture
def http(conn,salon):
    from salon.web.aplikacja import utworz_aplikacje
    with TestClient(utworz_aplikacje()) as c:
        c.post("/logowanie",data={"profil":salon["wl"]["id"],"pin":"111111"})
        c.post("/tryb-administratora",data={"haslo":"Bardzo-dobre-haslo1","powrot":"/wiecej"})
        yield c


def test_kwoty_half_up_i_nieskonczonosc():
    assert kwota("2,675")==2.68
    for x in ("NaN","inf","-inf"):
        with pytest.raises(ValueError):
            kwota(x)


def test_meska_i_domyslna_z_cennika(conn,salon):
    d=dane(salon); del d["uslugi"][0]["rodzaj"]
    wid,_=wizyty.zapisz_wizyte(conn,d,salon["anna"])
    assert wizyty.pobierz(conn,wid)["suma_meskie"]==100
    assert wynagrodzenia.pensja(conn,salon["anna"]["id"],M)["Prowizja męskie"]==30


def test_bledna_kategoria_nie_jest_damska(conn,salon):
    d=dane(salon); d["uslugi"][0]["rodzaj"]="?"
    with pytest.raises(wizyty.BladWizyty):
        wizyty.zapisz_wizyte(conn,d,salon["anna"])
    assert wartosc(conn,"SELECT COUNT(*) FROM wizyty")==0


def test_podobne_anonimowe_bez_rezerwacji(conn,salon):
    for _ in range(2):
        wizyty.zapisz_wizyte(conn,dane(salon),salon["anna"])
    assert wartosc(conn,"SELECT COUNT(*) FROM wizyty")==2


def test_rezerwacja_tylko_raz(conn,salon):
    rid=conn.execute("INSERT INTO rezerwacje(data,godzina,pracownik_id) VALUES(?,?,?)",
                     (D,"10:00",salon["anna"]["id"])).lastrowid
    wid,_=wizyty.zapisz_wizyte(conn,dane(salon,rezerwacja_id=rid),salon["anna"])
    with pytest.raises(wizyty.BladWizyty,match="już"):
        wizyty.zapisz_wizyte(conn,dane(salon,rezerwacja_id=rid),salon["anna"])
    assert wartosc(conn,"SELECT COUNT(*) FROM wizyty")==1
    assert wartosc(conn,"SELECT wizyta_id FROM rezerwacje WHERE id=?",(rid,))==wid


def test_notatka_nie_przelicza_fifo(conn,salon):
    magazyn.przyjmij_partie(conn,1,100,1,2,data="2020-01-01")
    d=dane(salon,materialy=[dict(produkt_id=1,ilosc=10)])
    wid,_=wizyty.zapisz_wizyte(conn,d,salon["anna"])
    before=[tuple(x) for x in conn.execute("SELECT * FROM ruchy_magazynu")]
    magazyn.przyjmij_partie(conn,1,100,3,5,data="2019-01-01")
    before=[tuple(x) for x in conn.execute("SELECT * FROM ruchy_magazynu")]
    d["uwagi"]="Poprawiona notatka"
    wizyty.aktualizuj_wizyte(conn,wid,d,salon["anna"])
    assert before==[tuple(x) for x in conn.execute("SELECT * FROM ruchy_magazynu")]
    assert wizyty.pobierz(conn,wid)["koszt_materialow"]==20


def test_zaliczka_nie_jest_kosztem(conn,salon):
    pid=salon["anna"]["id"]
    before=rozliczenia.raport_miesiaca(conn,M)["Salon"]["Wynik salonu"]
    wynagrodzenia.dodaj_skladnik(conn,pid,M,"Zaliczka",100,"przekazana","test")
    p=wynagrodzenia.pensja(conn,pid,M)
    assert p["Należna pensja"]==1000 and p["Pozostało do wypłaty"]==900
    assert before==rozliczenia.raport_miesiaca(conn,M)["Salon"]["Wynik salonu"]
    assert wartosc(conn,"SELECT COUNT(*) FROM koszty")==0


@pytest.mark.parametrize("typ,val",[("Zaliczka",1001),("Potrącenie",1001),("Wypłata",10)])
def test_blokady_pensji(conn,salon,typ,val):
    with pytest.raises(ValueError):
        wynagrodzenia.dodaj_skladnik(conn,salon["anna"]["id"],M,typ,val,"test","test")
    assert wartosc(conn,"SELECT COUNT(*) FROM skladniki_wynagrodzen")==0


def test_wyplata_po_miesiacu_raz(conn,salon):
    pid=salon["anna"]["id"]; m="2020-01"
    conn.execute("UPDATE pracownicy SET utworzono='2019-01-01' WHERE id=?",(pid,))
    wynagrodzenia.dodaj_skladnik(conn,pid,m,"Zaliczka",200,"test","test")
    before=rozliczenia.raport_miesiaca(conn,m)["Salon"]["Wynik salonu"]
    wynagrodzenia.wyplac_pozostale(conn,pid,m,"test")
    assert wynagrodzenia.pensja(conn,pid,m)["Pozostało do wypłaty"]==0
    assert before==rozliczenia.raport_miesiaca(conn,m)["Salon"]["Wynik salonu"]
    with pytest.raises(ValueError):
        wynagrodzenia.wyplac_pozostale(conn,pid,m,"test")


def test_historia_i_jednorazowa_podstawa(conn,salon):
    from salon.logika.pracownicy import zmien_stawki
    pid=salon["anna"]["id"]
    zmien_stawki(conn,pid,2000,50,60,20,"test")
    assert wynagrodzenia.stawki(conn,pid,M)["podstawa"]==1000
    n=wynagrodzenia.nastepny_miesiac()
    assert wynagrodzenia.stawki(conn,pid,n)["prowizja_meskie"]==60
    wynagrodzenia.korekta_podstawy(conn,pid,M,500,"niepełny miesiąc","test")
    assert wynagrodzenia.stawki(conn,pid,M)["podstawa"]==500
    assert wynagrodzenia.stawki(conn,pid,n)["podstawa"]==2000


def test_raport_pelnych_miesiecy_bez_wizyt(conn,salon):
    conn.execute("UPDATE pracownicy SET utworzono='2019-01-01'")
    r=rozliczenia.raport_okresu(conn,"2020-01-15","2020-02-15")
    assert (r["Od"],r["Do"])==("2020-01-01","2020-02-29")
    assert r["Salon"]["Wynagrodzenia razem"]==2000


def test_wynik_nie_odejmuje_fifo_drugi_raz(conn,salon):
    magazyn.przyjmij_partie(conn,1,100,1,2)
    wizyty.zapisz_wizyte(conn,dane(salon,materialy=[dict(produkt_id=1,ilosc=10)]),salon["anna"])
    koszty.dodaj_koszt(conn,D,KATEGORIE_KOSZTOW[0],"czynsz",20,"test")
    r=rozliczenia.raport_miesiaca(conn,M)["Salon"]
    assert r["Wynik salonu"]==100-1030-20


def test_nieuzywany_tylko_zamowienie(conn,salon):
    conn.execute("UPDATE produkty SET min_stan=10 WHERE id=1")
    assert any(p["id"]==1 for p in magazyn.do_zamowienia(conn))
    p=magazyn.produkt(conn,1); p["czasowo_nieuzywany"]="1"
    magazyn.zapisz_produkt(conn,p,"test",1)
    assert not any(p["id"]==1 for p in magazyn.do_zamowienia(conn))
    assert any(p["id"]==1 for p in magazyn.lista_produktow(conn))
    p["czasowo_nieuzywany"]="0"; magazyn.zapisz_produkt(conn,p,"test",1)
    assert any(p["id"]==1 for p in magazyn.do_zamowienia(conn))


def test_duplikat_manualnej_faktury(conn,salon):
    kw=dict(faktura=True,numer="FV/1",wystawca="111-111-11-11")
    koszty.dodaj_koszt(conn,D,KATEGORIE_KOSZTOW[0],"test",123,"test",**kw)
    kw["wystawca"]="1111111111"
    with pytest.raises(ValueError):
        koszty.dodaj_koszt(conn,D,KATEGORIE_KOSZTOW[0],"test",123,"test",**kw)
    kw["wystawca"]="2222222222"
    koszty.dodaj_koszt(conn,D,KATEGORIE_KOSZTOW[0],"test",123,"test",**kw)
    assert wartosc(conn,"SELECT COUNT(*) FROM koszty")==2


def test_ksef_manualne_powiazanie_i_xml(conn,salon):
    f=ksef.czytaj_fakture(FAKTURA)
    kid=koszty.dodaj_koszt(conn,f.data,KATEGORIE_KOSZTOW[0],"test",f.kwota_brutto,"test",
                          faktura=True,numer=f.numer,wystawca=f.nip_sprzedawcy)
    with pytest.raises(ksef.BladFaktury):
        ksef.przyjmij(conn,f,{},"test")
    ksef.przyjmij(conn,f,{1:dict(produkt_id=1,przelicznik=60),2:dict(produkt_id="pomin")},"test",powiaz=True)
    assert wartosc(conn,"SELECT COUNT(*) FROM koszty")==1
    assert wartosc(conn,"SELECT oryginal_xml FROM dokumenty_zakupu")==FAKTURA
    assert wartosc(conn,"SELECT kwota FROM koszty")==147.6
    assert magazyn.stan(conn,1)==120
    with pytest.raises(ValueError):
        koszty.usun_koszt(conn,kid,"test")


def test_ksef_transakcja_cofa_koszt_i_dokument(conn,salon):
    f=ksef.czytaj_fakture(FAKTURA)
    with pytest.raises(ksef.BladFaktury):
        ksef.przyjmij(conn,f,{1:dict(produkt_id=1,przelicznik=-1)},"test")
    assert wartosc(conn,"SELECT COUNT(*) FROM koszty")==0
    assert wartosc(conn,"SELECT COUNT(*) FROM dokumenty_zakupu")==0


def test_korekta_wymaga_uzgodnienia_i_nie_odtwarza_dostawy(conn,salon):
    f=ksef.czytaj_fakture(FAKTURA)
    ksef.przyjmij(conn,f,{1:dict(produkt_id=1,przelicznik=60)},"test")
    pierwotna=wartosc(conn,"SELECT id FROM dokumenty_zakupu")
    partia=wartosc(conn,"SELECT id FROM partie")
    korr=copy.deepcopy(f); korr.numer="KOR/1"; korr.rodzaj="KOR"; korr.kwota_brutto=-10; korr.skrot="korekta"
    with pytest.raises(ksef.BladFaktury):
        ksef.przyjmij(conn,korr,{},"test")
    assert wartosc(conn,"SELECT COUNT(*) FROM dokumenty_zakupu")==1
    ksef.przyjmij(conn,korr,{1:dict(produkt_id=1,partia_id=partia,zmiana_ilosci=0,cena_po="0,50")},
                 "test",pierwotna_id=pierwotna,uzgodniono=True)
    assert magazyn.stan(conn,1)==120
    assert wartosc(conn,"SELECT cena_brutto FROM partie")==0.5
    assert wartosc(conn,"SELECT SUM(kwota) FROM koszty")==137.6


def test_raport_nieaktualny_i_wersje(conn,salon):
    rozliczenia.zamknij_miesiac(conn,M,"test")
    koszty.dodaj_koszt(conn,D,KATEGORIE_KOSZTOW[0],"test",10,"test")
    assert rozliczenia.zamkniecie(conn,M)["nieaktualne"]==1
    rozliczenia.zamknij_miesiac(conn,M,"korekta")
    assert rozliczenia.zamkniecie(conn,M)["nieaktualne"]==0
    assert wartosc(conn,"SELECT COUNT(*) FROM raporty_wersje")==2


def test_migracja_kopia_i_wznowienie(conn,salon,tmp_path):
    from salon.baza import przygotuj_baze
    zapisz_ustawienie(conn,"wersja_schematu","2")
    conn.execute("DELETE FROM ustawienia WHERE klucz='uzgodnienie_410'")
    przygotuj_baze()
    assert aktualizacja.wymagane(conn)
    assert list((tmp_path/"kopie").glob("przed-4.1.0-*.db"))
    n=wartosc(conn,"SELECT COUNT(*) FROM uzgodnienia")
    przygotuj_baze()
    assert wartosc(conn,"SELECT COUNT(*) FROM uzgodnienia")==n
    with pytest.raises(ValueError):
        aktualizacja.zakoncz(conn,"test")


def test_http_ekrany_i_dostawa_bez_kosztu(http,conn,salon):
    for path in ("/wiecej","/pomoc","/finanse?k=koszty","/magazyn?k=dostawa","/magazyn/produkt/1",f"/miesiac/{M}","/ustawienia"):
        r=http.get(path)
        assert r.status_code==200,path
        assert "/logowanie" not in str(r.url),path
    before=wartosc(conn,"SELECT COUNT(*) FROM koszty")
    r=http.post("/magazyn/dostawa",data=dict(produkt_id=1,opakowan=1,cena=100,data=D,koszt=1,rodzaj_ceny="netto"))
    assert r.status_code==200
    assert wartosc(conn,"SELECT COUNT(*) FROM koszty")==before
    assert magazyn.stan(conn,1)==60


def test_http_ksef_podglad(http):
    r=http.post("/magazyn/ksef",files={"plik":("f.xml",FAKTURA,"application/xml")})
    assert r.status_code==200
    assert "Kategoria całego kosztu" in r.text


def test_http_kreator_blokuje_finanse(http,conn):
    zapisz_ustawienie(conn,"uzgodnienie_410","wymagane")
    conn.execute("INSERT INTO uzgodnienia(typ,opis) VALUES('zasady','test')")
    r=http.get("/finanse",follow_redirects=False)
    assert r.status_code==303 and r.headers["location"]=="/uzgodnienie"
    r=http.get("/uzgodnienie")
    assert r.status_code==200 and "Uzgodnienie danych" in r.text


def test_zaokraglenie_prowizji_polgrosza(conn,salon):
    pid=salon["anna"]["id"]
    wynagrodzenia.zapisz_stawki(conn,pid,M,1000,40,5,10,"test")
    d=dane(salon); d["uslugi"][0]["cena"]=0.70
    wizyty.zapisz_wizyte(conn,d,salon["anna"])
    assert wynagrodzenia.pensja(conn,pid,M)["Prowizja męskie"]==0.04
    assert rozliczenia.analiza_uslug(conn,*zakres_miesiaca(M))[0]["Prowizje"]==0.04


def test_zaliczka_powtorzony_formularz_i_data(conn,salon):
    pid=salon["anna"]["id"]
    for _ in range(2):
        wynagrodzenia.dodaj_skladnik(conn,pid,M,"Zaliczka",100,"test","test",formularz_id="abc",data_platnosci=D)
    assert wartosc(conn,"SELECT COUNT(*) FROM skladniki_wynagrodzen")==1
    assert wartosc(conn,"SELECT data_platnosci FROM skladniki_wynagrodzen")==D
    with pytest.raises(ValueError):
        wynagrodzenia.dodaj_skladnik(conn,pid,M,"Zaliczka",101,"test","test",formularz_id="abc")


def test_podglad_korekty_nie_zapisuje(conn,salon):
    from salon.logika.podglad import zapisu
    f=ksef.czytaj_fakture(FAKTURA)
    changes=zapisu(conn,lambda:ksef.przyjmij(conn,f,{1:dict(produkt_id=1,przelicznik=60)},"test"))
    assert any(r["obszar"]=="partie" for r in changes)
    assert wartosc(conn,"SELECT COUNT(*) FROM dokumenty_zakupu")==0
    assert wartosc(conn,"SELECT COUNT(*) FROM koszty")==0
    assert magazyn.stan(conn,1)==0


def test_http_import_wymaga_podgladu(http,conn):
    r=http.post("/magazyn/ksef",files={"plik":("f.xml",FAKTURA,"application/xml")})
    url=str(r.url)
    data={"kategoria":KATEGORIE_KOSZTOW[0],"produkt_1":"1","przelicznik_1":"60","produkt_2":"pomin"}
    r=http.post(url,data=data)
    assert r.status_code==200 and "To podgląd" in r.text
    assert wartosc(conn,"SELECT COUNT(*) FROM koszty")==0
    data["potwierdz_podglad"]="1"
    r=http.post(url,data=data)
    assert r.status_code==200
    assert wartosc(conn,"SELECT COUNT(*) FROM koszty")==1
    assert magazyn.stan(conn,1)==120


def test_stare_dane_pelny_kreator(conn,salon):
    from salon.web.uzgodnienie import zapisz_decyzje
    magazyn.przyjmij_partie(conn,1,100,1,2)
    wizyty.zapisz_wizyte(conn,dane(salon,materialy=[dict(produkt_id=1,ilosc=10)]),salon["anna"])
    wynagrodzenia.dodaj_skladnik(conn,salon["anna"]["id"],M,"Potrącenie",10,"test","test")
    f=ksef.czytaj_fakture(FAKTURA); ksef.przyjmij(conn,f,{},"test")
    rozliczenia.zamknij_miesiac(conn,M,"test")
    conn.execute("DELETE FROM ustawienia WHERE klucz='uzgodnienie_410'")
    aktualizacja.przygotuj_410(conn,True)
    for u in conn.execute("SELECT * FROM uzgodnienia").fetchall():
        data={"zatwierdz":"1","uwagi":"Zweryfikowano z dokumentami"}
        oid=u["obiekt_id"]; t=u["typ"]
        if t=="usluga":
            data["rodzaj"]="Męska"
        elif t=="koszt":
            k=wiersz(conn,"SELECT * FROM koszty WHERE id=?",(oid,))
            data.update(status="zachowaj",data=k["data"],kwota=k["kwota"],kategoria=k["kategoria"])
        elif t=="skladnik":
            data.update(typ="Zaliczka",kwota=10,miesiac=M)
        elif t=="pracownik":
            data["zatrudniony_od"]=D
        elif t=="fifo":
            for x in conn.execute("SELECT * FROM wizyty_materialy WHERE wizyta_id=?",(oid,)):
                data[f"wizyty_materialy_{x['id']}"]=x["koszt"]
        elif t=="partia":
            p=wiersz(conn,"SELECT * FROM partie WHERE id=?",(oid,))
            data.update(pozostalo=p["pozostalo"],cena_brutto=p["cena_brutto"])
        elif t=="faktura":
            d=wiersz(conn,"SELECT * FROM dokumenty_zakupu WHERE id=?",(oid,))
            data.update(wystawca=d["nip_sprzedawcy"],numer=d["numer"],koszt_id=d["koszt_id"])
        zapisz_decyzje(conn,u["id"],data,"test")
    aktualizacja.zakoncz(conn,"test")
    assert not aktualizacja.wymagane(conn)
    assert wynagrodzenia.pensja(conn,salon["anna"]["id"],M)["Zaliczki"]==10
    assert rozliczenia.zamkniecie(conn,M)["nieaktualne"]==1


def test_koszt_pensji_do_rozrachunku_bez_duplikacji(conn,salon):
    from salon.web.uzgodnienie import zapisz_decyzje
    kid=koszty.dodaj_koszt(conn,D,KATEGORIE_KOSZTOW[0],"dawna zaliczka",100,"test")
    zapisz_ustawienie(conn,"uzgodnienie_410","wymagane")
    uid=conn.execute("INSERT INTO uzgodnienia(typ,obiekt_id,opis) VALUES('koszt',?,'test')",(kid,)).lastrowid
    data=dict(status="rozrachunek",data=D,kwota=100,kategoria=KATEGORIE_KOSZTOW[0],
              pracownik_id=salon["anna"]["id"],miesiac=M,rozrachunek_typ="Zaliczka",uwagi="sprawdzono",zatwierdz="1")
    for _ in range(2):
        zapisz_decyzje(conn,uid,data,"test")
    assert wartosc(conn,"SELECT anulowany FROM koszty WHERE id=?",(kid,))==1
    assert wartosc(conn,"SELECT COUNT(*) FROM skladniki_wynagrodzen")==1


def test_ksef_prawidlowa_cena_po_rabacie():
    xml=FAKTURA.replace(b"<P_11>60.00</P_11>",b"<P_11>40.00</P_11>",1).replace(
        b"<P_13_1>120.00</P_13_1>",b"<P_13_1>100.00</P_13_1>").replace(
        b"<P_14_1>27.60</P_14_1>",b"<P_14_1>23.00</P_14_1>").replace(
        b"<P_15>147.60</P_15>",b"<P_15>123.00</P_15>")
    assert ksef.czytaj_fakture(xml).pozycje[0].cena_brutto==24.6


def test_ksef_zero_korekty_nie_staje_sie_pelna_faktura():
    xml=FAKTURA.replace(b"<RodzajFaktury>VAT</RodzajFaktury>",b"<RodzajFaktury>KOR</RodzajFaktury>").replace(
        b"<P_15>147.60</P_15>",b"<P_15>0</P_15>")
    assert ksef.czytaj_fakture(xml).kwota_brutto==0


def test_http_pdf_csv_archiwum(http,conn):
    for path in (f"/miesiac/{M}/pdf",f"/miesiac/{M}/csv",f"/miesiac/{M}/wersje"):
        r=http.get(path)
        assert r.status_code==200
        assert r.content
    rozliczenia.zamknij_miesiac(conn,M,"test")
    koszty.dodaj_koszt(conn,D,KATEGORIE_KOSZTOW[0],"test",1,"test")
    r=http.get(f"/miesiac/{M}/pdf",follow_redirects=False)
    assert r.status_code==303


def test_rownolegle_rozliczenie_rezerwacji(conn,salon):
    from concurrent.futures import ThreadPoolExecutor
    from salon.baza import polaczenie
    rid=conn.execute("INSERT INTO rezerwacje(data,godzina,pracownik_id) VALUES(?,?,?)",
                     (D,"10:00",salon["anna"]["id"])).lastrowid
    def zapisz(_):
        with polaczenie() as c:
            try:
                wizyty.zapisz_wizyte(c,dane(salon,rezerwacja_id=rid),salon["anna"])
                return "zapis"
            except wizyty.BladWizyty:
                return "blokada"
    with ThreadPoolExecutor(max_workers=2) as pool:
        result=list(pool.map(zapisz,range(2)))
    assert sorted(result)==["blokada","zapis"]
    assert wartosc(conn,"SELECT COUNT(*) FROM wizyty")==1


def test_edycja_nie_moze_spowodowac_nadplaty(conn,salon):
    d=dane(salon)
    wid,_=wizyty.zapisz_wizyte(conn,d,salon["anna"])
    wynagrodzenia.dodaj_skladnik(conn,salon["anna"]["id"],M,"Zaliczka",1030,"test","test")
    d["uslugi"][0]["cena"]=1
    with pytest.raises(wizyty.BladWizyty,match="nadpłat"):
        wizyty.aktualizuj_wizyte(conn,wid,d,salon["anna"])
    assert wizyty.pobierz(conn,wid)["suma_meskie"]==100


def test_uzgodnienie_dawnych_podwojnych_rezerwacji(conn,salon):
    from salon.web.uzgodnienie import zapisz_decyzje
    from salon.logika.podglad import zapisu
    rid=conn.execute("INSERT INTO rezerwacje(data,godzina,pracownik_id) VALUES(?,?,?)",
                     (D,"10:00",salon["anna"]["id"])).lastrowid
    keep,_=wizyty.zapisz_wizyte(conn,dane(salon,rezerwacja_id=rid),salon["anna"])
    dup,_=wizyty.zapisz_wizyte(conn,dane(salon),salon["anna"])
    conn.execute("DROP TRIGGER jedna_rezerwacja_update_410")
    conn.execute("UPDATE wizyty SET rezerwacja_id=? WHERE id=?", (rid,dup))
    conn.execute("DELETE FROM ustawienia WHERE klucz='uzgodnienie_410'")
    aktualizacja.przygotuj_410(conn,True)
    uid=wartosc(conn,"SELECT id FROM uzgodnienia WHERE typ='rezerwacja'")
    data=dict(wlasciwa_wizyta=keep,pozostale="archiwizuj",uwagi="Potwierdzony podwójny zapis",zatwierdz="1")
    zapisu(conn,lambda:zapisz_decyzje(conn,uid,data,"test"))
    assert wartosc(conn,"SELECT COUNT(*) FROM wizyty")==2
    zapisz_decyzje(conn,uid,data,"test")
    assert wartosc(conn,"SELECT COUNT(*) FROM wizyty")==1
    assert wartosc(conn,"SELECT COUNT(*) FROM wizyty_archiwalne")==1
    new,_=wizyty.zapisz_wizyte(conn,dane(salon),salon["anna"])
    assert new>dup


def test_rodo_obejmuje_nowe_archiwa(conn,salon):
    import json
    from salon.logika.klienci import zapisz_klienta
    from salon.logika import rodo
    kid=zapisz_klienta(conn,"600700800","Jan","Kowalski","test")
    w=dict(id=999,klient_id=kid,telefon="600700800",imie="Jan",nazwisko="Kowalski",uwagi="notatka")
    conn.execute("INSERT INTO wizyty_archiwalne VALUES(999,?,'Jan Kowalski','test',?)",(json.dumps(w),D))
    conn.execute("INSERT INTO raporty_wersje VALUES(?,1,?,?)",(M,json.dumps({"klient":"Jan Kowalski"}),D))
    assert rodo.eksport_klienta(conn,kid)["Wizyty archiwalne"][0]["id"]==999
    rodo.anonimizuj(conn,kid,"test")
    assert "Kowalski" not in wartosc(conn,"SELECT dane_json FROM wizyty_archiwalne")
    assert "600700800" not in wartosc(conn,"SELECT dane_json FROM wizyty_archiwalne")
    assert "Kowalski" not in wartosc(conn,"SELECT raport_json FROM raporty_wersje")
