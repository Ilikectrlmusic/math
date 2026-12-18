"""Produce fresh positive-hint LRAT proofs and check them without a SAT package.
Only needed to rediscover the certificates. The bundled proofs use RUP.
"""
from argparse import ArgumentParser
import gc
import lzma
from pathlib import Path
import subprocess
import tempfile

from families import cases, instance


def verify(cnf, nvars, lines):
    """A positive hint must be a unit under the local assumptions, or a conflict."""
    derived = {}
    base = len(cnf)
    last = base
    steps = 0
    hints_total = 0
    done = False
    for line in lines:
        if done:
            raise ValueError('trailing data')
        r = list(map(int, line.split()))
        if len(r) < 4 or r[0] <= last or r[-1] != 0:
            raise ValueError('invalid proof line')
        last = r[0]
        sep = r.index(0, 1)
        claim = tuple(r[1:sep])
        hints = r[sep+1:-1]
        if not hints or any(abs(x) > nvars for x in claim):
            raise ValueError('out of range or no hints')
        # Negate the claimed clause. Store exactly the literals made false.
        false = set(claim)
        if any(-x in false for x in claim):
            raise ValueError('tautological claim')
        for pos, hint in enumerate(hints):
            if not 0 < hint < last:
                raise ValueError('bad clause ID')
            c = cnf[hint-1] if hint <= base else derived[hint]
            unit = 0
            for x in c:
                if x in false:
                    continue
                if -x in false or (unit and unit != x):
                    raise ValueError(f'non-unit hint {hint} in derivation {last}')
                unit = x
            if unit:
                false.add(-unit)
            elif pos + 1 != len(hints):
                raise ValueError('hints after conflict')
        if unit:
            raise ValueError(f'missing conflict at {last}')
        derived[last] = claim
        steps += 1
        hints_total += len(hints)
        done = not claim
    if not done:
        raise ValueError('no empty clause')
    return steps, hints_total


def reduce_trace(path):
    """Keep just the cone leading to the empty clause. No trust in the producer."""
    data = {}
    with path.open('rb') as stream:
        for line in stream:
            key, second, _ = line.split(maxsplit=2)
            if second == b'd':
                continue
            data[int(key)] = line
            if second == b'0':
                break
        else:
            raise ValueError('no empty clause from solver')
    keep = {int(key)}
    trimmed = []
    for index, line in reversed(data.items()):
        if index in keep:
            trimmed.append(line)
            hints = line.split(b' 0 ', maxsplit=1)[1].split()[:-1]
            keep.update(map(int, hints))
    return b''.join(reversed(trimmed))


def produce(formula, solver, name=None):
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / 'instance.cnf'
        dst = Path(tmp) / 'proof.lrat'
        with src.open('w', encoding='ascii', newline='\n') as stream:
            formula.write(stream)
        # Three larger formulas are much faster with the default restart policy.
        extra = [] if name in ('x6x7-21', 'x6x7-39', 'x6x7-40') else ['--no-chrono', '--no-stabilize']
        result = subprocess.run([solver, '-q', '--plain', *extra,
                                 '--lrat', '--no-binary', str(src), str(dst)],
                                stdout=subprocess.PIPE, text=True)
        if result.returncode != 20:
            raise RuntimeError((result.returncode, result.stdout))
        data = reduce_trace(dst)
        verify(formula.clauses, len(formula.ids), data.splitlines())
        return lzma.compress(data, preset=2)


def compact(stream, count):
    """Drop all hints, retaining the IDs of every original clause they used."""
    claims = bytearray()
    used = set()
    for line in stream:
        _, _, rest = line.partition(b' ')
        if rest.startswith(b'0 '):
            claims.extend(b'0\n')
            hints = rest[2:]
        else:
            clause, _, hints = rest.partition(b' 0 ')
            claims.extend(clause + b' 0\n')
        used.update(v for v in map(int, hints.split()) if 0 < v <= count)
    keys = sorted(used)
    differences = ' '.join(str(x-y) for x, y in zip(keys, [0]+keys))
    return lzma.compress(differences.encode('ascii') + b'\n' + claims, preset=2)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--solver', help='CaDiCaL executable (omit if checking existing traces)')
    parser.add_argument('--folder', required=True, type=Path, help='LRAT directory')
    parser.add_argument('--compact', type=Path, help='write newly checked RUP proofs here')
    parser.add_argument('names', nargs='*', help='case names such as 469x-00 (default: all)')
    opts = parser.parse_args()
    selection = {f'{tag}-{i:02d}': (tag, i) for tag, i in cases()}
    if opts.compact and opts.folder.resolve() == opts.compact.resolve():
        parser.error('use separate LRAT and RUP directories')
    for name in opts.names or selection:
        gc.collect()
        tag, i = selection[name]
        formula = instance(tag, i)
        path = opts.folder / (name+'.xz')
        if opts.solver:
            opts.folder.mkdir(exist_ok=True, parents=True)
            raw = produce(formula, opts.solver, name)
            path.write_bytes(raw)
        with lzma.open(path, 'rb') as stream:
            n, hints = verify(formula.clauses, len(formula.ids), stream)
        if opts.compact:
            opts.compact.mkdir(exist_ok=True, parents=True)
            with lzma.open(path, 'rb') as stream:
                short = compact(stream, len(formula.clauses))
            (opts.compact/path.name).write_bytes(short)
        print(name, n, hints, flush=True)
        del formula


if __name__ == '__main__':
    main()
