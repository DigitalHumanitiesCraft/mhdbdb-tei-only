"""Nimmt den conversionTools-Tokenexport (`txtLc`) nach `sources/linecode-export/` auf.

    python scripts/ingest/legacy-sources/05-import-txtlc-export.py <EXPORT.zip> <INVENTAR.zip> <REPO>

EXPORT.zip ist das Paket, das KZW am 15.12.2026 geschickt hat
(`txtLc-export-666-2026-12-15.zip`: `txtLc/<SIGLE>.txt`, `manifest-sha256.csv`,
`README.txt`). INVENTAR.zip ist ihre Bestandsaufnahme vom selben Tag
(`linecode-inventory-2026-12-15.zip`), aus deren `source-files.csv` die
Abgleichszahlen gegen das TEI stammen.

Harte Fehler statt stillem Ueberspringen:
- eine Datei im Export ohne Zeile im Paket-Manifest, oder umgekehrt,
- Groesse oder sha256 weicht vom Paket-Manifest oder vom Inventar ab,
- eine Sigle ohne `tei/<SIGLE>.tei.xml`,
- eine zurueckgehaltene Sigle, die im Export gar nicht vorkommt,
- eine Datei in `sources/linecode-export/`, die nicht aus diesem Lauf stammt.

Zurueckgehalten werden MAI und NEI: beide tragen im TEI-Header
`<ab type="display" n="no-print"/>`, und ob ihre Quelldatei ins oeffentliche
Repo darf, hat KZW noch nicht entschieden (README.txt im Paket).

Kopiert wird byte-identisch, Zeilenenden inklusive (`sources/.gitattributes`
setzt `linecode-export/** -text`). Nur Python-Standardbibliothek.
"""
import csv
import hashlib
import io
import sys
import zipfile
from pathlib import Path

ZURUECKGEHALTEN = {
    "MAI": "no-print im TEI-Header, Entscheidung KZW offen",
    "NEI": "no-print im TEI-Header, Entscheidung KZW offen",
}
PRAEFIX = "txtLc/"
INVENTAR_CSV = "linecode-inventory-2026-12-15/source-files.csv"


def fehler(text):
    raise SystemExit(f"FEHLER: {text}")


def csv_aus_zip(z, name):
    return list(csv.DictReader(io.StringIO(z.read(name).decode("utf-8-sig"))))


def main(export_zip, inventar_zip, repo):
    ex = zipfile.ZipFile(export_zip)
    inv = zipfile.ZipFile(inventar_zip)

    paket = {r["file"]: r for r in csv_aus_zip(ex, "manifest-sha256.csv")}
    inventar = {r["sigle"]: r for r in csv_aus_zip(inv, INVENTAR_CSV)
                if r["collection"] == "token_export"}

    dateien = {}
    for info in ex.infolist():
        if info.is_dir() or not info.filename.startswith(PRAEFIX):
            continue
        name = info.filename[len(PRAEFIX):]
        if "/" in name or not name.endswith(".txt"):
            fehler(f"unerwarteter Eintrag im Export: {info.filename}")
        dateien[name] = ex.read(info)

    # Paket-Manifest: Schluessel koennen mit oder ohne txtLc/ stehen
    paket = {k[len(PRAEFIX):] if k.startswith(PRAEFIX) else k: v for k, v in paket.items()}
    nur_paket = sorted(set(paket) - set(dateien))
    nur_export = sorted(set(dateien) - set(paket))
    if nur_paket or nur_export:
        fehler(f"Paket-Manifest und Dateien passen nicht: nur Manifest {nur_paket[:5]}, "
               f"nur Dateien {nur_export[:5]}")

    for s in ZURUECKGEHALTEN:
        if f"{s}.txt" not in dateien:
            fehler(f"zurueckgehaltene Sigle {s} fehlt im Export")

    ziel = repo / "sources" / "linecode-export"
    ziel.mkdir(parents=True, exist_ok=True)
    fremd = sorted(p.name for p in ziel.iterdir()
                   if p.name != "README.md" and p.name not in dateien)
    if fremd:
        fehler(f"Dateien in {ziel} stammen nicht aus dem Export: {fremd[:5]}")

    zeilen = []
    for name in sorted(dateien):
        daten = dateien[name]
        sigle = name[:-4]
        sha = hashlib.sha256(daten).hexdigest()
        p = paket[name]
        if int(p["bytes"]) != len(daten) or p["sha256"].lower() != sha:
            fehler(f"{name}: weicht vom Paket-Manifest ab")
        if sigle not in inventar:
            fehler(f"{name}: Sigle fehlt im Inventar")
        iv = inventar[sigle]
        if iv["sha256"].lower() != sha or int(iv["bytes"]) != len(daten):
            fehler(f"{name}: weicht vom Inventar ab")
        if iv["header_sigle_matches"] != "True":
            fehler(f"{name}: Sigle im Dateikopf passt laut Inventar nicht zum Dateinamen")
        if not (repo / "tei" / f"{sigle}.tei.xml").is_file():
            fehler(f"{name}: tei/{sigle}.tei.xml fehlt")
        if sigle in ZURUECKGEHALTEN:
            pfad = ziel / name
            if pfad.exists():
                fehler(f"{name} ist zurueckgehalten, liegt aber in {ziel}")
            continue
        (ziel / name).write_bytes(daten)
        zeilen.append({
            "datei": name,
            "sigle": sigle,
            "bytes": len(daten),
            "sha256": sha,
            "crlf": "ja" if b"\r\n" in daten else "nein",
            "auch_in_linecode_manifest": "ja" if iv["in_github_manifest"] == "True" else "nein",
            "codes_quelle": iv["distinct_codes"],
            "codes_tei": iv["tei_distinct_codes"],
            "codes_gemeinsam": iv["matching_codes"],
        })

    for z in zeilen:
        if (ziel / z["datei"]).read_bytes() != dateien[z["datei"]]:
            fehler(f"{z['datei']}: nach dem Schreiben nicht byte-gleich")

    out = repo / "sources" / "linecode-export-manifest.csv"
    with out.open("w", encoding="utf-8", newline="\n") as fh:
        w = csv.DictWriter(fh, fieldnames=list(zeilen[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(zeilen)

    auch = sum(z["auch_in_linecode_manifest"] == "ja" for z in zeilen)
    print(f"Export: {len(dateien)} Dateien, aufgenommen {len(zeilen)}, "
          f"zurueckgehalten {len(ZURUECKGEHALTEN)} ({', '.join(sorted(ZURUECKGEHALTEN))})")
    print(f"Bytes aufgenommen: {sum(z['bytes'] for z in zeilen)} ({len(zeilen)} Dateien)")
    print(f"Sigle auch in linecode-manifest.csv: {auch} von {len(zeilen)}, "
          f"neu {len(zeilen) - auch} von {len(zeilen)}")
    print(f"CRLF: {sum(z['crlf'] == 'ja' for z in zeilen)} von {len(zeilen)}")
    print(f"{out.relative_to(repo)}: {len(zeilen)} Zeilen")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
