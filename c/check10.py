# check10.py CASES OUT STOCKOUT [SHOW]: check rx6's answers (all registers) on cases with a tree (gen10.py, gen6.py).
#  match:   the whole match is the leftmost and the longest there (the tree is matched here, by sets of positions),
#           REG_NOSUB agrees, and both are what STOCKOUT (the unpatched library) says: update_regs cannot change them;
#  text:    a group that is set holds text that the group's own pattern matches ("bad text" otherwise);
#  nesting: a group that is set lies inside the group around it, if that one is set ("outside" otherwise:
#           the inner group kept text from an earlier round of the outer one, glibc BZ 52);
#  for every answer that differs from STOCKOUT: which of the two fails "text" or "nesting".
import sys, ast, functools
cases = open(sys.argv[1], encoding='utf-8').read().split('\n')
outs = [open(a).read().split('\n') for a in sys.argv[2:4]]
show = int(sys.argv[4]) if len(sys.argv) > 4 else 6
def matcher(s):
    @functools.lru_cache(maxsize=None)
    def ends(t, i):
        k = t[0]
        if k == 'c': return frozenset([i + 1]) if i < len(s) and s[i] == t[1] else frozenset()
        if k == '.': return frozenset([i + 1]) if i < len(s) else frozenset()
        if k == '[': return frozenset([i + 1]) if i < len(s) and ((s[i] in t[1]) != t[2]) else frozenset()
        if k == 'grp': return ends(t[2], i)
        if k == 'alt': return frozenset().union(*[ends(x, i) for x in t[1]])
        if k == 'cat':
            cur = frozenset([i])
            for x in t[1]: cur = frozenset().union(*[ends(x, j) for j in cur])
            return cur
        _, x, lo, hi = t
        cur = frozenset([i]); res = set(cur) if lo == 0 else set(); n = 0
        while cur and (hi is None or n < hi):
            cur = frozenset().union(*[ends(x, j) for j in cur]); n += 1
            if n >= lo:
                if hi is None and cur <= res: break
                res |= cur
        return frozenset(res)
    return ends
def tup(t): return tuple(tup(x) for x in t) if isinstance(t, (list, tuple)) else t
def groups(t, acc, parent=0):
    if isinstance(t, tuple):
        if t and t[0] == 'grp': acc[t[1]] = (t[2], parent); parent = t[1]
        for x in t: groups(x, acc, parent)
    return acc
names = ['here', 'stock']
st = {n: dict(answered=0, timeout=0, wrong_match=0, wrong_nosub=0, groups_set=0, bad_text=0, outside=0, answers_with_bad_text=0, answers_with_outside=0) for n in names}
cnt = dict(cases=0, same=0, differ=0, match_differs=0, stock_bad_here_good=0, both_good=0, both_bad=0, stock_good_here_bad=0,
           stock_timeout_only=0, here_timeout_only=0)
ex = {}
def note(k, *a): ex.setdefault(k, []).append(a)
for i, line in enumerate(cases):
    if not line: continue
    f = line.split('\t'); pat = bytes.fromhex(f[1]).decode(); s = bytes.fromhex(f[2]).decode(); t = tup(ast.literal_eval(f[4]))
    cnt['cases'] += 1
    ends = matcher(s); want = None
    for so in range(len(s) + 1):
        e = ends(t, so)
        if e: want = (so, max(e)); break
    gs = groups(t, {}); bad = []
    for n, out in zip(names, outs):
        o = out[i].strip(); d = st[n]
        if o in ('timeout', 'error'): d['timeout'] += 1; bad.append(None); continue
        d['answered'] += 1
        a, b = o.split(' ')
        regs = None if a == 'no' else [tuple(int(x) for x in g.split(',')) for g in a.split('/')]
        if (regs[0] if regs else None) != want: d['wrong_match'] += 1; note(n + ' wrong match', pat, s, o, want)
        if (b == '+') != (want is not None): d['wrong_nosub'] += 1
        nb = no = 0
        if regs:
            for k, (gso, geo) in enumerate(regs[1:], 1):
                if (gso, geo) in ((-1, -1), (-2, -2)) or k not in gs: continue
                d['groups_set'] += 1
                if not (0 <= gso <= geo <= len(s) and geo in ends(gs[k][0], gso)): nb += 1
                p = gs[k][1]
                if p and p < len(regs) and regs[p] != (-1, -1) and not (regs[p][0] <= gso <= geo <= regs[p][1]): no += 1
        d['bad_text'] += nb; d['outside'] += no; d['answers_with_bad_text'] += nb > 0; d['answers_with_outside'] += no > 0
        bad.append((nb, no))
    h, k = bad; oh, ok = outs[0][i].strip(), outs[1][i].strip()
    if h is None or k is None:
        if h is None and k is not None: cnt['here_timeout_only'] += 1; note('timeout only here', pat, s, ok)
        if k is None and h is not None: cnt['stock_timeout_only'] += 1
    elif oh == ok: cnt['same'] += 1
    else:
        cnt['differ'] += 1
        if oh.split('/')[0] != ok.split('/')[0] or oh[-1] != ok[-1]: cnt['match_differs'] += 1; note('MATCH differs', pat, s, ok, oh)
        key = ('stock_bad_here_good' if sum(k) and not sum(h) else 'both_good' if not sum(k) and not sum(h)
               else 'stock_good_here_bad' if sum(h) and not sum(k) else 'both_bad')
        cnt[key] += 1
        if key != 'stock_bad_here_good' or len(ex.get('differ: ' + key, ())) < 3:
            note('differ: ' + key, pat, s, 'stock ' + ok.split(' ')[0].replace('/-2,-2', ''), 'here ' + oh.split(' ')[0].replace('/-2,-2', ''), 'bad text/outside: stock %s here %s' % (k, h))
print(sys.argv[2] + ': ' + ', '.join('%s %d' % kv for kv in cnt.items()))
for n in names: print('  %-5s ' % n + ', '.join('%s %d' % kv for kv in st[n].items()))
for k in sorted(ex):
    print('  -- %s: %d' % (k, len(ex[k])))
    for e in ex[k][:show]: print('     ', e)
