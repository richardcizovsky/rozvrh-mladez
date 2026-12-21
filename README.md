# Rozvrh tréninků TJ Sokol Vratimov

Stránka se rozvrhem tréninků a zápasy z eZapis.

## Struktura projektu

```
rozvrh-mladez/
├── index.html              # Rozcestník: dvě tlačítka Sokol a Volejbal
├── volejbal.html           # Volejbal: rozvrh tréninků a zápasy z eZapis
├── fotogalerie.html        # Fotogalerie volejbalu (samostatná stránka, fotky se nestahují s rozpisem)
├── tym.html                # Detail týmu aktuální sezóny (team.json)
├── historie.html           # Historie minulých sezón volejbalu: sezóna → týmy
├── historie-tym.html       # Detail týmu z minulé sezóny (?sezona=RRRRRR&id=…, data z historyRRRRRR.json)
├── history202526.json      # Data týmů minulých sezón 2025/26 až 2022/23 (generuje fetch_history.py)
├── …                       # history202425.json, history202324.json, history202223.json
├── foto/                   # Fotky volejbalu ve WebP (1920 px), náhledy v foto/nahled/ (720 px)
├── logo.png                # Logo volejbalu
├── current.json            # Zápasy z eZapis (generuje se automaticky)
├── sokol/                  # Web TJ Sokol Vratimov (převzatý ze sokolvratimov.cz)
│   ├── sokol.css, layout.js   # Společný vzhled, hlavička, menu, boční panel, patička, prohlížeč fotek
│   ├── index.html          # Aktuality (seznam, ?strana=N)
│   ├── aktualita.html      # Detail aktuality (?id=…) a náhled z pull requestu (?pr=…)
│   ├── aktuality/          # Aktuality jako JSON (píše je editor v admin/)
│   ├── aktuality.json      # Seznam aktualit (generuje build_aktuality.py)
│   ├── zpravy-z-valne-hromady.html, pronajem-sportovist.html, o-nas.html,
│   ├── kontakt.html, rozpis-hodin.html, historie.html   # Statické stránky
│   ├── fotogalerie.html    # Galerie (?g=…), data ve fotogalerie.json, fotky v foto/<galerie>/
│   ├── img/                # Obrázky webu, img/aktuality/ = obrázky k aktualitám (nahrává editor)
│   └── soubory/            # PDF ke stažení
├── admin/                  # Editor aktualit Decap CMS (index.html + config.yml)
├── oauth/worker.js         # OAuth proxy pro přihlášení do editoru (Cloudflare Worker)
├── sitemap.xml             # Mapa webu pro SEO
├── robots.txt              # Pravidla pro roboty
├── _config.yml             # GitHub Pages config
├── CNAME                   # Vlastní doména pro GitHub Pages
├── .github/
│   ├── copilot-instructions.md  # Instrukce pro Copilota
│   ├── aktuality-autori.txt     # Povolení autoři aktualit (GitHub jména)
│   └── workflows/
│       ├── current.yml     # GitHub Actions – aktualizace current.json každých 5 minut
│       ├── aktuality.yml   # GitHub Actions – sestavení sokol/aktuality.json po změně aktualit
│       ├── aktuality-autori.yml  # GitHub Actions – kontrola autora PR s aktualitou + odkaz na náhled
│       └── history.yml     # GitHub Actions – ruční stažení historie týmů (history*.json)
└── scripts/
    ├── fetch_current.py    # Script na stažení zápasů z eZapis
    ├── build_aktuality.py  # Sestavení sokol/aktuality.json z sokol/aktuality/*.json
    ├── fetch_team.py       # Stažení dat týmů aktuální sezóny do team.json
    └── fetch_history.py    # Stažení dat týmů minulých sezón do history*.json
```

## Rozcestník a web Sokola

`index.html` je rozcestník se dvěma tlačítky: **Sokol** (`sokol/`) a **Volejbal** (`volejbal.html`).

