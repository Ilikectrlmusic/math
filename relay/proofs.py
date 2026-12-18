"""Rebuild every finite obstruction and check trimmed RUP proofs, with no SAT solver."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
import hashlib
from itertools import accumulate
import lzma
from pathlib import Path
import subprocess
import tempfile

from families import cases, instance
from logic import HERE


def check_one(item):
    import gc
    gc.collect()
    checker, folder, tag, i = item
    name = f'{tag}-{i:02d}'
    path = folder / (name+'.xz')
    cnf = instance(tag, i)
    n = len(cnf.clauses)
    with lzma.open(path, 'rb') as proof:
        deltas = list(map(int, proof.readline().split()))
        if not deltas or min(deltas) <= 0 or sum(deltas) > n:
            raise ValueError(f'{name}: invalid original clause ID')
        # It suffices to refute any subset of the regenerated premises.
        # A certificate can select such a subset but cannot edit a clause.
        cnf.clauses = [cnf.clauses[j-1] for j in accumulate(deltas)]
        claims = proof.read()
    with tempfile.TemporaryFile(mode='w+', encoding='ascii', newline='\n') as stream:
        cnf.write(stream)
        stream.write(claims.decode('ascii'))
        stream.seek(0)
        result = subprocess.run([checker], stdin=stream, text=True, capture_output=True)
    if result.returncode != 0 or int(result.stdout) != claims.count(b'\n'):
        raise ValueError(f'{name}: RUP verification failed {result.stderr}')
    return (name, len(cnf.ids), n, len(deltas), int(result.stdout),
            hashlib.sha256(path.read_bytes()).hexdigest())


def replay(checker, folder, jobs, subset=()):
    all_cases = list(cases())
    selection = {f'{tag}-{i:02d}': (tag, i) for tag, i in all_cases}
    if len(selection) != 141 or len(all_cases) != len(selection):
        raise ValueError('incomplete or repeated case')
    tasks = [(checker, folder, *selection[name]) for name in subset or selection]
    if jobs == 1:
        yield from map(check_one, tasks)
    else:
        with ProcessPoolExecutor(jobs) as pool:
            yield from pool.map(check_one, tasks)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--checker', required=True, type=Path, help='compiled relay/rup.cpp')
    parser.add_argument('--folder', type=Path, default=HERE / 'proofs')
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('names', nargs='*', help='case names such as 469x-00 (default: all)')
    opts = parser.parse_args()
    print('case,variables,clauses,core,derivations,proof_sha256', flush=True)
    for row in replay(opts.checker.resolve(), opts.folder, opts.jobs, opts.names):
        print(*row, sep=',', flush=True)


if __name__ == '__main__':
    main()
