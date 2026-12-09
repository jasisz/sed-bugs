# cmp6.py OUT1 OUT2: two rx6 outputs on the same cases, line by line (all registers).
import sys
a = open(sys.argv[1]).read().split('\n'); b = open(sys.argv[2]).read().split('\n')
n = same = t1 = t2 = both = diff = 0; ex = []
for i, (x, y) in enumerate(zip(a, b)):
    if not x and not y: continue
    n += 1
    if x == 'timeout' and y == 'timeout': both += 1
    elif x == 'timeout': t1 += 1
    elif y == 'timeout': t2 += 1
    elif x == y: same += 1
    else: diff += 1; ex.append((i + 1, x, y))
print('%s vs %s: %d cases, same answer %d, different answer %d, timeout only in the first %d, only in the second %d, in both %d'
      % (sys.argv[1], sys.argv[2], n, same, diff, t1, t2, both))
for e in ex[:5]: print('   ', e)
