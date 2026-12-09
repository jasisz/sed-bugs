# lost.py CASES STOCK HERE: cases where a register that held text in STOCK is unset in HERE.
import sys
c=open(sys.argv[1],encoding='utf-8').read().split('\n'); a=open(sys.argv[2]).read().split('\n'); b=open(sys.argv[3]).read().split('\n')
n=0
for i,(x,y) in enumerate(zip(a,b)):
    if x==y or '/' not in x or '/' not in y: continue
    rx=x.split(' ')[0].split('/'); ry=y.split(' ')[0].split('/')
    if rx[0]!=ry[0]: continue
    for p,q in zip(rx[1:],ry[1:]):
        if q=='-1,-1' and p not in('-1,-1','-2,-2') and p.split(',')[0]!=p.split(',')[1]:
            n+=1
            if n<=20: print(i,repr(c[i]),x,'|',y)
            break
print('text register lost:',n)
