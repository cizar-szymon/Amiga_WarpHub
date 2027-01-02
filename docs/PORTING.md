# WARP HUB – stan prac, decyzje, wyniki

## Stan prac

| Krok | Stan |
|---|---|
| 1. Repo, katalog gier (`catalog/catalog.txt`), generator `tools/make_catalog.py` z testami | ✅ 19.11.2026 |
| 2. Klient do Shella `WarpHubCLI` (AmiSSL, pobieranie z `raw.githubusercontent.com`, SHA-256, SNTP) | ✅ 19.11.2026, Amiga 2 |
| 3. Test HTTPS z GitHubem: Amiga 2 ✅; Amiga 1, WinUAE, obciążenie CPU (WarpSSL) | ⏳ |
| 4. Zegar Amigi a certyfikaty: SNTP tylko do sprawdzenia certyfikatu (zrobione, do potwierdzenia przez użytkownika) | ✅ / decyzja |
| 5. GUI `WarpHub` 0.2 (ReAction + kafelki, PL/EN/DE, instalacja w oknie) | ✅ pierwsza wersja 19.11.2026, Amiga 2 |
| 6. Instalacja / aktualizacja w GUI, aktualizacja samego WARP HUB | ⏳ |
| 7. Repo `cizar-szymon/Amiga_WarpHub` na GitHubie, publiczne (katalog z `raw` działa na Amidze 2) | ✅ 19.11.2026 |
| 8. Wydanie WARP HUB (numer, ZIP, opisy PL/EN/DE, aktualizacja samego siebie) | ⏳ |

## Decyzja: pobieranie wprost z GitHuba (19.11.2026)

**WARP HUB pobiera gry wprost z GitHuba przez HTTPS** z AmiSSL 5. Na kartach Warp od
oprogramowania 3.074 AmiSSL przyspiesza **WarpSSL**: szyfrowanie AES-GCM i ChaCha20-Poly1305
oraz uzgadnianie TLS robi karta. Warp560 / 100 MHz: ok. 1 MB/s przy 55% CPU zamiast 450 KB/s
przy 100%.

Dlaczego tak:
- TLS gwarantuje, że pliki pochodzą z GitHuba, a SHA-256 z katalogu sprawdza każdy plik;
- nie potrzeba żadnego własnego serwera.

Wymagania gracza: AmiSSL 5 (`amisslmaster.library` ≥ 5), stos TCP/IP, poprawna data
(certyfikaty).

Jak to działa:
- `tools/make_catalog.py` (na PC) pyta GitHub API o najnowszy `releases/amiga/<Gra>-<v>.zip`
  na domyślnej gałęzi repo, pobiera go i zapisuje do `catalog/catalog.txt` każdy plik szuflady
  gry: rozmiar, SHA-256, flagę `N` / `K`;
- każdy plik jest porównany z drzewem gita tej gałęzi (SHA-1 bloba), więc to, co Amiga
  pobierze pojedynczo z
  `https://raw.githubusercontent.com/<repo>/<gałąź>/releases/amiga/<ścieżka>`, jest
  dokładnie tym, co w wydaniu;
- Amiga nie używa GitHub API (limit 60 zapytań na godzinę), tylko `raw`;
- flaga `K` oznacza plik gracza: ikonę programu z Tool Types, ikonę szuflady, `*.ini`,
  `*.prefs`, `*.cfg`. Te pliki są zapisywane tylko wtedy, gdy ich nie ma;
- `README` to `ReadMe.txt` z pustych szuflad na dane, czyli co gracz musi dołożyć.

Format katalogu: opis na początku `tools/make_catalog.py`.

Sprawdzanie wersji w grach (przycisk UPDATE) jest do ustalenia z użytkownikiem. Gry mogłyby
czytać ten sam `catalog.txt`.

## Wyniki

### Katalog (19.11.2026)
- Publiczne są 3 repo: Settlers 0.139 (`amiga-port`, 27 plików, 6,7 MB), OpenDUNE 0.54
  (`main`, 21 plików, 1,1 MB) i Diablo 0.48 (`main`, 251 plików, 18,2 MB).
- Miner 2049er, Syndicate Wars, Vastar i Xain'd Sleena: GitHub daje 404 (repo prywatne albo
  nieopublikowane). Generator je pomija; Amiga pobiera bez logowania.
- `tools/check_raw.py --all`: wszystkie 299 plików pobranych z `raw.githubusercontent.com`
  zgadza się z katalogiem (rozmiar + SHA-256), 82 s na PC.
- Testy: `python -m unittest discover -s tools/tests` – 9 testów OK.

### Do poprawienia w repo gier (znalezione przez generator)
- **CRLF w ZIP-ach:** w gicie pliki tekstowe mają LF, w ZIP-ie zrobionym na Windows CRLF.
  Generator bierze wersję z gita (LF) i pisze ostrzeżenie. Dotyczy:
  - Settlers `doc/micromod-licence.txt`;
  - OpenDUNE `doc/COPYING`;
  - Diablo 9 plików `mods/hf/txtdata/**/*.tsv`.

  Skrypty wydań powinny pakować pliki z gita (`git archive` / `git show`) albo z LF.
- **OpenDUNE `data/ReadMe.txt`** jest w ZIP-ie, ale nie w gicie (pewnie `.gitignore`), więc
  nie da się go pobrać przez `raw`. Pominięty.
- **Diablo** ma ścieżki ze spacjami (`assets/lua/mods/Floating Numbers - XP/init.lua`).
  Katalog je dopuszcza (pojedyncze spacje wewnątrz nazwy, ścieżka jest ostatnim polem linii).

### Amiga 2 (A4000 + Warp 7060), AmiSSL (19.11.2026)
- `amisslmaster.library 5.24`, OpenSSL 3.5.4 (`AmiSSL:` = `WorkSD:Net/AmiSSL`, certyfikaty
  w `AmiSSL:Certs`).
- `wget 1.10.1` w systemie nie obsługuje HTTPS.
- `OpenSSL s_client` do `raw.githubusercontent.com`: przy dacie Amigi 01-Jan-78 (brak baterii)
  certyfikat jest odrzucany: „certificate is not yet valid”. **Klient musi rozwiązać zegar.**
- `s_client` nie kończy się po zamknięciu połączenia i blokuje AmiAgenta (`RUN` czeka). Nie
  używać go przez `run`. Pomiar prędkości zrobi własny klient.
- Działa `C:WarpSSL` (widoczny w `Status`).

### WarpHubCLI 0.1 na Amidze 2 (19.11.2026, `RAM:WarpHub-test`, katalog lokalny `CATALOG=`)

Budowa: `sh tools/build_amiga.sh` (bebbo gcc 6.5 w Dockerze, SDK AmiSSL z `C:miga-devmissl`).
Binarka ma 33 KB, `__stkinit` jest (Makefile sprawdza), `find64.sh` pokazuje 0 instrukcji
64-bit mul/div. Testy przez AmiAgenta: `sh tools/amiga_test.sh <cfg> <nazwa> <argumenty>`
(uruchamia w tle z logiem, bo zawieszony `run` blokuje AmiAgenta).

| Test | Wynik |
|---|---|
| `TIME` | zegar Amigi 1978-01-01, NTP 2026-11-19 – poprawny |
| `LIST LANG=pl` | 3 gry z katalogu |
| `INSTALL opendune` (21 plików, 1,0 MB) | 6,3 s, 173 KB/s, TLSv1.3 TLS_AES_128_GCM_SHA256, wszystkie SHA-256 zgodne |
| `CHECK opendune` po instalacji | 0 plików do pobrania, 4 pliki gracza zostawione |
| uszkodzony program, zmieniony `opendune.ini`, skasowany `doc/COPYING` → `INSTALL` | pobrane tylko 2 pliki (490 KB, 1,5 s); stary program w `old/OpenDUNE-0.54`; `opendune.ini` gracza nietknięty |
| katalog z błędną SHA-256 programu | „wrong SHA-256 – not taken”, gra bez zmian, brak `.upd` |
| `INSTALL diablo` (251 plików, 17,3 MB) | 72,7 s, średnio 244 KB/s |
| jeden plik 5,2 MB (`devilutionx`) | 7,3 s, **721 KB/s** (z SHA-256 i zapisem do RAM:) |
| sprawdzenie 251 lokalnych plików (SHA-256 17 MB) | 7,6 s |

Wnioski:
- Duże pliki schodzą z prędkością ok. 720 KB/s. Przy wielu małych plikach dominuje czas
  zapytania, ok. 190 ms na plik (Diablo: 48 s z 73 s).
- Do poprawy: kilka zapytań naraz (pipelining HTTP/1.1) albo 2–3 połączenia.
- Jeden serwer NTP raz nie odpowiedział. Klient próbuje teraz kolejno `pool.ntp.org`,
  `time.cloudflare.com`, `time.google.com`, `europe.pool.ntp.org`.
- Nie zmierzone: obciążenie CPU w trakcie pobierania (czy WarpSSL faktycznie pracuje), Amiga 1,
  WinUAE.

## Okno WARP HUB (19.11.2026)

Decyzje użytkownika (19.11.2026):
- **GUI:** ReAction (OS 3.2) z galerią kafelków rysowaną przez program;
- **obrazki:** PNG w repo WarpHub (`catalog/images/<gra>.png`, 224×140, 256 kolorów,
  `tools/make_images.py`; źródła w `games.json`, pole `image`), czytane przez datatypes;
- **katalog instalacji:** program zawsze pyta (requester ASL), aktualizacja idzie do
  zapamiętanej szuflady;
- **ustawienia:** `WarpHub.prefs` obok programu (`LANGUAGE`, `CATALOG`, `INSTALLED <gra> <wersja> <szuflada>`).

Budowa okna (`amiga/warphub.c`):
- **u góry:** pasek stanu i postępu (fuelgauge), wybór języka, „Odśwież”;
- **galeria:** `space.gadget`, rysowana hookiem. Kafelek ma obrazek, nazwę i stan:
  do pobrania / zainstalowana / nowa wersja. Kliknięcie obsługuje `IDCMP_MOUSEBUTTONS`, bo
  `space.gadget` podaje pozycję myszy tylko w notyfikacjach. Przewijanie: scroller, kółko
  myszy, strzałki;
- **strona gry:** drugi `space.gadget` (opis, rozmiar, repo, „potrzebne pliki gry”) i przycisk
  Zainstaluj / Aktualizuj / Sprawdź pliki oraz Przerwij;
- **historia zmian:** listbrowser z pliku `<Gra>_release*.txt` gry, zawijana do szerokości.

Sieć działa w osobnym procesie (`hub_worker.c`), bo baza `bsdsocket` należy do jednego
procesu, a okno nie może czekać:
- odświeżanie: katalog, obrazki i historie zmian do `PROGDIR:cache/`, każdy plik sprawdzony
  SHA-256;
- instalacja: `hub_plan` + `hub_install`, postęp sygnałem do okna.

Przy starcie okno pokazuje katalog z pamięci podręcznej, a odświeżenie idzie w tle.

Pamięć modułów przez `AllocVec` (`hub_mem.h`), bo pula `malloc` libnix nie jest bezpieczna
przy dwóch procesach.

Teksty: polski bez ogonków (jak opisy gier w paczkach – czcionki Workbencha nie mają
polskich liter), niemiecki w Latin-1; `hub_to_latin()` zamienia UTF-8 z katalogu.

Pułapki bebbo gcc:
- makra `reaction_macros.h` (`End`) nie działają, bo `NewObject` jest tu makrem. Trzeba
  pisać `NewObject(..., TAG_END)`;
- bazy klas ReAction muszą być zainicjowane (`= NULL`). Jako symbole „common” dociągają
  zaślepki libnix, które próbują otworzyć „window.library”.

Testy na Amidze 2 (`RAM:WarpHub-test`, katalog lokalny `CATALOG=`, bo repo jeszcze nie jest
publiczne):

| Test | Wynik |
|---|---|
| start z Shella i z ikony (`WBStart`, `amiga/tools/wbstart.c`) | okno otwarte, katalog odświeżony, Esc zamyka okno i proces sieci |
| obrazki PNG (datatypes) na ekranie RTG 16-bit | poprawne |
| historia zmian z GitHuba (6 plików do `cache/notes`) | pobrana, wyświetlona |
| `LANG=de` | niemieckie napisy i opisy |
| `TESTINSTALL=settlers TESTTO=RAM:WarpHub-test/gui` (opcja testowa tylko z Shella, bez requesterów) | pasek postępu w trakcie, potem „Zainstalowana 0.139”, wpis w `WarpHub.prefs` |

Nie sprawdzone: klikanie (AmiAgent nie ma myszy) – wybór kafelka, requester ASL,
pytania Tak/Nie, Przerwij w trakcie, zmiana języka w oknie; Amiga 1; WinUAE; ekran 8-bit.
Ikona programu – do zrobienia i pokazania użytkownikowi.

## Symulacja wszystkich portów (19.11.2026)

`python tools/make_catalog.py --simulate` tworzy `catalog/catalog-test.txt` (poza gitem):
- gry publiczne przepisuje z `catalog.txt`, bez zapytań do GitHub API (limit 60 na godzinę
  wyczerpał się przy próbach);
- gry, których repo nie jest publiczne, bierze z lokalnych ZIP-ów
  (`games.json`, pole `local`), z linią `SOURCE local`;
- historie zmian tych gier zapisuje do `catalog/notes/` (poza gitem), bo Amiga nie pobierze
  ich z GitHuba.

10 gier:

| Gra | Wersja | Źródło | Rozmiar |
|---|---|---|---|
| Settlers | 0.139 | GitHub | 6,7 MB |
| OpenDUNE | 0.54 | GitHub | 1,1 MB |
| Diablo | 0.48 | GitHub | 18,2 MB |
| Miner 2049er | 0.1 | lokalnie | 0,25 MB |
| Syndicate Wars | 0.220 | lokalnie | 5,8 MB |
| Vastar | 0.1 | lokalnie | 0,19 MB |
| Xain'd Sleena | 0.9.17 | lokalnie | 0,36 MB |
| Wizard of Wor | 0.1 | lokalnie | 0,22 MB |
| AmiXcom | 0.106 | lokalnie (bez repo) | 42,6 MB |
| ZOD | 0.12 | lokalnie (repo AMIGAbench/ZodEngine, ZIP poza gitem) | 15,0 MB |

GTA nie ma jeszcze wydania w `releases/amiga`.

Obsługa w oknie:
- gry z `SOURCE local` mają na kafelku „Wkrótce”, na stronie informację, że repo nie jest
  publiczne, i wyłączony przycisk instalacji;
- korzeń szuflady bierze się z zawartości ZIP-a (ZOD: `Zod-0.12.zip` ma szufladę `ZOD`).

Inne zmiany:
- **okno:** wysokość ok. 85% ekranu (do 860 px), galeria 66%; na 1920×1080 mieszczą się
  2 rzędy, reszta po przewinięciu;
- **strzałki w lewo / w prawo** wybierają grę i przewijają galerię do niej; w górę / w dół
  i kółko myszy przewijają;
- **kodowanie:** historia zmian AmiXcom po polsku jest w ISO-8859-2, nie w UTF-8.
  `hub_to_latin()` zamienia bajty spoza UTF-8 z polskich liter ISO-8859-2.

Sprawdzone na Amidze 2: 10 kafelków z obrazkami, przewijanie, wybór AmiXcom strzałkami,
strona z informacją testową, historia zmian z lokalnej kopii.

## Grupy i przyciski filtrowania (19.11.2026)

Prośba użytkownika: u góry, zamiast paska z liczbą gier, przyciski filtrowania. Grupy gier
ustawiamy sami: `games.json`, pole `tags` (jedna lub kilka), w katalogu linia
`TAGS pc,new`.

| Przycisk (PL / EN / DE) | Klucz | Klawisz |
|---|---|---|
| Wszystkie / All / Alle | – | 1 |
| Nowości / New / Neu | `new` | 2 |
| Programy / Programs / Programme | `apps` | 3 |
| WarpExtreme | `warpextreme` | 4 |
| Arcade | `arcade` | 5 |
| PC port / PC-Port | `pc` | 6 |
| MAC port / MAC-Port | `mac` | 7 |
| Inne / Other / Andere | `other` | 8 |

„Wszystkie” dodane, żeby dało się wrócić do pełnej listy. Pasek stanu z postępem, wybór
języka i „Odśwież” są teraz na dole okna. Grupa bez gier pokazuje „Na razie brak gier w tej
grupie.”.

Grupy przypisane na próbę (do ustawienia przez użytkownika):

| Grupa | Gry |
|---|---|
| `pc` | Settlers, OpenDUNE, Diablo, Syndicate Wars, AmiXcom, ZOD |
| `arcade` | Vastar, Xain'd Sleena, Wizard of Wor |
| `other` | Miner 2049er |
| `new` | Diablo, AmiXcom, ZOD |
| `apps`, `warpextreme`, `mac` | puste |

Sprawdzone na Amidze 2 (klawisze 1–8 przez AmiAgenta): Wszystkie (10), Arcade (3),
Programy (komunikat o pustej grupie), podświetlenie wybranego przycisku.

## Ekran 640×480 (19.11.2026)

Uwaga użytkownika: okno musi się mieścić w 640×480 (Workbench Amigi 2 jest teraz w tej
rozdzielczości).

Zmiany:
- **mały tryb** przy ekranie poniżej 1024×700: kafelki 144×90, obrazek skalowany przez
  datatype (`PDTM_SCALE` przed `DTM_PROCLAYOUT`). Na dużych ekranach bez zmian (224×140);
- **okno** szerokie na najwyżej 3 kafelki, ale nie szersze niż ekran − 16; na małym ekranie
  prawie cała wysokość;
- **przyciski filtrów** bez równej szerokości (`LAYOUT_EvenSize` nie mieścił się w 640);
- **strona gry** ma wysokość na 7 linii czcionki ekranu (8 na dużym);
- **na kafelku** krótki napis „Nowa wersja 0.48”, pełny „(masz 0.47)” na stronie gry;
- **strzałki:** układ galerii przeliczany przed ruchem (`update_layout()`). Wcześniej
  nieaktualna liczba kolumn przewijała galerię w złe miejsce.

Na 640×480 mieści się jeden rząd kafelków (3 gry), resztę widać po przewinięciu.
Sprawdzone na Amidze 2: okno mieści się w ekranie, strona gry i historia zmian czytelne,
wybór strzałkami przewija galerię do wybranej gry.

