"""Build the ocr_1 release tree from spark's Chandra 2 OCR.

usage (on spark):  python3 -I build_release.py OUT_DIR

Reads  /mnt/data/jic823/trade_sources/_ocr_chandra2/   (book volumes; census_occupations/ and
       textile_auxiliaries/ hold 25-page pieces)
Writes OUT_DIR/text/<volume_id>/...      gzipped Markdown (+ layout JSONL), metadata JSON as is
       OUT_DIR/manifest/volumes.tsv       one row per OCR'd volume: what it is, where it came from, rights, status
       OUT_DIR/manifest/pieces.tsv        one row per OCR output folder (volume or piece), with page range
       OUT_DIR/manifest/census_page_map.tsv  census piece pages -> pages of the original scan

Text is copied only for volumes whose rights allow it (RIGHTS below); the others are listed, not copied.
Nothing in the source tree is changed.
"""
import csv, gzip, json, os, re, shutil, sys, time
from pathlib import Path

SRC = Path("/mnt/data/jic823/trade_sources")
OCR = SRC / "_ocr_chandra2"
OUT = Path(sys.argv[1])
if (OUT / "text").exists():
    sys.exit(f"{OUT}/text exists; build into a new folder")

CONFIG_TRILLIUM = "chandra --include-headers-footers --paginate_output --max-output-tokens 16000 | vllm --max-model-len 40000"
CONFIG_NARVAL = ("chandra --include-headers-footers --paginate_output --max-output-tokens 16000 --no-images --no-html"
                 " | vllm --max-model-len 40000")

# Rights decided with the user 2026-12-15: open sources are released in full under CC0 1.0; the Leicester
# directories (scans CC BY-NC 2.0 UK) under CC BY-NC 4.0 with credit; ProQuest-derived text is excerpt-only.
RIGHTS = {
    "cd6320_census_of_production_1907": "proquest_excerpt_only",
    "cd6320_1912_final_report_census_of_production_1907": "proquest_excerpt_only",
}
LICENCE = {"open": "CC0-1.0", "leicester": "CC-BY-NC-4.0", "proquest_excerpt_only": "",
           "biostor_nc": "CC-BY-NC-3.0", "ogl": "OGL-UK-3.0"}
RELEASED = ("open", "leicester", "biostor_nc", "ogl")
# Release 2: text follows the scan's licence. BioStor scans are CC BY-NC 3.0; the Kew list is under the
# Open Government Licence v3.0 (credit: Royal Botanic Gardens, Kew, via the Biodiversity Heritage Library).
for k in ("biostor-54389", "biostor-54391", "biostor-90258", "biostor-90372"):
    RIGHTS[k] = "biostor_nc"
RIGHTS["museumeconomicb00this"] = "ogl"
LEICESTER = {
    "po_london_1895_p2_street": "https://leicester.contentdm.oclc.org/digital/collection/p16445coll4/id/8845",
    "po_london_1895_p3_commercial": "https://leicester.contentdm.oclc.org/digital/collection/p16445coll4/id/8848",
    "po_london_1895_p4_trades": "https://leicester.contentdm.oclc.org/digital/collection/p16445coll4/id/8852",
    "kellys_essex_1894": "University of Leicester Special Collections, Historical Directories (item 8905)",
    "kellys_suburban_north_1896_p1_localities": "University of Leicester Special Collections, Historical Directories (item 112389)",
    "kellys_suburban_north_1896_p2_commercial_trades": "University of Leicester Special Collections, Historical Directories (item 112399)",
}
LEICESTER_TITLE = {
    "po_london_1895_p2_street": "Post Office London Directory, 1895, Part 2: Street Directory",
    "po_london_1895_p3_commercial": "Post Office London Directory, 1895, Part 3: Commercial & Professional Directory",
    "po_london_1895_p4_trades": "Post Office London Directory, 1895, Part 4: Trades & Professional Directory",
    "kellys_essex_1894": "Kelly's Directory of Essex, 1894",
    "kellys_suburban_north_1896_p1_localities": "Kelly's Directory of the London Suburbs, Northern, 1896: localities",
    "kellys_suburban_north_1896_p2_commercial_trades": "Kelly's Directory of the London Suburbs, Northern, 1896: commercial and trades",
}
for k in LEICESTER:
    RIGHTS[k] = "leicester"

SOURCE_OVERRIDE = {}

def ia_like(v):
    return not re.match(r"^(is_\d|nos_|census1900_|roe\d|usgs_|memoriachilena_|cd6320|colonial_office_list|1882_parts)", v)

