"""Download or unpack selected GitHub Release archives, also from a source ZIP.

The individual-file trust anchors live in the checked-out source. Only reviewed
relative paths are ever written. No Git, package installation or token required.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import tempfile
import time
import urllib.error
import urllib.request
from zipfile import ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / 'tools' / 'datasets.json'
RELEASE = 'https://github.com/Ilikectrlmusic/math/releases/download/'
BLOCK = 1024 * 1024
STUDIES = ('base', 'network', 'latency', 'roundtrip', 'causal', 'topology', 'pressure')


def archive_name(key):
    return {'relay': 'relay-lrat.zip', 'pilots': 'pilot-records.zip'}.get(key, 'motion-' + key + '.zip')


def file_table():
    groups = {key: {} for key in (*STUDIES, 'relay', 'pilots')}

    def add(group, name, size, sha):
        path = PurePosixPath(name)
        if (path.is_absolute() or '..' in path.parts or '\\' in name or ':' in name
                or str(path) != name or name in groups[group]):
            raise ValueError(f'Unsafe or duplicate record: {name}')
        if not re.fullmatch('[a-f0-9]{64}', sha) or (size is not None and size < 1):
            raise ValueError(f'Invalid size or digest for {name}')
        groups[group][name] = (size, sha)

    for source in ('motion', 'pilot'):
        with (ROOT / 'tools' / (source + '-files.tsv')).open(encoding='utf-8', newline='') as handle:
            for name, size, sha in csv.reader(handle, delimiter='\t'):
                if source == 'pilot':
                    if not name.startswith(('motion/roundtrip/logs/pilot/', 'dwell/data/failed/')):
                        raise ValueError(f'Unexpected pilot record: {name}')
                    stage = 'pilots'
                else:
                    parts = PurePosixPath(name).parts
                    if len(parts) >= 3 and parts[:2] == ('motion', 'results'):
                        stage = 'base'
                    elif (len(parts) >= 4 and parts[0] == 'motion' and parts[1] in STUDIES[1:]
                          and parts[2] == 'results'):
                        stage = parts[1]
                    else:
                        raise ValueError(f'Unexpected motion record: {name}')
                add(stage, name, int(size), sha)
    for row in (ROOT / 'relay' / 'results' / 'lrat.sha256').read_text().splitlines():
        sha, name = row.split()
        if not re.fullmatch(r'[A-Za-z0-9_-]+\.xz', name):
            raise ValueError(f'Unexpected proof name: {name}')
        add('relay', 'relay/traces/' + name, None, sha)
    return groups


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(BLOCK), b''):
            h.update(block)
    return h.hexdigest()


def verify(folder, entries):
    for name, (size, sha) in entries.items():
        p = folder / name
        if not p.is_file() or p.is_symlink() or (size is not None and p.stat().st_size != size) or digest(p) != sha:
            raise ValueError(f'Missing or corrupt record: {name}')


def archive(group, folder, members):
    """Produce a deterministic, uncompressed ZIP. The main data are already compressed."""
    name = archive_name(group)
    verify(folder, members)
    raw = 0
    with ZipFile(name, 'x', compression=ZIP_STORED) as z:
        for path in sorted(members):
            src = folder / path
            info = ZipInfo(path, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.file_size = src.stat().st_size
            raw += info.file_size
            with src.open('rb') as source, z.open(info, 'w') as target:
                shutil.copyfileobj(source, target, BLOCK)
    return dict(file=name, files=len(members), bytes=Path(name).stat().st_size,
                unpacked=raw, sha256=digest(Path(name)))


def catalog(groups):
    index = json.loads(INDEX.read_text(encoding='utf-8'))
    if not re.fullmatch(r'v[0-9]+(\.[0-9]+)+', index['tag']):
        raise ValueError('Invalid release tag')
    if set(index['datasets']) != set(groups):
        raise ValueError('Dataset groups do not match the file manifests')
    for key, meta in index['datasets'].items():
        expected = archive_name(key)
        if meta['file'] != expected or meta['files'] != len(groups[key]):
            raise ValueError(f'Inconsistent catalog for {key}')
        if key != 'relay' and sum(size for size, _ in groups[key].values()) != meta['unpacked']:
            raise ValueError(f'Inconsistent total size for {key}')
    return index


def check_archive(path, meta):
    if path.stat().st_size != meta['bytes'] or digest(path) != meta['sha256']:
        raise ValueError(f'Archive size or SHA-256 mismatch: {path}')


def fetch(url, path, meta):
    for attempt in range(3):
        try:
            print(f'GET {url}', flush=True)
            req = urllib.request.Request(url, headers={'User-Agent': 'math-research-data'})
            with urllib.request.urlopen(req, timeout=120) as response, path.open('wb') as target:
                size = 0
                for block in iter(lambda: response.read(BLOCK), b''):
                    size += len(block)
                    if size > meta['bytes']:
                        raise ValueError(f'Unexpected archive size for {path.name}')
                    target.write(block)
            check_archive(path, meta)
            return
        except (OSError, ValueError, urllib.error.URLError) as exc:
            if attempt == 2:
                raise SystemExit(f'Download failed for {path.name}: {exc}. '
                                 'Download in a browser and pass --archives DIR.') from exc
            time.sleep(2 ** attempt)


def unpack(source, folder, meta, members):
    check_archive(source, meta)
    with ZipFile(source) as z:
        infos = z.infolist()
        if len(infos) != len(members) or set(z.namelist()) != set(members):
            raise ValueError('Unexpected archive contents')
        if sum(i.file_size for i in infos) != meta['unpacked']:
            raise ValueError('Unexpected total uncompressed size')
        for name in members:
            target = folder / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(name) as src, target.open('xb') as dst:
                shutil.copyfileobj(src, dst, BLOCK)
    verify(folder, members)


def main():
    groups = file_table()
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest='command', required=True)
    sub.add_parser('list', help='Show archive sizes and browser links')
    for op in ['get', 'verify']:
        p = sub.add_parser(op, help='Restore selected data to a new folder' if op == 'get'
                           else 'Verify unpacked data in an existing folder')
        p.add_argument('group', choices=[*groups, 'motion', 'all'])
        p.add_argument('directory', type=Path, help='Root containing motion/ or relay/')
        if op == 'get':
            p.add_argument('--archives', type=Path, help='Read local ZIPs from this folder instead of downloading')
    p = sub.add_parser('pack', help='Repack all archives from verified files in a new working directory')
    p.add_argument('source', type=Path)
    p.add_argument('--tag', required=True)
    args = cli.parse_args()
    if args.command == 'pack':
        if Path('datasets.json').exists():
            cli.error('Use a fresh working directory')
        data = {key: archive(key, args.source, entries) for key, entries in sorted(groups.items())}
        Path('datasets.json').write_text(json.dumps(dict(tag=args.tag, datasets=data), indent=2) + '\n',
                                         encoding='utf-8')
        return
    index = catalog(groups)
    base = RELEASE + index['tag'] + '/'
    meta = index['datasets']
    if args.command == 'list':
        for key, row in meta.items():
            print(f"{key:12} {row['files']:4} files {row['bytes']/2**20:7.1f} MiB  {base}{row['file']}")
        return
    wanted = [k for k in groups if args.group in ('all', k) or (args.group == 'motion' and k in STUDIES)]
    dest = args.directory.absolute()
    if args.command == 'verify':
        for key in wanted:
            verify(dest, groups[key])
            print(f'{key}: {len(groups[key])} records OK')
        return
    if dest.exists() or dest.is_symlink():
        cli.error('To prevent overwrites, choose a destination that does not exist')
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.math-data-', dir=dest.parent) as temp:
        work = Path(temp)
        for key in wanted:
            row = meta[key]
            filename = row['file']
            if args.archives is not None:
                path = args.archives / filename
            else:
                path = work / filename
                fetch(base + filename, path, row)
            unpack(path, work / 'verified', row, groups[key])
            if args.archives is None:
                path.unlink()
            print(f'{key}: {len(groups[key])} records verified', flush=True)
        if dest.exists() or dest.is_symlink():
            cli.error('Destination appeared while verifying archives')
        (work / 'verified').rename(dest)
    print('Verified data in', dest)


if __name__ == '__main__':
    main()