`sokol/` obsahuje web TJ Sokol Vratimov převzatý z původního WordPressu sokolvratimov.cz (texty, fotky,
galerie a příspěvky jsou stažené lokálně). Příspěvky se jmenují **Aktuality**, stránka Volejbal se
jmenuje **Pronájem sportovišť**. Stránky jsou obyčejné statické HTML – texty uprav přímo v souboru.
Hlavičku, menu, boční panel a patičku vkládá `sokol/layout.js` (`sokolHlavicka()`, `sokolPanel()`,
`sokolPaticka()`), aktivní položku menu určuje `<body data-stranka="…">`. Novou položku menu přidej
do pole v `layout.js`.

## Lokální náhled stránky

`volejbal.html` načítá `current.json` přes `fetch`, což nefunguje z `file://`. Spusť lokální server:

```bash
python3 -m http.server
```

a otevři `http://localhost:8000` (rozcestník), `http://localhost:8000/volejbal.html` nebo `http://localhost:8000/sokol/`.

Pokud hlásí `OSError: [Errno 48] Address already in use`, server už běží (zjistíš přes `lsof -nP -iTCP:8000 -sTCP:LISTEN`). Buď použij běžící server, ukonči ho (`kill <PID>`), nebo spusť jiný port: `python3 -m http.server 8001`.

Mobilní zobrazení otestuješ v prohlížeči přes vývojářské nástroje (Chrome: `Cmd+Opt+I` a pak `Cmd+Shift+M`).

## Lokální testování `fetch_current.py`

### Instalace závislostí

Script nemá externí závislosti, používá jen standardní Python knihovny.

### Spuštění

V kořenovém adresáři projektu spusť script (vyžaduje přístup k internetu):

```bash
python3 scripts/fetch_current.py
```

### Co se stane

- Script stáhne zápasy na dnešek a 8 dní dopředu (budoucí zápasy)
- Script stáhne zápasy z posledních 8 dní zpět (minulé zápasy)
- Filtruje zápasy, kde hraje "Sokol Vratimov"
- Pokud se některý den nepodaří stáhnout, ponechá se jeho předchozí obsah
- Uloží data do `current.json` (jen pokud se zápasy změnily)
- Pro minulé zápasy se zobrazují jen dny se skutečnými zápasy
- Vypíše počet načtených budoucích a minulých zápasů

### Výstup

Příklad úspěšného běhu:
```
Uloženo 6 budoucích + 13 minulých zápasů
```

Pokud se nic nezmění:
```
Beze změny
```

Při chybě:
```
Chyba 2026-10-08: [popis chyby]
```

## Automatizace

Script je spouštěn automaticky prostřednictvím GitHub Actions každých 5 minut (`.github/workflows/current.yml`, lze spustit i ručně přes `workflow_dispatch`). Pokud se `current.json` změní, workflow ho commitne a pushne.

`current.json` needituj ručně, generuje ho script.

## Data v `current.json`

```json
{
  "updated": "2026-10-12 12:44",
  "days": [
    {
      "date": "2026-10-12",
      "matches": []
    },
    {
      "date": "2026-10-14",
      "matches": [
        {
          "skupina": "OV-Z",
          "cislo": "(10)",
          "tymy": "TJ Hlučín - TJ Sokol Vratimov",
          "stav": "-",
          "badge": "",
          "href": "https://ezapis.cvf.cz/online/view.php?match=943013"
        }
      ]
    }
  ],
  "past_days": [
    {
      "date": "2026-10-11",
      "matches": [
        {
          "skupina": "MS-U16Z-T1D",
          "cislo": "(1)",
          "tymy": "TJ Sokol Vratimov \"A\" - TJ Frenštát p. R. \"B\"",
          "stav": "3:1 (23,-18,21,18)",
          "badge": "PLAY",
          "href": "https://ezapis.cvf.cz/online/view.php?match=953188"
        }
      ]
    }
  ]
}
```

