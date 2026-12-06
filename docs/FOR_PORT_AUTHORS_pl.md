# Twój port w WARP HUB

**WARP HUB** to program na Workbench dla Amig z kartą Warp. Pokazuje porty na Amigę w jednym oknie, instaluje
je i aktualizuje, wprost z GitHuba przez HTTPS (AmiSSL 5; na kartach Warp WarpSSL). Ta strona jest dla
autorów, którzy trzymają swój port na GitHubie i chcą go mieć w WARP HUB.

W Twoim programie nie musi być nic z WARP HUB. WARP HUB potrzebuje tylko wydania w stałym układzie w Twoim
repozytorium. Zasady są niżej.

## Jak WARP HUB pobiera Twój port

1. Co godzinę zadanie w tym repozytorium (`.github/workflows/catalog.yml`) zagląda do Twojego repozytorium.
   - Znajduje najnowszy `releases/amiga/<Nazwa>-<wersja>.zip` i czyta go.
   - Zapisuje do katalogu (`catalog/catalog.txt`) każdy plik z rozmiarem i sumą SHA-256.
2. Na Amidze WARP HUB czyta katalog i pobiera pliki **jeden po drugim, z gita**:
   `https://raw.githubusercontent.com/<właściciel>/<repo>/<gałąź>/releases/amiga/<ścieżka>`.
   Nie pobiera ZIP-a, więc na Amidze nie trzeba UnZip.
3. Każdy plik jest sprawdzany sumą SHA-256. Plik, który się nie zgadza, nie zostaje zainstalowany.
4. Aktualizacja pobiera tylko pliki, które się zmieniły.

Dlatego **rozpakowana szuflada w gicie musi mieć dokładnie pliki z ZIP-a, bajt w bajt.** Z tego wynika
większość zasad poniżej.

## Lista kontrolna

- [ ] Repozytorium jest **publiczne**.
- [ ] W `releases/amiga/` jest bieżący ZIP, te same pliki rozpakowane i ikona szuflady.
- [ ] Nazwa ZIP-a to `<Nazwa>-<wersja>.zip`.
  - `<Nazwa>`: tylko litery, cyfry i `_`.
  - Wersja: liczby z kropkami (`0.9`, `1.2.3`).
- [ ] `.gitattributes` ma linię `releases/** -text`.
- [ ] Każdy plik z ZIP-a jest w gicie (uwaga na `.gitignore`).
- [ ] Główny program ma `$VER: <Nazwa> <wersja>`, z tą samą wersją co w nazwie ZIP-a.
- [ ] W `releases/` nie ma danych gry, ROM-ów, przekonwertowanej muzyki ani innych plików, których nie wolno
      Ci rozdawać.
- [ ] Opcjonalnie: historia wydań `doc/<Nazwa>_release*.txt` i instrukcja `doc/Install.txt`.
- [ ] Poprosiłeś o dodanie portu (koniec tej strony).

## 1. Układ wydania

```
releases/amiga/<Nazwa>.info           ikona szuflady gry
releases/amiga/<Nazwa>-<wersja>.zip   bieżące wydanie (tylko jeden ZIP)
releases/amiga/<Nazwa>/               te same pliki co w ZIP-ie, rozpakowane
    <Nazwa>, <Nazwa>.info             program i jego ikona (Tool Types)
    <nazwa>.ini, ...                  ustawienia, jeśli program je ma
    doc/, doc.info                    teksty dla gracza
    data/ReadMe.txt                   puste szuflady na dane, które gracz dokłada
```

- ZIP ma **jedną szufladę główną** `<Nazwa>/` (i opcjonalnie `<Nazwa>.info`). Pliki poza nią są odrzucane.
- W `releases/amiga/` trzymaj **tylko bieżący ZIP**. WARP HUB bierze najwyższą wersję, a starsze ZIP-y tylko
  powiększają repozytorium.
- Nazwy plików i szuflad:
  - dozwolone są litery, cyfry, `_ - . + & ( ) ' ,` i pojedyncze spacje w środku nazwy;
  - nie wolno `..` ani innych znaków;
  - plik z inną nazwą jest pomijany.
- Pojedynczy plik w gicie musi mieć mniej niż 100 MB (limit GitHuba).
- Wydanie może leżeć na dowolnej gałęzi. Daj znać, jeśli to nie jest gałąź domyślna.

