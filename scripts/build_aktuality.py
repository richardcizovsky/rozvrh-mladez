#!/usr/bin/env python3
"""Sestaví sokol/aktuality.json (seznam aktualit) ze souborů sokol/aktuality/*.json.

Jednotlivé aktuality vytváří editor (Decap CMS, /admin/). Tento skript spouští
workflow .github/workflows/aktuality.yml po každé změně ve složce sokol/aktuality/.
Zároveň smaže obrázky v sokol/img/aktuality/, na které už žádná aktualita
neodkazuje (Decap je při smazání aktuality nechává v repu).
Bez externích závislostí.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "sokol" / "aktuality"
OUT = ROOT / "sokol" / "aktuality.json"
IMG = ROOT / "sokol" / "img" / "aktuality"
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def smazat_osirele_obrazky():
    """Smaže obrázky, jejichž název se nevyskytuje v žádném souboru aktuality."""
    soubory = list(SRC.glob("*.json"))
    if not soubory or not IMG.is_dir():
        return
    texty = "\n".join(f.read_text(encoding="utf-8", errors="replace") for f in soubory)
    for obr in sorted(IMG.iterdir()):
        if obr.is_file() and not obr.name.startswith(".") and f"/{obr.name}" not in texty:
            obr.unlink()
            print(f"Smazán nepoužívaný obrázek {obr.relative_to(ROOT)}")


def main():
    smazat_osirele_obrazky()
    aktuality = []
    for f in sorted(SRC.glob("*.json")):
        if not ID_RE.match(f.stem):
            print(f"Přeskakuji {f.name}: neplatný název souboru", file=sys.stderr)
            continue
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            print(f"Přeskakuji {f.name}: {e}", file=sys.stderr)
            continue
        nadpis = str(data.get("nadpis") or "").strip()
        datum = str(data.get("datum") or "").strip()[:10]
        if not nadpis or not re.match(r"^\d{4}-\d{2}-\d{2}$", datum):
            print(f"Přeskakuji {f.name}: chybí nadpis nebo datum", file=sys.stderr)
            continue
        aktuality.append({
            "id": f.stem,
            "nadpis": nadpis,
            "datum": datum,
            "autor": str(data.get("autor") or "").strip(),
            "perex": str(data.get("perex") or "").strip(),
            "obrazek": str(data.get("obrazek") or "").strip(),
            # Text je v seznamu kvůli zobrazení celé aktuality na úvodní stránce (jako na původním webu)
            "text": str(data.get("text") or "").strip(),
        })
    aktuality.sort(key=lambda a: (a["datum"], a["id"]), reverse=True)

    new = json.dumps({"aktuality": aktuality}, ensure_ascii=False, indent=2) + "\n"
    old = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
    if new == old:
        print("Beze změny")
        return
    OUT.write_text(new, encoding="utf-8")
    print(f"Zapsáno {len(aktuality)} aktualit do {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
