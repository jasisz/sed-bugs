# cmp9.py CASES PLAINOUT TWINOUT [SHOW]: gen9.py "twin" cases.  PLAINOUT: rx6 on P (the walk without a fail
# stack); TWINOUT: rx6 on P()\K (the walk with one).  The match and the registers of P's groups must be equal.
import sys
cases = open(sys.argv[1]).read().split('\n'); a = open(sys.argv[2]).read().split('\n'); b = open(sys.argv[3]).read().split('\n')
show = int(sys.argv[4]) if len(sys.argv) > 4 else 6
c = dict(cases=0, same=0, differ=0, plain_timeout=0, twin_timeout=0, both_timeout=0); ex = []
for i, line in enumerate(cases):
    if not line: continue
    f = line.split('\t'); c['cases'] += 1
    x, y = a[i].strip(), b[i].strip()
    if x == 'timeout' or y == 'timeout':
        c['both_timeout' if x == y else 'plain_timeout' if x == 'timeout' else 'twin_timeout'] += 1
        if y == 'timeout' and x != y: ex.append(('twin timeout', bytes.fromhex(f[1]).decode(), bytes.fromhex(f[2]).decode(), x))
        continue
    xa, ya = x.split(' ')[0], y.split(' ')[0]
    if xa != 'no' and ya != 'no':
        xr = [g for g in xa.split('/') if g != '-2,-2']; yr = [g for g in ya.split('/') if g != '-2,-2']
        if len(yr) == len(xr) + 1: yr = yr[:-1]       # the added group (cut off when P has five groups)
        same = xr == yr[:len(xr)]
    else: same = xa == ya
    if same and x.split(' ')[1] == y.split(' ')[1]: c['same'] += 1
    else: c['differ'] += 1; ex.append((bytes.fromhex(f[5]).decode(), bytes.fromhex(f[2]).decode(), 'plain ' + x, 'twin ' + y))
print(sys.argv[3] + ': ' + ', '.join('%s %d' % kv for kv in c.items()))
for e in ex[:show]: print('   ', e)
