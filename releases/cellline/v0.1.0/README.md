# CellLine v0.1.0: inspect a workbook's formula lineage

DS-CAP-05-03 File parsing and OCR. Follow references from a selected local XLSX formula to sheet/cell inputs, expand bounded local ranges, and report cycles or references that cannot be resolved without outside information. CellLine reads formula tokens without evaluating formulas, invoking external links, or executing macros. It outputs sheet names, cell locations, reference status and a workbook hash, not cell values or formulas. It complements existing document parsing and range export by tracing a live formula structure in the supplied file.

    python -m pip install openpyxl==3.1.5
    python cellline.py workbook.xlsx Summary B3
    python qualify.py

The original qualification workbook models an ordinary cross-sheet summary over two line items. Its independently known graph contains four nodes. The same workflow checks a reference to an outside workbook (held for review), a two-node cycle, malformed package, and out-of-bounds coordinate. Only plain local cell references and bounded rectangular ranges are resolved. Defined names, structured references, dynamic reference functions and special formulas are outside scope and are either held or cannot be inferred from static references. Complete means no held static operand, not a claim that calculation succeeds. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
