# SlideScript v0.1.0

Create a standalone rehearsal transcript from a local PowerPoint file. The output follows the deck's declared slide order, identifies hidden slides, and includes shape paragraphs and table rows. Use the slide links to move directly between sections.

```sh
python slidescript.py orientation.pptx > rehearsal.html
python slidescript.py orientation.pptx --notes > private-rehearsal.html
```

Python 3.11+, standard library only for export. Open the HTML as a local file. Speaker notes are skipped by default; review the private variant before sharing. The original demo deliberately orders the second numbered package part first, includes a grouped text box, and preserves text containing angle brackets without interpreting it as HTML. Regenerate with `python-pptx==1.0.2` and `python make_example.py`. The tool reads supported Transitional PresentationML text, not visual layout, diagrams, chart values or embedded objects; shape text follows XML order. It never renders the deck, executes macros, opens external targets or reads media. Invalid input quits with exit 2 before writing a transcript to stdout.

Verify with `python -m unittest -v` and rebuild with `python package.py ../SlideScript.zip`.

Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