def source_url(v):
    if v in SOURCE_OVERRIDE:
        return SOURCE_OVERRIDE[v]
    if v in LEICESTER:
        return LEICESTER[v]
    if v.startswith(("is_", "nos_")):
        return "https://www.ssb.no/ (Statistics Norway historical publications)"
    if v.startswith("census1900_"):
        return "https://www.census.gov/library/publications/1902/dec/vol-01-population.html (US Census Office, 1900; see title)"
    if v.startswith("memoriachilena_"):
        return "https://www.memoriachilena.gob.cl/"
    if v.startswith("cd6320"):
        return "House of Commons Parliamentary Papers (ProQuest); not released"
    if ia_like(v):
        return f"https://archive.org/details/{v}"
    return ""

# --- metadata --------------------------------------------------------------------------------------
META = {}
for l in open(SRC / "_manifest_ia.jsonl"):
    try:
        d = json.loads(l)
    except ValueError:
        continue
    META.setdefault(d["id"], {"title": d.get("title") or "", "date": d.get("date") or "",
                              "contributor": d.get("contributor") or "", "meta_source": "IA item metadata (_manifest_ia.jsonl)"})
tv = Path(sys.argv[2]) if len(sys.argv) > 2 else None
if tv and tv.exists():
    rows = [l.rstrip("\n").split("\t") for l in open(tv) if not l.startswith("#")]
    for r in rows[1:]:
        d = dict(zip(rows[0], r))
        m = META.setdefault(d["volume_id"], {"title": "", "date": "", "contributor": "", "meta_source": ""})
        if not m["title"]:
            m.update(title=d.get("title", ""), meta_source="text_volumes.tsv")
        m["year_printed"] = d.get("year_printed", "")
tx = Path("/mnt/data/jic823/open_empire_corpus/manifests/textile_auxiliaries_2026-12-14.tsv")
for d in csv.DictReader(open(tx), delimiter="\t"):
    m = META.setdefault(d["identifier"], {"title": "", "date": "", "contributor": "", "meta_source": ""})
    if not m["title"]:
        m.update(title=d["title"], meta_source="textile_auxiliaries manifest")

# Release 2 (2026-12-17): the Open Empire backlog read on Narval, with its own title list and a list of
# volumes left out (modern works, licences that forbid derivatives, out of scope), each with a reason.
HERE = Path(__file__).resolve().parent
SKIP = {}
ex = HERE / "excluded.tsv"
if ex.exists():
    for d in csv.DictReader(open(ex), delimiter="\t"):
        SKIP[d["volume_id"]] = d["reason"]
bm = HERE / "oe_backlog_meta.tsv"
if bm.exists():
    for d in csv.DictReader(open(bm), delimiter="\t"):
        m = META.setdefault(d["volume_id"], {"title": "", "date": "", "contributor": "", "meta_source": ""})
        m.update(title=d["title"], date=d["date"], contributor=d["contributor"], meta_source=d["meta_source"])
        if d.get("source_url"):
            SOURCE_OVERRIDE[d["volume_id"]] = d["source_url"]

# --- walk the OCR tree -----------------------------------------------------------------------------
def md_of(folder):
    return [p for p in folder.rglob("*.md") if p.is_file()]

items = []   # (volume_id, piece_tag, folder, group, config)
for d in sorted(OCR.iterdir()):
    if not d.is_dir():
        continue
    if d.name == "census_occupations":
        for p in sorted(d.iterdir()):
            if p.is_dir():
                vol = re.sub(r"^census_", "", re.sub(r"_occ_p\d{5}$", "", p.name))
                items.append((vol, re.sub(r"^census_", "", p.name), p, "census_occupations", CONFIG_NARVAL))
    elif d.name in ("textile_auxiliaries", "dictionaries_batch2", "leicester_directories", "oe_backlog"):
        for p in sorted(d.iterdir()):
            if p.is_dir() and not p.name.startswith("_") and re.sub(r"_p\d{5}$", "", p.name) not in SKIP:
                items.append((re.sub(r"_p\d{5}$", "", p.name), p.name, p, d.name, CONFIG_NARVAL))
    elif d.name not in SKIP:
        items.append((d.name, d.name, d, "volumes", CONFIG_TRILLIUM))

def pages_of(folder):
    for j in folder.rglob("*_metadata.json"):
        try:
            return int(json.load(open(j)).get("num_pages") or 0)
        except Exception:
            return 0
    return 0

def first_pdf_page(folder):
    for j in folder.rglob("*_layout.jsonl"):
        with open(j) as f:
            line = f.readline()
        try:
            return json.loads(line).get("pdf_page", "")
        except ValueError:
            return ""
    return ""

