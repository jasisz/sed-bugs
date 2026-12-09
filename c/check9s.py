# check9s.py CASES OUT STOCKOUT [SHOW]: check9.py, and a group may also be unset when it took no part in the last
# round of the group around it (what POSIX asks for; registers[-n] marks that group n did take part).
# check9.py CASES OUT STOCKOUT [SHOW]: check rx6's answers on gen9.py "ref" cases (back-references).
# Every way to match the pattern tree at the reported start is tried here (back-reference = the text its
# group has at that moment, no match when the group is unset; a repetition does not go on after a round
# that took no input).  An answer is "explained" when some way ends where the answer ends and
# leaves every group with the reported registers, or, for a group in a repetition, with those of an earlier
# round (gnulib keeps a group's earlier text in some cases: glibc BZ 52; this check does not judge that).
# Counted: answers not explained, here and in STOCKOUT (the unpatched library); a match where no way exists;
# no match where a way exists; a match that is not the leftmost or not the longest of the ways.
import sys, ast
sys.setrecursionlimit(10000)
cases = open(sys.argv[1], encoding='utf-8').read().split('\n')
outs = [open(a).read().split('\n') for a in sys.argv[2:4]]
show = int(sys.argv[4]) if len(sys.argv) > 4 else 6
class Budget(Exception): pass
def ways(t, s, start, limit=200000):
    """all (end, registers-history) of matching tree t at start; registers: dict group -> list of (so,eo) it had"""
    steps = [0]
    def m(t, i, regs, k):
        steps[0] += 1
        if steps[0] > limit: raise Budget()
        kind = t[0]
        if kind == 'c':
            if i < len(s) and s[i] == t[1]: k(i + 1, regs)
        elif kind == '.':
            if i < len(s): k(i + 1, regs)
        elif kind == '[':
            if i < len(s) and ((s[i] in t[1]) != t[2]): k(i + 1, regs)
        elif kind == 'ref':
            g = regs.get(t[1])
            if g:
                so, eo = g[-1]; txt = s[so:eo]
                if s.startswith(txt, i): k(i + len(txt), regs)
        elif kind == 'grp':
            def close(j, rg, n=t[1], i=i):
                r2 = dict(rg); r2[n] = rg.get(n, ()) + ((i, j),); r2[-n] = True; k(j, r2)
            inn = inner(t)
            if any(-g in regs for g in inn):
                regs = {a: b for a, b in regs.items() if -a not in inn}
            m(t[2], i, regs, close)
        elif kind == 'alt':
            for x in t[1]: m(x, i, regs, k)
        elif kind == 'cat':
            def go(n, j, rg):
                if n == len(t[1]): k(j, rg)
                else: m(t[1][n], j, rg, lambda j2, r2: go(n + 1, j2, r2))
            go(0, i, regs)
        else:
            _, x, lo, hi = t
            def rnd(n, j, rg):
                if n >= lo: k(j, rg)
                if hi is not None and n >= hi: return
                def after(j2, r2):
                    if j2 == j:
                        if n + 1 >= lo: k(j2, r2)      # an empty round: leave after it
                        else: rnd(n + 1, j2, r2)       # rounds still owed
                    else: rnd(n + 1, j2, r2)
                m(x, j, rg, after)
            rnd(0, i, regs)
    res = []
    m(t, start, {}, lambda j, rg: res.append((j, rg)))
    return res
_inner = {}
def inner(t):
    # the groups inside group t
    r = _inner.get(t)
    if r is None:
        r = set()
        def w(x):
            if isinstance(x, tuple):
                if x and x[0] == 'grp': r.add(x[1])
                for y in x: w(y)
        w(t[2]); _inner[t] = r
    return r
def tup(t): return tuple(tup(x) for x in t) if isinstance(t, (list, tuple)) else t
def explained(regs, ws):
    so, eo = regs[0]
    for j, rg in ws:
        if j != eo: continue
        ok = True
        for g, (a, b) in enumerate(regs[1:], 1):
            if (a, b) == (-2, -2): continue
            h = rg.get(g, ())
            if (a, b) == (-1, -1):
                if h and -g in rg: ok = False; break
            elif (a, b) not in h: ok = False; break
        if ok: return True
    return False
names = ['here', 'stock']
st = {n: dict(answered=0, timeout=0, unexplained=0, match_without_way=0, miss=0, not_leftmost_longest=0, nosub_differs=0) for n in names}
cnt = dict(cases=0, skipped=0, same=0, differ=0, fixed=0, broke=0, both_explained=0, neither=0,
           stock_timeout_now_answer=0, timeout_only_here=0)
ex = {}
def note(k, *a): ex.setdefault(k, []).append(a)
for i, line in enumerate(cases):
    if not line: continue
    f = line.split('\t'); pat = bytes.fromhex(f[1]).decode(); s = bytes.fromhex(f[2]).decode(); t = tup(ast.literal_eval(f[4]))
    cnt['cases'] += 1
    try:
        allw = {so: ways(t, s, so) for so in range(len(s) + 1)}
    except (Budget, RecursionError):
        cnt['skipped'] += 1; continue
    want = None
    for so in range(len(s) + 1):
        if allw[so]: want = (so, max(j for j, _ in allw[so])); break
    verdict = []
    for n, out in zip(names, outs):
        o = out[i].strip(); d = st[n]
        if o in ('timeout', 'error'): d['timeout'] += 1; verdict.append(o); continue
        d['answered'] += 1
        a, b = o.split(' ')
        if (a != 'no') != (b == '+'): d['nosub_differs'] += 1; note(n + ' nosub differs', pat, s, o)
        if a == 'no':
            if want is not None: d['miss'] += 1; note(n + ' miss', pat, s, o, want); verdict.append(False)
            else: verdict.append(True)
            continue
        regs = [tuple(int(x) for x in g.split(',')) for g in a.split('/')]
        if not any(j == regs[0][1] for j, _ in allw[regs[0][0]]):
            d['match_without_way'] += 1; note(n + ' match without way', pat, s, o, want); verdict.append(False); continue
        if regs[0] != want: d['not_leftmost_longest'] += 1; note(n + ' not leftmost-longest', pat, s, o, want)
        e = explained(regs, allw[regs[0][0]])
        if not e: d['unexplained'] += 1; note(n + ' unexplained', pat, s, o)
        verdict.append(e and regs[0] == want)
    h, k = verdict; oh, ok = outs[0][i].strip(), outs[1][i].strip()
    if k == 'timeout' and h != 'timeout': cnt['stock_timeout_now_answer'] += 1
    elif h == 'timeout' and k != 'timeout': cnt['timeout_only_here'] += 1; note('timeout only here', pat, s, ok)
    elif oh == ok: cnt['same'] += 1
    else:
        cnt['differ'] += 1
        key = 'fixed' if h and not k else 'broke' if k and not h else 'both_explained' if h else 'neither'
        cnt[key] += 1
        if key != 'fixed': note('differ: ' + key, pat, s, 'stock ' + ok, 'here ' + oh, want)
print(sys.argv[1] + ': ' + ', '.join('%s %d' % kv for kv in cnt.items()))
for n in names: print('  %-5s ' % n + ', '.join('%s %d' % kv for kv in st[n].items()))
for k in sorted(ex):
    print('  -- %s: %d' % (k, len(ex[k])))
    for e in ex[k][:show]: print('     ', e)
