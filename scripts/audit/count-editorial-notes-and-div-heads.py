#!/usr/bin/env python3
"""Zahlen hinter den zwei Reader-Änderungen aus #250 messen und reproduzierbar halten.

Beide Änderungen hängen an Korpuseigenschaften, die sich mit jedem Ingest
verschieben. Die Zahlen stehen deshalb nicht nur als Kommentar im Code, sondern
kommen von hier.

TEIL A, Abschnitt „Editorische Eingriffe" im Metadatenpanel
-----------------------------------------------------------
Alle 667 Header führen ein <editorialDecl>, der Inhalt ist aber gemischt: die
Mehrheit der direkten <p>-Kinder erklärt nur, wie lokale Dateireferenzen im
Repository aufzulösen sind, je einmal deutsch und englisch. Das ist eine Aussage
über das Repository, nicht über den Text, und gehört nicht in die Leseansicht.

Strukturell allein ist das nicht trennbar (FR1-FR3 tragen ihre
Divergenz-Hinweise ebenfalls als direkte <p xml:lang="de">), deshalb der
Präfix-Test. Er greift nur am Absatzanfang, damit WZB seinen Mischabsatz behält.

Parität zu assets/js/rendering/tei-text-reader.js:

  EDITORIAL_DECL_BOILERPLATE_PREFIXES  -> Modulkonstante
  extractMetadata(), Schritt 1c
      querySelectorAll('editorialDecl p')  = alle Nachfahren, auch die in
                                             <normalization>
      verworfen wird: leerer Text, @xml:lang="en", Präfix-Treffer

TEIL B, Label über einer eigenen <head>-Überschrift
---------------------------------------------------
Seit #236 trägt jeder Frauenlob-Ton ein <head>; darüber stand weiterhin das
synthetische „Lied 5". Die naheliegende Lösung, das Label zu unterdrücken, wäre
falsch: dieses Skript zählt, in wie vielen Fällen der <head> die Nummer aus @n
mitführt. Solange das nirgends zutrifft, ist das Label die einzige sichtbare
Zählung des Abschnitts.

Parität zu assets/js/rendering/tei-text-reader.js:

  divHasOwnHead(div)      nur DIREKTE <head>-Kinder
  divLabels               die sieben typisierten divs mit Label

TEIL C, <head> als erstes Element-Kind
--------------------------------------
Das CSS zieht die Überschrift per Nachbarselektor an ihr Label
(.tei-div-header-above-head + .section-head). Der greift nur, wenn der <head>
als erstes Kind gerendert wird und das h3 damit direkt auf das Label folgt.
Teil C misst, für wie viele der Teil-B-Fälle das gilt.

TEIL D, <w> in einer Note, die der Reader samt Kindern ueberspringt
-------------------------------------------------------------------
Seit #760 gibt der Reader fuer <note type="transcription"> und
<note type="editorial"> '' zurueck, seit #139 auch fuer editorial-de und
editorial-en (CoReMA). Python (extract_word_data) und KWIC zaehlen
dagegen jedes <w> mit @lemmaRef und Text im <body> als Position, und KWIC
zeigt auch ein <w> ohne @lemmaRef im Kontext: stuende ein annotiertes <w> in so
einer Note, verschoeben sich alle Reader-Positionen dahinter still, ein
unannotiertes stuende im KWIC-Kontext und fehlte in der Leseansicht. Teil D
misst Notes, Dateien und jedes <w> darin (auch tief verschachtelt, mit oder
ohne @lemmaRef). Die <w>-Zahl muss 0 sein, check-measured-counts.py wird sonst
rot.

Parität zu assets/js/rendering/tei-text-reader.js:

  SKIPPED_NOTE_TYPES      -> extractAndFormatBody, case 'note'
                             (noteType === 'transcription' || 'editorial' ||
                             'editorial-de' || 'editorial-en')
  Python-Seite            -> extract_word_data in scripts/build-corpus-index.py
                             (jedes <w> mit @lemmaRef und Text im <body>)
  KWIC-Seite              -> collectPositionTokens in kwic-service.js
                             (Position wie Python, Kontext auch ohne @lemmaRef)

Usage:
    python scripts/audit/count-editorial-notes-and-div-heads.py
    python scripts/audit/count-editorial-notes-and-div-heads.py --text FR3
    python scripts/audit/count-editorial-notes-and-div-heads.py --json   # Teil B und C
"""
import argparse
import glob
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from lxml import etree

