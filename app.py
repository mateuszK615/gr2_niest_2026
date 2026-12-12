import streamlit as st
from magazyn import (
    filtruj_i_sortuj_towary,
    generuj_paragon_tekst,
    generuj_towary,
    pobierz_stan_towaru,
    podsumowanie_magazynu,
    realizuj_ruch_magazynowy,
    usun_pozycje_zerowe,
)

st.set_page_config(page_title="Magazyn Spożywczy", layout="centered")
st.title("Magazyn Towarów Spożywczych")
st.caption("Etap 1: ewidencja w pamięci sesji, filtry, sortowanie i paragon do pobrania.")

# Inicjalizacja stanu sesji tylko raz na sesję
if "towary" not in st.session_state:
    st.session_state["towary"] = generuj_towary(seed=42)

if "historia_ruchow" not in st.session_state:
    st.session_state["historia_ruchow"] = []

if "licznik_paragonow" not in st.session_state:
    st.session_state["licznik_paragonow"] = 0

if "ostatni_paragon" not in st.session_state:
    st.session_state["ostatni_paragon"] = None

# Próg niskiego stanu i wskaźniki podsumowania
prog_niski = st.slider("Próg alertu niskiego stanu (szt.)", min_value=1, max_value=30, value=15)
statystyki = podsumowanie_magazynu(st.session_state["towary"], prog_niski=prog_niski)

kol1, kol2, kol3, kol4 = st.columns(4)
kol1.metric("Łącznie sztuk", statystyki["laczna_liczba"])
kol2.metric("Pozycji w tabeli", statystyki["liczba_pozycji"])
kol3.metric("Niski stan", statystyki["pozycje_niskie"])
kol4.metric("Stan zerowy (0)", statystyki["pozycje_zerowe"])

zakladka_glowna, zakladka_paragony = st.tabs(
    ["Operacje i stan magazynu", "Paragony i historia sesji"]
)

with zakladka_glowna:
    # Szybki podpowiadacz stanu dla istniejących produktów
    dostepne_nazwy = sorted(st.session_state["towary"]["nazwa"].astype(str).tolist())
    wybrany_z_listy = st.selectbox(
        "Szybki wybór towaru z kartoteki (opcjonalnie)",
        options=["-- wpisz własny lub nowy towar --"] + dostepne_nazwy,
    )
    domyslna_nazwa = "" if wybrany_z_listy.startswith("--") else wybrany_z_listy

    if domyslna_nazwa:
        stan_podglad = pobierz_stan_towaru(st.session_state["towary"], domyslna_nazwa)
        if stan_podglad is not None:
            st.info(f"Aktualny stan wybranego towaru (**{domyslna_nazwa}**): **{stan_podglad} szt.**")

    with st.form("formularz_ruchu", clear_on_submit=True):
        st.subheader("Rejestracja dostawy / wydania")
        nazwa_towaru = st.text_input(
            "Towar",
            value=domyslna_nazwa,
            placeholder="np. Mąka pszenna typ 500 (1 kg) lub nowy produkt",
        )
        ilosc = st.number_input("Ilość", min_value=1, step=1, value=1)
        operacja = st.radio(
            "Operacja",
            options=["Dostawa (Przyjęcie)", "Wydanie"],
            horizontal=True,
        )
        zatwierdz = st.form_submit_button("Zatwierdź operację")

    if zatwierdz:
        try:
            zaktualizowany_df = realizuj_ruch_magazynowy(
                st.session_state["towary"],
                operacja,
                nazwa_towaru,
                int(ilosc),
            )
            st.session_state["towary"] = zaktualizowany_df

            st.session_state["licznik_paragonow"] += 1
            nr_dok = f"PAR-{st.session_state['licznik_paragonow']:04d}"
            stan_po = pobierz_stan_towaru(zaktualizowany_df, nazwa_towaru) or 0
            lacznie_po = int(zaktualizowany_df["liczba"].sum())

            tresc_paragonu = generuj_paragon_tekst(
                nr_dokumentu=nr_dok,
                typ_operacji=operacja,
                nazwa_towaru=nazwa_towaru,
                ilosc=int(ilosc),
                stan_po_operacji=stan_po,
                laczna_liczba_w_magazynie=lacznie_po,
            )

            wpis_rekord = {
                "nr": nr_dok,
                "opis": f"[{nr_dok}] {operacja}: {nazwa_towaru.strip()} ({int(ilosc)} szt. -> stan: {stan_po} szt.)",
                "paragon": tresc_paragonu,
                "nazwa_pliku": f"{nr_dok.lower()}.txt",
            }
            st.session_state["historia_ruchow"].insert(0, wpis_rekord)
            st.session_state["ostatni_paragon"] = wpis_rekord

            st.success(f"Zarejestrowano {nr_dok}: {operacja} – {nazwa_towaru.strip()} ({int(ilosc)} szt.).")
        except ValueError as blad:
            st.error(str(blad))

    # Szybkie pobranie paragonu z ostatniej udanej operacji
    if st.session_state["ostatni_paragon"] is not None:
        ostatni = st.session_state["ostatni_paragon"]
        st.download_button(
            label=f"Pobierz paragon ({ostatni['nr']})",
            data=ostatni["paragon"],
            file_name=ostatni["nazwa_pliku"],
            mime="text/plain",
        )

    # Wyszukiwanie, filtrowanie i sortowanie tabeli
    st.subheader("Aktualny stan magazynu")
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        fraza_szukania = st.text_input("Szukaj towaru", placeholder="np. mleko, mąka, 1 kg...")
    with col_f2:
        sortowanie = st.selectbox(
            "Sortuj według",
            options=[
                "Nazwa (A-Z)",
                "Nazwa (Z-A)",
                "Liczba (rosnąco)",
                "Liczba (malejąco)",
            ],
        )

    tylko_niskie = st.checkbox("Pokaż tylko niski lub zerowy stan", value=False)

    widok_df = filtruj_i_sortuj_towary(
        st.session_state["towary"],
        fraza=fraza_szukania,
        tylko_niskie_lub_zero=tylko_niskie,
        prog_niski=prog_niski,
        sortowanie=sortowanie,
    )

    st.dataframe(
        widok_df,
        use_container_width=True,
        hide_index=True,
    )

    col_a1, col_a2 = st.columns(2)
    with col_a1:
        if st.button("Usuń pozycje ze stanem 0"):
            st.session_state["towary"] = usun_pozycje_zerowe(st.session_state["towary"])
            st.rerun()

    with col_a2:
        if st.button("Resetuj magazyn (seed=42)"):
            st.session_state["towary"] = generuj_towary(seed=42)
            st.session_state["historia_ruchow"] = []
            st.session_state["licznik_paragonow"] = 0
            st.session_state["ostatni_paragon"] = None
            st.rerun()

with zakladka_paragony:
    st.subheader("Paragony i historia operacji w bieżącej sesji")
    if not st.session_state["historia_ruchow"]:
        st.info("Brak zarejestrowanych operacji w tej sesji. Dodaj dostawę lub wydanie w pierwszej zakładce.")
    else:
        for indeks, rekord in enumerate(st.session_state["historia_ruchow"]):
            st.write(f"- {rekord['opis']}")
            with st.expander(f"Podgląd i pobranie: {rekord['nr']}"):
                st.code(rekord["paragon"], language="text")
                st.download_button(
                    label=f"Pobierz {rekord['nr']} (.txt)",
                    data=rekord["paragon"],
                    file_name=rekord["nazwa_pliku"],
                    mime="text/plain",
                    key=f"dl_{rekord['nr']}_{indeks}",
                )
