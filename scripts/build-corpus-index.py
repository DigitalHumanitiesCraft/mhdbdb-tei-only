#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build Corpus Index

Generates pre-built corpus index from tei/ directory (667 TEI files).
Output: data/corpus-index.json.gz (~3-5 MB compressed)

Index structure (v4.2.0 - DOCUMENT-LEVEL + LINE BOUNDARIES):
{
  "version": "4.2.0",
  "totalTexts": 667,
  "totalLemmata": 45000,
  "texts": [
    {
      "id": "ABG",
      "filename": "ABG.tei.xml",
      "title": "Von der Abgeschiedenheit",
      "author": "Meister Eckhart",
      "authorRef": "#person_445",
      "workRef": "works.xml#work_89",   # verbatim aus msIdentifier/@corresp, mit Datei-Praefix
                                        # (kein "genre" mehr seit 4.2.22: war in allen 667
                                        # Texten leer; die Gattung kommt ueber workRef)
      "wordCount": 1500,
      "words": ["lemma_879", "lemma_123", "lemma_879", ...],  # all lemmatized <w> in <body> (only @lemmaRef-bearing)
      "lemmata": {
        "lemma_879": [0, 2, 15],  # Word positions
        "lemma_123": [1]
      },
      "lineStarts": [0, 8, 15, ...],   # word-index where each <l> starts (#47.3)
      "lineEnds":   [7, 14, 22, ...]   # word-index where each <l> ends (inclusive)
    }
  ],
  "lemmaIndex": {
    "lemma_879": ["ABG", "BRZ", "HZU2"],  # Texts containing this lemma
    "lemma_123": ["ABG"]
  }
}

