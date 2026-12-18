# ocr_1 — OCR text of the Global Ghost Acres sources

Machine-read text (Chandra 2) of the printed historical sources used by
[Global Ghost Acres](https://jimclifford.ca/spark-drive-archive/)
([repository](https://github.com/jburnford/spark-drive-archive)). The project's commodity vocabulary, industry
ontology and text claims quote these volumes by volume and page. This repository lets every quote be checked
against the text it came from, and the scan the text came from.

Browse and search the volumes at **https://jimclifford.ca/ocr_1/**.

This is raw OCR: uncorrected, page by page, as the model produced it. It is a finding aid and a check on
quotations, not an edition.

## What is here

| Path | What |
|---|---|
| `manifest/volumes.tsv` | One row per OCR'd volume: identifier, title, date, the scan it was read from, pages, OCR settings and date, rights, licence, status, and where its text is |
| `manifest/pieces.tsv` | One row per OCR output folder. Long volumes were read in 25-page pieces; `first_pdf_page` gives each piece's place in the scan |
| `manifest/excluded.tsv` | Volumes that were read but left out of the release, with the reason |
| `manifest/census_page_map.tsv` | Census occupation volumes were read from page subsets. This maps a subset page back to the page of the original scan |
| `text/<volume_id>/` | `<piece>.md.gz` (Markdown, pages separated by numbered rules), `<piece>_metadata.json` (pages, page sizes), and for pieces `<piece>_layout.jsonl.gz` (blocks with labels and bounding boxes, one line per page) |
| `scripts/build_release.py` | Builds this tree from the project's OCR store; `oe_backlog_meta.tsv` (titles and dates for release 2's volumes) and `excluded.tsv` are its inputs |
| `scripts/build_site.py` | Builds the landing page in `docs/` (served at jimclifford.ca/ocr_1) from the manifest |

`volume_id` is the identifier of the scan where it has one: an Internet Archive item, a Statistics Norway report
number, a Leicester Historical Directories item. Follow `source_url` to the scan.

## Releases

- **1.0.0** (December 2026): 702 volumes released, 2 listed.
- **1.1.0** (December 2026): adds 494 volumes (329,258 pages) read on Narval in 25-page pieces (group `oe_backlog`):
  commercial dictionaries and handbooks, US, British, French, German and Austrian consular and commercial
  reports, the *Indian Empire* and other works on India, economic botany, and trade directories. Rows for
  release 1's volumes are unchanged. One volume was left out (see `manifest/excluded.tsv`).

  Titles and dates for these volumes come from the Internet Archive item metadata (fetched 2026-12-17). The
  Archive dates some serial volumes by the first year of the run (1847 for every *Deutsches Handels-Archiv*);
  where the item's volume field gives a later year, that year is used, and `metadata_source` says so. Nine
  volumes of *Das Handels-Museum* remain undated.
- **1.1.1** (December 2026): removes two entries listed as released by mistake. Their OCR folders were empty, so
  they never had text: *Twelfth Census of the United States, 1900*, vol. 6 (scan file part 3) and vol. 8 (scan file
  part 2). They are now in `manifest/excluded.tsv`. 1,194 volumes released.

## Status values

- `released`: the text is in `text/`.
- `listed_only`: OCR'd, but the text is not published (see Rights). Short quotations appear in the project data.

## Rights and licences

The printed works are out of copyright. The licence of each volume's OCR text is in `volumes.tsv` (`licence`):

- **CC0 1.0** for text read from open scans (Internet Archive, Google Books, HathiTrust, Project Gutenberg,
  Statistics Norway, US government, Memoria Chilena). No attribution is required; citation is welcome.
- **CC BY-NC 4.0** for the London and Kelly's directories, read from scans by University of Leicester Special
  Collections, Historical Directories of England & Wales (scans CC BY-NC 2.0 UK). Credit: University of
  Leicester Special Collections. Non-commercial use only. These volumes are in `text/` with that licence; see
  `LICENSES.md`.
- **CC BY-NC 3.0** for four BioStor articles (`biostor-*`), whose scans on the Internet Archive carry that
  licence.
- **Open Government Licence v3.0** for *Museum of Economic Botany, Kew. Specimens distributed 1881–1901*
  (`museumeconomicb00this`), following its scan. Credit: Royal Botanic Gardens, Kew, via the Biodiversity
  Heritage Library.
- **Not released**: text from vendor databases. The *Final Report on the First Census of Production of the
  United Kingdom (1907)*, Cd. 6320, was read from House of Commons Parliamentary Papers (ProQuest); it is listed,
  and the project quotes it only in short excerpts.

## OCR

Chandra 2 (`datalab-to/chandra-ocr-2`) served by vLLM on Alliance Canada and SciNet GPU clusters (Trillium,
Narval), with headers and footers kept and output paginated. The exact settings for each volume are in
`ocr_config`; the dates in `ocr_dates`.

Known limits: tables come out as Markdown or HTML tables whose rows can slip; image descriptions written by the
model appear as image alt text (the images themselves are not included); some pieces of blank pages are empty.

## Citing

Cite the printed work by volume and page, and this release by its DOI (on Zenodo). Page numbers in
`text/` are scan pages; printed page numbers are in the running heads where the OCR kept them.
