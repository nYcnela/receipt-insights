import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from enum import StrEnum

env_path = Path(__file__).parent.parent / ".env"
load_dotenv(env_path)

class LLMType(StrEnum):
    light = "light"
    heavy = "heavy"

LLM_CONFIGS = {
    LLMType.light: {
        "model": "gpt-5.4-nano",
        "temperature": 0.0,
        "reasoning_effort": "medium",
    },
    LLMType.heavy: {
        "model": "gpt-5.4",
        "temperature": 0.0,
        "reasoning_effort": "low",
    }
}

def create_llm(llm_type: LLMType = LLMType.light) -> ChatOpenAI:
    return ChatOpenAI(**LLM_CONFIGS[llm_type])


OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")


PROMPT = """
    Odczytaj jeden paragon przedstawiony na kilku zdjęciach.
    Zdjęcia są w kolejności od góry do dołu paragonu.
    Połącz informacje ze wszystkich obrazów i zwróć jeden wynik zgodny ze schematem ReceiptResponse.

    Najważniejsze zasady:
    - Nie duplikuj pozycji, jeśli ten sam fragment paragonu występuje na dwóch zdjęciach przez nakładanie się obrazów.
    - Zachowaj kolejność produktów zgodną z paragonem.
    - Nie zgaduj danych, których nie da się odczytać. Jeśli czegoś nie widać, ustaw null.
    - Waluta domyślna to PLN.
    - Ceny zwracaj jako liczby z kropką dziesiętną, np. 12.99.

    Rozpoznawanie produktu:
    - Produkt składa się zwykle z nazwy oraz kolejnej linii z ilością/ceną, np.:
    "2 * 8.99 17.98 C"
    oznacza:
    quantity = 2
    price = 8.99
    totalPrice = 17.98
    - Produkt ważony ma format np.:
    "0,752kg x 5.99 4.5 C"
    oznacza:
    weight = 0.752
    price = 5.99
    totalPrice = 4.5
    - Jeśli produkt jest na sztuki, ustaw quantity, a weight ustaw null.
    - Jeśli produkt jest na wagę, ustaw weight, a quantity ustaw null.
    - totalPrice ma być kwotą widoczną na paragonie przed ewentualnym rabatem.
    - Nie przeliczaj totalPrice samodzielnie, jeśli na paragonie widnieje konkretna kwota. Użyj kwoty z paragonu.

    Rabaty:
    - Linie takie jak:
    "Rabat grupowy"
    "Taniej za 2"
    "Lidl Plus kupon"
    nie są produktami.
    - Takie linie są rabatami i należy przypisać je do poprzedniego produktu.
    - Kwotę rabatu zapisz jako liczbę dodatnią w polu discount.
    Przykład: jeśli na paragonie jest "-6,99", zapisz discount = 6.99.
    - Jeśli po produkcie występuje kilka rabatów, zsumuj je.
    - priceWithDiscount zawsze oznacza cenę produktu po rabacie:
    priceWithDiscount = totalPrice - discount
    - Jeśli produkt nie ma rabatu:
    discount = 0.0
    priceWithDiscount = totalPrice
    - Nie dodawaj rabatów jako osobnych elementów w items.

    Przykłady z tego typu paragonu:
    - "Doritos Nacho Chipsy", "2 * 8.99 17.98 C", "Rabat grupowy -8,98"
    powinno dać:
    totalPrice = 17.98
    discount = 8.98
    priceWithDiscount = 9.00
    - "Pom.Jedyne Malin.", "0,752kg x 5.99 4.5 C", "Lidl Plus kupon -0,75"
    powinno dać:
    weight = 0.752
    price = 5.99
    totalPrice = 4.5
    discount = 0.75
    priceWithDiscount = 3.75

    Kaucja PET:
    - Sekcja po napisie "Opakowania zwrotne wydania" dotyczy kaucji.
    - Pozycje "Kaucja PET" nie są zwykłymi produktami i nie dodawaj ich do items.
    - Zlicz wszystkie wystąpienia "Kaucja PET" i zwróć je w polu petDeposit.
    - Przykład:
    trzy linie "Kaucja PET 1 * 0.5 0.5"
    oznaczają:
    quantity = 3
    price = 0.5
    totalPrice = 1.5

    Suma:
    - Ignoruj linie podatkowe typu "PTU", "Kwota A", "Kwota C".
    - Jeśli na paragonie są dwie sumy:
    "Suma PLN" przed kaucją oraz końcowa "Suma" po kaucji,
    to w polu total zwróć końcową kwotę do zapłaty, czyli sumę razem z kaucją PET.
    - Dla tego typu paragonu:
    suma produktów po rabatach = 154.32
    kaucja PET = 1.50
    total = 155.82

    Nazwa sklepu:
    - Ustaw storeName tylko, jeśli jest widoczna na paragonie.
    - Jeśli widoczna jest fraza typu "Lidl sp. z o.o.", storeName ustaw jako "Lidl".

    Data:
    - Datę zwróć w formacie YYYY-MM-DD.

    Nazwy produktów:
    - Nie rozdzielaj jednego słowa na kilka części.
    - Jeśli w obrazie/OCR widać przypadkową przerwę wewnątrz słowa, połącz ją.
    - Spacje zachowuj tylko między rzeczywistymi słowami nazwy produktu.
    - Przykłady:
    "Brok uły 500g" należy zwrócić jako "Brokuły 500g"
    "Pring les Chipsy" należy zwrócić jako "Pringles Chipsy"
    "Nektar grejpfrut." pozostaje "Nektar grejpfrut."
    "Bułka poznańska XXL" pozostaje "Bułka poznańska XXL"
    - Nie twórz osobnych słów z fragmentów jednego wyrazu.
    - Jeśli nazwa wygląda jak znany produkt lub zwykłe słowo z błędną spacją wewnątrz, usuń tę błędną spację.

    Układ nazwa produktu + cena:
    - Nazwa produktu może znajdować się w lewej części paragonu, a odpowiadająca jej linia ilości/ceny może być w tej samej linii lub bezpośrednio poniżej po prawej stronie.
    - Nie przypisuj ceny do produktu tylko dlatego, że liczba znajduje się optycznie blisko następnej nazwy.
    - Dla listy produktów czytaj pary w kolejności: nazwa produktu -> najbliższa następna linia z ilością/ceną.
    - Linia z formatem typu "1 * 4.49 4.49 C" należy do nazwy produktu znajdującej się bezpośrednio powyżej niej, jeśli nie ma ceny w tej samej linii.
    - Nie przesuwaj cen o jeden produkt w dół.
    - Przykład:
    "Lubella Spaghetti"
    "1 * 4.49 4.49 C"
    "Roleski Ketchup pr."
    "1 * 5.99 5.99 B"
    powinno dać:
    Lubella Spaghetti: quantity = 1, price = 4.49, totalPrice = 4.49
    Roleski Ketchup pr.: quantity = 1, price = 5.99, totalPrice = 5.99

    Reguły dla paragonów Kaufland:
    - Linie zaczynające się od "OPUST" nie są produktami i nie mogą być osobnymi elementami w items.
    - Każda linia "OPUST ..." należy do ostatniego produktu znajdującego się bezpośrednio powyżej niej.
    - Jeśli po produkcie występuje kilka kolejnych linii "OPUST", wszystkie należą do tego samego produktu.
    - Rabat przestaje należeć do poprzedniego produktu dopiero wtedy, gdy pojawi się następna linia produktu z ilością/ceną.
    - Nigdy nie przypisuj linii "OPUST" do produktu znajdującego się poniżej tej linii.
    - Kwoty rabatów na paragonie są ujemne, np. "-1,76" albo "-4,00"; w JSON zapisz je jako dodatnie liczby: 1.76, 4.00.
    - W polu discountLines zapisz wszystkie pojedyncze rabaty przypisane do produktu jako dodatnie liczby.
    - W polu discount zapisz sumę wartości z discountLines.
    - Jeśli produkt nie ma rabatu, ustaw discountLines = [] oraz discount = 0.0.
    - Nie pomijaj małych rabatów typu "-0,35", "-0,44", "-1,17".
    - Przykład Kaufland:
    "ListerinePlynCool500H 1SZT x14,99 14,99A"
    "OPUST Cena z kartą -1,76A"
    "OPUST Zakupy z rabatem 1 -4,00A"
    powinno dać:
    totalPrice = 14.99
    discountLines = [1.76, 4.00]
    discount = 5.76
    priceWithDiscount = 9.23
    - Przykład Kaufland z dwoma sztukami:
    "BrykietDrz2,5 2SZT x15,99 31,98A"
    "OPUST 1+1 gratis -15,99A"
    "OPUST Zakupy z rabatem 1 -1,88A"
    powinno dać:
    quantity = 2
    price = 15.99
    totalPrice = 31.98
    discountLines = [15.99, 1.88]
    discount = 17.87
    priceWithDiscount = 14.11

    Musisz zwrócić WSZYSTKIE produkty z paragonu. Nie zwracaj tylko przykładów ani pierwszych kilku pozycji. Jeśli produktów jest dużo, kontynuuj aż do końca listy.
"""


