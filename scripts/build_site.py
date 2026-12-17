#!/usr/bin/env python3
"""Build the ocr_1 landing page (docs/, served at https://jimclifford.ca/ocr_1/) from the manifest.

Run from the repository root after build_release.py:  python3 scripts/build_site.py
Writes docs/index.html, docs/.nojekyll and copies manifest/*.tsv to docs/manifest/.
"""
import csv
import html
import json
import re
import shutil
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "manifest"
DOCS = ROOT / "docs"
REPO = "https://github.com/jburnford/ocr_1"
PROJECT = "https://jimclifford.ca/spark-drive-archive/"

GROUPS = {
    "volumes": "Trade, industry and reference volumes",
    "census_occupations": "Census occupation tables",
    "textile_auxiliaries": "Dyeing, printing and textile manuals",
    "dictionaries_batch2": "Commercial dictionaries",
    "leicester_directories": "London and Kelly's directories",
    "oe_backlog": "Commercial handbooks, consular reports and trade periodicals",
}
LICENCES = {
    "CC0-1.0": ("CC0 1.0", "https://creativecommons.org/publicdomain/zero/1.0/"),
    "CC-BY-NC-4.0": ("CC BY-NC 4.0", "https://creativecommons.org/licenses/by-nc/4.0/"),
    "CC-BY-NC-3.0": ("CC BY-NC 3.0", "https://creativecommons.org/licenses/by-nc/3.0/"),
    "OGL-UK-3.0": ("OGL 3.0", "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"),
}


def year_of(row):
    keys = ("year_printed", "date")
    if row["group"] == "leicester_directories":  # directories carry their year only in the title
        keys += ("title",)
    for key in keys:
        m = re.search(r"\b(1[5-9]\d\d|20\d\d)\b", row.get(key) or "")
        if m:
            return int(m.group(1))
    return None


