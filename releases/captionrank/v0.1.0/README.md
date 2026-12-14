# CaptionRank v0.1.0
CaptionRank searches image catalogues you already have. It ranks matches against titles, captions and tags, with extra weight on titles, and carries the stored credit into each answer. Editors can find an asset by what it shows without sending the catalogue anywhere. The tool opens only the supplied metadata, never the images or remote links.

**DS-CAP-05-01: Web and image search**, offline image catalogue retrieval. Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. MIT original source.

Use Python 3.11 or later with SQLite FTS5 enabled. Run `python captionrank.py example.json "botanical maple" --limit 2`. The illustrative query returns the two catalogue entries mentioning both terms. Each input row provides id, title, caption, tags, and credit. Up to 10,000 rows or 4 MiB; up to 16 distinct words per query. No search operators are accepted, and credit is returned but not searched. This is metadata retrieval, not a visual similarity search or a rights verification service.

The [SQLite FTS5 reference](https://www.sqlite.org/fts5.html#the_bm25_function) explains column weighting and result order. The bundled tests check ranking, stable tie-breaking, accented text, bounded input and actual CLI behavior.
