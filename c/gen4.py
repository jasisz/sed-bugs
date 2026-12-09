# gen4.py N SEED > cases: patterns of the shape  X* ANCHOR [Y?]  that can match the empty string where the
# search starts, with strings on which X goes on matching; same line format as gen7.py.
import random, sys
n, seed = int(sys.argv[1]), int(sys.argv[2]); r = random.Random(seed)
ANCH = {'\\B': r'(?:(?<=\w)(?=\w)|(?<!\w)(?!\w))', '\\b': r'(?:(?<=\w)(?!\w)|(?<!\w)(?=\w))',
        '\\<': r'(?<!\w)(?=\w)', '\\>': r'(?<=\w)(?!\w)', "\\'": r'\Z'}
for _ in range(n):
    ere = r.random() < 0.5; nl = r.random() < 0.4
    anch = dict(ANCH); anch['$'] = '(?m:$)' if nl else r'\Z'
    x, xpy = r.choice([('b', 'b'), (' ', ' '), ('[ab]', '[ab]'), ('[ -]', '[ -]'), ('\n', '\\n'), ('[b\n]', '[b\\n]'),
                       ('.', '[^\\n]' if nl else '(?s:.)')])
    q = r.choice(['*', '*', '{0,}', '{0,2}']) if ere else r.choice(['*', '*', '\\{0,\\}', '\\{0,2\\}'])
    qpy = q.replace('\\', '')
    a = r.choice(list(anch))
    pat, py = x + q + a, xpy + qpy + anch[a]
    if a != '$' and r.random() < 0.3:
        y = r.choice('ab ')
        pat += y + ('?' if ere else '\\?'); py += y + '?'
    if r.random() < 0.2:
        if ere: pat, py = '(%s)' % pat, '(?:%s)' % py
        else: pat = '\\(%s\\)' % pat; py = '(?:%s)' % py
    s = ''.join(r.choice('aabb  --\n') for _ in range(r.randint(1, 7)))
    start = r.randint(0, len(s))
    print('%s%s\t%s\t%s\t%d\t%s' % ('E' if ere else 'B', 'N' if nl else '', pat.encode().hex(), s.encode().hex(), start, py))
