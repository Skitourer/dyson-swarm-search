# ADR 0003: English-only command-line output

- **Context**: AGENTS.md requires user-facing texts in translation resources. This project
  only prints short technical tables and messages for researchers, and its outputs feed
  papers written in English.
- **Decision**: command-line output stays in English, with no i18n layer; recorded as a
  project exception in AGENTS.md. Documentation remains bilingual.
- **Consequences**: no gettext catalogue to maintain; adding a graphical or public
  interface later would reopen this decision.
- **Rejected**: gettext catalogues for a handful of column headers.