## 2. Git musi mieć pliki bajt w bajt

Dopisz tę linię do `.gitattributes` w swoim repozytorium:

```
releases/** -text
```

**Po co ta linia.** Bez niej git na Windows (`core.autocrlf`) może zmienić końce linii w plikach tekstowych.
Gracz dostaje wtedy pliki inne niż w Twoim ZIP-ie.

Przykład: jeden port miał pliki indeksów, które wskazywały pozycje bajtów w tekstach z końcami linii CRLF,
a git trzymał te teksty z LF. Wszystkie teksty gry byłyby przesunięte.

**Repozytorium, które ma już wydanie.** Jeśli dopisujesz linię do takiego repozytorium, uruchom raz:

```
git add --renormalize releases/
```

**Wszystko z ZIP-a musi być w gicie.** Reguła w `.gitignore`, np. `data/`, ukrywa też
`releases/amiga/<Nazwa>/data/ReadMe.txt`. Dodaj takie pliki przez `git add -f` albo wyjątkiem w `.gitignore`.

**Sprawdzenie przed wysłaniem wydania.** Użyj `tools/check_release.py` z tego repozytorium:

```
python tools/check_release.py <katalog Twojego repozytorium>
```

Skrypt porównuje każdy plik najnowszego ZIP-a z gitem i z dyskiem oraz sprawdza `.gitattributes`. Na końcu
musi napisać „all the same in git”.

## 3. Wersja: `$VER`

Wpisz wersję w głównym programie, jak w każdym programie na Amigę:

```c
const char version_tag[] = "$VER: MojaGra 0.42 (20.11.2026)";
```

Numer musi być ten sam co w nazwie ZIP-a (`MojaGra-0.42.zip`). Z niego WARP HUB wie, czy gra jest
zainstalowana i w której wersji, także gdy gracz zainstalował ją ręcznie. Pokazuje wtedy „Zainstalowana 0.42”
albo „Nowa wersja”.

**Jak WARP HUB znajduje główny program:**

- Program leży wprost w `<Nazwa>/`, a obok jest jego ikona `.info`.
- Gdy jest ich kilka (gra i narzędzie), liczy się największy plik.
- Przycisk **Uruchom** w WARP HUB startuje ten program tak jak dwuklik na ikonie, z jej Tool Types.

Szuflada gry na dysku gracza powinna mieć nazwę z paczki (`MojaGra`, nie `MojaGra-test`). Inaczej WARP HUB
jej nie znajdzie.

## 4. Pliki gracza

WARP HUB zapisuje te pliki **tylko wtedy, gdy ich nie ma**. Aktualizacja nigdy ich nie podmienia:

- ikona szuflady `<Nazwa>.info`;
- ikony programów (gracz mógł zmienić ich Tool Types);
- `*.ini`, `*.prefs`, `*.cfg`.

Każdy inny plik wydania jest podmieniany, gdy się zmieni.

Dlatego **nowa opcja musi mieć wartość domyślną w programie**, bo stary `.ini` gracza jej nie zna. Pliki,
które program zapisuje w trakcie działania (zapisy gry, najlepsze wyniki), nie są częścią wydania, więc WARP HUB
nigdy ich nie rusza.

## 5. Dane gry i ROM-y

Nigdy nie wkładaj do `releases/` oryginalnych danych gry, ROM-ów, przekonwertowanej muzyki ani prywatnych
tłumaczeń. WARP HUB dałby je każdemu graczowi.

Zamiast tego zostaw szuflady puste i do każdej włóż `ReadMe.txt`. Napisz w nim wprost:
- które pliki tam idą;
- skąd je wziąć;
- jak mają się nazywać.

Przykład:

```
releases/amiga/MojaGra/data/ReadMe.txt
```

WARP HUB pokazuje te teksty w oknie **„Instrukcja uruchomienia”**. Jeśli masz `<Nazwa>/doc/Install.txt`,
okno pokazuje ten plik zamiast nich. Użyj go, gdy uruchomienie wymaga więcej niż skopiowania plików.

## 6. Teksty dla okna WARP HUB (opcjonalne)

| Plik | Co robi z nim WARP HUB |
|---|---|
| `<Nazwa>/doc/<Nazwa>_release_en.txt` | historia wydań po angielsku |
| `<Nazwa>/doc/<Nazwa>_release.txt` | historia wydań po polsku |
| `<Nazwa>/doc/<Nazwa>_release_de.txt` | historia wydań po niemiecku |
| `<Nazwa>/doc/Install.txt` | okno „Instrukcja uruchomienia” |

