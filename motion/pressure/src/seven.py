"""Seven-vertex certificate primitives. Integer arithmetic, w=3, L=10."""

from linear import project, masks, path, product, canon


def signatures():
    for t in product((1, -1), repeat=6):
        s = t[:3] + (1,) + t[3:]
        if s <= s[::-1]:
            yield s


def key(sig):
    return "".join("+" if x == 1 else "-" for x in sig)


def parameters(sign):
    # Variables (1,Delta_1/Z,...,Delta_7/Z); all inequalities are >=0.
    e = [(1, 0, 0, 0, 0, 0, 0, 0)]
    for i in range(7):
        for s in (1, -1):
            z = [int(s < 0)] + 7 * [0]
            z[i + 1] = s
            e.append(tuple(z))
    for i, j in path(7):
        for a, b in [(i, j), (j, i)]:
            z = [0] * 8
            z[a + 1] = 10
            z[b + 1] = -1
            e.append(tuple(z))
        if sign[i] != sign[j]:
            z = [-11] + [0] * 7
            z[i + 1] = z[j + 1] = 10
            e.append(tuple(z))
    return e


def system(sign, rev, flip, choice):
    # x = (t_min + S/2 - X) / (4Z); X/(2Z)=35/36.
    if flip:
        sign = tuple(-x for x in sign)
    rows = set()
    for i, j in path(7):
        for a, b in [(i, j), (j, i)]:
            row = [0] * 15
            hi = (6 - a if rev else a) < 3
            if hi and sign[a] > 0:
                den, num, offset, dep = 10, 1, 0, 1
            elif hi and choice == 0:
                den, num, offset, dep = 10, 1, 11, -10
            elif hi:
                den, num, offset, dep = 44, 8, 35, -22
            elif sign[a] > 0:
                den, num, offset, dep = 4, 22, 0, -11
            else:
                den, num, offset, dep = 4, 40, -35, 4
            row[8 + b] = den
            row[8 + a] = -num
            row[0] = offset
            row[1 + a] = dep
            rows.add(tuple(row))
    return rows


def cases(sign, mode):
    e = parameters(sign)
    r = system(sign, *mode)
    for order in masks(7):
        v = project(r, 7, order)
        if v is not None:
            yield e + v
        else:
            yield None
