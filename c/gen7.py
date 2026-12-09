# gen7.py N SEED > cases: random EREs and BREs with anchors next to newlines, word anchors, groups and repetitions.
# Each line: FLAGS <tab> hex(pattern) <tab> hex(string) <tab> start <tab> python-pattern (the reference, for oracle7.py).
# The pattern is rendered twice from one tree: as a POSIX/GNU regex and as a Python regex with the meaning
# that regex should have (leftmost-longest is done by oracle7.py, not by Python).
import random, sys
n, seed = int(sys.argv[1]), int(sys.argv[2]); r = random.Random(seed)
W = r'\w'
PY_ANCH = {
    '\\`': r'\A', "\\'": r'\Z',
    '\\<': r'(?<!\w)(?=\w)', '\\>': r'(?<=\w)(?!\w)',
    '\\b': r'(?:(?<=\w)(?!\w)|(?<!\w)(?=\w))', '\\B': r'(?:(?<=\w)(?=\w)|(?<!\w)(?!\w))',
}
def gen(ere, nl, utf):
    lits = 'aabbc  \n\n' + ('é' if utf else '')
    def atom(d, first, last):
        k = r.random()
        if k < 0.34:
            c = r.choice(lits); return (c, '\\n' if c == '\n' else c)
        if k < 0.42: return ('.', '[^\\n]' if nl else '(?s:.)')
        if k < 0.52:
            b, py = r.choice([('[ab]', '[ab]'), ('[^a]', '[^a]'), ('[b\n]', '[b\\n]'), ('[^b ]', '[^b ]')])
            if nl and b[1] == '^': py = py[:-1] + '\\n]'
            return (b, py)
        if k < 0.64:
            a = r.choice(list(PY_ANCH)); return (a, PY_ANCH[a])
        if k < 0.80:
            # ^ and $: anywhere in an ERE; in a BRE only where they are anchors
            if r.random() < 0.5:
                if ere or first: return ('^', '(?m:^)' if nl else r'\A')
            else:
                if ere or last: return ('$', '(?m:$)' if nl else r'\Z')
            return ('a', 'a')
        if d > 2: return ('b', 'b')
        g, py = alt(d + 1)
        return (('(%s)' if ere else '\\(%s\\)') % g, '(?:%s)' % py)
    def piece(d, first, last):
        a, py = atom(d, first, last)
        if a[0] in '^$' or a in PY_ANCH or r.random() < 0.5: return (a, py, a[0] in '^$' or a in PY_ANCH)
        q = r.choice(['*', '+', '?', '{2}', '{1,2}', '{0,2}', '{2,}', '{1,}'])
        if ere: return (a + q, py + q, False)
        bq = {'*': '*', '+': '\\+', '?': '\\?'}.get(q) or '\\' + q[:-1] + '\\}'
        return (a + bq, py + q, False)
    def seq(d):
        k = r.randint(1, 4); out = []; prev_anchor = True
        for i in range(k):
            # in a BRE a '*' or an interval right after ^, \( or \| is literal: piece() never puts a
            # repetition on an anchor, and "first" holds only while nothing but anchors came before
            p = piece(d, first=(i == 0), last=(i == k - 1))
            out.append(p)
        return (''.join(p[0] for p in out), ''.join(p[1] for p in out))
    def alt(d):
        if r.random() < 0.75: return seq(d)
        a, b = seq(d), seq(d)
        return (a[0] + ('|' if ere else '\\|') + b[0], a[1] + '|' + b[1])
    return alt(0)
for _ in range(n):
    ere = r.random() < 0.65; nl = r.random() < 0.35; utf = r.random() < 0.25
    pat, py = gen(ere, nl, utf)
    chars = 'aabbc  \n\n\n' + ('é' if utf else '')
    s = ''.join(r.choice(chars) for _ in range(r.randint(0, 7)))
    start = 0
    if r.random() < 0.3 and s: start = len(s[:r.randint(0, len(s))].encode())
    print('%s%s%s\t%s\t%s\t%d\t%s' % ('E' if ere else 'B', 'N' if nl else '', 'U' if utf else '',
                                    pat.encode().hex(), s.encode().hex(), start, py))
