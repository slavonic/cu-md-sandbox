# MineyaObshchayaNovomuchenikam

Минея общая новомученикам и исповедникам Российским (General Menaion for the New Martyrs and
Confessors of Russia).
Издательство Московской патриархии, Москва 2012.
Тексты приводятся по изданию: Мине́ѧ ѻ҆́бщаѧ новомч҃нкѡмъ и҆ и҆сповѣ́дникѡмъ рѡссі̑йскимъ. Москва, 2012.

The source is the color DjVu scan `obsh_minea_nmc.djvu` from minei.ru (302 pages). On the website
it is served as `obsh_minea_nmc.pdf` (see `scripts/library.toml`).

## Status of the text

- **The whole book is OCR output that has not been proofread.** The model was fine-tuned on lines
  from this repository.
- There is no typeset edition of this book to compare against, so accuracy was estimated from
  another witness (see [Accuracy](#accuracy)).

## Chapters

The files have Latin names, and the titles follow the service headings in the book and its table
of contents (PDF pages 298–299). `manifest.xml` lists them with their titles in book order.

| File | Contents |
|---|---|
| `00titul` | Title page |
| `01sobor` | Service to the Synaxis of the New Martyrs and Confessors of Russia |
| `02sschmch` – `11ispovc` | The ten common services, in the order of the table of contents: to a hieromartyr, hieroconfessor, monk-martyr, monk-confessor, martyr, confessor, nun-martyr, nun-confessor, woman martyr and woman confessor |
| `12tikhon` | Service to St Tikhon, Patriarch of All Russia |
| `13tsar` | Service to the Royal Passion-bearers |
| `14akafnmc`, `15akaftsar` | Akathists to the New Martyrs and to the Royal Passion-bearers |
| `16paremii` | Old Testament readings (paroemias) |
| `17apostol` | Epistle and Gospel readings |
| `18bogorvoskr` – `21otpbogor` | Theotokia and dismissal troparia in the eight tones |
| `22oglavl` | Table of contents |

`ocr/index.tsv` gives the first and last page of each file, in DjVu numbering.

## Markup

The markup follows the rest of the repository (see `../markup-tags.md`):
- Paragraphs are separated by a blank line.
- Red text is `=…=` and a red initial is `~`.
- «꙳» stands where it is printed.
- Running heads, page numbers and catchwords are removed, and hyphenated words are joined.

Paragraph breaks and red text were found from the line layout and the color of the page. As a
result paragraphs are sometimes smaller than in hand-made files: consecutive centered rubric lines
are not merged into one paragraph.

### Page tags

Each page begins with `<<label: N>>`. Here `N` is the page of the PDF and `label` is the printed
page number in Church Slavonic numerals. For example, `<<м҃а: 43>>` is printed page 41, which is
page 43 of the PDF. If a page begins with a new paragraph, the tag is on a line of its own;
otherwise it stands inside the paragraph, before the first word of the page.

Because the tag already gives the PDF page, the volume's `offset` in `scripts/library.toml` must
be 0.

The printed number is always the PDF page minus 2. It was checked against the scan, by which
corner the number is in and which side the page is on. PDF page 5 is printed page 3, the start of
the first service; it has no number under the headpiece.

**The PDF differs from the DjVu scan, which has 302 pages.** Two extra pages were removed from the
front of the PDF. The page tags give pages of the PDF, but everything in `ocr/` (`p0045S`,
`pages.tsv`, `index.tsv`) still uses the DjVu numbering, which is PDF page + 2.
- **DjVu pages 1–6** have no text and are left out: the cover, the endpaper and two shots of the
  title page and its verso.
- **DjVu page 302** is also left out: the imprint, in civil script.

## OCR data (`ocr/`)

These files come from the OCR and are kept so that the text can be checked against the scans.
The site builder ignores them. Pages are written `p0045S` (page 45 of the DjVu, page 43 of the PDF) and image
coordinates are in pixels of the page image.

| File | Contents |
|---|---|
| `index.tsv` | One row per chapter: `file`, `date` (empty, since this book has no services for dates of the month), `first_page`, `last_page`, `paragraphs`, `first_paragraph` |
| `<chapter>.words.tsv` | Every word of `chapters/<chapter>.md` with its location: `word`, `page`, `x0 y0 x1 y1` (the box of the line it is on) |
| `pages.tsv` | `pdf` page → `printed` page number, and `how` the number was found (`PDF − 4`, or a description of a page with no number) |
| `headers.tsv` | Running `header` and `catchword` removed from each page |
| `paragraphs.tsv` | Paragraph corrections: `page`, `kind`, `words`. `upper` gives a word capitalized at the start of a paragraph (as read, then as fixed). `glue` gives the two words on either side of a wrong paragraph break that was removed |
| `spaces.tsv` | Missing spaces that were added: `page`, `read`, `fixed` |
| `dropcaps.tsv`, `linestart.tsv`, `stars.tsv` | Drop caps, lost first letters of lines and added «꙳» (see [What was restored rather than read](#what-was-restored-rather-than-read)) |
| `accents.tsv`, `civil_from.tsv`, `civil_doubt.tsv`, `marks_from.tsv`, `words_from.tsv`, `word_fixes.tsv` | Corrections made from the dictionary, from other witnesses and from the page images (see [Accuracy](#accuracy)) |

### What was restored rather than read

Three kinds of correction were made automatically. All of them are listed so they can be
checked:

- **Drop caps (`dropcaps.tsv`: `page`, `read`, `fixed`).** The model does not read the large
  initials, so the first letter was taken from a dictionary of the other books in this repository
  (excluding this book).
  - An empty `fixed` cell means no match was found and the word was left as read.
  - `red` means the line has a red rubric, not a drop cap.
- **First letters of lines (`linestart.tsv`: `page`, `read`, `fixed`).** At the very left edge the
  model sometimes loses a letter, for example «а́до» for «ча́до». Unknown words there were restored
  from the same dictionary.
- **Asterisks (`stars.tsv`: `page`, `spot`, `word`).** The model often misses «꙳» at the end of a
  line, and pale red ones. They were found from the color of the page and inserted after the word
  they follow. `spot` gives the x y of the mark.

## Accuracy

The same text exists on azbyka.ru in civil script, from the 2011 edition. Every word was compared
with it in the paragraphs that could be found there, which is 61 % of all paragraphs.
- **Measured differences.** 0.49 % of words and 0.11 % of letters differ.
- **Upper bound.** This is an upper bound on the error rate, because it also counts real
  differences between the two editions.
- **Not checked this way.** Accents, titla and other diacritics can't be checked against civil
  script. On the Supplementary Menaion (2018), where a typeset text existed, the same model made
  about 0.1 % character errors, most of them in diacritics.

The following corrections were not read but taken from the dictionary, from witnesses or from the
page images. Each file lists the `page`, the word as `read` and as `fixed`:

- **`accents.tsv` (1,459 rows).** Accents and titla from the dictionary of this repository. It
  includes 614 words with confused similar letters, most often и and н («бг҃оро́днченъ» →
  «бг҃оро́диченъ», «мл҃твєниицы» → «мл҃твєнницы»). In each case the word was unknown to the
  dictionary with any accent and became a known word when one letter was replaced.
- **`civil_from.tsv` (65 rows, with a `witness` column).** Words unknown to the dictionary where
  the azbyka text showed a different letter («страда́иьми» → «страда́ньми»). The form taken is the
  dictionary form closest to the reading, so ѡ/о, й/и and ѧ/а stay as printed.
- **`civil_doubt.tsv` (4,648 rows: `page`, `read`, `witness`).** Differences from the azbyka text
  that were only listed, not corrected. These are words with titla, which the civil text can't
  correct, and known words that differ from azbyka.
- **`marks_from.tsv` (76 rows) and `words_from.tsv` (56 rows).** Diacritics and letters taken from
  the same hymns in other books of this repository (Psalter 1978, Horologion 1991, the 1996 Menaia
  and others).
- **`word_fixes.tsv` (147 rows).** Corrections made from the page images. They cover:
  - the title page and the headings of services and sections;
  - places where the witness was from a different edition;
  - the red headings and rubrics, which were all checked against the scan separately because red
    print reads worse than black.

The witness-based corrections were checked against the scan. This covered all corrections of
more than one letter and about 60 random ones. Every similar-letter replacement was read in
context, and the doubtful ones were checked against the scan. Errors found this way were fixed,
either by changing the matching rule or by hand.
