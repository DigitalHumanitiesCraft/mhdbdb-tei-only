#!/usr/bin/env python3
"""
Sync TEI Headers from Authority Files

General-purpose tool for synchronizing authority data to TEI file headers.
Reads from authority-files/*.xml and updates corresponding TEI file headers.

Supported authority files:
- works.xml: Syncs work metadata (external IDs, biblStruct elements) to TEI headers
- persons.xml: (Future) Syncs author/person metadata
- genres.xml: (Future) Syncs genre classifications
- concepts.xml: (Future) Syncs concept annotations
- [Add more as needed]

Usage:
    # Sync all authority files
    python scripts/sync/sync_tei_headers.py --all [--dry-run]
    
    # Sync specific authority file
    python scripts/sync/sync_tei_headers.py --works [--dry-run]
    python scripts/sync/sync_tei_headers.py --persons [--dry-run]
    
    # Sync multiple specific files
    python scripts/sync/sync_tei_headers.py --works --persons [--dry-run]

Examples:
    # Preview changes from all authority files
    python scripts/sync/sync_tei_headers.py --all --dry-run
    
    # Sync only works.xml (Issue #19)
    python scripts/sync/sync_tei_headers.py --works
    
After running:
    python scripts/build-authority-index.py  # Rebuild index
"""

import sys
import re
import argparse
import logging
import unicodedata
from pathlib import Path
from lxml import etree
from typing import Dict, List, Set
from abc import ABC, abstractmethod

# Gemeinsame Korpusauswahl (#287).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from corpus_files import PROJECT_ROOT, TEI_DIR, corpus_files  # noqa: E402

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# File paths. An der Repo-Wurzel verankert wie TEI_DIR, nicht am cwd: sonst
# liest ein Aufruf aus einer anderen Kopie Header und Authority aus zwei
# verschiedenen Staenden (fehlerjournal.md 104).
AUTHORITY_DIR = PROJECT_ROOT / "authority-files"

# TEI namespace
TEI_NS = {"tei": "http://www.tei-c.org/ns/1.0"}
TEI_NS_URI = "http://www.tei-c.org/ns/1.0"
XML_NS = {"xml": "http://www.w3.org/XML/1998/namespace"}


class AuthoritySyncer(ABC):
    """Base class for syncing authority data to TEI headers"""
    
    def __init__(self, authority_file: Path, tei_dir: Path):
        self.authority_file = authority_file
        self.tei_dir = tei_dir
        self.name = authority_file.stem  # e.g., 'works', 'persons'
    
    @abstractmethod
    def load_authority_data(self) -> Dict:
        """Load data from authority file. Returns sigle → data mapping."""
        pass
    
    @abstractmethod
    def update_tei_header(self, tei_tree: etree._ElementTree, sigle: str, 
                         data: any, dry_run: bool) -> bool:
        """Update a single TEI header. Returns True if updated."""
        pass
    
    def sync_all_tei_files(self, dry_run: bool = False) -> tuple:
        """Sync all TEI files. Returns (updated_count, skipped_count)."""
        # Load authority data
        authority_data = self.load_authority_data()
        
        if not authority_data:
            logger.warning(f"No data loaded from {self.authority_file}")
            return (0, 0)
        
        logger.info(f"Loaded data for {len(authority_data)} sigles from {self.authority_file.name}")
        
        # Process TEI files
        tei_files = corpus_files(self.tei_dir, mit_ersetzten=True)
        logger.info(f"Processing {len(tei_files)} TEI files for {self.name}...")
        
        updated_count = 0
        skipped_count = 0
        
        for tei_file in tei_files:
            # Extract sigle from filename (e.g., ABG.tei.xml → ABG)
            sigle = tei_file.stem.replace('.tei', '')
            
            if sigle not in authority_data:
                logger.debug(f"No {self.name} data for {sigle}, skipping")
                skipped_count += 1
                continue
            
            if self._update_single_tei(tei_file, sigle, authority_data[sigle], dry_run):
                updated_count += 1
            else:
                skipped_count += 1
        
        logger.info(f"[{self.name}] {'Would update' if dry_run else 'Updated'} {updated_count} TEI files, skipped {skipped_count}")
        return (updated_count, skipped_count)
    
    def _update_single_tei(self, tei_file: Path, sigle: str, data: any, 
                          dry_run: bool = False) -> bool:
        """Update a single TEI file. Returns True if updated."""
        try:
            parser = etree.XMLParser(remove_blank_text=True)
            tree = etree.parse(str(tei_file), parser)
            
            # Call subclass-specific update logic
            updated = self.update_tei_header(tree, sigle, data, dry_run)
            
            if updated and not dry_run:
                # Save file
                tree.write(
                    str(tei_file),
                    encoding='utf-8',
                    xml_declaration=True,
                    pretty_print=True
                )
                logger.debug(f"[{self.name}] Updated {sigle}")
            elif updated and dry_run:
                logger.debug(f"[{self.name}] Would update {sigle}")
            
            return updated
            
        except Exception as e:
            logger.error(f"[{self.name}] Error updating {tei_file}: {e}")
            return False


def extract_id_from_url(url: str, id_type: str) -> str:
    """
    Extract compact ID from full URL.

    Examples:
        http://www.handschriftencensus.de/werke/217 → '217'
        https://d-nb.info/gnd/4467770-4 → '4467770-4'
        http://www.wikidata.org/entity/Q2643537 → 'Q2643537'
    """
    if not url:
        return None
    return url.rstrip('/').rsplit('/', 1)[-1]


