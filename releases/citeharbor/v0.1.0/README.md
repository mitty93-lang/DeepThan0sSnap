# CiteHarbor v0.1.0: Offline document questions

DS-CAP-04-02 Desktop and local-file agent workflows. Ask operational questions against local plain text, Markdown labeled lists, and HTML definition lists. CiteHarbor returns exact quotations with source filename, line, and original UTF-8 file SHA-256. It skips Markdown code fences and HTML script/style/template; it never fetches resources or runs the source. The retrieval scorer uses normalized words, fixed aliases and conservative exact query-token coverage. It does not infer unstated facts. When matching sources disagree or nothing matches, no answer is emitted.

    python citeharbor.py build catalog.json fixtures/branch.md fixtures/repair.html
    python citeharbor.py ask catalog.json "Where do I collect my repair ticket?"
    python citeharbor.py update catalog.json revised.json --delete repair.html
    python citeharbor.py restore catalog.json restored.json

The snapshot includes source text and is intended to stay on your computer. Every update writes a fresh path; restore copies previously verified snapshot bytes. Do not distribute indexes containing private sources.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

## CSV evidence and independent qualification

CSV supports the exact header `subject,value`, quoted commas and multi-line values. References use each row's starting source line. Malformed or incomplete records cause the build to fail before writing a snapshot. The added original community fixture is an invented event notice, not a claim about a real organization; it was frozen before running the scorer. The new implementation answered seven questions and withheld three, matching all ten expectations. The prior implementation had six matching outcomes with its supported subset because it could not read CSV. This comparison measures format coverage, not a generalized retrieval improvement.

Run `python qualify.py` for the actual CLI qualification, including source hashes, missing answers, contradiction, malformed CSV, exact snapshot restore and inert HTML.

## Independent archival benchmark

The small archival fixture transcribes factual fields from [NASA Apollo missions](https://www.nasa.gov/specials/apollo50th/missions.html) and [NASA Goddard's Apollo 11 record](https://nssdc.gsfc.nasa.gov/planetary/lunar/apollo11info.html). It includes factual dates and place names only, no third-party media or copied prose. The simulated conflicting erratum is generated separately during the test and is not a NASA record.

The question about “Apollo 11 landing date” is ambiguous between the lunar landing and Earth splashdown. The program withholds the answer and supplies both matching groups. A qualified question cites exact facts and SHA-256. Run `python qualify_archival.py` to replay the evaluation. The exact prior and grammar-matched ranking baselines are recorded separately from the current result.

## Independent metrology and atmosphere replay

Original normalized fact fields are from [NIST SI Length](https://www.nist.gov/pml/owm/si-units-length), [NIST conversion tables](https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors), and [NOAA Air Pressure](https://www.noaa.gov/jetstream/atmosphere/air-pressure). No source prose or assets are copied. Run python qualify_metrology.py. An unqualified sea-level pressure query returns both unit groups and withholds a single answer. The synthetic contradiction is only a test. The tool extracts saved facts; it does not calculate unlisted conversions or supply current weather.

## Snapshot recovery

Use a new filename for each update or restore. The CLI writes and flushes the complete snapshot before making the new filename visible; existing snapshots are never overwritten. Run `python qualify_recovery.py` to reproduce the two-writer, verified restore and self-overwrite checks. Use a local filesystem supporting hard links. The output is a bounded extractive workflow over labeled facts, with no model or network dependency.
