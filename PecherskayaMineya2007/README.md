# PecherskayaMineya

Печерская минея (Menaion of the Kiev Caves Lavra), in two volumes.
Киево-Печерская Успенская лавра, Киев 2007.
Тексты приводятся по изданию: Печерская минея (в двух томах). Киево-Печерская Успенская лавра, Киев, 2007.

Volume 1 covers September–February and volume 2 covers March–August. The sources are the color
DjVu scans `kpl_minea_1.djvu` (383 pages) and `kpl_minea_2.djvu` (405 pages) from minei.ru, at
300 dpi. On the website they are served as `kpl_minea_1.pdf` and `kpl_minea_2.pdf` (see
`scripts/library.toml`).

## Status of the text

- **The whole book is OCR output that has not been proofread.** The model was fine-tuned on lines
  from this repository. The top of each line was raised before reading so that the diacritics
  were not cut off.
- **Dates checked.** The day number in every «Мѣ́сѧца …» heading was checked against the scan
  (59 in volume 1, 47 in volume 2), and the wrong ones were corrected.
- There is no typeset edition of this book to compare against, so accuracy was estimated from
  samples checked against the scan (see [Accuracy](#accuracy)).

## Chapters

Files from volume 1 are named `1_NN.md` and files from volume 2 `2_NN.md`, numbered in book
order. `manifest.xml` lists them with their titles in book order.

| File | Contents |
|---|---|
| `1_00` | General service to a Venerable Father of the Caves (pp. 5–40), before the first dated service |
| `1_01` – `1_21` | Services for September–February, one per file, from one «Мѣ́сѧца …» heading to the next |
| `1_22` – `1_59` | Troparia and kontakia for September–February, one file per day |
| `1_60` | Appendix of volume 1: resurrectional and dismissal Theotokia |
| `2_00` | Service to the Synaxis of the Venerable Fathers of the Caves, 2nd Sunday of Great Lent (pp. 5–22) |
| `2_01` – `2_24` | Services for March–August, one per file |
| `2_25` – `2_47` | Troparia and kontakia for March–August, one file per day |
| `2_48` | Appendix of volume 2: resurrectional and dismissal Theotokia for the whole year |

**The dates start over within each volume.** The troparia section of each volume runs through the
months again, so a date can appear twice in the manifest: once for a service and once for a
troparion. Order matters for the website: `from_chapter = "2_00"` in `scripts/library.toml` says
that every chapter from `2_00` onward links to the volume 2 scan.

`ocr/tom1/index.tsv` and `ocr/tom2/index.tsv` give the first and last page of each file.

## Markup

The markup follows the rest of the repository (see `../markup-tags.md`):
- Paragraphs are separated by a blank line.
- Red text is `=…=` and a red initial is `~`.
- «꙳» stands where it is printed.
- Running heads, page numbers and catchwords are removed, and hyphenated words are joined.

Paragraph breaks and red text were found from the line layout and the color of the page. As a
result paragraphs are sometimes smaller than in hand-made files: consecutive centered rubric lines
are not merged into one paragraph.

**Capitalization differs from the other books.** This book prints «Хрⷭ҇то́съ» and its forms
(including the abbreviation without «р»: «Хтⷭ҇а̀», «Хтⷭ҇о́ва»), «Чⷭ҇таѧ» of the Mother of God, and the
name «Ѻ҆́льга» with a capital letter. This was checked against the scan, and the text follows the
print, although the other books in this repository almost always have a lowercase letter in these
words. Pronouns referring to God («Твоегѡ̀», «Є҆гѡ̀») are capitalized in the print only according to
the sense, and were left as read.

### Page tags

Each page begins with `<<label: N>>`. Here `N` is the page of the PDF and `label` is the printed
page number in Church Slavonic numerals. For example, `<<рл҃ѕ: 136>>` is printed page 136, which is
page 136 of the PDF. If a page begins with a new paragraph, the tag is on a line of its own;
otherwise it stands inside the paragraph, before the first word of the page.

Because the tag already gives the PDF page, both volumes have `offset = 0` in
`scripts/library.toml`.

The printed number is always the same as the PDF page, in both volumes. It was checked against the
scan, by which corner the number is in and which side the page is on. Page 5 of each volume is the start of the first
service, under a headpiece.
- **Pages 1–4** of each volume are left out: the title page, its verso (the blessing and the year)
  and the two pages of the table of contents.
- **All other pages** are included, up to p. 383 in volume 1 and p. 405 in volume 2.

## OCR data (`ocr/`)

These files come from the OCR and are kept so that the text can be checked against the scans.
The site builder ignores them. Each volume has its own folder, `ocr/tom1/` and `ocr/tom2/`. Pages
are written `p0136S` (page 136 of the PDF) and image coordinates are in pixels of the page image.

| File | Contents |
|---|---|
| `pages_tom1.tsv`, `pages_tom2.tsv` | `pdf` page → `printed` page number, and `how` the number was found (`PDF − 0`, or a description of a page with no number) |
| `tomN/index.tsv` | One row per chapter: `file`, `date` (empty for the files without a date), `first_page`, `last_page`, `paragraphs`, `first_paragraph` |
| `tomN/<chapter>.words.tsv` | Every word of `chapters/<chapter>.md` with its location: `word`, `page`, `x0 y0 x1 y1` (the box of the line it is on) |
| `tomN/headers.tsv` | Running `header` and `catchword` removed from each page |
| `tomN/paragraphs.tsv` | Paragraph corrections: `page`, `kind`, `words`. `glue` gives the two words on either side of a wrong paragraph break that was removed. `upper` gives a word capitalized at the start of a paragraph (as read, then as fixed). `dropcap` gives a drop cap restored from the dictionary, and `double` a doubled drop cap («Ззна́меньми» → «~Зна́меньми») |
| `tomN/spaces.tsv` | Missing spaces that were added after punctuation: `page`, `read`, `fixed` (none in volume 1, 2 in volume 2) |
| `tomN/dropcaps.tsv`, `tomN/linestart.tsv`, `tomN/stars.tsv` | Drop caps, lost first letters of lines and added «꙳» (see [What was restored rather than read](#what-was-restored-rather-than-read)) |
| `tomN/accents.tsv`, `tomN/red_initial.tsv`, `tomN/mid_red.tsv`, `tomN/double_mid.tsv`, `tomN/fixes.tsv`, `tomN/word_fixes.tsv`, `tomN/final_fixes.tsv` | Corrections made from the dictionary and from the page images (see [Accuracy](#accuracy)) |

### What was restored rather than read

Three kinds of correction were made automatically. All of them are listed so they can be
checked:

- **Drop caps (`dropcaps.tsv`: `page`, `read`, `fixed`).** The model does not read the large
  initials, so the first letter was taken from a dictionary of the other books in this repository
  (excluding this book).
  - An empty `fixed` cell means no match was found and the word was left as read.
  - `red` means the line has a red rubric, not a drop cap.
- **First letters of lines (`linestart.tsv`: `page`, `read`, `fixed`).** At the very left edge the
  model sometimes loses a letter, for example «рⷭ҇та̀» for «хрⷭ҇та̀». Unknown words there were restored
  from the same dictionary.
- **Asterisks (`stars.tsv`: `page`, `spot`, `word`).** The model often misses «꙳» at the end of a
  line, and pale red ones. They are looked for from the color of the page and inserted after the
  word they follow. `spot` gives the x y of the mark. In this book none were added, so both files
  are empty.

## Accuracy

The finished text of each volume was checked against the scan on 29 November 2026, with blind
random samples and with samples of the hard places. All systematic and single errors found were
corrected from the scan and checked again with a new blind sample.

| | Volume 1 | Volume 2 |
|---|---|---|
| Random lines: characters checked | 3,232 | 3,166 |
| Random lines: errors | 4 (0.12 %) | 1 (0.03 %) |
| Drop caps: errors / checked | 2 / 29 | 2 / 29 |
| Headings | 2 / 29 | 1 / 28 |
| Paragraph beginnings | 2 / 27 | 2 / 27 |
| Short lines | 2 / 27 | 2 / 29 |

The following corrections were not read but taken from the dictionary or from the page images.
Unless noted, each file lists the `page`, the word as `read` and as `fixed`; the counts are for
volume 1 / volume 2:

- **`accents.tsv` (326 / 313 rows).** Accents, titla and confused similar letters, from the
  dictionary of this repository.
- **`red_initial.tsv` (95 / 107 rows).** A red first letter `~` where only the initial is red.
- **`mid_red.tsv` (30 / 44 rows, with a `why` column).** Red removed from a black word, or a red
  initial fixed, inside a paragraph.
- **`double_mid.tsv` (29 / 37 rows).** Doubled capitals inside a paragraph («Ххрⷭ҇то́ви» →
  «Хрⷭ҇то́ви»).
- **`fixes.tsv` (9 / 11 rows), `word_fixes.tsv` (180 / 219 rows) and `final_fixes.tsv` (481 / 656
  rows).** Corrections made from the page images: the headings of the days, letters, marks, drop
  caps and paragraph breaks.
