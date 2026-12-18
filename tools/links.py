"""Offline checks for inline Markdown links in the distributed documents."""
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
REPO = 'https://github.com/Ilikectrlmusic/math/'


def members(manifest):
    for line in manifest.read_text(encoding='utf-8').splitlines():
        yield manifest.parent / line.split('  ', 1)[1]


def documents():
    for path in members(ROOT / 'SHA256SUMS'):
        if path.suffix == '.md':
            yield path
        elif path.name in ('CHECKSUMS.sha256', 'MANIFEST.sha256'):
            yield from (p for p in members(path) if p.suffix == '.md')


def destinations():
    index = json.loads((ROOT / 'tools/datasets.json').read_text(encoding='utf-8'))
    version = index['tag']
    files = {'SHA256SUMS', 'math-papers.zip'} | {d['file'] for d in index['datasets'].values()}
    urls = {REPO + 'releases/download/' + version + '/' + f for f in files}
    urls.add(REPO + 'releases/tag/' + version)
    urls.add(REPO + 'archive/refs/tags/' + version + '.zip')
    return urls


def main():
    expected = destinations()
    referenced = set()
    failures = []
    count = 0
    docs = list(documents())
    for doc in docs:
        for number, line in enumerate(doc.read_text(encoding='utf-8').splitlines(), 1):
            for href in re.findall(r'\]\(([^)]+)\)', line):
                url = urlsplit(href)
                if href.startswith((REPO + 'releases/', REPO + 'archive/')):
                    referenced.add(href)
                    valid = href in expected
                elif url.scheme:
                    continue
                else:
                    count += 1
                    target = (doc.parent / unquote(url.path)).resolve() if url.path else doc
                    valid = target.is_relative_to(ROOT) and target.exists()
                    if valid and url.fragment and target.suffix == '.md':
                        # The linked sections have simple, unique headings.
                        anchor = unquote(url.fragment)
                        headings = re.findall(r'^#+ (.+)$', target.read_text(encoding='utf-8'), re.M)
                        valid = any(h.lower().replace(' ', '-') == anchor for h in headings)
                if not valid:
                    failures.append(f'{doc.relative_to(ROOT)}:{number}: {href}')
    for href in sorted(expected - referenced):
        failures.append('Missing release link: ' + href)
    if failures:
        raise SystemExit('\n'.join(failures))
    print(f'{len(docs)} Markdown files, {count} local links and {len(expected)} release URLs checked offline.')


if __name__ == '__main__':
    main()