class WorksSyncer(AuthoritySyncer):
    """Syncs all work metadata from works.xml to TEI headers"""

    def load_authority_data(self) -> Dict[str, Dict]:
        """
        Load work data from works.xml. Returns sigle → work data mapping.

        Returns:
            {
                'ABG': {
                    'work_id': 'work_89',
                    'handschriftencensus': '217',
                    'gnd': '4467770-4',
                    'wikidata': 'Q2643537',
                    'biblStructs': [<Element biblStruct...>]
                },
                ...
            }

        Nebenbei wird `self.work_by_id_and_sigle` gefuellt, geschluesselt nach
        (work_id, sigle). Beide Teile des Schluessels sind noetig: die work_id,
        weil eine Sigle nicht eindeutig ein Werk identifiziert, und die Sigle,
        weil `biblStructs` nach `@key = sigle` gefiltert ist und sich damit
        innerhalb desselben Werks je Sigle unterscheidet. 70 der 585 Werke
        tragen mehr als eine Sigle, und die Zahl der biblStruct weicht dort
        tatsaechlich ab (work_205: DES2 hat 1, GSP hat 2; work_668: WG 1,
        WGA 2, WGI 2). Eine Ablage allein nach work_id hielte den Datensatz
        der zuletzt gelesenen Sigle und haenge einer Datei die Bibliographie
        einer anderen an.

        Warum es die zweite Ablage ueberhaupt braucht: TRO traegt sowohl
        work_69 (Konrad von Wuerzburg,
        'Trojanerkrieg') als auch work_c7da236c-... (die anonyme
        'Trojanerkrieg'-Fortsetzung), weil die Datei tei/TRO.tei.xml beide
        Texte enthaelt (Ausgabe Keller 1858, Verse 1 bis 49861). Bei einer
        Doppel-Sigle gewann hier frueher der letzte Eintrag in
        Dokumentreihenfolge, und der Sync schrieb TRO die Identifier der
        Fortsetzung in den Header (#395). Eindeutig ist stattdessen das
        @corresp am msIdentifier, siehe update_tei_header.
        Gemessen am 07.09.2026: 667 von 667 Korpusdateien tragen @corresp,
        alle 667 zeigen auf eine in works.xml definierte work_id, und genau
        eine (TRO) weicht von der Sigle-Aufloesung ab.
        """
        sigle_to_work = {}
        self.work_by_id_and_sigle = {}

        tree = etree.parse(str(self.authority_file))
        root = tree.getroot()

        # Find all work entries
        works = root.xpath('//tei:bibl[starts-with(@xml:id, "work_")]', namespaces=TEI_NS)

        for work in works:
            work_id = work.get(f"{{{XML_NS['xml']}}}id")

            # Get all sigles for this work (one work can have multiple sigles)
            sigle_elems = work.xpath('.//tei:idno[@type="sigle"]', namespaces=TEI_NS)
            if not sigle_elems:
                continue

            # Extract external IDs (work-level, shared by all sigles)
            handschriftencensus_elem = work.xpath('.//tei:idno[@type="handschriftencensus"]', namespaces=TEI_NS)
            gnd_elem = work.xpath('.//tei:idno[@type="GND"]', namespaces=TEI_NS)
            wikidata_elem = work.xpath('.//tei:idno[@type="wikidata"]', namespaces=TEI_NS)

            handschriftencensus_id = extract_id_from_url(
                handschriftencensus_elem[0].text if handschriftencensus_elem else None,
                'handschriftencensus'
            )
            gnd_id = extract_id_from_url(
                gnd_elem[0].text if gnd_elem else None,
                'GND'
            )
            wikidata_id = extract_id_from_url(
                wikidata_elem[0].text if wikidata_elem else None,
                'wikidata'
            )

            # Process each sigle
            for sigle_elem in sigle_elems:
                sigle = sigle_elem.text
                if not sigle:
                    continue

                # Find biblStructs where @key matches this sigle
                biblstructs = work.xpath(f'.//tei:biblStruct[@key="{sigle}"]', namespaces=TEI_NS)

                # Build work data for this sigle
                work_data = {
                    'work_id': work_id,
                    'handschriftencensus': handschriftencensus_id,
                    'gnd': gnd_id,
                    'wikidata': wikidata_id,
                    'biblStructs': biblstructs  # List of lxml Elements
                }

                if sigle in sigle_to_work:
                    logger.warning(
                        f"[works] Sigle {sigle} kommt in works.xml mehrfach vor "
                        f"({sigle_to_work[sigle]['work_id']} und {work_id}). "
                        f"Die Zuordnung ueber die Sigle ist hier mehrdeutig; "
                        f"massgeblich ist das @corresp des jeweiligen Headers."
                    )

                sigle_to_work[sigle] = work_data
                self.work_by_id_and_sigle[(work_id, sigle)] = work_data

                logger.debug(
                    f"Works: {sigle} → {work_id} "
                    f"(hc={handschriftencensus_id}, gnd={gnd_id}, wd={wikidata_id}, "
                    f"biblStructs={len(biblstructs)})"
                )

        return sigle_to_work

    def update_tei_header(self, tei_tree: etree._ElementTree, sigle: str,
                         data: Dict, dry_run: bool) -> bool:
        """
        Update TEI header with work metadata.

        Updates:
        1. External IDs in <msIdentifier>
        2. biblStruct elements in <listBibl>
        """
        root = tei_tree.getroot()
        updated = False

        # ================================================================
        # 1. Update msIdentifier with external IDs
        # ================================================================
        ms_identifier = root.xpath('//tei:teiHeader//tei:msIdentifier', namespaces=TEI_NS)
        if not ms_identifier:
            logger.warning(f"[works] {sigle}: No msIdentifier found")
            return False

        ms_identifier = ms_identifier[0]

        # Die Sigle ist nicht eindeutig (siehe load_authority_data), das
        # @corresp ist es. Wo beide auf verschiedene Werke zeigen, gilt das
        # @corresp: die Datei sagt selbst, welches Werk sie beschreibt, und
        # ihr <author> und <title> stehen daneben. Fuer 666 der 667
        # Korpusdateien aendert das nichts, weil dort beide Wege auf dasselbe
        # Werk fuehren.
        corresp = ms_identifier.get('corresp') or ''
        corresp_work_id = corresp.split('#')[-1] if '#' in corresp else ''
        if corresp_work_id and corresp_work_id != data.get('work_id'):
            # Direkter Zugriff, kein getattr mit Voreinstellung: fehlt das
            # Attribut, ist load_authority_data nicht gelaufen, und der
            # AttributeError landet als ERROR im Log von _update_single_tei.
            # Ein getattr faenge das stumm auf und fiele auf die Sigle
            # zurueck, also genau in den Fehlermodus, den dieser Zweig
            # beseitigt.
            ziel = self.work_by_id_and_sigle.get((corresp_work_id, sigle))
            if ziel is not None:
                logger.info(
                    f"[works] {sigle}: @corresp zeigt auf {corresp_work_id}, "
                    f"die Sigle-Aufloesung auf {data.get('work_id')}. "
                    f"Es gilt {corresp_work_id}."
                )
                data = ziel
            else:
                # Warnen und bei der Sigle bleiben, nicht ueberspringen: eine
                # frisch ingestete Datei traegt zunaechst ein Platzhalter-
                # @corresp (die ARI-Vorlage schreibt work_TBD, siehe
                # scripts/ingest/ari/01-convert-original-to-mhdbdb.py:93), und
                # die soll trotzdem ihre Identifier bekommen. Heute trifft der
                # Zweig auf keine der 667 Dateien zu.
                logger.warning(
                    f"[works] {sigle}: @corresp zeigt auf {corresp_work_id}, "
                    f"aber dieses Werk fuehrt die Sigle {sigle} nicht. "
                    f"Es bleibt bei der Sigle-Aufloesung "
                    f"({data.get('work_id')}); pruefe das @corresp."
                )

        if not dry_run:
            # Remove existing external ID idno elements (but keep sigle idno)
            for old_idno in ms_identifier.xpath('.//tei:idno[@type!="sigle"]', namespaces=TEI_NS):
                old_idno.getparent().remove(old_idno)

            # Add external IDs after the sigle idno
            sigle_idno = ms_identifier.xpath('.//tei:idno[@type="sigle"]', namespaces=TEI_NS)
            if sigle_idno:
                insert_after = sigle_idno[0]

                # Add handschriftencensus
                if data['handschriftencensus']:
                    hc_idno = etree.Element(f"{{{TEI_NS_URI}}}idno")
                    hc_idno.set('type', 'handschriftencensus')
                    hc_idno.text = data['handschriftencensus']
                    insert_after.addnext(hc_idno)
                    insert_after = hc_idno
                    updated = True

                # Add GND
                if data['gnd']:
                    gnd_idno = etree.Element(f"{{{TEI_NS_URI}}}idno")
                    gnd_idno.set('type', 'GND')
                    gnd_idno.text = data['gnd']
                    insert_after.addnext(gnd_idno)
                    insert_after = gnd_idno
                    updated = True

                # Add Wikidata
                if data['wikidata']:
                    wd_idno = etree.Element(f"{{{TEI_NS_URI}}}idno")
                    wd_idno.set('type', 'wikidata')
                    wd_idno.text = data['wikidata']
                    insert_after.addnext(wd_idno)
                    updated = True
        else:
            # Dry run: just check if we have data to add
            if data['handschriftencensus'] or data['gnd'] or data['wikidata']:
                updated = True

        # ================================================================
        # 2. Update biblStruct elements in listBibl
        # ================================================================
        # Find or create additional/listBibl structure
        ms_desc = root.xpath('//tei:teiHeader//tei:msDesc', namespaces=TEI_NS)
        if not ms_desc:
            logger.warning(f"[works] {sigle}: No msDesc found")
            return updated

        ms_desc = ms_desc[0]

        if not dry_run:
            # Find or create additional element
            additional = ms_desc.xpath('.//tei:additional', namespaces=TEI_NS)
            if not additional:
                additional = etree.SubElement(ms_desc, f"{{{TEI_NS_URI}}}additional")
            else:
                additional = additional[0]

            # Find or create listBibl element
            list_bibl = additional.xpath('.//tei:listBibl', namespaces=TEI_NS)
            if not list_bibl:
                list_bibl = etree.SubElement(additional, f"{{{TEI_NS_URI}}}listBibl")
            else:
                list_bibl = list_bibl[0]

            # Remove existing biblStruct elements
            for old_biblstruct in list_bibl.xpath('.//tei:biblStruct', namespaces=TEI_NS):
                old_biblstruct.getparent().remove(old_biblstruct)

            # Add biblStruct elements from works.xml (matched by @key attribute)
            import copy
            for biblstruct in data['biblStructs']:
                list_bibl.append(copy.deepcopy(biblstruct))

            if data['biblStructs']:
                updated = True
        else:
            # Dry run: check if we have biblStructs to add
            if data['biblStructs']:
                updated = True

        if updated:
            id_summary = []
            if data['handschriftencensus']:
                id_summary.append(f"hc={data['handschriftencensus']}")
            if data['gnd']:
                id_summary.append(f"gnd={data['gnd']}")
            if data['wikidata']:
                id_summary.append(f"wd={data['wikidata']}")
            id_str = ", ".join(id_summary) if id_summary else "no IDs"

            logger.debug(
                f"[works] {sigle}: {'Would update' if dry_run else 'Updated'} "
                f"({id_str}, {len(data['biblStructs'])} biblStruct(s))"
            )

        return updated


