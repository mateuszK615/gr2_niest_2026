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
    """Rejestruje dostawę (przyjęcie) n sztuk towaru do magazynu."""
    nazwa_czysta = nazwa.strip()
    if not nazwa_czysta:
        raise ValueError("Nazwa towaru nie może być pusta.")
    if n <= 0:
        raise ValueError("Liczba sztuk przy dostawie musi być większa od zera.")

    nowy_df = df.copy()
    maska = nowy_df["nazwa"].str.lower() == nazwa_czysta.lower()

    if maska.any():
        # Aktualizacja istniejącego towaru bez przypisania łańcuchowego
        nowy_df.loc[maska, "liczba"] = nowy_df.loc[maska, "liczba"] + int(n)
    else:
        # Dopisanie nowego towaru za pomocą pd.concat
        nowy_wiersz = pd.DataFrame([{"nazwa": nazwa_czysta, "liczba": int(n)}])
        nowy_df = pd.concat([nowy_df, nowy_wiersz], ignore_index=True)

    nowy_df["liczba"] = nowy_df["liczba"].astype(int)
    return nowy_df


def wydanie(df: pd.DataFrame, nazwa: str, n: int) -> pd.DataFrame:
    """Rejestruje wydanie n sztuk towaru z magazynu."""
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

    # Przy stanie 0 wiersz pozostaje w tabeli
    nowy_df.loc[maska, "liczba"] = aktualny_stan - int(n)
    nowy_df["liczba"] = nowy_df["liczba"].astype(int)
    return nowy_df


def realizuj_ruch_magazynowy(
    df: pd.DataFrame, typ_operacji: str, nazwa: str, n: int
) -> pd.DataFrame:
    """Dodatkowa funkcja dyspozytorska obsługująca dostawę lub wydanie."""
    if typ_operacji == "Dostawa (Przyjęcie)":
        return przyjecie(df, nazwa, n)
    if typ_operacji == "Wydanie":
        return wydanie(df, nazwa, n)
    raise ValueError(f"Nieznany typ operacji magazynowej: {typ_operacji}")