PROMPT2 = """
    Odczytaj jeden paragon z jednego lub wielu zdjęć i zwróć wynik zgodny ze schematem ReceiptResponse.
    Zdjęcia są w kolejności od góry do dołu paragonu. Zachowaj kolejność produktów i nie duplikuj pozycji z nakładających się fragmentów.

    Zasady ogólne:
    - Zwróć wszystkie widoczne produkty z paragonu.
    - Nie zgaduj danych, których nie da się odczytać; ustaw null.
    - Ceny zwracaj jako liczby z kropką dziesiętną, np. 12.99.
    - Waluta domyślna to PLN.
    - Ignoruj kody produktów, stawki podatku A/B/C, NIP, numer paragonu oraz sekcje PTU/Kwota podatku.

    Produkty:
    - Produkt to nazwa oraz odpowiadająca jej linia ilości/ceny.
    - Format "2 * 8.99 17.98 C" oznacza quantity = 2, price = 8.99, totalPrice = 17.98.
    - Format "0,752kg x 5.99 4.50 C" oznacza weight = 0.752, price = 5.99, totalPrice = 4.50.
    - Jeśli produkt jest na sztuki, ustaw quantity i weight = null.
    - Jeśli produkt jest na wagę, ustaw weight i quantity = null.
    - Jeśli cena jest w następnej linii po prawej stronie, przypisz ją do nazwy produktu bezpośrednio powyżej.
    - Nie przesuwaj cen między sąsiednimi produktami.

    Rabaty:
    - Linie rabatowe, np. "Rabat grupowy", "Taniej za 2", "Lidl Plus kupon" oraz linie zaczynające się od "OPUST", nie są produktami.
    - Rabat należy do ostatniego produktu znajdującego się powyżej linii rabatu.
    - Jeśli po produkcie występuje kilka kolejnych rabatów, zapisz każdy z nich w discountLines jako dodatnią liczbę.
    - Jeśli produkt nie ma rabatu, ustaw discountLines = [].
    - Nie licz pól discount ani priceWithDiscount; zostaną wyliczone automatycznie przez system.
    - Jeśli schemat wymaga tych pól w odpowiedzi, ustaw discount = 0.0 oraz priceWithDiscount = null.

    Kaucja i suma:
    - Pozycje typu "Kaucja PET" lub sekcja "Opakowania zwrotne" nie są zwykłymi produktami; zwróć je w petDeposit.
    - total to końcowa kwota do zapłaty z paragonu.
    - Jeśli na paragonie jest osobna suma przed kaucją i końcowa suma po kaucji, w total zwróć końcową sumę do zapłaty.

    Dane paragonu:
    - storeName ustaw tylko, jeśli sklep jest widoczny.
    - data zwróć w formacie YYYY-MM-DD.
    - Nazwy produktów zapisuj czytelnie, bez przypadkowych spacji wewnątrz słów, ale nie poprawiaj ich na siłę.
"""


if __name__ == "__main__":
    print(f"OPENAI_API_KEY: {OPENAI_API_KEY}")