### Pole v JSON

- **updated**: Čas poslední aktualizace
- **days**: Budoucí zápasy od dnešního dne až na 8 dní dopředu (včetně prázdných dní)
- **past_days**: Minulé zápasy z posledních 8 dní (jen dny se zápasy)
- **cas** (u zápasu): Čas začátku z eZapis (`HH:MM`, může být prázdný); web ho použije, když termín chybí v `team.json`

## Zobrazení na webu

Stránka `volejbal.html`:
- Zobrazuje statický rozvrh tréninků
- Zobrazuje sekci **"Aktuální a budoucí zápasy"** (8 dní dopředu) - plánované zápasy od dnešího dne
  - Dnešní zápasy zobrazují řádek s výsledky a sety
  - Budoucí zápasy (ne dnešní) zobrazují jen týmy bez výsledků
- Zobrazuje sekci **"Odehrané zápasy - Minulý týden"** (8 dní zpět) - minulé zápasy od včerejška zpět
  - Zobrazují jen dny se skutečnými zápasy
  - Vždy zobrazují výsledky a jednotlivé sety
- Obě sekce dynamicky načítají data z `current.json`
- Dny bez zápasů se nezobrazují (v sekci aktuálních se dnešní den vždy zobrazí)
- Zápasy jsou seřazeny od nejnověji odehrané (minulé) a od dnešního dne (budoucí)

### Mobilní zobrazení

`volejbal.html` i `tym.html` mají na malých displejích menší písmo:
- do šířky 768 px je základní velikost písma `14px`, do 420 px `13px` (na desktopu výchozích 16 px)
- většina velikostí je v `em`, takže se nadpisy, tabulky i štítky zmenší úměrně
- na mobilu jsou také menší odsazení v tabulkách, tlačítkách a záhlavích panelů
- `text-size-adjust: 100%` brání tomu, aby si mobilní prohlížeč (hlavně iOS Safari) písmo sám zvětšoval

Při úpravách stylů zadávej velikosti písma v `em`, aby se na mobilu správně zmenšily.

### Umístění v turnajích (U14, U16)

Soutěže hrané na turnaje mají souhrnnou tabulku, kde **Z** = počet odehraných turnajů a **B** = body.
`scripts/fetch_team.py` projde všechny skupiny soutěže (`/group/{competitionId}`), které se jmenují jako kolo
(např. „První kolo soutěže U16Z, skupina F“, „Třetí kolo soutěže U14Z,sk. A“), a k hlavní skupině týmu
(skupina, která není kolem, s nejvíce týmy) uloží `roundPlaces`: `{teamId: {"1": "D1", "2": "C4", …}}`
(písmeno skupiny + pořadí). `tym.html` a `historie-tym.html` z toho v hlavní tabulce zobrazí sloupec **Turnaje**
jen s koly 1..Z (např. při Z = 2 jen první a druhé kolo).
Kvalifikace a mistrovství republiky (název obsahuje „kvalifika…“, „mistrovství“, „MČR“/„MR“ nebo „republik…“)
se nikdy neprocházejí – nepočítají se jako kolo ani jako hlavní tabulka.

**Dopočítání kola dřív než CVF:** skript k hlavní skupině uloží i `roundsComplete` – kola, ve kterých mají
všechny skupiny odehrané všechny zápasy (při n týmech má každý n − 1 utkání). Když je takové kolo o 1 vyšší
než Z v tabulce CVF, web ho do tabulky přičte sám: Z + 1, body podle klíče (skupiny podle písmene a pořadí,
1. ze skupiny A dostane tolik bodů, kolik týmů hrálo kolo, …, poslední z poslední skupiny 1 bod), nové pořadí
(při rovnosti rozhodují body z posledního turnaje) a pod tabulkou poznámku. Jakmile CVF vrátí stejný počet
turnajů, zobrazují se jen data ze serveru.

