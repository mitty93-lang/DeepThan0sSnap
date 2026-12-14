# MailLeaf v0.1.0
Open the narrative of a saved email as a standalone HTML reading copy. MailLeaf accepts an EML file and decodes the subject and one eligible plain-text MIME body. It leaves the original HTML alternative, attachment files, embedded messages, sender and recipient headers out of the reading copy. It does not log in to a mailbox, send mail, fetch remote resources or trust any mail content.

**Catalogue:** DS-CAP-05-03, File parsing and OCR. This increment implements local EML parsing; it does not perform OCR. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

Run `python mailleaf.py example.eml > reading-copy.html` with Python 3.11+. Content is escaped literal text; visible URLs are inert. No attachment is extracted or written. Parts marked as attachments, with filenames, or of message type are counted and their descendants are not traversed. Inputs above 3 MB, malformed MIME, HTML-only mail and multiple eligible plain bodies are rejected rather than guessed. Exit 0 complete reading copy, 2 invalid/unsupported input and no HTML. The copy can still contain private text from the selected body; choose its recipients deliberately.

The original illustrative fixture exercises quoted-printable UTF-8, a MIME-encoded subject, an HTML alternative, and an omitted text attachment. Verify its expected HTML with `python oracle.py reading-copy.html`, `python -B -m unittest -v`, and `sha256sum -c SHA256SUMS`. Rebuild with `python package.py ../rebuilt.zip`.
