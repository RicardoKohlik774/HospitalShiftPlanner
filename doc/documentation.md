# Plánování směn v malé nemocnici

| | |
|---|---|
| Projekt | Hospital Shift Planner |
| Autor | Richard Kohlík, C4a |
| Kontakt | kohlik@spsejecna.cz |
| Škola | SPŠE Ječná, Praha |
| Předmět | PV |
| Datum | 1. 1. 2027 |
| Verze | 1.0 |
| Repozitář | https://github.com/RicardoKohlik774/HospitalShiftPlanner |

## 1. Požadavky

| Požadavek | Jak je splněný |
|---|---|
| Skutečně paralelní výpočet | hledá několik samostatných procesů najednou |
| Univerzálnost | lékaři, služby i pravidla jsou v `config.json`, kód se nemění |
| Režimy bez omezení, LIMIT a TIMEOUT | údaje `limit` a `timeout` |
| Čekání na uživatele po spuštění | výpočet začne až po kliknutí na Start |
| Stav, pauza, pokračování, restart, ukončení | tlačítka Status, Pause, Resume, Restart a Exit |
| Ovládání během výpočtu | okno běží v jiném procesu než hledání |
| Záznam činnosti | každý proces zapisuje do vlastního logu |
| Žádná práce dvakrát | každý úkol si z fronty vezme jen jeden proces |
| Něco navíc | náhrada za nemocného lékaře s co nejmenším počtem změn |

## 2. Architektura

```mermaid
flowchart TD
    config[config.json] --> cfg[config.py<br>načtení a kontrola]
    cfg --> app[main.py<br>okno a ovládání]
    app --> res[results.py<br>tabulky v HTML]
    app --> repl[replacement.py<br>náhrada za nemocného]
    app --> par[parallel.py<br>procesy a fronty]
    app --> log[log.py<br>záznam činnosti]
    par --> work[worker.py<br>pracovníci a kontrola dnů]
    par --> pause[pause.py<br>pauza]
    work --> log
    work --> search[search.py<br>hledání]
    search --> rules[rules.py<br>pravidla]
```

| Soubor | Úkol |
|---|---|
| `main.py` | okno, tlačítka, čtení výsledků a rozhodnutí, kdy výpočet skončí |
| `config.py` | načte `config.json` a zkontroluje ho |
| `search.py` | vytvoří seznam služeb, hledá rozpisy a připravuje úkoly |
| `rules.py` | jedna funkce na každé pravidlo |
| `parallel.py` | spouští a ukončuje procesy, vlastní fronty |
| `worker.py` | co dělá pracovní proces a proces kontrolující dny |
| `pause.py` | pozastavení a pokračování |
| `log.py` | zápis a čtení logů |
| `results.py` | uloží rozpisy jako webovou stránku |
| `replacement.py` | připraví hledání náhrady |

Použité návrhové vzory:

- **Producent a konzument:** hlavní proces dává úkoly do fronty a pracovníci si je berou. U výsledků je to obráceně.
- **Strategie:** každé pravidlo je funkce se stejnými parametry. Slovník `RULES` je vybírá podle názvu v konfiguraci. Nové pravidlo znamená napsat funkci a přidat ji do slovníku.

## 3. Jak se hledá

Rozpis je seznam skupin lékařů ve stejném pořadí jako služby. Program obsazuje služby jednu po druhé. Po každé zkontroluje pravidla, a když některé neplatí, vrátí se a zkusí jinou skupinu. Špatné rozpisy se tak zahodí hned na začátku a nemusí se dopočítávat.

Pravidlo vždy posuzuje jen službu přidanou naposledy, protože dřívější už prošly. Pravidlo „aspoň N služeb“ počítá i služby, které lékař ještě může dostat. Když to nestačí, větev se zahodí dřív, než se rozpis dokončí.

## 4. Paralelizace

### Procesy místo vláken

Vlákna v běžném Pythonu sdílí jeden zámek interpretu (GIL), takže výpočet v nich neběží opravdu současně. Samostatné procesy tohle omezení nemají a každý může počítat na jiném jádru.

### Rozdělení práce

Úkol je začátek rozpisu, tedy prvních pár obsazených služeb. Program jich připraví aspoň deset na každého pracovníka a dá je do společné fronty. Kdo dokončí svůj úkol, vezme si další.