Když je kolo dohrané jen v některých skupinách (např. v jedné skupině chybí výsledek zápasu), uloží skript
`roundGroupsComplete`: `{"3": ["A", "B", "D", "E"]}` – písmena už dohraných skupin. Web pak kolo přičte jen
týmům z těchto skupin; ostatní zůstanou na původním Z, dokud se jejich skupina nedohraje. Body za umístění
jsou dané pořadím skupin, takže je nedohrané skupiny neovlivní. Kolo se takto zapíše jen tehdy, když mají
tabulku všechny jeho skupiny.

**Názvy týmů:** tabulky používají názvy týmů tak, jak jsou uvedené v zápasech (např. „TJ Sokol F-M "B"“ místo
„T.J. Sokol Frýdek - Místek "B"“). Tabulka skupiny bere názvy ze zápasů skupiny; hlavní tabulka bez vlastních
zápasů dostane od skriptu `teamNames` (`{teamId: název}`) ze zápasů všech kol (platí název z posledního kola). Názvy už uložené v JSON se při dalším stažení použijí znovu –
rozpis zápasů skupiny kola se stahuje jen tehdy, když je v ní tým, jehož název ještě neznáme.

## Historie minulých sezón

Data: `scripts/fetch_history.py` stáhne data týmů za sezóny **2025/26 až 2022/23** (starší CVF API nevrací) ve stejné struktuře jako `team.json` do `history202526.json`, `history202425.json`, `history202324.json` a `history202223.json`. Spouští se ručně workflowem `.github/workflows/history.yml` nebo lokálně:

```bash
API_USERNAME=... API_PASSWORD=... python3 scripts/fetch_history.py            # všechny sezóny
API_USERNAME=... API_PASSWORD=... python3 scripts/fetch_history.py 2024/25    # jen vybrané
```

Zobrazení:
- `volejbal.html` má blok **Historie** s odkazem na `historie.html`
- `historie.html` seskupí týmy podle sezóny (všechny sezóny jsou ve výchozím stavu zabalené) a pak podle týmu; tým se popisuje kategorií soutěže (např. `U14Z`, při více týmech stejné kategorie `U14Z-A`, `U14Z-B`)
- klik na tým otevře samostatnou stránku `historie-tym.html?sezona=202425&id=…` (soupiska, tabulky, všechny zápasy skupiny se zvýrazněním Vratimova); načte `historyRRRRRR.json`, odkaz Zpět vede na historii a data se automaticky neobnovují. `tym.html` pro aktuální sezónu se nemění
- při přidání sezóny uprav pole `SEASONS` v `historie.html` a `FIRST_YEAR`/`LAST_YEAR` v `scripts/fetch_history.py`
- týmy ze soutěží, které se nakonec nehrály, se do historie neukládají – seznam ID je v `EXCLUDE_TEAMS` ve `scripts/fetch_history.py` (2025/26: U18Z-B okresní přebor, 2024/25: U14M Letní pohár)

## Fotogalerie

`fotogalerie.html` je samostatná stránka (odkaz z `volejbal.html`), takže se fotky nestahují při každém načtení rozpisu.
Mřížka načítá jen malé náhledy (`loading="lazy"`), plná fotka se stáhne až po kliknutí.

Přidání fotky (ImageMagick, odstraní EXIF/GPS metadata):

```bash
magick FOTKA.jpg -auto-orient -strip -resize '1920x1920>' -quality 78 foto/nazev.webp
magick FOTKA.jpg -auto-orient -strip -resize '720x720>' -quality 70 foto/nahled/nazev.webp
```

Pak přidej položku `{ file: "nazev", title: "Popisek" }` do pole `PHOTOS` ve `fotogalerie.html`.

## Aktuality

