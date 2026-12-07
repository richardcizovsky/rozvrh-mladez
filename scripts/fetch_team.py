#!/usr/bin/env python3
"""Přihlásí se do CVF API, stáhne data týmu a uloží je do team.json bez kontaktních údajů.

Přihlašovací údaje se berou jen z proměnných prostředí API_USERNAME a API_PASSWORD.
Token žije jen v paměti procesu – nikdy se nevypisuje ani neukládá.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

BASE = "https://api.cvf.1webit.cz/api/v1"
SEASON = "2026/27"
CLUB_ID = "10000165"
OUT = Path(__file__).resolve().parent.parent / "team.json"

# Klíče obsahující kontaktní / osobní údaje se z výstupu odstraní
CONTACT_RE = re.compile(
    r"(contact|kontakt|e-?mail|phone|telefon|mobil|mobile|tel$|address|adres|"
    r"street|ulice|zip|psc|birth|narozen)",
    re.IGNORECASE,
)


def die(msg):
    # Nikdy nevypisujeme tělo odpovědi ani hlavičky – mohly by obsahovat token.
    print(f"Chyba: {msg}", file=sys.stderr)
    sys.exit(1)


def request(url, data=None, token=None, soft=False):
    headers = {"accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(data).encode()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=headers,
                                 method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        err = f"HTTP {e.code} při volání {url.split('?')[0]}"
    except Exception as e:
        err = f"{type(e).__name__} při volání {url.split('?')[0]}"
    if soft:
        print(f"Varování: {err}", file=sys.stderr)
        return None
    die(err)


def extract_token(resp):
    """Vrátí accessToken z odpovědi na přihlášení."""
    if isinstance(resp, dict):
        if isinstance(resp.get("accessToken"), str):
            return resp["accessToken"]
    return None


def find_header(obj):
    """Najde klíč 'header' (kdekoli v odpovědi) a vrátí jeho hodnotu."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.lower() == "header":
                return v
        for v in obj.values():
            found = find_header(v)
            if found is not None:
                return found
    elif isinstance(obj, list):
        for v in obj:
            found = find_header(v)
            if found is not None:
                return found
    return None


def describe_keys(obj, depth=0):
    """Vrátí jen NÁZVY klíčů odpovědi (ne hodnoty) – pro diagnostiku v logu."""
    if isinstance(obj, dict):
        if depth >= 2:
            return "{...}"
        return "{" + ", ".join(f"{k}{describe_keys(v, depth + 1) if isinstance(v, (dict, list)) else ''}"
                               for k, v in obj.items()) + "}"
    if isinstance(obj, list):
        return "[" + (describe_keys(obj[0], depth + 1) if obj else "") + "]"
    return ""


def find_group_list(obj):
    """Najde seznam skupin (list slovníků s klíčem 'id') kdekoli v odpovědi."""
    if isinstance(obj, list):
        if obj and all(isinstance(v, dict) and "id" in v for v in obj):
            return obj
        for v in obj:
            found = find_group_list(v)
            if found:
                return found
    elif isinstance(obj, dict):
        for v in obj.values():
            found = find_group_list(v)
            if found:
                return found
    return []


def fetch_groups(competition_id, token):
    """Z /group/{competitionId}?count=500 vrátí seznam všech skupin soutěže."""
    resp = request(f"{BASE}/group/{competition_id}?count=500", token=token, soft=True)
    groups = find_group_list(resp) if resp is not None else []
    if not groups:
        print(f"Soutěž {competition_id}: seznam skupin nenalezen, odpověď: "
              f"{describe_keys(resp) if resp is not None else 'žádná (chyba volání)'}")
    return groups


# Skupiny jednotlivých kol (turnajů), např. "První kolo soutěže U16Z, skupina F" nebo "Třetí kolo soutěže U14Z,sk. A"
ROUND_WORDS = ["prvn", "druh", "třet", "čtvrt", "pát", "šest", "sedm", "osm", "devát", "desát"]
ROUND_RE = re.compile(r"(?:(\d+)\.|(" + "|".join(ROUND_WORDS) + r")\w*)\s+kolo", re.IGNORECASE)
LETTER_RE = re.compile(r"(?:skupina|sk\.)\s*([A-Za-z])\b", re.IGNORECASE)
# Kvalifikace a mistrovství republiky se do umístění v kolech nikdy nepočítají (ani jako hlavní tabulka)
EXCLUDED_RE = re.compile(r"(kvalifika|mistrovstv|\bM\s*Č?\s*R\b|republik)", re.IGNORECASE)


