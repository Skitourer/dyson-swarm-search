# Research note

`note.tex` is a Research Note of the AAS (RNAAS), written with AASTeX 7.0.2
([ADR 0006](../docs/decisions/0006-research-note-latex.md)). Results stay as `[TBD: …]`
until the single blind scoring run ([scoring runbook](../docs/operations/scoring-runbook.md)).

## Limits (RNAAS guidelines)

- At most 1,500 words, including title, headers, captions and references; the abstract
  (required) at most 150 words.
- One figure **or** one table; a single author writes in the first person singular.
- Source: <https://journals.aas.org/research-note-preparation-guidelines/>.

## Build

Needs a LaTeX distribution with `latexmk` (TeX Live or MiKTeX) and AASTeX 7: either a
TeX distribution recent enough to ship it, or `aastex702.cls` and `aasjournalv7.1.bst`
from <https://journals.aas.org/authors/aastex.html> copied into this folder (git-ignored).

```bash
cd paper
latexmk -pdf -outdir=build note.tex
texcount -total -sum -inc note.tex   # words of the text; add the references
```

The `build/` folder is git-ignored.

## Before submission

- Fill in the author, affiliation, e-mail and ORCID, and every `[TBD: …]`.
- Choose keywords from the Unified Astronomy Thesaurus (`\keywords{\uat{…}{id}}`).
- Check the word count with references (the AAS count is final).
- Known cosmetic issue: the AASTeX 7.0.2 BibTeX style labels Ren et al. 2026 as "2026a"
  although there is no "2026b"; the AAS typesets the published version itself.
