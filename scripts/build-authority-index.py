#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build Authority Index

Generates pre-built authority index from authority-files/ directory.
Output: data/authority-index.json.gz (~1-2 MB compressed)

Includes:
- Lemmata from lexicon.xml
- Persons from persons.xml
- Works from works.xml
- Concepts from concepts.xml
- Genres from genres.xml
- Names from names.xml
- Variants from variants.xml

CRITICAL: Uses mhg_normalizer.py for text normalization.
"""

import argparse
import json
import gzip
import re
import subprocess
import sys
import os
from pathlib import Path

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

# Paths
PROJECT_ROOT = Path(__file__).parent.parent
AUTHORITY_DIR = PROJECT_ROOT / 'authority-files'
DATA_DIR = PROJECT_ROOT / 'data'
OUTPUT_FILE = DATA_DIR / 'authority-index.json.gz'
CORPUS_INDEX_FILE = DATA_DIR / 'corpus-index.json.gz'
CORPUS_BUILD_SCRIPT = PROJECT_ROOT / 'scripts' / 'build-corpus-index.py'
LEMMA_POS_FILE = DATA_DIR / 'lemma-pos.json.gz'

# TEI namespace
TEI_NS = {'tei': 'http://www.tei-c.org/ns/1.0'}


def _all_text(el):
    """Vollständiger Textinhalt eines Elements, auch über Kindelemente hinweg.

    `el.text` liest nur den ersten Textknoten. Für die kuratierten Prosa-Felder
    (<def>, <note>) erlaubt das Schema heute keine Kinder, aber sobald es das
    tut (Bibelstellen als <ref> liegt nahe), würde `el.text` den Rest still
    verschlucken.
    """
    return ''.join(el.itertext()).strip()


def load_contributor_names():
    """Anzeigenamen aus contributors.xml, je xml:id (#270, ADR-018 Weg 2).

    contributors.xml wird NICHT als achte Sammlung indexiert. Der Build liest
    die Datei nur, um den Namen neben ein @resp zu schreiben
    (commentRespName, definitionRespName, origin.respName). Eine Aenderung an contributors.xml verlangt damit
    einen Rebuild, sobald ein aufgeloester Name betroffen ist.
    """
    pfad = AUTHORITY_DIR / 'contributors.xml'
    if not pfad.exists():
        sys.exit(f"❌ ERROR: {pfad} fehlt, @resp laesst sich nicht aufloesen")
    tree = etree.parse(str(pfad))
    TEI = '{http://www.tei-c.org/ns/1.0}'
    namen = {}
    for tag, name_tag in (('person', 'persName'), ('org', 'orgName')):
        for el in tree.iter(f'{TEI}{tag}'):
            xml_id = el.get('{http://www.w3.org/XML/1998/namespace}id')
            name_el = el.find(f'{TEI}{name_tag}')
            if xml_id and name_el is not None:
                name = ' '.join(_all_text(name_el).split())
                if name:
                    namen[xml_id] = name
    return namen


def resp_name(resp, namen, wo):
    """Loest 'contributors.xml#contrib_N' zum Anzeigenamen auf.

    Unbekannte Form oder unbekannte ID ist ein harter Fehler: eine kuratierte
    Angabe (Kommentar, Definition, Herkunftserklaerung), deren Urheber sich
    nicht aufloesen laesst, soll den Build anhalten und
    nicht still ohne Namen erscheinen.
    """
    praefix = 'contributors.xml#'
    if not resp.startswith(praefix):
        sys.exit(f"❌ ERROR: {wo}: @resp '{resp}' zeigt nicht auf contributors.xml")
    xml_id = resp[len(praefix):]
    if xml_id not in namen:
        sys.exit(f"❌ ERROR: {wo}: @resp '{resp}' steht nicht in contributors.xml")
    return namen[xml_id]


def parse_lexicon(namen):
    """Parse lexicon.xml to extract lemmata."""
    print("📖 Parsing lexicon.xml...")
    lexicon_file = AUTHORITY_DIR / 'lexicon.xml'

    if not lexicon_file.exists():
        print(f"⚠️  Warning: {lexicon_file} not found, skipping")
        return []

    tree = etree.parse(str(lexicon_file))
    ns = get_namespaces(tree)
    TEI = '{http://www.tei-c.org/ns/1.0}'

    lemmata = []
    entries = tree.findall(f'.//{TEI}entry')

    for entry in entries:
        lemma_id = entry.get('{http://www.w3.org/XML/1998/namespace}id')
        if not lemma_id:
            continue

        # Get lemma text from <form type="lemma"><orth>text</orth></form>
        orth_el = entry.xpath('.//tei:form[@type="lemma"]/tei:orth', namespaces=ns)
        if not orth_el:
            continue

        lemma_text = orth_el[0].text.strip() if orth_el[0].text else ''
        if not lemma_text:
            continue

        # Get part of speech — an entry can carry multiple <pos> siblings
        # (#161, e.g. lemma_79188 "salve" = NOM + VRB). posAll keeps every
        # value; pos stays the first one for backwards compatibility.
        pos_els = entry.xpath('.//tei:pos', namespaces=ns)
        pos_all = []
        for pos_el in pos_els:
            pos_text = pos_el.text.strip() if pos_el.text else ''
            if pos_text and pos_text not in pos_all:
                pos_all.append(pos_text)
        pos = pos_all[0] if pos_all else ''

        # Extract etymology (morphological components)
        etym_components = []
        etym_el = entry.xpath('.//tei:etym[@type="morphological"]', namespaces=ns)
        if etym_el:
            comp_els = etym_el[0].xpath('.//tei:seg[@type="component"]', namespaces=ns)
            for comp in comp_els:
                corresp = comp.get('corresp')
                text = comp.text.strip() if comp.text else ''
                if text:
                    component_data = {'text': text}
                    if corresp and '#' in corresp:
                        component_data['lemmaRef'] = corresp.split('#')[1]
                    etym_components.append(component_data)

        # Herkunftssprache aus <etym type="borrowing"> (Schicht B, #28).
        # Bewusst getrennt von 'etymology' (Komposition): das eine sagt, woher
        # das Wort kommt, das andere, aus welchen mhd. Lemmata es gebaut ist.
        origin = None
        borrow_el = entry.xpath('.//tei:etym[@type="borrowing"]', namespaces=ns)
        if borrow_el:
            languages = []
            for lang_el in borrow_el[0].xpath('./tei:lang', namespaces=ns):
                name = _all_text(lang_el)
                if not name:
                    continue
                lang_data = {'name': name}
                if lang_el.get('norm'):
                    lang_data['code'] = lang_el.get('norm')
                languages.append(lang_data)
            attribution_el = borrow_el[0].xpath('./tei:note[@type="attribution"]', namespaces=ns)
            if languages:
                origin = {'languages': languages}
                if attribution_el:
                    attribution = _all_text(attribution_el[0])
                    if attribution:
                        origin['attribution'] = attribution
                        if attribution_el[0].get('resp'):
                            origin['resp'] = attribution_el[0].get('resp')
                            # #270 (KZW 25.09.2026): "Herkunftserklaerung von <Name>"
                            origin['respName'] = resp_name(
                                origin['resp'], namen, lemma_id)

        # Extract all senses with details
        sense_els = entry.xpath('.//tei:sense', namespaces=ns)
        senses = []
        for sense_el in sense_els:
            sense_id = sense_el.get('{http://www.w3.org/XML/1998/namespace}id')
            if not sense_id:
                continue

            # Extract concept pointers
            concept_ptrs = sense_el.xpath('.//tei:ptr[contains(@target, "concepts.xml#")]', namespaces=ns)
            concept_ids = []
            for ptr in concept_ptrs:
                target = ptr.get('target')
                if target and '#' in target:
                    concept_ids.append(target.split('#')[1])

            sense_data = {
                'id': sense_id,
                'conceptIds': concept_ids
            }

            # Kuratierte Prosa-Angaben (optional, seit 2026-07-30). Nur setzen,
            # wenn vorhanden: 43.879 Lemmata mit leeren Feldern würden Index
            # und API ohne Nutzen aufblähen.
            def_el = sense_el.xpath('./tei:def', namespaces=ns)
            if def_el:
                definition = _all_text(def_el[0])
                if definition:
                    sense_data['definition'] = definition
                    if def_el[0].get('resp'):
                        sense_data['definitionResp'] = def_el[0].get('resp')
                        # #270 (KZW 25.09.2026): "Definition von <Name>"
                        sense_data['definitionRespName'] = resp_name(
                            sense_data['definitionResp'], namen, sense_id)

            comment_el = sense_el.xpath('./tei:note[@type="comment"]', namespaces=ns)
            if comment_el:
                comment = _all_text(comment_el[0])
                if comment:
                    sense_data['comment'] = comment
                    if comment_el[0].get('resp'):
                        sense_data['commentResp'] = comment_el[0].get('resp')
                        # #270: der Name steht beim Kommentar, Lemma-Seite
                        # und Playground zeigen "Kommentar von <Name>".
                        sense_data['commentRespName'] = resp_name(
                            sense_data['commentResp'], namen, sense_id)

            senses.append(sense_data)

        # Normalize lemma for search
        normalized = normalize_mhg(lemma_text)

        lemma_record = {
            'id': lemma_id,
            'lemma': lemma_text,
            'normalized': normalized,
            'pos': pos,
            'posAll': pos_all,
            'senseCount': len(senses),
            'etymology': etym_components if etym_components else None,
            'senses': senses if senses else None
        }
        if origin:
            lemma_record['origin'] = origin
        lemmata.append(lemma_record)

    print(f"   Found {len(lemmata)} lemmata")
    return lemmata


def is_counting_author(attribution):
    """Zaehlt als Autor (#452): weder Bearbeiter noch verworfene Zuschreibung.
    "umstritten" und "unsicher zugeschrieben" zaehlen, mit Hinweis."""
    return not attribution.get('role') and attribution.get('status') != 'rejected'


# Module-level person→works lookups, populated by _build_person_works_map()
_person_works = {}          # Autor, auch umstritten/unsicher
_person_former_works = {}   # verworfene Zuschreibung (#452)
_person_adapted_works = {}  # Bearbeiter (#452)


def _build_person_works_map(works):
    """Build person_id → comma-separated work_ids from parsed works data.

    Liest alle Zuschreibungen eines Werks, nicht nur die erste (#452): wer
    umstritten oder unsicher zugeschrieben ist, behaelt das Werk; Bearbeiter
    und verworfene Zuschreibungen landen in eigenen Karten."""
    global _person_works, _person_former_works, _person_adapted_works
    for work in works:
        for attribution in work.get('attributions', []):
            author_ref = attribution.get('ref')
            if not author_ref:
                continue
            # "persons.xml#person_5" → "person_5"
            person_id = author_ref.split('#')[-1] if '#' in author_ref else author_ref
            if attribution.get('role'):
                target = _person_adapted_works
            elif attribution.get('status') == 'rejected':
                target = _person_former_works
            else:
                target = _person_works
            ids = target.setdefault(person_id, [])
            if work['id'] not in ids:
                ids.append(work['id'])
    # Convert lists to comma-separated strings
    for target in (_person_works, _person_former_works, _person_adapted_works):
        for pid in target:
            target[pid] = ','.join(target[pid])
    print(f"   Built person→works map: {len(_person_works)} persons with works, "
          f"{len(_person_former_works)} with former attributions, "
          f"{len(_person_adapted_works)} with adaptations")


def parse_persons():
    """Parse persons.xml to extract persons."""
    print("👤 Parsing persons.xml...")
    persons_file = AUTHORITY_DIR / 'persons.xml'

    if not persons_file.exists():
        print(f"⚠️  Warning: {persons_file} not found, skipping")
        return []

    tree = etree.parse(str(persons_file))
    ns = get_namespaces(tree)

    persons = []
    TEI = '{http://www.tei-c.org/ns/1.0}'
    person_els = tree.findall(f'.//{TEI}person')

    for person_el in person_els:
        person_id = person_el.get('{http://www.w3.org/XML/1998/namespace}id')
        if not person_id:
            continue

        # Get preferred name
        name_el = person_el.xpath('.//tei:persName[@type="preferred"]', namespaces=ns)
        if not name_el:
            continue

        # itertext() + Whitespace-Kollaps statt .text, wie in parse_works seit
        # #228: dort trug ein ueber zwei Zeilen eingerueckter Name den Umbruch
        # bis in die API. In persons.xml gibt es heute weder Kindelemente noch
        # Umbrueche in persName, der gebaute Index bleibt byte-identisch. Der
        # Griff steht hier, damit die naechste handgepflegte Zeile nicht wieder
        # ueber dieselbe Kante faellt.
        preferred_name = ' '.join(''.join(name_el[0].itertext()).split())
        if not preferred_name:
            continue

        # Alternative name forms (#307). Deduplicated by exact text, document order.
        # persons.xml carries the same string twice whenever the German and English
        # forms coincide (34 of 134 entries, differing only in @xml:lang). The language
        # is not indexed: for a person both forms name the same individual, so the
        # alternative is a search key, not a display term. That differs from concepts,
        # where termDE/termEN are distinct labels and both get shown.
        # The parser deliberately does not key on @xml:lang. person_127 (added in
        # #228) carried none until #307 normalized it to "de"; keying on the
        # attribute would have dropped that form silently.
        alt_names = []
        for alt_el in person_el.xpath('./tei:persName[@type="alternative"]', namespaces=ns):
            alt_text = ' '.join(''.join(alt_el.itertext()).split())
            if alt_text and alt_text != preferred_name and alt_text not in alt_names:
                alt_names.append(alt_text)

        # Extract GND identifier
        gnd_el = person_el.xpath('.//tei:idno[@type="GND"]', namespaces=ns)
        gnd = gnd_el[0].text.strip() if gnd_el and gnd_el[0].text else None

        # Extract Wikidata identifier
        wikidata_el = person_el.xpath('.//tei:idno[@type="wikidata"]', namespaces=ns)
        wikidata = wikidata_el[0].text.strip() if wikidata_el and wikidata_el[0].text else None

        # Person→Work mapping is derived from works.xml <author @ref>
        # (populated after parse_works via _build_person_works_map)
        works = _person_works.get(person_id)

        person_entry = {
            'id': person_id,
            'preferredName': preferred_name,
            'gnd': gnd,
            'wikidata': wikidata,
            'works': works,
            'normalized': normalize_mhg(preferred_name)
        }
        # Nur wo vorhanden (#452): die uebrigen Personen bleiben byte-identisch
        if person_id in _person_former_works:
            person_entry['formerWorks'] = _person_former_works[person_id]
        if person_id in _person_adapted_works:
            person_entry['adaptedWorks'] = _person_adapted_works[person_id]
        if alt_names:
            # Index-parallel by contract: altNormalized[i] is the normalized form of
            # altNames[i]. The person explorer matches on the normalized list and
            # displays the readable form at the same position, so the two lists must
            # never be deduplicated independently.
            person_entry['altNames'] = alt_names
            person_entry['altNormalized'] = [normalize_mhg(n) for n in alt_names]
        persons.append(person_entry)

    print(f"   Found {len(persons)} persons")
    return persons


# Module-level genre name lookup, populated by _build_genre_names()
_genre_names = {}


def _build_genre_names():
    """Build genre_id → German term lookup from genres.xml."""
    global _genre_names
    genres_file = AUTHORITY_DIR / 'genres.xml'
    if not genres_file.exists():
        return
    tree = etree.parse(str(genres_file))
    TEI = '{http://www.tei-c.org/ns/1.0}'
    XML_ID = '{http://www.w3.org/XML/1998/namespace}id'
    for cat in tree.iter(f'{TEI}category'):
        cid = cat.get(XML_ID, '')
        if not cid.startswith('genre_'):
            continue
        for term in cat.findall(f'{TEI}catDesc/{TEI}term'):
            lang = term.get('{http://www.w3.org/XML/1998/namespace}lang', '')
            if lang == 'de' and term.text:
                _genre_names[cid] = term.text.strip()
                break
    print(f"   Built genre name lookup: {len(_genre_names)} entries")


def parse_works():
    """Parse works.xml to extract works with full details."""
    print("📚 Parsing works.xml...")
    _build_genre_names()
    works_file = AUTHORITY_DIR / 'works.xml'

    if not works_file.exists():
        print(f"⚠️  Warning: {works_file} not found, skipping")
        return []

    tree = etree.parse(str(works_file))
    ns = get_namespaces(tree)

    works = []
    # Try different possible root elements
    TEI = '{http://www.tei-c.org/ns/1.0}'
    work_els = tree.findall(f'.//{TEI}bibl')
    if not work_els:
        work_els = tree.findall('.//work')  # fallback for non-TEI

    for work_el in work_els:
        work_id = work_el.get('{http://www.w3.org/XML/1998/namespace}id')
        if not work_id:
            work_id = work_el.get('id')
        if not work_id:
            continue

        # Extract ALL titles (multiple support with metadata)
        title_els = work_el.xpath('./tei:title', namespaces=ns)
        if not title_els:
            title_els = work_el.xpath('./title', namespaces=ns)

        titles = []
        main_title = None
        for title_el in title_els:
            title_text = title_el.text.strip() if title_el.text else ''
            if title_text:
                title_data = {
                    'text': title_text,
                    'lang': title_el.get('{http://www.w3.org/XML/1998/namespace}lang'),
                    'type': title_el.get('type'),
                    'ana': title_el.get('ana')
                }
                titles.append(title_data)
                if not main_title:
                    main_title = title_text

        if not main_title:
            continue

        # Extract ALL sigle values (can be multiple)
        sigle_els = work_el.xpath('.//tei:idno[@type="sigle"]', namespaces=ns)
        sigles = [s.text.strip() for s in sigle_els if s.text]
        sigle = ', '.join(sigles) if sigles else None

        # Get author - prefer text content over ref.
        # Nur direktes Kind (#293): seit dem Zotero-Sync traegt jedes <bibl> ausser
        # work_WLK (#237, Nachweis folgt per Sync) ein <biblStruct> mit den
        # <author> der EDITION. Eine Descendant-Suche traege bei einem Werk ohne
        # eigenen <author> still den Editionsautor als Werksautor ein. Gemessen
        # 28.09.2026: betrifft 0 von 585 Eintraegen, alle haben ein
        # direktes Kind; die Enge kostet also nichts. Analog zu ./tei:title oben.
        author_el = work_el.xpath('./tei:author', namespaces=ns)
        if not author_el:
            author_el = work_el.xpath('./author', namespaces=ns)

        # Zuschreibungen (#452): alle direkten <author> in Dokumentreihenfolge,
        # mit Status (@ana) und Rolle (@role). Der Beleg steht in einer
        # <note type="attribution" target="#xml:id"> neben den Autoren.
        notes_by_target = {}
        for note_el in work_el.xpath('./tei:note[@type="attribution"]', namespaces=ns):
            target = (note_el.get('target') or '').lstrip('#')
            # Defensiv parsen: eine Note, die auf keinen <author> dieses Werks
            # zeigt, oder zwei Noten auf dasselbe Ziel wuerden still ihren
            # Beleg verlieren (das Schema verlangt fuer target nur text)
            author_ids = {a.get('{http://www.w3.org/XML/1998/namespace}id') for a in author_el}
            if target not in author_ids:
                raise ValueError(
                    f"{work_id}: <note type=\"attribution\" target=\"{note_el.get('target')}\"> "
                    f"zeigt auf keinen <author> mit diesem xml:id")
            if target in notes_by_target:
                raise ValueError(
                    f"{work_id}: zwei <note type=\"attribution\"> mit dem Ziel {target}")
            notes_by_target[target] = ' '.join(''.join(note_el.itertext()).split())
        attributions = []
        for a_el in author_el:
            # itertext() plus Whitespace-Kollaps (#228), dieselbe Lesart wie in
            # build-corpus-index.py. works.xml traegt bei work_563 den
            # Autornamen ueber zwei eingerueckte Zeilen; .text liess den
            # Umbruch samt Einrueckung bis in api/works/work_563.json durch.
            # XML-Einrueckung ist beliebig, die Normalisierung gehoert deshalb
            # zum Leser.
            a_text = ' '.join(''.join(a_el.itertext()).split()) or None
            a_ref = a_el.get('ref')
            attribution = {'ref': a_ref, 'name': a_text or a_ref or "Unbekannt"}
            if a_el.get('ana'):
                attribution['status'] = a_el.get('ana')
            if a_el.get('role'):
                attribution['role'] = a_el.get('role')
            note_text = notes_by_target.get(a_el.get('{http://www.w3.org/XML/1998/namespace}id') or '')
            if note_text:
                attribution['note'] = note_text
            attributions.append(attribution)

        # author/authorRef: der erste Autor ohne Rolle und ohne verworfenen
        # Status (Kompatibilitaetsfeld; wer alle Zuschreibungen braucht, liest
        # attributions).
        first = next((a for a in attributions if is_counting_author(a)), None)
        author_ref = first['ref'] if first else None
        author = (first['name'] if first else None) or author_ref or "Unbekannt"

        # Extract genre references (<ptr target="genres.xml#genre_ID"/>)
        # Genre label text is resolved from genres.xml via _genre_names lookup
        genre_ptrs = work_el.xpath('./tei:ptr[contains(@target, "genres.xml#")]', namespaces=ns)
        genres = []
        for ptr in genre_ptrs:
            target = ptr.get('target')
            if target:
                genre_id = target.split('#')[1] if '#' in target else target
                genre_text = _genre_names.get(genre_id, '')
                genres.append({
                    'id': genre_id,
                    'text': genre_text
                })

        # Extract biblStruct elements (bibliographic sources)
        bibl_struct_els = work_el.xpath('.//tei:biblStruct', namespaces=ns)
        bibl_structs = []
        for bibl_struct in bibl_struct_els:
            key = bibl_struct.get('key')
            corresp = bibl_struct.get('corresp')
            # Get full text content (normalized whitespace)
            text_content = ' '.join(bibl_struct.itertext()).strip()
            text_content = ' '.join(text_content.split())  # Normalize whitespace

            if key:
                bibl_structs.append({
                    'key': key,
                    'corresp': corresp,
                    'textContent': text_content
                })

        # Extract Handschriftencensus link
        hc_el = work_el.xpath('.//tei:idno[@type="handschriftencensus"]', namespaces=ns)
        handschriftencensus = hc_el[0].text.strip() if hc_el and hc_el[0].text else None

        # Extract GND identifier (for works)
        gnd_el = work_el.xpath('.//tei:idno[@type="GND"]', namespaces=ns)
        gnd = None
        if gnd_el and gnd_el[0].text:
            gnd_text = gnd_el[0].text.strip()
            # Extract just the ID if it's a full URL
            if 'gnd/' in gnd_text:
                gnd = gnd_text.split('gnd/')[-1]
            else:
                gnd = gnd_text

        # Extract Wikidata identifier (for works)
        wikidata_el = work_el.xpath('.//tei:idno[@type="wikidata"]', namespaces=ns)
        wikidata = None
        if wikidata_el and wikidata_el[0].text:
            wikidata_text = wikidata_el[0].text.strip()
            # Extract just the Q-ID if it's a full URL
            if '/entity/' in wikidata_text:
                wikidata = wikidata_text.split('/entity/')[-1]
            else:
                wikidata = wikidata_text

        works.append({
            'id': work_id,
            'title': main_title,
            'titles': titles,
            'sigle': sigle,
            'sigles': sigles,
            'author': author,
            'authorRef': author_ref,
            'attributions': attributions,
            'genres': genres,
            'biblStructs': bibl_structs,
            'handschriftencensus': handschriftencensus,
            'gnd': gnd,
            'wikidata': wikidata,
            'normalized': normalize_mhg(main_title)
        })

    print(f"   Found {len(works)} works")
    return works


def parse_concepts():
    """Parse concepts.xml to extract concepts from taxonomy categories."""
    print("💡 Parsing concepts.xml...")
    concepts_file = AUTHORITY_DIR / 'concepts.xml'

    if not concepts_file.exists():
        print(f"⚠️  Warning: {concepts_file} not found, skipping")
        return []

    tree = etree.parse(str(concepts_file))
    ns = get_namespaces(tree)
    TEI = '{http://www.tei-c.org/ns/1.0}'

    concepts = []
    # Find all category elements with concept_ prefix
    category_els = tree.findall(f'.//{TEI}category')

    for category_el in category_els:
        category_id = category_el.get('{http://www.w3.org/XML/1998/namespace}id')
        if not category_id:
            category_id = category_el.get('id')

        # Filter by concept_ prefix
        if not category_id or 'concept_' not in category_id:
            continue

        # Extract terms from catDesc
        catdesc_el = category_el.find('.//tei:catDesc', namespaces=ns)
        if catdesc_el is None:
            continue

        # Find German and English terms — primary vs. alternative kept separate
        # so the autocomplete can match synonyms without overwriting the primary
        # label (Issue #113-Followup, KZW 2026-05-18).
        term_els = catdesc_el.findall('.//tei:term', namespaces=ns)
        term_de = ''
        term_en = ''
        alt_de = []
        alt_en = []

        for term_el in term_els:
            lang = term_el.get('{http://www.w3.org/XML/1998/namespace}lang')
            ttype = term_el.get('type')
            text = term_el.text.strip() if term_el.text else ''
            if not text:
                continue
            if lang == 'de':
                if ttype == 'alternative':
                    alt_de.append(text)
                elif not term_de:
                    term_de = text
            elif lang == 'en':
                if ttype == 'alternative':
                    alt_en.append(text)
                elif not term_en:
                    term_en = text

        if not term_de:
            continue

        concept_entry = {
            'id': category_id,
            'termDE': term_de,
            'termEN': term_en,
            'normalized': normalize_mhg(term_de)
        }
        if alt_de:
            concept_entry['altDE'] = alt_de
            concept_entry['altNormalized'] = [normalize_mhg(t) for t in alt_de]
        if alt_en:
            concept_entry['altEN'] = alt_en
        concepts.append(concept_entry)

    print(f"   Found {len(concepts)} concepts")
    return concepts


def _direct_parents(closure):
    """
    Transitive reduction of the genre polyhierarchy (#361).

    genres.xml stores the full transitive closure: every <ptr type="broader">
    set names all ancestors, not just the nearest ones. A parent p of x is
    direct exactly when no other parent q of x already has p among its own
    ancestors. Everything else is a shortcut edge that the tree view must not
    draw, or the hierarchy collapses into a flat list.

    Returns id -> sorted list of direct parent ids. Result is a DAG, not a
    tree: 171 of 615 categories keep more than one direct parent, and that is
    the point of the typology (Predigtmaerlein is both Maere and Predigt).
    """
    direct = {}
    for cid, parents in closure.items():
        direct[cid] = sorted(
            p for p in parents
            if not any(q != p and p in closure.get(q, ()) for q in parents)
        )
    return direct


def parse_genres():
    """Parse genres.xml to extract genres from taxonomy categories."""
    print("🎭 Parsing genres.xml...")
    genres_file = AUTHORITY_DIR / 'genres.xml'

    if not genres_file.exists():
        print(f"⚠️  Warning: {genres_file} not found, skipping")
        return []

    tree = etree.parse(str(genres_file))
    ns = get_namespaces(tree)
    TEI = '{http://www.tei-c.org/ns/1.0}'

    genres = []
    closure = {}  # #361: genre_id -> all ancestors, as stored in genres.xml
    # Find all category elements with genre_ prefix
    category_els = tree.findall(f'.//{TEI}category')

    for category_el in category_els:
        category_id = category_el.get('{http://www.w3.org/XML/1998/namespace}id')
        if not category_id:
            category_id = category_el.get('id')

        # Filter by genre_ prefix
        if not category_id or 'genre_' not in category_id:
            continue

        # Extract terms from catDesc
        catdesc_el = category_el.find('.//tei:catDesc', namespaces=ns)
        if catdesc_el is None:
            continue

        # #361: collect the stored ancestor set before any filtering below, so
        # the reduction sees the same graph that genres.xml describes.
        closure[category_id] = {
            (ptr.get('target') or '')[1:]
            for ptr in catdesc_el.findall('tei:ptr[@type="broader"]', namespaces=ns)
            if (ptr.get('target') or '').startswith('#')
        }

        # Find German and English terms — primary vs. alternative kept separate
        # so the alternative never overwrites the primary label (same last-wins
        # bug as in concepts, fixed there under #113-Followup; genres analog
        # affected 250 categories where <term type="alternative"> follows the
        # primary term).
        term_els = catdesc_el.findall('.//tei:term', namespaces=ns)
        term_de = ''
        term_en = ''
        alt_de = []
        alt_en = []

        for term_el in term_els:
            lang = term_el.get('{http://www.w3.org/XML/1998/namespace}lang')
            ttype = term_el.get('type')
            text = term_el.text.strip() if term_el.text else ''
            if not text:
                continue
            if lang == 'de':
                if ttype == 'alternative':
                    alt_de.append(text)
                elif not term_de:
                    term_de = text
            elif lang == 'en':
                if ttype == 'alternative':
                    alt_en.append(text)
                elif not term_en:
                    term_en = text

        if not term_de:
            continue

        genre_entry = {
            'id': category_id,
            'termDE': term_de,
            'termEN': term_en,
            'normalized': normalize_mhg(term_de)
        }
        if alt_de:
            genre_entry['altDE'] = alt_de
            genre_entry['altNormalized'] = [normalize_mhg(t) for t in alt_de]
        if alt_en:
            genre_entry['altEN'] = alt_en
        genres.append(genre_entry)

    # #361: attach the direct parents. Computed over the full closure, then
    # restricted to genres that survived the filters above, so the tree view
    # never gets an id it cannot resolve.
    kept = {g['id'] for g in genres}
    direct = _direct_parents(closure)
    verwaist = sorted(
        p for cid in kept for p in direct.get(cid, ()) if p not in kept
    )
    if verwaist:
        raise SystemExit(
            "genres.xml: %d direct parent(s) point at categories that are not "
            "in the index, e.g. %s. Fix the data before building."
            % (len(verwaist), ', '.join(verwaist[:5]))
        )
    for genre in genres:
        parents = direct.get(genre['id'], [])
        if parents:
            genre['parents'] = parents

    roots = sum(1 for g in genres if not g.get('parents'))
    edges = sum(len(g.get('parents', ())) for g in genres)
    print(f"   Found {len(genres)} genres "
          f"({edges} direct parent edges, {roots} roots)")
    return genres


def parse_names():
    """Parse names.xml to extract proper names from taxonomy categories."""
    print("📛 Parsing names.xml...")
    names_file = AUTHORITY_DIR / 'names.xml'

    if not names_file.exists():
        print(f"⚠️  Warning: {names_file} not found, skipping")
        return []

    tree = etree.parse(str(names_file))
    ns = get_namespaces(tree)
    TEI = '{http://www.tei-c.org/ns/1.0}'

    names = []
    # Find all category elements with name_ prefix
    category_els = tree.findall(f'.//{TEI}category')

    for category_el in category_els:
        category_id = category_el.get('{http://www.w3.org/XML/1998/namespace}id')
        if not category_id:
            category_id = category_el.get('id')

        # Filter by name_ prefix
        if not category_id or 'name_' not in category_id:
            continue

        # Extract terms from catDesc
        catdesc_el = category_el.find('.//tei:catDesc', namespaces=ns)
        if catdesc_el is None:
            continue

        # Find German and English terms
        term_els = catdesc_el.findall('.//tei:term', namespaces=ns)
        term_de = ''
        term_en = ''

        for term_el in term_els:
            lang = term_el.get('{http://www.w3.org/XML/1998/namespace}lang')
            if lang == 'de':
                term_de = term_el.text.strip() if term_el.text else ''
            elif lang == 'en':
                term_en = term_el.text.strip() if term_el.text else ''

        if not term_de:
            continue

        # Extract concept pointers (for semantic connections)
        concept_ptrs = category_el.xpath('.//tei:ptr[contains(@target, "concepts.xml#")]', namespaces=ns)
        concept_ids = []
        for ptr in concept_ptrs:
            target = ptr.get('target')
            if target and '#' in target:
                concept_ids.append(target.split('#')[1])

        names.append({
            'id': category_id,
            'termDE': term_de,
            'termEN': term_en,
            'conceptIds': concept_ids if concept_ids else None,
            'normalized': normalize_mhg(term_de)
        })

    print(f"   Found {len(names)} names")
    return names


def parse_variants(known_lemma_ids):
    """Parse variants.xml to extract orthographic variants.

    known_lemma_ids: IDs der Lemmata aus lexicon.xml (siehe Kandidatenauswahl unten).
    """
    print("🔤 Parsing variants.xml...")
    variants_file = AUTHORITY_DIR / 'variants.xml'

    if not variants_file.exists():
        print(f"⚠️  Warning: {variants_file} not found, skipping")
        return {}, {}

    tree = etree.parse(str(variants_file))
    ns = get_namespaces(tree)
    TEI = '{http://www.tei-c.org/ns/1.0}'

    # normalized_variant -> {lemma_id: Tokens}. Die Einfuegereihenfolge beider
    # dicts ist die Dokumentordnung von variants.xml und bricht Gleichstaende.
    counts = {}
    entry_els = tree.findall(f'.//{TEI}entry')

    for entry in entry_els:
        # Get lemma reference from corresp attribute
        lemma_ref = entry.get('corresp')
        if not lemma_ref:
            lemma_ref = entry.get('lemmaRef')  # Fallback
        if not lemma_ref:
            continue

        # Extract lemma ID from reference (e.g., "lexicon.xml#lemma_879" -> "lemma_879")
        if '#' in lemma_ref:
            lemma_id = lemma_ref.split('#')[1]
        else:
            lemma_id = lemma_ref.lstrip('#')

        # Get all orthographic forms (using <form> elements, not <orth>)
        form_els = entry.xpath('.//tei:form', namespaces=ns)

        for form_el in form_els:
            variant = form_el.text
            if not variant:
                continue

            variant = variant.strip()
            normalized_variant = normalize_mhg(variant)

            # n = Korpus-Tokens dieses Typs unter dem Lemma (extract-variants.py).
            # Ein fehlendes oder kaputtes n ist ein harter Fehler: ohne es
            # liesse sich die Reihenfolge der Kandidaten nicht bilden und der
            # Build fiele still auf die Dokumentordnung zurueck.
            n_raw = form_el.get('n')
            if n_raw is None or not n_raw.isdigit():
                sys.exit(f"❌ ERROR: variants.xml: <form> {form_el.get('{http://www.w3.org/XML/1998/namespace}id')} "
                         f"unter {lemma_id} hat kein gueltiges @n ({n_raw!r}); "
                         f"python scripts/sync/extract-variants.py --apply ausfuehren")

            per_lemma = counts.setdefault(normalized_variant, {})
            per_lemma[lemma_id] = per_lemma.get(lemma_id, 0) + int(n_raw)

    # ADR-021 / Vorschrift B: je normalisierter Form alle Kandidaten, geordnet
    # nach den Korpus-Tokens DIESER Form unter dem Lemma, nicht nach der
    # Gesamthaeufigkeit des Lemmas. sorted() ist stabil: bei Gleichstand
    # gewinnt die Dokumentordnung (die kleinere Lemmanummer).
    #
    # Kandidaten ohne Eintrag in lexicon.xml (hängende Verweise, #115) scheiden
    # aus, solange die Form ein bekanntes Lemma hat: ein solcher Kandidat liesse
    # sich weder anzeigen noch verlinken und wuerde sonst, mit vielen Tokens,
    # vor das echte Lemma rutschen (halap, chana). Hat die Form nur unbekannte
    # Lemmata, bleibt es bei der Rangfolge unter ihnen.
    variants = {}      # normalized_variant -> erster Kandidat (Abwaertskompatibilitaet)
    candidates = {}    # normalized_variant -> [lemma_id, ...], nur bei mehr als einem
    for normalized_variant, per_lemma in counts.items():
        pool = [lid for lid in per_lemma if lid in known_lemma_ids] or list(per_lemma)
        ranked = sorted(pool, key=lambda lid: -per_lemma[lid])
        variants[normalized_variant] = ranked[0]
        if len(ranked) > 1:
            candidates[normalized_variant] = ranked

    print(f"   Found {len(variants)} variant mappings, {len(candidates)} with more than one candidate")
    return variants, candidates


def load_corpus_lemma_ids():
    """Lemma-IDs mit mindestens einem Korpusbeleg, aus data/corpus-index.json.gz.

    Quelle fuer lemma.noCorpus (#228, KZW 01.10.2026: abgeleitet, nicht in
    lexicon.xml gespeichert). Der Authority-Build haengt damit vom Korpus-Index
    ab, deshalb scheitert er hart statt still 0 oder alles zu liefern: Datei
    fehlt, keine lemmaIndex, oder ihre Version passt nicht zum Versionsliteral
    in build-corpus-index.py (also ein veralteter Stand).
    """
    if not CORPUS_INDEX_FILE.exists():
        sys.exit(f"❌ ERROR: {CORPUS_INDEX_FILE} fehlt. Zuerst python scripts/build-corpus-index.py "
                 f"(Lifecycle: Korpus-Index vor Authority-Index).")
    expected = re.search(r"'version'\s*:\s*'([0-9]+\.[0-9]+\.[0-9]+)'",
                         CORPUS_BUILD_SCRIPT.read_text(encoding='utf-8'))
    if not expected:
        sys.exit(f"❌ ERROR: kein Versionsliteral in {CORPUS_BUILD_SCRIPT} gefunden")
    with gzip.open(CORPUS_INDEX_FILE, 'rt', encoding='utf-8') as f:
        corpus = json.load(f)
    if corpus.get('version') != expected.group(1):
        sys.exit(f"❌ ERROR: {CORPUS_INDEX_FILE} traegt Version {corpus.get('version')}, "
                 f"build-corpus-index.py erwartet {expected.group(1)}: veralteter Korpus-Index, "
                 f"zuerst python scripts/build-corpus-index.py")
    lemma_index = corpus.get('lemmaIndex')
    if not isinstance(lemma_index, dict) or len(lemma_index) < 10000:
        sys.exit(f"❌ ERROR: {CORPUS_INDEX_FILE}: lemmaIndex fehlt oder ist unplausibel klein "
                 f"({len(lemma_index) if isinstance(lemma_index, dict) else type(lemma_index).__name__})")
    return set(lemma_index)


def load_lemma_pos():
    """Teil-Tag-Zaehlung je Lemma aus data/lemma-pos.json.gz (#462).

    Quelle fuer lemma.pos und lemma.posAll. Die Datei kommt aus
    scripts/build-lemma-pos.py, das tei/ liest; dieser Build liest tei/ nicht
    (G3, 10.10.2026). Fehlt sie, scheitert der Build hart: ein stilles Weglassen
    lieferte wieder die Lexikonreihenfolge und sah aus wie ein Ergebnis.
    Ob sie zum Korpus passt, prueft der Freshness-Schritt in data-integrity.yml
    (build-lemma-pos.py --check), nicht dieser Build.
    """
    if not LEMMA_POS_FILE.exists():
        sys.exit(f"❌ ERROR: {LEMMA_POS_FILE} fehlt. Zuerst python scripts/build-lemma-pos.py "
                 f"(Lifecycle: lemma-pos vor Authority-Index).")
    with gzip.open(LEMMA_POS_FILE, 'rt', encoding='utf-8') as f:
        counts = json.load(f)
    if not isinstance(counts, dict) or len(counts) < 10000:
        sys.exit(f"❌ ERROR: {LEMMA_POS_FILE}: unplausibel klein oder kein Objekt "
                 f"({len(counts) if isinstance(counts, dict) else type(counts).__name__})")
    if not all(k.startswith('lemma_') and isinstance(v, dict) and v for k, v in counts.items()):
        sys.exit(f"❌ ERROR: {LEMMA_POS_FILE}: Eintrag ohne lemma_-Schluessel oder ohne Zaehlung")
    return counts


def apply_corpus_pos(lemmata, lemma_pos):
    """Ordnet posAll nach Korpushaeufigkeit und leitet pos daraus ab (#462).

    - Nur Lemmata mit mehr als einer Lexikonwortart werden angefasst: bei einer
      einzigen steht nichts zu ordnen, und pos bleibt die Lexikonangabe.
    - posAll behaelt genau die Lexikonwerte. Sortiert wird absteigend nach der
      Zahl der Tokens, die den Teil-Tag tragen, Gleichstand und fehlender
      Korpusbeleg nach Lexikonreihenfolge. Ein Korpus-Tag, den das Lexikon nicht
      fuehrt, kommt nicht hinzu und zaehlt nicht.
    - pos ist das erste Element von posAll: der haeufigste Korpusteil, bei
      Gleichstand oder ohne Beleg die frueheste Lexikonangabe unter den
      Gleichstaendigen.
    Rueckgabe: (Lemmata mit geaendertem pos, Lemmata mit geaenderter posAll-Reihenfolge).
    """
    pos_changed = order_changed = 0
    for lemma in lemmata:
        pos_all = lemma['posAll']
        if len(pos_all) < 2:
            continue
        counts = lemma_pos.get(lemma['id'])
        if not counts:
            continue
        ranked = sorted(pos_all, key=lambda tag: (-counts.get(tag, 0), pos_all.index(tag)))
        if ranked != pos_all:
            order_changed += 1
        if ranked[0] != lemma['pos']:
            pos_changed += 1
        lemma['posAll'] = ranked
        lemma['pos'] = ranked[0]
    return pos_changed, order_changed


def build_performance_maps(lemmata, works, concepts, genres):
    """
    Build performance Maps for fast lookups in the playground.
    These Maps are used by AuthorityExplorers.js for:
    - Concept → Lemmas mapping
    - Genre → Works mapping

    The genre hierarchy used to live here too, as a third map holding parent
    *names* and the full transitive closure. It was dropped in #361: the tree
    view needs ids and direct parents, and both now sit on the genre entries
    themselves (see parse_genres).
    """
    print("\n🗺️  Building performance Maps...")

    maps = {
        'conceptToLemmas': {},
        'genreToWorks': {}
    }

    # 1. Build conceptToLemmas map
    # Map concept IDs to lists of lemma IDs
    # NEW: Now we have this data from lemma senses!
    for lemma in lemmata:
        if not lemma.get('senses'):
            continue

        lemma_id = lemma['id']
        for sense in lemma['senses']:
            if not sense.get('conceptIds'):
                continue

            for concept_id in sense['conceptIds']:
                if concept_id not in maps['conceptToLemmas']:
                    maps['conceptToLemmas'][concept_id] = []
                # Deduplicate: only add each lemma once per concept
                # (fixes bug in old version that counted same lemma multiple times)
                if lemma_id not in maps['conceptToLemmas'][concept_id]:
                    maps['conceptToLemmas'][concept_id].append(lemma_id)

    print(f"   Built conceptToLemmas: {len(maps['conceptToLemmas'])} concepts mapped to lemmas")

    # 2. Build genreToWorks map
    # Map genre IDs to lists of work IDs
    # NEW: Now we have this data from work genres!
    for work in works:
        if not work.get('genres'):
            continue

        work_id = work['id']
        for genre_ref in work['genres']:
            genre_id = genre_ref['id']
            if genre_id not in maps['genreToWorks']:
                maps['genreToWorks'][genre_id] = []
            if work_id not in maps['genreToWorks'][genre_id]:
                maps['genreToWorks'][genre_id].append(work_id)

    print(f"   Built genreToWorks: {len(maps['genreToWorks'])} genres mapped to works")

    return maps


def build_index():
    """Build complete authority index."""
    print("\n🔨 Building authority index...")
    print(f"Authority files directory: {AUTHORITY_DIR}")

    # Reset module-level caches (safe for repeated calls in test harnesses)
    global _person_works, _genre_names
    _person_works = {}
    _genre_names = {}

    # Parse all authority files
    # works before persons: person→works map is derived from works.xml <author @ref>
    contrib_namen = load_contributor_names()
    lemmata = parse_lexicon(contrib_namen)
    n_pos, n_order = apply_corpus_pos(lemmata, load_lemma_pos())
    print(f"   pos aus dem Korpus: {n_pos:,} Lemmata mit geaendertem pos, "
          f"{n_order:,} mit geaenderter posAll-Reihenfolge")
    works = parse_works()
    _build_person_works_map(works)
    persons = parse_persons()
    concepts = parse_concepts()
    genres = parse_genres()
    names = parse_names()
    variants, variant_candidates = parse_variants({lemma['id'] for lemma in lemmata})

    # noCorpus nur dort, wo es zutrifft; sonst fehlt das Feld (Indexgroesse)
    corpus_lemma_ids = load_corpus_lemma_ids()
    n_no_corpus = 0
    for lemma in lemmata:
        if lemma['id'] not in corpus_lemma_ids:
            lemma['noCorpus'] = True
            n_no_corpus += 1
    print(f"   Lemmata ohne Korpusbeleg (noCorpus): {n_no_corpus:,}")

    # Build performance Maps for fast lookups
    performance_maps = build_performance_maps(lemmata, works, concepts, genres)

    # Build index structure
    index = {
        'version': '1.11.12',  # 1.2.0: Authority migration (genre ptrs, person-works derivation, Frauendienst split). 1.2.1: WZB-Lemmata + Varianten + Werk-Eintrag. 1.2.2: #104 FLG/FLG1-Werk-Titel + work_571 biblStruct auf Vollmann-Profe/Neumann 1990. 1.3.0: #113-Followup — alternative-Terms in concepts.xml getrennt von Primär-Term (altDE/altEN/altNormalized) statt last-wins-Overwrite. 1.4.0: #44/#115 variants.xml aus Korpus regeneriert via scripts/sync/extract-variants.py (+64.287 Formen, 192.472→256.759). 1.4.1: #125 deterministischer Build (generatedAt entfernt, gzip mtime=0). 1.4.2: #143 HH-Genre-Korrektur (Marienleben → Geistliche Rede, work_137). 1.4.3: #143 APO-Gattungs-Metadaten nach Terrahe (work_568: Prosaroman/Antikenroman/Liebes-Abenteuerroman/Exempel/Fürstenspiegel). 1.4.4: #115 Kategorie-A-Stub-Backfill (+125 Lemma-Stubs in lexicon.xml). 1.5.0: Audit #5 — parse_genres last-wins-Fix: alternative-Terms überschreiben den Primär-Term nicht mehr (250 Kategorien korrigiert), altDE/altEN/altNormalized analog concepts. 1.6.0: #161 posAll[] — alle <pos>-Werte eines Lemmas (Multi-POS wie lemma_79188 salve NOM+VRB), pos bleibt Erstwert. 1.6.1: #189 GWTK-Pilot — variants.xml +2 Typen (rotte/rotten unter lemma_4954) + GWTK-Formen-Zuwachs aus der Neu-Annotation. 1.6.2: #224 NFC-Unicode-Komposition im Normalizer — zerlegte Umlaute (o + U+0308) werden jetzt komponiert, bevor die Umlaut-Regeln greifen; korrigiert 'hugo von mühldorf' zu 'hugo von muehldorf' in persons.xml (die Quelldatei traegt dort ein zerlegtes ue). 1.6.3: #235 kaputte Tilden in URLs (kombinierendes U+0303 hinter einem Leerzeichen statt ASCII-Tilde) in 24 works.xml-Notizen repariert; die gleichen Notizen stehen im TEI-Header, dort ohne Indexwirkung. 1.6.4: #138 814 Strophenziffern aus dem HUG-Verstext entfernt (706 davon pos=DIG, 108 unannotiert); variants.xml verliert dadurch den Typ type_195524 'cxlvix', der nur in HUG vorkam. 1.6.5: #236 FR3-Metadaten auf den Supplementband 2000 umgestellt (ISBN 3-525-82504-8, Hrsg. Haustein/Stackmann, Reihenband 232) und Zotero-Title-Case 'Teil Ii'/'Teil Iii' repariert; variants.xml unveraendert. 1.7.0: kuratierte Lemma-Angaben im Index: lemma.origin (Herkunftssprache aus <etym type="borrowing">, Schicht B von #28) sowie sense.definition und sense.comment (Prosa aus <def> bzw. <note type="comment">), jeweils nur wenn im Lexikon vorhanden. Erster Eintrag: lemma_37818 Abba (aramaeische Gottesanrede, KZW 30.07.2026). 1.7.1: #228 works.xml-Autornamen werden wie im Korpus-Index mit itertext() und Whitespace-Kollaps gelesen; work_563 trug den Umbruch der XML-Einrueckung bis in api/works/work_563.json. 1.8.0: #307 altNames/altNormalized je Person aus persons.xml persName[@type="alternative"] (134 Formen bei 80 Personen, nach exaktem Text auf 100 dedupliziert); die beiden Listen sind index-parallel, xml:lang wird nicht indexiert. 1.8.1: #193 Baustein 1 — lemma_3036 Ingliart von Personenname auf Pferdename umklassifiziert (concept_21012000 Maennlich/Mann + concept_23112500 Personennamen raus, concept_14012100 Haustiere/Namen + concept_23221000 Pferd und Reiten/Namen rein, wie bei den neun anderen arthurischen Pferden). Belegt durch Pz. 389,26 'mit den kurzen oeren ingliart' und 398,14; Quelle Borek 2023. Der dritte Korpus-Token REN_242090_0 'ingligar von jelezie' steht in einem Ritter-Katalog und haengt vermutlich falsch an diesem Lemma; das ist ein aelterer Befund, liegt bei KZW und beruehrt die Klassifikation des Lemmas nicht. 1.9.0: #361 genre.parents[] — direkte Eltern als IDs, aus der transitiven Reduktion der in genres.xml gespeicherten vollen Hülle (3.175 Kanten → 615 Kategorien mit 0 bis 4 direkten Eltern, zwei Wurzeln, Baumtiefe 9). Ersetzt maps.genreHierarchy, das Eltern-*Namen* und die volle Hülle trug und dessen einziger Konsument die „UND“-Kette im Gattungs-Explorer war. 1.9.1: #369 Nachlauf — variants.xml verliert den Typ type_218598 'stât' unter lemma_5732. Er hing an einem einzigen Korpus-Token (SKT_502140_4), und das war ein Fehltag: 'mîn gedanc an ir vil hôhe stât' ist das Verb. Nach der Korrektur auf lemma_5710 ist der Typ unbelegt. Gleiche Mechanik wie 1.6.4 (type_195524 'cxlvix'). 1.9.2: #367 — variants.xml gewinnt zwei Typen unter lemma_7338 (waer): type_372363 fuer die Schreibung waeren (CHH) und type_372364 fuer woren (FR3). Neu gepraegt statt umgehaengt, weil eine bestehende Nummer sonst an zwei Lemmata haenge und extract-variants.py sie der haeufigeren Seite zuschlaege, also weiter dem Verb (KZW, #367). Kein Typ wird unbelegt: type_273621 faellt von 5.641 auf 5.603, type_273624 von 471 auf 470, type_273713 von 111 auf 110. 1.9.3: #216 Punkt 3, Nachtrag - variants.xml gewinnt type_372365 fuer die Schreibung frô unter lemma_7260 (RVBR). Dieselbe Mechanik und dieselbe Begruendung wie 1.9.2: neu gepraegt statt umgehaengt, denn frô ist bereits als type_25866 unter lemma_7250 (vrô 'froh') gefuehrt, und eine Nummer an zwei Lemmata schluege extract-variants.py der haeufigeren Seite zu. Kein Typ wird unbelegt. 1.9.4: #363 Hausenblase - variants.xml gewinnt 10 neu gepraegte Typen (type_372366 bis type_372375) und haengt 5 bestehende um. Neu gepraegt wird ueberall dort, wo die Schreibung auch nach der Korrektur noch das alte Lemma belegt: type_106683 'pleter' traegt 45 Tokens, 43 davon bleiben bei lemma_737 blat, ein Umhaengen risse sie mit. Umgehaengt wird nur, wo korpusweit ausschliesslich Tokens dieser Menge den Typ tragen (type_131170, type_131175, type_272472, type_272473, type_274810); dort wandert die Form zu Recht als Ganzes und das Quell-Lemma verliert sie. Ausserdem faellt lemma_27031 hasenblase aus lexicon.xml weg: der Eintrag hatte korpusweit genau einen Beleg, und der war das falsch gelesene KDO-Kompositum (KZW, #363). 1.9.5: #198 Schritt 2. <pos>NOM</pos> aus lemma_2598 haben entfernt: das Verb trug eine Nomen-Auszeichnung, und die 183 NOM-Tokens, die sie gestuetzt hatten, sind seit PR #205 und den drei jetzt entschiedenen Restfaellen restlos aufgeloest (Gegenprobe: null NOM-Tokens unter lemma_2598). Kein Sense wandert nach lemma_2593 habe: gemessen sind alle acht Senses von lemma_2598 im Korpus ausschliesslich verbal belegt, die Konzeptueberschneidung von sense_4170 mit lemma_2593_sense_4159 (Besitz) ist erwartbar, weil das Verb den Besitz ausdrueckt, den das Nomen benennt. variants.xml unveraendert. 1.9.6: #375 praegt type_372376 fuer die Schreibung waeren unter lemma_7338 (Regel aus #367: neue Nummer, nie eine bestehende umhaengen). #308 ergaenzt zwei persName type=alternative in persons.xml und dreht bei person_1249 die Hauptform: preferred ist jetzt 'Jakob von Warte' (Ansetzungsform von GND und Deutscher Biographie), 'Jakob von Wart' bleibt als belegte Alternative. person_1050 bekommt 'Heinrich von Breslau' als Alternative neben der preferred-Form 'Heinrich von Pressela'. 1.9.7: #444 work_5 Moriz von Craun verliert in works.xml den Autor Bligger von Steinach und fuehrt nur noch person_anonym. Damit faellt work_5 aus den Werken von person_227 (bleibt: work_313) und kommt zu person_anonym. Bliggers Lyrik bleibt ihm zugeordnet; variants.xml unveraendert. 1.9.8: #366, #375 und #371 in einem Lauf. variants.xml gewinnt zehn neu gepraegte Typen und haengt keinen bestehenden um (Regel aus #367): type_372377 bersige unter lemma_26988, type_372378 gehornn unter lemma_2039, type_372379 gewuertz unter lemma_7736, type_372380 hawsen unter lemma_42619, type_372381 wuerczenn und type_372382 wuertzenn unter lemma_7736, type_372383 zimendtrinttenn unter lemma_26776, type_372384 stat unter lemma_5712, type_372385 stat unter lemma_5713, type_372386 stat mit Zirkumflex unter lemma_5732. Der Fall hawsen ist der lehrreiche: die Form wird bereits als type_372368 unter lemma_49714 huesenblater gefuehrt (aus #363), ein Umhaengen haette jene Tokens mitgerissen. Formen 256.773 auf 256.783, Eintraege unveraendert 42.626, keine zusaetzliche Mehrdeutigkeit (Typen mit mehr als einem Lemma bleiben bei 1). 1.9.9: Welle A1 vom 23.09.2026 (#387, #418, #464). Fuenf neu gepraegte Variantentypen nach der Regel aus #367: type_372387 vrowe mit Breve unter lemma_7260, type_372388 vroewe unter lemma_7256, type_372389 froewen unter lemma_7250, type_372390 hawe unter lemma_2923, type_372391 hawe unter lemma_9644. type_117159 hawe unter lemma_2598 haben entfaellt, weil keines seiner 13 Tokens bei haben bleibt; ihn fuer houwe weiterzufuehren waere Umhaengen gewesen. Damit faellt die einzige Typ-ID mit mehr als einem Lemma weg (1 auf 0). Neuer Sense lemma_9644_sense_119194 (houwe als Schlag, die drei Konzepte aus lemma_2923_sense_4697). Formen 256.783 auf 256.787, Eintraege unveraendert 42.626. Laufzeit-Woerterbuch (first-wins, 234.250 Mappings beiderseits): 0 neu, 0 entfallen, 2 umgeklappt, froewen von lemma_7256 auf lemma_7250 (Korpus: 35 unter lemma_7260, 21 unter lemma_7256, 1 unter lemma_7250, also gegen Vorschrift B aus ADR-021) und hawe von lemma_2598 auf lemma_2923 (7 unter lemma_2923, 6 unter lemma_9644, B-konform). 1.9.10: #270 sense.commentRespName, der Anzeigename zu sense.commentResp, beim Build aus contributors.xml aufgeloest (ADR-018 Weg 2). contributors.xml wird dadurch gelesen, aber nicht als Sammlung indexiert; Lemma-Seite und Playground zeigen 'Kommentar von <Name>' (KZW 23.09.2026). Heute ein Kommentar, lemma_37818_sense_59052 Abba. 1.9.11: #357 lemma_3036 Ingliart bekommt einen zweiten Sense lemma_3036_sense_119195 fuer den Menschennamen (concept_21012000 Maennlich/Mann + concept_23112500 Personennamen, wie die Nachbarn Wimiligar, Rufter und Echerabant im Rennewart-Katalog). REN_242090_0 'ingligar von jelezie' zeigt mit @ana darauf, der Pferde-Sense behaelt die beiden Parzival-Belege. Entscheidung KZW 14.09.2026: kein eigenes Lemma, ein Name bezeichnet mehrere Entitaeten. Der Befund stand seit 1.8.1 offen. 1.9.12: #228 165 Lemmata geloescht, die mit der Entannotierung von Apparat und GWTK-Inhaltsangaben jeden Korpusbeleg verloren haben (neuhochdeutsche Woerter aus den Inhaltsangaben, Apparatsigel, das Ziffern-Lemma 46). lemma_66692 Mur bleibt trotz fehlender Belege, weil lemma_33528 Murouwe und lemma_66691 Murstat per etym auf ihn verweisen. variants.xml regeneriert: 275 Typen und 166 Eintraege entfallen, keiner kommt dazu, keiner wird umgehaengt. 1.9.13: #237 VTC-Editionsnachweis aus Zotero: Josef Jirecek als Mitherausgeber von FRB III, 'IV' statt 'Iv'. Nur dieses Werk; die uebrigen Aenderungen eines Online-Syncs sind bewusst nicht uebernommen. 1.9.14: #237 AA-3, Werkeintrag work_WLK (Wenzelslegende Karls IV., ostmitteldeutsche Fassung) ohne Gattung und ohne Editionsnachweis; der Nachweis kommt per Zotero-Sync (Signatur WLK), die Gattung nach KZW. 1.9.15: #270 definitionRespName und origin.respName, die Anzeigenamen zu definitionResp und origin.resp, wie 1.9.10 beim Build aus contributors.xml aufgeloest; Lemma-Seite und Playground zeigen 'Definition von <Name>' und 'Herkunftserklaerung von <Name>' (KZW 25.09.2026). Heute je eine Angabe, beide bei lemma_37818 Abba. 1.9.16: #228 Ziffern: lemma_69748 '36', lemma_69749 '42' und lemma_69750 '49' geloescht, ihr einziger Beleg war je eine Ziffer in WVV. lemma_53328 '1' bleibt mit 63 Belegen in NEIM (#453). variants.xml regeneriert: 16 Typen entfallen, keiner kommt dazu, keiner wird umgehaengt; der Sense von lemma_53328 verliert 13 verwaiste Typen in @ana. 1.9.17: #459 variants.xml regeneriert, ein Typ kommt dazu (type_372392 lenden unter lemma_3701), keiner entfaellt, keiner wird umgehaengt. 1.9.18: #378 ADR-021: variants[form] ist der erste Kandidat nach Vorschrift B (Tokens dieser Form unter dem Lemma, aus variants.xml @n) statt first-wins, und neu variantCandidates[form] = alle Kandidaten in dieser Reihenfolge, nur bei mehr als einem. #228: lemma.noCorpus (true, sonst fehlt das Feld) fuer Lemmata ohne Korpusbeleg, aus corpus-index.lemmaIndex. 1.9.19: #370 Punkt 2 variants.xml regeneriert, 461 Typen kommen dazu (type_372393 bis type_372853), keiner entfaellt, keiner wird umgehaengt; 25 Typen heben n an, 10 Formen schlagen nach Vorschrift B um. 1.9.20: #533 variants.xml regeneriert. type_273842 airt wandert von lemma_1324 ei zu lemma_4510 ort: das ist sanktioniertes Umhaengen nach 1.9.4, nicht der Fall aus #367, denn der Typ trug korpusweit genau zwei Tokens (n=2) und beide verlassen das Lemma, lemma_1324 verliert die Form airt also zu Recht ganz. Genau das war der Befund von #533. Fuer den zweiten Token (MR2, art) neu gepraegt type_372854 airt unter lemma_305, weil eine Nummer sonst an zwei Lemmata haenge und extract-variants.py sie bei 1:1 der kleineren Lemmanummer zuschlaege. 1.9.21: #28 die unbelegten Sense-Kopien lemma_38870_sense_60681 (engebrechen) und lemma_45182_sense_70456 (gebrechenhaft) mit dem Sprachkonzept concept_23123000 entfernt, der belegte JT-Sense lemma_1979_sense_31536 an gebrechen bleibt (Entscheidung KZW 10.09.2026). #228 Mur (lemma_66692) aus der etym von lemma_66691 Murstetten gestrichen, kein Ersatzziel (KZW 09.10.2026); Mur bleibt wegen lemma_33528. #216 variants.xml regeneriert (Tokenzahlen von type_64601 und type_154404). 1.9.22: #452 Zuschreibungsstatus fuer Werkautoren. works[].attributions fuehrt alle Zuschreibungen in Dokumentreihenfolge mit status (disputed, uncertain, rejected), role (adapter) und Beleg (note); works[].author/authorRef bleiben der erste Autor ohne Rolle und ohne verworfenen Status. persons[].works zaehlt alle Zuschreibungen ausser Bearbeiter und verworfenen, neu persons[].formerWorks und persons[].adaptedWorks nur wo vorhanden. Daten: BAX Anonym als Bearbeiter, CR Bligger von Steinach verworfen, RHB Anonym zuerst und Konrad umstritten, HOF/VDH ohne Anonym (KZW 08.10.2026). 1.9.23: #460 drei neue Variantentypen unter lemma_3102 (type_372855 bis type_372857), type_115155 entfaellt, n bei type_10674 und type_10676 kleiner. #461 neuer Sense lemma_1958_sense_119196 (concept_14011100). 1.9.24: #462 pos und posAll kommen aus dem Korpus (data/lemma-pos.json.gz): posAll nach absteigender Korpushaeufigkeit der Lexikonwortarten, Gleichstand und fehlender Beleg nach Lexikonreihenfolge, pos ist das erste Element (KZW 12.10.2026); Lemmata mit nur einer Lexikonwortart bleiben unveraendert. 1.9.25: #486 Editionsnachweis-Kette. Zotero-Online-Sync nach dem Wechsel auf die Title-Case-Funktion von #171 F37: 187 Titelelemente in 171 Werken bekommen ihre Grossschreibung zurueck ([lieder] zu [Lieder] 123 mal, Ii zu II, N.f. zu N.F.), kein Grossbuchstabe faellt weg. FLG wird ueber den Zotero-Schluessel ATWPNQPS zugeordnet (KZW 12.10.2026), FR3 bleibt bis zur Korrektur von MVWV5QYG auf dem Stand von 115c3a01f. 1.9.26: #554 93 Kommentare (type="comment", resp contrib_003) aus dem Glossar Kochbuchforschung in lexicon.xml. 1.9.27: #554 KZWs Pruefergebnisse vom 15.10.2026: 44 weitere Kommentare aus dem Glossar Kochbuchforschung in lexicon.xml; lemma_3725 letzen verliert die unbelegte Bedeutung 4 (sense_5899) und lemma_57919 naschen tauscht die Reihenfolge seiner Bedeutungen; neues Lemma lemma_79829 briech (breiig, Konzepte wie bri, etym-Komponente bri) mit dem Typ type_202823, den variants.xml von bri nach briech umhaengt. 1.9.28: #461 lemma_1958 gebeine bekommt zwei Senses fuer Voegel (sense_119198, concept_14021100) und Fische (sense_119199, concept_14031100); variants.xml: type_372858 jagennes unter lemma_3102 neu, type_319550 entfaellt (zwei Verbformen von jagat nach jagen), n bei type_372855 und type_10674 geaendert. 1.9.29: #462 Lexikon um 17 Wortarten bei 16 Lemmata ergaenzt, #461 neues Konzept concept_14101100 und lemma_1958_sense_119200 (Fabeltiere), variants.xml: type_372859 und type_372860 neu, type_341714 und type_350509 entfallen; pos/posAll durch geaenderte Token-@pos neu gezaehlt. 1.9.30: #486 works.xml: die biblStruct von FLG, FLG1 und FR3 nach dem Zotero-Abgleich (Textband 1990 mit Vollmann-Profe, Supplementband 2000); FR3 series_number statt volume. 1.9.31: #554 lexicon.xml: bri ohne ADJ, lerche-Notiz ohne Verweis auf lerchenvuoz, 11 historische Trefferzahlen in 9 Glossarkommentaren durch heutige Messungen ersetzt; variants.xml: type_372861 bis type_372865 neu; pos/posAll durch geaenderte Token-Lemmata neu gezaehlt. 1.9.32: #495 work_6 (Frauendienst) fuehrt zusaetzlich Minnesang und Brief. 1.9.33: #486 FLG1-analytic auf Buch 3-7 (KZW 20.10.), FLG-note um Bd. II ergaenzt. 1.9.34: #216 neues Namenlemma lemma_79830 Minne (NAM, Frau Minne) mit einem Sense; variants.xml: vier neu gepraegte Typen type_372866 bis type_372869, n bei type_14385, type_78204 und type_64100 geaendert; mynn schlaegt nach Vorschrift B von lemma_3001 auf lemma_79830 um (123 gegen 54). 1.9.35: #602 Kommentar an lemma_57919_sense_93121 (naschen, Oswald-Beleg). lemma_67230 rihtec: pos ADJ auf ADV, posAll umgeordnet (Zaehlung aus data/lemma-pos.json.gz nach den #560-Tokens). 1.9.36: #452 work_408 (HOF, VDH) fuehrt Anonym als zweiten Autor hinter dem Stricker. 1.9.37: #649 HZ-Edition aus Zotero (Schroeder 1970: Notiz, Erscheinungsort Dublin/Zuerich, 10. Aufl.; die beiden relatedItem tauschen die Reihenfolge). 1.9.38: #560 lemma_3088 jâchant bekommt die Wortart ADJ neben NOM (Julia, 27.11.2026); posAll des Lemmas wird [NOM, ADJ]. 1.9.39: Zotero-Sync mit Sortierung nach Item-Key: bei 7 Werken (KVM, RCC, SFL, TIT, FB, FH, WGA/WGI) tauschen je Sigle zwei relatedItem Platz und xml:id-Suffix, kein Inhalt aendert sich. 1.10.0: #147 Weingruesse: 21 Werke work_BRE_* in works.xml, neues Lemma lemma_79831 gesprinc (drei Senses), Variantentypen und Belegzahlen aus den 21 neuen Texten. 1.10.1: #147 Weingruesse: Belegzahlen der Variantentypen nach den Lemma-Korrekturen aus Silvan Wagners Antworten. 1.10.2: #147 Weingruesse: machtestu (lemma_8551) hat nach der Umhaengung von 51 Tokens die Haupt-Wortart VRB statt PRO. 1.10.3: #768 @corresp nach genauer Form: Belegzahlen von 606 Variantentypen verschoben (hat vs. hat mit Zirkumflex u. a.). 1.10.4: #780 Normalisierung: uebergeschriebenes e (U+0364) nach a/o/u wird wie ä/ö/ü zu ae/oe/ue; die 12 Varianten-Schluessel mit U+0364 (buͤchlin u. a.) sind damit ueber die Umlaut-Eingabe auffindbar. 1.10.5: #789 zuo (lemma_7770) bekommt ADV im Lexikon, 120 Belege der Weingruesse mit pos=ADV. 1.10.6: #139 GSP: 143 Tokens auf andere Lemmata, 26 neue Variantentypen, Belegzahlen verschoben. 1.11.0: #139 CoReMA: drei neue Werke, COR_M11 bei work_205, Belegzahlen der Varianten verschoben. 1.11.1: #139 CoReMA: 181 Lemmata nach dem Vergleich der Parallelrezepte, Belegzahlen der Varianten verschoben. 1.11.2: #139: Lemmata in aelteren Kochbuechern berichtigt, Varianten neu gezaehlt. 1.11.3: #139 CoReMA: 2.443 neue Variantentypen fuer Schreibungen mit sicherem Lemma. 1.11.4: #824: Lemmata in 152 Texten berichtigt, Varianten neu gezaehlt. 1.11.5: #139 GSP zaehlt nicht mehr zum Korpus: 52 Schreibungen entfallen, 4 Lemmata ohne Beleg. 1.11.6: #139 COR_M11: 6 Lemmata berichtigt, 8 Varianten neu gezaehlt. 1.11.7: #139 COR_W1: 11 Lemmata berichtigt, Varianten neu gezaehlt. 1.11.8: #139 COR_BS1: 5 Lemmata berichtigt, Varianten neu gezaehlt. 1.11.9: #139 COR_GR1: 14 Lemmata berichtigt, Varianten neu gezaehlt. 1.11.10: #139 15 neue Varianten zu berichtigten Lemmata. 1.11.11: #139 COR_M11: 1 Lemma berichtigt, 1 neue Variante. 1.11.12: #824 1.832 Lemmata berichtigt, neue Varianten.
        'lemmata': lemmata,
        'persons': persons,
        'works': works,
        'concepts': concepts,
        'genres': genres,
        'names': names,
        'variants': variants,
        'variantCandidates': variant_candidates,
        'maps': performance_maps  # NEW: Pre-built performance Maps
    }

    # Statistics
    total_items = len(lemmata) + len(persons) + len(works) + len(concepts) + len(genres) + len(names)
    print(f"\n📊 Statistics:")
    print(f"   Total items: {total_items:,}")
    print(f"   Lemmata: {len(lemmata):,}")
    print(f"   Persons: {len(persons):,}")
    print(f"   Works: {len(works):,}")
    print(f"   Concepts: {len(concepts):,}")
    print(f"   Genres: {len(genres):,}")
    print(f"   Names: {len(names):,}")
    print(f"   Variants: {len(variants):,}")

    return index


def save_index(index):
    """Save index to compressed JSON file."""
    print(f"\n💾 Saving to {OUTPUT_FILE}...")

    # Create data directory if needed
    DATA_DIR.mkdir(exist_ok=True)

    # Serialize to JSON (einmal encodieren — Duplikat zu build-corpus-index.py, bewusst)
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
    print(f"\n✅ Authority index saved successfully!")


def check_working_tree(directory, allow_dirty):
    """Pre-flight check: warn (or fail) when directory has uncommitted or
    untracked authority files. Prevents accidentally bundling work-in-progress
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
    parser = argparse.ArgumentParser(description="Build MHDBDB authority index from authority-files/")
    parser.add_argument(
        '--allow-dirty', action='store_true',
        help="Build even if authority-files/ has untracked or modified files (use for local tests)."
    )
    args = parser.parse_args()

    print("=" * 60)
    print("MHDBDB Authority Index Builder")
    print("=" * 60)

    check_working_tree(AUTHORITY_DIR.relative_to(PROJECT_ROOT), args.allow_dirty)

    try:
        # Build index
        index = build_index()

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
