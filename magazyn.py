from datetime import datetime
import random
import pandas as pd


def generuj_towary(seed: int = 42) -> pd.DataFrame:
    """Generuje początkowy stan magazynu towarów spożywczych (powtarzalny dzięki seed)."""
    rng = random.Random(seed)
    produkty = [
        "Mąka pszenna typ 500 (1 kg)",
        "Cukier biały kryształ (1 kg)",
        "Olej rzepakowy (1 l)",
        "Ryż biały długoziarnisty (1 kg)",
        "Makaron świderki (500 g)",
        "Kawa mielona (250 g)",
        "Mleko UHT 3,2% (1 l)",
        "Passata pomidorowa (700 g)",
    ]
    dane = [
        {"nazwa": nazwa, "liczba": rng.randint(10, 60)}
        for nazwa in produkty
    ]
    df = pd.DataFrame(dane)
    df["nazwa"] = df["nazwa"].astype(str)
    df["liczba"] = df["liczba"].astype(int)
    return df


def przyjecie(df: pd.DataFrame, nazwa: str, n: int) -> pd.DataFrame:
    """Rejestruje dostawę (przyjęcie) n sztuk towaru do magazynu i zwraca nowy DataFrame."""
    nazwa_czysta = nazwa.strip()
    if not nazwa_czysta:
        raise ValueError("Nazwa towaru nie może być pusta.")
    if n <= 0:
        raise ValueError("Liczba sztuk przy dostawie musi być większa od zera.")

    nowy_df = df.copy()
    maska = nowy_df["nazwa"].str.lower() == nazwa_czysta.lower()

    if maska.any():
        nowy_df.loc[maska, "liczba"] = nowy_df.loc[maska, "liczba"] + int(n)
    else:
        nowy_wiersz = pd.DataFrame([{"nazwa": nazwa_czysta, "liczba": int(n)}])
        nowy_df = pd.concat([nowy_df, nowy_wiersz], ignore_index=True)

    nowy_df["liczba"] = nowy_df["liczba"].astype(int)
    return nowy_df


def wydanie(df: pd.DataFrame, nazwa: str, n: int) -> pd.DataFrame:
    """Rejestruje wydanie n sztuk towaru z magazynu i zwraca nowy DataFrame."""
    nazwa_czysta = nazwa.strip()
    if not nazwa_czysta:
        raise ValueError("Nazwa towaru nie może być pusta.")
    if n <= 0:
        raise ValueError("Liczba sztuk przy wydaniu musi być większa od zera.")

    nowy_df = df.copy()
    maska = nowy_df["nazwa"].str.lower() == nazwa_czysta.lower()

    if not maska.any():
        raise ValueError(f"Brak towaru '{nazwa_czysta}' w kartotece magazynowej.")

    aktualny_stan = int(nowy_df.loc[maska, "liczba"].iloc[0])
    if aktualny_stan < n:
        raise ValueError(
            f"Niewystarczający stan towaru '{nazwa_czysta}' (dostępne: {aktualny_stan} szt., żądano: {n} szt.)."
        )

    nowy_df.loc[maska, "liczba"] = aktualny_stan - int(n)
    nowy_df["liczba"] = nowy_df["liczba"].astype(int)
    return nowy_df


def realizuj_ruch_magazynowy(
    df: pd.DataFrame, typ_operacji: str, nazwa: str, n: int
) -> pd.DataFrame:
    """Funkcja dyspozytorska obsługująca dostawę lub wydanie."""
    if typ_operacji == "Dostawa (Przyjęcie)":
        return przyjecie(df, nazwa, n)
    if typ_operacji == "Wydanie":
        return wydanie(df, nazwa, n)
    raise ValueError(f"Nieznany typ operacji magazynowej: {typ_operacji}")


def pobierz_stan_towaru(df: pd.DataFrame, nazwa: str) -> int | None:
    """Zwraca bieżący stan towaru lub None, jeśli towaru nie ma w tabeli."""
    nazwa_czysta = nazwa.strip().lower()
    if not nazwa_czysta or df.empty:
        return None
    maska = df["nazwa"].str.lower() == nazwa_czysta
    if not maska.any():
        return None
    return int(df.loc[maska, "liczba"].iloc[0])


def podsumowanie_magazynu(df: pd.DataFrame, prog_niski: int = 15) -> dict[str, int]:
    """Zwraca kluczowe statystyki stanów magazynowych."""
    if df.empty:
        return {
            "laczna_liczba": 0,
            "liczba_pozycji": 0,
            "pozycje_zerowe": 0,
            "pozycje_niskie": 0,
        }

    return {
        "laczna_liczba": int(df["liczba"].sum()),
        "liczba_pozycji": int(len(df)),
        "pozycje_zerowe": int((df["liczba"] == 0).sum()),
        "pozycje_niskie": int(((df["liczba"] > 0) & (df["liczba"] <= prog_niski)).sum()),
    }


