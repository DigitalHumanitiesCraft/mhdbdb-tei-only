#!/usr/bin/env python3
"""Seltenes Gate (#414): gemessene Verszaehlungs- und div-Zahlen gegen ihre
Fundstellen halten, auch in .js-Kommentaren.

Warum ein eigenes Gate neben doc-count-audit.py: die beiden Zaehlskripte
(count-verse-numbering-resets.py, count-editorial-notes-and-div-heads.py)
brauchen jede Korpusdatei ganz geparst, doc-count-audit.py nur die Dateinamen.
In jeden Audit-Lauf passen sie nicht. Das Gate laeuft deshalb woechentlich und bei
Aenderungen unter tei/ (.github/workflows/measured-counts.yml). Seit 22.12.2026
wird jede Datei nur einmal geparst (vorher dreimal), auf mehreren Prozessen
(--jobs): rund 10 s auf acht Prozessen, 122 s mit --jobs 1 (lokal gemessen).

Was es prueft: jede Fundstelle in CLAIMS steht als woertlicher Satz mit
Platzhaltern fuer die gemessenen Zahlen. Das Gate misst, setzt ein, normalisiert
den Text der Datei (Kommentarzeichen und Zeilenumbrueche weg) und verlangt den
Satz darin, mit Zahlengrenze (500 trifft nicht in 1.500). Fehlt er, steht die
Zahl falsch oder der Satz wurde umformuliert: passt der Satz mit beliebigen
Zahlen, meldet das Gate "Zahl weicht ab" mit der gefundenen Stelle, sonst
"Anker nicht gefunden".

Was es NICHT prueft: Zahlen ausserhalb der Liste CLAIMS. Eine neue Fundstelle
gehoert hier eingetragen, sonst ist sie ungegatet (#414). Die Lemma-Gesamtzahlen
in JS-Kommentaren gehoeren nicht hierher, sie sind durch Groessenordnungen
ersetzt (#451).

Dazu eine harte Pruefung ohne Fundstellensatz (Teil D in
count-editorial-notes-and-div-heads.py): steht im Korpus ein <w> in einer Note,
die der Reader ueberspringt (SKIPPED_NOTE_TYPES), wird das Gate rot, mit
Datei und xml:id. Notes- und Dateizahl werden nur ausgegeben. Den Wortlaut der
Reader-Bedingung haelt ein Anker in CLAIMS (Codezeile im Reader) und
check_skipped_types() (liest die Typen aus der Reader-Zeile und vergleicht sie
mit SKIPPED_NOTE_TYPES). Nicht gefangen: eine auskommentierte Zeile und eine
zweite Skip-Bedingung in anderer Schreibweise (gemessen in der Review, 30.11.).

Usage:
    python scripts/audit/check-measured-counts.py            # messen und pruefen
    python scripts/audit/check-measured-counts.py --measured  # nur die Messwerte
    python scripts/audit/check-measured-counts.py --jobs 1    # ohne Prozess-Pool
"""
import argparse
import concurrent.futures
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

from lxml import etree

REPO = Path(__file__).resolve().parents[2]
AUDIT = Path(__file__).resolve().parent

sys.path.insert(0, str(AUDIT.parent))
from corpus_files import corpus_files, default_jobs  # noqa: E402

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ('utf-8', 'utf8'):
    sys.stdout.reconfigure(encoding='utf-8')


