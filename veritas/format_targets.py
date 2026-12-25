"""Exploratory check of prescribed next IDs and agreement on a wrong answer."""
from collections import Counter

from .budget import check


def compare(pair, offsets):
    by_form = {}
    for form, leading in [('bare', 0), ('space', 1)]:
        arm = pair[form]
        index = -leading
        here = {}
        for i, part in enumerate(arm['parts']):
            if index in offsets:
                here[index] = (arm['ids'][i], arm['full']['choices'][i], arm['split']['choices'][i])
            index += len(part)
        check(sorted(here) == offsets, 'missing target boundary')
        by_form[form] = here
    return by_form


def classify(triple):
    target, left, right = triple
    if left == right:
        return 'correct' if left == target else 'same_wrong'
    return 'one_correct' if target in (left, right) else 'different_wrong'


def report(records, aligned, name):
    check(len(records) == len(aligned), 'unmatched records')
    groups = Counter()
    cells = {f: Counter() for f in ('bare', 'space')}
    same = 0
    for item, row in zip(records, aligned):
        digit = item['bare']['parts'][0][0].isdigit()
        groups[('digit' if digit else 'letter') + (
            '_isolated' if row[name]['isolated_space'] else '_retokenized')] += 1
        views = compare(item, row['offsets'])
        for pos in row['offsets']:
            same += int(views['bare'][pos][0] == views['space'][pos][0])
            for form in views:
                kind = classify(views[form][pos])
                cells[form][kind] += 1
                check((pos in row[name][form]) == (kind in ('one_correct', 'different_wrong')),
                      'choice classification drift')
    return dict(prefix_groups=dict(groups), equal_prescribed_ids=same,
                pooled={k: dict(v) for k, v in cells.items()})
