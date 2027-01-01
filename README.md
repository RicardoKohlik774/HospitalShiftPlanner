# Hospital Shift Planner

Program hledá rozpisy služeb lékařů v malé nemocnici. V konfiguraci popíšete lékaře, služby a pravidla a program najde rozpisy, které všechna pravidla splňují. Počítá ve více procesech najednou.

Školní projekt. Autor: Richard Kohlík, C4a, SPŠE Ječná, kohlik@spsejecna.cz

Podrobnosti o návrhu, paralelizaci a testech jsou v [dokumentaci](doc/documentation.md).

## Spuštění

### Hotový program (Windows, bez Pythonu)

1. Zkopírujte do počítače celou složku `HospitalShifts`. Samotný soubor `.exe` nestačí, potřebuje vedle sebe složku `_internal`.
2. Otevřete `HospitalShifts.exe`.

Při prvním spuštění může antivirus nový soubor kontrolovat a okno se otevře až za půl minuty. Další spuštění jsou rychlá.

### Ze zdrojového kódu

Stačí Python s knihovnou tkinter, která je v běžné instalaci pro Windows. Nic dalšího se neinstaluje. Vyzkoušeno na Pythonu 3.14.3.

```powershell
python src\main.py
```

### Sestavení programu

```powershell
python -m pip install pyinstaller==6.22.3
```

```powershell
python -m PyInstaller --noconfirm --windowed --name HospitalShifts src/main.py
```

Výsledek je ve složce `dist\HospitalShifts`. Zkopírujte do ní ještě `config.json` a složku `examples`.

## Ovládání

Po otevření program nic nepočítá a čeká na Start.

| Tlačítko | Co udělá |
|---|---|
| Start | načte `config.json` a začne hledat |
| Status | ukáže, na čem pracuje který proces |
| Results | uloží prvních 100 rozpisů jako tabulky a otevře je v prohlížeči |
| Replace | najde náhradu za lékaře, který onemocněl |
| Pause / Resume | pozastaví výpočet a zase ho pustí dál |
| Restart | ukončí výpočet, znovu načte `config.json` a začne od začátku |
| Exit | ukončí program a všechny jeho procesy |

Když se zadání změní během výpočtu, upravte a uložte `config.json` a klikněte na Restart.

Po skončení program vždy napíše důvod:

| Text | Význam |
|---|---|
| `all schedules found` | prohledal všechno a našel všechny rozpisy |
| `no schedule exists` | prohledal všechno a žádný rozpis neexistuje |
| `no schedule exists, day 5 cannot be covered` | pátý den nejde obsadit |
| `limit reached` | našel tolik rozpisů, kolik měl |
| `time is up` | vypršel čas, další rozpisy můžou existovat |
| `a worker crashed, some schedules are missing` | spadl pracovní proces, výsledek není úplný |

### Náhrada za nemocného

Po skončení výpočtu klikněte na Replace a napište číslo rozpisu, jméno a první a poslední den nemoci, například `1, Eva, 3, 5`. Program najde rozpis s co nejmenším počtem změn. Dny před nemocí nechá stejné.

## Konfigurace

Všechno se nastavuje v souboru `config.json`, který leží vedle programu. Ve složce `examples` jsou hotové situace VT2, VU3, O4V a R5X. Stačí obsah jedné z nich zkopírovat do `config.json`.

```json
{
  "workers": 4,
  "limit": null,
  "timeout": null,
  "first_day": "Mon",
  "number_of_days": 2,
  "shifts": [
    {"name": "day", "doctors_needed": 1},
    {"name": "night", "doctors_needed": 1}
  ],
  "doctors": {
    "Adam": ["surgery"],
    "Barbora": []
  },
  "rules": [
    {"type": "max_shifts_per_day", "max": 1}
  ]
}
```

| Údaj | Hodnota |
|---|---|
| `workers` | počet pracovních procesů, aspoň 1 |
| `limit` | kolik rozpisů najít, `null` znamená všechny |
| `timeout` | nejdelší čas hledání v sekundách, `null` znamená bez omezení |
| `first_day` | první den období: `Mon`, `Tue`, `Wed`, `Thu`, `Fri`, `Sat`, `Sun` |
| `number_of_days` | počet dní |
| `shifts` | služby v pořadí, jak jdou během dne. `doctors_needed` je počet lékařů, nepovinné `days` říká, ve které dny služba je |
| `doctors` | jméno lékaře a seznam jeho kvalifikací, `[]` znamená žádná |
| `preferences` | nepovinné přání, například `{"Ivan": ["night"]}`. Program ho zkusí splnit, ale nemusí |
| `rules` | seznam pravidel |

### Pravidla

| Věta | Zápis |
|---|---|
| Nikdo nemá víc než jednu službu denně | `{"type": "max_shifts_per_day", "max": 1}` |
| Adam nemůže v pondělí a ve středu | `{"type": "days_off", "doctor": "Adam", "days": ["Mon", "Wed"]}` |
| Adam má dovolenou celý druhý týden | `{"type": "days_off", "doctor": "Adam", "from": 8, "to": 14}` |
| Cyril slouží jen v noci | `{"type": "only_shifts", "doctor": "Cyril", "shifts": ["night"]}` |
| Po noční nesmí být další den denní | `{"type": "forbidden_next", "shifts": ["night", "day"]}` |
| Gabriela nesmí mít dvě noční po sobě | `{"type": "forbidden_next", "doctor": "Gabriela", "shifts": ["night", "night"]}` |
| Eva má nejvýš tři služby za týden | `{"type": "max_shifts", "doctor": "Eva", "max": 3, "per": "week"}` |
| David má nejvýš osm služeb za celé období | `{"type": "max_shifts", "doctor": "David", "max": 8, "per": "period"}` |
| Hana má každý týden aspoň jednu denní | `{"type": "min_shifts", "doctor": "Hana", "min": 1, "per": "week", "shifts": ["day"]}` |
| Gabriela slouží nejvýš tři dny za sebou | `{"type": "max_days_in_row", "doctor": "Gabriela", "max": 3}` |
| Na každé službě je aspoň jeden chirurg | `{"type": "min_qualified", "qualification": "surgery", "min": 1}` |
| David slouží jen s Adamem nebo Gabrielou | `{"type": "only_with", "doctor": "David", "others": ["Adam", "Gabriela"]}` |
| Barbora a Cyril neslouží spolu | `{"type": "not_together", "doctors": ["Barbora", "Cyril"]}` |

Ke každému pravidlu jde přidat, kdy platí: `days` jsou dny v týdnu, `from` a `to` jsou čísla dnů období od 1. Bez nich platí pořád.

Týden (`"per": "week"`) je vždy sedm dní počítaných od prvního dne období.

## Kde co najdete

| Složka | Obsah |
|---|---|
| `src` | kód programu |
| `test` | testy |
| `examples` | ukázkové konfigurace |
| `doc` | dokumentace |
| `logs` | záznamy výpočtů, vytvoří se při prvním Startu |
| `results` | uložené tabulky, vytvoří se po kliknutí na Results |

## Testy

```powershell
python -m unittest discover -s test
```