def filtruj_i_sortuj_towary(
    df: pd.DataFrame,
    fraza: str = "",
    tylko_niskie_lub_zero: bool = False,
    prog_niski: int = 15,
    sortowanie: str = "Nazwa (A-Z)",
) -> pd.DataFrame:
    """Filtruje i sortuje tabelę towarów bez modyfikacji oryginału."""
    wynik = df.copy()
    fraza_czysta = fraza.strip().lower()

    if fraza_czysta:
        wynik = wynik[wynik["nazwa"].str.lower().str.contains(fraza_czysta, na=False)]

    if tylko_niskie_lub_zero:
        wynik = wynik[wynik["liczba"] <= prog_niski]

    if sortowanie == "Nazwa (A-Z)":
        wynik = wynik.sort_values(by="nazwa", ascending=True, key=lambda s: s.str.lower())
    elif sortowanie == "Nazwa (Z-A)":
        wynik = wynik.sort_values(by="nazwa", ascending=False, key=lambda s: s.str.lower())
    elif sortowanie == "Liczba (rosnąco)":
        wynik = wynik.sort_values(by=["liczba", "nazwa"], ascending=[True, True])
    elif sortowanie == "Liczba (malejąco)":
        wynik = wynik.sort_values(by=["liczba", "nazwa"], ascending=[False, True])

    return wynik.reset_index(drop=True)


def tabela_z_statusem(df: pd.DataFrame, prog_niski: int = 15) -> pd.DataFrame:
    """Buduje pomocniczą tabelę prezentacyjną ze statusem zapasu (nie zmienia bazowego df)."""
    kopia = df.copy()
    if kopia.empty:
        kopia["status"] = pd.Series(dtype="str")
        return kopia

    def _status(liczba: int) -> str:
        if liczba == 0:
            return "BRAK (0 szt.)"
        if liczba <= prog_niski:
            return "NISKI STAN"
        return "OK"

    kopia["status"] = kopia["liczba"].apply(lambda x: _status(int(x)))
    return kopia


def usun_pozycje_zerowe(df: pd.DataFrame) -> pd.DataFrame:
    """Zwraca nowy DataFrame bez wierszy, których stan wynosi dokładnie 0."""
    wynik = df[df["liczba"] > 0].copy()
    wynik["liczba"] = wynik["liczba"].astype(int)
    return wynik.reset_index(drop=True)


def generuj_paragon_tekst(
    nr_dokumentu: str,
    typ_operacji: str,
    nazwa_towaru: str,
    ilosc: int,
    stan_po_operacji: int,
    laczna_liczba_w_magazynie: int,
) -> str:
    """Buduje w pamięci treść paragonu / potwierdzenia ruchu magazynowego."""
    teraz = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    kod_ruchu = "PZ / DOSTAWA" if "Dostawa" in typ_operacji else "WZ / WYDANIE"
    linie = [
        "==================================================",
        "           MAGAZYN TOWARÓW SPOŻYWCZYCH",
        "       POTWIERDZENIE OPERACJI MAGAZYNOWEJ",
        "==================================================",
        f"Nr dokumentu  : {nr_dokumentu}",
        f"Data i czas   : {teraz}",
        f"Typ ruchu     : {kod_ruchu}",
        "--------------------------------------------------",
        f"Towar         : {nazwa_towaru.strip()}",
        f"Ilość         : {int(ilosc)} szt.",
        f"Stan po ruchu : {int(stan_po_operacji)} szt.",
        "--------------------------------------------------",
        f"Razem w mag.  : {int(laczna_liczba_w_magazynie)} szt.",
        "Tryb działania: Pamięć sesji (bez zapisu na dysk)",
        "==================================================",
    ]
    return "\n".join(linie)


def generuj_raport_magazynu_tekst(df: pd.DataFrame, prog_niski: int = 15) -> str:
    """Generuje w pamięci kompletny raport stanu magazynu spożywczego."""
    teraz = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    stats = podsumowanie_magazynu(df, prog_niski=prog_niski)
    linie = [
        "==================================================",
        "     RAPORT BIEŻĄCEGO STANU MAGAZYNU SPOŻYWCZEGO",
        "==================================================",
        f"Wygenerowano  : {teraz}",
        f"Łącznie sztuk : {stats['laczna_liczba']} szt.",
        f"Liczba pozycji: {stats['liczba_pozycji']}",
        f"Niski stan    : {stats['pozycje_niskie']} (próg <= {prog_niski} szt.)",
        f"Stan zerowy   : {stats['pozycje_zerowe']}",
        "--------------------------------------------------",
        "POZYCJE MAGAZYNOWE:",
    ]
    if df.empty:
        linie.append("  (Magazyn pusty)")
    else:
        for _, wiersz in df.iterrows():
            linie.append(f"  - {wiersz['nazwa']}: {int(wiersz['liczba'])} szt.")
    linie.append("==================================================")
    return "\n".join(linie)
