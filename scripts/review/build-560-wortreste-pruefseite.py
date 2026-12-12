#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
#560: die HTML-Pruefseite fuer die Wortreste der WZB, die heute am Sammellemma
lemma_2 "abc" haengen: 36 Tokens (ber 7, be 6, dei 5, nen 5, ner 5, st 4, te 4).

Julia hat fuer diese Gruppe entschieden: "Tokenkorrektur: mit dem Nachbarteil
verbinden". Damit das verbundene Wort ein Lemma bekommen kann, braucht sie je
Fall den Vers. Die Seite aendert keine Daten, sie sammelt Antworten.

Eine Karte je Token (nicht je Schreibung): der Nachbarteil ist je Stelle ein
anderer. Der Generator ermittelt die Faelle selbst aus tei/WZB.tei.xml: jedes
<w>, dessen @lemmaRef das Token lemma_2 enthaelt (exakter Vergleich je
Whitespace-Token, kein Substring) und dessen Text eine der sieben Formen ist.
Weicht die Zahl je Form von der Erwartung ab, bricht er ab.

Der Nachbarteil ergibt sich aus der Lage zum Zeilenumbruch:
  davor    direkt vor dem Rest steht ein einfacher <lb/>, davor ein Wortteil:
           der Rest ist der Zeilenanfang
  danach   direkt hinter dem Rest steht ein einfacher <lb/>, dahinter ein Wortteil
  Fuer beide Seiten gilt: Liegt ein Spalten- oder Seitenwechsel dazwischen, wird
  die Kopfzeile der neuen Spalte (Zeile 1, der laufende Titel) uebersprungen;
  ein Trennzeichen (- = ¬ und ⸗) am Zeilenende zaehlt nicht als Nachbar. Als
  Wortteil gilt ein <w> oder ein <pc> aus Buchstaben ("a" in "a ber").
  nicht eindeutig   alles andere (Rest mitten in der Zeile, Satzzeichen als
           Nachbar, Zeilenanfang und Zeilenende zugleich). Es wird nichts
           vorgeschlagen. Die Karte bietet je Seite als Partner das naechste
           Wortteil in den gezeigten Zeilen an, nie ein Satzzeichen; stehen
           Satzzeichen dazwischen (eines oder mehrere), nennen Option und
           Hinweis sie.

Regel E: Steht die verbundene Form sonst als eigenes Token in der WZB und
tragen alle diese Belege dasselbe Lemma mit derselben Wortart, wird es als
KI-Vorschlag mit der Zahl der Vergleichsbelege gezeigt. Sonst "kein Vorschlag"
mit dem Grund. Es werden keine Lemmata aus dem Stichwort erfunden.