Historia wydań:
- WARP HUB pokazuje ją przy grze w języku gracza, a gdy tego języka brakuje – po angielsku.
- Format: zwykły tekst w UTF-8 (albo samo ASCII), linie po ok. 70 znaków.
- Najnowsze wydanie na początku.
- Linie jednego akapitu są łączone i zawijane do szerokości okna.

Nazwa, opis i wymagania widoczne w WARP HUB **nie** pochodzą z Twojego repozytorium. Są w katalogu WARP HUB,
po angielsku, polsku i niemiecku. Przysyłasz je, gdy prosisz o dodanie portu.

## 7. Program zamiast gry (opcjonalne)

WARP HUB zwykle wkłada grę do własnej szuflady (`Games/MojaGra/`). Program, który musi leżeć we wspólnej
szufladzie obok innych programów, może mieć w katalogu oznaczenie `FLAT`. Wtedy:
- instalowane są tylko pliki ze środka `<Nazwa>/`, bez `doc/` i ikony szuflady;
- stary program zostaje jako `<program>.old`.

Daj znać, jeśli Twój program tego potrzebuje.

## 8. Nowe wydania

- **Twoje wydanie trafia do graczy po zatwierdzeniu.**
  - Dla portu w cudzym repozytorium WARP HUB trzyma sprawdzone wydanie (`APPROVED <wersja> <commit>`
    w katalogu).
  - Twoje następne wydanie dociera do graczy, gdy je zatwierdzimy.
  - Daj znać, gdy jest nowe wydanie (issue w tym repozytorium).
- **Po Twoim pushu:**
  - zadanie katalogu uruchamia się co godzinę;
  - potem GitHub trzyma pliki `raw` w pamięci podręcznej do 5 minut;
  - na Amidze: **Odśwież** pokazuje nową wersję, a **Aktualizuj** pobiera tylko zmienione pliki.
- **Nie przepisuj historii** commita z zatwierdzonym wydaniem (żadnego `push --force` nad nim). WARP HUB
  pobiera dokładnie z tego commita.

**Wydanie na osobnej gałęzi.** Gdy wydania nie da się trzymać na gałęzi kodu (np. wydanie potrzebuje plików,
których gałąź kodu nie ma):
- może leżeć na osobnej gałęzi z samym `releases/amiga/`;
- podaj nam jej nazwę;
- nie łącz jej z główną gałęzią.

## 9. Jak dodać swój port

Załóż issue w **https://github.com/cizar-szymon/Amiga_WarpHub/issues** i podaj:

1. **Link do repozytorium** (i gałąź, jeśli wydanie nie jest na domyślnej).
2. **Nazwę i opis:** nazwa gry albo programu i jedno–dwa zdania opisu po angielsku; jeśli możesz, także po
   polsku i niemiecku.
3. **Wymagania**, każde w krótkiej linii:
   - procesor (`68040 / 68060`);
   - zegar (`100 MHz zalecane`);
   - pamięć (`32 MB Fast RAM`);
   - system i ekran (`AmigaOS 3.2, RTG 16-bit`);
   - dane, których potrzebuje gracz (`Dane: oryginalne pliki gry`).
4. **Grupy WARP HUB**, w których działa (może być kilka):
   - **WARP** – natywnie na kartach Warp, 68040 / 68060;
   - **WARP_ARM** – używa procesora ARM z dużą pamięcią na Warp 1260X / 7060, np. włączanego opcją albo
     w menu gry;
   - **PPC** – PowerPC;
   - inne;
   - programy.
5. **Obrazek:** ekran tytułowy albo typowa scena. WARP HUB pokazuje go w 224×140 pikselach i 256 kolorach;
   przeskalujemy go sami.

Sprawdzimy wydanie, dodamy port do katalogu i zatwierdzimy bieżące wydanie. Pojawi się w WARP HUB po
najbliższym cogodzinnym przebiegu.

## Pytania

Załóż issue w https://github.com/cizar-szymon/Amiga_WarpHub/issues.

*Wersja angielska: [FOR_PORT_AUTHORS.md](FOR_PORT_AUTHORS.md).*
