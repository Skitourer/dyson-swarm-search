# ADR 0006: Research note in LaTeX with AASTeX 7

- **Context**: the research plan foresees a research note, then a full paper. The Research
  Notes of the AAS (RNAAS) take short, citable notes (at most 1,500 words, one figure or
  table) without peer review, which suits a first, pre-registered result.
- **Decision**: write the note in LaTeX with AASTeX 7.0.2, the current AAS class, in
  `paper/`, with a BibTeX file whose entries were each checked against the paper. The class
  and style files are downloaded from the AAS, not committed; the build runs locally.
- **Consequences**: the source is the one the AAS asks for; results are added only after
  the blind scoring run; no LaTeX in CI for now (the note changes rarely).
- **Rejected**: Markdown converted later (the conversion loses AAS markup such as
  deluxetable); AASTeX 6.3.1 (still in TeX Live, but superseded);
  a full paper first (slower to publish).