class PersonsSyncer(AuthoritySyncer):
    """Syncs person/author data from persons.xml"""
    
    def load_authority_data(self) -> Dict:
        """Load person data from persons.xml. Returns person_id → person data."""
        # TODO: Implement when needed. Until then, fail loudly rather than
        # returning {} (which the summary would render as a clean "0 updated").
        raise NotImplementedError(
            "PersonsSyncer is a declared stub (TODO). See IMPLEMENTED_SYNCERS in main()."
        )
    
    def update_tei_header(self, tei_tree: etree._ElementTree, sigle: str, 
                         data: any, dry_run: bool) -> bool:
        """Update person/author data in TEI header."""
        # TODO: Implement when needed
        return False


class GenresSyncer(AuthoritySyncer):
    """Syncs genre classifications from genres.xml"""
    
    def load_authority_data(self) -> Dict:
        """Load genre data from genres.xml."""
        # TODO: Implement when needed. Fail loudly instead of silent (0, 0).
        raise NotImplementedError(
            "GenresSyncer is a declared stub (TODO). See IMPLEMENTED_SYNCERS in main()."
        )
    
    def update_tei_header(self, tei_tree: etree._ElementTree, sigle: str, 
                         data: any, dry_run: bool) -> bool:
        """Update genre classifications in TEI header."""
        # TODO: Implement when needed
        return False


class ConceptsSyncer(AuthoritySyncer):
    """Syncs concept annotations from concepts.xml"""
    
    def load_authority_data(self) -> Dict:
        """Load concept data from concepts.xml."""
        # TODO: Implement when needed. Fail loudly instead of silent (0, 0).
        raise NotImplementedError(
            "ConceptsSyncer is a declared stub (TODO). See IMPLEMENTED_SYNCERS in main()."
        )
    
    def update_tei_header(self, tei_tree: etree._ElementTree, sigle: str, 
                         data: any, dry_run: bool) -> bool:
        """Update concept annotations in TEI header."""
        # TODO: Implement when needed
        return False


# Registry of available syncers
SYNCERS = {
    'works': WorksSyncer,
    'persons': PersonsSyncer,
    'genres': GenresSyncer,
    'concepts': ConceptsSyncer,
}

# Only these are actually implemented; the others are declared stubs (see the
# classes above). Kept explicit so an unimplemented syncer fails LOUDLY instead
# of silently returning (0, 0), which reads as "ran fine, nothing to do".
IMPLEMENTED_SYNCERS = {'works'}

# Typen, die works.xml fuer das WERK fuehrt und die der Header spiegelt.
# sigle und mwb-sigle stehen bewusst nicht dabei: die Sigle ist header-eigen
# (works.xml fuehrt sie als Schluessel, nicht als Spiegel), und mwb-sigle ist
# textzeugenspezifisch. Das MWB vergibt je Redaktion eine eigene Sigle
# (NibA, NibB, NibC, NibD im Quellenverzeichnis), waehrend works.xml
# Identifier nur je Werk kennt: work_18 traegt die vier Siglen NBB, NLA,
# NLB und NLC, und nur NLC ist NibC. Aus works.xml generiert bekaeme NLA
# die Sigle der C-Redaktion (#399, gemessen 07.09.2026).
GESPIEGELTE_TYPEN = ('handschriftencensus', 'GND', 'wikidata')


def erster_msidentifier(tei_datei: Path):
    """Den msIdentifier einer TEI-Datei lesen, ohne die ganze Datei zu parsen.

    Die Korpusdateien sind zusammen 1,4 GB, die groesste 66 MB (OVG,
    65.999.808 Bytes, dezimal wie die uebrigen Zahlen hier); ein
    vollstaendiger Parse je Datei kostet fuer ein Gate zu viel. `iterparse`
    liefert das Element, sobald sein Endtag gelesen ist, und der
    msIdentifier steht im Header. Danach wird abgebrochen.

    Returns (corresp, {typ: erster Wert}) oder (None, None).
    """
    ziel = f'{{{TEI_NS_URI}}}msIdentifier'
    try:
        for _, el in etree.iterparse(str(tei_datei), events=('end',), tag=ziel):
            werte = {}
            for idno in el.findall(f'{{{TEI_NS_URI}}}idno'):
                typ = idno.get('type')
                # erster Wert gewinnt, wie im Schreibpfad: works.xml fuehrt
                # fuer LAU zwei wikidata-IDs, und update_tei_header nimmt
                # dort ebenfalls [0]. Ein Check auf die Menge waere hier
                # dauerhaft rot, ohne dass etwas falsch ist.
                if typ in GESPIEGELTE_TYPEN and typ not in werte and idno.text:
                    werte[typ] = idno.text.strip()
            return el.get('corresp'), werte
    except etree.XMLSyntaxError as exc:
        logger.error(f"{tei_datei.name}: nicht parsebar ({exc})")
    return None, None


MSID_BLOCK = re.compile(r'<msIdentifier\b[^>]*>.*?</msIdentifier>', re.S)


def _idno_zeile(typ: str, wert: str, einzug: str, zeilenende: str) -> str:
    return f'{einzug}<idno type="{typ}">{wert}</idno>{zeilenende}'


