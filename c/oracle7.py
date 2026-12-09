# oracle7.py CASES OUT [OUT2] [-v N]: check rx7's answers against the reference.
# Reference: the leftmost position where the Python pattern matches, and from there the longest match
# (each end is tried on its own with a lookahead that fixes it, so Python's own preference does not matter).
# With two OUT files, also counts the cases where they differ and which side the reference takes.
import re, sys, functools
args = sys.argv[1:]; show = 0
if '-v' in args: i = args.index('-v'); show = int(args[i + 1]); del args[i:i + 2]
cases = open(args[0], encoding='utf-8').read().split('\n')
outs = [open(a).read().split('\n') for a in args[1:]]
@functools.lru_cache(maxsize=None)
def comp(py, k): return re.compile('(?:%s)(?=(?s:.){%d}\\Z)' % (py, k))
def ref(py, s, start):
    for so in range(start, len(s) + 1):
        for eo in range(len(s), so - 1, -1):
            if comp(py, len(s) - eo).match(s, so): return (so, eo)
    return None
stats = [dict(n=0, wrong=0, wrong_nosub=0, timeout=0, error=0, ex=[]) for _ in outs]
differ = dict(n=0, first_right=0, second_right=0, neither=0, ex=[])
for i, line in enumerate(cases):
    if not line: continue
    flags, pat, s, start, py = line.split('\t')
    s = bytes.fromhex(s).decode(); pat = bytes.fromhex(pat).decode(); start = len(s.encode()[:int(start)].decode())
    try: want = ref(py, s, start)
    except re.error as e: print('python rejects', py, e); continue
    if want is not None:   # to byte offsets
        want = (len(s[:want[0]].encode()), len(s[:want[1]].encode()))
    res = []
    for st, out in zip(stats, outs):
        o = out[i].strip()
        if o in ('timeout', 'error', 'nolocale'):
            st['timeout' if o == 'timeout' else 'error'] += 1; res.append(o); continue
        st['n'] += 1
        a, b = o.split(' ')
        got = None if a == 'no' else tuple(int(x) for x in a.split(','))
        ok = got == want; ok2 = (b == '+') == (want is not None)
        if not ok:
            st['wrong'] += 1; st['ex'].append((flags, pat, s, int(line.split('\t')[3]), o, want))
        if not ok2: st['wrong_nosub'] += 1
        res.append((got, b, ok and ok2))
    if len(res) == 2 and res[0] != res[1] and not isinstance(res[0], str) and not isinstance(res[1], str):
        differ['n'] += 1
        k = 'first_right' if res[0][2] else 'second_right' if res[1][2] else 'neither'
        differ[k] += 1
        if k != 'second_right': differ['ex'].append((flags, pat, s, line.split('\t')[3], outs[0][i], outs[1][i], want))
for a, st in zip(args[1:], stats):
    print('%s: answered %d, wrong with registers %d, wrong with REG_NOSUB %d, timeout %d, regcomp error %d'
          % (a, st['n'], st['wrong'], st['wrong_nosub'], st['timeout'], st['error']))
    for e in st['ex'][:show]: print('   ', e)
if len(outs) == 2:
    print('the two differ on %d: reference agrees with the first on %d, with the second on %d, with neither on %d'
          % (differ['n'], differ['first_right'], differ['second_right'], differ['neither']))
    for e in differ['ex'][:show]: print('    !', e)