Uwaga użytkownika: pod kafelkami zostawało dużo pustego miejsca. Teraz galeria ma wysokość
dokładnie na całe rzędy (na małym ekranie 1 rząd, na dużym tyle, ile mieści się w 55% okna,
najwyżej 3) i nie rośnie; resztę wysokości dostaje historia zmian. Sprawdzone na 640×480
(Amiga 2).

## Ikona programu (19.11.2026)

`python tools/make_hub_icon.py amiga/icon/WarpHub.info --preview <png>`. Styl ikony
szuflady WARP (`AmigaGAMES/WARP-drawer.info`):
- **góra:** czerwono-biały znak W na niebieskim panelu, wzięty piksel w piksel z ikony
  szuflady;
- **dół:** gładki niebieski korpus z cieniowaniem krawędzi szuflady, napis „HUB”
  (biały z cieniem) i czerwona strzałka pobierania.

Budowa:
- 46×46, przezroczyste tło;
- ColorIcon z dwoma obrazami: zwykły oraz zaznaczony, ciemniejszy z żółtą obwódką jak
  szuflada;
- klasyczny obraz w 4 kolorach Workbencha;
- stos 65536, bez Tool Types.

`tools/icon_to_png.py` zamienia ColorIcon na PNG (podgląd na PC).

Sprawdzone na Amidze 2: ikona w szufladzie obok szuflad WARP, start z ikony otwiera okno.

### Ikona – wersja 2 (decyzja użytkownika 19.11.2026)

Użytkownik chce ikonę w układzie logo „…hub”: na czarnym tle napis WARP z logo WARP, obok
pomarańczowy zaokrąglony prostokąt z czarnym „HUB”.

`python tools/make_hub_icon.py amiga/icon/WarpHub.info` (domyślnie `--style logo`,
`--height 34`):
- napis WARP wycięty z `amiga/icon/src/warp-logo-002.png` (logo ze strony amigawarp.eu,
  wiersze 964–1312, przezroczystość z jasności liter);
- „HUB” czcionką Arial Black na pomarańczowym `#FFA31A`;
- rysowane 8× większe i zmniejszone;
- przezroczystość tylko pełna albo żadna, najwyżej 64 kolory;
- wymiary 107×36 (z ramką na obwódkę zaznaczenia).

Pierwsza wersja (szuflada WARP z „HUB” i strzałką) zostaje jako `--style drawer`.

Sprawdzone na Amidze 2: ikona w szufladzie `RAM:WarpHub-test` na Workbenchu 640×480.
Okno szuflady trzeba było otworzyć na nowo (ARexx `WINDOW ... CLOSE/OPEN`), bo Workbench
trzymał starą ikonę.

### Ikona – wersja 3 (decyzja użytkownika 19.11.2026)

WARP u góry, HUB na dole, ikona kwadratowa w rozmiarze ikon pakietu WarpApps
(`SYS:WarpApps`: 46×46 – 48×48, np. WarpDashboard 48×48 na czarnym zaokrąglonym kwadracie).

`python tools/make_hub_icon.py amiga/icon/WarpHub.info` (domyślnie `--style square`):
- czarny zaokrąglony kwadrat 46×46 z szarą krawędzią;
- napis WARP z logo na całą szerokość wnętrza;
- pod nim pomarańczowy prostokąt z czarnym „HUB”;
- całość 48×48 z ramką na żółtą obwódkę zaznaczenia.

Poprzednie układy zostają jako opcje: `--style logo` (obok siebie) i `--style drawer`.

Sprawdzone na Amidze 2: na Workbenchu obok otwartej szuflady WarpApps ikona ma ten sam
rozmiar.

Poprawka: „HUB” mniejsze (czcionka 24% zamiast 30% wysokości), pomarańczowy prostokąt tylko wokół napisu, wyśrodkowany.

## Układ pod galerią (19.11.2026)

Uwaga użytkownika: historia zmian ma być tak szeroka jak opis gry, a przyciski po prawej
jeden pod drugim.

Teraz:
- **lewa kolumna:** strona gry, a pod nią historia zmian, ta sama szerokość;
- **prawa kolumna, od góry:** Zainstaluj / Aktualizuj / Sprawdź pliki, Przerwij, Odśwież,
  język;
- **na dole:** pasek stanu na całą szerokość.

Historia zmian: linie akapitu (w plikach łamane na ~70 znakach) są sklejane przed zawijaniem
do szerokości listy (`reflow()`). Osobno zostają punkty `- `, wersje (`0.139 (...)`),
podkreślenia `===` / `---` i puste linie. Wcześniej zostawały pojedyncze słowa w osobnych
liniach.

Sprawdzone na Amidze 2 (640×480).

## Wymagania i „Katalog gier” (19.11.2026)

Uwaga użytkownika: obok opisu gry ma być ramka z wymaganiami, przyciski pod nią, oraz
przycisk „Katalog gier” do wybrania szuflady zainstalowanych gier.

### Ramka „Wymagania”
- `games.json`, pole `req`: krótkie linie PL/EN/DE, przepisane z rozdziałów
  REQUIREMENTS / WHAT YOU NEED opisów gier. W katalogu linie `REQ <język> <tekst>`;
- linia z dwukropkiem (Dane:, ROM-y:) jest pomarańczowa;
- gra bez `req`, ale z pustymi szufladami na dane, pokazuje ogólne „Potrzebne pliki
  oryginalnej gry”;
- uwaga o danych zniknęła ze strony gry.

### Przycisk „Katalog gier”
- requester ASL wybiera szufladę, która trafia do `WarpHub.prefs` jako `GAMESDIR`;
- WARP HUB szuka w niej `<szuflada>/<Gra>/<program>` każdej gry z katalogu (program to plik
  szuflady gry, którego ikona ma flagę K);
- wersję bierze z `$VER` największego programu gry, który ma `$VER`: OpenDUNE, a nie
  MakeMusic (1.2); devilutionx, a nie Hellfire (bez `$VER`);
- znalezione gry zapisuje jako `INSTALLED`;
- requester instalacji zaczyna w tej szufladzie (nadal pyta zawsze).

### Prawa kolumna, od góry
Wymagania, Zainstaluj / Aktualizuj / Sprawdź pliki, Przerwij, Katalog gier, Odśwież, język.

### Testy na Amidze 2
- Opcja testowa z Shella `TESTGAMESDIR=<szuflada>` przeszukuje szufladę bez requestera.
- `RAM:WarpHub-test`: OpenDUNE 0.54 i Diablo 0.48 rozpoznane z `$VER`.
- Program OpenDUNE w tej szufladzie był uszkodzony po teście błędnej sumy. Naprawił go
  `WarpHubCLI INSTALL` z GitHuba: 1 plik, 472 KB, 1,6 s.
- `catalog.txt` (3 publiczne gry) i `catalog-test.txt` (10 gier) mają linie `REQ`.

### Sprawdzanie gier przy każdym starcie (19.11.2026, prośba użytkownika)
- Po wczytaniu katalogu (z pamięci, a przy pierwszym starcie po pobraniu) WARP HUB
  przeszukuje znów `GAMESDIR` i każdą szufladę z linii `INSTALLED`. W tym czasie tytuł okna
  pokazuje „Szukam zainstalowanych gier...”.
- Gra znaleziona: wersja z `$VER` jest zapisywana (gracz mógł zaktualizować grę ręcznie).
- Gry nie ma w swojej szufladzie: linia `INSTALLED` znika (gra usunięta albo przeniesiona).
- Szuflady w ogóle nie ma (dysk niezamontowany): nic nie jest zmieniane.
- `$VER` jest czytany kawałkami po 32 KB do pierwszego wystąpienia, a nie cały program naraz
  (Settlers ma 3,2 MB, Diablo kilka MB).
- Test na Amidze 2 (start przez `WBStart`, jak z ikony), w `WarpHub.prefs` celowo złe dane:
  - OpenDUNE 0.40 → 0.54;
  - Settlers 0.100 → 0.139;
  - Vastar (nie ma go w szufladzie): usunięty;
  - ZOD w nieistniejącym `RAM:NotThere`: zostawiony.
- Plik ustawień był zapisany ok. 2 s po poleceniu startu, razem z otwarciem okna. Mierzone
  na `RAM:`; na karcie SD albo dysku będzie wolniej, jeszcze nie mierzone.

### Osobna szuflada programów (19.11.2026, prośba użytkownika)
- Przycisk „Katalog programów” pod „Katalog gier” zapisuje `APPSDIR` w `WarpHub.prefs`.
- Pozycje z grupy Programy (znacznik `apps`) proponują instalację w tej szufladzie, a gry
  w `GAMESDIR`. Requester nadal pyta zawsze.
- Przy starcie i po wybraniu przeszukiwane są obie szuflady.
- Na Amidze 2 (640×480) okno z dodatkowym przyciskiem mieści się bez zmian układu.
- W katalogu nie ma jeszcze żadnej pozycji `apps`, więc instalacji programu nie sprawdzono.

### Dwa przyciski: Zainstaluj i Aktualizuj (19.11.2026, prośba użytkownika)
- Wcześniej był jeden przycisk ze zmieniającym się napisem (Zainstaluj / Aktualizuj /
  Sprawdź pliki). Teraz są dwa stałe:
  - „Zainstaluj” jest czynny, gdy gry nie ma;
  - „Aktualizuj” jest czynny, gdy gra jest i katalog ma nowszą wersję.
- Gdy gra jest aktualna, oba są wyłączone. „Sprawdź pliki” dla aktualnej gry zniknęło
  z okna; `WarpHubCLI CHECK` / `INSTALL` nadal to umie.
- Test na Amidze 2: w testowym katalogu Diablo 0.49 przy zainstalowanej 0.48 →
  „Aktualizuj” czynny, „Zainstaluj” wyłączony; Settlers i OpenDUNE aktualne → oba
  wyłączone. Katalog testowy przywrócony.

### Instrukcja uruchomienia (19.11.2026, prośba użytkownika)
- Pierwszy przycisk w prawej kolumnie, „Instrukcja uruchomienia” (EN „How to start”, DE
  „Startanleitung”), także klawisz Help. Otwiera osobne okno z przewijanym tekstem:
  - jest `<Gra>/doc/Install.txt` → ten plik (Settlers, OpenDUNE);
  - nie ma → pliki `ReadMe.txt` z pustych szuflad, każdy z nagłówkiem „Do szuflady
    `<Gra>/data`:” (Diablo, gry symulowane);
  - gra bez takich plików → „Nic nie trzeba dokładać…”.
- Okno: przycisk Zamknij, gadżet zamknięcia albo Esc; strzałki i kółko myszy przewijają.
  Główne okno w tym czasie czeka (zajęty wskaźnik), a kliknięte w nim rzeczy są pomijane.
- Po instalacji, gdy gra potrzebuje danych, okno otwiera się samo. Zastępuje requester
  z listą plików `ReadMe.txt`.
- Pliki są pobierane razem z historią zmian do `PROGDIR:cache/guide/<klucz>_<n>.txt`, ze
  sprawdzeniem SHA-256 (`hub_guide_files()` w `hub_catalog.c`, ta sama reguła w
  `make_catalog.py`). Gry symulowane: `catalog/notes/<klucz>_guide<n>.txt`.
- Linie „Dane: …” / „ROM-y: …” zniknęły z ramki Wymagania (`games.json`, oba katalogi).
  Mówi o tym instrukcja.
- Test na Amidze 2: 9 plików instrukcji pobranych przy starcie; okna Diablo (dwa ReadMe)
  i OpenDUNE (`Install.txt`) otwarte klawiszem Help, Esc zamyka. Pierwsza wersja łamała
  linie za wąsko (miara czcionką okna zamiast czcionką ekranu), poprawione.
- Do rozważenia: `Install.txt` jest w trzech językach naraz (EN, PL, DE) i zaczyna się od
  rozpakowania ZIP-a, czego przy WARP HUB nie trzeba. Można przewijać od razu do części
  w języku programu albo dodać w portach krótszy tekst tylko dla WARP HUB.

### Historia wydań tej samej wysokości co przyciski (19.11.2026, prośba użytkownika)
- Z prawej kolumny zniknął pusty odstęp pod wyborem języka. Okno otwiera się najniższe, na
  jakie pozwala układ (`WA_InnerHeight 50`; ReAction powiększa je do minimum).
- Historia wydań zaczyna się na wysokości „Instrukcji uruchomienia” i kończy na wysokości
  wyboru języka. Wysokość galerii nadal liczy `win_h`.
- Amiga 2 (640×480): okno o kilka linii niższe niż ekran, góra i dół obu kolumn równo.
- Przy okazji: w `WarpHub.prefs` użytkownik wybrał `GAMESDIR WorkSD:Games` i
  `APPSDIR WorkSD:`. Sprawdzanie przy starcie rozpoznało tam wszystkie 10 gier, z wersjami
  z `$VER`, m.in. Xain'd Sleena 0.9.17, AmiXcom 0.106, ZOD 0.12. Gra zainstalowana w dwóch
  miejscach ma w ustawieniach tylko jedno: to, które sprawdzono jako ostatnie.

### Język zapamiętany przy zamknięciu (19.11.2026, prośba użytkownika)
- Język był już zapisywany przy każdej zmianie w liście wyboru. Teraz `WarpHub.prefs` jest
  zapisywany jeszcze raz przy zamknięciu programu (Esc, gadżet zamknięcia, Ctrl-C), razem
  z bieżącym językiem.
- Test na Amidze 2: kopia w `RAM:WarpHub-lang`, ustawienia bez linii `LANGUAGE`, start
  `LANG=de`, zamknięcie przez Ctrl-C → w pliku `LANGUAGE de`. Zmiany w liście wyboru języka
  nie da się sprawdzić bez myszy.

## Bez paska stanu (19.11.2026)

Uwaga użytkownika: ramka z liczbą gier jest niepotrzebna, więc ją usunąłem. Stan pokazuje
tytuł okna:
- w czasie pracy postęp, np. „WARP HUB - Pobieranie Settlers/Settlers (47%)”;
- po zakończeniu wynik, np. „WARP HUB - The Settlers 0.139 zainstalowana w ...”;
- brak połączenia: komunikat o błędzie;
- w spoczynku samo „WARP HUB”.

Pułapka: po usunięciu paska zostało jego `CHILD_WeightedHeight, 0` i trafiło do dolnej części
okna. Wszystkie wiersze miały wtedy wagę 0, ReAction rozkładał wolne miejsce na przerwy nad
i pod galerią. `LAYOUT_DeferLayout` też usunięty, więc okno układa się od razu.

Sprawdzone na Amidze 2 (640×480): układ bez przerw, postęp w tytule przy instalacji
Settlers z okna.

## Repo publiczne (19.11.2026)

- Użytkownik upublicznił `cizar-szymon/Amiga_WarpHub`. Przed tym: `CLAUDE.md` (adresy sieci
  domowej) tylko na dysku, historia przepisana bez niego, opisy bez dawnego serwera.
- PC bez logowania: `catalog/catalog.txt` (37 289 B, końce linii LF) i obrazki z `raw` – 200.
- Amiga 2, `WarpHubCLI LIST` z domyślnym adresem: 3 gry (Settlers 0.139, OpenDUNE 0.54,
  Diablo 0.48), katalog w 980 ms, TLS 1.3 AES-128-GCM, czas z NTP (zegar Amigi 1978).

## Pliki gier, automat i edytor w przeglądarce (19.11.2026, prośba użytkownika)

- `catalog/games.json` zastąpiony plikami `catalog/games/<klucz>.txt`, po jednym na grę
  (format w `tools/game_files.py`; `ORDER` = miejsce w galerii, `LOCAL` i `IMAGE-SOURCE`
  tylko dla PC). `make_catalog.py` i `make_images.py` czytają katalog. Po przejściu
  `catalog.txt` i `catalog-test.txt` identyczne jak wcześniej, poza nagłówkiem (bez daty,
  żeby automat nie robił commitu codziennie). Testy: 13 (4 nowe dla plików gier).
- Amiga nadal czyta jeden `catalog.txt`. Odczyt katalogu z wielu plików odrzucony, bo
  `raw.githubusercontent.com` nie pokazuje listy katalogu (trzeba by API z limitem 60/h na IP),
  każdy plik to osobne pobranie, a listy plików z sumami i tak robi program.
- `.github/workflows/catalog.yml`: po zmianie w `catalog/games/`, `catalog/images/` albo
  narzędziach, codziennie o 4:17 UTC i ręcznie. Kroki: testy, `make_images.py --normalize`
  (każdy PNG do 224×140 / 256 kolorów, poprawne zostają), `make_catalog.py`
  z `GITHUB_TOKEN`, commit bota tylko przy zmianie. Akcje przypięte do SHA.
- `.github/workflows/pages.yml`: `editor/` na GitHub Pages.
- Edytor `editor/index.html` + `editor.js` (PL, bez bibliotek):
  - lista gier z API, formularz: klucz, miejsce, nazwa / opis / wymagania PL/EN/DE, grupy,
    repo i gałąź („Sprawdź repo”: publiczne? jest `releases/amiga/<Gra>-<v>.zip`?), obrazek
    z pliku (wypełnij / zmieść / piksele) na płótnie 224×140;
  - zapis: jeden commit przez Git Data API (plik gry + obrazek), usuwanie tak samo;
  - token fine-grained tylko do tego repo (Contents: Read and write), w `sessionStorage`
    albo, po zaznaczeniu, w `localStorage`; CSP pozwala łączyć się tylko z `api.github.com`.
- Test edytora (Edge bez okna, bez sieci): odczyt i zapis w JavaScripcie dają te same
  10 plików co Python. Formularz zmienia 4 pliki nieszkodliwie: pomija `NAME pl` równe
  angielskiej, grupy w stałej kolejności. Złe dane dają komunikaty. Zapis na GitHub
  sprawdzony dopiero po wdrożeniu (niżej).


### WARP HUB z katalogiem z GitHuba (19.11.2026)
- Amiga 2 (ekran 1280×1024), nowa kopia w `RAM:WarpHub-lang`, ustawienia bez `CATALOG`, start
  przez `WBStart`. W 25 s pobrane z GitHuba: `catalog.txt` (37 540 B, z taktowaniem
  w wymaganiach), 3 obrazki, 6 historii zmian i 4 pliki instrukcji. W galerii 3 publiczne gry.
