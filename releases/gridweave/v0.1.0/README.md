# GridWeave v0.1.0

**Catalogue entry: DS-CAP-05-03 — File parsing and OCR.**

## About

GridWeave turns a defined Excel worksheet range into a standalone HTML table you can open in a browser or include in documentation. It retains merged header geometry and gives every body cell explicit header references. Use it for a grouped measurement table that loses essential context when flattened to CSV or plain text. The source already has to be an XLSX workbook; GridWeave does not extract tables from scans.

## Quick start

Extract the ZIP and run with Python 3.10 or later. Exporting needs no installed dependencies.

    python gridweave.py SI-constants.xlsx "Defining constants" A1:C6 constants.html --header-rows 2 --row-header --caption "SI defining constants"
    python oracle.py constants.html

Open constants.html. The first two rows form the column headings, and the first column in the body describes each row. The grouped heading covers Number and Unit; each numeric cell references its group, specific column and row headings. The example includes three exact SI defining constants and one separate demonstration row for formula omission and special characters.

## Supported workbook data

Use an explicit worksheet name, rectangular cell range and header-row count. The --row-header option designates the first selected body column. Selections with a clipped merge, blank header, hidden rows or columns, embedded resources, external workbook links, or macro code are rejected without partial output. Existing destinations are not overwritten. Formula expressions and cached results are omitted with a visible placeholder; no workbook code is run. Numeric cells preserve their stored numeric form rather than workbook styles, dates, currency formats, or locale. Rich-text styling, links, images and embedded objects are not exported. The output includes source SHA-256, sheet name and coordinates. Explicit header links implement a structural accessibility feature; no screen-reader or general conformance certification was tested.

## Sources and rights

- [NIST SP 330, Section 2, Table 1](https://www.nist.gov/pml/special-publication-330/sp-330-section-2): exact reported constants. The included workbook is an original independently produced fixture, not a NIST-authored spreadsheet.
- [Microsoft Open XML spreadsheet merge reference](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.spreadsheet.mergecells) and [W3C WAI multilevel table headers](https://www.w3.org/WAI/tutorials/tables/multi-level/): relationship and presentation formats.
- fixture.py is a fixture authoring utility; only fixture regeneration needs XlsxWriter 3.3.5. The shipped converter, verification oracle and tests use the Python standard library.

Framework and project direction: **Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.** Original code MIT.
