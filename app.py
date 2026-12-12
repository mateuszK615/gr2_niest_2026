import streamlit as st
from magazyn import generuj_towary, realizuj_ruch_magazynowy

st.set_page_config(page_title="Magazyn Spożywczy", layout="centered")
st.title("Magazyn Towarów Spożywczych")
st.caption("Etap 1: ewidencja stanów w pamięci sesji (dostawy i wydania).")

# Inicjalizacja danych raz na sesję użytkownika
if "towary" not in st.session_state:
    st.session_state["towary"] = generuj_towary(seed=42)

if "historia_ruchow" not in st.session_state:
    st.session_state["historia_ruchow"] = []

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

# Wyświetlenie aktualnej tabeli stanów
st.subheader("Aktualny stan magazynu")
st.dataframe(
    st.session_state["towary"],
    use_container_width=True,
    hide_index=True,
)

# Podgląd ostatnich operacji dostaw i wydań w bieżącej sesji
if st.session_state["historia_ruchow"]:
    st.subheader("Ostatnie dostawy i wydania (bieżąca sesja)")
    for wpis in st.session_state["historia_ruchow"][:5]:
        st.write(f"- {wpis}")
