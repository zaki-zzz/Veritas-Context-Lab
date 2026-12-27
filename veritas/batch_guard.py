"""Complete, row-ordered batch tables. See BATCHES.md for the representative-set proof."""
from itertools import combinations_with_replacement
from math import comb, gcd, prod


def _features(block):
    """Coefficients of the symmetric product, one per monomial orbit."""
    coeff = [1]
    for v in block:
        # Multiply by (x - v), low powers first.
        coeff = [a - v*b for a,b in zip([0]+coeff, coeff+[0])]
    b = len(block)
    return [prod(coeff[i] for i in indices)
            for indices in combinations_with_replacement(range(b+1), b-1)]


def _extend(pivots, row):
    """Exact elimination over the rationals with primitive integer rows."""
    for i, x in enumerate(row):
        if not x:
            continue
        if i not in pivots:
            pivots[i] = row
            return True
        other = pivots[i]
        row[:] = [a*other[i] - b*x for a,b in zip(row, other)]
        divisor = gcd(*row)
        if divisor > 1:
            row[:] = [v // divisor for v in row]
    return False


def _representatives(scores, target, b):
    # Stronger rivals enter first. An excluded feature is spanned by earlier rows.
    order = sorted((block for block in scores if target not in block),
                   key=lambda block:(-max(scores[block]), block))
    keep, pivots = [], {}
    for block in order:
        if _extend(pivots, _features(block)):
            keep.append(block)
            if len(keep) == comb(2*b-1,b):
                break
    return keep


def _validate(scores, k, b, target):
    if (any(type(v) is not int for v in (k,b,target)) or not 2 <= b <= 4
            or not 0 <= target < k or k % b or type(scores) is not dict
            or len(scores) != comb(k,b)):
        raise ValueError("expected a complete table and a valid target, K and B")
    # Exactly C(k,b) distinct valid keys imply complete coverage.
    for block, row in scores.items():
        if (type(block) is not tuple or len(block) != b
                or any(type(i) is not int or not 0 <= i < k for i in block)
                or tuple(sorted(set(block))) != block
                or type(row) not in (tuple,list) or len(row) != b
                or any(type(x) is not int for x in row)):
            raise ValueError("expected sorted distinct indices with integer total scores")


def certify_batches(scores, k, b, target):
    """Return an exact signed lead, partition witness and retained rival count."""
    _validate(scores, k, b, target)
    keep = _representatives(scores, target, b)
    worst = None
    for group, values in scores.items():
        if target not in group:
            continue
        own = values[group.index(target)]
        rival = max(value for i,value in zip(group, values) if i != target)
        selected = [group]
        used = set(group)
        for block in keep:
            if used.isdisjoint(block):
                rival = max(rival, max(scores[block]))
                selected.append(block)
                break
        candidate = (own-rival, selected)
        if worst is None or candidate < worst:
            worst = candidate
    margin, witness = worst
    left = sorted(set(range(k)).difference(*witness))
    witness.extend(tuple(left[i:i+b]) for i in range(0,len(left),b))
    state = "stable" if margin > 0 else "loss" if margin < 0 else "tie"
    return dict(margin=margin, state=state, witness=tuple(witness), retained=len(keep))
