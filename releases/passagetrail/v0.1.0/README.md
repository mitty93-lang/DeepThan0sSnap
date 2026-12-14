# PassageTrail v0.1.0
Build a small reading packet from disconnected saved sources. Run a seed search, then follow one annotated local reference hop and search those paragraphs using a second set of terms. Results include exact unchanged paragraphs, local revision IDs, original paragraph numbers, evidence hashes and the seed sources that pointed to each follow-up. This is useful for research on a team-approved packet that cannot go to a network service.

**Catalogue:** DS-CAP-05-02, Multi-step search, page fetch and URL reading. This increment implements the saved-collection search and reading workflow, not crawling. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

Python 3.10+:

    python passagetrail.py packet.json example.json --packet-sha256 7cb7a7b8bbb430526cb1f062787bb68c317f43982f585fb568f972d98c93be11

Provide an independently recorded packet SHA-256. In each step, all terms must occur in the same paragraph. Matching applies Unicode compatibility normalization and casefolding; returned paragraphs preserve original text. The algorithm searches the seed packet then visits links from matching source IDs only. Links are local IDs, never URLs; already-seeded documents are not followed again. The fixture is an original illustrative archive desk packet, not actual museum hours. Exit 0 both steps have results, 1 no complete trail, 2 malformed or unpinned input. Review text recipients and rights before sharing an extracted packet. No network, query expansion, autonomous inference, or semantic claim validation occurs.

Verify with python -B -m unittest -v and sha256sum -c SHA256SUMS; rebuild with python package.py ../rebuilt.zip.