TEI = 'http://www.tei-c.org/ns/1.0'
XML_LANG = '{http://www.w3.org/XML/1998/namespace}lang'
XML_ID = '{http://www.w3.org/XML/1998/namespace}id'

# Parität: extractAndFormatBody in tei-text-reader.js, case 'note'
# (noteType === einer dieser Typen -> '')
SKIPPED_NOTE_TYPES = ('transcription', 'editorial', 'editorial-de', 'editorial-en')

# Parität: EDITORIAL_DECL_BOILERPLATE_PREFIXES in tei-text-reader.js
BOILERPLATE_PREFIXES = ('Lokale Dateireferenzen', 'Local file references')

# Parität: divLabels in tei-text-reader.js, case 'div'
DIV_LABELS = {
    'song': 'Lied', 'chapter': 'Kapitel', 'recipe': 'Rezept',
    'number': 'Nr.', 'section': 'Abschnitt',
    'colophon': 'Kolophon', 'parallel': 'Parallelüberlieferung',
}


def normalize(el):
    """Textinhalt wie textContent.replace(/\\s+/g,' ').trim() im Browser."""
    return ' '.join(''.join(el.itertext()).split())


def editorial_notes(tree):
    """Absätze des editorialDecl in drei Gruppen, in Dokumentreihenfolge.

    Die dritte Gruppe ist die interessante: englischsprachige Absätze, die NICHT
    das Boilerplate sind. Der Reader verwirft sie, weil die Oberfläche deutsch
    ist. Solange die Gruppe leer bleibt, kostet das keine inhaltliche Angabe;
    füllt sie sich, ist die Sprachregel zu überdenken. Ohne diese Trennung
    verschwände der Fall in einer Sammelzahl.
    """
    decl = tree.find(f'.//{{{TEI}}}editorialDecl')
    if decl is None:
        return [], [], []
    kept, boilerplate, english_only = [], [], []
    for p in decl.iter(f'{{{TEI}}}p'):
        text = normalize(p)
        if not text:
            continue
        if text.startswith(BOILERPLATE_PREFIXES):
            boilerplate.append(text)
        elif p.get(XML_LANG) == 'en':
            english_only.append(text)
        else:
            kept.append(text)
    return kept, boilerplate, english_only


def labelled_divs_with_head(tree):
    """(div_type, @n, head_text, head_ist_erstes_kind) je typisiertem div mit eigenem <head>."""
    out = []
    for div in tree.iter(f'{{{TEI}}}div'):
        div_type = div.get('type', '')
        if div_type not in DIV_LABELS:
            continue
        heads = [c for c in div if c.tag == f'{{{TEI}}}head']
        if not heads:
            continue
        children = [c for c in div if isinstance(c.tag, str)]
        out.append((
            div_type,
            (div.get('n') or '').strip(),
            ' '.join(normalize(h) for h in heads),
            bool(children) and children[0].tag == f'{{{TEI}}}head',
        ))
    return out


def sigle_of(f):
    return Path(f).name.split('.')[0]


def div_heads_of(tree):
    """Teil B und C fuer einen Text: (typisierte divs, je Typ; divs mit <head>)."""
    labelled = Counter(div.get('type') for div in tree.iter(f'{{{TEI}}}div')
                       if div.get('type', '') in DIV_LABELS)
    return labelled, labelled_divs_with_head(tree)