Notes on lineStarts/lineEnds (added in v4.1.0 for #47.3):
- Same length as the number of <l> elements with at least one indexed word.
- Empty for prose texts without <l> elements (~10% of corpus).
- A lemma occurrence at position P is at Versanfang iff P in lineStarts,
  at Versende iff P in lineEnds.
- Words outside any <l> (e.g. inside <head>, <note>, mid-paragraph <fw>)
  match neither.
"""

import argparse
import concurrent.futures
import json
import gzip
import subprocess
import sys
import time
from pathlib import Path
from collections import defaultdict

# Check dependencies
try:
    from lxml import etree
except ImportError:
    print("❌ ERROR: lxml not installed")
    print("   Install with: pip install lxml")
    sys.exit(1)

# Import our normalizer
sys.path.insert(0, str(Path(__file__).parent))
from mhg_normalizer import normalize_mhg
from tei_namespaces import get_namespaces
# PROJECT_ROOT/TEI_DIR kommen mit, damit TEI_DIR.relative_to(PROJECT_ROOT) in
# check_working_tree() nicht davon abhaengt, ob beide gleich aufgeloest sind.
from corpus_files import ERSETZT, PROJECT_ROOT, TEI_DIR, corpus_files, default_jobs, pruefe_ersetzte

# Paths
DATA_DIR = PROJECT_ROOT / 'data'
OUTPUT_FILE = DATA_DIR / 'corpus-index.json.gz'

# TEI namespace
TEI_NS = {'tei': 'http://www.tei-c.org/ns/1.0'}


def extract_metadata(filepath, tree=None):
    """Extract metadata from TEI file (tree: bereits geparster Baum, sonst wird geparst)."""
    try:
        if tree is None:
            tree = etree.parse(str(filepath))
        ns = get_namespaces(tree)

        # Get sigle from filename or XML
        filename = filepath.name
        sigle = filename.replace('.tei.xml', '')

        # Try to get sigle from idno
        sigle_nodes = tree.xpath('//tei:idno[@type="sigle"]/text()', namespaces=ns)
        if sigle_nodes:
            sigle = sigle_nodes[0].strip()

        # Get title
        # Wie beim Autor unten (#228): itertext() statt text() gegen mixed
        # content, und ' '.join(...split()) gegen die XML-Einrueckung. Sechs
        # Titel trugen einen Umbruch mitten im Wert, sichtbar bis in
        # api/texts/*.json.
        title_nodes = tree.xpath('//tei:titleStmt/tei:title', namespaces=ns)
        title = (' '.join(''.join(title_nodes[0].itertext()).split())
                 if title_nodes else sigle)

        # Get author
        author = ''
        authorRef = ''
        # Der erste Autor ohne @role (Bearbeiter) und ohne ana="rejected"
        # (verworfene Zuschreibung), #452. Umstritten und unsicher
        # zugeschriebene Autoren zaehlen; Status und Beleg kommen ueber
        # workRef aus dem Authority-Index.
        author_nodes = tree.xpath(
            '//tei:titleStmt/tei:author[not(@role) and not(@ana="rejected")]',
            namespaces=ns)
        if author_nodes:
            author_el = author_nodes[0]
            # itertext() statt .text (#228): schema/mhdbdb.rnc erlaubt in
            # titleStmt/author <name>-Kinder. .text laese dann den leeren
            # Textknoten davor und der Index bekaeme einen leeren Autor,
            # genau die Klasse Fehler, die dieser Zweig gerade beseitigt.
            # Heute hat keine der 667 Dateien dort Kindelemente, der Index
            # bleibt also byte-identisch.
            # ' '.join(...split()) statt .strip() (#228): in LUU stand der
            # Autorname ueber zwei eingerueckte Zeilen, .strip() trimmt nur die
            # Raender und liess den Umbruch samt Einrueckung mitten im
            # Namen stehen, in Index und API. In tei/ ist der Fall seit #308
            # geraeumt; authority-files/works.xml traegt ihn weiterhin
            # (Albertanus von Brescia, Z. 14468). XML-Einrueckung ist beliebig,
            # die Normalisierung gehoert deshalb zum Leser, nicht in die
            # Quelldatei.
            author = ' '.join(''.join(author_el.itertext()).split())
            authorRef = author_el.get('ref', '')

        # Get work reference
        workRef = ''
        ms_id_nodes = tree.xpath('//tei:msIdentifier', namespaces=ns)
        if ms_id_nodes:
            workRef = ms_id_nodes[0].get('corresp', '')

        # Kein genre-Feld mehr (4.2.22): term[@type="genre"] kommt im Korpus
        # nicht vor, das Feld war in allen 667 Texten leer und hatte seit #314
        # keinen Leser. Die Gattung eines Werks laeuft ueber work.genres
        # (tei-text-reader.js) und maps.genreToWorks (app.js, genre-tree.js).
        return {
            'id': sigle,
            'filename': filename,
            'title': title,
            'author': author,
            'authorRef': authorRef,
            'workRef': workRef,
        }

    except Exception as e:
        print(f"⚠️  Error extracting metadata from {filepath.name}: {e}")
        return None


def extract_word_data(filepath, text_id, tree=None):
    """
    Extract word data using document-level indexing (v4.1.0).

    Returns: (words_list, lemmata_dict, word_count, line_starts, line_ends)
    where:
      words_list = ["lemma_879", "lemma_123", ...]  # ALL words in <body> in document order
      lemmata_dict = {"lemma_879": [0, 2, 15], ...}
      line_starts = [0, 8, 15, ...]  # word-index where each <l> starts
      line_ends   = [7, 14, 22, ...] # word-index where each <l> ends (inclusive)
    """
    try:
        if tree is None:
            tree = etree.parse(str(filepath))

        # Get body element
        TEI = '{http://www.tei-c.org/ns/1.0}'
        body = tree.find(f'.//{TEI}body')
        if body is None:
            return [], {}, 0, [], []

        words = []  # All lemma IDs in document order
        lemmata = defaultdict(list)
        word_count = 0

        line_starts = []
        line_ends = []
        # Stack tracks <l> nesting depth (in practice always 0 or 1, but defensive)
        # Each frame holds (first_w_idx, last_w_idx) for the currently-open <l>.
        l_stack = []

        # Single-pass iterwalk: start/end events for <w> and <l> together.
        # This avoids lxml's proxy-id instability between separate .iter() calls.
        for event, el in etree.iterwalk(body, events=('start', 'end'),
                                         tag=(f'{TEI}w', f'{TEI}l')):
            tag = el.tag

            if tag == f'{TEI}l':
                if event == 'start':
                    l_stack.append([None, None])  # [first_idx, last_idx]
                else:  # end
                    frame = l_stack.pop()
                    if frame[0] is not None:
                        line_starts.append(frame[0])
                        line_ends.append(frame[1])
                continue

            # tag == <w>, event == 'start' (we ignore <w>-end events)
            if event != 'start':
                continue

            lemma_ref = el.get('lemmaRef')
            if not lemma_ref:
                continue
            text_content = ''.join(el.itertext()).strip()
            if not text_content:
                continue

            # Mehrfach-Referenzen (CONTRACTS §B.1: whitespace-getrennt, z.B.
            # "lexicon.xml#lemma_308 lexicon.xml#lemma_5") pro Fragment
            # auflösen — der alte split('#')[1] erzeugte daraus den defekten
            # Key "lemma_308 lexicon.xml" (#170). words[] behält die ERSTE ID
            # (ein Slot pro Token, Format unverändert); lemmata{} listet die
            # Position unter JEDER referenzierten ID, damit die Index-Suche
            # jedes der Lemmata findet. Heute 0 Mehrfach-Fälle im Korpus:
            # der Rebuild muss byte-identisch bleiben.
            lemma_ids = [
                frag.split('#')[1] if '#' in frag else frag
                for frag in lemma_ref.split()
            ]
            if not lemma_ids:
                continue

            word_idx = len(words)
            words.append(lemma_ids[0])
            for lemma_id in dict.fromkeys(lemma_ids):
                lemmata[lemma_id].append(word_idx)
            word_count += 1

            # If we're inside one or more <l>, update each open frame.
            # (Inner-most <l> defines Versanfang/Versende; outer frames are
            # extremely rare in TEI but cost nothing to track.)
            for frame in l_stack:
                if frame[0] is None:
                    frame[0] = word_idx
                frame[1] = word_idx

        return words, dict(lemmata), word_count, line_starts, line_ends

    except Exception as e:
        print(f"⚠️  Error extracting word data from {filepath.name}: {e}")
        return [], {}, 0, [], []


def process_tei_file(filepath):
    """Process single TEI file and return text data."""
    # Einmal parsen, beide Auszuege lesen denselben Baum. Bis 01.10.2026 parste
    # jede der beiden Funktionen die Datei selbst, also jede Datei zweimal.
    # Ein Parse-Fehler endet wie zuvor: Meldung, Datei uebersprungen.
    try:
        tree = etree.parse(str(filepath))
    except Exception as e:
        print(f"⚠️  Error extracting metadata from {filepath.name}: {e}")
        return None

    # Extract metadata
    metadata = extract_metadata(filepath, tree)
    if not metadata:
        return None

    text_id = metadata['id']

    # Extract full word data + line boundaries (document-level)
    words, lemmata, word_count, line_starts, line_ends = extract_word_data(filepath, text_id, tree)

    # Combine
    text_data = {
        **metadata,
        'wordCount': word_count,
        'words': words,
        'lemmata': lemmata,
        'lineStarts': line_starts,
        'lineEnds': line_ends
    }

    return text_data


def iter_processed(tei_files, jobs):
    """Yield process_tei_file(f) for each f, IN INPUT ORDER (#284).

    Parallelisiert wird ausschliesslich das Parsen. process_tei_file liest genau
    eine Datei und liefert ein reines dict aus JSON-Typen zurueck; lxml-Objekte
    ueberleben eine Prozessgrenze nicht und werden hier auch nicht gebraucht.

    Die Reduktion (texts, lemma_index) bleibt im Elternprozess UND in
    Dateireihenfolge, denn an dieser Reihenfolge haengen die Index-Bytes: die
    Schluessel- und Wertereihenfolge von lemmaIndex ist die Reihenfolge des
    Erstauftretens ueber die sortierte Dateiliste (#125). Deshalb executor.map
    (geordnet) und ausdruecklich NICHT as_completed.

    chunksize=1, weil die Kosten pro Datei ueber Groessenordnungen streuen:
    zwischen wenigen KB und 66 MB (OVG). Statisches Chunking teilt Nachbarn
    derselben sortierten Liste demselben Worker zu und kann damit mehrere
    teure Dateien hintereinander an einem Worker aufhaengen, waehrend die
    anderen leerlaufen. Bei rund einer Viertelsekunde Parse-Zeit pro Datei ist
    der Dispatch-Overhead pro Task dagegen vernachlaessigbar.

    Kein cancel_futures noetig, anders als in extract-variants.py: der von
    map() zurueckgegebene Generator canceled die offenen Futures in seinem
    eigenen finally, sobald er geschlossen wird oder eine Exception
    durchreicht. Der with-Block danach findet nichts mehr zu warten.
    """
    if jobs <= 1:
        yield from map(process_tei_file, tei_files)
        return
    with concurrent.futures.ProcessPoolExecutor(max_workers=jobs) as pool:
        yield from pool.map(process_tei_file, tei_files, chunksize=1)


def build_corpus_index(jobs=1):
    """Build complete corpus index from all TEI files."""
    print("\n🔨 Building corpus index...")
    print(f"TEI directory: {TEI_DIR}")

    # Auswahl und Sortierung liegen in scripts/corpus_files.py (#287), damit
    # extract-variants.py und die audit/-Skripte dieselbe Liste sehen.
    try:
        pruefe_ersetzte()
    except ValueError as e:
        print(f"❌ ERROR: {e}")
        sys.exit(1)
    tei_files = corpus_files()
    total_files = len(tei_files)

    print(f"Found {total_files} TEI files")

    if total_files == 0:
        print("❌ ERROR: No TEI files found!")
        sys.exit(1)

    # Process all files
    texts = []
    lemma_index = defaultdict(list)  # lemma_id -> list of text IDs

    start_time = time.time()
    print(f"Parsing with {jobs} worker process(es)")

    for idx, text_data in enumerate(iter_processed(tei_files, jobs), 1):
        if idx % 10 == 0 or idx == total_files:
            elapsed = time.time() - start_time
            rate = idx / elapsed if elapsed > 0 else 0
            remaining = (total_files - idx) / rate if rate > 0 else 0
            print(f"   Processing {idx}/{total_files} ({rate:.1f} files/sec, ~{remaining:.0f}s remaining)...")

        if not text_data:
            continue

        texts.append(text_data)

        # Build lemma index (reverse index: lemma -> texts)
        for lemma_id in text_data['lemmata'].keys():
            lemma_index[lemma_id].append(text_data['id'])

    # Sort texts by ID
    texts.sort(key=lambda t: t['id'])

    # Ersetzte Texte (#139): nur die Angaben, die die Leseansicht fuer alte Links
    # braucht. Bewusst nicht in texts, damit keine Suche und keine Zaehlung sie sieht.
    replaced_texts = []
    for sigle, nachfolger in sorted(ERSETZT.items()):
        meta = extract_metadata(TEI_DIR / f'{sigle}.tei.xml')
        if not meta:
            sys.exit(f"❌ ERROR: {sigle}: keine Metadaten")
        replaced_texts.append({**meta, 'replacedBy': nachfolger})

    # Convert lemma_index to regular dict
    lemma_index = dict(lemma_index)

    # Build final index
    index = {
        'version': '4.5.7',  # 4.1.5: #143 APO/HMT/HH Prosa-Konversion l→lb (lineStarts/lineEnds entfallen für die drei Texte). 4.1.6: #198 habe/hab-Disambiguierung (25 Tokens zu lemma_2593, 179 NOM-Strips). 4.1.7: #189 GWTK-Pilot — 257 nackte rot/jung-Tokens neu annotiert (rôt/rote/junc, Goldstandard-validiert). 4.1.8: #138 814 Strophenziffern aus dem HUG-Verstext entfernt (706 davon pos=DIG, 108 unannotiert; die Strophenzahl steht ab jetzt nur noch in lg/@n). 4.2.0: #236 Frauenlob-Revision — FR3 Parallelueberlieferungs-Ebene rekonstruiert (23 gleichrangige Toene zu 10 zusammengefuehrt, 36 <div type="parallel">, 1.563 Verse jetzt als Parallelueberlieferung erkennbar); 42 roemische Ordnungszahl-Tokens aus FR1/FR2/FR3 entfernt und durch <head> ersetzt. 4.2.1: #228 sieben leere <author>-Elemente im titleStmt gefuellt (ALX/BVSN/PSG/PTS Moench von Heilsbronn, BOP Boppe, MHG Herger, MRB Burggraf von Riedenburg); betrifft nur das Feld text.author, keine Token- oder Positionsdaten. Ausserdem normalisiert der Build Whitespace im Autornamen: LUU trug ihn ueber zwei eingerueckte Zeilen, der Umbruch stand so in Index und API. 4.2.2: #216 Serie 1 (minne): 5.435 zuvor unannotierte Tokens der Form minne in 255 Texten kontextdisambiguiert (5.106 zu lemma_4130 NOM, 329 zu lemma_4133 VRB); 1.547 ambige Faelle blieben absichtlich unannotiert. Betrifft lemmaRef und corresp, also Trefferzahlen und Positionen; variants.xml bleibt unveraendert (alle vier Semantik-Zaehler von extract-variants auf 0). 4.2.3: #369 Serie 2 (stat): 7.760 zuvor unannotierte Tokens der Formen stat (7.597) und stât (163) in 322 Texten kontextdisambiguiert (6.665 zu lemma_5732 NOM, 1.095 zu lemma_5710 VRB); 95 Faelle blieben absichtlich unannotiert, darunter die, in denen weder das feminine Substantiv noch das Verb passt (maskulines stat = Ufer bzw. Stand, Adjektiv staete; Aufschluesselung im Provenienz-Log). variants.xml wieder unveraendert. 4.2.4: #369 Nachlauf — ein einzelner Fehltag korrigiert: SKT_502140_4 trug 'stât' als Substantiv, obwohl 'mîn gedanc an ir vil hôhe stât' das Verb ist. Jetzt lemma_5710 VRB; das falsche @ana ist ersatzlos entfernt, weil eine neue Sense-Zuordnung kuratorisch waere. Anders als der Batch selbst aendert das variants.xml (Typ type_218598 wird unbelegt), deshalb Authority-Index 1.9.0 auf 1.9.1. 4.2.5: #367 — 40 Tokens der Fuegung 'der/die waeren minne' in 17 Texten vom Verb aufs Adjektiv umannotiert (lemma_7505 wesen VRB auf lemma_7338 waer ADJ). Anders als die Serien 1 und 2 ist das keine Erstannotation, sondern eine Umannotation bereits annotierter Tokens; entschieden von KZW am 25.08. Betrifft lemmaRef, pos und corresp, also Trefferzahlen je Lemma, nicht aber die Positionszaehlung (alle 40 trugen schon ein @lemmaRef). Zwei neue Variantentypen fuer die Schreibungen waeren und woren, deshalb Authority-Index 1.9.1 auf 1.9.2. 4.2.6: #235 Punkt 3 - 66 bisher unannotierte Tokens der WZB mit Breve auf o oder u nachannotiert (lemmaRef und pos, NOM 46, VRB 18, ADJ 1, NUM 1). Rein mechanisch: annotiert wurde nur, wo die MHG-normalisierte Schreibung in variants.xml genau ein Lemma trifft und dieses genau eine Wortart hat. 223 weitere Breve-Tokens blieben unannotiert. Betrifft Trefferzahlen je Lemma UND die Positionszaehlung, weil die 66 vorher kein @lemmaRef trugen und deshalb nicht mitgezaehlt wurden. Kein corresp (siehe #370), also keine neuen Variantentypen und kein Bump des Authority-Index. 4.2.7: #235 Punkt 3 (Rest) - 89 der 98 zurueckgehaltenen Breve-Tokens der WZB nachannotiert (lemmaRef und pos: VRB 41, ADJ 15, NOM 12, VEM 7, PRP 7, ADV 6, VEX 1). Anders als bei 4.2.6 ist die Wortart hier am Vers entschieden, nach neun offengelegten Regeln; drei Entscheidungsklassen sind am Bestand gemessen (Substantivierung NOM, umbe vor sus/sust PRP, vor nach der Wortart rechts). GRA wird nie vergeben, obwohl neun der 29 Ziel-Lemmata den Tag fuehren. 9 Tokens bleiben unannotiert: 5 wegen mittlerer Konfidenz (Regel wie #369), 4 weil das Ziel-Lemma nicht passt, darunter zwei durch einen Blattmarker zerrissene Worthaelften. Betrifft Trefferzahlen je Lemma UND die Positionszaehlung, weil die 89 vorher kein @lemmaRef trugen. Kein corresp, also kein Bump des Authority-Index. 4.2.8: Werktitel der fuenf Frauendienst-Sigel korrigiert (FD, FDS, FH, FLD, FP trugen 'Frauenbuch', referenzieren aber works.xml#work_6 = Frauendienst; Befund Klaus Schmidt 30.08.). Betrifft nur das Feld text.title, keine Token- oder Positionsdaten. 4.2.9: #216 Punkt 3 (vrouwe vor minne): 152 zuvor unannotierte Tokens der Anredeform vrouwe in 10 Texten neu annotiert, alle zu lemma_7260 NOM. Anders als die Serien 1 und 2 ohne LLM-Lauf: 150 der Faelle sind mechanisch bestimmt (die MHG-normalisierte Schreibung kommt im Korpus nur unter lemma_7260 vor, und das Lemma traegt genau eine Wortart), die uebrigen 2 tragen eine zwischen vrouwe und vro mehrdeutige Schreibung und sind von KZW am 01.09. entschieden. Betrifft Trefferzahlen je Lemma UND die Positionszaehlung, weil die 152 vorher kein @lemmaRef trugen. 3 weitere Tokens der Schreibung 'fro' mit Zirkumflex blieben unannotiert: fuer sie gibt es unter lemma_7260 keinen Variantentyp, und einen zu praegen ist genehmigungspflichtig. variants.xml bleibt unveraendert (alle vier Semantik-Zaehler von extract-variants auf 0), deshalb kein Bump des Authority-Index. 4.2.10: #387 (vrouwe, mechanischer Teil): 948 zuvor unannotierte Tokens der Form vrouwe in 31 Texten neu annotiert, alle zu lemma_7260 NOM. Wie 4.2.9 ohne LLM-Lauf, aber mit einer zusaetzlichen Bedingung, die dort noch fehlte: eine Schreibung gilt nur dann als eindeutig, wenn sie im Korpus genug annotierte Belege hat. Ohne diese Schwelle waere NLA_72101_5 ('wie si ze der hohzit fvrn', das Verb varn) zur Frau geworden, weil die Schreibung fvrn korpusweit genau einen annotierten Beleg hat und eine einelementige Menge trivial eindeutig ist. 399 Tokens blieben unannotiert: 397 mit einer zwischen vrouwe und vrô beziehungsweise vröuwen mehrdeutigen Schreibung (darunter 390 der Form fro, die eigentliche Arbeit von #387 und eine philologische Entscheidung), einer wegen der Belegschwelle und einer, weil die Schreibung unter lemma_7260 keinen Variantentyp hat. Betrifft Trefferzahlen je Lemma UND die Positionszaehlung. variants.xml bleibt unveraendert (alle vier Semantik-Zaehler auf 0), deshalb kein Bump des Authority-Index. 4.2.11: #387 (fro), der kontextpflichtige Teil: 355 von 390 zuvor unannotierten Tokens der Schreibung fro und frô in 58 Texten kontextdisambiguiert (345 zu lemma_7250 ADJ, 9 zu lemma_7260 NOM, 1 zu lemma_7250 ADV). Das ist der Kern von #387, die Unterscheidung zwischen der verkuerzten Anrede vrouwe und dem Adjektiv vrô 'froh'. Erster Lauf dieser Reihe, in dem zwei Entscheidungen je Beleg fallen: bei der Anrede steht die Wortart fest, beim Adjektiv nicht, weil lemma_7250 vier fuehrt. GRA wird nie vergeben. 35 Tokens blieben unannotiert: 31 wegen mittlerer Konfidenz, 3 weil die Zirkumflex-Schreibung unter lemma_7260 keinen Variantentyp hat (dieselben drei RVBR-Belege wie in 4.2.9), und einer, weil das substantivierte 'froh' als Klasse nicht maschinell entschieden wird. Betrifft Trefferzahlen je Lemma UND die Positionszaehlung. variants.xml bleibt unveraendert (alle vier Semantik-Zaehler auf 0), deshalb kein Bump des Authority-Index. 4.2.12: #216 Punkt 3, Nachtrag - die drei zurueckgehaltenen RVBR-Belege der Zirkumflex-Schreibung frô vor minne annotiert (lemma_7260 NOM), damit ist #216 Punkt 3 vollstaendig. Sie lagen seit 4.2.9 und noch einmal seit 4.2.11, weil unter lemma_7260 kein Variantentyp fuer die Schreibung existierte. Entschieden am 06.09.2026: Typ neu praegen (type_372365) statt ohne corresp zu schreiben. Der zweite Weg waere die Praxis aus 4.2.6 und 4.2.7 gewesen, faellt aber aus, seit #370 eine Ratsche ueber lemmatisierte Tokens OHNE corresp je Sigle fuehrt: RVBR toleriert dort 0, drei Tokens haetten das Gate rot gemacht, und genau diese Sorte unsichtbarer Tokens ist der Grund fuer das Gate. variants.xml gewinnt dadurch einen Typ, deshalb Authority-Index 1.9.2 auf 1.9.3. 4.2.13: #387 Nachlauf - 19 der 35 im fro-Lauf zurueckgehaltenen Belege in der Wortart bestimmt, alle zu lemma_7250 ADJ. Zweiter Durchgang ueber dieselbe Menge, aber mit einer engeren Frage: das Lemma stand bei allen 31 Konfidenz-Faellen bereits fest (31 von 31 auf lemma_7250), offen war nur ADJ gegen ADV, und das ist K4 nach POS-TAGSET Paragraf 4, also die LLM-Aufgabe. Ausschlaggebend war ein am Bestand gemessener Prior: von 5.215 annotierten lemma_7250-Tokens trug vor dem 06.09. KEIN einziges pos=ADV allein (4.661 das unaufgeloeste Kompositum ADJ ADV, 76 ADJ, 64 ADJ GRA). Lauf 1 hatte fuer 14 der 30 ADV vorgeschlagen; unter dem Prior und der Regel depiktiv gleich ADJ sind davon 13 gefallen. 11 Faelle bleiben zurueckgehalten: 8 mit mittlerer Konfidenz, 2 verblose Antithesen ('gein trurec fro'), die der Lauf ausdruecklich als unentschieden gemeldet hat, und 1 ADV-Urteil, das bewusst gegen den Prior faellt und deshalb nicht maschinell geschrieben wird. variants.xml unveraendert, deshalb kein Bump des Authority-Index. 4.2.14: #363 Hausenblase - 32 Tokens der Konstruktion huesenblater in 7 Kochbuch-Sigeln auf lemma_49714 huesenblater vereinheitlicht (19 Belege: 6 zusammengeschriebene Komposita, 13 getrennt geschriebene Paare mit je beiden Tokens). Von den 19 waren 5 richtig; die uebrigen hingen an sieben verschiedenen Lemmata, darunter das Verb huesen 'wohnen', der hase, das Blatt einer Pflanze und die Moenchstonsur. Editorische Entscheidung KZW am 10.09.: alle Komposita und Kookurrenzen dieser Konstruktion gehoeren zur Fischblase. Die getrennten Paare werden als Mehrwort-Einheit kodiert (beide Tokens gleiches lemmaRef und ana, eigenes pos und corresp), wie lemma_3141 Joie de la Court und lemma_9250 Schastel Marveile, das ebenfalls die getrennte und die zusammengeschriebene Schreibung traegt; TEI-MODEL.md Paragraf 4.1a. Aendert die Positionszaehlung in 3 der 7 Sigel (HUB3, KBL4, KDO), weil dort 7 der 32 Tokens vorher kein lemmaRef trugen. 4.2.15: #198 Schritt 2. Die drei aus PR #205 zurueckgehaltenen NOM-Tokens sind entschieden (AC3_23010_1 'hawe vnd schaufel' auf lemma_9644 houwe, DA_8222_3 'dehein habe' auf lemma_2593 habe, JT_6192000_1 verbal, NOM aus dem Compound gestrichen); damit traegt kein <w> unter lemma_2598 mehr ein NOM. Ausserdem ist das in PR #205 entfernte @ana der umgehaengten Tokens gesetzt: 24 WZB-Belege plus DA_8222_3 auf lemma_2593_sense_4159 (Besitz), AC3_23010_1 auf den einzigen Sense von lemma_9644. Drei Tokens bleiben bewusst ohne @ana (TKA_950041520_4 meint eine Handlungsweise, die kein Sense abdeckt; FB_627018_3 und TRO_10715_5 stammen aus dem Altbestand). 4.2.16: Drei am 14.09.2026 von KZW entschiedene Korrekturen in einem Lauf. #308 Autorangaben: HHP traegt im titleStmt jetzt die preferred-Form 'Heinrich von Pressela' statt 'Heinrich von Breslau' (betrifft nur text.author, keine Token- oder Positionsdaten), VOR zeigt statt auf die nie existierende ID person_schweizer_anonymus auf person_1772, WZB schreibt @ref in der in tei/ durchgehaltenen Kurzform, und LUUs Autorname steht nicht mehr ueber zwei eingerueckte Zeilen (letzteres ohne Indexwirkung, weil der Build seit 4.2.1 normalisiert). #375 acht eindeutige Belege der Form waeren/wâren/woren vom Verb aufs Adjektiv umannotiert (lemma_7505 wesen VRB auf lemma_7338 waer ADJ), Fortsetzung von 4.2.5; alle acht trugen schon ein @lemmaRef, die Positionszaehlung aendert sich also nicht. Die acht uebrigen Faelle des Vorgangs bleiben liegen. #432 WH_6214_3 'der din eine zehen wuerfe drin' vom Zahlwort auf den Koerperteil (lemma_7779 NUM auf lemma_9653 NOM, mit @ana und @corresp). Ein neuer Variantentyp (type_372376 fuer die Schreibung waeren unter lemma_7338), deshalb Authority-Index 1.9.5 auf 1.9.6. variants.xml aendert sich dadurch nicht. 4.2.17: #444 Moriz von Craun (CR, work_5) fuehrt nur noch Anonym als Autor. Das Werk war zugleich Bligger von Steinach (person_227) und Anonym zugeordnet, und weil der Build den ersten Autor uebernimmt, erschien die verworfene Zuschreibung als aktuelle. Korrigiert im CR-Header (Bligger-Eintrag entfernt) und im Werk-Rueckverweis von MBS; betrifft nur text.author, keine Token- oder Positionsdaten. 4.2.18: Drei von KZW entschiedene Annotationspakete in einem Lauf, 88 Tokens in 45 Texten. #366 fyndling-Beitrag: 8 unlemmatisierte Tokens in DES2, KBL3, KBL4, KDO und MBS2 annotiert (Barsch, Gewuerz dreimal, Geweih, Zimtrinde, Hausen zweimal); Entscheidungen KZW 11.09. und 17.09.2026. #375: die vier letzten Faelle der Form waren mit Zirkumflex vom Verb aufs Adjektiv umannotiert (lemma_7505 VRB auf lemma_7338 ADJ), Fortsetzung von 4.2.5 und 4.2.16; die acht eindeutigen sind seit 4.2.16 erledigt, die vier VRB-Faelle bestaetigen den Ist-Stand. #371: 76 bislang unlemmatisierte Tokens der Formen stat und stat mit Zirkumflex nach dem actions-Array in KZWs Review vom 15.09.2026 annotiert (26 Ufer auf lemma_5712 stade, 31 auf lemma_5732 stat, 18 verbal auf lemma_5710, 1 adjektivisch auf lemma_5713 staete); die 17 Faelle mit option OFFEN und die 2 mit NEU_STAND blieben unangetastet. 84 der 88 Tokens bekommen erstmals ein lemmaRef, die Positionszaehlung aendert sich also in den betroffenen Texten. Zehn neu gepraegte Variantentypen (type_372377 bis type_372386), deshalb Authority-Index 1.9.7 auf 1.9.8. 4.2.19: Welle A1 vom 23.09.2026. #387: die 21 Resttokens der vrouwe/vro-Serie nach KZWs Einzelentscheidungen vom 17.09.2026 annotiert (14 auf lemma_7250 vro: acht ADV, zwei NOM, zwei ADJ und zwei als ADJ NOM mit erklaerendem @reason; 5 auf lemma_7256 vroeuwen VRB; 2 auf lemma_7260 vrouwe NOM). Alle 21 bekommen erstmals ein lemmaRef, die Positionszaehlung aendert sich also in FLG, FR1, FR2, FR3, GWTK, MR1, NEIM, RVBR, SVP und WZB. #418: die 12 offenen hawe-Tokens von lemma_2598 haben auf lemma_2923 houwen (7, VRB) und lemma_9644 houwe (5, NOM; drei auf sense_15624, zwei auf den neuen sense_119194) umannotiert, AC3_23010_1 dazu auf den neuen Typ. #464: ENE_10090_1 und ROT_28700_1 von pos PRO VRB auf VRB PRO mit reason zalte+er. Fuenf neu gepraegte Variantentypen (type_372387 bis type_372391), type_117159 entfaellt, deshalb Authority-Index 1.9.8 auf 1.9.9. 4.2.20: #228 editorischer Apparat und neuhochdeutsche Inhaltsangaben entannotiert (Entscheidung KZW 11.09.2026): 132 Tokens in 69 Noten mit @n ohne Vers (BRW 64, NML 25, CEFB 10, DL2 7, dazu die acht Dichternamen-Ueberschriften der Edition von Kraus in BRH, HAW, HDM, HHP, HHW, NIU, OBP, OVB) und 2.058 Tokens in den 422 GWTK-Inhaltsangaben verlieren lemmaRef, pos, ana und corresp. NEIM bleibt unangetastet (Konkordanz #453), NEIR, CL und KVO sind entschieden ausgenommen. KVO_300001_2 lob nachannotiert (lemma_3849). Die 2.190 Tokens trugen vorher ein lemmaRef, die Positionszaehlung aendert sich also in den 13 entannotierten Texten. 275 Variantentypen entfallen, deshalb Authority-Index 1.9.11 auf 1.9.12. 4.2.21: #235 Punkt 1, Nachtrag: 30 der 34 WZB-Split-Tokens aus f3dcf2a86 lemmatisiert (lemmaRef und pos, kein ana, kein corresp); die Positionszaehlung der WZB aendert sich, variants.xml nicht. 4.2.22: das Feld genre je Text entfaellt (war in allen 667 Texten leer, term[@type="genre"] kommt im Korpus nicht vor; die Gattung kommt ueber workRef). Aendert auch api/texts/*.json. 4.2.23: #228 Ziffern: 26 Ziffern in supplied entannotiert, 15 in MR1 und 11 in WVV (lemmaRef, pos, ana und corresp entfallen, die Ziffer bleibt stehen); Entscheidung KZW 25.09.2026. Die 26 Tokens trugen vorher ein lemmaRef, die Positionszaehlung aendert sich also in MR1 und WVV. 4.2.24: #459 sieben WZB-Tokens lenden von lemma_3702 (Verb) auf lemma_3701 lende (NOM), neuer Variantentyp type_372392; Positionszaehlung unveraendert. 4.2.25: #526 14 WZB-Breve-Tokens nachannotiert (lemmaRef und pos, kein corresp/ana), Rest von #235 Punkt 3; die 14 Tokens zaehlen ab jetzt als Positionen, die Positionszaehlung aendert sich in WZB. 4.2.26: #526 Punkt 5, 6 WZB-Tokens mit Makron (U+0304) nachannotiert (lemmaRef und pos, kein corresp/ana); Positionszaehlung aendert sich in WZB. 4.2.27: #526 Punkt 4, 29 WZB-Tokens mit Breve auf w/n und 3 nackte vnd nachannotiert (lemmaRef und pos, kein corresp/ana); Positionszaehlung aendert sich in WZB. 4.2.28: #533 die Schreibung airt in KSA1 und MR2 getrennt. Sie hing in beiden Texten an lemma_1324 ei; gemeint ist in KSA1 ort (lemma_4510, 'so brich daz ay zuo ietwederm airt vff', das Ei wird an beiden Enden geoeffnet und ausgeblasen, die Parallele 'ze dem andren ort' steht eine Zeile weiter) und in MR2 art (lemma_305, 'das warf al us syn edel airt'; dieselbe Datei schreibt airbeit fuer arbeit und aert fuer art, also ai fuer langes a vor r, und dair fuer dar). Dazu die bis dahin unannotierte ort-Parallele KSA1_18203_5 nachannotiert (lemma_4510 NOM, type_15645, bestehender Typ). Dieses eine Token bekommt erstmals ein lemmaRef, die Positionszaehlung aendert sich also in KSA1, nicht in MR2. Ein neuer Variantentyp (type_372854 airt unter lemma_305), deshalb Authority-Index 1.9.19 auf 1.9.20. 4.2.29: #533 Nachlauf, 13 bis dahin unannotierte Tokens ai und ay in KSA1 auf lemma_1324 ei annotiert (NOM, lemma_1324_sense_2058, bestehende Typen type_270969 ai und type_269413 ay, Muster der fuenf schon annotierten Belege). Alle 13 stehen in den Eierrezepten zwischen KSA1_17103_12 und KSA1_18206_0 ('so schwimbt daz ai', 'ain gefuelt ay', 'nim ain ai vnd sued daz hert'), keiner meint die Interjektion. Die 13 Tokens bekommen erstmals ein lemmaRef, die Positionszaehlung aendert sich also in KSA1. 4.2.30: #216 SAX_24200_4 'stuend auf der frawen mynn' von lemma_3001 ich (POS) auf lemma_4130 minne (NOM) umannotiert, Variantentyp type_154404 (mynn unter lemma_4130), das @ana auf den ich-Sense entfaellt; Befund KZW 31.08.2026. Das Token trug schon ein lemmaRef, die Positionszaehlung aendert sich nicht. 4.2.31: #452 Zuschreibungsstatus. Das Feld text.author ist jetzt der erste titleStmt-Autor ohne @role (Bearbeiter) und ohne ana="rejected" (verworfen). Geaendert in RHB (Anonym statt Konrad von Wuerzburg, der als umstritten an zweiter Stelle steht, KZW 08.10.2026), sonst unveraendert: CR, BAX, HOF und VDH behalten ihren Autor. Betrifft nur text.author und text.authorRef, keine Token- oder Positionsdaten. 4.2.32: #460 145 Verbformen (jaget 109, jeit 35, jait 1) in 51 Texten von lemma_3103 jagat (NOM) auf lemma_3102 jagen (VRB) umannotiert, drei neue Variantentypen (type_372855 bis type_372857); alle 145 trugen schon ein lemmaRef, die Positionszaehlung aendert sich nicht. #461 21 Saeugetier-Belege von gebeine in 15 Texten auf den neuen Sense lemma_1958_sense_119196 gesetzt (nur @ana, keine Positionen). 4.2.33: #554 das Token ZUK_76100_5 (briech) haengt von lemma_32468 bri auf das neue Lemma lemma_79829 briech um (Position unveraendert, lemmaRef bleibt gesetzt). 4.2.34: #460 zwei Verbformen (WH_28126_1 jaget, JT_43134000_4 jagennes) nach KZWs Antwort vom 15.10.2026 von lemma_3103 jagat auf lemma_3102 jagen umannotiert (lemmaRef war gesetzt, Positionszaehlung unveraendert), neuer Variantentyp type_372858. #461 zehn Tokens von gebeine bekommen ein neues @ana (nur @ana, keine Positionen). 4.2.35: #462 zwei Tokens umgehaengt (ADP_201100_7 aditus von lemma_67689 adire auf lemma_67813 aditus, ADP_701000_13 standime von lemma_70735 steter auf lemma_70734 stander; lemmaRef bleibt gesetzt, Positionszaehlung unveraendert), neue Variantentypen type_372859 und type_372860; weitere Tokens nur @pos oder @ana (#462, #602, #461). 4.2.36: #554 26 Tokens: 9 nagel-Tokens im Gewuerzkontext mit @ana, 17 truebe-Tokens von lemma_15282 auf truebe/trueben (lemma_6251/lemma_6252) umgehaengt, lemmaRef bleibt gesetzt, Positionszaehlung unveraendert; neue Variantentypen type_372861 bis type_372865. 4.2.37: #216 Frau Minne: 272 Tokens (271 ohne Lemma, dazu 1 Verb in MR2) bekommen erstmals @lemmaRef, 50 Tokens wechseln von lemma_4130 auf das Namenlemma lemma_79830 (NAM); aendert die Positionszaehlung in 40 Texten. 4.2.38: #526 16 Breve-Tokens der WZB und #560 86 WZB-Tokens (von lemma_2 abc auf 16 andere Lemmata umgehaengt, lemmaRef bleibt) sowie 5 Tokens von gewurmeltem (lemmaRef entfernt); netto 11 Tokens mehr mit @lemmaRef in WZB, aendert die Positionszaehlung dieses Textes. 4.2.39: #560 5 WZB-Tokens iacincteinen von lemma_2 abc auf lemma_3088 jâchant umgehaengt (lemmaRef und pos, ana entfaellt); die Positionszaehlung bleibt unveraendert. 4.2.40: #560 5 WZB-Tokens vorvluchten von lemma_2 abc auf lemma_7007 vervluochen umgehaengt (1 ADJ, 4 NOM, ana entfaellt), dazu 5 iacincteinen mit ana; lemmaRef bleibt gesetzt, die Positionszaehlung bleibt unveraendert. 4.3.0: #147 Weingruesse (Brevitas-Edition, Silvan Wagner): 21 Ueberlieferungszeugen BRE_* neu in tei/ (15 Handschriften, 6 Drucke, 35.132 lexikalische <w>, davon 32.706 mit @lemmaRef); Werkeintraege work_BRE_* in works.xml. Aendert Textliste, Trefferzahlen und Positionszaehlung. 4.3.1: #147 Weingruesse: 75 Tokens nach den Antworten von Silvan Wagner auf neue Lemmata umgehaengt (kummen, narn, harr, ganncz, karten, seit u.a.; lemmaRef bleibt gesetzt, bei zwei Tokens neu gesetzt), Positionen aendern sich nur dort, wo vorher kein lemmaRef stand. 4.3.2: #147 Weingruesse: 51 Tokens der Form machstu (und Schreibungen, mechstu) nach Entscheidung von KZW unter lemma_8551 machtestu statt unter machen, magstu oder ohne Lemma. 4.3.3: #139 GSP: 143 eindeutig falsche Lemmata korrigiert (Liste in ingest/cor/GSP-korrekturen-2026-12-16.tsv). 4.4.0: #139 CoReMA: vier Kochbuecher (COR_BS1, COR_GR1, COR_M11, COR_W1) neu im Korpus, 692 Texte. 4.4.1: #139 CoReMA: 181 Lemmata nach dem Vergleich der Parallelrezepte gesetzt (120) oder ersetzt (61). 4.4.2: #139: 769 Lemmata in 16 aelteren Kochbuechern berichtigt, 1 in COR_M11. 4.4.3: #139 CoReMA: 160 zurueckgestellte Einzelstellen lemmatisiert, 6 Lemmata berichtigt. 4.4.4: #824: 2.533 eindeutig falsche Lemmata in 152 Texten berichtigt. 4.4.5: #838: 6 eindeutig falsche Lemmata in MNA, NEI und PUC berichtigt. 4.5.0: #139 GSP ist durch COR_M11 ersetzt und zaehlt nicht mehr zum Korpus (691 Texte); neues Feld replacedTexts fuer die Leseansicht. 4.5.1: #139 COR_M11: 6 falsche Lemmata berichtigt. 4.5.2: #139 COR_W1: 11 falsche Lemmata berichtigt. 4.5.3: #139 COR_BS1: 5 falsche Lemmata berichtigt. 4.5.4: #139 COR_GR1: 14 falsche Lemmata berichtigt. 4.5.5: #139 COR_M11: 1 falsches Lemma berichtigt. 4.5.6: #824 1.832 falsche Lemmata in 249 Texten berichtigt. 4.5.7: FDS: drei Verse (1357,10, 1519,10 und 1827,10) als l ausgezeichnet, 14.784 statt 14.781 Versgrenzen, laufende Versnummern dahinter um 1 bis 3 hoeher.
        'totalTexts': len(texts),
        'totalLemmata': len(lemma_index),
        'texts': texts,
        'lemmaIndex': lemma_index,
        'replacedTexts': replaced_texts
    }

    # Statistics
    total_words = sum(t['wordCount'] for t in texts)
    avg_words = total_words // len(texts) if texts else 0

    print(f"\n📊 Statistics:")
    print(f"   Total texts: {len(texts):,}")
    print(f"   Total unique lemmata: {len(lemma_index):,}")
    print(f"   Total words: {total_words:,}")
    print(f"   Average words per text: {avg_words:,}")

    return index


def save_index(index):
    """Save index to compressed JSON file."""
    print(f"\n💾 Saving to {OUTPUT_FILE}...")

    # Create data directory if needed
    DATA_DIR.mkdir(exist_ok=True)

    # Serialize to JSON (einmal encodieren — der String ist ~200 MB)
    json_bytes = json.dumps(index, ensure_ascii=False, separators=(',', ':')).encode('utf-8')

    # Get uncompressed size
    uncompressed_size = len(json_bytes)

    # mtime=0: kein Zeitstempel im gzip-Header — Builds aus identischem
    # Quellstand sind byte-identisch (#125, Muster wie naming-index-Builder)
    with gzip.GzipFile(OUTPUT_FILE, mode='wb', mtime=0) as f:
        f.write(json_bytes)

    # Get compressed size
    compressed_size = OUTPUT_FILE.stat().st_size

    compression_ratio = (1 - compressed_size / uncompressed_size) * 100

    print(f"   Uncompressed: {uncompressed_size / (1024 * 1024):.2f} MB")
    print(f"   Compressed: {compressed_size / (1024 * 1024):.2f} MB")
    print(f"   Compression: {compression_ratio:.1f}%")
    print(f"\n✅ Corpus index saved successfully!")


def check_working_tree(directory, allow_dirty):
    """Pre-flight check: warn (or fail) when directory has uncommitted or
    untracked TEI files. Prevents accidentally bundling work-in-progress
    files into the published index. See #100."""
    try:
        result = subprocess.run(
            ['git', 'status', '--porcelain', '--', str(directory)],
            capture_output=True, text=True, check=True, cwd=PROJECT_ROOT
        )
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        print(f"⚠️  git status check skipped: {e}")
        return

    lines = [ln for ln in result.stdout.splitlines() if ln.strip()]
    untracked = [ln for ln in lines if ln.startswith('??')]
    modified = [ln for ln in lines if not ln.startswith('??')]

    if not lines:
        return

    print(f"⚠️  Working tree under {directory}/ is not clean:")
    print(f"   {len(untracked)} untracked, {len(modified)} modified/staged")
    for ln in lines[:10]:
        print(f"     {ln}")
    if len(lines) > 10:
        print(f"     ... +{len(lines) - 10} more")

    if allow_dirty:
        print("   --allow-dirty set, continuing anyway.")
    else:
        sys.exit(
            "Refusing to build a possibly-inconsistent index.\n"
            "Commit/stash the changes above, or pass --allow-dirty for local tests."
        )


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Build MHDBDB corpus index from tei/")
    parser.add_argument(
        '--allow-dirty', action='store_true',
        help="Build even if tei/ has untracked or modified files (use for local tests)."
    )
    parser.add_argument(
        '--jobs', type=int, default=default_jobs(),
        help="Worker-Prozesse fuer das Parsen (1 = sequentiell). Das Ergebnis ist "
             "von diesem Wert unabhaengig und byte-identisch (#284)."
    )
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs muss mindestens 1 sein')

    print("=" * 60)
    print("MHDBDB Corpus Index Builder")
    print("=" * 60)

    check_working_tree(TEI_DIR.relative_to(PROJECT_ROOT), args.allow_dirty)

    try:
        # Build index
        index = build_corpus_index(jobs=args.jobs)

        # Save index
        save_index(index)

        return 0

    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
