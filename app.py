import streamlit as st
from magazyn import (
    filtruj_i_sortuj_towary,
    generuj_paragon_tekst,
    generuj_raport_magazynu_tekst,
    generuj_towary,
    pobierz_stan_towaru,
    podsumowanie_magazynu,
    realizuj_ruch_magazynowy,
    tabela_z_statusem,
    usun_pozycje_zerowe,
)

st.set_page_config(page_title="Magazyn Spożywczy PRO", layout="centered")
st.title("Magazyn Towarów Spożywczych")
st.caption("Etap 1: ewidencja w pamięci sesji, paragony do pobrania, raporty i podgląd stanów.")

# Inicjalizacja stanu sesji tylko raz
if "towary" not in st.session_state:
    st.session_state["towary"] = generuj_towary(seed=42)

if "historia_ruchow" not in st.session_state:
    st.session_state["historia_ruchow"] = []

if "licznik_paragonow" not in st.session_state:
    st.session_state["licznik_paragonow"] = 0

if "ostatni_paragon" not in st.session_state:
    st.session_state["ostatni_paragon"] = None

if "pole_towar" not in st.session_state:
    st.session_state["pole_towar"] = ""

# Próg niskiego stanu i metryki
prog_niski = st.slider("Próg alertu niskiego stanu (szt.)", min_value=1, max_value=30, value=15)
statystyki = podsumowanie_magazynu(st.session_state["towary"], prog_niski=prog_niski)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Łącznie sztuk", statystyki["laczna_liczba"])
k2.metric("Pozycji", statystyki["liczba_pozycji"])
k3.metric("Niski stan", statystyki["pozycje_niskie"])
k4.metric("Stan 0", statystyki["pozycje_zerowe"])

zakladka_operacje, zakladka_paragony, zakladka_analiza = st.tabs(
    ["Operacje i stan", "Paragony i historia", "Wykres i raport"]
)

with zakladka_operacje:
    dostepne_nazwy = sorted(st.session_state["towary"]["nazwa"].astype(str).tolist())
    col_pick1, col_pick2 = st.columns([3, 1])
    with col_pick1:
        wybrany_towar = st.selectbox(
            "Wybierz towar z kartoteki",
            options=["-- wpisz własny lub nowy towar --"] + dostepne_nazwy,
        )
    with col_pick2:
        st.write("")
        st.write("")
        if st.button("Wstaw nazwę"):
            if not wybrany_towar.startswith("--"):
                st.session_state["pole_towar"] = wybrany_towar
                st.rerun()

    if st.session_state["pole_towar"].strip():
        stan_biezacy = pobierz_stan_towaru(
            st.session_state["towary"], st.session_state["pole_towar"]
        )
        if stan_biezacy is not None:
            st.info(
                f"Wybrany towar: **{st.session_state['pole_towar']}** | "
                f"Aktualny stan: **{stan_biezacy} szt.**"
            )
        else:
            st.caption("Nowy towar – przy dostawie zostanie dopisany do tabeli.")

    with st.form("formularz_ruchu", clear_on_submit=False):
        st.subheader("Rejestracja dostawy / wydania")
        nazwa_towaru = st.text_input("Towar", key="pole_towar")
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

            paragon_txt = generuj_paragon_tekst(
                nr_dokumentu=nr_dok,
                typ_operacji=operacja,
                nazwa_towaru=nazwa_towaru,
                ilosc=int(ilosc),
                stan_po_operacji=stan_po,
                laczna_liczba_w_magazynie=lacznie_po,
            )
            rekord = {
                "nr": nr_dok,
                "opis": f"[{nr_dok}] {operacja}: {nazwa_towaru.strip()} ({int(ilosc)} szt. -> stan: {stan_po} szt.)",
                "paragon": paragon_txt,
                "nazwa_pliku": f"{nr_dok.lower()}.txt",
            }
            st.session_state["historia_ruchow"].insert(0, rekord)
            st.session_state["ostatni_paragon"] = rekord
            st.success(f"Zarejestrowano {nr_dok}: {operacja} – {nazwa_towaru.strip()} ({int(ilosc)} szt.).")
        except ValueError as blad:
            st.error(str(blad))

    if st.session_state["ostatni_paragon"] is not None:
        ostatni = st.session_state["ostatni_paragon"]
        st.download_button(
            label=f"Pobierz ostatni paragon ({ostatni['nr']})",
            data=ostatni["paragon"],
            file_name=ostatni["nazwa_pliku"],
            mime="text/plain",
        )

    st.subheader("Aktualny stan magazynu")
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        fraza = st.text_input("Szukaj towaru", placeholder="np. mleko, cukier, 1 kg...")
    with col_f2:
        sortowanie = st.selectbox(
            "Sortowanie",
            options=[
                "Nazwa (A-Z)",
                "Nazwa (Z-A)",
                "Liczba (rosnąco)",
                "Liczba (malejąco)",
            ],
        )

    tylko_niskie = st.checkbox("Pokaż tylko niski lub zerowy stan", value=False)
    pokaz_status = st.checkbox("Pokaż kolumnę statusu zapasu", value=True)

    filtrowane = filtruj_i_sortuj_towary(
        st.session_state["towary"],
        fraza=fraza,
        tylko_niskie_lub_zero=tylko_niskie,
        prog_niski=prog_niski,
        sortowanie=sortowanie,
    )

    tabela_widok = tabela_z_statusem(filtrowane, prog_niski=prog_niski) if pokaz_status else filtrowane
    st.dataframe(tabela_widok, use_container_width=True, hide_index=True)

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
            st.session_state["pole_towar"] = ""
            st.rerun()

with zakladka_paragony:
    st.subheader("Paragony i historia operacji w bieżącej sesji")
    if not st.session_state["historia_ruchow"]:
        st.info("Brak zarejestrowanych operacji w bieżącej sesji.")
    else:
        for idx, rekord in enumerate(st.session_state["historia_ruchow"]):
            st.write(f"- {rekord['opis']}")
            with st.expander(f"Podgląd i pobranie: {rekord['nr']}"):
                st.code(rekord["paragon"], language="text")
                st.download_button(
                    label=f"Pobierz paragon {rekord['nr']} (.txt)",
                    data=rekord["paragon"],
                    file_name=rekord["nazwa_pliku"],
                    mime="text/plain",
                    key=f"pobierz_paragon_{rekord['nr']}_{idx}",
                )

with zakladka_analiza:
    st.subheader("Rozkład stanów magazynowych (szt.)")
    if not st.session_state["towary"].empty:
        wykres_df = st.session_state["towary"].set_index("nazwa")[["liczba"]]
        st.bar_chart(wykres_df)
    else:
        st.info("Brak danych do wyświetlenia wykresu.")

    st.subheader("Raport tekstowy stanu magazynu do pobrania")
    raport_txt = generuj_raport_magazynu_tekst(
        st.session_state["towary"], prog_niski=prog_niski
    )
    st.code(raport_txt, language="text")
    st.download_button(
        label="Pobierz raport magazynu (.txt)",
        data=raport_txt,
        file_name="raport_magazyn_spozywczy.txt",
        mime="text/plain",
    )