def schreibe_werk_identifier(dry_run: bool = False) -> int:
    """--works: die gespiegelten Identifier in den msIdentifier schreiben.

    **Chirurgisch, nicht ueber lxml.** Der Weg ueber
    `etree.parse(remove_blank_text=True)` plus `tree.write(pretty_print=True)`
    setzt die Einrueckung der GANZEN Datei neu; gemessen am 07.09.2026 aendert
    ein solcher Lauf alle 667 Korpusdateien und schrumpft das Korpus von
    1.432,5 auf 1.430,6 MB, ohne dass sich inhaltlich etwas aendert. Ein Gate
    darauf waere dauerhaft rot, und die Fehlermeldung von --check verwiese auf
    ein Kommando, das mehr kaputtmacht als es repariert. Der alte Pfad
    formatiert dabei nicht nur um: er loescht die 19 mwb-sigle und aendert
    bei fuenf Dateien (AK, FR3, HZ, LUU, WZB) die Bibliographie inhaltlich. Dieselbe Begruendung
    steht in scripts/audit/drop-negative-variant-corresp.py und
    scripts/sync/build-wbnetz-lemma-list.py, die aus demselben Grund
    zeilenweise arbeiten.

    Angefasst wird ausschliesslich der msIdentifier-Block, und darin nur die
    idno der Typen in GESPIEGELTE_TYPEN. sigle und mwb-sigle bleiben stehen,
    ebenso msName, @corresp und alles ausserhalb des Blocks. Zeilenenden
    bleiben erhalten (WZB ist eine CRLF-Datei).

    Die listBibl fasst diese Funktion nicht an; das macht seit #486
    schreibe_werk_bibliographie, im selben --works-Lauf. --bibl-struct ist der
    alte Weg, der die ganze Datei neu serialisiert.
    """
    syncer = WorksSyncer(AUTHORITY_DIR / 'works.xml', TEI_DIR)
    nach_sigle = syncer.load_authority_data()
    nach_id_und_sigle = syncer.work_by_id_and_sigle

    geaendert = 0
    for tei_datei in corpus_files(TEI_DIR, mit_ersetzten=True):
        sigle = tei_datei.stem.replace('.tei', '')
        text = tei_datei.read_text(encoding='utf-8', newline='')
        treffer = MSID_BLOCK.search(text)
        if not treffer:
            logger.warning(f"[works] {sigle}: kein msIdentifier")
            continue

        block = treffer.group(0)
        corresp_m = re.search(r'\bcorresp="([^"]*)"', block)
        corresp = corresp_m.group(1) if corresp_m else ''
        work_id = corresp.split('#')[-1] if '#' in corresp else ''
        daten = nach_id_und_sigle.get((work_id, sigle)) or nach_sigle.get(sigle)
        if daten is None:
            continue

        soll = [(typ, daten[feld]) for typ, feld in
                (('handschriftencensus', 'handschriftencensus'),
                 ('GND', 'gnd'), ('wikidata', 'wikidata')) if daten.get(feld)]

        # Einzug und Zeilenende von der sigle-Zeile abschauen, damit das
        # Ergebnis aussieht wie der Rest der Datei.
        sigle_m = re.search(r'(\r?\n)([ \t]*)<idno type="sigle">', block)
        zeilenende = sigle_m.group(1) if sigle_m else '\n'
        einzug = sigle_m.group(2) if sigle_m else '            '

        # bestehende gespiegelte idno entfernen, samt ihrer eigenen Zeile
        # `<idno` mit beliebigen weiteren Attributen und auch ohne eigene
        # Zeile treffen: sonst bliebe so ein Element stehen und bekaeme das
        # neue danebengesetzt (zwei idno desselben Typs), was --check nicht
        # bemerkt, weil dort der erste Wert gewinnt. Heute 0 von 667 Faellen,
        # und schema/mhdbdb.rnc:114 laesst am msIdentifier-idno nur @type zu;
        # die Luecke ist also latent und kostet zwei Zeichen.
        typen = '|'.join(GESPIEGELTE_TYPEN)
        neu_block = re.sub(
            rf'(?:\r?\n[ \t]*)?<idno\b[^>]*\btype="(?:{typen})"[^>]*>[^<]*</idno>',
            '', block)

        # neue direkt nach der sigle einsetzen
        if soll:
            einsatz = ''.join(_idno_zeile(t, w, einzug, zeilenende)
                              for t, w in soll)
            sigle_ende = re.search(r'<idno type="sigle">[^<]*</idno>', neu_block)
            if not sigle_ende:
                logger.warning(f"[works] {sigle}: keine sigle im msIdentifier, "
                               f"uebersprungen")
                continue
            pos = sigle_ende.end()
            neu_block = (neu_block[:pos] + zeilenende
                         + einsatz.rstrip(zeilenende) + neu_block[pos:])

        if neu_block == block:
            continue
        geaendert += 1
        if dry_run:
            logger.info(f"[works] {sigle}: wuerde geaendert")
            continue
        tei_datei.write_text(text[:treffer.start()] + neu_block
                             + text[treffer.end():],
                             encoding='utf-8', newline='')
        logger.info(f"[works] {sigle}: msIdentifier aktualisiert")

    logger.info(f"[works] {'wuerde aendern' if dry_run else 'geaendert'}: "
                f"{geaendert} Datei(en)")
    return geaendert


def pruefe_werk_identifier() -> int:
    """--check: Header gegen works.xml halten, ohne irgendetwas zu schreiben.

    Verglichen wird der INHALT, nicht die Formatierung. Das ist der
    Unterschied zu einem "Sync laufen lassen und diffen": ein Lauf von
    WorksSyncer serialisiert jede Datei ueber lxml neu und aendert damit
    alle 667, ohne dass sich inhaltlich etwas aendert (gemessen 07.09.2026:
    das Korpus schrumpft dabei von 1.432,5 auf 1.430,6 MB, reine
    Einrueckung). Ein Gate auf dem Dateidiff waere dauerhaft rot.

    Returns die Zahl der beanstandeten Dateien (0 = alles synchron):
    abweichende plus solche ohne lesbaren msIdentifier.
    """
    syncer = WorksSyncer(AUTHORITY_DIR / 'works.xml', TEI_DIR)
    nach_sigle = syncer.load_authority_data()
    nach_id_und_sigle = syncer.work_by_id_and_sigle

    abweichend = []
    ohne_msid = []
    geprueft = 0

    for tei_datei in corpus_files(TEI_DIR, mit_ersetzten=True):
        sigle = tei_datei.stem.replace('.tei', '')
        corresp, ist = erster_msidentifier(tei_datei)
        if ist is None:
            ohne_msid.append(sigle)
            continue

        work_id = corresp.split('#')[-1] if corresp and '#' in corresp else ''
        # dieselbe Aufloesung wie im Schreibpfad: @corresp schlaegt die Sigle
        daten = nach_id_und_sigle.get((work_id, sigle)) or nach_sigle.get(sigle)
        if daten is None:
            continue
        geprueft += 1

        soll = {}
        for typ, feld in (('handschriftencensus', 'handschriftencensus'),
                          ('GND', 'gnd'), ('wikidata', 'wikidata')):
            if daten.get(feld):
                soll[typ] = daten[feld]

        if ist != soll:
            abweichend.append((sigle, ist, soll))

    logger.info(f"[check] {geprueft} Dateien gegen works.xml geprueft")

    if not abweichend and not ohne_msid:
        logger.info("[check] OK: Header und works.xml stimmen bei "
                    f"{', '.join(GESPIEGELTE_TYPEN)} ueberein")
        return 0

    # Eine Datei ohne msIdentifier (oder eine, die lxml nicht parst) faellt
    # hart durch und nicht als Warnung: works.xml fuehrt fuer sie Identifier,
    # die im Header dann nirgends stehen, und genau diese Drift soll das Gate
    # verhindern. Bis 07.09.2026 folgenlos, 667 von 667 Dateien haben einen
    # msIdentifier. Der weiche Vorgaenger war ein Loch, das der CI-Review-Bot
    # auf PR #403 gefunden hat: der ganze Block konnte verschwinden und das
    # Gate blieb gruen.
    if ohne_msid:
        logger.error(f"[check] {len(ohne_msid)} Datei(en) ohne lesbaren "
                     f"msIdentifier: {', '.join(ohne_msid)}")

    if abweichend:
        logger.error(f"[check] {len(abweichend)} Datei(en) weichen von works.xml ab:")
        for sigle, ist, soll in abweichend:
            logger.error(f"  {sigle}: Header {ist or '{}'} gegen works.xml {soll or '{}'}")
        logger.error("Beheben mit: python scripts/sync/sync_tei_headers.py --works")

    # Zwei Klassen, zwei Auskuenfte. Der Generator kann einen fehlenden
    # msIdentifier nicht wiederherstellen: schreibe_werk_identifier warnt bei
    # genau diesen Dateien und ueberspringt sie. Eine gemeinsame Beheben-Zeile
    # schickte die CI in eine Schleife (rot, Abhilfe laufen lassen, Exit 0,
    # wieder rot). Auf PR #403 von beiden Reviewern unabhaengig gefunden.
    if ohne_msid:
        logger.error("Ein fehlender oder unparsebarer msIdentifier ist "
                     "Handarbeit in der TEI-Datei; --works kann ihn nicht "
                     "anlegen.")

    return len(abweichend) + len(ohne_msid)


