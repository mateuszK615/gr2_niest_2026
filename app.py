import streamlit as st
from magazyn import (
    filtruj_towary,
    generuj_towary,
    podsumowanie_magazynu,
    realizuj_ruch_magazynowy,
    usun_pozycje_zerowe,
)

st.set_page_config(page_title="Magazyn Spożywczy", layout="centered")
st.title("Magazyn Towarów Spożywczych")
st.caption("Etap 1 (rozbudowany): ewidencja w pamięci sesji, filtry i podsumowanie.")

# Inicjalizacja stanu sesji tylko raz
if "towary" not in st.session_state:
    st.session_state["towary"] = generuj_towary(seed=42)

if "historia_ruchow" not in st.session_state:
    st.session_state["historia_ruchow"] = []

# Ustawienie progu niskiego stanu
prog_niski = st.slider("Próg alertu niskiego stanu (szt.)", min_value=1, max_value=30, value=15)

# Wskaźniki podsumowania
statystyki = podsumowanie_magazynu(st.session_state["towary"], prog_niski=prog_niski)
kol1, kol2, kol3, kol4 = st.columns(4)
kol1.metric("Łącznie sztuk", statystyki["laczna_liczba"])
kol2.metric("Pozycji w tabeli", statystyki["liczba_pozycji"])
kol3.metric("Niski stan", statystyki["pozycje_niskie"])
kol4.metric("Stan zerowy (0)", statystyki["pozycje_zerowe"])

# Formularz rejestracji dostawy lub wydania
with st.form("formularz_ruchu", clear_on_submit=True):
    st.subheader("Rejestracja dostawy / wydania")
    nazwa_towaru = st.text_input(
        "Towar",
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
        st.session_state["towary"] = realizuj_ruch_magazynowy(
            st.session_state["towary"],
            operacja,
            nazwa_towaru,
            int(ilosc),
        )
        st.session_state["historia_ruchow"].insert(
            0, f"{operacja}: {nazwa_towaru.strip()} ({int(ilosc)} szt.)"
        )
        st.success(f"Zarejestrowano: {operacja} – {nazwa_towaru.strip()} ({int(ilosc)} szt.).")
    except ValueError as blad:
        st.error(str(blad))

# Filtrowanie i akcje porządkowe w pamięci sesji
st.subheader("Aktualny stan magazynu")
col_f1, col_f2 = st.columns([2, 1])
with col_f1:
    fraza_szukania = st.text_input("Szukaj towaru", placeholder="np. mleko, mąka, 1 kg...")
with col_f2:
    tylko_niskie = st.checkbox("Tylko niski / zerowy stan", value=False)

widok_df = filtruj_towary(
    st.session_state["towary"],
    fraza=fraza_szukania,
    tylko_niskie_lub_zero=tylko_niskie,
    prog_niski=prog_niski,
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
        st.rerun()

# Podgląd ostatnich operacji w sesji
if st.session_state["historia_ruchow"]:
    st.subheader("Ostatnie dostawy i wydania (bieżąca sesja)")
    for wpis in st.session_state["historia_ruchow"][:5]:
        st.write(f"- {wpis}")