Aktuality Sokola píšou autoři v editoru [Decap CMS](https://decapcms.org/) na `https://tjsokolvratimov.cz/admin/`.
Používá se *open authoring*: autor nepotřebuje práva do repa, editor mu udělá fork a aktualitu pošle
jako pull request. Na web se aktualita dostane jen po mergi PR správcem.

- aktualita = `sokol/aktuality/RRRR-MM-DD-nazev.json` (pole `nadpis`, `datum`, `autor`, `perex`, `obrazek`, `text` v Markdownu),
  obrázky v `sokol/img/aktuality/`; bez perexu se v seznamu zobrazí celý text
- po pushi do `main` workflow `aktuality.yml` spustí `scripts/build_aktuality.py` a commitne `sokol/aktuality.json`
  a smaže obrázky v `sokol/img/aktuality/`, na které už žádná aktualita neodkazuje (Decap je při smazání nechává)
- workflow `aktuality-autori.yml` zavře PR s aktualitou od autora, který není v `.github/aktuality-autori.txt`
  (správce a collaborators jsou povoleni vždy), a povoleným autorům přidá komentář s odkazem na náhled.
  Běží přes `pull_request_target`, který GitHub na veřejných repech ve výchozím stavu blokuje
  (`startup_failure`); povoluje ho policy v Settings → Actions → Policies, omezená jen na tento workflow
- náhled nepublikované aktuality: `sokol/aktualita.html?pr=ČÍSLO_PR` (načítá soubory z forku autora přes GitHub API)
- úprava publikované aktuality vytvoří nový PR, takže znovu prochází schválením
- před každým uložením `admin/index.html` (událost `preSave`) zavolá `merge-upstream` a srovná fork autora
  s `main`; jinak by uložení selhalo, protože fork kvůli častým commitům scraperu zaostává

### Jednorázové nastavení přihlášení

1. GitHub → Settings → Developer settings → OAuth Apps → **New OAuth App**:
   Homepage `https://tjsokolvratimov.cz`, Authorization callback URL `https://<worker>.workers.dev/callback`.
   Poznamenej si Client ID a vygeneruj Client secret.
2. Cloudflare → Workers & Pages → **Create Worker**, vlož obsah `oauth/worker.js` a nasaď.
   V Settings → Variables nastav `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET` (typ Secret)
   a `ALLOWED_ORIGINS` = `https://tjsokolvratimov.cz` (pro test i `http://localhost:8000`).
3. V `admin/config.yml` nastav `base_url` na adresu Workeru.

### Přidání autora

Autor si založí účet na github.com a pošle své uživatelské jméno, které přidáš na samostatný řádek
do `.github/aktuality-autori.txt`.

### Jak autor napíše aktualitu

Návod k poslání autorům je na stránce `https://tjsokolvratimov.cz/admin/navod.html` (soubor `admin/navod.html`).

1. Otevře `https://tjsokolvratimov.cz/admin/` a přihlásí se přes GitHub.
2. Při prvním přihlášení potvrdí vytvoření forku.
3. Klikne na **＋ Aktualita**, vyplní ho a uloží.
4. V záložce **Schvalování** přesune aktualitu ze sloupce **Koncept** do sloupce ke kontrole (**V revizi**) – tím odešle pull request.

Fotky z mobilu mohou obsahovat polohu (GPS v EXIF). Autoři by ji měli mít u fotoaparátu vypnutou,
nahrané soubory zůstanou v historii repa.

### Schválení

Přijde notifikace o novém PR s komentářem s odkazem na náhled. Schválení = **Merge pull request**
(i v mobilní aplikaci GitHub), zamítnutí = **Close**. Smazat publikovanou aktualitu můžeš v editoru
(jako správce) nebo smazáním souboru v `sokol/aktuality/`.

### Lokální test editoru

```bash
python3 -m http.server          # web na http://localhost:8000
npx decap-server                # lokální backend editoru (port 8081)
```

Pak otevři `http://localhost:8000/admin/` a klikni na **Přihlásit**. Lokální backend zapisuje rovnou do
pracovního adresáře (bez schvalování a bez commitů). Seznam aktualit přegeneruješ
`python3 scripts/build_aktuality.py`.