# ---------------------------------------------------------------------------
# listBibl: der Editionsnachweis im Header (#486)
#
# Kettenrichtung: Zotero -> works.xml -> TEI-Header. Der biblStruct im Header
# ist eine KOPIE des works.xml-Nachweises, darf aber textspezifische
# Ergaenzungen tragen (AK: biblScope unit="verse" und note type="context",
# #134). Deshalb gilt hier keine Gleichheit, sondern ENTHALTENSEIN: jedes
# Element des works.xml-biblStruct muss im Header-biblStruct mit gleichem
# Inhalt stehen. Was nur im Header steht, ist nur erlaubt, wenn es in
# ERLAUBTE_ZUSAETZE steht (siehe unten).
#
# Verglichen wird je Element (Tag, Attribute, Text, Kinder) nach NFC und mit
# zusammengezogenem Whitespace; die Reihenfolge der Kinder ist egal (119 von
# 678 Header-Bloecken stehen in anderer Reihenfolge als in works.xml, ohne
# dass sich etwas aendert, gemessen 14.10.2026). Zwei Regeln:
#   - @xml:id wird nie verglichen und nie geschrieben: works.xml vergibt sie
#     dateiuebergreifend eindeutig (HZ_HZ_HZ), der Header je Datei (bei zwei
#     Bloecken einer Sigle koennen die Suffixe vertauscht sein: works.xml
#     sortiert seit 27.11.2026 nach Zotero-Item-Key, der Header behaelt seine).
#   - ein lokaler Verweis "#x" in works.xml entspricht "works.xml#x" im
#     Header, weil "#x" dort ins Leere zeigte. Die Regel haengt heute an einem
#     einzigen Fall: dem <ref> in FR3 (works.xml, Supplement-Verweis auf FR1).
#
# Der Schreiber arbeitet chirurgisch wie schreibe_werk_identifier: er ersetzt
# geaenderte Blattelemente (das Element als Ganzes, ein Blatt mit eigener
# @xml:id verliert sie dabei; heute gibt es keines) und setzt fehlende Elemente ein.
# Alles andere im Header bleibt byteweise stehen, Zeilenenden eingeschlossen.
# Zusatzelemente (nur im Header, nicht in works.xml) sind nur erlaubt, wenn
# sie in ERLAUBTE_ZUSAETZE stehen (#486, Entscheidung chsteiner 15.10.2026).
# Jedes andere macht das Gate rot. So faellt auch ein Element auf, das in
# works.xml VERSCHWINDET (es bleibt im Header stehen) oder dessen Attribute
# sich dort aendern (der Schreiber setzt das neue ein, das alte bleibt stehen).
# Der Schreiber loescht nie; er meldet solche Elemente, und sie werden von Hand
# entfernt oder, wenn sie textspezifisch gewollt sind, in die Liste
# eingetragen. Ein Block im Header ohne @corresp
# (WZB) steht ausserhalb der Kette: dort fuehren works.xml und der Header je
# einen von Hand geschriebenen biblStruct ohne Zotero-Verweis; beide bleiben
# unberuehrt.
# ---------------------------------------------------------------------------

XML_ID = '{http://www.w3.org/XML/1998/namespace}id'

# Gewollte textspezifische Ergaenzungen im Header-biblStruct, je Zotero-URI
# (@corresp) als (Pfad, (Tag, Attribute ohne @xml:id)). Der Text wird nicht
# verglichen. AK: Ausschnitt aus der Steirischen Reimchronik (#134, c592b619b).
ERLAUBTE_ZUSAETZE = {
    'http://zotero.org/groups/5043625/items/2DYZ3DUR': {
        ('/monogr/imprint/biblScope', ('biblScope', (('unit', 'verse'),))),
        ('/note', ('note', (('type', 'context'),))),
    },
}
XML_PREFIX_URI = 'http://www.w3.org/XML/1998/namespace'


def _norm(s) -> str:
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFC', s or '')).strip()


def _lokal(el) -> str:
    return etree.QName(el).localname


def _kinder(el) -> list:
    return [c for c in el if isinstance(c.tag, str)]


def _attrs(el, werk_seite: bool) -> dict:
    """Attribute ohne @xml:id; auf der works-Seite wird "#x" zu "works.xml#x"."""
    out = {}
    for k, v in el.attrib.items():
        if k == XML_ID:
            continue
        if werk_seite and k == 'target' and _lokal(el) == 'ref' and v.startswith('#'):
            v = 'works.xml' + v
        out[k] = v
    return out


def _schluessel(el, werk_seite: bool):
    return (_lokal(el), tuple(sorted(_attrs(el, werk_seite).items())))


def _sig(el, werk_seite: bool):
    ks = _kinder(el)
    return (_schluessel(el, werk_seite), _norm(el.text),
            tuple(sorted(_sig(c, werk_seite) for c in ks)),
            tuple(sorted(_norm(c.tail) for c in ks)))


def _abgleich(h, w):
    """Kinder von h (Header) und w (works.xml) einander zuordnen.

    Erst gleiche Signatur, dann gleicher Schluessel (Tag und Attribute) bei
    abweichendem Inhalt. Returns (hk, wk, gleich, gepaart, fehlend, zusatz):
    gleich und gepaart bilden Index von wk auf Index von hk ab, fehlend
    ist die Liste der wk-Indizes ohne Gegenstueck, zusatz die der
    hk-Indizes, die nur im Header stehen.
    """
    hk, wk = _kinder(h), _kinder(w)
    h_frei = list(range(len(hk)))
    hsig = [_sig(c, False) for c in hk]
    gleich, gepaart = {}, {}
    for wi, wc in enumerate(wk):
        s = _sig(wc, True)
        for hi in h_frei:
            if hsig[hi] == s:
                gleich[wi] = hi
                h_frei.remove(hi)
                break
    for wi, wc in enumerate(wk):
        if wi in gleich:
            continue
        key = _schluessel(wc, True)
        for hi in h_frei:
            if _schluessel(hk[hi], False) == key:
                gepaart[wi] = hi
                h_frei.remove(hi)
                break
    fehlend = [wi for wi in range(len(wk)) if wi not in gleich and wi not in gepaart]
    return hk, wk, gleich, gepaart, fehlend, h_frei


def _luecken(h, w, pfad: str = ''):
    """Was aus w im Header-Element h fehlt oder abweicht.

    Returns (probleme, zusatz): probleme ist eine Liste von Texten, zusatz die
    Liste der Elemente, die nur im Header stehen, je als (Pfad, Schluessel).
    """
    hk, wk, _gleich, gepaart, fehlend, frei = _abgleich(h, w)
    probleme = []
    zusatz = [(f'{pfad}/{_lokal(hk[hi])}', _schluessel(hk[hi], False)) for hi in frei]
    for wi, hi in gepaart.items():
        wc, hc = wk[wi], hk[hi]
        p = f'{pfad}/{_lokal(wc)}'
        # Text neben Elementen (gemischter Inhalt) bei gepaarten Elementen;
        # heute gibt es keinen, bei gleichen Paaren sieht ihn das Gate nicht
        if _norm(wc.tail) != _norm(hc.tail):
            probleme.append(f'{p}: Text hinter dem Element weicht ab')
        if _kinder(wc):
            if _norm(wc.text) != _norm(hc.text):
                probleme.append(f'{p}: Text vor den Kindern weicht ab')
            sub, z = _luecken(hc, wc, p)
            probleme += sub
            zusatz += z
        else:
            if _norm(wc.text) != _norm(hc.text):
                probleme.append(f'{p}: Header "{_norm(hc.text)}" gegen works.xml "{_norm(wc.text)}"')
            # works.xml fuehrt hier ein Blatt, der Header einen Container: dessen
            # Kinder stehen nur im Header (etwa wenn works.xml den Container
            # geleert hat) und werden wie jedes Zusatzelement geprueft
            zusatz += [(f'{p}/{_lokal(c)}', _schluessel(c, False)) for c in _kinder(hc)]
    for wi in fehlend:
        probleme.append(f'{pfad}/{_lokal(wk[wi])}: fehlt im Header ("{_norm(wk[wi].text)[:60]}")')
    return probleme, zusatz


def _zusatz_pruefen(corresp: str, zusatz: list) -> list:
    """Zusatzelemente gegen ERLAUBTE_ZUSAETZE halten; jedes andere ist ein Problem."""
    erlaubt = ERLAUBTE_ZUSAETZE.get(corresp, set())
    return [f'{corresp} {p}: steht nur im Header{" " + str(dict(k[1])) if k[1] else ""} (nicht in works.xml und '
            f'nicht in ERLAUBTE_ZUSAETZE; aus works.xml verschwunden oder Attribute geaendert?)'
            for p, k in zusatz if (p, k) not in erlaubt]


def _kopf_pruefen(h, w):
    """Attribute des biblStruct selbst: was works.xml fuehrt, muss im Header stehen."""
    ist, soll = _attrs(h, False), _attrs(w, True)
    return [f'@{k}: Header "{ist.get(k)}" gegen works.xml "{v}"'
            for k, v in soll.items() if ist.get(k) != v]


