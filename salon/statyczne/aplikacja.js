(function () {
  "use strict";

  const $ = (sel, el) => (el || document).querySelector(sel);
  const $$ = (sel, el) => Array.from((el || document).querySelectorAll(sel));
  const arkusz = () => document.getElementById("arkusz");

  function liczba(tekst) {
    const w = parseFloat(String(tekst || "").replace(/\s/g, "").replace(",", "."));
    return isNaN(w) ? 0 : w;
  }

  function zl(w) {
    return w.toFixed(2).replace(".", ",").replace(/\B(?=(\d{3})+(?!\d))/g, "\u00a0") + " zł";
  }

  function norm(tekst) {
    return String(tekst || "").toLowerCase().replace(/ł/g, "l").normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  }

  const dotyk = () => window.matchMedia("(pointer: coarse)").matches;

  function toast(tekst, rodzaj) {
    let kontener = document.getElementById("toasty");
    if (!kontener) {
      kontener = document.createElement("div");
      kontener.id = "toasty";
      kontener.className = "toasty";
      kontener.setAttribute("aria-live", "polite");
      document.body.appendChild(kontener);
    }
    const k = document.createElement("div");
    k.className = `komunikat ${rodzaj || "ok"}`;
    k.setAttribute("role", rodzaj === "blad" ? "alert" : "status");
    const span = document.createElement("span");
    span.textContent = tekst;
    k.appendChild(span);
    kontener.appendChild(k);
    przygotujToast(k);
  }

  function przygotujToast(k) {
    if (k.dataset.gotowy) return;
    k.dataset.gotowy = "1";
    const x = document.createElement("button");
    x.type = "button";
    x.className = "toast-x";
    x.setAttribute("aria-label", "Zamknij komunikat");
    x.textContent = "×";
    x.addEventListener("click", () => k.remove());
    k.appendChild(x);
    const czas = k.classList.contains("blad") ? 9000 : 4500;
    setTimeout(() => {
      k.classList.add("znika");
      setTimeout(() => k.remove(), 400);
    }, czas);
  }

  function najblizszeOkno(od, id) {
    for (let w = od.parentElement; w; w = w.parentElement) {
      const z = w.querySelector(`dialog[id="${id}"]`);
      if (z) return z;
    }
    return document.getElementById(id);
  }

  function otworz(okno) {
    if (!okno || okno.open) return;
    const rodzic = okno.parentElement && okno.parentElement.closest("dialog");
    if (rodzic) {
      $$(`body > dialog[data-przeniesione][id="${okno.id}"]`).forEach((d) => d !== okno && d.remove());
      okno.dataset.przeniesione = "1";
      document.body.appendChild(okno);
    }
    okno.showModal();
  }

  function zamknij(okno) {
    if (okno && okno.open) okno.close();
  }

  document.addEventListener("htmx:afterSwap", (e) => {
    if (e.detail.target && e.detail.target.id === "arkusz-tresc") {
      $$("body > dialog[data-przeniesione]").forEach((d) => d.remove());
      otworz(arkusz());
    }
    przygotuj(e.detail.target);
  });

  document.addEventListener("htmx:responseError", () => toast("Nie udało się wczytać danych. Sprawdź połączenie z salonem i spróbuj ponownie.", "blad"));
  document.addEventListener("htmx:sendError", () => toast("Brak połączenia z programem w salonie. Sprawdź Wi-Fi.", "blad"));

  document.addEventListener("click", (e) => {
    const cel = e.target;
    if (cel instanceof HTMLDialogElement && cel.open) {
      const r = cel.getBoundingClientRect();
      if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) cel.close();
      return;
    }
    const zam = cel.closest("[data-zamknij]");
    if (zam) {
      const okno = zam.closest("dialog");
      if (okno) zamknij(okno);
      else if (zam.closest("[data-pelna-strona]")) location.href = document.referrer.startsWith(location.origin) ? document.referrer : "/kalendarz";
      else if (zam.closest("#panel-szczegoly")) document.getElementById("panel-szczegoly").innerHTML = "";
      return;
    }
    const otw = cel.closest("[data-otworz]");
    if (otw) {
      e.preventDefault();
      const okno = najblizszeOkno(otw, otw.dataset.otworz);
      otworz(okno);
      const filtr = okno && $("[data-filtr]", okno);
      if (filtr && !dotyk()) filtr.focus();
      return;
    }
    const sms = cel.closest("a[data-sms]");
    if (sms) {
      fetch(sms.dataset.sms, { method: "POST", headers: { "HX-Request": "true" }, credentials: "same-origin" });
      return;
    }
    const klient = cel.closest("[data-klient]");
    if (klient) {
      const form = klient.closest("form");
      if (form) {
        for (const pole of ["telefon", "imie", "nazwisko"]) {
          const p = form.elements[pole];
          if (p && klient.dataset[pole]) p.value = klient.dataset[pole];
        }
      }
      $$("[data-podpowiedzi-klienta]", form || document).forEach((p) => (p.innerHTML = ""));
      if (klient.parentElement) klient.parentElement.innerHTML = "";
      return;
    }
    const zatw = cel.closest("[data-zatwierdz]");
    if (zatw) {
      const form = zatw.form || zatw.closest("form") || document.getElementById(zatw.getAttribute("form"));
      if (!form) return;
      e.preventDefault();
      if (!form.reportValidity()) return;
      if (form.matches("[data-rozliczenie]")) {
        const blad = sprawdzRozliczenie(form);
        if (blad) {
          toast(blad, "blad");
          return;
        }
        pokazPodsumowanie(form);
      } else form.requestSubmit();
      return;
    }
    const wyslij = cel.closest("[data-wyslij]");
    if (wyslij) {
      const form = document.getElementById(wyslij.dataset.wyslij);
      wyslij.disabled = true;
      form.dataset.potwierdzone = "1";
      form.requestSubmit();
      setTimeout(() => {
        wyslij.disabled = false;
        delete form.dataset.potwierdzone;
      }, 8000);
    }
  });

  function sprawdzRozliczenie(form) {
    if (!$$("[data-pozycja=usluga]", form).length && !$$("[data-pozycja=sprzedaz]", form).length) {
      return "Dodaj co najmniej jedną usługę albo produkt.";
    }
    const podzial = $("[data-podzial]", form);
    if (podzial && !podzial.hidden) {
      const razem = parseFloat(form.dataset.razem || "0");
      const czesci = $$("[data-czesc]", form).reduce((a, p) => a + liczba(p.value), 0);
      if (Math.abs(razem - czesci) > 0.009) return "Przy płatności dzielonej suma części musi być równa kwocie do zapłaty.";
    }
    return "";
  }

  document.addEventListener("submit", (e) => {
    const form = e.target;
    const nadawca = e.submitter;
    if (nadawca && nadawca.dataset.potwierdzPrzycisk && !window.confirm(nadawca.dataset.potwierdzPrzycisk)) {
      e.preventDefault();
      return;
    }
    if (form.dataset.potwierdz && !form.dataset.potwierdzone) {
      if (!window.confirm(form.dataset.potwierdz)) {
        e.preventDefault();
        return;
      }
    }
    if (form.matches("[data-rozliczenie]") && !form.dataset.potwierdzone) {
      e.preventDefault();
      if (!form.reportValidity()) return;
      const blad = sprawdzRozliczenie(form);
      if (blad) toast(blad, "blad");
      else pokazPodsumowanie(form);
      return;
    }
    if (form.hasAttribute("data-pobranie")) return;
    $$("[data-pole-godziny] input", form).forEach(normalizujGodzine);
    const przycisk = nadawca && nadawca.matches("button:not([type=button])") ? nadawca : form.querySelector("button:not([type=button])");
    if (przycisk) {
      setTimeout(() => (przycisk.disabled = true), 0);
      setTimeout(() => {
        if (document.body.contains(przycisk)) {
          przycisk.disabled = false;
          toast("Program w salonie nie odpowiada. Sprawdź połączenie i spróbuj ponownie.", "blad");
        }
      }, 15000);
    }
  });

  window.addEventListener("pageshow", (e) => {
    if (e.persisted) $$("button[disabled]").forEach((b) => (b.disabled = false));
  });

  function filtruj(pole, kontener) {
    const slowa = norm(pole.value.trim()).split(/\s+/).filter(Boolean);
    let grupa = null;
    let widoczne = 0;
    let wszystkie = 0;
    for (const el of Array.from(kontener.children)) {
      if (el.hasAttribute("data-grupa")) {
        if (grupa) grupa.hidden = widoczne === 0;
        grupa = el;
        widoczne = 0;
        continue;
      }
      const tekst = el.dataset.szukaj !== undefined ? el.dataset.szukaj : el.dataset.usluga;
      if (tekst === undefined) continue;
      const t = norm(tekst);
      const pasuje = slowa.every((s) => t.includes(s));
      el.hidden = !pasuje;
      if (pasuje) {
        widoczne++;
        wszystkie++;
      }
    }
    if (grupa) grupa.hidden = widoczne === 0;
    const brak = $("[data-brak]", kontener);
    if (brak) brak.hidden = wszystkie > 0;
    return wszystkie;
  }

  function filtrujWiersze(pole) {
    const cel = document.querySelector(pole.dataset.filtruj);
    if (!cel) return;
    const slowa = norm(pole.value.trim()).split(/\s+/).filter(Boolean);
    const wiersze = cel.matches("table") ? $$("tbody tr", cel) : Array.from(cel.children).filter((x) => !x.hasAttribute("data-brak"));
    let n = 0;
    wiersze.forEach((w) => {
      const t = norm(w.dataset.szukaj !== undefined ? w.dataset.szukaj : w.textContent);
      const pasuje = slowa.every((s) => t.includes(s));
      w.hidden = !pasuje;
      if (pasuje) n++;
    });
    const brak = pole.dataset.brak && document.querySelector(pole.dataset.brak);
    if (brak) brak.hidden = n > 0;
  }

  document.addEventListener("input", (e) => {
    const p = e.target;
    if (p.matches && p.matches("input[data-filtruj]")) filtrujWiersze(p);
    if (p.closest && p.closest(".lszuk") && !p.value.trim()) {
      const w = document.getElementById("lszuk-wyniki");
      if (w) w.innerHTML = "";
    }
  });

  document.addEventListener("click", (e) => {
    const w = document.getElementById("lszuk-wyniki");
    if (w && w.innerHTML && !e.target.closest(".lszuk-box")) w.innerHTML = "";
  });

  function wybieracz(box, wybierz) {
    if (box.dataset.gotowy) return;
    box.dataset.gotowy = "1";
    const pole = $("[data-wybieracz-pole]", box);
    const lista = $("[data-wybieracz-lista]", box);
    let aktywny = -1;
    const opcje = () => $$("[data-opcja]", lista).filter((o) => !o.hidden);
    const pokaz = () => {
      const fraza = pole.value.trim();
      const najczestsze = $$("[data-najczestsza]", lista);
      if (!fraza && najczestsze.length) {
        $$("[data-opcja], [data-grupa], [data-grupa-najczestsze]", lista).forEach((o) => (o.hidden = !o.hasAttribute("data-najczestsza") && !o.hasAttribute("data-grupa-najczestsze")));
        const brak = $("[data-brak]", lista);
        if (brak) brak.hidden = true;
        const wiecej = $("[data-wiecej]", lista);
        if (wiecej) wiecej.hidden = false;
      } else {
        $$("[data-najczestsza], [data-grupa-najczestsze]", lista).forEach((o) => (o.hidden = true));
        const wiecej = $("[data-wiecej]", lista);
        if (wiecej) wiecej.hidden = true;
        filtrujBezNajczestszych(lista, fraza);
      }
      lista.hidden = false;
      pole.setAttribute("aria-expanded", "true");
      aktywny = -1;
      zaznacz();
    };
    const schowaj = () => {
      lista.hidden = true;
      pole.setAttribute("aria-expanded", "false");
      aktywny = -1;
    };
    const zaznacz = () => {
      const o = opcje();
      o.forEach((x, i) => x.classList.toggle("aktywna", i === aktywny));
      if (o[aktywny]) o[aktywny].scrollIntoView({ block: "nearest" });
    };
    const wybor = (o) => {
      if (!o) return;
      wybierz(o);
      pole.value = "";
      schowaj();
      if (dotyk()) pole.blur();
    };
    pole.addEventListener("focus", pokaz);
    pole.addEventListener("click", () => lista.hidden && pokaz());
    pole.addEventListener("input", pokaz);
    pole.addEventListener("keydown", (e) => {
      const o = opcje();
      if (e.key === "ArrowDown") {
        e.preventDefault();
        if (lista.hidden) pokaz();
        aktywny = Math.min(o.length - 1, aktywny + 1);
        zaznacz();
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        aktywny = Math.max(0, aktywny - 1);
        zaznacz();
      } else if (e.key === "Enter") {
        e.preventDefault();
        if (o.length && !lista.hidden) wybor(o[aktywny >= 0 ? aktywny : 0]);
      } else if (e.key === "Escape") {
        schowaj();
      }
    });
    lista.addEventListener("mousedown", (e) => e.preventDefault());
    lista.addEventListener("click", (e) => {
      const wiecej = e.target.closest("[data-wiecej]");
      if (wiecej) {
        $$("[data-najczestsza], [data-grupa-najczestsze]", lista).forEach((o) => (o.hidden = true));
        wiecej.hidden = true;
        filtrujBezNajczestszych(lista, "");
        return;
      }
      wybor(e.target.closest("[data-opcja]"));
    });
    document.addEventListener("click", (e) => {
      if (!box.contains(e.target)) schowaj();
    });
  }

  function filtrujBezNajczestszych(lista, fraza) {
    const slowa = norm(fraza).split(/\s+/).filter(Boolean);
    let grupa = null;
    let widoczne = 0;
    let wszystkie = 0;
    for (const el of Array.from(lista.children)) {
      if (el.hasAttribute("data-grupa-najczestsze") || el.hasAttribute("data-najczestsza") || el.hasAttribute("data-wiecej")) continue;
      if (el.hasAttribute("data-grupa")) {
        if (grupa) grupa.hidden = widoczne === 0;
        grupa = el;
        widoczne = 0;
        continue;
      }
      if (!el.hasAttribute("data-opcja")) continue;
      const t = norm(el.dataset.szukaj);
      const pasuje = slowa.every((s) => t.includes(s));
      el.hidden = !pasuje;
      if (pasuje) {
        widoczne++;
        wszystkie++;
      }
    }
    if (grupa) grupa.hidden = widoczne === 0;
    const brak = $("[data-brak]", lista);
    if (brak) brak.hidden = wszystkie > 0;
  }

  function wzbogacSelect(sel) {
    if (sel.dataset.gotowy || sel.multiple) return;
    sel.dataset.gotowy = "1";
    const box = document.createElement("div");
    box.className = "wybieracz wybieracz-select";
    box.innerHTML = '<input class="pole" type="search" autocomplete="off" role="combobox" aria-expanded="false" data-wybieracz-pole>' +
      '<div class="lista-podpowiedzi" data-wybieracz-lista hidden role="listbox"><p class="pusto" data-brak hidden>Brak pasujących pozycji</p></div>';
    const pole = $("input", box);
    const lista = $("[data-wybieracz-lista]", box);
    pole.placeholder = sel.dataset.podpowiedzi || "Wpisz, aby wyszukać";
    if (sel.id) {
      pole.id = sel.id + "-szukaj";
      const etykieta = document.querySelector(`label[for="${sel.id}"]`);
      if (etykieta) etykieta.htmlFor = pole.id;
    }
    const opis = () => (sel.selectedOptions[0] && sel.selectedOptions[0].value ? sel.selectedOptions[0].textContent.trim() : "");
    Array.from(sel.options).filter((o) => !o.disabled).forEach((o) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "poz opcja";
      b.setAttribute("role", "option");
      b.dataset.opcja = "";
      b.dataset.wartosc = o.value;
      b.dataset.szukaj = o.textContent;
      b.textContent = o.textContent.trim() || "—";
      lista.insertBefore(b, $("[data-brak]", lista));
    });
    sel.hidden = true;
    sel.tabIndex = -1;
    sel.after(box);
    if (sel.required && sel.form) {
      sel.required = false;
      sel.form.addEventListener("submit", (e) => {
        if (sel.value || (e.submitter && e.submitter.hasAttribute("formnovalidate"))) return;
        e.preventDefault();
        e.stopImmediatePropagation();
        pole.focus();
        toast("Wybierz pozycję z listy.", "blad");
      }, true);
    }
    const ustawOpis = () => {
      pole.value = "";
      pole.placeholder = opis() || sel.dataset.podpowiedzi || "Wpisz, aby wyszukać";
      box.classList.toggle("ma-wartosc", !!opis());
    };
    ustawOpis();
    wybieracz(box, (o) => {
      sel.value = o.dataset.wartosc;
      sel.dispatchEvent(new Event("change", { bubbles: true }));
      ustawOpis();
    });
    sel.addEventListener("change", ustawOpis);
  }

  function wzbogacDatalist(pole) {
    if (pole.dataset.gotowy) return;
    const dl = document.getElementById(pole.getAttribute("list"));
    if (!dl) return;
    pole.dataset.gotowy = "1";
    pole.removeAttribute("list");
    pole.setAttribute("autocomplete", "off");
    const box = document.createElement("div");
    box.className = "wybieracz";
    pole.before(box);
    box.appendChild(pole);
    pole.dataset.wybieraczPole = "";
    const lista = document.createElement("div");
    lista.className = "lista-podpowiedzi";
    lista.hidden = true;
    lista.dataset.wybieraczLista = "";
    lista.setAttribute("role", "listbox");
    Array.from(dl.options).forEach((o) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "poz opcja";
      b.dataset.opcja = "";
      b.dataset.wartosc = o.value;
      b.dataset.szukaj = o.value + " " + (o.label || "");
      b.textContent = o.value;
      lista.appendChild(b);
    });
    const brak = document.createElement("p");
    brak.className = "pusto";
    brak.dataset.brak = "";
    brak.hidden = true;
    brak.textContent = "Nowa pozycja – zostanie zapisana tak, jak wpisano.";
    lista.appendChild(brak);
    box.appendChild(lista);
    wybieracz(box, (o) => {
      setTimeout(() => {
        pole.value = o.dataset.wartosc;
        pole.dispatchEvent(new Event("change", { bubbles: true }));
      }, 0);
    });
  }

  function normalizujGodzine(pole) {
    const t = pole.value.trim();
    if (!t) return;
    let m = t.match(/^(\d{1,2})\s*[:.,\s]\s*(\d{1,2})$/);
    if (!m) {
      const c = t.replace(/\D/g, "");
      if (c.length === 3 || c.length === 4) m = [t, c.slice(0, c.length - 2), c.slice(-2)];
      else if (c.length === 1 || c.length === 2) m = [t, c, "00"];
    }
    if (!m) return;
    const h = parseInt(m[1], 10);
    const mi = parseInt(m[2], 10);
    if (h > 23 || mi > 59) return;
    pole.value = `${String(h).padStart(2, "0")}:${String(mi).padStart(2, "0")}`;
  }

  function minutyGodziny(t) {
    const m = String(t || "").match(/^(\d{1,2}):(\d{2})$/);
    return m ? parseInt(m[1], 10) * 60 + parseInt(m[2], 10) : null;
  }

  function godzinaZMinut(m) {
    return `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
  }

  function poleGodziny(box) {
    if (box.dataset.gotowy) return;
    box.dataset.gotowy = "1";
    const pole = $("input", box);
    const lista = $("[data-lista-godzin]", box);
    const form = pole.form;
    let dane = { od: box.dataset.od || "08:00", do: box.dataset.do || "20:00", wolne: [] };
    let zapytanie = 0;
    const rysuj = () => {
      lista.innerHTML = "";
      const dodajGrupe = (napis) => {
        const g = document.createElement("div");
        g.className = "grupa";
        g.textContent = napis;
        lista.appendChild(g);
      };
      const dodaj = (godz, wolna) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "godzina-opcja" + (wolna ? " wolna" : "") + (godz === pole.value ? " wyb" : "");
        b.dataset.godzina = godz;
        b.textContent = godz;
        lista.appendChild(b);
      };
      if (dane.dzien_wolny) {
        const p = document.createElement("p");
        p.className = "pusto";
        p.textContent = "Ta fryzjerka ma w grafiku dzień wolny.";
        lista.appendChild(p);
      }
      if (dane.wolne && dane.wolne.length) {
        dodajGrupe("Najbliższe wolne terminy");
        dane.wolne.forEach((g) => dodaj(g, true));
      }
      dodajGrupe(`Wszystkie godziny ${dane.od}–${dane.do}`);
      const od = minutyGodziny(dane.od) ?? 480;
      const doo = minutyGodziny(dane.do) ?? 1200;
      for (let m = Math.floor(od / 5) * 5; m <= doo; m += 5) dodaj(godzinaZMinut(m), false);
      const p = document.createElement("p");
      p.className = "pusto";
      p.textContent = "Inną godzinę wpisz ręcznie, np. 9:40.";
      lista.appendChild(p);
    };
    const wczytaj = () => {
      if (!form) return Promise.resolve();
      const q = new URLSearchParams();
      for (const k of ["data", "pracownik_id", "czas_min", "rezerwacja_id"]) {
        const el = form.elements[k];
        if (el && el.value) q.set(k, el.value);
      }
      if (!box.hasAttribute("data-wolne")) q.set("bez_wolnych", "1");
      const nr = ++zapytanie;
      return fetch("/rezerwacja/godziny?" + q.toString(), { credentials: "same-origin", headers: { "HX-Request": "true" } })
        .then((r) => (r.ok ? r.json() : null))
        .then((d) => {
          if (d && nr === zapytanie) dane = d;
        })
        .catch(() => {});
    };
    let pokazNr = 0;
    const pokaz = () => {
      const nr = ++pokazNr;
      wczytaj().then(() => {
        if (nr !== pokazNr) return;
        rysuj();
        lista.hidden = false;
        pole.setAttribute("aria-expanded", "true");
        const fraza = pole.value.replace(/\D/g, "");
        const cel = $$(".godzina-opcja:not(.wolna)", lista).find((b) => b.dataset.godzina.replace(":", "") >= fraza.padEnd(4, "0")) ||
          $(".godzina-opcja.wyb:not(.wolna)", lista);
        if (cel) cel.scrollIntoView({ block: "nearest" });
      });
    };
    const schowaj = () => {
      pokazNr++;
      lista.hidden = true;
      pole.setAttribute("aria-expanded", "false");
    };
    pole.addEventListener("focus", pokaz);
    pole.addEventListener("click", () => lista.hidden && pokaz());
    pole.addEventListener("input", () => {
      const c = pole.value.replace(/\D/g, "");
      if (c.length === 4 || /^\d{1,2}[:.]\d{2}$/.test(pole.value.trim())) {
        schowaj();
        return;
      }
      if (lista.hidden || !c) return;
      const klucz = c.length <= 2 ? c.padStart(2, "0") : c.length === 3 ? "0" + c : c.slice(0, 4);
      const cel = $$(".godzina-opcja:not(.wolna)", lista).find((b) => b.dataset.godzina.replace(":", "").startsWith(klucz));
      if (cel) cel.scrollIntoView({ block: "nearest" });
    });
    pole.addEventListener("blur", () => {
      normalizujGodzine(pole);
      setTimeout(schowaj, 150);
    });
    pole.addEventListener("keydown", (e) => {
      if (e.key === "Escape" || e.key === "Enter") {
        if (e.key === "Enter") e.preventDefault();
        normalizujGodzine(pole);
        schowaj();
        pole.dispatchEvent(new Event("change", { bubbles: true }));
      }
    });
    lista.addEventListener("mousedown", (e) => e.preventDefault());
    lista.addEventListener("click", (e) => {
      const b = e.target.closest("[data-godzina]");
      if (!b) return;
      pole.value = b.dataset.godzina;
      schowaj();
      pole.dispatchEvent(new Event("input", { bubbles: true }));
      pole.dispatchEvent(new Event("change", { bubbles: true }));
      if (dotyk()) pole.blur();
    });
    document.addEventListener("click", (e) => {
      if (!box.contains(e.target)) schowaj();
    });
  }

  function przygotujRezerwacje(form) {
    const wybrane = $("[data-wybrane-uslugi]", form);
    const czas = $("[data-czas-wizyty]", form);
    const licznik = $("[data-licznik-uslug]", form);
    let recznyCzas = !!(czas && czas.value);
    const przelicz = () => {
      if (!wybrane) return;
      const kafle = $$("[data-kafel]", wybrane);
      if (licznik) licznik.textContent = kafle.length ? `(wybrano ${kafle.length})` : "";
      const pusto = $("[data-pusto-uslug]", form);
      if (pusto) pusto.hidden = kafle.length > 0;
      if (czas && !recznyCzas) {
        const suma = kafle.reduce((a, k) => a + parseInt(k.dataset.czas || "0", 10), 0);
        czas.value = suma || czas.value || "";
      }
    };
    const box = $("[data-wybieracz=usluga-rezerwacji]", form);
    if (box) {
      wybieracz(box, (o) => {
        if ($(`[data-kafel][data-id="${o.dataset.id}"]`, wybrane)) {
          toast(`Usługa „${o.dataset.nazwa}” jest już wybrana.`, "info");
          return;
        }
        const wzor = $("template[data-szablon-kafla]", form).content.firstElementChild.cloneNode(true);
        wzor.dataset.id = o.dataset.id;
        wzor.dataset.czas = o.dataset.czas;
        $("input", wzor).value = o.dataset.id;
        $("[data-nazwa]", wzor).textContent = o.dataset.nazwa;
        $("[data-opis]", wzor).textContent = `${o.dataset.czas} min · ${o.dataset.cenaTekst}`;
        wybrane.appendChild(wzor);
        recznyCzas = false;
        przelicz();
        sprawdzKolizje(form);
      });
    }
    if (wybrane) wybrane.addEventListener("click", (e) => {
      const x = e.target.closest("[data-usun-kafel]");
      if (!x) return;
      x.closest("[data-kafel]").remove();
      recznyCzas = false;
      przelicz();
      sprawdzKolizje(form);
    });
    if (czas) czas.addEventListener("input", () => (recznyCzas = !!czas.value));
    $$("[data-kolizje]", form).forEach((p) => p.addEventListener("change", () => sprawdzKolizje(form)));
    const ostatnia = $("[data-ostatnia-wizyta]", form);
    const tel = form.elements.telefon;
    let ostatniNumer = null;
    const pokazOstatnia = () => {
      const numer = String(tel.value || "").replace(/\D/g, "").slice(-9);
      if (numer === ostatniNumer) return;
      ostatniNumer = numer;
      if (numer.length !== 9) { ostatnia.innerHTML = ""; return; }
      fetch(`/klienci/ostatnia-wizyta?telefon=${numer}`, { headers: { "HX-Request": "true" }, credentials: "same-origin" })
        .then((r) => (r.ok ? r.text() : ""))
        .then((html) => { if (ostatniNumer === numer) ostatnia.innerHTML = html; })
        .catch(() => {});
    };
    if (ostatnia && tel) {
      tel.addEventListener("input", pokazOstatnia);
      tel.addEventListener("change", pokazOstatnia);
      form.addEventListener("click", (e) => { if (e.target.closest("[data-klient]")) setTimeout(pokazOstatnia, 0); });
      pokazOstatnia();
    }
    przelicz();
    sprawdzKolizje(form);
  }

  let kolizjeTimer = null;
  function sprawdzKolizje(form) {
    clearTimeout(kolizjeTimer);
    kolizjeTimer = setTimeout(() => {
      const dane = new FormData(form);
      if (!dane.get("data") || !dane.get("godzina")) return;
      fetch("/rezerwacja/kolizje", { method: "POST", body: dane, headers: { "HX-Request": "true" }, credentials: "same-origin" })
        .then((r) => (r.ok ? r.text() : ""))
        .then((html) => {
          const cel = $("#wynik-kolizji", form);
          if (cel) cel.innerHTML = html;
        })
        .catch(() => {});
    }, 250);
  }

  function przygotujRozliczenie(form) {
    const razemEl = $("[data-razem]", form);
    const przelicz = () => {
      let uslugi = 0;
      let produkty = 0;
      $$("[data-pozycja=usluga]", form).forEach((w) => (uslugi += liczba($("[data-cena]", w).value)));
      $$("[data-pozycja=sprzedaz]", form).forEach((w) => {
        produkty += liczba($("[data-cena]", w).value) * liczba($("[data-ilosc]", w).value);
      });
      const razem = uslugi + produkty;
      $("[data-suma-uslug]", form).textContent = zl(uslugi);
      $("[data-suma-produktow]", form).textContent = zl(produkty);
      razemEl.textContent = zl(razem);
      $("[data-razem-pasek]").textContent = zl(razem);
      const czesci = $$("[data-czesc]", form).reduce((a, p) => a + liczba(p.value), 0);
      const pozostalo = $("[data-pozostalo]", form);
      if (pozostalo) {
        const roznica = razem - czesci;
        pozostalo.textContent = zl(roznica);
        pozostalo.style.color = Math.abs(roznica) > 0.009 ? "var(--danger)" : "var(--ok)";
      }
      $$("[data-pusto]", form).forEach((p) => {
        p.hidden = $$(`[data-pozycja=${p.dataset.pusto}]`, form).length > 0;
      });
      form.dataset.razem = razem.toFixed(2);
      pokazOstrzezeniaStanu(form);
    };
    form.addEventListener("input", przelicz);
    form.addEventListener("change", (e) => {
      const t = e.target;
      if (t.name === "platnosc") {
        $("[data-podzial]", form).hidden = t.value !== "Dzielona";
      }
      if (t.matches("[data-anonimowy]")) {
        $("[data-dane-klienta]", form).classList.toggle("ukryte", t.checked);
        const z = $("[data-sekcja-zdjec]", form);
        if (z) z.hidden = t.checked;
      }
      if (t.matches("[data-zdjecie]")) {
        const napis = t.parentElement.querySelector("[data-napis-zdjecia]");
        if (t.files && t.files[0]) {
          napis.textContent = napis.textContent.replace(/ ✓$/, "") + " ✓";
          const podglad = $("[data-podglad-zdjec]", form);
          const img = document.createElement("img");
          img.alt = "Podgląd zdjęcia";
          img.src = URL.createObjectURL(t.files[0]);
          podglad.appendChild(img);
        }
      }
      przelicz();
    });
    form.addEventListener("click", (e) => {
      const usun = e.target.closest("[data-usun]");
      if (usun) {
        usun.closest("[data-pozycja]").remove();
        przelicz();
        return;
      }
      const krok = e.target.closest("[data-plus], [data-minus]");
      if (krok) {
        const box = krok.closest(".krokowy");
        const pole = $("input", box);
        const o = parseFloat(box.dataset.krok || "1");
        const nowa = Math.max(0, liczba(pole.value) + (krok.hasAttribute("data-plus") ? o : -o));
        pole.value = String(Math.round(nowa * 1000) / 1000).replace(".", ",");
        przelicz();
      }
    });
    $$("[data-wybieracz]", form).forEach((box) => wybieracz(box, (o) => dodajPozycje(form, o, przelicz)));
    const powod = $("[data-powod]");
    if (powod) powod.addEventListener("change", () => ($("[data-powod-opis]").hidden = powod.value !== "inny"));
    przelicz();
  }

  function ilosc(w) {
    return String(Math.round(w * 1e6) / 1e6).replace(".", ",");
  }

  function ostrzezeniaStanu(form) {
    const produkty = new Map();
    $$("[data-pozycja=material], [data-pozycja=sprzedaz]", form).forEach((w) => {
      const id = $("input[type=hidden]", w).value;
      const pole = $("input[name='mat_ilosc[]'], input[name='spr_ilosc[]']", w);
      const il = liczba(pole && pole.value);
      if (!id || il <= 0) return;
      const p = produkty.get(id) || { nazwa: $("[data-nazwa]", w).textContent, jedn: w.dataset.jednostka || "",
        dostepne: liczba(w.dataset.dostepne), wpisano: 0 };
      p.wpisano += il;
      produkty.set(id, p);
    });
    const wynik = [];
    produkty.forEach((p) => {
      if (p.wpisano > p.dostepne + 1e-6) {
        const j = p.jedn ? ` ${p.jedn}` : "";
        wynik.push(`${p.nazwa}: na stanie ${ilosc(p.dostepne)}${j}, wpisano ${ilosc(p.wpisano)}${j}. Możesz zapisać, stan będzie ujemny.`);
      }
    });
    return wynik;
  }

  function wypiszOstrzezenia(cel, lista) {
    cel.innerHTML = "";
    for (const t of lista) {
      const d = document.createElement("div");
      d.className = "ostrz";
      d.dataset.ponadStan = "";
      const s = document.createElement("span");
      s.textContent = t;
      d.appendChild(s);
      cel.appendChild(d);
    }
  }

  function pokazOstrzezeniaStanu(form) {
    const cel = $("[data-ostrzezenia-stanu]", form);
    if (cel) wypiszOstrzezenia(cel, ostrzezeniaStanu(form));
  }

  function dodajPozycje(form, b, przelicz) {
    const rodzaj = b.dataset.dodaj;
    const lista = $(`[data-lista=${rodzaj}]`, form);
    if (rodzaj !== "usluga") {
      const istnieje = $$(`[data-pozycja=${rodzaj}]`, lista).find((w) => $("input[type=hidden]", w).value === b.dataset.id);
      if (istnieje) {
        toast(`„${b.dataset.nazwa}” jest już na liście – zmień ilość w wierszu.`, "info");
        return;
      }
    }
    const wzor = document.getElementById(`szablon-${rodzaj}`).content.firstElementChild.cloneNode(true);
    const ukryte = $$("input[type=hidden]", wzor);
    ukryte[0].value = b.dataset.id;
    $("[data-nazwa]", wzor).textContent = b.dataset.nazwa;
    if (rodzaj === "usluga") {
      ukryte[1].value = b.dataset.nazwa;
      ukryte[2].value = b.dataset.czas;
      $("[data-czas]", wzor).textContent = b.dataset.czas;
      const sel = $("select", wzor);
      sel.value = b.dataset.rodzaj;
      $("[data-cena]", wzor).value = liczba(b.dataset.cena).toFixed(2).replace(".", ",");
    } else {
      const jedn = $("[data-jedn]", wzor);
      if (jedn) jedn.textContent = b.dataset.jedn;
      $("[data-stan]", wzor).textContent = b.dataset.stan;
      wzor.dataset.dostepne = b.dataset.dostepne || b.dataset.stan;
      wzor.dataset.jednostka = b.dataset.jedn || "";
      const box = $(".krokowy", wzor);
      if (rodzaj === "material") {
        const sztuki = ["szt.", "szt", "op."].includes(b.dataset.jedn);
        box.dataset.krok = sztuki ? "1" : "5";
        $("input", box).value = sztuki ? "1" : "10";
      } else {
        $("[data-cena]", wzor).value = liczba(b.dataset.cena).toFixed(2).replace(".", ",");
      }
    }
    lista.appendChild(wzor);
    przelicz();
  }

  function pokazPodsumowanie(form) {
    const okno = document.getElementById("okno-potwierdzenia");
    const cel = $("[data-podsumowanie]", okno);
    const anon = $("[data-anonimowy]", form).checked;
    const klient = anon ? "Klient anonimowy" : `${form.elements.imie.value} ${form.elements.nazwisko.value}`.trim();
    const linie = [];
    $$("[data-pozycja=usluga]", form).forEach((w) => linie.push([$("[data-nazwa]", w).textContent, liczba($("[data-cena]", w).value)]));
    $$("[data-pozycja=sprzedaz]", form).forEach((w) => {
      const il = liczba($("[data-ilosc]", w).value);
      linie.push([`${$("[data-nazwa]", w).textContent} × ${il}`, il * liczba($("[data-cena]", w).value)]);
    });
    const mat = $$("[data-pozycja=material]", form).map((w) => `${$("[data-nazwa]", w).textContent} ${$("input[name='mat_ilosc[]']", w).value}`);
    const platnosc = (form.querySelector("input[name=platnosc]:checked") || {}).value || "Gotówka";
    cel.innerHTML = "";
    const p = document.createElement("p");
    p.textContent = klient || "Brak danych klienta";
    cel.appendChild(p);
    for (const [n, c] of linie) {
      const d = document.createElement("div");
      d.className = "suma";
      d.innerHTML = "<span></span><b></b>";
      d.firstChild.textContent = n;
      d.lastChild.textContent = zl(c);
      cel.appendChild(d);
    }
    if (mat.length) {
      const d = document.createElement("p");
      d.className = "male-litery mt";
      d.textContent = "Materiały: " + mat.join(", ");
      cel.appendChild(d);
    }
    const ponad = ostrzezeniaStanu(form);
    if (ponad.length) {
      const d = document.createElement("div");
      wypiszOstrzezenia(d, ponad);
      cel.appendChild(d);
    }
    const r = document.createElement("div");
    r.className = "suma razem";
    r.innerHTML = "<span></span><span></span>";
    r.firstChild.textContent = `Razem (${platnosc === "Blik" ? "BLIK" : platnosc.toLowerCase()})`;
    r.lastChild.textContent = zl(parseFloat(form.dataset.razem || "0"));
    cel.appendChild(r);
    const btn = $("[data-wyslij]", okno);
    btn.disabled = false;
    otworz(okno);
  }

  function przygotuj(korzen) {
    if (!korzen || !korzen.querySelectorAll) return;
    const wszystkie = (sel) => (korzen.matches && korzen.matches(sel) ? [korzen] : []).concat($$(sel, korzen));
    wszystkie("form[data-rezerwacja]").forEach((f) => {
      if (!f.dataset.gotowy) {
        f.dataset.gotowy = "1";
        przygotujRezerwacje(f);
      }
    });
    wszystkie("[data-pole-godziny]").forEach(poleGodziny);
    wszystkie("select[data-podpowiedzi]").forEach(wzbogacSelect);
    wszystkie("input[list]").forEach(wzbogacDatalist);
    wszystkie("#toasty .komunikat").forEach(przygotujToast);
  }

  function bezczynnosc() {
    const d = document.body.dataset;
    if (!d.sesja) return;
    const admin = Number(d.admin) > 0;
    let koniec, blokada, ostatnio = 0, trwa = false, konczymy = false;
    function ustaw(s) {
      koniec = Number(s.sesja) < 0 ? Infinity : Date.now() + Number(s.sesja)*1000;
      blokada = admin ? Date.now()+Number(s.admin)*1000 : Infinity;
    }
    ustaw(d);
    function ukryj(cel) {
      if (konczymy) return;
      konczymy = true;
      document.body.style.visibility = 'hidden';
      location.replace(cel);
    }
    async function sprawdz(ruch) {
      if (trwa || konczymy || document.hidden) return;
      trwa = true;
      try {
        const r = await fetch(ruch ? '/sesja/aktywnosc' : '/sesja/stan',
          {method:'POST', cache:'no-store', signal: AbortSignal.timeout(5000)});
        if (r.status === 401) return ukryj('/logowanie');
        if (!r.ok) return;
        const s = await r.json();
        if (admin && !s.admin) return ukryj('/wiecej');
        ustaw(s);
      } catch (_) {} finally { trwa = false; }
    }
    const ruch = e => {
      if (!e.isTrusted || Date.now()-ostatnio < 10000) return;
      ostatnio = Date.now();
      sprawdz(true);
    };
    ['pointerdown','keydown','touchstart','wheel'].forEach(z => document.addEventListener(z,ruch,{passive:true}));
    window.addEventListener('pageshow', e => { if(e.persisted) location.reload(); });
    document.addEventListener('visibilitychange', () => { if(!document.hidden) sprawdz(false); });
    setInterval(() => sprawdz(false), 20000);
    setInterval(() => {
      const t = Date.now();
      if (t >= koniec) return ukryj('/logowanie');
      if (t >= blokada) return ukryj('/wiecej');
      const b = document.getElementById('licznik-admina');
      if(b) b.textContent = Math.ceil((blokada-t)/60000)+' min';
    },1000);
  }

  document.addEventListener("DOMContentLoaded", () => {
    przygotuj(document.body);
    const rozl = $("form[data-rozliczenie]");
    if (rozl) przygotujRozliczenie(rozl);
    bezczynnosc();
    const blok = $(".lblok.lwyb");
    if (blok) blok.scrollIntoView({ block: "center" });
    else {
      const teraz = $(".lteraz");
      if (teraz) teraz.scrollIntoView({ block: "center" });
    }
    if ("serviceWorker" in navigator && window.isSecureContext) {
      navigator.serviceWorker.register("/sw.js").catch(() => {});
    }
  });

  document.addEventListener("click", (e) => {
    const b = e.target.closest(".lblok");
    if (b) {
      $$(".lblok.lwyb").forEach((x) => x.classList.remove("lwyb"));
      b.classList.add("lwyb");
    }
  });

  document.addEventListener("click", (e) => {
    const f = e.target.closest("[data-filtr-fryzjerki]");
    if (!f) return;
    $$("[data-filtr-fryzjerki]", f.parentElement).forEach((x) => x.classList.toggle("wyb", x === f));
    $$("[data-lista-rozliczonych] [data-fryzjerka]").forEach((w) => (w.hidden = !!f.dataset.filtrFryzjerki && w.dataset.fryzjerka !== f.dataset.filtrFryzjerki));
  });

  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-powieksz-qr]");
    if (!b) return;
    const zrodlo = b.closest(".adres-qr");
    const svg = zrodlo && $("svg", zrodlo);
    if (!svg) return;
    const nakladka = document.createElement("div");
    nakladka.className = "qr-pelny";
    nakladka.setAttribute("role", "dialog");
    nakladka.setAttribute("aria-label", "Kod QR");
    const opis = zrodlo.querySelector("a.link");
    nakladka.innerHTML = '<div class="qr-pelny-kod"></div><p></p><button type="button" class="btn glowny">Zamknij</button>';
    $(".qr-pelny-kod", nakladka).appendChild(svg.cloneNode(true));
    $("p", nakladka).textContent = opis ? opis.textContent : "";
    const zamknij = () => { nakladka.remove(); document.removeEventListener("keydown", klawisz); };
    const klawisz = (ev) => { if (ev.key === "Escape") zamknij(); };
    nakladka.addEventListener("click", zamknij);
    document.addEventListener("keydown", klawisz);
    document.body.appendChild(nakladka);
    $("button", nakladka).focus();
  });

  document.addEventListener("click", (e) => {
    const k = e.target.closest("[data-kopiuj]");
    if (!k) return;
    const pole = $(k.dataset.kopiuj);
    if (!pole) return;
    const tekst = pole.value || pole.textContent;
    const gotowe = () => { const t = k.textContent; k.textContent = "Skopiowano"; setTimeout(() => { k.textContent = t; }, 1500); };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(tekst).then(gotowe);
    else { pole.select && pole.select(); document.execCommand("copy"); gotowe(); }
  });

  function przygotujGrafik(form) {
    const KLUCZ = "salon_grafik_dni";
    const wczytaj = () => { try { return new Set(JSON.parse(sessionStorage.getItem(KLUCZ) || "[]")); } catch (_) { return new Set(); } };
    const zapisz = (z) => sessionStorage.setItem(KLUCZ, JSON.stringify(Array.from(z).sort()));
    if (form.dataset.wyczysc) sessionStorage.removeItem(KLUCZ);
    let wybrane = wczytaj();
    const licznik = $("[data-licznik-dni]");
    const odswiezLicznik = () => {
      if (!licznik) return;
      const n = wybrane.size;
      licznik.textContent = n === 0 ? "Nie wybrano dni" : n === 1 ? "Wybrano 1 dzień" : `Wybrano ${n} dni`;
      $$("[data-wymaga-dni]").forEach((b) => { b.disabled = n === 0; });
    };
    $$("input[data-dzien]", form).forEach((c) => {
      c.checked = wybrane.has(c.value);
      c.addEventListener("change", () => {
        if (c.checked) wybrane.add(c.value); else wybrane.delete(c.value);
        zapisz(wybrane);
        odswiezLicznik();
      });
    });
    $$("[data-wyczysc-dni]").forEach((b) => b.addEventListener("click", () => {
      wybrane = new Set(); zapisz(wybrane);
      $$("input[data-dzien]", form).forEach((c) => { c.checked = false; });
      odswiezLicznik();
    }));
    $$("[data-zaznacz-dni]").forEach((b) => b.addEventListener("click", () => {
      const tryb = b.dataset.zaznaczDni;
      $$("input[data-dzien]", form).forEach((c) => {
        const dz = Number(c.dataset.tydzien);
        if (tryb === "robocze" ? dz < 5 : tryb === "wszystkie" ? true : String(dz) === tryb) { c.checked = true; wybrane.add(c.value); }
      });
      zapisz(wybrane); odswiezLicznik();
    }));
    document.addEventListener("submit", (e) => {
      const f = e.target;
      if (!f.matches("[data-zapis-grafiku]")) return;
      $$("input[name='daty[]']", f).forEach((x) => x.remove());
      wybrane.forEach((d) => {
        const h = document.createElement("input");
        h.type = "hidden"; h.name = "daty[]"; h.value = d; f.appendChild(h);
      });
    }, true);
    odswiezLicznik();
  }

  function przygotujZamowienie(form) {
    const pole = $("#tekst-zamowienia", form);
    const odswiez = () => {
      const wiersze = $$("[data-zam-wiersz]", form)
        .filter((w) => $("[data-zam-zaznacz]", w).checked)
        .map((w) => ({ nr: parseInt(w.dataset.nr, 10), nazwa: w.dataset.nazwa, po: w.dataset.po,
          op: parseInt($("[data-zam-op]", w).value, 10) || 0 }))
        .filter((w) => w.op >= 1)
        .sort((a, b) => a.nr - b.nr);
      pole.value = wiersze.length
        ? [pole.dataset.naglowek, ""].concat(wiersze.map((w, i) => `${i + 1}. ${w.nazwa} – ${w.op} op. ${w.po}`)).join("\n")
        : "";
    };
    form.addEventListener("change", odswiez);
    form.addEventListener("input", odswiez);
  }

  document.addEventListener("DOMContentLoaded", () => {
    const z = $("[data-zamowienie]");
    if (z) przygotujZamowienie(z);
    const g = $("[data-grafik]");
    if (g) przygotujGrafik(g);
  });
})();