def measure_div_heads(files):
    """Teil B und C ueber die Dateien, ohne Ausgabe.

    Eine Stelle fuer den Report und fuer --json; Teil A (editorialDecl) gehoert
    nicht dazu, weil keine der gegateten Fundstellen eine Zahl daraus fuehrt.
    """
    return summarize_div_heads((sigle_of(f), div_heads_of(etree.parse(f))) for f in files)


def summarize_div_heads(per_text):
    """Korpuszahlen aus Paaren (Sigle, div_heads_of(tree)), in Dateireihenfolge.

    Die Reihenfolge entscheidet bei Gleichstand in 'top_texts'.
    """
    per_type = defaultdict(Counter)
    texts = Counter()
    total_labelled = Counter()
    first_child = Counter()
    for sig, (labelled, with_head) in per_text:
        total_labelled.update(labelled)
        for div_type, n, head, is_first in with_head:
            texts[sig] += 1
            first_child[is_first] += 1
            if not n:
                per_type[div_type]['ohne @n'] += 1
            elif n in head:
                per_type[div_type]['@n im head enthalten'] += 1
            else:
                per_type[div_type]['@n fehlt im head'] += 1

    return {
        'with_head': sum(sum(c.values()) for c in per_type.values()),
        'labelled_total': sum(total_labelled.values()),
        'total_labelled': dict(total_labelled),
        'texts_with_head': len(texts),
        'per_type': {t: dict(c) for t, c in per_type.items()},
        'carries': sum(c['@n im head enthalten'] for c in per_type.values()),
        'has_n': sum(sum(c.values()) - c['ohne @n'] for c in per_type.values()),
        'first_child_true': first_child[True],
        'first_child_false': first_child[False],
        'top_texts': texts.most_common(8),
    }


def skipped_notes_of(tree):
    """Teil D fuer einen Text: (uebersprungene Notes, xml:id der <w> darin).

    <w> werden je Datei als Menge gezaehlt, damit ein <w> in zwei
    verschachtelten Notes nur einmal zaehlt.
    """
    notes = 0
    ws = {}
    for body in tree.iter(f'{{{TEI}}}body'):
        for note in body.iter(f'{{{TEI}}}note'):
            if note.get('type') not in SKIPPED_NOTE_TYPES:
                continue
            notes += 1
            for w in note.iter(f'{{{TEI}}}w'):
                ws[w] = w.get(XML_ID) or '(ohne xml:id)'
    return notes, list(ws.values())


def measure_skipped_notes(files):
    """Teil D: Notes, die der Reader ueberspringt, und <w> darin."""
    return summarize_skipped_notes(
        (sigle_of(f), skipped_notes_of(etree.parse(f))) for f in files)


def summarize_skipped_notes(per_text):
    """Korpuszahlen aus Paaren (Sigle, skipped_notes_of(tree)), in Dateireihenfolge.

    'skipped_note_w_where' nennt Datei und xml:id.
    """
    notes = 0
    note_files = set()
    w_where = []
    for sig, (n, xids) in per_text:
        notes += n
        if n:
            note_files.add(sig)
        w_where.extend((sig, xid) for xid in xids)
    return {
        'skipped_notes': notes,
        'skipped_note_files': len(note_files),
        'skipped_note_w': len(w_where),
        'skipped_note_w_where': w_where,
    }