def _scan(block: str):
    """Elementbaum des Blocks mit Textpositionen (fuer die chirurgischen Edits).

    Kommentare, CDATA und Verarbeitungsanweisungen kommen im Block nicht vor
    und fuehren zum harten Fehler, statt falsche Positionen zu liefern.
    """
    if '<!--' in block or '<![CDATA[' in block or '<?' in block:
        raise ValueError('biblStruct mit Kommentar, CDATA oder PI: Schreiber kennt das nicht')
    tag = re.compile(r'<(/?)([^\s/>!?]+)((?:[^>"\']|"[^"]*"|\'[^\']*\')*?)(/?)>')
    wurzel, stapel = None, []
    for m in tag.finditer(block):
        schliessend, name, _rest, selbst = m.groups()
        if schliessend:
            knoten = stapel.pop()
            if knoten['tag'] != name:
                raise ValueError(f'Tag-Reihenfolge gestoert bei {name}')
            knoten['eten'], knoten['end'] = m.start(), m.end()
            continue
        knoten = {'tag': name, 'start': m.start(), 'sten': m.end(),
                  'eten': None, 'end': m.end() if selbst else None, 'kinder': []}
        if stapel:
            stapel[-1]['kinder'].append(knoten)
        else:
            wurzel = knoten
        if not selbst:
            stapel.append(knoten)
    if stapel or wurzel is None:
        raise ValueError('biblStruct nicht wohlgeformt')
    return wurzel


def _einzug(text: str, pos: int) -> str:
    zeile = text[:pos].rsplit('\n', 1)[-1]
    return zeile if zeile.strip() == '' else None


def _esc(s: str) -> str:
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def _emit(el, ind: str, unit: str, nl: str) -> str:
    """Ein works.xml-Element als Header-Text (ohne @xml:id, #-Verweise umgesetzt)."""
    name = _lokal(el)
    attrs = ''
    for k, v in _attrs(el, True).items():
        if k.startswith('{'):
            uri, lokal = k[1:].split('}')
            if uri != XML_PREFIX_URI:
                raise ValueError(f'Attribut {k} in einem fremden Namensraum')
            k = 'xml:' + lokal
        attrs += f' {k}="{_esc(v).replace(chr(34), "&quot;")}"'
    ks = _kinder(el)
    if not ks:
        t = _norm(el.text)
        return f'<{name}{attrs}>{_esc(t)}</{name}>' if t else f'<{name}{attrs}/>'
    if _norm(el.text) or any(_norm(c.tail) for c in ks):
        raise ValueError(f'{name}: gemischter Inhalt, Schreiber kennt das nicht')
    innen = ''.join(nl + ind + unit + _emit(c, ind + unit, unit, nl) for c in ks)
    return f'<{name}{attrs}>{innen}{nl}{ind}</{name}>'


def _edits(h, w, sh, block: str, nl: str, edits: list, unit: str):
    """Edits (start, ende, text) am Block sammeln, damit h die Elemente von w enthaelt.

    unit ist eine Einrueckungsstufe des Headers, einmal je Block bestimmt.
    """
    hk, wk, gleich, gepaart, fehlend, _zusatz = _abgleich(h, w)
    sk = sh['kinder']
    if len(sk) != len(hk):
        raise ValueError('Scanner und Parser sehen verschiedene Kinder')
    for wi, hi in gepaart.items():
        wc = wk[wi]
        s = sk[hi]
        if not _kinder(hk[hi]):
            # Blatt oder leerer Container im Header (auch selbstschliessend,
            # <forename/>): das ganze Element durch das works.xml-Element ersetzen
            ind = _einzug(block, s['start'])
            if ind is None:
                ind = ''
            edits.append((s['start'], s['end'], _emit(wc, ind, unit, nl)))
        elif _kinder(wc):
            _edits(hk[hi], wc, s, block, nl, edits, unit)
        elif _norm(wc.text) != _norm(hk[hi].text):
            # works.xml fuehrt ein Blatt mit anderem Text, der Header einen
            # Container mit Kindern: Ersetzen wuerde die Kinder loeschen, also
            # hart abbrechen. Bei gleichem Text bleibt alles stehen; die Kinder
            # des Containers meldet das Gate als Zusatzelemente (_luecken).
            raise ValueError(f'{_lokal(wc)}: im Header ein Container, in works.xml ein Blatt; '
                             f'nicht angleichbar')
    if not fehlend:
        return
    if not sk:
        raise ValueError(f'{_lokal(h)}: leer im Header, Einsetzstelle unklar')
    ind = _einzug(block, sk[0]['start'])
    if ind is None:
        raise ValueError(f'{_lokal(h)}: Kinder nicht zeilenweise gesetzt')
    for wi in fehlend:
        vorher = [j for j in range(wi) if j in gleich or j in gepaart]
        text = _emit(wk[wi], ind, unit, nl)
        if vorher:
            hi = (gleich.get(vorher[-1]) if vorher[-1] in gleich else gepaart[vorher[-1]])
            pos = sk[hi]['end']
            edits.append((pos, pos, nl + ind + text))
        else:
            pos = sk[0]['start']
            edits.append((pos, pos, text + nl + ind))


def _header_text(tei_datei: Path) -> str:
    """Den Text bis </teiHeader> lesen, ohne die ganze Datei zu laden."""
    ende = b'</teiHeader>'
    puffer = b''
    with open(tei_datei, 'rb') as f:
        while ende not in puffer:
            stueck = f.read(1 << 20)
            if not stueck:
                raise ValueError(f'{tei_datei.name}: kein </teiHeader>')
            puffer += stueck
    return puffer[:puffer.index(ende) + len(ende)].decode('utf-8')


BIBL_BLOCK = re.compile(r'<biblStruct\b[^>]*>.*?</biblStruct>', re.S)
LISTBIBL = re.compile(r'<listBibl\b[^>]*>.*?</listBibl>', re.S)


def _bibl_parsen(block: str):
    if block.count('<biblStruct') != 1:
        raise ValueError('verschachtelter biblStruct')
    return etree.fromstring(block.replace('<biblStruct', f'<biblStruct xmlns="{TEI_NS_URI}"', 1))


def _werk_daten(head: str, sigle: str, nach_id_und_sigle: dict, nach_sigle: dict):
    ms = MSID_BLOCK.search(head)
    if not ms:
        return None
    m = re.search(r'\bcorresp="([^"]*)"', ms.group(0))
    work_id = m.group(1).split('#')[-1] if m and '#' in m.group(1) else ''
    return nach_id_und_sigle.get((work_id, sigle)) or nach_sigle.get(sigle)


