# AugmentedPsalter2

Следованная Псалтирь, том 2 (Augmented Psalter, part 2).
Издание Донского монастыря, Москва 1993.
Тексты приводятся по изданию: Псалтирь слѣдованная, II часть, Донской монастырь, Москва, ҂ацч҃г.

The source is the color DjVu scan `psaltyr2.djvu` from minei.ru (565 pages, about 158 dpi, which
is small). On the website it is served as `psaltyr2.pdf` (see `scripts/library.toml`).

## Status of the text

- **The whole book is OCR output that has not been proofread.**
- **Church Slavonic pages (pp. 3–325).** The text was read by a model fine-tuned on lines from
  this repository.
- **Civil-script pages (pp. 326–557).** These cover the signs of feasts, the Menologion, troparia
  for various occasions and the Paschalion. They are printed in civil script with accents, which
  the model reads badly. So Google Gemini re-read the text of these pages from the page images.
  The line breaks, the position of each word and the red text still come from the OCR model.
- **The four Inter-Hours.** Before the OCR, these were the only chapters in this folder, typeset
  by Ponomar Technologies, Inc. That typeset text is kept as `chapters/08chas1inter.bak`,
  `10chas3inter.bak`, `12chas6inter.bak` and `16chas9inter.bak`. The `.md` files of the same
  names are now the OCR. The typeset text was used only to measure accuracy (see
  [Accuracy](#accuracy)), and `ocr/nabor_i_pechat_1993.tsv` lists where it differs from the 1993
  print.

## Chapters

The files have Latin names, and the titles follow the book's table of contents (p. 565). Both
follow the pattern of `Chasoslov1991`. `manifest.xml` lists them with their titles in book order.

| File | Contents |
|---|---|
| `00nachalo` | Beginning of the Horologion (pp. 3–4) |
| `01polunosch` – `19mpovech` | The daily services: Midnight Office (daily, Saturday, Sunday), Matins, the biblical odes, selected psalms, the Hours with their Inter-Hours, Typika, the Panagia rite, Vespers, Great and Small Compline |
| `20otpvoskr` – `26sedmich` | Troparia and kontakia: resurrectional, weekday, Theotokia, the Triodion and Pentecostarion, common to saints, and how to sing them on weekdays |
| `27znaki` | On the signs of feasts (p. 326), in civil script |
| `28sentyabr` – `39avgust` | Menologion, one month per file, in civil script |
| `40raznye` | Troparia for various occasions (pp. 551–555), in civil script |
| `41paskhaliya` | Paschalion for 1978–2023 (pp. 556–557), in civil script |

**The Paschalion is a table.** It is written out line by line as read, and its columns are mixed
up, so use the scan for it.

`ocr/index.tsv` gives the first and last PDF page of each file.

## Markup

The markup follows the rest of the repository (see `../markup-tags.md`):
- Paragraphs are separated by a blank line.
- Red text is `=…=` and a red initial is `~`.
- «꙳» stands where it is printed.
- `* * *` in `27znaki.md` is a section break.
- Running heads, page numbers and catchwords are removed, and hyphenated words are joined.

Paragraph breaks and red text were found from the line layout and the color of the page. As a
result paragraphs are sometimes smaller than in hand-made files: consecutive centered rubric lines
are not merged into one paragraph.

**Marginal variants** are written as in the typeset text: the passage in the text is in `꙾…꙾`,
followed by the variant from the margin in `[[꙾…꙾]]`. They have not been collected throughout
the book. Only those that had crept into the text and were corrected from the scan are marked
this way (pp. 235 and 265).

### Page tags

Each page begins with `<<label: N>>`. Here `N` is the page of the PDF and `label` is the printed
page number in Church Slavonic numerals. For example, `<<рл҃ѕ: 136>>` is printed page 136, which
is page 136 of the PDF. If a page begins with a new paragraph, the tag is on a line of its own;
otherwise it stands inside the paragraph, before the first word of the page.

The tag already gives the PDF page, so the volume's `offset` in `scripts/library.toml` is 0.

The printed number is always the same as the PDF page. This was checked against the scan on
pp. 4, 6, 8, 9, 137, 200, 300, 450, 540 and 560. Page 137 begins with «Ѱало́мъ ч҃а», as at
`<<137>>` in the typeset text.
- **Page 3** is the start of the Horologion. It has no number under the headpiece.
- **Pages 1–2** are left out: the title page and its verso.
- **Pages 558–565** are left out: the glossary of Church Slavonic words and the table of contents,
  both in civil script.

## OCR data (`ocr/`)

These files come from the OCR and are kept so that the text can be checked against the scans.
The site builder ignores them. Pages are written `p0136S` (page 136 of the PDF) and image
coordinates are in pixels of the page image.

| File | Contents |
|---|---|
| `index.tsv` | One row per chapter: `file`, `date` (empty, since this book has no services for dates of the month), `first_page`, `last_page`, `paragraphs`, `first_paragraph` |
| `<chapter>.words.tsv` | Every word of `chapters/<chapter>.md` with its location: `word`, `page`, `x0 y0 x1 y1` (the box of the line it is on) |
| `pages.tsv` | `pdf` page → `printed` page number, and `how` the number was found (`PDF − 0`, or a description of a page with no number) |
| `headers.tsv` | Running `header` and `catchword` removed from each page |
| `paragraphs.tsv` | Paragraphs that began with a lowercase letter: `page`, `kind`, `words`. `glue` gives the two words on either side of a paragraph break that was removed because the paragraph continued the previous one. `upper` gives a word capitalized at the start of a paragraph after a period or red text (as read, then as fixed) |
| `spaces.tsv` | 10 places where a space was added after punctuation: `page`, `read`, `fixed` |
| `dropcaps.tsv`, `linestart.tsv`, `stars.tsv` | Drop caps, lost first letters of lines and added «꙳» (see [What was restored rather than read](#what-was-restored-rather-than-read)) |
| `accents.tsv`, `marks_from.tsv`, `words_from.tsv`, `word_fixes.tsv`, `fixes.tsv`, `civil_red.tsv` | Corrections made from the dictionary, from other books and from the page images (see [Accuracy](#accuracy)) |
| `nabor_i_pechat_1993.tsv` | 174 places where the typeset text of the four Inter-Hours differs from the 1993 print, all checked against the scan. The columns are in Russian: number, page, a few words of the typeset text before the place, the typeset reading, the 1993 print reading, and what differs |

### What was restored rather than read

Three kinds of correction were made automatically on the Church Slavonic pages. All of them are
listed so they can be checked:

- **Drop caps (`dropcaps.tsv`: `page`, `read`, `fixed`).** The model does not read the large
  initials, so the first letter was taken from a dictionary of the other books in this repository
  (excluding this book).
  - An empty `fixed` cell means no match was found and the word was left as read.
  - `red` means the line has a red rubric, not a drop cap.
- **First letters of lines (`linestart.tsv`: `page`, `read`, `fixed`).** At the very left edge the
  model sometimes loses a letter, for example «~р҃ю̀» for «~цр҃ю̀». Unknown words there were restored
  from the same dictionary.
- **Asterisks (`stars.tsv`: `page`, `spot`, `word`).** The model often misses «꙳» at the end of a
  line, and pale red ones. They were found from the color of the page and inserted after the word
  they follow. `spot` gives the x y of the mark.

None of these, nor the dictionary and witness corrections below, were applied to the civil-script
pages. Rules written for Church Slavonic would only damage them.

## Accuracy

**Church Slavonic pages.** The typeset text of the four Inter-Hours (pp. 136–140, 147–150,
157–160 and 182–185: 17 pages, 19,400 characters) was used only for measurement, not to build
the text.
- **First comparison.** At first the OCR differed from the typeset text in 3.95 % of characters.
- **Each difference checked.** All 237 places where the two differ were checked against the scan:
  - in 174, the print agrees with the OCR;
  - in 48, it agrees with the typeset text;
  - in 7, both are wrong;
  - 8 can't be made out on the scan.
- **Conclusion.** Most of the differences are places where the typeset text differs from the 1993
  print. They are listed in `ocr/nabor_i_pechat_1993.tsv`. Neighboring places are merged into one
  there, and marginal variants (`꙾…꙾[[…]]`) are not counted as differences.
- **Corrected comparison.** With the typeset text corrected to match the print, the OCR differs
  from it in 0.41 % of characters counting accents, titla and other diacritics, and in 0.27 %
  counting letters only.

**Civil-script pages.** There is no typeset text for pp. 326–557, so they can't be measured this
way. Three samples were checked against the scan (pp. 400, 450 and 520, about 190 words):
- **Letters and accents** matched the print.
- **Red initials.** On two lines a red first letter was not marked red.
- **Menologion headings.** Throughout the Menologion, the first word of each day's heading after
  the number came out black, although it is red in the print. This was corrected (see
  `civil_red.tsv` below).

The following corrections were not read but taken from the dictionary, from other books or from
the page images. Unless noted, each file lists the `page`, the word as `read` and as `fixed`:

- **`accents.tsv` (2,668 rows).** Accents and titla from the dictionary of this repository (the
  typeset text of this book is excluded from it). It also covers confused similar letters, most
  often и and н. In each case the word was unknown to the dictionary and became a known word when
  one letter was replaced.
- **`marks_from.tsv` (282 rows) and `words_from.tsv` (339 rows).** Diacritics and letters taken
  from the same hymns in other books of this repository (Horologion 1991, Typikon, Psalter 1978
  and others).
- **`word_fixes.tsv` (251 rows).** Corrections made from the scan. They cover:
  - headings of sections and psalms (in red print the model reads Ѱ and Ч as «Н», and the psalm
    number was run together with the first word);
  - Latin letters, specks, the catchword on p. 3 and marginal notes that had crept into the text;
  - all red rubrics, which were checked against the scan separately because red print reads
    worse than black.
- **`fixes.tsv` (16 rows).** The marginal note «зрѝ» ("see") in the typikon section, pp. 276 and
  315–324, from the scan.
- **`civil_red.tsv` (44 rows: `page`, `word`).** Words on the civil-script pages that were marked
  red. Each is the first word of a day's heading after the number, or a word between two red
  words: `5. Свята́го =проро́ка…=` became `5. =Свята́го проро́ка…=`. All 44 were checked against the
  scan.