def is_excluded(name):
    return isinstance(name, str) and bool(EXCLUDED_RE.search(name))


def parse_round(name):
    """Z názvu skupiny vrátí (číslo kola, písmeno skupiny), jinak None."""
    if not isinstance(name, str) or is_excluded(name):
        return None
    m = ROUND_RE.search(name)
    letters = LETTER_RE.findall(name)
    if not m or not letters:
        return None
    rnd = int(m.group(1)) if m.group(1) else ROUND_WORDS.index(m.group(2).lower()) + 1
    return rnd, letters[-1].upper()


def group_name(g):
    for k in ("name", "groupName", "title"):
        if isinstance(g.get(k), str):
            return g[k]
    return ""


def group_started(g, today):
    """False jen tehdy, když skupina podle data začátku teprve začne (nemá smysl stahovat tabulku)."""
    for k in ("groupStartDate", "startDate", "dateFrom", "start"):
        v = g.get(k)
        if isinstance(v, str) and re.match(r"\d{4}-\d{2}-\d{2}", v):
            return v[:10] <= today
    return True


def scoreboard_places(sb):
    """Z tabulky skupiny vrátí {teamId: pořadí}."""
    out = {}
    for row in (sb or {}).get("rows") or []:
        tid = row.get("teamId")
        cells = sorted(row.get("cells") or [], key=lambda c: c.get("column", 0))
        if tid is None or not cells:
            continue
        pos = re.sub(r"\D", "", str(cells[0].get("value") or ""))
        if pos:
            out[tid] = int(pos)
    return out


def schedule_names(sc):
    """Z rozpisu zápasů skupiny vrátí {teamId: název týmu} (bez zástupných soupeřů typu "#8")."""
    out = {}
    for m in (sc or {}).get("responseData") or []:
        for id_key, name_key in (("homeId", "homeName"), ("guestId", "guestName")):
            tid, name = m.get(id_key), m.get(name_key)
            if tid is not None and isinstance(name, str) and name.strip() and not re.match(r"\s*#\d", name):
                out[str(tid)] = name.strip()
    return out


def scoreboard_complete(sb):
    """True, když mají v tabulce skupiny všechny týmy odehrané všechny zápasy
    (každý s každým: při n týmech má každý n - 1 utkání)."""
    rows = (sb or {}).get("rows") or []
    n = len(rows)
    if n < 2:
        return False
    cols = sorted((sb or {}).get("columns") or [], key=lambda c: c.get("column", 0))
    zcol = next((c.get("column") for c in cols
                 if str(c.get("value") or "").strip().lower() in ("utkání", "z")), None)
    if zcol is None and len(cols) > 2:
        zcol = cols[2].get("column")
    if zcol is None:
        return False
    for row in rows:
        cell = next((c for c in row.get("cells") or [] if c.get("column") == zcol), None)
        played = re.sub(r"\D", "", str((cell or {}).get("value") or ""))
        if not played or int(played) != n - 1:
            return False
    return True


def strip_contacts(obj):
    if isinstance(obj, dict):
        return {k: strip_contacts(v) for k, v in obj.items() if not CONTACT_RE.search(k)}
    if isinstance(obj, list):
        return [strip_contacts(v) for v in obj]
    return obj


# Klíče, ve kterých může být datum narození
BIRTH_RE = re.compile(r"(birth|narozen|dob$)", re.IGNORECASE)
# Další osobní údaje, které se u hráčů nikdy neukládají
PLAYER_DROP_RE = re.compile(
    r"(rodn|ssn|personal|passport|photo|foto|avatar|image|insurance|pojist|"
    r"citizen|obcan|idnp|^pid$|veto|^userId$|^gender$|^nationality$)",
    re.IGNORECASE,
)


def find_players(obj):
    """Najde seznam hráčů pod klíčem 'players' (kdekoli v odpovědi)."""
    if isinstance(obj, dict):
        if isinstance(obj.get("players"), list):
            return obj["players"]
        for v in obj.values():
            found = find_players(v)
            if found:
                return found
    elif isinstance(obj, list):
        for v in obj:
            found = find_players(v)
            if found:
                return found
    return []