Každý rozpis má právě jeden začátek, proto ho najde jen jeden proces. Úkoly trvají různě dlouho. Kdybych je rozdělil napevno předem, některé procesy by skončily dřív a jen by čekaly.

### Komunikace a synchronizace

| Prostředek | K čemu je | Proč zrovna tenhle |
|---|---|---|
| `Queue` s úkoly | rozdává práci | každý úkol vydá jen jednou, zámek má v sobě |
| `Queue` s výsledky, nejvýš 100 dávek | posílá rozpisy do okna | když okno nestíhá číst, pracovníci počkají a paměť se nezaplní |
| `None` ve frontě | oznámí konec práce | `Queue.empty()` mezi procesy není spolehlivé |
| `Event` | pracovníci na něm čekají při pauze | čekající proces nezatěžuje procesor |
| `Value` `paused` bez zámku | rychle řekne, jestli je pauza | mění ji jen hlavní proces, zámek by hledání brzdil |
| `Value` `bad_day` bez zámku | předá číslo dne, který nejde obsadit | zapisuje do ní jen jeden proces |
| Vlákno v každém procesu | hlídá, jestli běží hlavní proces | čekání nesmí zastavit hledání |

Rozpisy se posílají v dávkách po 1000, nebo když od posledního poslání uběhlo 0,05 s. S nastaveným limitem se posílá každý hned.

### Proč se nic nezasekne

- Pauza pracovníky nepřeruší uprostřed práce. Zastaví se sami na místě, kde nedrží žádný zámek.
- Restart a Exit procesy ukončí a počkají, až opravdu skončí. Pro nový výpočet se vytvoří nové fronty, protože ukončený proces mohl ve staré držet zámek.
- Každý proces má svůj soubor s logem, takže na sebe při zápisu nečekají.
- Když pracovník spadne, hlavní proces to pozná podle návratového kódu a výpočet zastaví.
- Když zmizí hlavní proces, pracovníci se sami ukončí.

### Naměřená rychlost

Situace VT2 zkrácená na 6 dní (735 725 rozpisů), procesor AMD Ryzen 5 9600X se 6 jádry:

| Počet procesů | Čas | Zrychlení |
|---|---|---|
| 1 | 12,6 s | 1× |
| 2 | 6,9 s | 1,8× |
| 4 | 4,0 s | 3,2× |
| 8 | 2,8 s | 4,5× |

Zrychlení není úplně přímé, protože spuštění procesů a posílání výsledků taky něco stojí a procesor má jen 6 jader.

## 5. Běh aplikace

### Stavy okna

```mermaid
stateDiagram-v2
    direction LR
    state "<br><br>ready<br><br><br>" as ready
    state "<br><br>running<br><br><br>" as running
    state "<br><br>paused<br><br><br>" as paused
    state "<br><br>finished<br><br><br>" as finished
    [*] --> ready
    ready --> running: Start
    running --> paused: Pause
    paused --> running: Resume
    running --> finished: konec hledání
    finished --> running: Start, Replace
    ready --> [*]: Exit
    running --> [*]: Exit
    paused --> [*]: Exit
    finished --> [*]: Exit
```

Restart jde použít ve stavu `running` i `paused` a začne znovu od začátku. Exit ukončí program z každého stavu. Při chybě v konfiguraci zůstane okno ve stavu `ready`.

Hledání skončí, když program prohledá všechno, najde `limit` rozpisů, vyprší `timeout`, některý den nejde obsadit nebo spadne pracovní proces.

### Jeden výpočet

```mermaid
sequenceDiagram
    actor U as Uživatel
    participant M as Hlavní proces
    participant Q as Fronty
    participant W as Pracovníci
    U->>M: Start
    Note over M: načte a zkontroluje<br>config.json
    M->>Q: úkoly a None
    Note over M,W: hlavní proces spustí pracovníky
    loop dokud jsou úkoly
        Q->>W: úkol
        Note over W: hledá rozpisy<br>a píše log
        W->>Q: dávka rozpisů
        Q->>M: dávka rozpisů
        M->>U: počet a první rozpisy
    end
    W->>Q: None (hotovo)
    Q->>M: None (hotovo)
    M->>U: konec a důvod
```

### Náhrada za nemocného

