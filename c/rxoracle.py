# rxoracle.py IN OUT: does a match exist?  Python's re as the oracle (existence does not depend on which match is preferred).
import re, sys
def conv(p):
    return (p.replace('\\<', r'(?<!\w)(?=\w)').replace('\\>', r'(?<=\w)(?!\w)').replace('\\`', r'\A').replace("\\'", r'\Z').replace('$', r'\Z').replace('^', r'\A').replace('[\\Aa]', '[^a]'))
bad = {'reg': 0, 'nosub': 0}; n = 0; ex = []
for a, b in zip(open(sys.argv[1]), open(sys.argv[2])):
    _, pat, s = a.rstrip('\n').split('\t'); b = b.strip()
    if b in ('error', 'timeout') or s == '': continue   # Python's \B never matches in an empty string
    try: want = re.search(conv(pat), s) is not None
    except re.error: continue
    n += 1
    reg = not b.startswith('no'); nosub = b.endswith('nosub:0')
    if reg != want: bad['reg'] += 1; ex.append((pat, s, b, want))
    if nosub != want: bad['nosub'] += 1
print(sys.argv[2], 'cases', n, 'wrong with registers', bad['reg'], 'wrong with REG_NOSUB', bad['nosub'])
for e in ex[:int(sys.argv[3]) if len(sys.argv) > 3 else 0]: print('   ', e)