- Sprawdzanie przy starcie rozpoznało w `WorkSD:Games` Settlers 0.139, OpenDUNE 0.54
  i Diablo 0.48 („Zainstalowana”, oba przyciski wyłączone).
- Na dużym ekranie galeria ma 3 rzędy, choć gry mieszczą się w jednym: pusty obszar pod
  kafelkami (do poprawy: wysokość galerii według liczby gier).

### Przyciski filtra: nowa kolejność, bez Nowości (19.11.2026, decyzja użytkownika)
- Wszystkie, Programy, AMIGA port (`amiga`), PC port, MAC port, WarpExtreme, Arcade, Inne;
  w programie (PL/EN/DE, klawisze 1–8) i w edytorze. Znacznik `new` usunięty z Diablo,
  AmiXcom i ZOD. Amiga 2 (1280×1024): przyciski w tej kolejności. 640×480 nie sprawdzone.

### Przyciski filtra według kart Warp (19.11.2026, decyzja użytkownika)
- Wszystkie, Programy, Warp 560/1260 (`warp1260`), Warp 1240 (`warp1240`), Warp 1260X
  (`warp1260x`), Warp 7060 (`warp7060`), PowerPC (`ppc`), Inne (`other`). Typy z platform
  (AMIGA/PC/MAC port), Arcade i WarpExtreme usunięte.
- Wstępnie według wymagań: wszystkie gry 560/1260 i 7060; 1240: Settlers, OpenDUNE, AmiXcom,
  ZOD, Miner 2049er, Wizard of Wor. 1260X i PowerPC puste (decyzja użytkownika w edytorze).

### Nowe gry z katalogu rozpoznawane po „Odśwież” (19.11.2026, zgłoszenie użytkownika)
- Błąd: szuflady gier były przeszukiwane raz, przy starcie, według katalogu z pamięci. Gra,
  która doszła do katalogu dopiero po odświeżeniu (Vastar), była „do pobrania”, choć leżała
  w `WorkSD:Games/Vastar` (`Version`: Vastar 0.1).
- Teraz po każdym odświeżeniu przeszukiwane są szuflady dla gier bez linii `INSTALLED`
  (`scan_games_dir(..., only_new)`; nic nie jest wtedy zapominane). Przy pierwszym starcie
  bez katalogu w pamięci pełne przeszukanie po pobraniu.
- Test Amiga 2, kopia `RAM:WarpHub-f`: w pamięci stary katalog (3 gry), start → pobrany
  nowy (5 gier) → w ustawieniach doszły `vastar 0.1` i `xainsleena 0.9.17`.
- Uwaga: `raw.githubusercontent.com` trzyma pliki do 5 minut (`Cache-Control: max-age=300`,
  parametr w adresie tego nie omija) – zmiana z edytora jest na Amidze najpóźniej po 5 min.
- Automat katalogu co godzinę (wcześniej raz dziennie): upublicznienie repo gry albo nowe
  wydanie nie zmienia plików WarpHub i nie uruchamiało go (Syndicate Wars brakowało do
  ręcznego uruchomienia). Nowa wersja WARP HUB w `SYS:WarpApps`.
- Syndicate Wars: w gicie 52 pliki wydania miały LF zamiast CRLF z ZIP-a, w tym 21
  `alltext-*.wad`, do których `alltext-*.idx` trzyma pozycje dla CRLF. Teksty gry
  zainstalowanej z gita (WARP HUB) byłyby poprzesuwane. Poprawka w repo gry (`14fa4215`,
  gałąź `amiga`): `.gitattributes` `releases/** -text`, pliki zapisane jak w ZIP-ie.
  Katalog: 108 z 108 plików Syndicate Wars zgodnych z `SyndWars-0.220.zip`.

### Zatwierdzona wersja dla gier z cudzych repo (19.11.2026, decyzja użytkownika)
- Pole `APPROVED <wersja> <commit>` w pliku gry: `make_catalog.py` bierze wtedy listę,
  ZIP i drzewo gita z tego commita i zapisuje w katalogu `BRANCH <commit>`. Amiga pobiera
  z `raw.githubusercontent.com/<repo>/<commit>/...`, więc nowsze wydanie autora nie trafia
  do graczy, dopóki ktoś go nie zatwierdzi. Gdy w commicie jest inna wersja niż zatwierdzona,
  gra jest pomijana z ostrzeżeniem. Bez pola: zawsze najnowsze (własne gry).
- Edytor: „Zatwierdź obecne wydanie” (najnowszy ZIP i commit gałęzi w tej chwili),
  „Zawsze najnowsze”; „Sprawdź repo” pokazuje „autor wydał X, zatwierdzona Y”.
- Testy: 17 (2 nowe dla `APPROVED` na fałszywym GitHubie, 1 dla złego commita). Edytor
  w Edge z prawdziwym API: Vastar zatwierdzony jako 0.1 / `e1082c5`. Katalog z tym polem:
  `BRANCH e1082c5…`. Amiga 2: `WarpHubCLI INSTALL vastar` z tego katalogu do
  `RAM:WarpHub-pin` – 11 plików, 189 KB w 3,5 s, `Version`: Vastar 0.1.
- Przy okazji: `WarpHubCLI` z katalogiem z pliku (`CATALOG=RAM:…`) nie pyta NTP, więc przy
  zegarze z 1978 instalacja kończy się błędem certyfikatu; z `USENTP` działa.

### ZOD z gałęzi release (19.11.2026, decyzja użytkownika: wariant A)
- Wydanie ZOD jest poza gitem na gałęziach kodu (dane silnika, jak u Cego) i w GitHub
  Releases (`v0.12`). Teraz także na osobnej gałęzi `release` repo
  `cizar-szymon/Amiga_Game_Zod`, bajt w bajt: skrypt w projekcie ZOD
  `tools/release/push_release_branch.sh` (`* -text`, bez zmian w drzewie roboczym).
  ZIP z dysku = ZIP z Releases; 105 z 105 plików szuflady zgodnych z ZIP-em.
- `catalog/games/zod.txt`: `REPO cizar-szymon/Amiga_Game_Zod` (w edytorze wpisało się
  z kropką na końcu), `BRANCH release`.
- Amiga 2: `WarpHubCLI INSTALL zod` do `RAM:WarpHub-pin` – 14,3 MB w 47,7 s (307 KB/s),
  `Version`: Zod 0.12; ReadMe pustych szuflad cuts/, music/, packs/.

