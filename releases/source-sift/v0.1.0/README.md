# SourceSift v0.1.0

## About

SourceSift finds English Wikipedia pages and reusable images on Wikimedia Commons. Research tool builders and editors can turn a short query into source links, attribution and image-license links in a standard result format. It fetches metadata only; the tool neither downloads files nor sends them to a model.

**DS-CAP-05-01: Web and image search**  
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Quick start

Use Python 3.11+ with an internet connection:

```sh
python source_sift.py "red panda" --limit 3
python source_sift.py "red panda" --surface image --format csv
```

The first command lists Wikipedia pages and Commons images, each with a corresponding source. The Commons output includes the file description page, creator where available, and license URL. It defaults to raster images with documented CC BY, CC BY-SA, CC0 or public-domain-mark links. Attribution-required records without a creator are omitted. Always check the file page for complete attribution and reuse terms.

## Operation

- Choose `web`, `image`, or `both` and up to 20 results per surface. Wikimedia receives the search phrase; use public search terms without private text.
- This searches two specified Wikimedia sources, not the entire internet. Coverage and ranking come from those services. If one service is unavailable, the other service's results are preserved and the command exits 1. JSON includes per-source status and retrieval time.
- Queries do not accept custom endpoints. Response lengths, timeouts and redirects are bounded. Returned license links are checked against recognized Creative Commons paths. Image binaries are never fetched or embedded.
- CSV neutralizes spreadsheet formula prefixes. Exit 2 means invalid query parameters. Run `SOURCESIFT_LIVE=1 python -m unittest -v` for local checks plus the actual two-endpoint request.

References: [MediaWiki REST search](https://www.mediawiki.org/wiki/API:REST_API/Reference), [MediaWiki image metadata](https://www.mediawiki.org/wiki/API:Imageinfo), and [DeepSeek standalone search workflow](https://api-docs.deepseek.com/api/search/). Original code: MIT. Third-party records and images remain subject to their own terms.
