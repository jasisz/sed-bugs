# gen9.py N SEED ref|twin > cases: random EREs for the walk that sets the registers with a fail stack
# (set_regs when the pattern has a back-reference): repetitions over groups and alternatives that can match
# the empty string, on short strings over "abc".
#   ref:  back-references to groups that are already closed, anywhere in the pattern.
#   twin: a pattern P without back-references, sent as P()\K (K = the number of the added empty group): the
#         added pair matches the empty string wherever it stands, so the match and the registers of P's groups
#         must be those of P alone, which the walk without a fail stack sets.  Column 6 is hex(P).
# Each line: E <tab> hex(pattern) <tab> hex(string) <tab> 0 <tab> tree [<tab> hex(P)]
# Tree as in gen6.py, plus ('ref', number).
import random, sys
n, seed, mode = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; r = random.Random(seed)
def gen():
    cnt = [0]; closed = []
    def atom(d):
        k = r.random()
        if mode == 'ref' and closed and k < 0.16:
            g = r.choice(closed); return ('\\%d' % g, ('ref', g))
        if d < 3 and k < 0.50:
            cnt[0] += 1; i = cnt[0]
            g, t = alt(d + 1); closed.append(i)
            return ('(%s)' % g, ('grp', i, t))
        if k < 0.88: c = r.choice('aabbc'); return (c, ('c', c))
        if k < 0.94: return ('.', ('.',))
        return r.choice([('[ab]', ('[', 'ab', False)), ('[^a]', ('[', 'a', True))])
    def piece(d):
        a, t = atom(d)
        k = r.random()
        if k < 0.35: return (a, t)
        Q = {'*': (0, None), '+': (1, None), '?': (0, 1), '{0,}': (0, None), '{0,2}': (0, 2), '{1,}': (1, None),
             '{2}': (2, 2), '{1,2}': (1, 2)}
        q = r.choice(['*', '*', '*', '*', '+', '?', '?', '{0,}', '{0,2}', '{1,}', '{2}', '{1,2}'])
        if a[0] == '(' and r.random() < 0.12:
            q2 = r.choice(['*', '*', '+', '{0,}', '?'])
            return (a + q + q2, ('rep', ('rep', t) + Q[q], ) + Q[q2])
        return (a + q, ('rep', t) + Q[q])
    def seq(d):
        k = r.choice([0, 1, 1, 1, 2, 2, 3]) if d else r.randint(1, 4)
        if k == 0:
            if r.random() < 0.3: cnt[0] += 1; closed.append(cnt[0]); return ('()', ('grp', cnt[0], ('cat', [])))
            return ('', ('cat', []))
        ps = [piece(d) for _ in range(k)]
        return (''.join(p[0] for p in ps), ('cat', [p[1] for p in ps]))
    def alt(d):
        k = r.choice([1, 2, 2, 2, 3]) if d else r.choice([1, 1, 1, 1, 2])
        bs = [seq(d) for _ in range(k)]
        return ('|'.join(b[0] for b in bs), ('alt', [b[1] for b in bs]))
    p, t = alt(0)
    return p, t, cnt[0]
i = 0
while i < n:
    pat, t, c = gen()
    if len(pat) > 40 or c > 4: continue
    s = ''.join(r.choice('aabbc') for _ in range(r.randint(0, 6)))
    if mode == 'ref':
        if '\\' not in pat: continue
        print('E\t%s\t%s\t0\t%r' % (pat.encode().hex(), s.encode().hex(), t))
    else:
        if '|' in pat.replace('(', '|', 0) and False: pass
        top_alt = t[0] == 'alt' and len(t[1]) > 1
        p2 = ('(%s)' % pat if False else pat)
        if top_alt: continue           # P()\K would bind to the last alternative only
        twin = pat + '()\\%d' % (c + 1)
        print('E\t%s\t%s\t0\t%r\t%s' % (twin.encode().hex(), s.encode().hex(), t, pat.encode().hex()))
    i += 1