def birth_year_month(value):
    """Z data narození vrátí (rok, měsíc); den zahodí."""
    if not isinstance(value, str):
        return None
    m = re.match(r"\s*(\d{4})-(\d{1,2})", value) or None
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.match(r"\s*\d{1,2}\.\s*(\d{1,2})\.\s*(\d{4})", value)
    if m:
        return int(m.group(2)), int(m.group(1))
    return None


def clean_player(player):
    """Zahodí kontakty a osobní údaje; datum narození nahradí birthYear a birthMonth."""
    if not isinstance(player, dict):
        return {}
    out = {}
    for k, v in player.items():
        if BIRTH_RE.search(k):
            ym = birth_year_month(v)
            if ym:
                out["birthYear"], out["birthMonth"] = ym
        elif not CONTACT_RE.search(k) and not PLAYER_DROP_RE.search(k):
            out[k] = strip_contacts(v)
    return out


def login():
    """Přihlásí se do API a vrátí token (jen v paměti)."""
    username = os.environ.get("API_USERNAME")
    password = os.environ.get("API_PASSWORD")
    if not username or not password:
        die("chybí API_USERNAME nebo API_PASSWORD")

    token = extract_token(request(f"{BASE}/auth/login", {"login": username, "password": password}))
    if not token:
        die("v odpovědi na přihlášení nebyl nalezen token")
    print(f"::add-mask::{token}")  # pojistka: GitHub Actions token v logu zamaskuje
    return token


def main():
    fetch_season(SEASON, OUT, login())


