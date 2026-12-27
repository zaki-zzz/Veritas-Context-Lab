"""Exact small-network reference for shared maxima over fixed-size subsets."""
from fractions import Fraction


def _matrix(matrix, width=None):
    if not isinstance(matrix, (list, tuple)) or not matrix:
        raise ValueError("empty matrix")
    for row in matrix:
        if (not isinstance(row, (list, tuple)) or not row or
                any(type(x) is not int for x in row)):
            raise ValueError("expected nonempty integer rows")
        if width is None:
            width = len(row)
        if len(row) != width:
            raise ValueError("matrix width")
    return len(matrix)


def _cover(masks, full, size, target):
    """Minimize occupied slots for each subset of witnessed layer maxima."""
    if len(masks) < size or target not in masks:
        return None
    best = {masks[target]: (target,)}
    for i, mask in masks.items():
        if i == target or not mask:
            continue
        for seen, chosen in list(best.items()):
            union = seen | mask
            if len(chosen) < size and (union not in best or len(best[union]) > len(chosen)+1):
                best[union] = chosen + (i,)
    if full not in best:
        return None
    chosen = best[full]
    fill = [i for i in masks if i not in chosen]
    return tuple(sorted(chosen + tuple(fill[:size-len(chosen)])))


def _step(row, matrix, peak):
    # Inputs have one shared denominator. Output denominator multiplies by 255.
    if not peak:
        return (0,) * len(matrix)
    codes = []
    for value in row:
        code, rem = divmod(255*value, peak)
        code += 2*rem > peak or (2*rem == peak and code % 2 == 1)
        codes.append(code)
    return tuple(peak * max(0, sum(a*b for a, b in zip(weights, codes)))
                 for weights in matrix)


def traces(rows, layers, batch, target):
    """Map shared maximum tuples to (final target sum, one realizing subset).

    Fixed-width nonnegative integer inputs, signed integer maps without bias.
    All arithmetic is exact. The reference is exponential in layer count.
    """
    count = _matrix(rows)
    if min(map(min, rows)) < 0:
        raise ValueError("negative activation")
    if not isinstance(layers, (list, tuple)) or not 1 <= len(layers) <= 4:
        raise ValueError("expected one to four maps")
    width = len(rows[0])
    for matrix in layers:
        width = _matrix(matrix, width)
    if type(batch) is not int or not 1 <= batch <= count:
        raise ValueError("batch size")
    if type(target) is not int or not 0 <= target < count:
        raise ValueError("target index")
    result = {}

    def visit(active, masks, path, denominator):
        level = len(path)
        peaks = {i: max(row) for i, row in active.items()}
        for high in sorted(set(peaks.values())):
            if high < peaks[target]:
                continue
            selected = {i: masks[i] | ((value == high) << level)
                        for i, value in peaks.items() if value <= high}
            witness = _cover(selected, (1 << (level+1)) - 1, batch, target)
            if witness is None:
                continue
            trace = path + (Fraction(high, denominator),)
            next_den = denominator * 255
            weights = layers[level]
            if level+1 == len(layers):
                output = _step(active[target], weights, high)
                result[trace] = (Fraction(sum(output), next_den), witness)
            else:
                next_rows = {i: _step(active[i], weights, high) for i in selected}
                visit(next_rows, selected, trace, next_den)

    visit(dict(enumerate(rows)), dict.fromkeys(range(count), 0), (), 1)
    return result