def corpus_file_list(corpus='tei'):
    files = sorted(glob.glob(str(Path(corpus) / '*.tei.xml')))
    if not files:
        sys.exit(f'Keine TEI-Dateien in {corpus}/')
    return files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--text', help='eine Sigle im Detail')
    ap.add_argument('--corpus', default='tei', help='Korpusverzeichnis')
    ap.add_argument('--json', action='store_true',
                    help='nur Teil B und C, maschinenlesbar')
    args = ap.parse_args()
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')

    files = corpus_file_list(args.corpus)
    if args.json:
        if args.text:
            sys.exit('--json und --text schliessen sich aus')
        print(json.dumps(measure_div_heads(files), ensure_ascii=False,
                         indent=2, sort_keys=True))
        return

    if args.text:
        path = Path(args.corpus) / f'{args.text}.tei.xml'
        if not path.exists():
            sys.exit(f'{path} gibt es nicht')
        tree = etree.parse(str(path))
        kept, boilerplate, english_only = editorial_notes(tree)
        print(f'{args.text}: {len(kept)} Absätze im Abschnitt, '
              f'{len(boilerplate)} Boilerplate, {len(english_only)} nur englisch\n')
        for note in kept:
            print(f'  + {note}')
        for note in boilerplate:
            print(f'  - [Boilerplate] {note[:90]}')
        for note in english_only:
            print(f'  - [englisch] {note[:90]}')
        divs = labelled_divs_with_head(tree)
        print(f'\n{len(divs)} typisierte div mit eigenem <head>:')
        for div_type, n, head, first in divs[:20]:
            flag = '' if first else '   (head nicht erstes Kind)'
            print(f'  {div_type} n={n!r}: {head[:70]!r}{flag}')
        return

    # --- Teil A ---
    dist = Counter()
    empty = []
    boilerplate_total = 0
    english_total = []
    for f in files:
        kept, boilerplate, english_only = editorial_notes(etree.parse(f))
        dist[len(kept)] += 1
        boilerplate_total += len(boilerplate)
        sig = Path(f).name.split('.')[0]
        english_total.extend((sig, text) for text in english_only)
        if not kept:
            empty.append(sig)
    print(f'TEIL A: editorialDecl in {len(files)} Texten')
    print(f'  verworfenes Boilerplate: {boilerplate_total}')
    print(f'  verworfen, weil nur englisch und KEIN Boilerplate: {len(english_total)}')
    for sig, text in english_total[:5]:
        print(f'      {sig}: {text[:90]}')
    if english_total:
        print('      -> die Sprachregel kostet hier inhaltliche Angaben, bitte pruefen')
    print(f'  Texte ohne jeden Absatz danach: {len(empty)}'
          + (f' -> {", ".join(empty)}' if empty else ''))
    print('  Absätze je Text: ' + ', '.join(
        f'{k}: {dist[k]}' for k in sorted(dist)))

    # --- Teil B und C ---
    m = measure_div_heads(files)
    per_type = {t: Counter(c) for t, c in m['per_type'].items()}
    total_labelled = m['total_labelled']
    with_head = m['with_head']
    print(f'\nTEIL B: typisierte div mit eigenem <head>: '
          f'{with_head} von {m["labelled_total"]} in {m["texts_with_head"]} Texten')
    for div_type in sorted(per_type):
        counts = per_type[div_type]
        print(f'  {div_type:9s} {sum(counts.values()):5d} von {total_labelled[div_type]:5d}'
              f'   ' + ', '.join(f'{k}: {v}' for k, v in counts.most_common()))
    carries = m['carries']
    has_n = m['has_n']
    print(f'  davon mit @n: {has_n}, und in {carries} Fällen steht die Nummer im <head>')
    if carries == 0:
        print('  -> Label unterdrücken würde die einzige sichtbare Zählung entfernen')
    print(f'\nTEIL C: <head> ist erstes Element-Kind: '
          f'{m["first_child_true"]} von {with_head} '
          f'(Nachbarselektor im CSS greift), sonst {m["first_child_false"]}')
    print('  Top-Texte: ' + ', '.join(f'{s} {c}' for s, c in m['top_texts']))

    # --- Teil D ---
    d = measure_skipped_notes(files)
    print(f'\nTEIL D: uebersprungene Notes ({", ".join(SKIPPED_NOTE_TYPES)}): '
          f'{d["skipped_notes"]} in {d["skipped_note_files"]} Dateien, '
          f'{d["skipped_note_w"]} <w> darin')
    for sig, xid in d['skipped_note_w_where']:
        print(f'  {sig}: <w xml:id="{xid}"> in uebersprungener Note')


if __name__ == '__main__':
    main()
