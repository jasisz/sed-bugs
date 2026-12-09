# check6.py CASES OUT [STOCKOUT [SHOW]]: check rx6's answers on gen6.py cases.
#  - the whole match is the leftmost one and the longest there (the tree is matched here, by sets of positions);
#  - REG_NOSUB agrees that there is a match;
#  - each group's registers lie inside the match and the group's text matches the group's own pattern
#    (the stock library fails this now and then; those where it did not answer are counted apart);
#  - with STOCKOUT (the unpatched library on the same cases): every line the stock library answered is the same.
import sys, ast, functools
cases = open(sys.argv[1], encoding='utf-8').read().split('\n')
out = open(sys.argv[2]).read().split('\n')
stock = open(sys.argv[3]).read().split('\n') if len(sys.argv) > 3 else None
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
def tup(t):   # lists to tuples, so that trees can be cache keys
    return tuple(tup(x) for x in t) if isinstance(t, (list, tuple)) else t
def groups(t, acc):
    if isinstance(t, tuple):
        if t and t[0] == 'grp': acc[t[1]] = t[2]
        for x in t: groups(x, acc)
    return acc
st = dict(cases=0, answered=0, timeout=0, error=0, wrong=0, wrong_nosub=0, groups_checked=0, bad_group=0,
          bad_group_where_stock_hung=0,
          stock_answered=0, stock_timeout=0, answered_where_stock_hung=0, timeout_only_here=0, differs_from_stock=0)
ex = []
for i, line in enumerate(cases):
    if not line: continue
    flags, pat, s, start, tree = line.split('\t')
    s = bytes.fromhex(s).decode(); pat = bytes.fromhex(pat).decode(); t = tup(ast.literal_eval(tree))
    st['cases'] += 1
    o = out[i].strip()
    if stock is not None:
        so_ = stock[i].strip()
        if so_ == 'timeout':
            st['stock_timeout'] += 1
            if o != 'timeout': st['answered_where_stock_hung'] += 1
        else:
            st['stock_answered'] += 1
            if o == 'timeout': st['timeout_only_here'] += 1
            elif o != so_: st['differs_from_stock'] += 1; ex.append(('differs from stock', pat, s, so_, o))
    if o in ('timeout', 'error'):
        st[o] += 1; ex.append((o, pat, s)); continue
    st['answered'] += 1
    ends = matcher(s); want = None
    for so in range(len(s) + 1):
        e = ends(t, so)
        if e: want = (so, max(e)); break
    a, b = o.split(' ')
    regs = None if a == 'no' else [tuple(int(x) for x in g.split(',')) for g in a.split('/')]
    got = regs[0] if regs else None
    if got != want: st['wrong'] += 1; ex.append(('wrong', pat, s, o, want))
    if (b == '+') != (want is not None): st['wrong_nosub'] += 1; ex.append(('wrong nosub', pat, s, o, want))
    if regs:
        gs = groups(t, {})
        for k, (gso, geo) in enumerate(regs[1:], 1):
            if (gso, geo) in ((-1, -1), (-2, -2)): continue
            st['groups_checked'] += 1
            if not (got[0] <= gso <= geo <= got[1] and k in gs and geo in ends(gs[k], gso)):
                st['bad_group'] += 1
                if stock is not None and stock[i].strip() == 'timeout':
                    st['bad_group_where_stock_hung'] += 1; ex.append(('bad group %d' % k, pat, s, o))
print(sys.argv[2] + ': ' + ', '.join('%s %d' % kv for kv in st.items()))
for e in ex[:int(sys.argv[4]) if len(sys.argv) > 4 else 8]: print('   ', e)
