#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build Pages — inject the shared navigation + footer + analytics into every site HTML page.

Single source of truth:
  includes/_nav.html     -> page region between <!-- NAV:START key=... --> / <!-- NAV:END -->
  includes/_footer.html  -> page region between <!-- FOOTER:START --> / <!-- FOOTER:END -->
  includes/_matomo.html  -> page region between <!-- MATOMO:START --> / <!-- MATOMO:END -->
                            injected just inside </head> (cookieless Matomo, #124)
  the page's own <title> and <meta name="description">
                         -> page region between <!-- SEO:START --> / <!-- SEO:END -->
                            (canonical URL and Open Graph tags), injected before the
                            Matomo region. A page whose content is chosen by URL
                            parameters (NO_CANONICAL) gets no canonical and no og:url,
                            or every text and lemma would collapse into one URL.

{{ROOT}} in the partials is replaced per page ('' for root pages, '../' for pages
one directory deep). The active nav item (the <a data-nav="..."> matching the page
key) gets aria-current="page" + text-slate-900 font-semibold.

Two page sets:
  PAGES         -> carry the full shared chrome (nav + footer + Matomo).
  MATOMO_PAGES  -> standalone pages (own layout, today only 404.html) that only get the Matomo region,
                   so analytics covers them without rewriting their header/footer.

First run is self-migrating: a page that has no NAV markers yet but does have a
<header>...</header> block has that block replaced by the markered nav (same for
<footer>...</footer>); a page with no MATOMO markers gets the region inserted just
before </head>. Thereafter only the marked regions are rewritten, so the build is
idempotent (a second run produces no diff). A stray descriptive comment left
directly above a nav/footer marker (e.g. "<!-- Header -->") is stripped on each build.

Line endings: the dominant style of the source file wins (a lone CRLF in an
otherwise-LF file does not flip the whole file to CRLF), so the build never
produces a spurious whole-file diff on Windows checkouts.

Usage:
  python scripts/build-pages.py            # rewrite changed pages, print summary
  python scripts/build-pages.py --check    # exit 1 if any page is out of sync (CI gate), no writes
"""

import argparse
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
INCLUDES = REPO_ROOT / "includes"

# page path (relative to repo root) -> (active nav key or None, {{ROOT}} prefix).
# Every page that carries the shared nav/footer chrome must be listed here, or it
# silently escapes the --check drift gate. 404.html is absent here on purpose
# (no standard chrome); it gets analytics-only via MATOMO_PAGES.
PAGES = {
    "index.html": ("start", ""),
    "korpus.html": ("korpus", ""),
    "woerterbuch.html": ("woerterbuch", ""),
    "impressum.html": (None, ""),
    "projekte.html": (None, ""),
    "barrierefreiheit.html": (None, ""),
    "hilfe.html": ("hilfe", ""),
    "hilfe-daten.html": ("hilfe", ""),
    "hilfe-daten-beitragen.html": ("hilfe", ""),
    "hilfe-belege-beitragen.html": ("hilfe", ""),
    "hilfe-begriffe-finden.html": ("hilfe", ""),
    "hilfe-korpussuche.html": ("hilfe", ""),
    "hilfe-playground.html": ("hilfe", ""),
    "hilfe-schema.html": ("hilfe", ""),
    "hilfe-publikationen.html": ("hilfe", ""),
    "hilfe-demnaechst.html": ("hilfe", ""),
    "lemma/index.html": (None, "../"),
    "playground/index.html": ("playground", "../"),
    # JSON-API-Doku: ueber hilfe-daten.html verlinkt, deshalb unter "Hilfe"; eigener Inhalts-CSS-Block, Chrome wie die uebrigen Seiten
    "api/index.html": ("hilfe", "../"),
    # Unterseite Textreihentypologie (#93): hat keinen eigenen Menuepunkt, der Zugang laeuft ueber Footer und Hilfe-Kachel
    "textreihen/index.html": (None, "../"),
    "textreihen/about.html": (None, "../"),
    "textreihen/how-to.html": (None, "../"),
    "textreihen/browser.html": (None, "../"),
    "textreihen/use-cases.html": (None, "../"),
    "textreihen/outreach.html": (None, "../"),
    "textreihen/bibliography.html": (None, "../"),
    "textreihen/download.html": (None, "../"),
    "textreihen/gattungs-explorer-next.html": (None, "../"),
    "textreihen/aufruf-zur-mitarbeit.html": (None, "../"),
    "textreihen/poster.html": (None, "../"),
}

# Pages that carry ONLY the Matomo region, not the shared nav/footer chrome.
# 404.html is a redirect shim: it still wants the analytics snippet, but its
# layout must not be rewritten, so it lives here, not in PAGES.
MATOMO_PAGES = [
    "404.html",
]

# Pages that get the SEO region: every PAGES entry. 404.html does not (it answers
# with status 404 and is never indexed).
SITE_URL = "https://dhcraft.org/mhdbdb-tei-only/"
SEO_PAGES = list(PAGES)
# Content chosen by URL parameters: korpus.html?textId=, woerterbuch.html?q=,
# lemma/?id=. A canonical to the bare page would tell search engines that every
# text and every lemma is a duplicate of it.
NO_CANONICAL = {"korpus.html", "woerterbuch.html", "lemma/index.html"}
OG_IMAGE = SITE_URL + "assets/images/mhdbdb-logo.png"

NAV_START_RE = re.compile(r"<!-- NAV:START[^>]*-->", re.I)
NAV_BLOCK_RE = re.compile(r"<!-- NAV:START[^>]*-->.*?<!-- NAV:END -->", re.S | re.I)
FOOTER_BLOCK_RE = re.compile(r"<!-- FOOTER:START -->.*?<!-- FOOTER:END -->", re.S | re.I)
MATOMO_BLOCK_RE = re.compile(r"<!-- MATOMO:START -->.*?<!-- MATOMO:END -->", re.S | re.I)
HEAD_CLOSE_RE = re.compile(r"(?P<indent>[ \t]*)</head>", re.I)
SEO_BLOCK_RE = re.compile(r"<!-- SEO:START -->.*?<!-- SEO:END -->", re.S | re.I)
MATOMO_START_RE = re.compile(r"<!-- MATOMO:START -->", re.I)
TITLE_RE = re.compile(r"<title>(.*?)</title>", re.S | re.I)
DESCRIPTION_RE = re.compile(r'<meta\s+name="description"\s+content="([^"]*)"', re.S | re.I)
HEADER_MIGRATE_RE = re.compile(r"[ \t]*<header\b.*?</header>", re.S | re.I)
FOOTER_MIGRATE_RE = re.compile(r"[ \t]*<footer\b.*?</footer>", re.S | re.I)
LEADING_COMMENT_RE = re.compile(r"\s*<!--.*?-->\s*", re.S)
# Strip a stray descriptive comment left directly above a marker (a leftover of
# the pre-marker layout, e.g. "<!-- Header/Navigation -->"). Matched by keyword so
# it can never eat an unrelated comment, and it converges (only one such comment
# exists per region), keeping the build idempotent.
STRAY_NAV_COMMENT_RE = re.compile(
    r"[ \t]*<!--\s*(?:Header|Navigation)[^>]*?-->[ \t]*\n(?=[ \t]*<!-- NAV:START)", re.I
)
STRAY_FOOTER_COMMENT_RE = re.compile(
    r"[ \t]*<!--\s*Footer[^>]*?-->[ \t]*\n(?=[ \t]*<!-- FOOTER:START)", re.I
)


def strip_leading_comment(text):
    m = LEADING_COMMENT_RE.match(text)
    return text[m.end():] if m else text


def load_partials():
    nav = strip_leading_comment((INCLUDES / "_nav.html").read_text(encoding="utf-8").replace("\r\n", "\n")).strip()
    footer = strip_leading_comment((INCLUDES / "_footer.html").read_text(encoding="utf-8").replace("\r\n", "\n")).strip()
    matomo = strip_leading_comment((INCLUDES / "_matomo.html").read_text(encoding="utf-8").replace("\r\n", "\n")).strip()
    # Guard: a partial body must never contain marker text, or injection would
    # produce nested/duplicate markers and break idempotency.
    for name, body, tokens in (("_nav.html", nav, ("NAV:START", "NAV:END")),
                               ("_footer.html", footer, ("FOOTER:START", "FOOTER:END")),
                               ("_matomo.html", matomo, ("MATOMO:START", "MATOMO:END"))):
        for tok in tokens:
            if tok in body:
                raise SystemExit(f"includes/{name}: body contains marker text '{tok}' "
                                 f"— partials must not contain marker comments")
    return nav, footer, matomo


def render_nav(nav, root, active_key):
    out = nav.replace("{{ROOT}}", root)
    if active_key:
        def mark(m):
            tag = m.group(0)
            # Swap the whole resting "font-medium text-slate-600" run for the
            # active state, so we never leave a second, conflicting font-weight
            # utility (font-medium) on the active link next to font-semibold.
            tag = tag.replace("font-medium text-slate-600", "text-slate-900 font-semibold")
            # Inject aria-current via regex so it works regardless of whether the
            # anchor is single-line ("<a ") or wrapped across lines ("<a\n  ...").
            tag = re.sub(r"<a\b", '<a aria-current="page"', tag, count=1)
            return tag
        out = re.compile(r'<a\b[^>]*\bdata-nav="' + re.escape(active_key) + r'"[^>]*>').sub(mark, out)
    return out


def inject_matomo(text, matomo, root=""):
    """(Re)generate the Matomo region just inside </head>. Idempotent.

    If the markers already exist, the marked region is replaced in place (the
    START marker keeps its leading column, so a second run is a no-op). Otherwise
    the region is inserted flush-left immediately before the first </head>.
    """
    block = f"<!-- MATOMO:START -->\n{matomo.replace('{{ROOT}}', root)}\n<!-- MATOMO:END -->"
    if MATOMO_BLOCK_RE.search(text):
        return MATOMO_BLOCK_RE.sub(lambda m: block, text, count=1)
    if HEAD_CLOSE_RE.search(text):
        return HEAD_CLOSE_RE.sub(lambda m: f"{block}\n{m.group('indent')}</head>", text, count=1)
    raise ValueError("no MATOMO markers and no </head> to inject Matomo into")


def page_url(rel):
    """Public URL of a page: index.html files are addressed by their directory."""
    if rel == "index.html":
        return SITE_URL
    if rel.endswith("/index.html"):
        return SITE_URL + rel[: -len("index.html")]
    return SITE_URL + rel


def inject_seo(text, rel):
    """(Re)generate the SEO region from the page's own <title> and description. Idempotent.

    Title and description are taken as they stand in the source (already HTML),
    whitespace collapsed; the region sits before the Matomo region, or before
    </head> on a page without one. A page without <title> or description is an
    error: the region would carry nothing to say.
    """
    m_title = TITLE_RE.search(text)
    m_desc = DESCRIPTION_RE.search(text)
    if not m_title or not m_title.group(1).strip():
        raise ValueError("no <title> to derive the SEO region from")
    if not m_desc or not m_desc.group(1).strip():
        raise ValueError('no <meta name="description"> to derive the SEO region from')
    title = " ".join(m_title.group(1).split()).replace('"', "&quot;")
    desc = " ".join(m_desc.group(1).split())
    lines = []
    if rel not in NO_CANONICAL:
        lines.append(f'<link rel="canonical" href="{page_url(rel)}">')
    lines += [
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="MHDBDB">',
        '<meta property="og:locale" content="de_AT">',
        f'<meta property="og:title" content="{title}">',
        f'<meta property="og:description" content="{desc}">',
    ]
    if rel not in NO_CANONICAL:
        lines.append(f'<meta property="og:url" content="{page_url(rel)}">')
    lines.append(f'<meta property="og:image" content="{OG_IMAGE}">')
    block = "<!-- SEO:START -->\n" + "\n".join(lines) + "\n<!-- SEO:END -->"
    if SEO_BLOCK_RE.search(text):
        return SEO_BLOCK_RE.sub(lambda m: block, text, count=1)
    if MATOMO_START_RE.search(text):
        return MATOMO_START_RE.sub(lambda m: f"{block}\n{m.group(0)}", text, count=1)
    if HEAD_CLOSE_RE.search(text):
        return HEAD_CLOSE_RE.sub(lambda m: f"{block}\n{m.group('indent')}</head>", text, count=1)
    raise ValueError("no SEO markers, no Matomo region and no </head> to inject SEO into")


def build_page(text, active_key, root, nav, footer, matomo):
    """Return the page text with the nav/footer/matomo regions (re)generated. text uses \\n."""
    key_attr = f" key={active_key}" if active_key else ""
    nav_block = f"<!-- NAV:START{key_attr} -->\n{render_nav(nav, root, active_key)}\n<!-- NAV:END -->"
    footer_block = f"<!-- FOOTER:START -->\n{footer.replace('{{ROOT}}', root)}\n<!-- FOOTER:END -->"

    if NAV_START_RE.search(text):
        text = NAV_BLOCK_RE.sub(lambda m: nav_block, text, count=1)
    elif HEADER_MIGRATE_RE.search(text):
        if len(HEADER_MIGRATE_RE.findall(text)) > 1:
            raise ValueError("multiple <header> blocks found while migrating — "
                             "ambiguous, cannot pick the site header")
        text = HEADER_MIGRATE_RE.sub(lambda m: nav_block, text, count=1)
    else:
        raise ValueError("no NAV markers and no <header> to migrate")

    if FOOTER_BLOCK_RE.search(text):
        text = FOOTER_BLOCK_RE.sub(lambda m: footer_block, text, count=1)
    elif FOOTER_MIGRATE_RE.search(text):
        if len(FOOTER_MIGRATE_RE.findall(text)) > 1:
            raise ValueError("multiple <footer> blocks found while migrating — "
                             "ambiguous, cannot pick the site footer")
        text = FOOTER_MIGRATE_RE.sub(lambda m: footer_block, text, count=1)
    else:
        raise ValueError("no FOOTER markers and no <footer> to migrate")

    text = inject_matomo(text, matomo, root)

    # Remove stray pre-marker comments left over from the pre-build layout.
    text = STRAY_NAV_COMMENT_RE.sub("", text)
    text = STRAY_FOOTER_COMMENT_RE.sub("", text)
    return text


def process(rel, transform, check, changed, drift, errors):
    """Read a page, apply `transform`, and record the outcome (write unless --check)."""
    path = REPO_ROOT / rel
    if not path.exists():
        errors.append(f"{rel}: file missing")
        return
    # read_bytes statt read_text: read_text() uebersetzt \r\n bereits zu \n
    # (universal newlines), die CRLF-Erkennung sah also nie ein \r\n und
    # jeder Lauf schrieb CRLF-Seiten still auf LF um (#171 F26).
    raw = path.read_bytes().decode("utf-8")
    crlf = raw.count("\r\n")
    lf_only = raw.count("\n") - crlf
    newline = "\r\n" if crlf > lf_only else "\n"
    norm = raw.replace("\r\n", "\n")
    try:
        built = transform(norm)
    except ValueError as exc:
        errors.append(f"{rel}: {exc}")
        return
    if built != norm:
        if check:
            drift.append(rel)
        else:
            path.write_bytes(built.replace("\n", newline).encode("utf-8"))
            changed.append(rel)


def main():
    ap = argparse.ArgumentParser(description="Inject shared nav/footer/matomo partials into site pages.")
    ap.add_argument("--check", action="store_true",
                    help="exit 1 if any page is out of sync with the partials; do not write")
    args = ap.parse_args()

    nav, footer, matomo = load_partials()
    changed, drift, errors = [], [], []
    total = len(PAGES) + len(MATOMO_PAGES)

    for rel, (active_key, root) in PAGES.items():
        process(rel,
                lambda norm, ak=active_key, r=root, p=rel: inject_seo(build_page(norm, ak, r, nav, footer, matomo), p),
                args.check, changed, drift, errors)

    for rel in MATOMO_PAGES:
        process(rel,
                lambda norm, p=rel: inject_seo(inject_matomo(norm, matomo), p) if p in SEO_PAGES else inject_matomo(norm, matomo),
                args.check, changed, drift, errors)

    if errors:
        for e in errors:
            print(f"ERROR {e}", file=sys.stderr)
        return 2

    if args.check:
        if drift:
            print(f"OUT OF SYNC ({len(drift)} of {total} pages):")
            for d in drift:
                print(f"  {d}")
            print("Run `python scripts/build-pages.py` and commit the result.")
            return 1
        print(f"OK — all {total} pages in sync with includes/_nav.html + includes/_footer.html + includes/_matomo.html "
              f"(SEO region on {len(SEO_PAGES)})")
        return 0

    if changed:
        print(f"{len(changed)} page(s) updated:")
        for c in changed:
            print(f"  {c}")
    else:
        print(f"0 pages updated — all {total} already in sync")
    return 0


if __name__ == "__main__":
    sys.exit(main())