def _datei_bibliographie(head: str, daten: dict, schreiben: bool):
    """Header-biblStruct einer Datei gegen works.xml halten.

    Returns (neuer_head oder None, probleme, zusatz, geprueft, ohne_corresp).
    ohne_corresp zaehlt nur Bloecke ohne @corresp (WZB); ein Block, dessen
    @corresp works.xml nicht fuehrt, steht in probleme.
    neuer_head ist nur gesetzt, wenn schreiben=True und sich etwas aendert.
    """
    lb = LISTBIBL.search(head)
    if not lb:
        return None, ['keine listBibl im Header'], 0, 0, 0
    if len(LISTBIBL.findall(head)) != 1:
        raise ValueError('mehr als eine listBibl im Header')
    probleme, zusatz, geprueft, ohne = [], 0, 0, 0
    # Ohne @corresp gibt es keinen Zotero-Item-Verweis, also keine Kette: WZB
    # fuehrt in works.xml und im Header je einen von Hand geschriebenen
    # biblStruct, die sich auch inhaltlich unterscheiden. Beide Seiten bleiben
    # aus Gate und Schreiber heraus.
    soll = {w.get('corresp'): w for w in daten['biblStructs'] if w.get('corresp')}
    gesehen = set()
    ersetzungen = []   # (abs_start, abs_ende, neuer_block)
    for bm in BIBL_BLOCK.finditer(head, lb.start(), lb.end()):
        block = bm.group(0)
        h = _bibl_parsen(block)
        corresp = h.get('corresp')
        if corresp is None:
            ohne += 1
            continue
        if corresp not in soll:
            # ein Block mit Zotero-Verweis, den works.xml fuer dieses Werk nicht
            # (mehr) fuehrt: aus works.xml verschwundene Edition
            probleme.append(f'{corresp}: Block im Header ohne works.xml-Nachweis '
                            f'(aus works.xml verschwunden?)')
            continue
        w = soll[corresp]
        gesehen.add(corresp)
        geprueft += 1
        kopf = _kopf_pruefen(h, w)
        if kopf:
            probleme += [f'{corresp} {k}' for k in kopf]
            continue
        luecken, z = _luecken(h, w)
        if not luecken:
            zusatz += len(z)
            probleme += _zusatz_pruefen(corresp, z)
            continue
        if not schreiben:
            probleme += [f'{corresp} {p}' for p in luecken]
            zusatz += len(z)
            probleme += _zusatz_pruefen(corresp, z)
            continue
        nl = '\r\n' if '\r\n' in block else '\n'
        edits = []
        scan = _scan(block)
        # Eine Einrueckungsstufe: Spalte der Kinder minus Spalte des biblStruct
        # im Kopf (im Block beginnt dieser bei Spalte 0, daher aus head)
        basis = head[:bm.start()].rsplit('\n', 1)[-1]
        basis = basis if basis.strip() == '' else ''
        kind_ind = _einzug(block, scan['kinder'][0]['start']) if scan['kinder'] else None
        unit = (kind_ind[len(basis):] if kind_ind and kind_ind.startswith(basis)
                and len(kind_ind) > len(basis) else '  ')
        _edits(h, w, scan, block, nl, edits, unit)
        neu = block
        # von hinten nach vorn, damit die Positionen vorn gueltig bleiben. Bei
        # gleichem Anfang kommt zuerst das laengere Edit (die Ersetzung, die
        # dort beginnt), dann die reine Einfuegung davor; unter den
        # Einfuegungen bleibt die Sammelreihenfolge erhalten.
        for _i, (s, e, t) in sorted(enumerate(edits), key=lambda x: (x[1][0], x[1][1], x[0]), reverse=True):
            neu = neu[:s] + t + neu[e:]
        rest, z2 = _luecken(_bibl_parsen(neu), w)
        if rest:
            raise ValueError(f'{corresp}: nach dem Schreiben bleiben Luecken: {rest}')
        zusatz += len(z2)
        probleme += _zusatz_pruefen(corresp, z2)
        ersetzungen.append((bm.start(), bm.end(), neu))
    for corresp in soll:
        if corresp not in gesehen:
            probleme.append(f'{corresp}: works.xml-Nachweis ohne Block im Header')
    if not ersetzungen:
        return None, probleme, zusatz, geprueft, ohne
    neu_head = head
    for s, e, t in reversed(ersetzungen):
        neu_head = neu_head[:s] + t + neu_head[e:]
    return neu_head, probleme, zusatz, geprueft, ohne


def schreibe_werk_bibliographie(dry_run: bool = False) -> tuple:
    """--works: fehlende oder geaenderte works.xml-Elemente in die Header-biblStruct setzen.

    Returns (geaenderte Dateien, Zahl der Dateien mit unloesbaren Problemen).
    Siehe den Kommentar oben zu Enthaltensein, Regeln und Grenzen.
    """
    syncer = WorksSyncer(AUTHORITY_DIR / 'works.xml', TEI_DIR)
    nach_sigle = syncer.load_authority_data()
    nach_id_und_sigle = syncer.work_by_id_and_sigle
    geaendert = fehler = 0
    for tei_datei in corpus_files(TEI_DIR, mit_ersetzten=True):
        sigle = tei_datei.stem.replace('.tei', '')
        head = _header_text(tei_datei)
        daten = _werk_daten(head, sigle, nach_id_und_sigle, nach_sigle)
        if daten is None:
            continue
        try:
            neu_head, probleme, _z, _g, _o = _datei_bibliographie(head, daten, schreiben=True)
        except (ValueError, etree.XMLSyntaxError) as exc:
            # eine Datei, die der Schreiber nicht angleichen kann, wird gemeldet
            # und uebersprungen; die uebrigen laufen weiter, der Exit-Status ist 1
            fehler += 1
            logger.error(f"[works] {sigle}: listBibl nicht angleichbar: {exc}")
            continue
        if probleme:
            fehler += 1
            logger.error(f"[works] {sigle}: listBibl bleibt abweichend (von Hand beheben): "
                         f"{'; '.join(probleme)}")
        if neu_head is None:
            continue
        geaendert += 1
        if dry_run:
            logger.info(f"[works] {sigle}: listBibl wuerde geaendert")
            continue
        text = tei_datei.read_text(encoding='utf-8', newline='')
        if not text.startswith(head):
            raise ValueError(f'{sigle}: Datei hat sich waehrend des Laufs veraendert')
        tei_datei.write_text(neu_head + text[len(head):], encoding='utf-8', newline='')
        logger.info(f"[works] {sigle}: listBibl aktualisiert")
    logger.info(f"[works] listBibl {'wuerde aendern' if dry_run else 'geaendert'}: "
                f"{geaendert} Datei(en), {fehler} mit unloesbaren Abweichungen")
    return geaendert, fehler


def pruefe_werk_bibliographie() -> int:
    """--check: stimmen Header-listBibl und works.xml-Nachweis ueberein?

    Jeder Header-biblStruct mit @corresp hat einen works.xml-Block mit demselben
    @corresp und enthaelt ihn; jeder works.xml-Block mit @corresp hat einen
    Block im Header; was innerhalb eines Blocks nur im Header steht, steht in
    ERLAUBTE_ZUSAETZE. Ein Block ohne @corresp (WZB) bleibt draussen.
    Returns die Zahl der beanstandeten Dateien.
    """
    syncer = WorksSyncer(AUTHORITY_DIR / 'works.xml', TEI_DIR)
    nach_sigle = syncer.load_authority_data()
    nach_id_und_sigle = syncer.work_by_id_and_sigle
    beanstandet = []
    geprueft = zusatz = ohne = dateien = 0
    for tei_datei in corpus_files(TEI_DIR, mit_ersetzten=True):
        sigle = tei_datei.stem.replace('.tei', '')
        head = _header_text(tei_datei)
        daten = _werk_daten(head, sigle, nach_id_und_sigle, nach_sigle)
        if daten is None:
            continue
        dateien += 1
        _n, probleme, z, g, o = _datei_bibliographie(head, daten, schreiben=False)
        geprueft += g
        zusatz += z
        ohne += o
        if probleme:
            beanstandet.append((sigle, probleme))
    logger.info(f"[check] listBibl: {geprueft} Header-biblStruct in {dateien} Dateien gegen "
                f"works.xml geprueft; {zusatz} Zusatzelement(e) nur im Header (gegen ERLAUBTE_ZUSAETZE geprueft), "
                f"{ohne} Block/Bloecke ohne @corresp (bleiben unberuehrt)")
    if not beanstandet:
        logger.info("[check] OK: jeder Header-biblStruct enthaelt den works.xml-Nachweis, "
                    "Zusatzelemente nur aus ERLAUBTE_ZUSAETZE")
        return 0
    logger.error(f"[check] {len(beanstandet)} Datei(en) weichen vom works.xml-Nachweis ab:")
    for sigle, probleme in beanstandet:
        for p in probleme:
            logger.error(f"  {sigle}: {p}")
    logger.error("Beheben mit: python scripts/sync/sync_tei_headers.py --works (fehlende und "
                 "geaenderte Elemente); was nur im Header steht, von Hand entfernen oder in "
                 "ERLAUBTE_ZUSAETZE eintragen")
    return len(beanstandet)