### Zegar Amigi z przyszłości; nadpisanie z edytora (19.11.2026 wieczorem)
- Zegar Amigi 2 wskazywał nagle rok 2094 (`Date`: 08-Dec-94). WARP HUB pytał serwer czasu
  tylko przy zegarze wcześniejszym niż data zbudowania, więc wziął 2094 i OpenSSL odrzucił
  certyfikat („format error in certificate's notBefore field”). Oba okna pokazywały katalog
  z pamięci. Teraz zawsze najpierw serwer czasu; zegar Amigi tylko, gdy żaden nie
  odpowiada i data jest między datą zbudowania a +10 lat (`HUB_CLOCK_OK`). Program do
  Shella tak samo. Amiga 2: `WarpHubCLI LIST` przy zegarze 2094 – katalog pobrany.
- ZOD znikł z katalogu: zapis w edytorze z formularza otwartego przed moją zmianą usunął
  `BRANCH release`. Przywrócone. Edytor przed zapisem porównuje teraz SHA pliku na GitHubie
  z SHA z chwili otwarcia i przy różnicy nic nie zapisuje.

### Wydania gier w gicie bajt w bajt jak ZIP (19.11.2026)
- W repo Settlers (`amiga-port`), OpenDUNE, Diablo, Vastar i Xain'd Sleena dopisane
  `releases/** -text` w `.gitattributes`, pliki wydania zapisane jak w ZIP-ie: Diablo 60
  plików (`.tsv`, `.txt`, `.lua`, `.ini` z CRLF), OpenDUNE `COPYING` + brakujący w gicie
  `data/ReadMe.txt` (ignorowany przez `data/` w `.gitignore`, dodany `-f`), Settlers
  `micromod-licence.txt`, Vastar wersja PC (4 pliki, zgodne z `Vastar-0.1-pc.zip`).
  Settlers przez osobny katalog roboczy `amiga-port` (gałąź użytkownika `lan-observer`
  nietknięta).
- Katalog po przebudowie: wszystkie 7 gier, każdy plik z sumą równą plikowi w ZIP-ie
  (27 + 22 + 251 + 108 + 11 + 11 + 105). Generator nie musi już brać „wersji z gita”
  zamiast ZIP-a.

## WARP HUB 0.3: wydanie i aktualizacja samego siebie (19.11.2026)
- Decyzja użytkownika: własna szuflada `SYS:WarpApps/WarpHub/` (program, ikona,
  `WarpHub.prefs`, `cache/`, `doc/`), w `SYS:WarpApps` ikona szuflady WARP.
- `tools/make_release.py`: `releases/amiga/WarpHub-<v>.zip`, `WarpHub/` (program, ikona,
  `doc/` z opisami PL/EN/DE i historią wydań, ikony tekstów z OpenDUNE), `WarpHub.info`
  (`WARP-drawer.info`); sprawdza `$VER`. Źródła tekstów: `docs/release/amiga/`.
- Katalog: `catalog/games/warphub.txt` (klucz `warphub`, grupa Programy, `ORDER 1`), obrazek
  z ikony. Automat katalogu rusza też po zmianie w `releases/`. `.gitattributes`:
  `releases/** -text`.
- Program: `note_self()` – uruchomiony z szuflady `<dir>/WarpHub` zapisuje się jako
  zainstalowany `warphub` w `<dir>`; po aktualizacji samego siebie okno „zamknij i uruchom
  ponownie”. Stary program idzie do `old/` jak u gier.

## WARP HUB 0.4: program prosto w SYS:WarpApps (19.11.2026, decyzja użytkownika)
- Użytkownik chce sam program z ikoną w `SYS:WarpApps`, jak WarpDiag, bez szuflady.
- Katalog: linia `FLAT` (plik gry `FLAT`): pliki z `<Root>/` idą prosto do wybranej
  szuflady, reszta (ikona szuflady, `doc/`) ma znacznik `X` – pobierana tylko do okna
  (historia, instrukcja), nie instalowana. `SIZE` bez plików `X`.
- Amiga: `hub_local_path()`, plan i instalacja pomijają `X`; stary program przy FLAT jako
  `<program>.old`; pamięć podręczna `PROGDIR:WarpHub-cache`; `note_self()` zapisuje
  zainstalowany `warphub` w szufladzie programu. Nieznany znacznik pliku = `X` (0.3
  odrzucało cały katalog przy nieznanym znaczniku).
- Opisy i historia wydań 0.4 (PL/EN/DE), edytor zachowuje `FLAT`.

## WARP HUB 0.5: przycisk Uruchom (19.11.2026, pomysł użytkownika)
- Ostatni wiersz prawej kolumny: „Uruchom” i wybór języka obok siebie (`LAYOUT_EvenSize`).
  Czynny dla zainstalowanej gry (nie dla samego WARP HUB). Uruchamia największy program
  szuflady gry, którego ikona jest plikiem gracza, przez `OpenWorkbenchObjectA`
  (workbench.library 44) – jak dwuklik: Tool Types i stos z ikony. Klawisz Return też.
- Amiga 1: kopia testowa w `RAM:WarpHub-run`, Vastar wybrany strzałkami, Return →
  okno Vastar z ekranem tytułowym, tytuł WARP HUB „Starting Vastar...”. Esc zamknął grę.
- **Aktualizacja samego siebie sprawdzona (Amiga 1, użytkownik klikał):** WARP HUB 0.4 →
  „Update” → `SYS:WarpApps/WarpHub` 0.5 (`Version`), `WarpHub.old` = 0.4, ikona i
  `WarpHub.prefs` bez zmian, w ustawieniach `INSTALLED warphub 0.5 SystemSD:WarpApps`.

## Do zrobienia: prywatne źródło pełnych paczek (pomysł użytkownika 19.11.2026)
- Cel: na Amigach użytkownika WARP HUB instaluje także **pełne paczki** z danymi gier
  (`private/<Gra>-<v>-full.zip` z projektów gier), których nie wolno publikować.
- Kod jawny i ogólny: drugie, prywatne źródło katalogu włączane tylko liniami w
  `WarpHub.prefs` na Amigach użytkownika (np. `PRIVATE <adres https>/catalog.txt`,
  `PRIVATE-KEY <losowy klucz>`); bez nich program działa jak dziś. W kodzie i repo żadnego
  adresu ani klucza; żadnego ukrywania w kodzie („tajny klawisz” nic nie chroni).
- **Serwer: osobny Raspberry Pi 4** (nie Pi400 – serwer gier), na publicznym IP
  użytkownika z **przekierowanym portem** na routerze (ustawia użytkownik). HTTPS
  (certyfikat, np. Let's Encrypt, albo własne CA wbudowane do sprawdzania), pliki tylko z
  poprawnym kluczem, katalog w tym samym formacie co publiczny (rozpakowane pełne paczki,
  SHA-256). Generator katalogu z `private/` na PC, wysyłka na RP4.
- Ostrożnie: dane gier tylko dla Amig użytkownika; serwer niewidoczny bez klucza, limity
  prób, log. Wdrożenie na RP4 i router tylko za zgodą użytkownika (adres RP4 – zapytać).
- **Hasło w okienku (decyzja użytkownika 19.11.2026), sprawdzane przez serwer:**
  - WARP HUB pyta o hasło w okienku (raz po uruchomieniu, gdy jest `PRIVATE` w ustawieniach)
    i wysyła je przez HTTPS do serwera na RP4; program nie wie, jakie hasło jest dobre –
    w kodzie ani hasła, ani jego skrótu, ani adresu (adres tylko w `WarpHub.prefs`).
  - Serwer porównuje (skrót hasła u siebie), wydaje katalog i pliki; po kilku złych próbach
    blokada adresu IP na pewien czas, wpis w logu.
  - Hasło trzymane tylko w pamięci do zamknięcia programu; opcja „zapamiętaj na tej Amidze”
    (zapis w `WarpHub.prefs`) dla wygody na maszynach użytkownika.
  - Odrzucone: hasło sprawdzane przez sam program (jawny kod – do obejścia w kilka minut).

### Serwer na RP4 (23.11.2026)
- RP4 (Debian 13, Python 3.13), po kablu; WiFi wyłączone (`nmcli radio wifi off`). Adres
  tylko w pamięci agenta / `CLAUDE.md`, nie w repo.
- **`tools/push_private.sh user@host [--no-www | --full]`** (adres z linii poleceń albo `PRIVATE_HOST`):
  wysyła `private_server.py`, `cert.pem`, `key.pem`, `server.cfg` (z `WarpHub-private` na PC)
  i `www/` do `~/warphub-private` (nowe `www` obok starego, podmiana jednym `mv`), robi
  `run.sh` (restart serwera po 10 s, gdy padnie) i wpis `@reboot` w crontabie użytkownika –
  bez roota (port 6831 > 1024, `sudo` nie jest potrzebne). Na koniec restart i sprawdzenie.
- Certyfikat i hasło przeniesione z PC: odcisk `2FCB 9FDF 6356 5006…` taki sam, Amigi,
  które logowały się do serwera na PC, zmieniają tylko adres.
- Sprawdzone z PC: `www/` na RP4 = PC (209 plików, SHA-256 każdego), bez hasła i ze złym
  hasłem 401, zły login w `server.log`.
- Po nowym wydaniu gry: `python tools/make_private.py`, potem `sh tools/push_private.sh …`.
- **Od 25.11.2026 tylko zmienione pliki** (`tools/private_sync.py`, życzenie użytkownika: cała
  `www/` to 2,5 GB przy jednej zmienionej grze). Lista `www/` z serwera (rozmiar, czas – `tar`
  zachowuje czasy, `make_private.py` nie rusza niezmienionych plików), na serwerze `www.new` =
  `cp -al www` (dowiązania twarde), nowe i zmienione pliki strumieniem `tar` z `--unlink-first`
  (plik w starym `www/` zostaje jak był – trwające pobieranie czyta go do końca), usunięte pliki
  usuwane, podmiana jednym `mv` jak dotąd. `--full`: cała `www/` jak wcześniej; `private_sync.py
  … --dry`: tylko co by poszło. Sprawdzone 25.11.2026: po pełnej wysyłce 0 z 2597 plików do
  wysłania; plik testowy dodany → 1 plik, usunięty → zniknął z serwera; `push_private.sh` razem
  z restartem 7,7 s (wcześniej kilka minut).
- WARP HUB z kłódką = **0.6** (numer podniesiony 23.11.2026, wydany jako **0.7** 24.11.2026 w
  `releases/`); wgrany na Amigę 1 do `SYS:WarpApps/WarpHub`, poprzedni jako `WarpHub-0.5`.
- Test 24.11.2026 (Amiga 1, WARP HUB 0.6): logowanie kłódką przez **adres publiczny**
  przeszło (przekierowanie portu działa; w logu jako adres routera – złe hasła z sieci
  domowej przez adres publiczny liczą się wspólnie), „Private source: 4 full packages”.
- Pełny Vastar z RP4 (przez adres publiczny) zainstalowany na Amidze 1 w `Work:Games`:
  30 plików (program, doc, 19 ROM-ów) pobranych z Amigi bajt w bajt jak na serwerze,
  `Version` = Vastar 0.1, program `rwed`.
- **0.7:** „Odśwież” sprawdza od nowa wszystkie szuflady gier (także bez sieci) – gra
  usunięta przy otwartym WARP HUB nie jest już pokazywana jako zainstalowana (w 0.6 tylko
  po ponownym starcie programu; zgłoszenie użytkownika: usunięty Vastar dalej zielony).
- **Hasła dodatkowe (kody), 24.11.2026, decyzja użytkownika: tylko dla jego Amig.** Obok
  hasła głównego kody z nazwą: na wybrane gry (`--game`, można kilka) i / albo na czas
  (`--days` / `--hours`). Na PC:
  ```
  python tools/private_server.py code amiga2-vastar --game vastar
  python tools/private_server.py code dzien --days 1
  python tools/private_server.py codes            # lista
  python tools/private_server.py revoke NAZWA     # albo revoke --expired
  sh tools/push_private.sh <user@host> --codes    # tylko codes.json, bez restartu
  ```
  - Kod wypisywany tylko raz; w `codes.json` sam skrót (PBKDF2, wspólna sól kodów – jedno
    PBKDF2 na logowanie). Kod bez gry i bez czasu nie istnieje (to jest hasło główne).
  - Kod na gry: katalog tylko z tymi grami (WARP HUB pokazuje „1 full package”, reszta
    z publicznego katalogu), inne pliki i obrazki 403. Kod po terminie: 401 „code expired”,
    nie liczy się do blokady (to nie zgadywanie). Serwer czyta `codes.json` po zmianie.
  - Log: `login <ip> code <nazwa>`, `files <gra> <ip> code <nazwa>` (raz na grę na
    logowanie), `expired code <nazwa> <ip>`.
  - Testy: `tools/tests/test_private_server.py` (prawdziwy serwer na PC, 8 testów). Na RP4:
    kod na Vastara – katalog tylko `vastar`, plik Vastara 200, OpenDUNE 403; kod 1 h – 4 gry;
    po `revoke` + `--codes` 401 bez restartu.
- Do zrobienia: test z Amigi (logowanie kłódką, instalacja pełnej gry), przekierowanie
  portu na routerze (użytkownik) i test z zewnątrz, stały adres RP4 w DHCP routera.

## 0.8: Odinstaluj (24.11.2026)
- Przycisk **Zainstaluj** jest dla zainstalowanej gry (także w starej wersji) przyciskiem **Odinstaluj**, po osobnym pytaniu
  „Odinstaluj|Anuluj”. WARP HUB sam siebie nie odinstalowuje. `hub_uninstall()` w `hub_install.c` usuwa **tylko pliki z katalogu
  gry** (każda ścieżka sprawdzona `hub_path_ok`), potem szuflady, które opustoszały; zapisy, `bugNNN.*`, `old/` i obce pliki
  zostają (komunikat mówi, że szuflada gry została). Bez zalogowania na kłódce usuwa tylko pliki publiczne – dane z prywatnego
  źródła zostają w `data/`. `WarpHubCLI UNINSTALL <gra> TO=<szuflada>` do testów.
- Test (Amiga 2, `RAM:UTEST`): instalacja TD, dopisany `user/bug001.txt` i obcy plik, UNINSTALL: 16 plików skasowanych
  (tyle co w katalogu), `TiberianDawn.info`, `doc/`, `data/` zniknęły, `user/bug001.txt` i obcy plik zostały. Okno
  (nazwa przycisku, pytanie, kliknięcie) sprawdza użytkownik – AmiAgent nie ma myszy.
- Znane: przy „Aktualizuj” gry z dużymi danymi (490 MB) WARP HUB kilka minut liczy sumy SHA-256 i pokazuje tylko
  „Sprawdzanie plików…” (wygląda jak zawieszenie); postęp sprawdzania do dodania.

## 0.9: every process says what it does (24.11.2026)
- Rule of the user (24.11.2026, for all programs and games, also in `PORTING_PLAN.md`): every longer process is described on the bar of the window, so one can see that the program works.
  Found when "Aktualizuj" of a game with 490 MB of data showed only "Sprawdzanie plikow ..." for 7 minutes.
- `hub_plan_progress()` (hub_install.c): the check of the files calls back about every 256 KB of the file that is read and at the start of every file (file, number of count, bytes of all); `hub_plan()` is the same without a callback
  (WarpHubCLI). The Stop button / Ctrl-C (`hub_break`) ends it (plan.files = -1, the job says "Stopped.").
- The process of the network (`hub_worker.c`) gives it to the window in `chk_index`, `chk_count`, `file`, `done`, `total` (+ `checking`); the refresh does the same for the pictures and texts of the games (`loading_games`). `worker_news()`
  in `warphub.c` writes "Checking files: N of M, FILE (xx%)" / "Loading pictures and texts: N of M (game)" and moves the progress bar. A stop by the user is "Stopped." without a requester (`T_STOPPED`).
- Not needed: the removal of a game (a few files, instant), the scan of the drawers (it has its own text).
- Tested by the user on Amiga 2 (`RAM:WarpHub09`): looks good.

## 0.10: clean up old versions and bug reports (25.11.2026)
- Request of the user: "Odswiez" also checks the chosen, installed game for old versions and for bug reports and offers to delete them, in a window of its own (not in the main window).
- `hub_clean_list()` / `hub_clean_delete()` (hub_install.c): the items are the entries of `<Game>/old/` and the bug reports of `<Game>/user/` (drawers `bugNNN` and loose files `bugNNN.*` of the older releases of the
  C&C ports; the name must be "bug" + at least three digits, so `bugemail.txt` and the saved games are never touched). Programs in a shared drawer (`flat`, WARP HUB itself) have none.
  Deleting lists the drawer again after every entry (deleting while listing confuses ExNext). `WarpHubCLI CLEAN <game> TO=<drawer>` lists, `CLEANALL` also deletes (tested on Amiga 2 in RAM:).
- Window (`show_cleanup()` in `warphub.c`, a window of its own like the guide): the list (heading with the number of files and the size, then every item with its size), the buttons "Delete old versions",
  "Delete bug reports", "Close"; every deletion asks first (the bug reports cannot be restored) and the list and the buttons are updated. It opens only after "Odswiez" pressed by the user (`clean_after_refresh`), not at the start.
- `ask()` uses the ReAction `requester.class` (47.9 on Amiga 2) so that every question opens in the middle of the WARP HUB window; `EasyRequest` opened at the top left corner of the screen. Fallback to `EasyRequest` when the class is missing;
  a `%` in the body text is doubled (the body is a format string there).
- Tested by the user on Amiga 2 (`RAM:WarpHub09`): works.

## 0.11: faster start - remembered versions and sums, ETag (25.11.2026, request of the user)
What the start did (0.10): cached catalog -> every game program read up to `$VER` (7.8 MB on Amiga 2:
Diablo 3.4 MB, Red Alert 2.5 MB without `$VER`) -> refresh (whole public catalog 77 KB, whole private
catalog 300 KB, every picture / history / guide of the cache read and SHA-256 checked) -> every
program read for `$VER` once more. The catalog grows 7-8 KB per game (a line per file).
- `$VER` remembered with the size and the date of the program (`WarpHub-cache/versions.txt`,
  `HubStamps` in `hub_util.c`): read again only after a change.
- Cache files: size + date + SHA-256 in `WarpHub-cache/sums.txt`; checked by SHA-256 only when
  the size or the date changed (or the catalog has another SHA-256).
- The drawers are looked at again after a refresh only when the catalog changed (FNV-1a of the
  text, `cur_sum` / `scanned_sum`) or the user pressed Refresh (also without the network).
- ETag: `If-None-Match` for the public catalog (GitHub answers 304) and the private one
  (`private_server.py` sends an ETag = SHA-256 of the catalog as sent, filtered for a code);
  ETags in `WarpHub-cache/etags.txt`, the private catalog in `WarpHub-cache/private.txt` (read only
  after a login answered 304). `hub_https`: no body for 304 / 204 / 1xx (a 304 without
  Content-Length waited for the server to close the connection).
- `TIMES` (Shell / Tool Type): the times to `RAM:WarpHub-times.txt`.
- Measured on Amiga 2 (A4000, Warp 7060), `RAM:WarpHub-test`, 10 + 4 private games:

  | Step | 1st start (as 0.10) | next starts |
  |---|---|---|
  | drawers at the start | 860 ms, 11 programs read | 20 ms, 0 read |
  | public catalog | 4680 ms (76270 B) | 1980-2280 ms (304) |
  | private catalog (old server, no ETag) | 6480 ms (300556 B) | 2820-6560 ms (300556 B) |
  | pictures and texts of the cache | 600 ms | 340-360 ms |
  | drawers after the refresh | 960 ms | 40 ms |
  | ready after the start | 17.4 s | 8.3-11.6 s |

  Left: the TLS connection to GitHub (~2 s with 304), NTP 0.5-1.7 s, the pictures (datatypes,
  ~1 s at the start and ~1 s after every refresh: `take_catalog` loads all again). The new
  `private_server.py` is on the RP4 (25.11.2026, `push_private.sh <user@host> --no-www`); from the
  PC: catalog 200 with an ETag (300556 B), the same request with If-None-Match 304 (0 B).
  Amiga 2 with the new server (3 starts): 1st private 4960 ms (300556 B, ETag remembered), then
  1380 / 740 ms (304); whole refresh 8.0 -> 3.8 / 3.1 s, **ready 11.4 -> 6.6 / 5.8 s after the
  start** (0.10: ~17 s). Left: public catalog 2.1 s (TLS to GitHub, 304), pictures 2 x 1 s, NTP.
- Pictures: `take_catalog` keeps the tile (datatype object) of a game with the same key and
  picture SHA-256 (`Tile.sha`), only new / changed pictures are loaded. After a refresh
  980 -> 80-100 ms; **ready 5.5 s after the start** (Amiga 2, 2 starts). The first load at the
  start (~0.9 s, 10 pictures) stays.
- Released as **0.11** (25.11.2026), `SYS:WarpApps/WarpHub` on Amiga 2 = the release build
  (checked byte for byte). The window with the pictures not checked by a screenshot (`shot` of
  AmiAgent did not finish on Amiga 2 that day); the window title showed the private source.
  Checked by the user on Amiga 2 (25.11.2026): the pictures look right. Tests: 24 PC tests (new: ETag / 304 of the
  private server, also for a code). Installed on Amiga 2 as `SYS:WarpApps/WarpHub` 0.11 (0.10 kept
  as `WarpHub-0.10`).
- Later, with many games: a small index catalog (name, version, picture, SHA-256 of the file list
  of each game) and the file list of a game only for Install / Update.

## 0.12: what a failed TLS handshake says (25.11.2026)
A player with WARP HUB 0.5 got only "TLS handshake failed" on Refresh (no OpenSSL reason) -
nothing to go on. Now `handshake_err()` in `hub_https.c` gives the host, the reason (OpenSSL
error string, or for SSL_ERROR_SYSCALL: connection closed / reset / timeout / network error),
`SSL_get_error`, `Errno()` and `OpenSSL_version()`. `WarpHubCLI` takes `https://host:port/`.
Tested on Amiga 1 (A1200, Warp 1260, WarpSSL, AmiSSL with OpenSSL 3.5.4), WarpHubCLI against
the RP4:
- port 22 (SSH): `error:0A00010B:SSL routines::wrong version number [SSL 1, errno 0, OpenSSL 3.5.4 30 Sep 2025]`
- a server that closes at once: `error:0A000126:SSL routines::unexpected eof while reading [SSL 1, errno 0, ...]`
- a server that accepts and stays silent, closing after 200 s: `connection reset by the server
  or the network [SSL 5, errno 54, ...]` after **203 s** - the 30 s socket timeout
  (`SO_RCVTIMEO`) does **not** work during the handshake on this Amiga: a silent server holds
  the refresh until it closes (Stop / Ctrl-C still breaks it). Open: handshake with a
  non-blocking socket and WaitSelect with a time limit.
- normal catalog: 10 games, 1200 ms, TLSv1.3.
The reason of the player's failure is not known yet (asked: AmiSSL / WarpSSL / stack versions,
the whole message of WarpHubCLI LIST).
- Released as **0.12**; installed on Amiga 1 as `SYS:WarpApps/WarpHub` (= release build, byte
  for byte), 0.10 kept as `WarpHub-0.10`.

## 0.13: time from HTTP when NTP does not answer (25.11.2026)
A player with WARP HUB 0.11: "The clock of the Amiga is wrong and no time server answers" - no
NTP (UDP 123 blocked somewhere) and a clock older than the program. Now `hub_net_time()`
(`hub_time.c`, used by the window and WarpHubCLI): the NTP servers, then the `Date` header of
`HEAD / HTTP/1.1` to raw.githubusercontent.com, www.google.com, www.cloudflare.com (port 80,
5 s per piece, `WaitSelect`); only for the certificate check, the clock is not changed.
Tested on Amiga 1: `WarpHubCLI TIME` - NTP and the three web servers give the same second
(13:56:53 UTC, PC 13:56:55); `LIST NTP=no-such-host.invalid` loads the catalog (time from
HTTP); the window 0.13 in RAM: (TIMES) ready after 6.5 s, private source logged in. Not tested:
an Amiga with a wrong clock and UDP 123 blocked (the player's case). No 64-bit mul/div.
- **Time limits (0.13, after a player waited "kilkanaście minut" on "loading pictures and
  texts"):** the RP4 log showed his connections open but nothing coming back (server segments
  retransmitted, never acknowledged) - and WARP HUB waited without end (SO_RCVTIMEO does not
  work under AmiSSL/WarpSSL). Now the socket is non-blocking (`FIONBIO`) and every wait -
  connect, TLS handshake, request, every read - is `WaitSelect` with 20 s and Ctrl-C
  (`wait_sock` / `ssl_wait` in `hub_https.c`). A request that got no answer (nothing to the sink
  yet) is tried once more on a new connection; an install retries a file once
  (`hub_conn_net_error`); a refresh counts the file as missing and goes on. Tested on Amiga 1
  (WarpHubCLI against test servers on the RP4, test certificate as CAFILE):
  silent before TLS -> 24 s "no answer within 20 s (timeout)"; TLS without an answer -> 43 s
  (with the retry) "no answer within 20 s"; body stopping after 1000 B -> 23 s "no data within
  20 s"; Stop (Ctrl-C) -> 1 s "stopped (Ctrl-C)" (Roadshow gives EINTR, not the signal);
  GitHub normal 1.2 s. The window: refresh with the private source 2.9 s, install of Vastar to
  RAM: (11 files) OK.

## WarpNetTest 0.1: network test for players (25.11.2026)
`amiga/nettest.c` -> `build/amiga/WarpNetTest` (36 KB; from the icon a CON window, Return ends;
every line also to `RAM:WarpNetTest.txt`). DNS, TCP connect (443, 80), NTP and the HTTP time,
GitHub: TLS handshake + WarpHub.info, 5 small requests on one connection, catalog, the
Settlers 0.140 ZIP with KB/s; the private source of `WarpHub.prefs` (PROGDIR: or SYS:WarpApps):
DNS, TCP, handshake + catalog (with a remembered password) or a 401. No address in the code.
Amiga 1 (A1200, Warp 1260, home network): GitHub handshake + small file 0.9-1.4 s, small
request 36-40 ms, catalog 286-744 KB/s, ZIP 1.1-1.3 MB/s; private catalog 590 KB/s, again on
the connection 1.1-1.3 MB/s; all in 3-4 s. Package for a player: `build/WarpNetTest.zip`
(not in git; icon = the WARP HUB icon).
- **WarpNetTest 0.2:** rows with a mark `[ OK ]` / `[SLOW]` / `[FAIL]` (PL `[WOLNO]` / `[BLAD]`),
  bold headers in the window (CSI 1m; the log file plain), numbered parts (network, time,
  GitHub, private server) and **RESULT** in plain words: DNS / port 443 / NTP blocked / wrong
  clock / TLS failing / speed of GitHub (fast >= 100 KB/s, slow >= 30) with an estimate of the
  first start of WARP HUB (4 files a game, ~38 KB a game, +220 ms a file as measured in WARP
  HUB) and of a 10 MB game, the private server. Polish or English after LANGUAGE of
  WarpHub.prefs. Amiga 1: "Wszystko w porzadku", first start ~10 s (measured 11.4 s); a wrong
  private port gives `[BLAD]` with the TLS error in the result.

## 0.14: resumed installs, 3 tries, 30 s (25.11.2026)
The player's line (WarpNetTest: DNS 7 s, TCP connect 4.3 s, TLS without data) got through with
0.13, but the full OpenDUNE (83 MB, private) stopped with a timeout - and a stopped install
deleted every `.upd`, so the next try started from zero. Now:
- `fetch_one` takes an `.upd` that is already whole and right (size + SHA-256, `local_file`);
  a stopped install keeps the `.upd` files (no `remove_partial` any more; the file being
  downloaded is deleted by `fetch_one`); Uninstall also deletes `<file>.upd`.
- A file is tried up to 3 times when `hub_conn_net_error`, 2 s apart (`Delay(100)`).
- `TIMEOUT_S` 30 (user's decision).
Tested on Amiga 1: Settlers 0.140 (GitHub) to RAM:, Stop after 9 files -> 9 `.upd` kept; the
second install finished in 14 s, 27 files, `Version` 0.140, no `.upd` left. (That the 9 were
not downloaded again is not visible from outside - code path only.)
- WarpNetTest 0.3: RESULT lists every problem (not only DNS), "very slow connecting" (> 1 s),
  "connection opens but no data comes", the hints (cable, duplex, Wi-Fi bridge, `ping -s 100 /
  1400`, MTU 1400), a wrong clock without network time. Tested with a silent server on the
  RP4: `[BLAD] Polaczenie sie otwiera, ale dane nie dochodza` + hints after 33 s.
- Also tried again (up to 3): a connection that fails before the request (no TCP connection
  or no TLS handshake in time) - `request()` sets `net_error` when `conn_open` fails, except a
  refused / not remembered certificate. Seen: the player's Diablo install never reached the
  RP4 (no `files diablo` in the log) - the handshake timed out. Not tested live (needs a
  server that serves the catalog and then goes silent).
- Released together as **0.13 + 0.14** (commit 2549fe1); Amiga 1 `SYS:WarpApps/WarpHub` = 0.14
  (byte for byte), 0.10 kept as `WarpHub-0.10`.

## WARP HUB in the private source (25.11.2026, user's request)
`catalog/games/warphub.txt`: `LOCAL ../AmigaSoft/WarpHub`; `make_release.py` also writes
`private/WarpHub-<v>-full.zip` (= the release ZIP; `private/` in `.gitignore`, older to
`private/old`); `make_private.py` applies FLAT (`make_catalog.apply_flat`, shared with the
public catalog) - without it the private entry would install a drawer `WarpHub/` instead of the
file in SYS:WarpApps. The private entry of 0.14: the same FILE lines (size, SHA-256, flags) as the
public one, FLAT, SOURCE private. On the RP4 (`push_private.sh`, 29 files); the main password
and the 7-day code see `warphub`. Amiga 1, a copy in RAM: logged in: TESTINSTALL=warphub ->
"WARP HUB 0.14 zainstalowana", `WarpHub` + `WarpHub.info` as files (no drawer), from the RP4
(`files warphub` in the log), byte for byte the release.
Note: a release must be built from the committed program - `make_release.py` packs
`build/amiga/WarpHub` as it is (after later changes in `hub_https.c` it would have made
another "0.14"; restored from git).

## WarpNetMonitor 0.1: speed charts over minutes (25.11.2026)
`amiga/netmon.c` -> `build/amiga/WarpNetMonitor` (44 KB; Intuition window 624x432, fits
640x480). Targets in turns of 10 s: GitHub (Settlers 0.140 ZIP, again and again), Cloudflare
(`speed.cloudflare.com/__down?bytes=25000000`), Hetzner (`fsn1-speed.hetzner.com/100MB.bin`),
the private source of WarpHub.prefs (`/catalog.txt`; without a password the 401 response time
only). Speed chart: a bar a second in the colour of the server (red = a second without data);
response chart: time to the first byte of every request, red X = error; table: avg / min / max
KB/s (not the first second of a slice: TLS), stalls (> 1 s without data), errors, response; at
the end a verdict per server (STABLE / UNSTABLE / SLOW / NO CONNECTION) and "all servers stall
= the line of the Amiga" / "only some". `DURATION=<s>` (Tool Type / Shell, default 180);
`RAM:WarpNetMonitor.txt` every second. `hub_https`: `hub_wait_hook` / `hub_wait_sigs` - a wait
wakes every second (and on the window signal) so the window draws and reads its gadgets during a
stall; NULL in WARP HUB (plain waits). Fixes found on Amiga 1: `hub_url_path` encoded the `?` of
the Cloudflare query (404) - the paths are used as they are; the first second of a slice and the
bit after the end were counted as min (GitHub "UNSTABLE"). Amiga 1, 180 s: all four STABLE,
GitHub 1177, Cloudflare 1241, Hetzner 1180, RP4 1064 KB/s, "Lacze stabilne".

### Seen on Amiga 2 (25.11.2026): a resumed Diablo install looked stuck
The user restarted the full Diablo (804 MB, private) after an earlier try had left whole `.upd`
files (diabdat.mpq 517 MB, hellfire / hf*.mpq). 0.14 checks each with SHA-256 before taking it
(SD card + SHA: minutes for 517 MB) and gave no progress meanwhile: the status stood at
"Pobieranie DiabloWarp/data/ReadMe.txt (1%)" for many minutes, then jumped (hfmonk 78%,
hfmusic 82%). WarpNetMonitor at the same time: all servers > 1 MB/s - not the network.
Fix (next release): the check of an earlier `.upd` reports progress (`resume_cb` through
`local_file`'s CheckCtx), so the bar moves while it reads. The label still says "Pobieranie".

## 0.15: window "Downloaded files" (25.11.2026, idea of the user)
A title bar button left of the padlock (same image class, `files_img`: a list with an arrow,
green while an install runs) and the key F1 open `show_files()`: a ReAction window as the guide
(listbrowser + Close), on top "<game>: pobrane X z N plikow (a MB z b MB)", every file of the
install "path (size) - czeka / sprawdzanie N% / N% / gotowe / blad". `HubFile.state` / `got`
(new fields, written by the network process in `hub_install.c`: WAIT at the start, CHECK while an
earlier `.upd` is checked - with progress, GET while downloading, DONE / FAIL); the window's loop
also waits on the worker signal: `worker_news()` as in the main loop, the list at most every
300 ms, scrolled to the current file. Tested on Amiga 2 (RAM:WF, public Diablo 18 MB): F1 during
the download -> "Diablo (DevilutionX): pobrane 17 z 251 plikow (1.0 MB z 17.4 MB)", rows done /
96% / waiting, Esc closed it, the install finished (devilutionx 0.51). The button itself was
not clicked (AmiAgent has no mouse) - it is drawn left of the padlock (screenshot).
- Window title (user's wish): "WARP HUB 0.15 - <what it does>", alone "WARP HUB 0.15" (the
  version right after the name; `set_status`, `WA_Title`).

## WARP NetMonitor 0.2: dashboard in the style of "Net Monitor" (25.11.2026, user's wish)
The same measurement (GitHub, Cloudflare, Hetzner, RP4 in turns of 10 s), new look: a dark
window 640x440 (own pens by ObtainBestPen, topaz 8): red header "WARP NetMonitor" with CPU / KS,
a menu on the left with the logo bars (1 Panel, 2 Serwery, 3 Wynik), five cards (download now,
average, response, jitter, stalls / errors), an area chart (dark fill + bright top line in the
colour of the server, red = a second without data) with the ranges 1 min / 3 min / all,
buttons Pause / Reset / Start (mouse and keys P R S, 1-3 the views, Esc end), the legend table
(peak / average / minimum / stalls / errors / response) and a status line. Jitter: |response -
previous response of the same server and kind| (kind = new connection with TLS or kept), else
it mixed 0.8 s handshakes with 40 ms requests. After the test the view Result; Start again.
Amiga 1 (60 s) and Amiga 2 (180 s): all four STABLE; Amiga 2 GitHub ~1.5 MB/s, Cloudflare
~1.85 MB/s, Hetzner ~1.1 MB/s, RP4 ~1.35 MB/s, jitter 11-14 ms; one run on Amiga 2 had two
GitHub seconds without data and gaps on the RP4 (stalls 2 / 1). Installed in
Work:Games/WarpNetMonitor on Amiga 2.

### WARP NetMonitor moved to the Warp repo (25.11.2026, user's decision)
NetMonitor leaves WarpHub: it is rebuilt in the style of WarpDashboard (its DashGfx /
DashWidgets drawing, helvetica, WARP logo) as `csWarpAmigaSoftware/WarpNetMonitor` (GPLv3, next
to WarpDashboard). Removed here: `amiga/netmon.c`, its Makefile target, its icon. The network
code it uses (`hub_https`, `hub_time`, `hub_util`, `hub_wait_hook`) stays in WarpHub; WarpNetTest
stays here.

## WarpNetTest 0.4: stack, ping, certificates, ports, TLS (25.11.2026)
New parts (the old ones kept; sections 1-7, RESULT):
- **Stack and router** (section 1): the release string of bsdsocket (`SBTC_RELEASESTRPTR`).
  warpSOCKET (the WiFi module of the Warp, stack mode): the state of the module through
  `cswarp.library` `netCtl(CSWNET_INFO)` (LVO -618, only for 30.65+, version-1 info block
  laid out by hand: link, address, gateway) - warpsocket.library has no `GetRouteInfo` /
  `QueryInterfaceTagList` (ENOSYS). Roadshow: `GetRouteInfo(AF_INET, RTF_GATEWAY)` (the
  route to 0.0.0.0), the interfaces with device / address / MTU (`ObtainInterfaceList`,
  `QueryInterfaceTags`; a `warpnet` device = the WiFi of the Warp in bridge mode). Option
  `ROUTER=<address>` (Tool Type / Shell) when the gateway is not known.
- **Ping** (section 2): own ICMP echo through `socket(AF_INET, SOCK_RAW, IPPROTO_ICMP)`
  (written here, not taken from `wping`, which is GPLv3): 20 requests every 100 ms, then at
  most 1 s for the last replies; 56 B and 1400 B (warpSOCKET takes at most 1468) to the
  router and to 1.1.1.1. The reply may start with the IP header (skipped by its length);
  id / sequence / data checked, ICMP unreachable / time exceeded counted. Times from the
  E-Clock (`timer.device` UNIT_ECLOCK, tenths of a ms, no 64-bit). Rows: loss %,
  min/avg/max, jitter (average change between consecutive replies). RESULT: Amiga-router
  loses >= 10% -> WiFi / cable / router (try another router, a phone hotspot, channel,
  cable); big lost and small not -> MTU (mtu=1400); router fine and the internet loses ->
  behind the router / the provider; router silent but 1.1.1.1 answers -> "the router does
  not answer pings" (not judged); no raw socket -> said in the result, not an error.
- **Certificates** (section 5): `badssl.com` must connect; `expired.`, `self-signed.`,
  `wrong.host.badssl.com` must be refused ("Certificate of ... refused" of hub_https);
  a bad one taken -> `[BLAD] AmiSSL nie sprawdza certyfikatow` + hint (date, AmiSSL,
  WarpSSL); another error -> "not checked". `www.howsmyssl.com/a/check`: TLS version and
  rating (a row; "Bad" -> SLOW).
- **Ports** (section 6): TCP connect to portquiz.net (listens on every port) 80, 443, 6831
  (and the port of PRIVATE when another), 5 s each: "port 6831 blocked in your network -
  the private source cannot work from here"; private server unreachable but its port open
  -> "the server does not answer".
- RESULT lines wrap at 70 characters (the CON window has 78 columns).
`hub_https` / WARP HUB unchanged. No 64-bit mul/div (`find64.sh`: 0). 62 KB.
Tested on **Amiga 1** (A1200, Warp 1260, **warpSOCKET 30.75**, WiFi of the Warp, stack
mode; WARP NetMonitor was running at the same time): from the Shell 18 s, router
4.3/10.5/20.0 ms 0%, 1400 B 0%, 1.1.1.1 0%, the three bad certificates refused, TLS 1.3
"Probably Okay", ports 80/443/6831 open, "Wszystko w porzadku"; `ROUTER=<an unused LAN address>`
(nobody there) -> router 100% lost, internet fine -> "Router nie odpowiada na ping ..."
(INFO); from the icon (WBStart, LANGUAGE en in PROGDIR:WarpHub.prefs) 16 s, Return closed
the window; Ctrl-C during the ping -> "Stopped (Ctrl-C)" in 3 s.
Not tested: Roadshow (GetRouteInfo, interface list, raw socket under Roadshow) - Amiga 2
was not reachable from the PC that evening; a line that really loses packets (the
verdicts for losses / MTU are code paths only); a stack without raw sockets.
Package `build/WarpNetTest.zip` (program 755, icon, ReadMe.txt, not in git).

## Private server: POST /upload for WARP NetMonitor (25.11.2026)
`private_server.py do_POST`: `/upload` only, with a valid password or code (any); the body is
read in 64 KB pieces and dropped, the answer is the number of bytes; at most `UPLOAD_MAX` 64 MB a
request (411 without Content-Length, 413 larger), at most `UPLOAD_PARALLEL` 3 uploads at the same
time (more: 503 "busy, try later" at once - the RP4 serves games first, user's wish); log "upload
<ip> [code]" once per login. Load: the Amiga sends ~1 MB/s, the RP4 decrypts and drops it.
Tests: 27 (upload with the main password and a code, 401 without, 404 on another path, 503 at the
limit). On the RP4 since 22:28 (`push_private.sh --no-www`); from the PC 4 MB in 0.56 s.

## WARP NetMonitor in the catalog (26.11.2026)
WARP NetMonitor (csWarpAmigaSoftware/WarpNetMonitor, GPLv3) is released in its own public repo
`cizar-szymon/Amiga_WarpNetMonitor` (releases/amiga + its source, user's decision). Catalog:
`catalog/games/warpnetmonitor.txt` (TAGS apps + Warp 040/060 groups, FLAT into SYS:WarpApps next
to WARP HUB, ORDER 2, LOCAL ../AmigaSoft/Amiga_WarpNetMonitor), picture
`catalog/images/warpnetmonitor.png` (the English panel). `make_catalog.py --simulate`: version
0.9, 17 files (program N, icon K, doc X). Fix: `--simulate` copies the blocks of public games
from catalog.txt as text, `apply_flat` only for built entries (it failed on them since the
refactor).

## 0.16: group buttons, favorites, the Warp card (26.11.2026, user's decisions)
**Buttons** (keys 1-7, the window is not larger; on 1280x1024 the row is narrower than the old
one, the labels are shorter in every language): Ulubione / Favorite / Favoriten, Zainstalowane /
Installed / Installiert, Dostepne / Available / Verfügbar (only not installed), Programy (`apps`),
Tryb ARM / ARM mode / ARM-Modus (`warp_arm`), PowerPC (`ppc`), Inne (`other`), the eighth empty
and disabled (for later). "Wszystkie" is gone. `filter_key[]` in `warphub.c`; the view is built
again at every `refresh_all()` (an install moves a game from Available to Installed), the
selection stays even when the game leaves the group (the page and Run stay; arrows go to the
first tile).
- **Start group:** the last one, `FILTER <name>` in `WarpHub.prefs` (written at the change and
  at the end). The first start without it: Installed when the player has a game / program of
  the catalog besides WARP HUB itself (WARP HUB is always "installed"), otherwise Available.
- **Favorites:** `WA_RMBTrap` (the window has no menus), `MENUDOWN` on a tile toggles it, key
  F (0x23) for the selected tile; `FAVORITES key,key` in `WarpHub.prefs`
  (`hub_prefs_toggle_favorite`, up to 1 KB). The star (11x11, yellow 0xffd820 with a dark edge)
  is drawn bottom right, beside the two text lines under the picture (coordinator: not on the
  picture); name and state end 18 px before it. Title: "Ulubione: dodano X." / "usunieto X.".
  Empty Favorites: "Kliknij kafelek prawym przyciskiem, aby dodac go do ulubionych."
- **Card:** `hub_card.c` - FindConfigDev 0x1400/101, then `getDiagnostic()` of
  `cswarp.library` (LVO -42, own minimal structure as `CsWarpMini.h`: `boardName` at 0,
  `warpBoardType` at 344, checked at compile time), only read. ARM: type 9 (7060) or 13
  (1260X); another known type: no ARM; type 0 (old library): by the name ("7060", "1260X"),
  otherwise unknown. **Dimmed** (every second pixel of the picture in the background colour,
  name grey, on the page in orange "Nie dziala na tej Amidze (<card>): potrzebny PowerPC /
  karta Warp z ARM"): a game without `warp` (or the old card groups) with `ppc` on any Warp
  card, with `warp_arm` on a Warp card without ARM. **Without a Warp card / library nothing
  is dimmed** (the Amiga may have PowerPC or be an emulator; PowerPC is not looked for).
  Shell option `TESTCARD=<name>|NONE` for tests; TIMES logs the card.
- **Catalog tags:** game files and the editor have only `warp`, `warp_arm`, `ppc`, `other`,
  `apps` (may overlap). All `warp1260/1240/1260x/7060` became `warp` (Syndicate
  Wars without 1240 and AmiXcom without 1260X lost that difference - the user's decision);
  no game has `warp_arm` yet. `game_files.parse` reads the old groups as `warp`;
  `make_catalog.py` writes for `warp` also the old four (`catalog_tags`), so the card buttons of
  0.15 and older still work (their parser only compares names; unknown tags do nothing).
  Tests: 30 OK.

Tested on **Amiga 1** (A1200, Warp 1260 Extreme, 1280x1024), `RAM:WarpHub-test` (copy of the
user's settings and cache; the private login lines removed for the dimming test):
- cswarp.library: `warp1260X`, type 13, ARM 1 (TIMES);
- first start without FILTER -> Installed (9 tiles); F on Settlers and C&C TD: stars bottom
  right, title "Ulubione: dodano ..."; key 1: the two favorites; key 3: OpenDUNE, Red Alert, ZOD;
  after Esc `FAVORITES settlers,tiberiandawn` and `FILTER available` in the prefs;
- a test catalog (OpenDUNE `TAGS ppc`, ZOD `TAGS warp_arm`): with `TESTCARD="Warp 1260"` both
  dimmed, the reason on the page; with the real card (ARM) only OpenDUNE; ARM mode tab: ZOD,
  PowerPC tab: OpenDUNE;
- Favorites emptied (F, right, F): the hint text.
Not tested: the right mouse button itself (AmiAgent has no mouse), 640x480 (Amiga 2, other
network), German / English labels on the screen.

**Amiga 2** (A4000, Warp 7060, Workbench 1920x1080, `RAM:WarpHub-test`, copy of the user's prefs
and cache, LANGUAGE en, test catalog with OpenDUNE `ppc` / ZOD `warp_arm`): card `warp7060`,
type 9, ARM 1. English buttons Favorite ... Other, the eighth disabled. The user marked WARP HUB
and WARP NetMonitor with the **right mouse button** (first real test of it): stars bottom right,
`FAVORITES warphub,warpnetmonitor`. Nothing dimmed, as it should be: ZOD runs with the ARM of the
7060, and OpenDUNE comes from the private source (logged in), whose entry still has the old card
tags. The refresh took 68 s (pictures and texts 63 s, NTP 8 s) - not looked into. 640x480 not
checked (the user's Workbench would have to change its mode).

## 0.17: the window "Clock" (26.11.2026, user's decision)
Until 0.16 WARP HUB never changed the clock (the internet time was only for the certificates).
Now the user wants it settable (a colleague's Amiga loses the date at every power cycle).
- **Button** in the title bar left of "Downloaded files" (a clock face, same image class),
  key **F2**. The main window is not larger.
- **Window** (ReAction, ~460x200, fits 640x480): "Zegar tej Amigi: <date time>" refreshed
  every second (timer.device TR_ADDREQUEST), group "Recznie": date DD.MM.YYYY, time
  HH:MM:SS (filled with the clock) + Ustaw; group "Z internetu": zone chooser UTC-12 ..
  UTC+14 (hourly; `CHOOSER_MaxLabels 27` - the default 12 left the chooser empty for UTC+1),
  checkbox "Czas letni automatycznie (UE)", Pobierz z internetu / Przerwij; two lines of
  result; Zamknij. Key N in the window = Pobierz (tests without a mouse), Esc closes.
- **Internet:** new worker job `HUB_JOB_TIME` (`hub_net_time`: NTP list, then HTTP Date; also
  without AmiSSL, only the TCP/IP stack). Przerwij works: `WaitSelect` in `hub_time.c` waits
  with the Ctrl-C mask (`wait_read`), the server loops stop on `hub_break`. The window sets the
  clock at once when the answer comes, adding the time since the answer.
- **Zone:** local = UTC + zone + 1 h in the EU summer time (last Sunday of March 01:00 UTC to
  last Sunday of October 01:00 UTC, `hub_eu_summer`; checked for 2026/2027/2030 against
  Python). Default: `TIMEZONE` of WarpHub.prefs, else the Locale prefs (`loc_GMTOffset`, minutes
  west), else UTC+1; saved as `TIMEZONE +60` / `DST AUTO|OFF` when the zone is used.
- **Setting** (`hub_clock.c`): timer.device TR_SETSYSTIME, then battclock.resource
  WriteBattClock when it is there. Messages: "Zegar z bateria tez jest ustawiony" / "Brak zegara
  z bateria: czas zostanie do wylaczenia Amigi" / when the clock was already wrong at the start
  of WARP HUB (before the build date, e.g. 1978): "Zegar z bateria nie pamietal czasu
  (bateria?): moze go znow zgubic". Only a click in this window (or the CLI command) sets it.
- **Shell:** `WarpHubCLI SETCLOCK NET [TZ=+1|+60] [DST=AUTO|OFF]`,
  `WarpHubCLI SETCLOCK "DD.MM.YYYY HH:MM:SS"` (hand: also without AmiSSL).

Tested on **Amiga 1** (A1200, Warp 1260X, battery clock; PC in the home network, Amiga 2 not
reachable): `SETCLOCK NET` -> "Clock set to 26.11.2026 15:40:28 (NTP pool.ntp.org, UTC+60 min).
The battery clock is set too.", `Date` the same as the PC; a wrong date (31.02.2026) refused;
by hand 3 s ahead, then in the window (F2, N) back from NTP: "Zegar ustawiony na 26.11.2026
15:41:43 (NTP pool.ntp.org, UTC+1)", `Date` within 1 s of the PC. PL/EN/DE windows (screenshots),
`TIMEZONE +60`, `DST AUTO` in the prefs. `Avail FLUSH` after 5 starts: no loss of Fast RAM.
**Not yet tested on Amiga 2** (no battery, 1978) - the main case; the button itself not clicked
(no mouse).

**Amiga 2** (A4000, Warp 7060, 26.11.2026 16:05, Workbench 1920x1080, LANGUAGE en): `Date` before
= Sunday 01-Jan-78 20:05. WARP HUB 0.17 from `RAM:WarpHub-test`, F2: "Clock of this Amiga:
01.01.1978 20:06:16", zone UTC+1 (shown since `CHOOSER_MaxLabels`), group titles now normal bold
text lines above the bevels (the bevel labels were tiny). The user clicked "Get from the
internet": "Clock set to 26.11.2026 16:07:02 (NTP pool.ntp.org, UTC+1). No battery clock: the
time lasts until the Amiga is switched off." - **this Amiga 4000 has no battclock.resource**
(so the "battery lost the time" message does not appear here). `WarpHubCLI SETCLOCK NET`: the
same, `Date` 1 s from the PC. Seen: the user pressed Set right after, the fields still held
16:07:02, so the clock went back ~10 s - fixed: fields as WARP HUB filled them go on with the
time since (`clk_fill_ms`); a typed time is taken as typed. That build is not yet on the Amiga
(the user's window was left open).

**Save / Set / Close (user's wish, 26.11.2026):** the small Set next to the time is gone; at the
bottom Save | Set | Close as in the Prefs editors. Set: the system clock from the fields
(timer.device only), the window stays, second line "Battery clock not changed - Save to set it."
(or "No battery clock..."). Save: the same + battery clock + `TIMEZONE`/`DST` in WarpHub.prefs,
then the window closes. Close: nothing. "Get from the internet" no longer sets the clock: it puts
the internet time (in the chosen zone) into the fields - "Time from the internet: ... (NTP ...,
UTC+1). Press Set or Save." The fields tick on every second while untouched (`clk_base` +
elapsed); a typed value is taken as typed; changing the zone / summer time recomputes the
internet time in the fields. `hub_clock_set(..., write_batt, ...)`; `WarpHubCLI SETCLOCK` still
sets both clocks. Amiga 2: F2, N -> "Time from the internet: 26.11.2026 16:12:17 (NTP
pool.ntp.org, UTC+1)", fields running 16:12:23; the user pressed Save (window closed, title
"Clock set to 26.11.2026 16:11:52 (NTP pool.ntp.org, UTC+1)", `Date` right). Seen once: the first
`start` of the test program from AmiAgent left no process and no window (the second, `Run`,
worked) - not reproduced.

### Manifest of the installed files (0.17, user's report 26.11.2026)
The user deleted `ZodLaunch` from ZOD (Amiga 2); the reinstall took as long as a full install.
Cause (code): `hub_plan` computed the SHA-256 of **every** file of the game before downloading
the one missing file; only that file was downloaded. SHA-256 through AmiSSL runs at ~1.7 MB/s on
the 060 (`WarpHubCLI SHA <file> TO=<KB>`: 26.8 MB in 15-16 s, buffer 32 or 256 KB the same - the
hash, not the card's SD, is the limit; reading the same file alone ~4.8 MB/s).
Fix: `WarpHub-cache/files-<key>.txt` (HubStamps: full name, size, date, SHA-256), written by every
check and after every install (`hub_plan_manifest`, `hub_manifest_installed`). On Install /
Update: a file with the remembered size and date is taken as remembered (no reading), a missing
one is downloaded, another size or date: read and compared, then remembered. The player's files
(K) are only looked for, never read. No manifest (games installed before 0.17) or Tool Type /
option `FULLCHECK`: every file is read as before, and the manifest is written. The status line is
the same "Checking files: X of N, <file> (%)", Stop works as before. TIMES logs
"install done: <key> check N ms (R files read, M from the manifest), download ...".

Amiga 2, a copy of the user's ZOD in `WorkSD:WH-test/ZOD` (186 files, 374.6 MB, ZodLaunch missing),
test program `TESTINSTALL=zod TESTTO=WorkSD:WH-test`, private source:

| Run | Check | Download |
|---|---|---|
| no manifest / FULLCHECK (as 0.16) | **243.4 s** (185 files read) | 1.2 s (2 files, 35.6 KB) |
| manifest, ZodLaunch deleted again | **0.38 s** (0 read, 185 from the manifest) | 1.1 s (1 file, 29 KB) |
| manifest, `SetDate` on E_INTRO.JV (26.8 MB) | 16.8 s (1 read, 185 trusted) | 0 files (same SHA) |

The copy `WorkSD:WH-test` (375 MB) stays on Amiga 2 until the user says.

**Repair without the list (user's decision 26.11.2026):** no `files-<key>.txt` and the installed
version = the version of the catalog (a repair): a file of the right size is trusted without
reading (`HUB_TRUST_SIZE`), a missing one is downloaded, another size is downloaded; the list is
written. Full SHA check stays for an update to a newer version without the list, for an unknown
version and with FULLCHECK. The version: INSTALLED, or - new - `GONE <key> <version> <drawer>` in
WarpHub.prefs: when the scan finds the program of an installed game missing (ZodLaunch deleted),
the game is shown as not installed as before, but its version is kept as GONE; an Install into the
same drawer takes it as the installed version (GONE is dropped when the game is found again).
New key **Del** = Stop in the main window (tests without a mouse).

Amiga 2, `WorkSD:WH-test/ZOD`, `TESTINSTALL=zod TESTTO=WorkSD:WH-test`:
- list and ZodLaunch deleted, INSTALLED zod 0.12 = catalog 0.12 -> scan: GONE zod 0.12 -> check
  **0.44 s** (0 files read, 185 trusted by size), download 1.08 s (ZodLaunch 29 KB); list written;
- the same with the version set to 0.11 (an update): full check - 85 files read in 42.9 s, then
  **Del (Stop)**: "Stopped." at once, nothing downloaded, the list keeps the 85 files read.

## 0.18: '&' in file names (26.11.2026, user's decision)
Syndicate Wars has `SyndWars/maps/map030.b&b`; `make_private.py` left it out ("bad path"), so full
installs from the RP4 missed that map. '&' is a legal AmigaDOS character.
- Allowed now: letters, digits, `_ - . + &`, single spaces inside a name; still no `..`, no `:`,
  no leading `/` (`hub_path_ok` in `hub_catalog.c`, `NAME` / `PATH_OK` in `make_catalog.py`, used by
  `make_private.py`; `check_release.py` and the editor do not check names).
- URLs: `hub_url_path` already percent-encodes everything but `A-Z a-z 0-9 - _ . ~ /`, so `&` goes
  as `%26` (also `+` as `%2B`) to raw.githubusercontent and to the private server, which
  `unquote`s the path (test `test_ampersand_in_a_name`). No path goes to a Shell command line
  (Run uses `OpenWorkbenchObject`).
- **Compatibility:** WARP HUB 0.17 and older refuse the WHOLE catalog when a `FILE` line has a path
  they do not accept ("Catalog: bad line N"). So `make_catalog.write_catalog` writes such a file as
  `FILE2 <size> <sha> <flag> <path>` (`file_word`): old versions skip the unknown line (they only
  miss that file), 0.18 reads `FILE2` as `FILE`. 0.18 also skips a FILE line with a path it does
  not take, instead of refusing the catalog. `check_raw.py` reads FILE2 too.
- Tests: 31 OK (a path with `&` taken and written as FILE2, `..` refused, the server gives
  `map030.b%26b`). `make_private.py`: syndwars 0.230 full 755 files with
  `FILE2 4 7368... N SyndWars/maps/map030.b&b`; pushed to the RP4 (restart).

Tests on **Amiga 1** (26.11.2026):
- WARP HUB **0.17** (the released program) with the new RP4 catalog (FILE2 line): refresh OK,
  "Prywatne zrodlo: pelnych paczek: 11" - the old parser skips FILE2;
- WARP HUB **0.18**, `TempSD:WH-test` (a copy of Syndicate Wars 0.230, `map030.b&b` deleted, no list,
  INSTALLED syndwars 0.230 TempSD:WH-test): check 2.3 s (722 files trusted by size), download
  0.94 s - 1 file, 4 B, `map030.b&b`, SHA-256 7368...0a4c as in the catalog (fetched as `%26`).

**Mistake and test rule (26.11.2026):** an earlier run used a copy of the user's
`WarpHub.prefs` (for the RP4 login) with `TESTINSTALL=syndwars TESTTO=TempSD:WH-test`; TESTTO was
then used only for a game not installed, so the install went to the user's `Work:Games/SyndWars`
and updated it 0.222 -> 0.230 (105 files; old program in `old/SyndWars-0.222`; the user kept
0.230). Fixed: **TESTTO always installs into the given drawer** (an INSTALLED entry of another
drawer is ignored for the test). **Rule:** never put a copy of the user's `WarpHub.prefs` into a
test drawer unless all `INSTALLED` / `GONE` lines (and GAMESDIR / APPSDIR) are removed or
redirected to the test drawer; keep only LANGUAGE and the PRIVATE lines.

## 0.19: a code that does not cover a game (28.11.2026, user's request)
A code for some games (`private_server.py code NAME --game KEY`) gets `catalog.txt` with only
those games, and 403 for the files and pictures of the others. A 403 also means "too many bad
passwords from this address", and WARP HUB showed that message for both.
- Server: the 403 now carries `X-WarpHub-Denied: code` (game outside the code) or
  `X-WarpHub-Denied: blocked` (the address blocked). Older WARP HUB only see the 403, as before.
- WARP HUB (`hub_https` reads the header, `hub_conn_denied`): `HUB_PRIV_NOT_IN_CODE`.
  - Install / update of a private game that meets it: "Twoj kod dostepu nie obejmuje gry <Nazwa>.
    Katalog zostanie odswiezony: gra zainstaluje sie wtedy z GitHuba (wersja publiczna), jesli
    taka jest - albo popros o kod obejmujacy te gre." (EN / DE too), then a refresh: the filtered
    private catalog no longer lists the game, so its public entry (if any) is shown and Install
    takes it from GitHub.
  - During a refresh (a picture or text): logged in all the same, "Prywatne zrodlo: twoj kod nie
    obejmuje czesci plikow - pokazane sa tylko gry z kodu."
- When it happens at all: the catalog of the window comes from the last refresh; the server
  filters it by the code of that login. So a 403 "code" only comes when the code changed or was
  revoked / narrowed since the last refresh (the window still lists the game as private). A game
  installed from the RP4 with a code for everything and refreshed with a code for one other game:
  its private entry is gone from the catalog; with a public entry WARP HUB shows that one and an
  update takes the public files only (the data of the full package stays on the disk); without a
  public entry the game is not listed (also not under Installed).
- Tests: `test_why_403` (code -> `code`, blocked address -> `blocked`, an allowed file 200).
  RP4 (28.11.2026): a test code for vastar only: catalog with `GAME vastar` only,
  `/images/vastar.png` 200, `/images/opendune.png` and an OpenDUNE file 403 `code`; revoked
  (401), `codes.json` the same as before (SHA-256) here and on the RP4.

### The data of the full package missing (0.19, user's request 28.11.2026)
A game of the private source installed in the same version as the catalog (e.g. the public release
without the data, then a login with a code for it): before, the tile was green "Zainstalowana" and only
the enabled Update button and "Pelna paczka (prywatne zrodlo)" on the page hinted at the data.
Now `check_need_data()` (`warphub.c`) marks such a game when its files are not all there:
- with the list `WarpHub-cache/files-<key>.txt`: every N file of the catalog entry (its full name in
  the install drawer) must be in the list - only the list is read, not the disk
  (`hub_stamps_has`, new in `hub_util`);
- without the list (installed before 0.17): the 3 largest N files of the entry (the data) are
  looked for with `Lock`.
Worked out only after a new catalog, a scan of the drawers, an install or an uninstall
(`need_data_dirty`), not at every redraw. The tile: "Dane: Aktualizuj" / "Data: press Update" /
"Daten: Update" in the accent colour; the page: an extra line "Pelna paczka: kliknij
Aktualizuj, zeby pobrac dane gry." (EN / DE). After the update the list has every file, so the hint
goes. A file deleted later by the player is not noticed while the list says it is there (the disk is
not read). Build OK, tests 39 OK.
Amiga 2 (28.11.2026, `RAM:WH19`, test settings: LANGUAGE, the PRIVATE lines, GAMESDIR of the test):
public Vastar 0.1 installed without a login (11 files, 193 KB); after the login the tile shows
"Data: press Update" (accent), the page "Full package: press Update to get the data of the game.";
Update (`TESTINSTALL`): check 40 ms (9 files from the list), download 19 files (83 KB), then the tile
"Installed 0.1" in green and no hint line. The message "your code does not cover the game" was not
tried on an Amiga (a test code needs the RP4, which was in the other network).

## 0.20: WHDLoad games (28.11.2026, user's request)
A WHDLoad game in a release has `<Root>/<Game>.info` as a PROJECT icon (Default Tool WHDLoad,
`SLAVE=` in its Tool Types) and no file `<Root>/<Game>`; its programs have no `$VER`.
- `make_catalog.flag_of`: `<Root>/X.info` without the file X and not the icon of a drawer (no path
  `<Root>/X/...`) is K, as a program icon - the Tool Types of the player stay at an update. In the
  catalogs of 28.11.2026 no existing entry changes (checked: no such icon in the public or private
  catalog). Test `test_flag_of_project_icon`.
- WARP HUB (`project_icon`, `game_project` in `warphub.c`): such an icon counts as the program of the
  game with priority - the scan of the drawers finds the game by it, "Run" opens it with
  `OpenWorkbenchObject` (the name without `.info`, as a double click).
- A game found without a `$VER` in any program keeps the version of its INSTALLED line (or GONE) for
  the same drawer instead of "0" ("0" only for a game WARP HUB did not install).
Build OK, tests 40 OK. Amiga 2: below.

### ( ) and ' in names (0.20, user's decision 28.11.2026)
Game data has names like `(8)arena.pud.gz`, `I'm a ... .aiff`, `Beyond Dark Portal (Alliance)`.
- Allowed now: letters, digits, `_ - . + & ( ) ' ,` (the comma: user's decision the same day), single spaces (`hub_path_ok`, `make_catalog.NAME`).
  Still not: `..`, `:`, `/` at the start, `"`, `#`, `?`, `*`. Nothing splits a path at a comma
  (commas only in TAGS, FAVORITES, the Date of HTTP).
- A path with `&`, `(`, `)`, `'` or `,` is written as `FILE2` (`make_catalog.NEW_CHARS`, `file_word`):
  0.17 and older skip the unknown line, 0.18 / 0.19 skip that one file (their `hub_path_ok`
  refuses it, the FILE2 line is skipped, not the catalog).
- URLs: `hub_url_path` sends them as `%28 %29 %27 %2C`; raw.githubusercontent gives the file (checked:
  a campaign list with `(Alliance)` 200, 1931 B as in the catalog); `private_server` unquotes
  (test). No name ever goes to a pattern (no MatchPattern / ParsePattern / Shell commands in
  WARP HUB; Lock / Open / CreateDir / DeleteFile / Rename take names literally); the list of the
  installed files and GONE keep the name as the last field of a line.
- Seen 28.11.2026: the catalog job on GitHub failed ("bad path") after a game with such names was
  added, so the public catalog was not built at all until this make_catalog is pushed.
Tests 40 OK (names with ( ) ' taken and written as FILE2; `"` `#?` `*` refused; the server gives
`%288%29I%27m.pud`).

**Amiga 2 (28/29.11.2026, WARP HUB 0.20, `WorkSD:WH20-test`, test settings without INSTALLED/GONE):**
- A game with `( ) ' ,` in names from the private source: 1378 files, 52.5 MB in 288 s; six of the
  odd names (`(6)canyon-way.smp/.sms`, `Act_III_-_Quel'Thalas.png`, `I'm a Medieval Man.aiff`,
  `gold,wood,oil,mana.png`, `ore,stone,coal.png`) fetched back and compared with the full package:
  all the same (size and SHA-256).
- A WHDLoad game (project icon, no `$VER`): installed, after a new start (scan of the drawers)
  "Installed 1.0" (not "0"); "Run" (Return) opened the icon through WHDLoad - the user saw the game
  running and left it with F10; while it ran AmiAgent did not answer (WHDLoad takes the machine).
  The icon replaced by another one (as a player's change), then an update with FULLCHECK: 6 files
  read, 0 downloaded, the changed icon kept; the version still 1.0.


## 0.21: a changed tile picture replaced while shown (28.11.2026, user's report)

The WARP NetMonitor tile stayed the old one on Amiga 1 after "Refresh" (new tile in the
catalog since 26.11). Cause: the window keeps the cache file of every shown tile open
(picture datatype object), so `hub_write_file` could not delete it: the new picture stayed
as `<name>.tmp`, without an error (the image only counted as missing). Every tile changed
after its first download stayed old for good.

Fix (`amiga/hub_util.c`): when the old file cannot be deleted, it is renamed to `<name>.old`
(FFS allows renaming an open file) and the new one takes its name; `.old` is deleted at a later
write of the same file. Only cache / settings files go through `hub_write_file`.

Test, Amiga 1 (A1200 + Warp 1260 Extreme), `RAM:WarpHub-test` with a copy of the user's cache
(old `warpnetmonitor.png`, 13073 B), public catalog, start from the Shell, 60 s:
0.20 - the old picture stays, the new one in `.tmp` (bug reproduced); the fix - the new picture
(12496 B, SHA-256 of the catalog) in place, the old one as `.old`.

## 0.22: "WARP HUB is offline" (29.11.2026, user's report)

The user had no WiFi: WARP HUB worked a long time (every connection waits up to 30 s,
TIMEOUT_S in hub_https.c) and then showed the catalog of the cache as if it were current.
The failure was only in the window title ("Catalog from the cache (no connection: ...)"),
and the next status text replaced it.

Now a Refresh without the catalog (not stopped by the user) sets `offline`: the window title
says "WARP HUB 0.22 is offline - ..." (PL "jest offline", DE "ist offline") until a Refresh
works, and a requester says it - the catalog of the last Refresh, no new games or versions
(T_NET_OLD), or no catalog at all yet (T_NET_NONE). Also at the start of the program.

Test, Amiga 1, `RAM:WarpHub-test` with a copy of the cache, `CATALOG https://offline.invalid/...`:
title "WARP HUB 0.22 jest offline - Katalog z pamieci (brak polaczenia: Host offline.invalid
not found.)", the requester in the middle of the window, the tiles of the cached catalog.

## 0.23: long names, ZOD.info twice, restart after an update, a message to the author (29.11.2026)

**Error 205 with long names (user's report: AmiWargus `Act_IV_-_Return_to_Azeroth.png`).** A file is
downloaded to `<name>.upd` and renamed at the end. The FFS of `WorkSD:` on Amiga 1 cuts a new name to
31 characters without an error, but a lookup with the long name does not find it: for every name of
27+ characters the `.upd` came whole and could not be renamed ("Cannot put ... in place (error 205)").
Shown on Amiga 1: `Echo >WorkSD:Act_IV_-_Return_to_Azeroth.png.upd` made
`Act_IV_-_Return_to_Azeroth.png.` (31). Games with such names: AmiWargus (dozens), Diablo, Syndicate
Wars, AmiXcom, the release texts and their icons of most games.
Fix (`hub_install.c`, `upd_name`): when `<name>.upd` is over 30 characters the file comes to the first
16 characters + `~` + 8 of its SHA-256 + `.upd` (29). Test, Amiga 1, WarpHubCLI, Syndicate Wars from
GitHub into `WorkSD:WarpHub-test`: 0.22 install code - failed (rc 20); 0.23 - all 108 files, the long
names in place (`004_Electric_Piano_1_Rhodes.pat`, 31), no `.upd` left.

**Error 205 with `Zod.info` (user and a friend, from RP4).** The full ZIP of ZOD has `ZOD/` and
`ZOD.info` at the top: `make_private.py` did not take `ZOD` as the root and added the drawer icon
`Zod.info` again - two catalog entries of one file for AmigaDOS (case-blind). Fix: `.info` at the top
is not a root; an extra file the same as a ZIP file up to case is left out. Private catalog: ZOD 189 ->
188 files, one `ZOD.info` (K).

**Restart after updating itself (user's request).** After its own update: "WARP HUB X is installed.
Start the new version now?" - "Restart now | Later". Restart: prefs saved, the new program started as
from its icon (`OpenWorkbenchObject` of PROGDIR:WarpHub), this one ends (`quit_now`). When the new one
does not start this one stays and says so. Works from 0.23 on (the old program asks).

**Write to the author (user's request).** An envelope button left of the clock in the title bar, F10
and Help (Help showed the start instructions before; they stay on their button): a window with the
e-mail (kept for the session), a message of up to 1000 letters (texteditor.gadget; a string gadget
without it), Send / Exit. `hub_report.c` sends it to the game server as the games send bug reports
(REPORT 1 WarpHub-<v> HUB, FIELD email / text / machine, DONE -> REPORTED <n>), with the processor,
Kickstart, Warp card and screen size; no files, nothing of the prefs. Not sent: the window stays.
The game server knows "WarpHub-" since 29.11.2026 (Amiga_GameSerwer, subpage /warphub).
`WarpHubCLI REPORT "<text>" [EMAIL=] [SERVER=]` for tests. Test, Amiga 1: no answer / unknown host -
the right message; to the game server - "Sent: report 29", shown on /warphub. The window itself
(mouse) and the restart are checked by the user.

## 0.24: the small windows with older ReAction classes, WarpHubCLI number (1.12.2026)

- Found with WarpReport (the common bug report program of the Mega Drive ports, made from the
  "Write to the author" window): WinUAE with OS 3.2 has `string.gadget` 41.16, the windows opened
  it with version 44 and did not open at all - without a word. The same in WARP HUB: the windows
  Clock, login and Write to the author. Now `string.gadget`, `checkbox.gadget` and `label.image`
  from version 40 (`SMALL_CLASS_VER`; the API used is older), and a missing class is said in a
  requester (`T_NO_CLASS`, PL/EN/DE). The main window classes stay at 44.
- `WarpHubCLI` had its own number 0.1, so `REPORT` went to the server as "WarpHub-0.1". Now the same
  number as WARP HUB; `tools/make_release.py` refuses when the two differ.
- Test, Amiga 2 (string.gadget 47.25), `RAM:WarpHub-test`: F10 opens "Write to the author",
  Ctrl-C closes it and the program; `WarpHubCLI REPORT` -> report 38 on /warphub; `Avail FLUSH`
  before / after the same (Chip to the byte). The old classes themselves only in WinUAE through
  WarpReport (same code path).

## 0.25: the check in one frame in the middle of the window (2.12.2026)

- The user: at the start WARP HUB "stands" and someone may think it hung - the refresh was only in
  the window title. Now one frame over the gallery for the whole refresh (at the start and after
  Refresh): the steps one under the other - games on the disk (first at the start, last after
  Refresh), connection to the internet, catalog of games (GitHub), private source (only when
  logged in), pictures and texts, into the window - each with its result (OK / no change / new /
  error / stopped), the running one marked `>` and bold, a count and a bar for the pictures, how to
  stop at the bottom. At the end the summary (up to date / the installed games with a newer
  version) and the frame goes after 1 s (`timer.device` in the main loop; a click closes it at
  once). A refresh that did not finish: the step "error"/"stopped", the reason at the bottom, 2 s.
- The network process says its step (`HubWork.stage` 0-3: network, public catalog, private,
  pictures) and the results (`pub_same`, `priv_same`, `missing`).
- Busy pointer while the window takes the new catalog (`take_catalog`, ~0.6 s, the window does not
  answer then).
- Flicker, found by the user and fixed in two steps: (1) the frame was drawn with the font of the
  gallery hook (11) and of `win->RPort` (8) - another height, so it "moved" and the whole gallery
  was drawn again at every step (tiles flickered); now `win->RPort` gets the font of the gallery for
  the frame. TIMES logs `gallery drawn N times, the frame alone M times`: a whole start 2 / 48.
  (2) the frame itself blinked (RectFill then text on the window): now drawn in a bitmap (friend of
  the window, `AllocBitMap`) and put on the window with one `BltBitMapRastPort`.
- Times on Amiga 2 (TIMES, catalog 304): the window ready after 4.9-5.6 s, as 0.24.
- Tested on Amiga 2, `RAM:WarpHub-test`: start (screenshots of the frame running and finished,
  colours right on 16 bit), Refresh by the user (no flicker). Not tested: `Avail FLUSH` before /
  after (the PC was switched to the home network before it), the failed refresh (no network)
  with the frame, Amiga 1, WinUAE.

## 0.26: the clean-up window also right after an install / update (3.12.2026, user's decision)

- After a successful install or update of a game (not WARP HUB itself, not a local game, not in the test mode
  `test_dir`), the same window as after "Refresh" (`show_cleanup()`): old versions (`<Game>/old/`, where an update
  puts the replaced program) and bug reports (`user/bugNNN`), with "Delete old versions" / "Delete bug reports".
  It opens after the "Install guide" window (when that one is shown) and only when there is something to show.
- Built (`tools/build_amiga.sh`). Not tested yet on an Amiga (needs a mouse: the window and its buttons).

## 0.26: one WARP HUB in the system (3.12.2026, user's decision)

- The user had four WARP HUB windows open on Amiga 2 at once (all writing the same `WarpHub.prefs`).
- `single_take()` (near `main` in `warphub.c`): under `Forbid` look for the public port `"WARP HUB single"`; none
  → this copy adds it; found → `Signal` to its task and end at once (rc 5, from the Shell "WARP HUB is already running
  - its window comes to the front"). The first copy waits on the port's signal: its window to the front
  (`ScreenToFront`, `WindowToFront`, `ActivateWindow`), opened again when iconified. The port is removed at the end
  (`single_release()`, also when the classes do not open) and before the restart after a self-update
  (`restart_self`), taken again when that restart fails.
- Off with the Tool Type / Shell switch `MULTI` and in the test starts (`TESTINSTALL`, `TESTTO`, `TESTGAMESDIR`,
  `TESTCARD`), so a test copy can still run beside the user's.
- Tested on Amiga 2 (A4000 + Warp 7060), `SYS:WarpApps/WarpHub` 0.26 (0.25 kept as `WarpHub-0.25`, SHA-256 of the
  copy on the Amiga the same as the build): 1st start from the Shell → window; 2nd from the Shell → rc 5, message,
  still one window; 2nd as from an icon (`WBStart`) → still one window; Ctrl-C → 0 windows, start again → window
  (port released). Not tested: the window coming forward from the iconified state, the restart after a self-update.

## 0.26: the "how to start" window only in the language of the program (3.12.2026, user's report)

- The user: the window after an update shows the text in Polish and English at once, never in German. The texts are
  the game's own (`doc/Install.txt`, `ReadMe.txt` of the empty data drawers), mostly both languages in one file.
- `hub_guide_files(g, lang, ...)` (`hub_catalog.c`): `doc/Install_<pl|en|de>.txt` of the language first (AmiXcom
  has them), then `doc/Install.txt`, then `doc/Install_en.txt`, then the `ReadMe.txt` files. The refresh caches the
  files of all three languages, each file once (`guide_all` in `hub_worker.c`); the cache name is the index of the
  file in the catalog (`guide/<key>_<n>.txt`, at most 28 characters), so a changed language needs no download.
- `keep_language()` (`warphub.c`): a text with marker lines `PL` / `EN` / `DE` (alone on a line, or `PL: text`
  as in Vastar) keeps the title before the first marker and the section of the language; no section in it →
  English, else the first one. A text without markers stays whole.
- Checked on the PC (the two functions compiled with gcc) on the real files: SoR2 `doc/Install.txt` PL → only the
  Polish part, DE → the English part; Vastar `rom/ReadMe.txt` (`EN:` / `PL:`) PL → only Polish; AmiWargus EN.
  Data-drawer ReadMe.txt files without markers (SoR2, Contra, Ranger X, RoboCop `rom/`, `sounds/` …) stay in two
  languages – the games have to add the markers (and a DE part). `make_catalog.py guide_files` (simulated catalog)
  follows the English choice. `tools/tests`: 40 OK; the Amiga build without new warnings.
- Not tested on an Amiga yet (Amiga 1 did not answer, 3.12.2026 16:35).

## 0.26: the result box after a refresh goes at once on a click (4.12.2026, user's report)

- The user: after Refresh the result box stood for several seconds and a click did nothing. The
  click was handled (`WMHI_MOUSEBUTTONS`, box gone), but right after the result the refresh started
  the clean-up of the selected game (`offer_cleanup`: its drawers looked at, then its window) - the
  main loop answered neither the click nor the 1 s timer until that ended.
- Now the clean-up waits for the box (`cleanup_after_box`); `busy_close()` takes the box away (a
  click, Esc, a gadget, or the 1 s timer) and then runs the held clean-up. A click on the box only
  closes it (no tile selected under it); Esc closes the box, not WARP HUB. No hint text in the box
  (the user: it is intuitive).
- Built without new warnings. Not tested on an Amiga (needs a mouse click).

## 0.27: the group My Games - the player's own games and programs (4.12.2026, user's decision)

- The eighth group button (empty and disabled until now) is **My Games** (PL `Wlasne`, DE `Eigene`, key 8,
  `FILTER mine`). It shows only the player's own entries, and no other group shows them.
- The list: `PROGDIR:WarpHub-mygames.txt` (a player's file, not in the catalog, so an update of WARP HUB
  leaves it), lines `GAME <name>` / `KIND game|software` / `RUN <file>` / `TILE <picture>` (optional), in the
  Amiga's own characters; module `amiga/hub_mygames.c` (load, save, remove), at most 64 entries.
- The entries are appended to the shown catalog as `HubGame` with `mine = index + 1` (keys `~myN`,
  `mine_attach()` in `take_catalog()`, `cat_base` = the catalog's own games), so the gallery, the selection,
  the scroller and the keys work unchanged. Without any catalog (first start offline) an empty one carries them.
  Not scanned as installed games, no star, no requirements, no history.
- In the group the right column reads **Add** / **Edit** in place of Install / Update; Run starts the file
  through `OpenWorkbenchObjectA` (Tool Types and stack of its icon; a chosen `.info` = its project, WHDLoad);
  How to start is off. Add / Edit are off while the network process works (it may use the catalog array).
- The window Add / Edit (ReAction, string + label + chooser): name, kind Game / Program, the file to start and
  the tile, each with an ASL button; OK / Remove from the list (Yes/No; files stay) / Cancel. An empty name
  takes the file name.
- The tile: the chosen picture, else `WarpHub.png` in the drawer of the program, else the default tile of the
  kind `PROGDIR:WarpHub-mygame.png` / `WarpHub-mysoft.png` (the user's AI pictures `private/Gra_kafelek.jpeg`, `Program_kafelek.jpeg`, fitted to 224x140 / 256 colours in `amiga/icon/`; `make_release.py` puts them next to the program), else
  an empty tile with the name. Any size through datatypes; `tile_from_file()` scales with `PDTM_SCALE` when the
  picture is not the tile size (the catalog pictures go the same way).
- Tested on Amiga 1 (A1200 + Warp 1260, 1280x1024), `RAM:WarpHub-test/WarpHub MULTI` beside the user's 0.26:
  two entries, a 320x200 PNG scaled to 224x140, the other without a tile; group 3 (Available) without them;
  closed with Esc. Not tested: the Add / Edit window and Run (need the mouse) - for the user.

## 0.30: the self-update with a default tile shown (8.12.2026, user's report)

- **"Cannot put WarpHub/WarpHub-mygame.png in place (error 203)"** (user's photo, update 0.28 -> 0.29 in
  `SYS:WarpApps`): the running WARP HUB keeps the default tiles of My Games open (datatype objects of the
  tiles), the default game tile changed in 0.29; `put_in_place` (`hub_install.c`) could not delete the open
  file and the rename of `.upd` gave 203. The program and the rest went in; the new tile stayed as
  `WarpHub-mygame.png.upd`.
- **Fix:** when the old file cannot be deleted it is renamed to `<name>.old` (an open file can be renamed)
  and the new one goes in. At the start (`finish_left_tiles()` in `warphub.c`, before the tiles are opened)
  WARP HUB deletes `WarpHub-mygame.png.old` / `-mysoft.png.old` and puts a left `.upd` in place when it is a
  whole PNG (signature + `IEND` at the end) - so an Amiga stuck after 0.29 fixes itself after 0.30 and a
  restart (0.29 still hits 203 while installing 0.30, the new program then fixes it).
- **Tests, Amiga 1** (`RAM:WarpHub-test/WHTest` 0.30 `MULTI TIMES`, an own game with the default tile, the 0.27 game tile): (1) `WarpHubCLI INSTALL warphub TO RAM:WarpHub-test` while the GUI showed the tile - "Done", the old tile as `WarpHub-mygame.png.old` (19 067 B), the new one in place (20 868 B); (2) the old tile + the new one as `.upd` + `.old`, start: "the tile left by the update put in place", `.upd` and `.old` gone, the tile the same as in the release (cmp). Test drawer removed.

## 0.29: the PC program from the Amiga, Game Loader for Linux (5.12.2026, user's decision)

- **The button "Program for the PC..."** in the window Add / Edit (decisions: the Amiga gives the file to
  the PC; only with a key (RP4); macOS later):
  - not logged in with the padlock: a message; the network process busy (refresh / install): a message;
  - asks Windows | Linux | Cancel; the network process (`HUB_JOB_PCPROG`, `job_pcprog` in `hub_worker.c`)
    reads `/pc/gameloader/version.txt` (Windows) or `version-linux.txt`, and downloads its FILE piece by
    piece into `WarpHub-cache/pc/` (`.tmp`, SHA-256 checked, renamed); kept while the SHA-256 is the same;
  - the window shows the progress, then "On the PC in the browser: http://<address>:6833/<code>";
    files in the cache from an earlier window are served at once (`pc_known`).
  - The window closed during the download: the job is stopped and waited for; signals of other jobs of
    the network process seen by this window are given back to the main window.
- **The receiver speaks HTTP on the same port** (`hub_recv.c`, a first line `GET `):
  `/<code>/` a page (PL/EN/DE) with the links, `/<code>/<file>` the file in 64 KB blocks
  (`Content-Disposition: attachment`), progress in the window; a wrong code of 4 digits counts as a
  wrong code (3 -> off), other paths (favicon.ico) a plain 404. The first line must come within 5 s
  (spare connections of browsers send nothing), then 60 s; backlog 4.
- **Game Loader 1.2** (`tools/game_loader.pyw`): Linux - fonts League Spartan Black, Liberation Sans Bold,
  DejaVu Sans Bold packed in (Windows fonts may not be given away), settings in `~/.config/WarpHub`
  (mode 600, no DPAPI there), `version-linux.txt`, the update unpacks the tar.gz; Ctrl+V needs
  `xclip` / `wl-paste`.
  - `tools/build_game_loader.py [--windows] [--linux]`: Linux in Docker `python:3.12-bullseye`
    (glibc 2.31: Ubuntu 20.04 / Debian 11 and newer), the same PyInstaller / Pillow as on the PC,
    `--hidden-import PIL._tkinter_finder` (without it the window fails at the first image),
    `WarpHubGameLoader-linux.tar.gz` (31 MB, the program with mode 755). A running exe is renamed
    to `.old` before the build.
  - `make_private.PC_BUILDS`: each build with its version file; Windows keeps `version.txt` (what 1.1
    asks for), so Windows never downloads the Linux file.
- **Tests:** 53 OK; the Linux build started in a clean `ubuntu:20.04` with Xvfb (window shown, fonts).
  Game Loader 1.2 on RP4 (SHA-256 the same on the PC and on RP4, the catalog of games unchanged).
  **Amiga 1** (`RAM:WarpHub-test/WarpHub` 0.29, logged in): the user pressed "Program for the PC..." -
  Windows, the exe came into `WarpHub-cache/pc/` (19 861 097 B), the browser of the PC downloaded it
  from the Amiga: SHA-256 `ab12daf5...` the same as on RP4.
  Not tested: Linux through the Amiga, a wrong code in the address, the window closed during the download.
- **OK in Add / Edit did not answer for a while** (user's report): `mine_changed` set `need_data_dirty`,
  so `check_need_data` read the file lists (`files-<key>.txt`) of every installed full game - own games
  never need data (they come after `cat_base`), so it stays now. Loading the own tiles shows
  "Saving My Games: tile N of M (name)" in the title, with the busy pointer. Amiga 1: answers at once
  (the user).
- **Tiles cut at the sides** (user's report): AI pictures are 16:9, the tile 1.6:1, Game Loader always cut
  the middle. Game Loader 1.3: "Whole picture (no cutting)", on by default (`whole()`): within 3% of
  1.6:1 stretched, else fitted on a blurred darker copy; zoom or dragging switch to the cut as before.
  The default game tile was squeezed / cut: made again by `tools/make_default_tile.py` from
  `private/Gra_kafelek.jpeg` - the window frame whole (title bar ends and side borders unscaled), the
  inside in its own proportions, the gap above / below its reflected edge (the user: no bars, as the
  program tile). The program tile (1.61:1) is the whole picture.

## 0.28: tiles and games from the PC - WARP HUB Game Loader (5.12.2026, user's decision)

- **The PC program** `tools/game_loader.pyw` (WARP HUB Game Loader, Python + Pillow, Tk window):
  - makes the tile (AI picture pasted, a collage of proposals found by `find_panels`, the title
    written by the program, size large / medium / small);
  - sends it to the Amiga, or a whole game drawer with its icon and the tile.
  - Protocol in `tools/warphub_send.py`.
- **The receiver** `amiga/hub_recv.c`:
  - a process of its own with its own bsdsocket base;
  - runs only while the window Add / Edit of My Games is open; the window shows the address of the
    Amiga (UDP "connect" to an outside address + `getsockname`) and a new 4-digit code every time;
  - port 6833: UDP `WARPHUB? 1` -> `WARPHUB 1 <version> <hostname>` (finding);
  - TCP `HELLO 1 <code>`, `TILE`, `GAME <kind> <files> <bytes> <overwrite> <drawer>`, `ICON`, `FILE`
    (paths relative, no `:` / `..`), `END` -> the program (the largest file with a tool icon, else a
    project icon), `QUIT`;
  - 3 wrong codes switch it off until the window opens again;
  - a drawer that is there is refused (`ERR exists`) unless the PC asked the user to overwrite;
  - without an icon of the drawer the default drawer icon is written.
  - The window fills Name, Kind, Program and Tile by itself.
- **RP4:** `private_server.py` serves `/pc/...` to every valid key (the main password and every code
  not expired, also one for some games only - the same key and time limit as WARP HUB).
  `make_private.py` (`pc_program`) puts the PC program and `version.txt` (VERSION, FILE name size
  sha256, NOTE from `tools/game_loader_notes.txt`) into `www/pc/gameloader/`.
  - The PC program checks it at the start in the background.
  - It pins the certificate (asks at the first connection, like WARP HUB).
  - It keeps the key encrypted by Windows DPAPI in `%APPDATA%\WarpHub\game_loader.ini`.
  - It replaces its files only when every SHA-256 matches (the old ones as `*.old`).
- **Tests on the PC:** `tools/tests/test_warphub_send.py` (protocol against a stand-in receiver) and
  `test_game_loader_update.py` (update from a local `private_server.py`: certificate, valid / wrong /
  expired key, code for one game, wrong checksum, the encrypted key); 52 tests OK.
- **Tested on Amiga 1** (A1200 + Warp 1260, `RAM:WarpHub-test/WarpHub MULTI`, games drawer
  `RAM:MyGamesTest`):
  - the window opened by the user (code 1702);
  - the PC found the Amiga by broadcast in 2 s;
  - tile to `PROGDIR:WarpHub-tiles/`;
  - a game of 21 MB (program with icon, 20 MB data, tile) in 8.3 s = 2.55 MB/s, the files read back
    with AmiAgent and the same SHA-256, the program found, the default drawer icon written;
  - a wrong code and the same drawer again refused;
  - the user pressed OK and the tile is in My Games;
  - after the window closed, UDP and TCP 6833 do not answer.
  - Not tested: the windows of the PC program clicked by the user, the update from the real RP4.

## 0.31: open padlock, drawers chosen at the first start (13.12.2026, user's decision)

Not released yet (number raised, built, tested; no commit).

- **Padlock:** logged in = the padlock **open** (the right leg of the shackle ends above the body)
  and green as before; logged out = closed. A player (Arczi) saw no green padlock: green is drawn
  only at the end of the whole refresh (`private_result` after the pictures), his screenshot was in
  the middle of it. Colours on his screen were fine. The "(logged in)" title text was dropped by
  the user: only the shape.
- **No `Work:` assumed:** a player without a `Work:` volume got "Please insert volume Work" (the
  ASL drawer requester started at `Work:` when no drawer was set).
  - The main process has `pr_WindowPtr = -1` while the window is open (restored at the end): a
    drawer on a missing volume just counts as missing, no system requester.
  - The ASL requesters start in the drawer of the prefs only when it is there, else in `SYS:`.
  - **First start** (`first_drawers`): when the games drawer is not set or not there, WARP HUB asks
    for it ("Drawer of your installed games") and then for the programs drawer, saves them in
    `WarpHub.prefs`. Cancel leaves them as they were (asked again at the next start; an install
    asks for its drawer as before). Not in the test starts (`TESTINSTALL`, `TESTTO`, ...).
- **Tested on Amiga 1** (A1200 + Warp 1260, `RAM:WarpHub-test/WarpHub MULTI`, beside the user's 0.30):
  - without prefs: the games drawer requester at once, starting in `SYS:`; Esc -> the programs
    drawer requester; Esc -> the catalog loads as usual;
  - prefs of the user with `GAMESDIR Brak9:Games` (a volume that does not exist): no "insert volume"
    requester, the games drawer requester came; after Esc login to RP4 ("full packages: 28");
  - the padlock of 0.31 open and green, of 0.30 closed and green (screenshot, zoomed);
  - the test drawer deleted afterwards (it had a copy of the prefs with the password).
  - Not tested: choosing a drawer with the mouse (AmiAgent has none), the start from the icon.

## 0.32: the tag cpu060 - games that need a 68060 (19.12.2026, user's decision)

- **Why:** the Mega Drive ports (and others) need a 68060, but `TAGS warp` means "runs on every Warp", and
  `make_catalog.py` wrote the old card groups (`warp1260,warp1240,warp1260x,warp7060`) next to `warp`, so
  Gunstar Heroes was listed under Warp 1240 (68040).
- **Tag `cpu060`** in the game file (`TAGS warp,cpu060`; editor: box "68060", also in the RP4 editor).
  `not_here()`: a `cpu060` game is dimmed when the processor is not a 68060 (`AttnFlags`, with or without a
  Warp card), the page says "Nie dziala na tej Amidze (68040): potrzebny procesor 68060." (EN / DE too).
  Test option `TESTCPU=68040` (like `TESTCARD`); the `TIMES` log gives `cpu 68060`.
- **The old card groups are gone** (user's decision): `catalog_tags` removed, `catalog.txt` gets the tags of
  the game file as they are; `norm_tags` leaves `warp1260/1240/1260x/7060` out (no longer read as `warp`);
  Diablo's file had only them -> `TAGS warp,cpu060`. The card buttons of WARP HUB 0.15 and older find no
  game any more (accepted). RP4: `private_editor.py` without `catalog_tags`, editor with `cpu060`.
- `cpu060` given to (REQ says 68060): avpjaguar, battletech, contrahardcorps, diablo, earthwormjim,
  gunstarheroes, rangerx, robocopvsterminator, streetsofrage2, syndwars, urbanstrike, vastar.
- Tests: `python -m unittest discover -s tools/tests` 53 OK. **Amiga 1** (A1200 + Warp 1260, 1280x1024,
  `RAM:WarpHub-test/WarpHub MULTI TIMES` beside the user's 0.31, test catalog with `cpu060` for Gunstar Heroes,
  Urban Strike, Vastar): `TESTCPU=68040` - the Gunstar tile dimmed, its page "Nie dziala na tej Amidze
  (68040): potrzebny procesor 68060."; without TESTCPU (a real 68060) - not dimmed, no text.
  Not tested: a real 68040 (Warp 1240), Amiga 2.

## 0.33: more than 32 installed games (23.12.2026, a tester's report)

A tester installed Comix Zone (all the files there), and WARP HUB still offered "Install" and no "Run".
`HUB_MAX_INSTALLED` was 32: `hub_prefs_set_installed()` silently kept no 33rd game, and `hub_prefs_load()`
dropped every INSTALLED line after the 32nd. With 32 private packages and the public games a player who
installs most of them passes it. Amiga 1 of the user had exactly 32 lines (WARP HUB + 31 games).

- `HUB_MAX_INSTALLED` 128. The save buffer of `hub_prefs_save()` (about 86 KB with 128) and the drawer
  list of `rescan_games()` (33 KB) are static now: the stack of WARP HUB is 64 KB.
- Test, Amiga 1, `RAM:WarpHub-test` (a copy of the user's WarpHub.prefs + 10 INSTALLED lines of games not
  in the catalog = 42 lines; started with MULTI next to nothing else): 0.33 starts, scans, saves -
  42 lines kept. The same file with 0.32: 32 lines after it saved (the bug reproduced).
- Not tested: an install of a 33rd real game, the uninstall of one of many.

## 0.34: two files of one drawer with the same contents and similar long names (26.12.2026, a tester's report)

A tester's install of the full AmiWargus with 0.33: "Not installed: Cannot put .../button-grayscale-normal.png in
place (error 205)". `upd_name()` made the short temporary name (names over 26 characters) of the first 16
characters and 8 digits of the SHA-256: `button-grayscale-grayed.png` and `-normal.png` have the same contents
and the same start, so both came into one `.upd` and the second Rename found nothing. 6 such files in the
private catalog, none in the public one. A second "Install" fetched the missing 6.

- `upd_name()`: 7 characters, `~`, FNV-1a of the whole name (8), SHA-256 (8), `.upd` = 28 characters. 0 collisions in
  both catalogs (FILE and FILE2).
- `take_old_upd()`: a `.upd` of a stopped install of 0.23 - 0.33 is renamed to the new name (then checked by SHA-256).
- `make_private.py`: of two names in the ZIP that differ only in case only the last is taken, with a WARNING
  (`ReadMe.txt` / `readme.txt`: two catalog entries of one file, a failed install).
- Test, WinUAE, a 100 MB **FFS** hardfile, the real `hub_install.c` with the network replaced by a file read:
  286 files of AmiWargus (all long names and `graphics/ui`): 0.33 - error 205 on the file of the report, 6 missing,
  the second try fetched 6; 0.34 - 286 of 286 the first time, no `.upd` left, uninstall removed all. After a failed
  0.33 install 0.34 fetched the 6; after a stopped 0.33 download it took 146 files and fetched 140, nothing left.
  Another full package: 1124 files (all up to 300 KB) without an error. PC tests: 54 OK.
- Not tested: the window of 0.34 and a download over the network on an Amiga (Amiga 1 busy, Amiga 2 off; the WinUAE
  system has ReAction 41, WARP HUB needs 44).

## 0.35: errors to the author by themselves (26.12.2026)

A failed install or uninstall, and a refresh that fails on the server side ("HTTP ..." or a wrong SHA-256), goes to
the game server as a report (kind HUB, text "[AUTO] ..."); the server is not changed.

- **Consent:** asked once, at the first failed install / uninstall (`AUTOREPORT YES|NO` in `WarpHub.prefs`), later the
  checkbox in "Write to the author". That window also remembers the e-mail (`EMAIL`). Not reported: a stopped job, a
  wrong password, a code that does not cover the game. A failed refresh never asks, it only reports after a YES.
- **`hub_autorep.c`:** the queue `WarpHub-cache/report-1.txt` ... 8, sent after the error and after every good
  refresh; `reports-sent.txt` keeps the sums of 100 sent ones: the same error (WARP HUB, game, version, text) once.
- **`hub_worker_report()`:** sent by the network process between the jobs, the window is not busy; a job that starts
  stops the report with Ctrl-C (it waits for the next time). `hub_report_send()` lets one process in at a time.
- `REPORTSERVER host:port` in the settings: another server (tests).
- libnix: `snprintf("%.23s", "0")` prints nothing - the version "0" (not known) goes as "unknown version".
- Test, WinUAE, the real network process against the server code on the PC: sent, not twice, a queue of 8, server off
  (waits, sent later), an install during a hanging report began after 20 ms, quit at once.
- Test, **Amiga 1**, `RAM:WarpHub-test`: an install of Vastar into a blocked drawer (error 203) - the question, the report
  no. 80 on the server, the number on the status line; the same error again: no question, no second report. The window
  with the checkbox opens. 0.34 on the same Amiga had updated itself over the network.
- Not tested: a click on the checkbox, a report after a failed uninstall and refresh, a 68040.

## 0.36: the end of a refresh took 26 s with many full games (29.12.2026, the user's report)

The user, Amiga 1: "Refresh" waits long at its end. The time was in `check_need_data()` (are all files of the installed
full games there?), called by `refresh_all()` after the "ready" of the TIMES log, so no log showed it; the window took
no clicks meanwhile. `stamp_find()` looked through the list of files from the first entry for every line read and for
every file of the game: AmiWargus (2758 lines) 13.6 s, AmiXcom TFTD 5.8 s, Syndicate Wars 3.2 s, Crusader 1.7 s.

- `HubStamps` has a hash index of the names (`idx`, open addressing, twice the entries); without memory for it the
  slow search stays. Used by all lists: `files-<key>.txt`, `sums.txt`, `versions.txt`.
- TIMES has the line "lists of the full games: ms, games, without all files".
- Measured on Amiga 1 (68060 100 MHz, logged in, 43 games, 35 full ones), a second refresh as after a click:

  | | 0.35 | 0.36 |
  |---|---|---|
  | lists of the full games | 26.4 s | 1.5 s |
  | whole refresh | 29.4 s | 4.4 s |

- Compared: 7 real lists on the PC, 31796 lookups (also changed names), 0 different; on Amiga 1 the old and the new search
  gave the same result for all 34 games, with two lines taken out of one list both said "files missing".
- Found, not changed: Diablo on Amiga 1 is shown as without all files (also by the old search): its list has the paths with
  `Work:Games/`, the settings say `WorkSD:Games` (the same drawer under another name).
- Not tested: a click with the mouse, a 68040. The PC tests: 54 OK, but twice one error that did not come again in 10 runs
  (not caught).

## 0.37: two games in one drawer, each with its tile (Diablo and Hellfire, 29.12.2026)

The user: the tile showed "Diablo Hellfire", "Run" started Diablo (the largest program), and the saved games did not match
(Diablo 0.51 uses the same `.sv` files for both games: a bug of that port, not of WARP HUB). Now two entries of one release (same repo, same `DiabloWarp/`):

- `RUN <file>` in `catalog/games/<key>.txt` and in `catalog.txt`: the file of the game drawer that "Run" starts. WARP HUB
  0.36 and older skip the line and start the largest program. Both editors keep the line.
- An install or an update marks both as installed; "Uninstall" names the other game in its question and removes both
  (`shares_drawer()`: the same drawer and a `RUN` line in one of them).
- On the RP4 the package lies twice (`files/diablo`, `files/hellfire`, 768 MB each): the access codes and older versions
  work without a change.
- Test, Amiga 1: of 26 installed games only these two share a drawer; `Run` finds `devilutionx` and `Hellfire`. Started as from
  their icons one after the other: Hellfire (`hf=1` in `diablo.ini`), then Diablo (`hf=0`).
- Not tested: clicks on "Run" and "Uninstall" of these tiles, an install of one of them over the network.

## 0.38: games that need newer software of the Warp card (2.1.2027, user's decision)

New and updated ports may need a newer firmware pack of the card. Such a version is not installed and not updated on an older
one; the version already on the disk stays and runs.

- Game file: `FIRMWARE 3.076` (one digit, a point, three digits). `catalog.txt` gets the same line. No game has it yet.
- The number of this Amiga (`hub_card.c`): the older one of `fmwVer` of `getDiagnostic()` (0x3076 = 3.076) and the number of
  `cswarp.library` (30.76 = 3.076), as card and library come in one pack. A development firmware (0x0900): the
  library decides. A Warp card without a working `cswarp.library`: too old. **An Amiga without a Warp card is not stopped.**
- Window: tile dimmed with "Wymaga Warp 3.076" (not when a version is installed), the reason with both numbers on the page,
  "Install" and "Update" show it in a box and do nothing. `WarpHubCLI INSTALL` refuses too, `INFO` shows both numbers.
- **WARP HUB 0.37 and older** skip the unknown line. For them such a game has `BRANCH needs-warp-hub-0.38` (no such branch) and the
  real values are in `BRANCH2` / `SOURCE2`: their download ends with HTTP 404 and nothing of the game is changed.
- Both editors keep the line (no field for it in the form). The RP4 needs the new `private_upload.py`, `editor.js` and tools.
- Tests from the Shell: `TESTFIRMWARE=3.075` (window and CLI).
- Checked on Amiga 1 (Warp 1260X) in `RAM:WarpHub-test`, a catalog with Vastar `FIRMWARE 3.076`: the number read, installed; as
  3.075: not installed, nothing written; 0.37: HTTP 404, nothing written; a game without the line is not stopped as 3.075; the window
  with the game not installed and with an older version installed. Unit tests 55 OK.
- Not checked: a real card with older software, an Amiga without Warp, the box after a click (AmiAgent has no mouse), a private
  (`SOURCE2`) game, the editors in a browser.