Uživatel zadá číslo rozpisu, lékaře a dny nemoci. Program k původním pravidlům přidá volno nemocného a pravidlo, kolik změn smí být. Začne počtem služeb, které je potřeba nahradit, protože méně změn být nemůže. Když rozpis neexistuje, povolí o jednu změnu víc, nejvýš o tři. První nalezený rozpis má proto nejmenší možný počet změn. Hledá stejný paralelní výpočet jako při Startu.

## 6. Konfigurace

Všechny údaje a pravidla s příklady jsou v [README](../README.md#konfigurace).

Program při Startu i Restartu kontroluje:

- jestli nechybí povinný údaj,
- jestli je `workers` aspoň 1 a `limit` a `timeout` větší než 0 nebo `null`,
- jestli existují všechna použitá pravidla, lékaři, dny a služby,
- jestli má požadovanou kvalifikaci aspoň jeden lékař.

Bez téhle kontroly by se pravidlo s překlepem ve jméně nikdy neuplatnilo a program by ukázal špatné rozpisy.

## 7. Soubory, které program vytváří

Každý výpočet má složku `logs/datum_čas`:

| Soubor | Obsah |
|---|---|
| `main.log` | celá konfigurace, pauzy, restart, konec a jeho důvod |
| `worker1.log`, `worker2.log`, … | úkoly jednoho pracovníka a kolik rozpisů v nich našel |
| `check.log` | výsledek kontroly dnů |

Každý řádek se hned zapíše na disk, takže zůstane i po restartu systému. Když v `main.log` chybí `finished`, `restarted` i `exit`, výpočet byl přerušený. Z logů pracovníků je vidět, které úkoly byly hotové a které ne.

Tlačítko Results ukládá stránku `results/datum_čas.html` s prvními 100 rozpisy. Název je stejný jako u složky s logy. Všechny rozpisy se neukládají, u VT2 by jich byly přes čtyři miliony.

## 8. Instalace a spuštění

Postup je v [README](../README.md#spuštění).

## 9. Závislosti

| Co | Verze | K čemu | Licence |
|---|---|---|---|
| Python | 3.14.3 | běh programu, použitá je jen standardní knihovna | PSF License |
| Tcl/Tk (tkinter) | součást Pythonu | okno | Tcl/Tk License |
| PyInstaller | 6.22.3 | sestavení `.exe`, program sám ho nepoužívá | GPL 2.0 s výjimkou pro sestavené programy |

## 10. Licence a autorství

Projekt je školní práce a nemá licenci pro další použití. Ukázková jména lékařů pocházejí ze zadání a program nepracuje s údaji skutečných lidí. Kdyby ho používala opravdová nemocnice, byly by v konfiguraci, logách i výsledcích osobní údaje zaměstnanců a musela by je chránit.

Při vývoji projektu mi pomáhala AI (Claude). Používal jsem ji hlavně k hledání a opravování chyb, kontrole kódu, testování jednotlivých funkcí a řešení technických problémů. Občas mi také vysvětlila nějaký postup nebo navrhla možné řešení. Všechny navržené změny jsem si prošel, upravil a sám otestoval. Za výslednou podobu a funkčnost projektu zodpovídám já.

## 11. Chybové stavy

| Situace | Co program udělá | Co s tím |
|---|---|---|
| Chybný nebo neúplný `config.json` | okno `Wrong configuration` s popisem chyby | opravit soubor a dát Start |
| Překlep ve jméně, dni, službě nebo pravidle | totéž, například `unknown doctor Adm` | opravit překlep |
| Rozpis neexistuje | `no schedule exists`, případně který den nejde obsadit | přidat lékaře nebo ubrat pravidla |
| Nestihlo se to | `time is up` | zvýšit `timeout` |
| Spadl pracovní proces | výpočet se zastaví s `a worker crashed` | důvod je v jeho logu, dát znovu Start |
| Zmizel hlavní proces | pracovníci se sami ukončí | spustit program znovu |
| Špatně zadaná náhrada | okno `Wrong replacement` s popisem | zadat znovu |
| Náhrada neexistuje | `no replacement`, původní rozpis zůstane | zadat jiné dny nebo změnit pravidla |
| Výsledky nejdou uložit | okno `Results not saved` | uvolnit místo nebo zkontrolovat práva ke složce |

## 12. Testy a ověření

Projekt má 34 automatických testů a všechny prochází. Spouští se příkazem `python -m unittest discover -s test`.

| Soubor | Co ověřuje |
|---|---|
| `test_config.py` | správnou konfiguraci a hlášení chyb |
| `test_rules.py` | jednotlivá pravidla a počet rozpisů VT2 na tři dny |
| `test_search.py` | všechna řešení VO1, žádné duplicity, víkendové služby a přání |
| `test_parallel.py` | stejný výsledek jako v jednom procesu, každý úkol jen jednou, pauzu, pád a ukončení |
| `test_log.py` | zápis a čtení logu |
| `test_results.py` | tabulku a uloženou stránku |
| `test_replacement.py` | náhradu s jednou změnou a chybné zadání |

### Ukázkové situace

| Situace | Výsledek | Ověření |
|---|---|---|
| VO1 | 4 rozpisy | každý den jdou obsadit dvěma způsoby, za dva dny 2 × 2 = 4. Test porovnává všechny čtyři |
| VT2 | 4 066 278 rozpisů | stejné číslo dal jiný výpočet, který nepoužívá kód projektu |
| VU3 | 10 různých rozpisů | všech 10 prošlo samostatnou kontrolou pravidel, na 1 a 2 dny sedí i celkový počet |
| O4V | rozpis na 4 týdny | samostatnou kontrolou prošlo prvních 3 000 rozpisů |
| R5X | neexistuje, chybí lidé v pátek | v pátek jsou volní 2 lékaři a potřeba jsou 4 |

Další ověření mimo automatické testy:

- U několika tisíc náhodných malých zadání jsem porovnal výsledky s vyzkoušením všech kombinací. Vždy seděly.
- U 5 200 náhodných zadání měla náhrada pokaždé nejmenší možný počet změn.
- Pracovní proces byl 40krát ukončený v náhodný okamžik. Program to pokaždé poznal, nejpozději za 0,2 s.
- `.exe` běžel z jiné složky a bez přístupu k Pythonu. Na počítači, kde Python vůbec není, zatím vyzkoušený není.

## 13. Problémy, které jsem řešil

| Problém | Řešení |
|---|---|
| Posílání rozpisů po jednom bylo pomalé: 160 000 rozpisů za 3,58 s | posílání po dávkách, kolem 0,3 s |
| Kontrola pauzy přes `Event` v každém kroku zpomalila hledání z 0,55 s na 7,72 s, protože procesy čekaly na jeho zámek | nejdřív se čte sdílená hodnota bez zámku, na `Event` se čeká jen při pauze |
| R5X neskončila ani za 30 s, program zkoušel všechny možnosti od pondělí do čtvrtka | zvláštní proces zkusí každý den samostatně, odpověď je do sekundy |
| Po pádu pracovníka na něj okno čekalo navždy | kontrola návratového kódu |
| Po zabití hlavního procesu běželi pracovníci dál | vlákno, které hlídá hlavní proces |
| Program se mohl při ukončení zaseknout kvůli neodeslaným úkolům | `cancel_join_thread()` u fronty úkolů |

## 14. Známá omezení

- Když si pravidla odporují až přes víc dní, může hledání trvat velmi dlouho. Program to předem nepozná, proto je dobré nastavit `timeout`.
- Při vypršení času se nemusí započítat rozpisy, které pracovníci ještě neposlali.
- Po pádu pracovníka se výpočet nedokončí, musí se spustit znovu. Část rozpisů z jeho úkolu už mohla být odeslaná a při opakování by byly dvakrát.
- Rozpisy jsou přípustné, ale nemusí být spravedlivé. V O4V může tentýž lékař sloužit všech 28 dní, protože to zadání nezakazuje. Pomůže přidat `max_shifts` nebo `max_days_in_row`.
- Program neposuzuje, jestli jsou pravidla etická nebo v souladu se zákonem. Bez `forbidden_next` klidně naplánuje noční a hned potom denní. Odpovědnost má ten, kdo konfiguraci píše.
- Kontrola konfigurace nepozná všechno, například text místo čísla nebo lékaře zapsaného dvakrát.
- U čtyřtýdenního rozpisu se okno po kliknutí na Replace asi na půl sekundy zastaví.
