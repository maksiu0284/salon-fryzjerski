from markupsafe import Markup

IKONY = {
    'lewo': '<path d="M15 5l-7 7 7 7"/>',
    'prawo': '<path d="M9 5l7 7-7 7"/>',
    'kal': '<rect x="3.5" y="5" width="17" height="15.5" rx="3"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
    'rach': '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6"/>',
    'lud': '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.5-4 3.2-6 6.5-6s6 2 6.5 6"/><path d="M16 4.5a3.5 3.5 0 010 7M18 14c2 .7 3.3 2.6 3.5 6"/>',
    'wiecej': '<circle cx="5" cy="12" r="1.6"/><circle cx="12" cy="12" r="1.6"/><circle cx="19" cy="12" r="1.6"/>',
    'plus': '<path d="M12 5v14M5 12h14"/>',
    'sms': '<path d="M4 5h16v11H9l-5 4z"/>',
    'aparat': '<path d="M4 8h3.5l1.8-2.5h5.4L16.5 8H20v11H4z"/><circle cx="12" cy="13.2" r="3.4"/>',
    'ok': '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    'uwaga': '<path d="M12 3.5l9.5 16.5h-19z"/><path d="M12 10v4.5M12 17.3v.2"/>',
    'got': '<rect x="2.5" y="6" width="19" height="12" rx="2"/><circle cx="12" cy="12" r="2.8"/>',
    'karta': '<rect x="2.5" y="5.5" width="19" height="13" rx="2.5"/><path d="M2.5 10h19M6 15h4"/>',
    'tel': '<rect x="7" y="2.5" width="10" height="19" rx="2.5"/><path d="M11 18.5h2"/>',
    'ksiezyc': '<path d="M20 14.5A8 8 0 019.5 4a8 8 0 1010.5 10.5z"/>',
    'x': '<path d="M6 6l12 12M18 6L6 18"/>',
    'kosz': '<path d="M4 7h16M9 7V4.5h6V7M6.5 7l1 13h9l1-13"/>',
    'olowek': '<path d="M4 20l1-4.5L16 4.5l3.5 3.5-11 11z"/>',
    'dol': '<path d="M6 9l6 6 6-6"/>',
    'zegar': '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    'sluchawka': '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 005 5L15 13l5 2v4a2 2 0 01-2 2A16 16 0 013 6a2 2 0 012-2z"/>',
    'szukaj': '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/>',
    "wyloguj": '<path d="M9 4H5v16h4M15 8l4 4-4 4M19 12H9"/>',
    "dom": '<path d="M4 11l8-7 8 7v9h-5v-6H9v6H4z"/>',
    "magazyn": '<path d="M3.5 8L12 3.5 20.5 8v11.5h-17z"/><path d="M8 19.5v-7h8v7"/>',
    "tarcza": '<path d="M12 3l8 3v6c0 4.5-3.4 8-8 9-4.6-1-8-4.5-8-9V6z"/>',
    "aktualizuj": '<path d="M20 11a8 8 0 10-2.3 5.7M20 5v6h-6"/>',
    "slonce": '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"/>',
}


def ikona(nazwa: str, rozmiar: int = 22, grubosc: float = 2) -> Markup:
    return Markup(
        f'<svg aria-hidden="true" width="{rozmiar}" height="{rozmiar}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="{grubosc}" stroke-linecap="round" stroke-linejoin="round">'
        f'{IKONY[nazwa]}</svg>'
    )
