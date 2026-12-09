# rxgen.py N SEED: random EREs with anchors, groups and repetitions, and short strings.
import random, sys
n, seed = int(sys.argv[1]), int(sys.argv[2]); r = random.Random(seed)
ANCH = ['^', '$', '\\<', '\\>', '\\b', '\\B', '\\`', "\\'"]
def atom(d):
    k = r.random()
    if k < 0.30: return r.choice('abc')
    if k < 0.36: return '.'
    if k < 0.44: return r.choice(['[ab]', '[^a]', '[b ]'])
    if k < 0.62: return r.choice(ANCH)
    if d > 2: return r.choice('ab')
    return '(' + alt(d + 1) + ')'
def piece(d):
    a = atom(d)
    k = r.random()
    if a in ANCH or k < 0.5: return a
    return a + r.choice(['*', '+', '?', '{2}', '{1,2}', '{0,2}', '{2,}', '{1,}'])
def seq(d): return ''.join(piece(d) for _ in range(r.randint(1, 3)))
def alt(d): return '|'.join(seq(d) for _ in range(1 if r.random() < 0.75 else 2))
for _ in range(n):
    s = ''.join(r.choice('aabbc  ') for _ in range(r.randint(0, 6)))
    print('E\t%s\t%s' % (alt(0), s))
