# gen10.py N SEED > cases: random EREs for update_regs: a repeated group that holds groups which can match the
# empty string or not take part ("(b(a*)*)*", "(b(a*)?)*", "((a)|b)*", "(x(a?)(b?))*"), on short strings over "abc".
# No back-references.  Each line: E <tab> hex(pattern) <tab> hex(string) <tab> 0 <tab> tree (as in gen6.py).
import random, sys
n, seed = int(sys.argv[1]), int(sys.argv[2]); r = random.Random(seed)
Q = {'*': (0, None), '+': (1, None), '?': (0, 1), '{0,}': (0, None), '{0,2}': (0, 2), '{1,}': (1, None), '{2}': (2, 2),
     '{1,2}': (1, 2), '{2,}': (2, None)}
def gen():
    cnt = [0]
    def lit():
        k = r.random()
        if k < 0.8: c = r.choice('aabbc'); return (c, ('c', c))
        if k < 0.9: return ('.', ('.',))
        return r.choice([('[ab]', ('[', 'ab', False)), ('[^a]', ('[', 'a', True))])
    def quant(a, t, qs):
        q = r.choice(qs); return (a + q, ('rep', t) + Q[q])
    def group(d):
        cnt[0] += 1; i = cnt[0]
        g, t = alt(d + 1)
        return ('(%s)' % g, ('grp', i, t))
    def piece(d):
        k = r.random()
        if d < 3 and k < 0.45:
            a, t = group(d)
            if r.random() < 0.75: return quant(a, t, ['*', '*', '*', '?', '?', '+', '{0,}', '{0,2}', '{1,}', '{1,2}', '{2}', '{2,}'])
            return (a, t)
        a, t = lit()
        if r.random() < 0.45: return quant(a, t, ['*', '*', '?', '?', '+', '{0,2}', '{1,2}'])
        return (a, t)
    def seq(d):
        k = r.choice([0, 1, 1, 2, 2, 2, 3]) if d else r.randint(1, 3)
        ps = [piece(d) for _ in range(k)]
        return (''.join(p[0] for p in ps), ('cat', [p[1] for p in ps]))
    def alt(d):
        k = r.choice([1, 1, 1, 2, 2, 3]) if d else r.choice([1, 1, 1, 1, 2])
        bs = [seq(d) for _ in range(k)]
        return ('|'.join(b[0] for b in bs), ('alt', [b[1] for b in bs]))
    # the outer shape: a prefix, a repeated group, a suffix
    pre = seq(1) if r.random() < 0.3 else ('', ('cat', []))
    a, t = group(0)
    a, t = quant(a, t, ['*', '*', '*', '+', '+', '{0,}', '{1,}', '{2}', '{2,}', '{0,2}', '{1,2}'])
    suf = seq(1) if r.random() < 0.3 else ('', ('cat', []))
    return (pre[0] + a + suf[0], ('cat', [pre[1], t, suf[1]]), cnt[0])
i = 0
while i < n:
    pat, t, c = gen()
    if len(pat) > 44 or c > 5 or c < 2: continue
    s = ''.join(r.choice('aabbc') for _ in range(r.randint(0, 6)))
    print('E\t%s\t%s\t0\t%r' % (pat.encode().hex(), s.encode().hex(), t))
    i += 1