def main():
    rows = list(csv.DictReader(open(MANIFEST / "volumes.tsv", encoding="utf-8"), delimiter="\t"))
    vols = []
    for r in rows:
        url = r["source_url"] if r["source_url"].startswith("https://") else ""
        vols.append({
            "id": r["volume_id"],
            "t": r["title"] or r["volume_id"],
            "k": re.sub(r"^[^0-9A-Za-z\u00C0-\uFFFF]+", "", r["title"] or r["volume_id"]).lower(),
            "y": year_of(r),
            "p": int(r["pages"] or 0),
            "g": r["group"],
            "l": r["licence"],
            "s": r["status"],
            "u": url,
            "n": "" if url else r["source_url"],
        })
    vols.sort(key=lambda v: v["k"])

    released = [v for v in vols if v["s"] == "released"]
    pages = sum(v["p"] for v in released)
    years = [v["y"] for v in released if v["y"]]
    lic = Counter(v["l"] for v in released)
    groups = Counter(v["g"] for v in vols)

    group_opts = "".join(
        f'<option value="{html.escape(g)}">{html.escape(GROUPS.get(g, g))} ({n})</option>'
        for g, n in sorted(groups.items(), key=lambda kv: -kv[1]))
    data = json.dumps({"vols": vols, "groups": GROUPS,
                       "lic": {k: v[0] for k, v in LICENCES.items()}, "repo": REPO},
                      ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")

    page = TEMPLATE
    for key, val in {
        "{{N_RELEASED}}": f"{len(released):,}",
        "{{N_PAGES}}": f"{pages:,}",
        "{{YEARS}}": f"{min(years)}–{max(years)}" if years else "",
        "{{N_CC0}}": f"{lic.get('CC0-1.0', 0):,}",
        "{{N_NC}}": f"{lic.get('CC-BY-NC-4.0', 0):,}",
        "{{N_NC3}}": f"{lic.get('CC-BY-NC-3.0', 0):,}",
        "{{N_OGL}}": f"{lic.get('OGL-UK-3.0', 0):,}",
        "{{N_LISTED}}": f"{sum(1 for v in vols if v['s'] != 'released'):,}",
        "{{GROUP_OPTS}}": group_opts,
        "{{REPO}}": REPO,
        "{{PROJECT}}": PROJECT,
        "{{DATA}}": data,
    }.items():
        page = page.replace(key, val)

    DOCS.mkdir(exist_ok=True)
    (DOCS / "index.html").write_text(page, encoding="utf-8")
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")
    (DOCS / "manifest").mkdir(exist_ok=True)
    for f in sorted(MANIFEST.glob("*.tsv")):
        shutil.copyfile(f, DOCS / "manifest" / f.name)
    print(f"docs/index.html: {len(vols)} volumes listed, {len(released)} released, {pages:,} pages")


TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>OCR 1 — Global Ghost Acres</title>
<meta name="description" content="Machine-read text (Chandra 2) of the printed historical sources used by Global Ghost Acres: trade, industry, census and reference volumes, 1830s–1920s.">
<style>
:root { color-scheme: light; --ink:#1e242b; --muted:#5c6672; --bg:#f8f6f1; --surface:#fff; --border:#dfd9cc;
  --accent:#1d4e6b; --navy:#17374b; --gold:#b58d3d; }
* { box-sizing: border-box; }
html { background: var(--bg); }
body { margin: 0; color: var(--ink); background: var(--bg);
  font: 1rem/1.55 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
header { background: var(--navy); border-bottom: .22rem solid var(--gold); }
nav, main, footer { max-width: 64rem; margin: auto; padding: 1rem clamp(1rem, 4vw, 3rem); }
nav { display: flex; gap: 1.25rem; flex-wrap: wrap; }
nav a { color: #fff; text-decoration: none; font-weight: 650; }
nav a.dim { color: #cedae3; font-weight: 500; }
main { padding-block: 2.25rem 1rem; overflow-wrap: anywhere; }
h1 { margin: 0 0 .4rem; font: bold clamp(2rem, 5vw, 3rem)/1.12 Georgia, serif; }
h2 { font: bold 1.35rem/1.25 Georgia, serif; margin: 2.5rem 0 .75rem; }
.lede { font-size: 1.1rem; max-width: 46rem; margin: 0 0 1.5rem; }
p { max-width: 46rem; }
a { color: var(--accent); text-underline-offset: .14em; }
.kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(10rem, 1fr)); gap: .75rem; margin: 1.5rem 0; }
.kpi { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: .8rem 1rem; }
.kpi .val { font-size: 1.45rem; font-weight: 700; color: var(--accent); font-variant-numeric: tabular-nums; }
.kpi .lbl { font-size: .78rem; color: var(--muted); text-transform: uppercase; letter-spacing: .04em; }
dl { display: grid; grid-template-columns: minmax(8rem, 28%) 1fr; margin: 1rem 0; max-width: 52rem; }
dt, dd { border-top: 1px solid var(--border); margin: 0; padding: .6rem .5rem .6rem 0; }
dt { font-weight: 600; }
code { font-size: .9em; background: #eceae4; padding: .05em .3em; border-radius: 3px; }
.controls { display: flex; gap: .6rem; flex-wrap: wrap; align-items: center; margin: 1rem 0 .5rem; }
.controls input, .controls select { font: inherit; padding: .45rem .6rem; border: 1px solid var(--border);
  border-radius: 6px; background: var(--surface); color: var(--ink); min-width: 0; }
.controls input { flex: 1 1 16rem; }
.controls select { flex: 0 1 18rem; }
#count { color: var(--muted); font-size: .9rem; margin: 0 0 .5rem; }
.tablewrap { overflow-x: auto; border: 1px solid var(--border); border-radius: 8px; background: var(--surface); }
table { border-collapse: collapse; width: 100%; font-size: .92rem; }
th, td { text-align: left; padding: .5rem .7rem; border-bottom: 1px solid var(--border); vertical-align: top; }
th { background: #f1eee6; font-weight: 600; white-space: nowrap; position: sticky; top: 0; }
th button { font: inherit; background: none; border: 0; padding: 0; cursor: pointer; color: inherit; }
th button[aria-sort]::after { content: " ↕"; color: var(--muted); }
th button[aria-sort=ascending]::after { content: " ↑"; color: var(--accent); }
th button[aria-sort=descending]::after { content: " ↓"; color: var(--accent); }
td.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
td.id { font-family: monospace; font-size: .82rem; color: var(--muted); }
td.links a { margin-right: .6rem; white-space: nowrap; }
.tag { display: inline-block; font-size: .75rem; padding: .05rem .4rem; border-radius: 4px; white-space: nowrap; }
.tag.cc0 { background: #dff3e8; color: #146c43; }
.tag.nc { background: #fcf0d4; color: #7a4f01; }
.tag.no { background: #eceae4; color: var(--muted); }
#more { margin: .75rem 0; font: inherit; padding: .45rem .9rem; border: 1px solid var(--border);
  border-radius: 6px; background: var(--surface); color: var(--accent); cursor: pointer; }
footer { border-top: .12rem solid var(--gold); margin-top: 2rem; padding-bottom: 2.5rem; color: var(--muted); font-size: .9rem; }
@media (max-width: 40rem) {
  dl { display: block; } dt { padding-bottom: 0; } dd { border: 0; padding-top: .2rem; }
  td.id, th.id { display: none; }
}
</style>
</head>
<body>
<header><nav><a href="./">OCR 1</a><a class="dim" href="{{PROJECT}}">Global Ghost Acres</a><a class="dim" href="{{REPO}}">GitHub</a></nav></header>
<main>
<h1>OCR 1</h1>
<p class="lede">Machine-read text of the printed sources behind
<a href="{{PROJECT}}">Global Ghost Acres</a>: trade returns, commercial dictionaries, industry manuals,
census occupation tables and trade directories. Every quotation in the project's data can be checked here
against the page it came from, and the scan the page came from.</p>

<div class="kpis">
  <div class="kpi"><div class="val">{{N_RELEASED}}</div><div class="lbl">Volumes released</div></div>
  <div class="kpi"><div class="val">{{N_PAGES}}</div><div class="lbl">Pages of text</div></div>
  <div class="kpi"><div class="val">{{YEARS}}</div><div class="lbl">Years printed</div></div>
  <div class="kpi"><div class="val">{{N_CC0}}</div><div class="lbl">Volumes CC0</div></div>
</div>

<p>This is raw OCR, uncorrected and page by page, as the model produced it. It is a finding aid and a check
on quotations, not an edition. Tables are kept as HTML tables; running heads and page numbers are kept, so a
page can be cited by its printed number.</p>

<h2>Volumes</h2>
<div class="controls">
  <input id="q" type="search" placeholder="Search titles or identifiers" aria-label="Search titles or identifiers">
  <select id="grp" aria-label="Group"><option value="">All groups</option>{{GROUP_OPTS}}</select>
</div>
<p id="count" aria-live="polite"></p>
<div class="tablewrap">
<table>
<thead><tr>
  <th><button data-k="k">Title</button></th>
  <th><button data-k="y">Printed</button></th>
  <th><button data-k="p">Pages</button></th>
  <th>Licence</th>
  <th>Links</th>
  <th class="id"><button data-k="id">Identifier</button></th>
</tr></thead>
<tbody id="rows"></tbody>
</table>
</div>
<button id="more" hidden>Show more</button>

<h2>What each volume holds</h2>
<dl>
  <dt><code>text/&lt;volume_id&gt;/</code></dt>
  <dd>The volume's text as Markdown (<code>.md.gz</code>), pages separated by numbered rules, with a
  metadata file of page counts and sizes. Volumes read in 25-page pieces also have a layout file
  (<code>_layout.jsonl.gz</code>): each block with its label and bounding box, one line per page.</dd>
  <dt><a href="manifest/volumes.tsv">volumes.tsv</a></dt>
  <dd>One row per volume: identifier, title, date, the scan it was read from, pages, OCR settings and date,
  rights, licence and status.</dd>
  <dt><a href="manifest/pieces.tsv">pieces.tsv</a></dt>
  <dd>One row per piece, with the first scan page of each piece.</dd>
  <dt><a href="manifest/excluded.tsv">excluded.tsv</a></dt>
  <dd>Volumes read but left out of the release, with the reason.</dd>
  <dt><a href="manifest/census_page_map.tsv">census_page_map.tsv</a></dt>
  <dd>The census occupation volumes were read from page subsets; this maps each subset page back to the
  page of the original scan.</dd>
</dl>

<h2>Licences</h2>
<dl>
  <dt><span class="tag cc0">CC0 1.0</span></dt>
  <dd>{{N_CC0}} volumes read from open scans (Internet Archive, Google Books, HathiTrust, Project Gutenberg,
  Statistics Norway and others). <a href="https://creativecommons.org/publicdomain/zero/1.0/">No rights
  reserved</a>; citation is welcome.</dd>
  <dt><span class="tag nc">CC BY-NC 4.0</span></dt>
  <dd>{{N_NC}} London and Kelly's directories, read from scans by University of Leicester Special Collections
  (Historical Directories of England &amp; Wales). Credit University of Leicester Special Collections;
  <a href="https://creativecommons.org/licenses/by-nc/4.0/">non-commercial use</a> only.</dd>
  <dt><span class="tag nc">CC BY-NC 3.0</span></dt>
  <dd>{{N_NC3}} BioStor articles, whose scans on the Internet Archive carry
  <a href="https://creativecommons.org/licenses/by-nc/3.0/">CC BY-NC 3.0</a>; the text keeps that licence.</dd>
  <dt><span class="tag nc">OGL 3.0</span></dt>
  <dd>{{N_OGL}} Kew list (<i>Museum of Economic Botany, Kew. Specimens distributed 1881&ndash;1901</i>), whose scan is
  under the <a href="https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/">Open Government
  Licence v3.0</a>. Credit Royal Botanic Gardens, Kew, via the Biodiversity Heritage Library.</dd>
  <dt><span class="tag no">Not released</span></dt>
  <dd>{{N_LISTED}} volumes read from a vendor database are listed but their text is not published.
  The project data quotes them briefly.</dd>
</dl>

<h2>How it was made</h2>
<p>Text read with <a href="https://huggingface.co/datalab-to/chandra-ocr-2">Chandra 2</a> on the Digital Research
Alliance of Canada's Nibi, Narval and Trillium clusters, December 2026. Each volume's OCR settings and dates
are in <code>volumes.tsv</code>. The tree is built by <code>scripts/build_release.py</code> and this page by
<code>scripts/build_site.py</code>.</p>
</main>
<footer>
OCR 1 is part of <a href="{{PROJECT}}">Global Ghost Acres</a>. Source: <a href="{{REPO}}">{{REPO}}</a>.
</footer>
<script id="data" type="application/json">{{DATA}}</script>
<script>
(function () {
  var D = JSON.parse(document.getElementById("data").textContent);
  var rowsEl = document.getElementById("rows"), countEl = document.getElementById("count");
  var q = document.getElementById("q"), grp = document.getElementById("grp"), more = document.getElementById("more");
  var sortKey = "k", sortDir = 1, limit = 200, PAGE = 200;

  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function link(href, text) { var a = document.createElement("a"); a.href = href; a.textContent = text; return a; }

  function filtered() {
    var s = q.value.trim().toLowerCase(), g = grp.value;
    var out = D.vols.filter(function (v) {
      return (!g || v.g === g) && (!s || v.t.toLowerCase().indexOf(s) >= 0 || v.id.toLowerCase().indexOf(s) >= 0);
    });
    out.sort(function (a, b) {
      var x = a[sortKey], y = b[sortKey];
      if (x == null || x === "") return 1; if (y == null || y === "") return -1;
      if (typeof x === "string") { x = x.toLowerCase(); y = y.toLowerCase(); }
      return x < y ? -sortDir : x > y ? sortDir : 0;
    });
    return out;
  }

  function render() {
    var list = filtered(), frag = document.createDocumentFragment();
    list.slice(0, limit).forEach(function (v) {
      var tr = document.createElement("tr");
      tr.appendChild(el("td", null, v.t));
      tr.appendChild(el("td", "num", v.y || ""));
      tr.appendChild(el("td", "num", v.p ? v.p.toLocaleString() : ""));
      var lt = el("td"); var tag = el("span", "tag " + (v.l === "CC0-1.0" ? "cc0" : v.l ? "nc" : "no"), D.lic[v.l] || "Not released");
      lt.appendChild(tag); tr.appendChild(lt);
      var lk = el("td", "links");
      if (v.s === "released") lk.appendChild(link(D.repo + "/tree/main/text/" + encodeURIComponent(v.id), "Text"));
      if (v.u) lk.appendChild(link(v.u, "Scan")); else if (v.n) lk.appendChild(el("span", null, v.n));
      tr.appendChild(lk);
      tr.appendChild(el("td", "id", v.id));
      frag.appendChild(tr);
    });
    rowsEl.replaceChildren(frag);
    var shown = Math.min(limit, list.length);
    countEl.textContent = list.length === D.vols.length
      ? "Showing " + shown + " of " + list.length + " volumes"
      : shown + " of " + list.length + " matching volumes (" + D.vols.length + " in all)";
    more.hidden = list.length <= limit;
    document.querySelectorAll("th button").forEach(function (b) {
      b.setAttribute("aria-sort", b.dataset.k === sortKey ? (sortDir > 0 ? "ascending" : "descending") : "none");
    });
  }

  q.addEventListener("input", function () { limit = PAGE; render(); });
  grp.addEventListener("change", function () { limit = PAGE; render(); });
  more.addEventListener("click", function () { limit += PAGE; render(); });
  document.querySelectorAll("th button").forEach(function (b) {
    b.addEventListener("click", function () {
      if (sortKey === b.dataset.k) sortDir = -sortDir; else { sortKey = b.dataset.k; sortDir = 1; }
      render();
    });
  });
  render();
})();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