def main():
    """Main execution"""
    parser = argparse.ArgumentParser(
        description='Sync TEI headers with authority file data',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Sync all authority files
  python scripts/sync/sync_tei_headers.py --all
  
  # Sync only works.xml (for Issue #19)
  python scripts/sync/sync_tei_headers.py --works
  
  # Preview changes before applying
  python scripts/sync/sync_tei_headers.py --works --dry-run
  
  # Sync multiple specific files
  python scripts/sync/sync_tei_headers.py --works --persons

  # Gate: Header gegen works.xml pruefen, ohne zu schreiben (#399)
  python scripts/sync/sync_tei_headers.py --works --check
        """
    )
    
    # Authority file selection
    parser.add_argument('--all', action='store_true',
                       help='Sync all authority files')
    parser.add_argument('--works', action='store_true',
                       help='Sync works.xml (work metadata: external IDs in the msIdentifier, '
                            'edition evidence in the listBibl biblStruct; both surgical)')
    parser.add_argument('--persons', action='store_true',
                       help='Sync persons.xml (author data) [NOT YET IMPLEMENTED]')
    parser.add_argument('--genres', action='store_true',
                       help='Sync genres.xml (genre classifications) [NOT YET IMPLEMENTED]')
    parser.add_argument('--concepts', action='store_true',
                       help='Sync concepts.xml (concept annotations) [NOT YET IMPLEMENTED]')
    
    # Options
    parser.add_argument('--dry-run', action='store_true',
                       help='Show what would be changed without modifying files')
    parser.add_argument('--bibl-struct', action='store_true',
                       help='Die listBibl als ganzen Block aus works.xml ziehen '
                            '(alter Weg; --works gleicht die listBibl seit #486 '
                            'chirurgisch an). ACHTUNG: dieser Weg laeuft ueber lxml und '
                            'serialisiert jede Datei neu (gemessen: alle 667 '
                            'geaendert, Korpus 1.432,5 -> 1.430,6 MB). Er '
                            'LOESCHT dabei die 19 mwb-sigle und aendert bei '
                            'AK, FR3, HZ, LUU und WZB die Bibliographie '
                            'inhaltlich (Stand 07.09.2026). Nur bewusst benutzen.')
    parser.add_argument('--check', action='store_true',
                       help='Gate (#399, #486): Header gegen works.xml pruefen, nichts '
                            'schreiben, Exit 1 bei Abweichung. Identifier im '
                            'msIdentifier und Editionsnachweis in der listBibl '
                            '(Enthaltensein, Zusaetze nur aus ERLAUBTE_ZUSAETZE). '
                            'Vergleicht Inhalte, nicht '
                            'Formatierung. Nur fuer works.')

    args = parser.parse_args()

    # --check ist ein eigener Modus und laeuft vor der Syncer-Auswahl: es
    # schreibt nichts, braucht keinen Syncer-Lauf und gilt nur fuer works.
    if args.check:
        if args.persons or args.genres or args.concepts:
            parser.error('--check gibt es nur fuer works (die uebrigen Syncer '
                         'sind deklarierte Stubs).')
        # beide Pruefungen laufen immer, damit ein Lauf alle Befunde zeigt
        rot_identifier = pruefe_werk_identifier()
        rot_bibliographie = pruefe_werk_bibliographie()
        return 1 if (rot_identifier or rot_bibliographie) else 0

    # Determine which syncers to run
    syncers_to_run = []
    
    if args.all:
        syncers_to_run = list(SYNCERS.keys())
    else:
        if args.works:
            syncers_to_run.append('works')
        if args.persons:
            syncers_to_run.append('persons')
        if args.genres:
            syncers_to_run.append('genres')
        if args.concepts:
            syncers_to_run.append('concepts')
    
    if not syncers_to_run:
        parser.print_help()
        logger.error("\nError: Must specify at least one authority file (--all, --works, etc.)")
        return 1

    # Guard against the silent-stub trap: an explicit request for an
    # unimplemented syncer must fail loudly; --all just skips them with a note.
    unimplemented = [s for s in syncers_to_run if s not in IMPLEMENTED_SYNCERS]
    if unimplemented and not args.all:
        logger.error(
            f"Not implemented: {', '.join(unimplemented)}. "
            f"Implemented: {', '.join(sorted(IMPLEMENTED_SYNCERS))}. "
            "These are declared stubs in sync_tei_headers.py (TODO: implement when needed). "
            "Refusing to report a misleading '0 updated' success."
        )
        return 1
    if unimplemented:  # args.all
        logger.warning(
            f"Skipping not-yet-implemented syncers: {', '.join(unimplemented)} "
            "(declared stubs; nothing is synced for them)."
        )
        syncers_to_run = [s for s in syncers_to_run if s in IMPLEMENTED_SYNCERS]

    # works laeuft IMMER ueber den chirurgischen Schreiber, auch unter --all.
    # Der alte lxml-Pfad ist nur noch ueber das ausdrueckliche --bibl-struct
    # erreichbar, und das ist kein Geschmacksunterschied: er loescht alle
    # Nicht-Sigle-idno (`idno[@type!="sigle"]` im WorksSyncer) und damit auch
    # die 19 mwb-sigle, die works.xml nicht kennt und nie zurueckgeben kann.
    # Gemessen am 07.09.2026 auf einer Korpuskopie: 19 Dateien mit mwb-sigle
    # vorher, 0 nachher. --check faellt darauf nicht herein, weil es
    # mwb-sigle bewusst nicht prueft. Ein --all, das still in diesen Pfad
    # faellt, waere also ein Datenverlust ohne Warnung.
    #
    # Die Stellung dieses Blocks ist zweimal erkauft worden. Er muss NACH der
    # Berechnung von syncers_to_run stehen, sonst ist er ein
    # UnboundLocalError, und NACH dem Stub-Guard, sonst schreibt
    # `--works --persons` erst das Korpus und faellt danach durch, waehrend
    # der Guard genau das verhindern sollte („Refusing to report a misleading
    # '0 updated' success"). Beides auf PR #403 gefunden, das zweite von
    # beiden Reviewern unabhaengig.
    werke_geschrieben = 0
    if (args.works or args.all) and not args.bibl_struct:
        werke_geschrieben = schreibe_werk_identifier(dry_run=args.dry_run)
        bibl_geschrieben, bibl_fehler = schreibe_werk_bibliographie(dry_run=args.dry_run)
        werke_geschrieben += bibl_geschrieben
        syncers_to_run = [s for s in syncers_to_run if s != 'works']
        if not syncers_to_run:
            return 1 if bibl_fehler else 0
    
    # Display mode
    if args.dry_run:
        logger.info("=" * 60)
        logger.info("DRY RUN MODE - No files will be modified")
        logger.info("=" * 60)
    
    logger.info(f"Syncing authority files: {', '.join(syncers_to_run)}")
    logger.info("")
    
    try:
        # Seed, weil der chirurgische works-Lauf ausserhalb dieser Schleife
        # steht: works ist zu diesem Zeitpunkt aus syncers_to_run entfernt.
        # Ehrlich gesagt ist der Seed heute unerreichbar. IMPLEMENTED_SYNCERS
        # ist {'works'}, nach dem Entfernen ist die Liste immer leer, und der
        # Zweig darueber kehrt vorher mit 0 zurueck. Die Meldung "Total files
        # updated: 0" bei geschriebenen Dateien, die beide Reviewer auf #403
        # gemeldet haben, gab es in der Reihenfolge VOR dem Guard-Umzug; sie
        # kann jetzt nicht mehr auftreten. Der Seed bleibt trotzdem stehen:
        # sobald ein zweiter Syncer implementiert ist, laeuft die Schleife
        # wieder, und dann waere die Summe ohne ihn falsch.
        total_updated = werke_geschrieben
        total_skipped = 0
        
        # Run each syncer
        for syncer_name in syncers_to_run:
            logger.info(f"--- Processing {syncer_name}.xml ---")
            
            authority_file = AUTHORITY_DIR / f"{syncer_name}.xml"
            
            if not authority_file.exists():
                logger.warning(f"Authority file not found: {authority_file}")
                continue
            
            # Create syncer instance
            syncer_class = SYNCERS[syncer_name]
            syncer = syncer_class(authority_file, TEI_DIR)
            
            # Run sync
            updated, skipped = syncer.sync_all_tei_files(dry_run=args.dry_run)
            total_updated += updated
            total_skipped += skipped
            
            logger.info("")
        
        # Summary
        logger.info("=" * 60)
        logger.info("SUMMARY:")
        logger.info(f"  Total files {'that would be updated' if args.dry_run else 'updated'}: {total_updated}")
        logger.info(f"  Total files skipped: {total_skipped}")
        
        # Next steps
        logger.info("")
        logger.info("NEXT STEPS:")
        if args.dry_run:
            logger.info("  1. Run without --dry-run to apply changes")
            logger.info("  2. python scripts/build-authority-index.py")
        else:
            logger.info("  python scripts/build-authority-index.py")
        logger.info("=" * 60)
        
        logger.info("✓ Done!")
        return 0
        
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