def fetch_season(season, out, token, exclude_ids=()):
    """Stáhne data týmů klubu pro danou sezónu a uloží je do souboru out.

    exclude_ids: ID týmů, které se do výstupu nezahrnou (např. soutěže, které se nakonec nehrály).
    """
    query = urllib.parse.urlencode({"season": season, "clubId": CLUB_ID})
    data = strip_contacts(request(f"{BASE}/team?{query}", token=token))
    if exclude_ids and isinstance(data.get("collection"), list):
        data["collection"] = [t for t in data["collection"] if t.get("id") not in exclude_ids]

    # Pro každý tým stáhne soutěže z leagueGroups[].competitionId (každé ID se stahuje jen jednou)
    cache = {}
    group_cache = {}
    groups_by_comp = {}
    sb_cache = {}
    sc_cache = {}
    rounds_cache = {}
    today = datetime.now(ZoneInfo("Europe/Prague")).date().isoformat()

    # Názvy týmů ze zápasů kol uložené při minulém stažení ({competitionId: {teamId: název}})
    old_names = {}
    if out.exists():
        try:
            for t in json.loads(out.read_text(encoding="utf-8")).get("collection") or []:
                for g in t.get("leagueGroups") or []:
                    if isinstance(g.get("teamNames"), dict) and g.get("competitionId") is not None:
                        old_names.setdefault(g["competitionId"], {}).update(g["teamNames"])
        except (ValueError, AttributeError):
            old_names = {}

    def comp_groups(cid):
        if cid not in groups_by_comp:
            groups_by_comp[cid] = fetch_groups(cid, token) if cid is not None else []
        return groups_by_comp[cid]

    def get_scoreboard(gid):
        if gid not in sb_cache:
            sb = request(f"{BASE}/group/{gid}/scoreboard", token=token, soft=True)
            sb_cache[gid] = strip_contacts(sb) if sb is not None else None
        return sb_cache[gid]

    def get_schedule(gid):
        if gid not in sc_cache:
            sc = request(f"{BASE}/match/{gid}/schedule", token=token, soft=True)
            sc_cache[gid] = strip_contacts(sc) if sc is not None else None
        return sc_cache[gid]

    def round_places(cid):
        """({teamId: {kolo: "A1"}}, [kola, ve kterých mají všechny skupiny odehrané všechny zápasy],
        {teamId: název týmu ze zápasů kol})."""
        if cid not in rounds_cache:
            places = {}
            complete = {}
            names = {}
            rounds = []
            for g in comp_groups(cid):
                parsed = parse_round(group_name(g))
                if parsed and g.get("id") is not None:
                    rounds.append((parsed, g))
            # Postupně podle kol, aby u názvů týmů vyhrál název z posledního kola
            rounds.sort(key=lambda x: x[0])
            # Názvy týmů z minulého stažení se použijí znovu; rozpis zápasů skupiny
            # se stahuje jen tehdy, když v ní je tým, jehož název ještě neznáme
            names.update(old_names.get(cid, {}))
            for (rnd, letter), g in rounds:
                if not group_started(g, today):
                    complete[rnd] = False
                    continue
                sb = get_scoreboard(g["id"])
                complete[rnd] = complete.get(rnd, True) and scoreboard_complete(sb)
                group_places = scoreboard_places(sb)
                for tid, pos in group_places.items():
                    places.setdefault(str(tid), {})[str(rnd)] = f"{letter}{pos}"
                if any(str(tid) not in names for tid in group_places):
                    names.update(schedule_names(get_schedule(g["id"])))
            rounds_cache[cid] = (places, sorted(r for r, ok in complete.items() if ok), names)
        return rounds_cache[cid]

    for team in data.get("collection", []):
        ids = []
        for group in team.get("leagueGroups", []):
            cid = group.get("competitionId")
            if cid is not None and cid not in ids:
                ids.append(cid)
        competitions = []
        for cid in ids:
            if cid not in cache:
                cache[cid] = strip_contacts(
                    request(f"{BASE}/competition?{urllib.parse.urlencode({'competitionId': cid})}",
                            token=token))
            competitions.append(cache[cid])
        team["competitions"] = competitions

        # Soupiska: jen hráči, z data narození zůstane pouze rok a měsíc
        roster = request(f"{BASE}/team/{team['id']}/with-roster", token=token)
        team["players"] = [clean_player(p) for p in find_players(roster)]

        # Tabulka a rozpis zápasů každé skupiny (každé groupId se stahuje jen jednou)
        for group in team.get("leagueGroups", []):
            gid = group.get("groupId")
            if gid is None:
                continue
            if gid not in group_cache:
                sb = get_scoreboard(gid)
                sc = get_schedule(gid)
                # pořadatel = 'header' skupiny; skupiny se hledají v /group/{competitionId}
                cid = group.get("competitionId")
                header = next((g.get("header") for g in comp_groups(cid) if g.get("id") == gid), None)
                group_cache[gid] = {
                    "scoreboard": sb,
                    "schedule": sc,
                    # 'header' skupiny z /group/{competitionId}?count=500
                    "poradatel": strip_contacts(header) if header is not None else None,
                }
            group.update(group_cache[gid])

        # Hlavní (souhrnná) tabulka soutěže hrané na turnaje: skupina, která není kolem,
        # s nejvíce týmy. Dostane umístění týmů v jednotlivých kolech (např. {"1": "D1", "2": "C4"}).
        main_groups = [g for g in team.get("leagueGroups", [])
                       if not parse_round(g.get("groupName")) and g.get("competitionId") is not None
                       and not is_excluded(g.get("groupName")) and not is_excluded(g.get("competitionName"))]
        if main_groups:
            main = max(main_groups, key=lambda g: len((g.get("scoreboard") or {}).get("rows") or []))
            places, complete, names = round_places(main["competitionId"])
            if places:
                main["roundPlaces"] = places
                # Kola s kompletně odehranými skupinami – web je může přičíst do tabulky dřív než CVF
                main["roundsComplete"] = complete
            if names:
                # Názvy týmů ze zápasů kol – hlavní tabulka nemá vlastní zápasy
                main["teamNames"] = names

    # Čas aktualizace se zapisuje jen při skutečné změně dat (jinak by se commitovalo každou hodinu)
    old = {}
    if out.exists():
        try:
            old = json.loads(out.read_text(encoding="utf-8"))
        except ValueError:
            old = {}
    old_updated = old.pop("updated", None)
    if old_updated and old == data:
        print(f"{out.name}: beze změny, nic se neukládá")
        return
    data["updated"] = datetime.now(ZoneInfo("Europe/Prague")).isoformat(timespec="minutes")
    new = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    out.write_text(new, encoding="utf-8")
    print(f"Uloženo do {out.name}")


if __name__ == "__main__":
    main()