piece_rows, vols = [], {}
for vol, tag, folder, group, config in items:
    rights = RIGHTS.get(vol, "open")
    released = rights in RELEASED
    mds = md_of(folder)
    if not mds:  # an OCR folder with no text (1.1.1: two census parts were listed by mistake)
        print(f"skipped {tag}: no .md output", file=sys.stderr)
        continue
    chars = sum(p.stat().st_size for p in mds)
    mtime = max((p.stat().st_mtime for p in mds), default=0)
    npages = pages_of(folder)
    rel = f"text/{vol}/"
    if released:
        dest = OUT / "text" / vol
        dest.mkdir(parents=True, exist_ok=True)
        for p in folder.rglob("*"):
            if not p.is_file():
                continue
            if p.suffix == ".md":
                with open(p, "rb") as fi, gzip.open(dest / f"{tag}.md.gz", "wb", compresslevel=9) as fo:
                    shutil.copyfileobj(fi, fo)
            elif p.name.endswith("_layout.jsonl"):
                with open(p, "rb") as fi, gzip.open(dest / f"{tag}_layout.jsonl.gz", "wb", compresslevel=9) as fo:
                    shutil.copyfileobj(fi, fo)
            elif p.name.endswith("_metadata.json"):
                shutil.copyfile(p, dest / f"{tag}_metadata.json")
    piece_rows.append([vol, tag, group, npages, first_pdf_page(folder), len(mds), chars,
                       time.strftime("%Y-%m-%d", time.gmtime(mtime)) if mtime else "", config,
                       rel if released else ""])
    v = vols.setdefault(vol, {"group": group, "pages": 0, "pieces": 0, "bytes": 0, "dates": set(), "config": config,
                              "rights": rights})
    v["pages"] += npages; v["pieces"] += 1; v["bytes"] += chars
    if mtime:
        v["dates"].add(time.strftime("%Y-%m-%d", time.gmtime(mtime)))

(OUT / "manifest").mkdir(parents=True, exist_ok=True)
with open(OUT / "manifest" / "pieces.tsv", "w", newline="") as f:
    w = csv.writer(f, delimiter="\t", lineterminator="\n")
    w.writerow(["volume_id", "piece", "group", "pages", "first_pdf_page", "md_files", "md_bytes", "ocr_date",
                "ocr_config", "text_path"])
    w.writerows(piece_rows)

with open(OUT / "manifest" / "volumes.tsv", "w", newline="") as f:
    w = csv.writer(f, delimiter="\t", lineterminator="\n")
    w.writerow(["volume_id", "title", "date", "year_printed", "contributor", "source_url", "group", "pages",
                "pieces", "md_bytes", "ocr_engine", "ocr_config", "ocr_dates", "rights", "licence", "status",
                "text_path", "metadata_source"])
    for vol in sorted(vols):
        v, m = vols[vol], dict(META.get(vol, {}))
        if vol in LEICESTER_TITLE:
            m.update(title=LEICESTER_TITLE[vol], contributor="University of Leicester Special Collections",
                     meta_source="oe_sources/london_directories/SOURCES.md")
        status = "released" if v["rights"] in RELEASED else "listed_only"
        w.writerow([vol, m.get("title", ""), m.get("date", ""), m.get("year_printed", ""), m.get("contributor", ""),
                    source_url(vol), v["group"], v["pages"], v["pieces"], v["bytes"], "Chandra 2 (datalab-to/chandra-ocr-2)",
                    v["config"], ";".join(sorted(v["dates"])), v["rights"], LICENCE[v["rights"]], status,
                    f"text/{vol}/" if status == "released" else "", m.get("meta_source", "")])

# census pieces cut from selected pages: k-th page of an _occ PDF = k-th page flagged occ=1 in occ_pages.tsv
cm = SRC / "census_occupations" / "_pdftext" / "occ_pages.tsv"
with open(cm) as fi, open(OUT / "manifest" / "census_page_map.tsv", "w", newline="") as fo:
    w = csv.writer(fo, delimiter="\t", lineterminator="\n")
    w.writerow(["volume_id", "occ_pdf_page", "scan_page"])
    k = {}
    for d in csv.DictReader(fi, delimiter="\t"):
        if d["occ"] == "1":
            k[d["id"]] = k.get(d["id"], 0) + 1
            w.writerow([d["id"] + "_occ", k[d["id"]], d["page"]])

print(f"{len(vols)} volumes, {len(piece_rows)} folders; released "
      f"{sum(v['rights'] in RELEASED for v in vols.values())}, listed only "
      f"{sum(v['rights'] not in RELEASED for v in vols.values())}")