Schreibt ingest/wzb/560-wortreste/pruefseite-560-wortreste.html und daneben
faelle.csv. Nutzt scripts/review/review_page.py (#443), ohne es zu aendern.

Aufruf aus dem Repo-Wurzelverzeichnis:
    python scripts/review/build-560-wortreste-pruefseite.py
"""

import csv
import hashlib
import re
import subprocess
import sys
from collections import Counter, OrderedDict, defaultdict
from datetime import date
from pathlib import Path

from lxml import etree

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from review_page import e, render  # noqa: E402

ZIELORDNER = ROOT / 'ingest' / 'wzb' / '560-wortreste'
ZIEL = ZIELORDNER / 'pruefseite-560-wortreste.html'
ZIEL_CSV = ZIELORDNER / 'faelle.csv'
TEI_DATEI = ROOT / 'tei' / 'WZB.tei.xml'
LEXIKON = ROOT / 'authority-files' / 'lexicon.xml'
TEI = '{http://www.tei-c.org/ns/1.0}'
XID = '{http://www.w3.org/XML/1998/namespace}id'
SAMMELLEMMA = 'lemma_2'

# Erwartung vom Stand der Entscheidung (Issue #560). Weicht der Korpus ab, bricht der Lauf ab.
ERWARTET = OrderedDict([('ber', 7), ('be', 6), ('dei', 5), ('nen', 5), ('ner', 5), ('st', 4), ('te', 4)])

GRUPPEN = [
    dict(id='A', titel='A: Nachbarteil eindeutig, Regel E nennt ein Lemma',
         beschreibung='Der Rest steht am Zeilenanfang oder Zeilenende, der Nachbarteil liegt gleich hinter dem Zeilenwechsel. '
                      'Die verbundene Form steht in der WZB sonst als eigenes Token, immer mit demselben Lemma und derselben Wortart.'),
    dict(id='B', titel='B: Nachbarteil eindeutig, kein Vorschlag',
         beschreibung='Der Nachbarteil ist eindeutig, die verbundene Form hat aber keinen einheitlichen Beleg in der WZB. '
                      'Der Grund steht je Karte. Das Lemma des verbundenen Wortes bleibt offen.'),
    dict(id='C', titel='C: Nachbarteil nicht eindeutig',
         beschreibung='Der Rest liegt mitten in der Zeile, hinter einem Spalten- oder Seitenwechsel oder neben einem '
                      'Satzzeichen oder einer Kopfzeile. Beide Nachbarn werden gezeigt, vorgeschlagen wird nichts.'),
]


def mono(text):
    return '<span class="mono">%s</span>' % e(text)


def text_von(el):
    return ''.join(el.itertext()).strip()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    r = subprocess.run(['git', '-C', str(ROOT)] + list(args), capture_output=True, text=True, check=True)
    return r.stdout.strip()


# ---------------------------------------------------------------- Korpus lesen

def lies_korpus():
    """Zeilen (in Dokumentfolge) und Tokens der WZB mit den Umbruechen dazwischen."""
    doc = etree.parse(str(TEI_DATEI))
    body = doc.find('.//' + TEI + 'text')
    zeilen, tokens = [], []
    pending = []      # Umbrueche seit dem letzten Token
    pre_buf = []      # pb/cb seit dem letzten lb
    spalte = {'pb': '', 'cb': ''}
    for el in body.iter(TEI + 'w', TEI + 'pc', TEI + 'lb', TEI + 'cb', TEI + 'pb'):
        name = etree.QName(el).localname
        if name in ('pb', 'cb'):
            spalte[name] = el.get('n', '')
            if name == 'pb':
                spalte['cb'] = ''
            ev = (name, el.get('n', ''))
            pending.append(ev)
            pre_buf.append(ev)
        elif name == 'lb':
            pending.append(('lb', el.get('n', '')))
            zeilen.append(dict(n=el.get('n', ''), col=spalte['pb'] + spalte['cb'], pre=pre_buf, tokens=[],
                               erste=any(k in ('pb', 'cb') for k, _ in pre_buf)))
            pre_buf = []
        else:
            if not zeilen:
                sys.exit('Token %r vor dem ersten <lb/>' % el.get(XID))
            tok = dict(el=el, kind=name, text=text_von(el), id=el.get(XID), join=el.get('join', ''),
                       ref=el.get('lemmaRef') or '', pos=el.get('pos') or '', ana=el.get('ana') or '',
                       line=zeilen[-1], vor=pending)
            pending = []
            zeilen[-1]['tokens'].append(tok)
            tokens.append(tok)
    return zeilen, tokens


def lemma_ids(ref):
    return [t.split('#')[-1] for t in ref.split()]


def lies_orth():
    lex = etree.parse(str(LEXIKON))
    return {el.get(XID): (el.findtext(TEI + 'form/' + TEI + 'orth') or '').strip() for el in lex.iter(TEI + 'entry')}


# ------------------------------------------------------------------ Darstellung

def tokentext(toks, markiert):
    """Tokens als Zeile; join="left"/"right" klebt ohne Leerzeichen, Nachbarteile stehen in Winkelklammern."""
    out, klebt = '', True
    for t in toks:
        s = '‹%s›' % t['text'] if t['id'] in markiert else t['text']
        if not klebt and t['join'] not in ('left', 'both'):
            out += ' '
        out += s
        klebt = t['join'] in ('right', 'both')
    return out


def umbruch_suffix(zeilen, i):
    """Marke fuer das Zeilenende: Zeilenwechsel, bei Spalten- oder Seitenwechsel dahinter dessen Art."""
    s = '↵'
    if i + 1 < len(zeilen):
        arten = [('Blatt ' if k == 'pb' else 'Spalte ') + n for k, n in zeilen[i + 1]['pre']]
        if arten:
            s += ' ‖ ' + ', '.join(arten)
    return s


def zeilenlabel(zeile, bezug):
    return zeile['n'] if zeile['col'] == bezug['col'] else '%s %s' % (zeile['col'], zeile['n'])


def fundstelle(zeile):
    return 'Blatt %s, Zeile %s' % (zeile['col'], zeile['n'])


# ---------------------------------------------------------------- Nachbarteile

TRENNZEICHEN = ('-', '=', '¬', '⸗')


def wortteil(tok):
    """Ein Token, das Teil eines Wortes sein kann: ein <w>, oder ein <pc>, das nur aus Buchstaben besteht."""
    return tok['kind'] == 'w' or (tok['kind'] == 'pc' and tok['text'].isalpha())


def suche_nachbar(tokens, i, seite):
    """(Nachbar, Grund, Kopfzeile, Trennzeichen) fuer eine Seite.

    Nachbar ist None, wenn die Lage nicht eindeutig ist; dann nennt Grund, woran es liegt.
    Eindeutig heisst: zwischen Rest und Nachbar liegt genau ein <lb/>, oder ein Spalten- oder
    Seitenwechsel samt Kopfzeile der neuen Spalte (Zeile 1), die uebersprungen wird; ein
    Trennzeichen am Zeilenende vor dem Wechsel zaehlt nicht als Nachbar.
    """
    t = tokens[i]
    if t['line']['erste']:
        return None, 'der Rest steht selbst in der Kopfzeile', False, False
    n = len(tokens)
    j = i - 1 if seite == 'davor' else i + 1
    trenn = False
    if seite == 'danach' and 0 <= j < n and tokens[j]['kind'] == 'pc' and tokens[j]['text'] in TRENNZEICHEN and not tokens[j]['vor']:
        trenn = True
        j += 1
    if not 0 <= j < n:
        return None, 'kein Token %s' % seite, False, False
    nb = tokens[j]
    ev = t['vor'] if seite == 'davor' else nb['vor']
    if not ev:
        return None, 'kein Zeilenwechsel direkt %s' % seite, False, False
    kopf = False
    if seite == 'davor':
        if len(ev) != 1:
            return None, 'Spalten- oder Seitenwechsel direkt davor', False, False
        if nb['line']['erste']:
            kopf = True
            while j >= 0 and tokens[j]['line'] is nb['line']:
                j -= 1
            if j < 0:
                return None, 'kein Token vor der Kopfzeile', False, False
            nb = tokens[j]
        if nb['kind'] == 'pc' and nb['text'] in TRENNZEICHEN and j >= 1:
            trenn = True
            nb = tokens[j - 1]
    else:
        if nb['line']['erste']:
            kopf = True
            kopfzeile = nb['line']
            while j < n and tokens[j]['line'] is kopfzeile:
                j += 1
            if j >= n:
                return None, 'kein Token hinter der Kopfzeile', False, False
            nb = tokens[j]
            ev = nb['vor']
        if len(ev) != 1:
            return None, 'mehrere Umbrüche danach', False, False
    if not wortteil(nb):
        return None, 'Satzzeichen als Nachbar (%s)' % nb['text'], False, False
    return nb, '', kopf, trenn


def bestimme_nachbarn(tokens, i):
    """(lage, nachbar, grund, kopfzeile, trennzeichen): lage ist davor, danach oder unklar."""
    d, g_davor, k_davor, t_davor = suche_nachbar(tokens, i, 'davor')
    a, g_danach, k_danach, trenn = suche_nachbar(tokens, i, 'danach')
    if d is not None and a is None:
        return 'davor', d, '', k_davor, t_davor
    if a is not None and d is None:
        return 'danach', a, '', k_danach, trenn
    if d is not None and a is not None:
        return 'unklar', None, 'Zeilenanfang und Zeilenende zugleich: der Rest steht allein in seiner Zeile', False, False
    return 'unklar', None, 'davor: %s; danach: %s' % (g_davor, g_danach), False, False


def regel_e(formen, form, ausser, orth):
    """(Vorschlag oder None, Grund, Zahl der Vergleichsbelege) fuer die verbundene Form."""
    occ = [t for t in formen.get(form.lower(), []) if t['id'] not in ausser]
    n = len(occ)
    if n == 0:
        return None, 'Die Form %s steht in der WZB sonst nicht als eigenes Token.' % form, 0
    zaehlung = Counter((t['ref'], t['pos']) for t in occ)
    if len(zaehlung) > 1:
        def lemma_label(r):
            return ' '.join('%s %s' % (i, orth.get(i, '?')) for i in lemma_ids(r)) if r else 'ohne Lemma'
        teile = ', '.join('%s %s (%d)' % (lemma_label(r), p or 'ohne Wortart', k) for (r, p), k in zaehlung.most_common())
        return None, 'Die Form %s steht %d-mal als eigenes Token, aber uneinheitlich: %s.' % (form, n, teile), n
    (ref, pos), = zaehlung
    if not ref:
        return None, 'Alle %d eigenen Belege der Form %s tragen kein Lemma.' % (n, form), n
    ids = lemma_ids(ref)
    if len(ids) != 1:
        return None, 'Die %d eigenen Belege der Form %s tragen mehrere Lemmata (%s).' % (n, form, ' '.join(ids)), n
    if ids[0] == SAMMELLEMMA:
        return None, 'Alle %d eigenen Belege der Form %s hängen selbst am Sammellemma abc.' % (n, form), n
    if ids[0] not in orth or not orth[ids[0]]:
        sys.exit('%s: %s steht nicht in lexicon.xml' % (form, ids[0]))
    return dict(lemma=ids[0], orth=orth[ids[0]], pos=pos, belege=[t['id'] for t in occ]), '', n


def annotation_text(tok, orth):
    if not tok['ref']:
        return 'kein Lemma' + (', Wortart %s' % tok['pos'] if tok['pos'] else '')
    ids = lemma_ids(tok['ref'])
    return '%s %s, Wortart %s' % (' '.join(ids), ' / '.join(orth.get(i, '?') for i in ids), tok['pos'] or 'ohne')


# ------------------------------------------------------------------- Fallbau

def partner_token(tokens, i, seite, gezeigt):
    """(Partner, uebersprungene Zeichen) fuer eine Seite, oder (None, []).

    Ein Satzzeichen ist nie Partner: Ist der unmittelbare Nachbar keiner, ist der Partner das naechste
    Wortteil dahinter, soweit es in den gezeigten Zeilen (gezeigt = xml:ids) steht. Gibt es keines,
    gibt es keinen Partner. Die Zeichen dazwischen stehen in der Reihenfolge des Textes.
    """
    schritt = -1 if seite == 'davor' else 1
    j, uebersprungen = i + schritt, []
    while 0 <= j < len(tokens) and tokens[j]['id'] in gezeigt:
        if wortteil(tokens[j]):
            return tokens[j], (uebersprungen[::-1] if seite == 'davor' else uebersprungen)
        uebersprungen.append(tokens[j]['text'])
        j += schritt
    return None, []


def partner_option(seite, partner, uebersprungen):
    """Antwortoption "Verbinden mit ..." oder None, wenn es keinen Partner gibt."""
    if partner is None:
        return None
    if not uebersprungen:
        return 'Verbinden mit dem Token %s (%s), Lemma in die freie Antwort' % (seite, partner['text'])
    return ('Verbinden mit dem nächsten Wort %s (%s, %s %s), Lemma in die freie Antwort'
            % (seite, partner['text'], 'vor' if seite == 'davor' else 'hinter', ' '.join(uebersprungen)))


def bau_fall(tokens, zeilen, i, formen, orth, fall_ids):
    t = tokens[i]
    z = t['line']
    zi = zeilen.index(z)
    lage, nb, grund_unklar, ueber_kopf, trenn = bestimme_nachbarn(tokens, i)
    prev = tokens[i - 1] if i > 0 else None
    nxt = tokens[i + 1] if i + 1 < len(tokens) else None
    form = t['text']

    # Defensiv: die Fundstelle aus den Umbruechen muss zur xml:id passen.
    teile = t['id'].split('_')
    if len(teile) != 4 or teile[1] != z['col'] or teile[2] != z['n']:
        sys.exit('%s: xml:id passt nicht zur Zeile %s %s' % (t['id'], z['col'], z['n']))

    # Zeilen: eine davor, die eigene, eine danach (hinter einer Kopfzeile noch eine).
    davor = [zeilen[zi - 1]] if zi > 0 else []
    if zi > 1 and zeilen[zi - 1]['erste']:
        davor.insert(0, zeilen[zi - 2])
    danach = []
    if zi + 1 < len(zeilen):
        danach.append(zeilen[zi + 1])
        if zeilen[zi + 1]['erste'] and zi + 2 < len(zeilen):
            danach.append(zeilen[zi + 2])
    gezeigt = {x['id'] for zeile in davor + [z] + danach for x in zeile['tokens']}

    getilgt = False
    partner = {}   # nur bei unklarer Lage: Seite -> (Partner, uebersprungene Zeichen)
    if lage == 'davor':
        stamm = nb['text'].rstrip(''.join(TRENNZEICHEN))
        getilgt = stamm != nb['text']
        verbunden = stamm + form
        markiert = {nb['id']}
    elif lage == 'danach':
        verbunden = form + nb['text']
        markiert = {nb['id']}
    else:
        verbunden = ''
        partner = {s: partner_token(tokens, i, s, gezeigt) for s in ('davor', 'danach')}
        markiert = {p['id'] for p, _ in partner.values() if p is not None}

    vorschlag, grund, n_vergleich = (None, '', 0)
    if verbunden:
        vorschlag, grund, n_vergleich = regel_e(formen, verbunden, {t['id'], nb['id']}, orth)
    gruppe = 'C' if lage == 'unklar' else ('A' if vorschlag else 'B')

    def nummer(zeile):
        return dict(n=zeilenlabel(zeile, z),
                    text=tokentext(zeile['tokens'], markiert) + ' ' + umbruch_suffix(zeilen, zeilen.index(zeile)))

    pos = z['tokens'].index(t)
    beleg = dict(werk='Wenzelsbibel (WZB)', fundstelle=fundstelle(z), xml_id=t['id'], wortart=t['pos'],
                 zeilen_davor=[nummer(x) for x in davor], zeile_n=z['n'],
                 treffer_davor=tokentext(z['tokens'][:pos], markiert), treffer=form,
                 treffer_danach=(tokentext(z['tokens'][pos + 1:], markiert) + ' ' + umbruch_suffix(zeilen, zi)).strip(),
                 zeilen_danach=[nummer(x) for x in danach])

    # Hinweis unter den Belegen (HTML).
    hinweis = ['‹ › markiert %s, ↵ den Zeilenwechsel (%s); ‖ einen Spalten- oder Seitenwechsel.'
               % ('den Nachbarteil' if lage != 'unklar' else 'die Wörter, zwischen denen die Antwort wählt', mono('<lb/>'))]
    if lage in ('davor', 'danach'):
        hinweis.append('Nachbarteil %s: %s, %s. Heutige Annotation: %s.'
                       % (lage, mono(nb['text']), mono(nb['id']), e(annotation_text(nb, orth))))
        if ueber_kopf:
            hinweis.append('Zwischen Rest und Nachbarteil liegt ein Spalten- oder Seitenwechsel. Die Kopfzeile der neuen Spalte '
                           '(Zeile 1, der laufende Titel) wird übersprungen.')
        if trenn:
            hinweis.append('Zwischen Rest und Nachbarteil steht ein Trennzeichen (%s), das nicht zum Wort zählt.'
                           % mono(' '.join(TRENNZEICHEN)))
        if getilgt:
            hinweis.append('Das Trennzeichen am Ende des Nachbarteils ist in der verbundenen Form weggelassen.')
        if nb['id'] in fall_ids:
            hinweis.append('Der Nachbarteil ist selbst ein Fall dieser Seite (%s): die Antworten zu beiden Karten sollten zusammenpassen.'
                           % mono(nb['id']))
    else:
        hinweis.append('Nachbarteil nicht eindeutig (%s).' % e(grund_unklar))
        for name in ('davor', 'danach'):
            x, zwischen = partner[name]
            if x is None:
                hinweis.append('Kein Wort %s in den gezeigten Zeilen.' % name)
                continue
            hinweis.append('Wort %s: %s, %s. Heutige Annotation: %s.'
                           % (name, mono(x['text']), mono(x['id']), e(annotation_text(x, orth))))
            if zwischen:
                hinweis.append('Zwischen Rest und diesem Wort %s (%s).'
                               % ('steht ein Satzzeichen' if len(zwischen) == 1 else 'stehen %d Satzzeichen' % len(zwischen),
                                  mono(' '.join(zwischen))))
    if gruppe == 'B':
        hinweis.append('Warum kein Vorschlag: %s' % e(grund))
    if gruppe == 'C':
        hinweis.append('Warum kein Vorschlag: Es steht keine verbundene Form fest, an der Regel E prüfen könnte.')

    if gruppe == 'A':
        frage = 'Gehört %s mit dem Nachbarteil %s zu einem Wort (%s)?' % (form, nb['text'], verbunden)
        vs = dict(text=e('KI-Vorschlag (Regel E, %d Belege): %s %s, Wortart %s.'
                         % (n_vergleich, vorschlag['lemma'], vorschlag['orth'], vorschlag['pos'])),
                  begruendung=e('Die Form %s steht in der WZB %d-mal als eigenes Token, alle mit %s %s und Wortart %s '
                                '(ohne Beachtung der Groß- und Kleinschreibung gezählt). Die ersten Belege: %s%s.'
                                % (verbunden, n_vergleich, vorschlag['lemma'], vorschlag['orth'], vorschlag['pos'],
                                   ', '.join(vorschlag['belege'][:3]), ' und weitere' if n_vergleich > 3 else '')),
                  unsicherheit=e('Regel E prüft die Form, nicht ob der Rest hier wirklich zu diesem Nachbarn gehört. '
                                 'Das ist die Frage oben.'))
        optionen = ['Verbinden mit %s zu %s, Lemma wie vorgeschlagen' % (nb['text'], verbunden),
                    'Verbinden, aber anderes Lemma (in die freie Antwort)',
                    'Nicht verbinden', 'Unklar']
    elif gruppe == 'B':
        frage = 'Gehört %s mit dem Nachbarteil %s zu einem Wort (%s)?' % (form, nb['text'], verbunden)
        vs = None
        optionen = ['Verbinden mit %s zu %s, Lemma in die freie Antwort' % (nb['text'], verbunden),
                    'Nicht verbinden', 'Unklar']
    else:
        frage = 'Mit welchem Nachbarn gehört %s zu einem Wort?' % form
        vs = None
        optionen = [o for o in (partner_option(s, *partner[s]) for s in ('davor', 'danach')) if o]
        optionen += ['Nicht verbinden', 'Unklar']
        for o in optionen:
            m = re.search(r'\(([^,)]*)', o)
            if m and not any(c.isalpha() for c in m.group(1)):
                sys.exit('%s: Option nennt ein Satzzeichen als Partner: %s' % (t['id'], o))

    merkmale = [('Form', form), ('heute', 'lemma_2 abc')]
    if lage == 'unklar':
        merkmale.append(('Nachbar', 'nicht eindeutig'))
    else:
        merkmale += [('Nachbar', '%s: %s' % (lage, nb['text'])), ('verbunden', verbunden)]
    merkmale.append(('Vorschlag', ('Regel E, %d Belege' % n_vergleich) if gruppe == 'A' else 'keiner'))

    fall = dict(id=t['id'], gruppe=gruppe, kopf='%s  ·  %s' % (form, fundstelle(z)), frage=frage, merkmale=merkmale,
                belege=[beleg], beleg_hinweis=' '.join(hinweis), vorschlag=vs, optionen=optionen, sichtbar=len(optionen))
    csv_zeile = OrderedDict([
        ('id', t['id']), ('form', form), ('gruppe', gruppe), ('fundstelle', fundstelle(z)), ('lage', lage),
        ('ueber_kopfzeile', 'ja' if ueber_kopf else ''),
        ('nachbar_id', nb['id'] if nb else ''), ('nachbar_text', nb['text'] if nb else ''),
        ('nachbar_annotation', annotation_text(nb, orth) if nb else ''),
        ('token_davor', prev['text'] if prev else ''), ('token_danach', nxt['text'] if nxt else ''),
        ('partner_davor', partner['davor'][0]['text'] if partner.get('davor') and partner['davor'][0] else ''),
        ('partner_danach', partner['danach'][0]['text'] if partner.get('danach') and partner['danach'][0] else ''),
        ('verbunden', verbunden),
        ('vorschlag_lemma', vorschlag['lemma'] if vorschlag else ''), ('vorschlag_orth', vorschlag['orth'] if vorschlag else ''),
        ('vorschlag_wortart', vorschlag['pos'] if vorschlag else ''),
        ('vergleichsbelege', n_vergleich if verbunden else ''),
        ('grund_kein_vorschlag', (grund if gruppe == 'B' else grund_unklar if gruppe == 'C' else '')),
        ('vers_davor', ' | '.join(x['text'] for x in beleg['zeilen_davor'])),
        ('vers', ' '.join(s for s in (beleg['treffer_davor'], '[%s]' % form, beleg['treffer_danach']) if s)),
        ('vers_danach', ' | '.join(x['text'] for x in beleg['zeilen_danach'])),
    ])
    return fall, csv_zeile


def aufschluesselung(zahlen):
    return '%d (%s)' % (sum(zahlen), '+'.join(str(n) for n in zahlen))


def main():
    zeilen, tokens = lies_korpus()
    orth = lies_orth()

    # Fundmenge: exakter Vergleich je lemmaRef-Token, nicht Substring.
    kandidaten = [i for i, t in enumerate(tokens)
                  if t['kind'] == 'w' and SAMMELLEMMA in lemma_ids(t['ref']) and t['text'] in ERWARTET]
    gefunden = Counter(tokens[i]['text'] for i in kandidaten)
    for form, soll in ERWARTET.items():
        if gefunden[form] != soll:
            sys.exit('Form %s: erwartet %d Tokens am Lemma abc, gefunden %d' % (form, soll, gefunden[form]))
    if len(kandidaten) != sum(ERWARTET.values()):
        sys.exit('erwartet %d, gefunden %d' % (sum(ERWARTET.values()), len(kandidaten)))
    fall_ids = {tokens[i]['id'] for i in kandidaten}
    if len(fall_ids) != len(kandidaten):
        sys.exit('doppelte xml:id unter den Fällen')

    formen = defaultdict(list)
    for t in tokens:
        if t['kind'] == 'w':
            formen[t['text'].lower()].append(t)

    reihenfolge = {f: k for k, f in enumerate(ERWARTET)}
    faelle, csv_zeilen = [], []
    for i in sorted(kandidaten, key=lambda i: (reihenfolge[tokens[i]['text']], i)):
        f, c = bau_fall(tokens, zeilen, i, formen, orth, fall_ids)
        faelle.append(f)
        csv_zeilen.append(c)
    # Gruppen der Reihe nach, innerhalb der Gruppe Form, dann Dokumentfolge (stabile Sortierung).
    faelle_sort = sorted(range(len(faelle)), key=lambda k: 'ABC'.index(faelle[k]['gruppe']))
    faelle = [faelle[k] for k in faelle_sort]
    csv_zeilen = [csv_zeilen[k] for k in faelle_sort]

    zahl_g = {g: sum(1 for f in faelle if f['gruppe'] == g) for g in 'ABC'}
    zahl_lage = Counter(c['lage'] for c in csv_zeilen)
    if sum(zahl_g.values()) != len(faelle) or sum(zahl_lage.values()) != len(faelle):
        sys.exit('Gruppenzahlen passen nicht zur Fallzahl')
    form_summe = aufschluesselung([ERWARTET[f] for f in ERWARTET])

    korpus_stand = git('log', '-1', '--format=%h %ad', '--date=short', '--', 'tei/WZB.tei.xml')
    spec = dict(
        kennung='mhdbdb-560-wzb-wortreste',
        titel='WZB: Wortreste am Lemma abc',
        untertitel='%d Wortreste der Wenzelsbibel, die heute am Sammellemma %s „abc“ hängen: Teile von Wörtern, die der Zeilenwechsel '
                   'abgetrennt hat. Entschieden wird je Karte, ob und mit welchem Nachbarteil der Rest zu einem Wort verbunden wird.'
                   % (len(faelle), mono('lemma_2')),
        vorgang='#560',
        anleitung=[
            'Diese Datei ist vollständig. Sie brauchen kein Internet, keine Anmeldung und keine Installation.',
            'Tragen Sie oben Ihren Namen ein. Antworten und Kommentare werden sofort im Browser gespeichert; '
            'die Anzeige oben rechts sagt, ob das gelingt. Zum Zurückschicken drücken Sie <b>JSON</b>. '
            'Mit <b>Import</b> lesen Sie einen früheren Export wieder ein.',
            '<b>Eine Karte gilt für ein Token.</b> Unter jeder Karte steht der Vers mit der Zeile davor und danach. Das Token '
            'selbst ist hervorgehoben, der vermutliche Nachbarteil steht in Winkelklammern (in Gruppe C die beiden Wörter, '
            'zwischen denen die Antwort wählt, Satzzeichen dazwischen werden übersprungen), jeder Zeilenwechsel ist mit '
            '↵ gesetzt. Ihre Entscheidung zur Gruppe, <i>Tokenkorrektur: mit dem Nachbarteil verbinden</i>, ist der '
            'Ausgangspunkt. Gefragt ist nur, ob es in diesem Fall stimmt und welches Lemma das verbundene Wort bekommt.',
            'Jeder Fall hat drei Stände: <b>unbearbeitet</b>, <b>entschieden</b> und <b>geprüft, bleibt offen</b>. '
            'Das Kommentarfeld hängt an keiner Antwort.',
            '<b>Der KI-Vorschlag ist keine Entscheidung.</b> Er steht nur dort, wo die verbundene Form in der WZB sonst als eigenes '
            'Token vorkommt und alle diese Belege dasselbe Lemma mit derselben Wortart tragen (Regel E). Sonst steht auf der Karte, '
            'warum es keinen gibt. Es gibt keine Schaltfläche, die viele Fälle auf einmal setzt. Diese Seite ändert keine Daten.',
            'Gruppe A hat %d Fälle, B %d und C %d.' % (zahl_g['A'], zahl_g['B'], zahl_g['C']),
        ],
        datenstand=[
            ('Korpus', 'tei/WZB.tei.xml, letzte Änderung %s, SHA-256 %s' % (korpus_stand, sha(TEI_DATEI)[:16])),
            ('Lexikon', 'authority-files/lexicon.xml, SHA-256 %s (Lemmata der Vorschläge gegen das Lexikon geprüft)' % sha(LEXIKON)[:16]),
            ('Fallliste', '%d Tokens am Lemma abc mit Text %s, aus dem TEI ermittelt, Zahl je Form gegen die Erwartung geprüft'
             % (len(faelle), form_summe)),
            ('Seite erzeugt mit', 'scripts/review/build-560-wortreste-pruefseite.py am %s, auf dem Stand von Commit %s'
             % (date.today().strftime('%d.%m.%Y'), git('rev-parse', '--short', 'HEAD'))),
        ],
        gruppen=GRUPPEN,
        faelle=faelle,
    )
    seite = render(spec)
    sichtbar = re.sub(r'<script\b.*?</script>', '', seite, flags=re.S | re.I)
    if '`' in sichtbar or '—' in seite:
        sys.exit('Rückwärtsstrich oder Em-Dash in der Seite')
    if re.search(r'https?://|<link\b|<script\s[^>]*src=', seite, re.I):
        sys.exit('externer Verweis in der Seite')

    ZIELORDNER.mkdir(parents=True, exist_ok=True)
    with open(ZIEL, 'w', encoding='utf-8', newline='\n') as f:
        f.write(seite)
    with open(ZIEL_CSV, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(csv_zeilen[0]), delimiter=';', lineterminator='\n')
        w.writeheader()
        w.writerows(csv_zeilen)

    print('Fälle: %d (%s), Aufschlüsselung je Form %s'
          % (len(faelle), '+'.join('%s %d' % (k, v) for k, v in ERWARTET.items()), form_summe))
    print('Nachbarteil: davor %d, danach %d, nicht eindeutig %d (%d)'
          % (zahl_lage['davor'], zahl_lage['danach'], zahl_lage['unklar'], len(faelle)))
    print('Regel-E-Vorschlag: %d, kein Vorschlag bei eindeutigem Nachbarn %d, kein Vorschlag mangels Nachbar %d (%d)'
          % (zahl_g['A'], zahl_g['B'], zahl_g['C'], len(faelle)))
    print('geschrieben: %s (%.0f KB), %s'
          % (ZIEL.relative_to(ROOT), len(seite.encode('utf-8')) / 1024.0, ZIEL_CSV.relative_to(ROOT)))


if __name__ == '__main__':
    main()