def load_module(filename):
    """Ein Zaehlskript aus scripts/audit/ importieren (Bindestriche im Namen)."""
    spec = importlib.util.spec_from_file_location(
        filename.replace('-', '_').removesuffix('.py'), AUDIT / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# Die beiden Zaehlmodule, je Prozess einmal geladen: Funktionen aus
# spec_from_file_location ueberleben keine Prozessgrenze.
_MODS = None


def _worker_init():
    global _MODS
    _MODS = (load_module('count-verse-numbering-resets.py'),
             load_module('count-editorial-notes-and-div-heads.py'))


def _measure_file(job):
    """Eine Datei einmal parsen, alle drei Messungen darauf. Zurueck gehen nur
    Zahlen und Strings: lxml-Objekte ueberleben keine Prozessgrenze."""
    path, with_verse = job
    verse_mod, heads_mod = _MODS
    try:
        tree = etree.parse(path)
    except etree.XMLSyntaxError as e:
        # als ValueError: die lxml-Exception selbst kommt nicht aus dem Pool heraus
        raise ValueError(f'{path} ist nicht wohlgeformt: {e}') from None
    v = verse_mod.analyse_tree(tree, heads_mod.sigle_of(path)) if with_verse else None
    return v, heads_mod.div_heads_of(tree), heads_mod.skipped_notes_of(tree)


def scan(files, verse_files, jobs):
    """{Pfad: Ergebnis}. Die grossen Dateien zuerst: laege eine am Ende der
    Liste, wartete der ganze Lauf auf einen einzelnen Prozess."""
    todo = sorted(files, key=os.path.getsize, reverse=True)
    args = [(f, f in verse_files) for f in todo]
    if jobs <= 1:
        return dict(zip(todo, map(_measure_file, args)))
    with concurrent.futures.ProcessPoolExecutor(max_workers=jobs,
                                                initializer=_worker_init) as pool:
        return dict(zip(todo, pool.map(_measure_file, args, chunksize=1)))


def measure(jobs=1):
    """Alle Messwerte, flach, unter den Namen der Platzhalter.

    Mit jobs > 1 nur aus diesem Skript als Hauptprogramm: ein Worker findet
    _measure_file ueber dessen Pfad wieder.
    """
    os.chdir(REPO)
    _worker_init()
    verse_mod, heads_mod = _MODS
    # Zwei Dateimengen, wie vor dem Umbau: die Verszaehlung ohne die ersetzten
    # Texte (corpus_files), die Kopf- und Notenzaehlung ueber jede Datei in tei/.
    files = heads_mod.corpus_file_list()
    verse_files = [str(f.relative_to(REPO)) for f in corpus_files()]
    fehlend = set(verse_files) - set(files)
    if fehlend:
        sys.exit(f'{len(fehlend)} Korpusdateien fehlen in corpus_file_list(): {sorted(fehlend)[:5]}')
    res = scan(files, set(verse_files), jobs)
    v = verse_mod.summarize([r for r in (res[f][0] for f in verse_files) if r])
    h = heads_mod.summarize_div_heads((heads_mod.sigle_of(f), res[f][1]) for f in files)
    d = heads_mod.summarize_skipped_notes((heads_mod.sigle_of(f), res[f][2]) for f in files)

    m = {
        'divs_total': v['divs_total'],
        'starts_total': v['starts_total'],
        'qualifying_total': v['qualifying_total'],
        'texts_with_qualifying': v['texts_with_qualifying'],
        'rejected_by_b_total': v['rejected_by_b_total'],
        'texts_rejected_by_b': v['texts_rejected_by_b'],
        'extra_total': v['extra_total'],
        'texts_with_extra': v['texts_with_extra'],
        # was Bedingung (b) an unmotivierten Randeinsen verhindert
        'unmotiviert': v['extra_only_a_total'] - v['extra_total'],
        'with_head': h['with_head'],
        'labelled_total': h['labelled_total'],
        'texts_with_head': h['texts_with_head'],
        'has_n': h['has_n'],
        'carries': h['carries'],
        'first_child_true': h['first_child_true'],
        'first_child_false': h['first_child_false'],
        # Teil D: nur ausgegeben, hart geprueft wird allein skipped_note_w == 0
        'skipped_notes': d['skipped_notes'],
        'skipped_note_files': d['skipped_note_files'],
        'skipped_note_w': d['skipped_note_w'],
        'skipped_note_w_where': d['skipped_note_w_where'],
    }
    # Typaufschluesselung der qualifizierenden divs der Verszaehlung
    for key, label in (('v_chapter', 'chapter'), ('v_song', 'song'),
                       ('v_none', '(ohne @type)'), ('v_section', 'section'),
                       ('v_parallel', 'parallel'), ('v_number', 'number')):
        m[key] = v['types'].get(label, 0)
    # Groesste Faelle der zusaetzlichen Randnummern
    for sigle in ('PZ', 'WH', 'FR3', 'CHH', 'TKR', 'HUG'):
        m['x_' + sigle] = v['extra_by_text'].get(sigle, 0)
    # typisierte divs mit eigenem <head>, je Typ, und alle typisierten je Typ
    for t in ('song', 'chapter', 'recipe', 'number', 'section'):
        m['h_' + t] = sum(h['per_type'].get(t, {}).values())
    for t in ('song', 'chapter', 'recipe', 'section', 'number', 'parallel', 'colophon'):
        m['t_' + t] = h['total_labelled'].get(t, 0)
    # typisierte divs ausserhalb dieser sieben Typen (Voraussetzung von "no further types")
    m['t_other'] = h['labelled_total'] - sum(
        m['t_' + t] for t in ('song', 'chapter', 'recipe', 'section', 'number',
                              'parallel', 'colophon'))
    # Spitzentexte der Kopfzaehlung
    tops = dict(h['top_texts'])
    for sigle in ('COR_BS1', 'COR_W1', 'NEI', 'NEIC', 'COR_M11', 'WZB', 'KBL4', 'SUB1'):
        m['top_' + sigle] = tops.get(sigle, 0)
    return m


def fmt(value, style):
    """Tausendertrennung: de = 1.959, en = 1,959, sonst unveraendert."""
    s = f'{value:,}'
    if style == 'de':
        return s.replace(',', '.')
    if style == 'en':
        return s
    return str(value)


FIELD = re.compile(r'\{(\w+)(?::(\w+))?\}')


def render(template, m):
    return FIELD.sub(lambda g: fmt(m[g.group(1)], g.group(2)), template)


def normalize(text, is_js):
    """Kommentarzeichen am Zeilenanfang weg, Whitespace auf ein Leerzeichen."""
    if is_js:
        text = re.sub(r'^[ \t]*(?://|/\*+|\*+/?|\*)[ \t]?', '', text, flags=re.M)
    return ' '.join(text.split())


TR = 'assets/js/rendering/tei-text-reader.js'
FE = 'docs/FEATURES.md'
TM = 'docs/TEI-MODEL.md'
CSS = 'assets/css/korpus.css'

# (Datei, Name, Satz mit Platzhaltern). Satzbau und Zeichensetzung muessen mit
# der Fundstelle uebereinstimmen; Zahlen kommen aus measure().
CLAIMS = [
    # --- assets/js/rendering/tei-text-reader.js, Kommentare ---
    (TR, 'divRestartsNumbering: Reichweite von (b)',
     'Korpusweit hält (b) {qualifying_total:de} divs und verwirft '
     '{rejected_by_b_total:de} strophenlokale in {texts_rejected_by_b} Texten, '
     'was {unmotiviert:de} unmotivierte Randeinsen verhindert'),
    (TR, 'divRestartsNumbering: divs ohne @type',
     '{v_none} der qualifizierenden divs haben gar kein @type'),
    (TR, 'isInNestedParallel: heutiger Stand',
     'heute liefert dasselbe Skript {qualifying_total:de} qualifizierende divs '
     'und {extra_total:de} zusätzliche Randnummern in {texts_with_extra} Texten'),
    (TR, 'isInNestedParallel: Herleitung',
     '2.196 + 42 = {qualifying_total:de}, 2.033 + 40 = {extra_total:de}, '
     '70 + 1 = {texts_with_extra}'),
    (TR, 'isInNestedParallel: Fall FR3 und section',
     'FR3 steht unverändert bei +{x_FR3}, die section-Zahl {v_section} gilt'),
    (TR, 'isInNestedParallel: Nenner der div-Zahl',
     'Der Nenner „{labelled_total:de} typisierte divs'),
    (TR, 'hasOwnHeading: Zähler, Nenner, Texte',
     'Korpusweit betrifft das {with_head:de} der {labelled_total:de} '
     'typisierten divs in {texts_with_head} Texten'),
    (TR, 'hasOwnHeading: Herleitung des Nenners',
     '(4.676 + 467 = 5.143, + 236 = 5.379, + 49 = 5.428, + 969 = {labelled_total:de}'),
    (TR, 'hasOwnHeading: Nummer im head',
     'von diesen {with_head:de} Fällen enthält der <head> die Nummer aus @n nur in {carries}'),
    (TR, 'hasOwnHeading: davon mit @n',
     'und {has_n} davon haben ein @n'),
    (TR, 'Zählungs-Anker: Reichweite und Typen',
     'Reichweite: {qualifying_total:de} divs in {texts_with_qualifying} Texten '
     'erfüllen das Kriterium ({v_chapter:de} chapter, {v_song} song, '
     '{v_none} ohne @type, {v_section} section, {v_parallel} parallel, '
     '{v_number} number); sichtbar werden dadurch {extra_total:de} zusätzliche '
     'Randnummern in {texts_with_extra} Texten.'),
    (TR, 'Zählungs-Anker: größte Fälle',
     'Größter Fall ist PZ mit +{x_PZ}, dann WH +{x_WH}, FR3 +{x_FR3}, '
     'CHH +{x_CHH}, TKR +{x_TKR}, HUG +{x_HUG}'),
    # Teil D: die Codezeile selbst als Anker (keine Zahl); aendert sich der
    # Wortlaut dieser Zeile, wird das Gate rot, bis Teil D nachgezogen ist.
    # Nicht gefangen (weder Anker noch check_skipped_types): die Zeile
    # auskommentiert, weil normalize() Kommentarzeichen am Zeilenanfang
    # streift, und eine zweite Skip-Bedingung in anderer Schreibweise
    # (gemessen in der Review, 30.11.)
    (TR, 'case note: uebersprungene Typen (Teil D)',
     "if (noteType === 'transcription' || noteType === 'editorial' || "
     "noteType === 'editorial-de' || noteType === 'editorial-en') return '';"),

    # --- docs/FEATURES.md ---
    (FE, 'Verse numbering: Grundgesamtheit',
     'Of {divs_total:en} `<div>`s in the corpus {starts_total:en} meet the first '
     'condition, of which **{qualifying_total:en} in {texts_with_qualifying} texts** '
     'qualify ({v_chapter:en} `chapter`, {v_song} `song`, {v_none} without `@type`, '
     '{v_section} `section`, {v_parallel} `parallel`, {v_number} `number`).'),
    (FE, 'Verse numbering: zusätzliche Randnummern',
     'This makes **{extra_total:en} additional margin numbers in '
     '{texts_with_extra} texts** visible.'),
    (FE, 'Verse numbering: größte Fälle',
     'The largest case is PZ (Parzival) with +{x_PZ}, followed by WH (+{x_WH}, '
     'which entered this statistic only with the Willehalm rebuild in #358), '
     'FR3 (+{x_FR3}), CHH (+{x_CHH}), TKR (+{x_TKR}) and HUG (+{x_HUG}, '
     'Julia\'s original case).'),
    (FE, 'Verse numbering: Wirkung von (b)',
     'It discards {rejected_by_b_total:en} `<div>`s in {texts_rejected_by_b} texts '
     'corpus-wide and thereby prevents {unmotiviert:en} unmotivated margin ones.'),
    (FE, 'Section label: Zähler, Nenner, Texte, Typen',
     'This affects {with_head:en} of the {labelled_total:en} typed `<div>`s in '
     '{texts_with_head} texts ({h_song} `song`, {h_chapter} `chapter`, '
     '{h_recipe} `recipe`, {h_number} `number`, {h_section} `section`)'),
    (FE, 'Section label: führende Texte',
     'led by COR_BS1 ({top_COR_BS1}), COR_W1 ({top_COR_W1}), NEI and NEIC '
     '({top_NEI} each), COR_M11 ({top_COR_M11}), WZB ({top_WZB}) and KBL4/SUB1 '
     '({top_KBL4} each)'),
    (FE, 'Section label: Divs mit @n',
     'and {has_n} of the divs have an `@n`'),

    # --- docs/TEI-MODEL.md, Typentabelle und Summe ---
    # --- assets/css/korpus.css, Kommentar am Nachbarselektor ---
    (CSS, 'Nachbarselektor: erstes Kind',
     'Das trifft auf {first_child_true:de} der {with_head:de} Fälle zu; bei den '
     'übrigen {first_child_false} steht ein anderes Element davor'),

    (TM, 'div/@type: song', '| **`song`** | {t_song:en} |'),
    (TM, 'div/@type: chapter', '| **`chapter`** | {t_chapter:en} |'),
    (TM, 'div/@type: recipe', '| **`recipe`** | {t_recipe:en} |'),
    (TM, 'div/@type: section', '| **`section`** | {t_section:en} |'),
    (TM, 'div/@type: number', '| **`number`** | {t_number:en} |'),
    (TM, 'div/@type: parallel', '| **`parallel`** | {t_parallel:en} |'),
    (TM, 'div/@type: colophon', '| **`colophon`** | {t_colophon:en} |'),
    (TM, 'div/@type: Summe',
     '(`div[@type]`, {labelled_total:en} in total, no further types)'),
]


NUM = r'[\d.,]+'


def exact_pattern(want):
    """Der erwartete Satz als Regex; eine Zahl am Rand darf nicht Teil einer
    laengeren sein (500 in 1.500, 15 in 159)."""
    pat = re.escape(want)
    if want[0].isdigit():
        pat = r'(?<![\d.,])' + pat
    if want[-1].isdigit():
        pat += r'(?!\d|[.,]\d)'
    return re.compile(pat)


def loose_pattern(template):
    """Derselbe Satz mit beliebiger Zahl an jedem Platzhalter (Diagnose)."""
    parts = FIELD.split(template)
    # split mit zwei Gruppen: [Text, Name, Stil, Text, Name, Stil, ..., Text]
    pat = ''.join(re.escape(parts[i]) if i % 3 == 0 else (NUM if i % 3 == 1 else '')
                  for i in range(len(parts)))
    return re.compile(pat)


# Die Bedingung des Readers, die eine Note ueberspringt (case 'note').
READER_SKIP = re.compile(
    r"if \((noteType === '[\w-]+'(?: \|\| noteType === '[\w-]+')*)\) return '';")


def check_skipped_types():
    """Teil D haelt SKIPPED_NOTE_TYPES als Abschrift der Reader-Bedingung.
    Hier wird die Bedingung aus dem Reader gelesen und gegen die Konstante
    verglichen; nicht lesbar oder abweichend ist ein Befund."""
    name = 'Teil D: SKIPPED_NOTE_TYPES gegen Reader-Bedingung'
    p = REPO / TR
    if not p.exists():
        return [(TR, name, 'Datei fehlt')]
    hits = READER_SKIP.findall(p.read_text(encoding='utf-8'))
    if len(hits) != 1:
        return [(TR, name,
                 f'erwartet genau eine Zeile "if (noteType === ... ) return \'\';", '
                 f'gefunden {len(hits)}: die Reader-Bedingung wurde umgebaut, '
                 f'Teil D und diese Pruefung muessen nachgezogen werden')]
    reader = set(re.findall(r"noteType === '([\w-]+)'", hits[0]))
    const = set(load_module('count-editorial-notes-and-div-heads.py').SKIPPED_NOTE_TYPES)
    if reader != const:
        return [(TR, name,
                 f'der Reader ueberspringt {sorted(reader)}, SKIPPED_NOTE_TYPES in '
                 f'count-editorial-notes-and-div-heads.py ist {sorted(const)}')]
    return []


def check(m):
    """Liste der Befunde (Datei, Name, Meldung); leer = gruen."""
    problems = []
    # Voraussetzungen von Saetzen, die eine Allaussage tragen
    # Erwartet sind genau sieben Treffer (Substring-Test, textContent wie im
    # Browser): BRE_MSCRM50, section n="7", die Marginalie "7tr" im <head>
    # (#147), und MR1 number n="5" bis "9" und "15", deren <head> mit der
    # Nummer beginnt (#358). Der Kommentar zaehlt sie einzeln auf; die Zahl im
    # Satz prueft der CLAIM oben, die Aufzaehlung nur diese Bedingung.
    if m['carries'] != 7:
        problems.append((TR, 'hasOwnHeading: Nummer im head',
                         f'der Kommentar zaehlt sieben Faelle mit der Nummer im '
                         f'<head> auf (BRE_MSCRM50, sechs in MR1), gemessen sind '
                         f'{m["carries"]}'))
    if m['t_other'] != 0:
        problems.append((TM, 'div/@type: Summe',
                         f'die Tabelle sagt "no further types", gemessen sind '
                         f'{m["t_other"]} typisierte divs anderer Typen'))
    # Teil D (#760): ein <w> in einer Note, die der Reader ueberspringt, verschiebt
    # mit @lemmaRef alle Reader-Positionen dahinter und steht ohne @lemmaRef nur im
    # KWIC-Kontext. Hart: jede Stelle wird einzeln gemeldet, mit oder ohne @lemmaRef.
    # .get, weil --use-measured auch eine aeltere Messdatei lesen kann.
    for sig, xid in m.get('skipped_note_w_where', []):
        problems.append((TR, 'Teil D: <w> in uebersprungener Note',
                         f'{sig}.tei.xml, <w xml:id="{xid}"> steht in einer Note, die '
                         f'der Reader ueberspringt (case \'note\', '
                         f'SKIPPED_NOTE_TYPES); mit @lemmaRef zaehlen Python und KWIC es '
                         f'als Position und die Reader-Positionen dahinter '
                         f'verschieben sich, ohne steht es nur im KWIC-Kontext'))
    if m.get('skipped_note_w', 0) and not m.get('skipped_note_w_where'):
        problems.append((TR, 'Teil D: <w> in uebersprungener Note',
                         f'{m["skipped_note_w"]} <w> in uebersprungenen Notes'))
    problems.extend(check_skipped_types())
    texts = {}
    for path, name, template in CLAIMS:
        if path not in texts:
            p = REPO / path
            if not p.exists():
                texts[path] = None
            else:
                texts[path] = normalize(p.read_text(encoding='utf-8'),
                                        path.endswith('.js'))
        text = texts[path]
        if text is None:
            problems.append((path, name, 'Datei fehlt'))
            continue
        want = render(template, m)
        if exact_pattern(want).search(text):
            continue
        hit = loose_pattern(template).search(text)
        if hit is None:
            problems.append((path, name,
                             f'Anker nicht gefunden (Satz umformuliert?): '
                             f'erwartet "{want}"'))
        else:
            problems.append((path, name,
                             f'Zahl weicht ab:\n        erwartet "{want}"\n'
                             f'        steht     "{hit.group(0)}"'))
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--measured', action='store_true',
                    help='nur die Messwerte als JSON ausgeben')
    ap.add_argument('--use-measured', metavar='JSON',
                    help='Messwerte aus einer frueheren --measured-Ausgabe lesen, '
                         'statt neu zu messen (Mutationsproben)')
    ap.add_argument('--jobs', type=int, default=default_jobs(),
                    help='Prozesse zum Parsen (Default: %(default)s, 1 = ohne Pool)')
    args = ap.parse_args()
    if args.jobs < 1:
        ap.error('--jobs muss mindestens 1 sein')

    if args.use_measured:
        m = json.loads(Path(args.use_measured).read_text(encoding='utf-8'))
    else:
        m = measure(args.jobs)
    if args.measured:
        print(json.dumps(m, ensure_ascii=False, indent=2, sort_keys=True))
        return

    problems = check(m)
    files = sorted({p for p, _, _ in CLAIMS})
    print(f'{len(CLAIMS)} Fundstellen in {len(files)} Dateien gegen den Korpus gehalten '
          f'({", ".join(files)})')
    print(f'Teil D (nur Ausgabe, hart ist allein die <w>-Zahl): '
          f'{m.get("skipped_notes", "?")} uebersprungene Notes in '
          f'{m.get("skipped_note_files", "?")} Dateien, '
          f'{m.get("skipped_note_w", "?")} <w> darin')
    if not problems:
        print('Keine Drift.')
        return
    for path, name, msg in problems:
        print(f'  {path} / {name}: {msg}')
    print()
    print(f'{len(problems)} Fundstellen weichen ab. Die gemessene Zahl gilt; '
          f'Messvorschrift: python scripts/audit/check-measured-counts.py --measured')
    sys.exit(1)


if __name__ == '__main__':
    main()
