# gen6.py N SEED > cases: random EREs made of nested repetitions over alternatives that can match the empty
# string (the shape of the set_regs loop), on short strings over "abc".
# Each line: E <tab> hex(pattern) <tab> hex(string) <tab> 0 <tab> the pattern as a tree (a Python literal, for
# check6.py, which matches it itself: Python's re takes exponential time on some of these).
# Tree: ('c', char) | ('.',) | ('[', chars, negated) | ('cat', [..]) | ('alt', [..]) | ('rep', t, lo, hi or None)
#       | ('grp', number, t); number is 0 for a group that is not checked.
import random, sys
n, seed = int(sys.argv[1]), int(sys.argv[2]); r = random.Random(seed)
def gen():
    cnt = [0]
    def atom(d):
        k = r.random()
        if d < 4 and k < 0.45:
            cnt[0] += 1; i = cnt[0]
            g, t = alt(d + 1)
            return ('(%s)' % g, ('grp', i, t))
        if k < 0.85: c = r.choice('aabbc'); return (c, ('c', c))
        if k < 0.92: return ('.', ('.',))
        return r.choice([('[ab]', ('[', 'ab', False)), ('[^a]', ('[', 'a', True))])
    def piece(d):
        a, t = atom(d)
        k = r.random()
        if k < 0.30: return (a, t)
        Q = {'*': (0, None), '+': (1, None), '?': (0, 1), '{0,}': (0, None), '{0,2}': (0, 2), '{1,}': (1, None),
             '{2}': (2, 2), '{1,2}': (1, 2)}
        q = r.choice(['*', '*', '*', '*', '+', '?', '{0,}', '{0,2}', '{1,}', '{2}', '{1,2}'])
        if a[0] == '(' and r.random() < 0.25:      # a repetition right on a repetition: "(x)**"
            q2 = r.choice(['*', '*', '+', '{0,}', '?'])
            return (a + q + q2, ('rep', ('rep', t) + Q[q], ) + Q[q2])
        return (a + q, ('rep', t) + Q[q])
    def seq(d):
        k = r.choice([0, 1, 1, 1, 2, 2, 3]) if d else r.randint(1, 3)
        if k == 0:
            if r.random() < 0.5: cnt[0] += 1; return ('()', ('grp', cnt[0], ('cat', [])))
            return ('', ('cat', []))
        ps = [piece(d) for _ in range(k)]
        return (''.join(p[0] for p in ps), ('cat', [p[1] for p in ps]))
    def alt(d):
        k = r.choice([1, 2, 2, 2, 3]) if d else r.choice([1, 1, 1, 2])
        bs = [seq(d) for _ in range(k)]
        return ('|'.join(b[0] for b in bs), ('alt', [b[1] for b in bs]))
    return alt(0)
i = 0
while i < n:
    pat, t = gen()
    if len(pat) > 60: continue          # long ones mostly measure regcomp
    s = ''.join(r.choice('aabbc') for _ in range(r.randint(0, 5)))
    print('E\t%s\t%s\t0\t%r' % (pat.encode().hex(), s.encode().hex(), t))
    i += 1
