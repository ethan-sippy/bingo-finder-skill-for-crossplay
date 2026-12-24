"""Check the engine against a naive, separately written move finder.

    python3 tests/brute_force.py [seed]

Plays eight games against itself, then on five positions tries every word in every spot, rescores
from scratch, and compares every move and score.
"""
import os,sys,random,time
from collections import Counter
from itertools import combinations
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path[:0]=[os.path.join(HERE,'..','sweep','scripts'),os.path.join(HERE,'..','tools')]
import sweep as B, build_data
root=B.load_dawg()
W=set(build_data.word_list())
got=set()
def walk(n,w):
    for ch,(c,e) in n.items():
        if e: got.add(w+ch)
        walk(c,w+ch)
walk(root,'')
if os.path.exists(os.path.join(B.DATA,'my-words.dawg.gz')): W=got  # the user's own list
assert got==W; print('dictionary round-trip identical:',len(W),flush=True)
bits=[(w,sum(1<<(ord(c)-65) for c in set(w)),Counter(w)) for w in W]
def run(bd,r,c,dr,dc):
    while 0<=r-dr and 0<=c-dc and bd[r-dr][c-dc]!='.': r-=dr;c-=dc
    out=[]
    while r<15 and c<15 and bd[r][c]!='.': out.append((r,c));r+=dr;c+=dc
    return out
def naive_score(bd,new):
    """bd already holds the new tiles; returns None if any word formed is invalid."""
    runs=set()
    for r,c in new:
        for d in ((0,1),(1,0)):
            q=tuple(run(bd,r,c,*d))
            if len(q)>1: runs.add(q)
    tot=0
    for q in runs:
        if ''.join(bd[r][c] for r,c in q).upper() not in W: return None
        s=0;m=1
        for r,c in q:
            v=0 if bd[r][c].islower() else B.VALUES[bd[r][c]]
            p=B.PREM[r][c] if (r,c) in new else '.'
            if p=='2L':v*=2
            if p=='3L':v*=3
            if p=='2W':m*=2
            if p=='3W':m*=3
            s+=v
        tot+=s*m
    return tot+(40 if len(new)==7 else 0)
def brute(bd,rack):
    rc=Counter(rack);nb=rc['?'];res={};empty=all(x=='.' for r in bd for x in r)
    for dr,dc in ((0,1),(1,0)):
        for line in range(15):
            sq=[(line,i) if dc else (i,line) for i in range(15)]; cur=[bd[r][c].upper() for r,c in sq]
            if empty and line!=7: continue
            have=rc+Counter(x for x in cur if x!='.'); mask=sum(1<<(ord(c)-65) for c in have if c!='?')
            for w,b,cnt in bits:
                if nb==0 and b&~mask: continue
                if sum(max(0,k-have[ch]) for ch,k in cnt.items())>nb: continue
                L=len(w)
                for s in range(16-L):
                    if s and cur[s-1]!='.' or s+L<15 and cur[s+L]!='.': continue
                    if any(cur[s+i]!='.' and cur[s+i]!=w[i] for i in range(L)): continue
                    new=[(sq[s+i],w[i]) for i in range(L) if cur[s+i]=='.']
                    if not new or len(new)>len(rack): continue
                    need=Counter(ch for _,ch in new)
                    if sum(max(0,k-rc[ch]) for ch,k in need.items())>nb: continue
                    if empty: ok=(7,7) in [q for q,_ in new]
                    else: ok=len(new)<L or any(0<=r+a<15 and 0<=c+e<15 and bd[r+a][c+e]!='.' for (r,c),_ in new for a,e in((0,1),(1,0),(0,-1),(-1,0)))
                    if not ok: continue
                    key=frozenset(new); best=None
                    short=sum(max(0,k-rc[ch]) for ch,k in need.items())
                    for bl in combinations(range(len(new)),short):
                        use=Counter(ch for i,(_,ch) in enumerate(new) if i not in bl)
                        if any(use[ch]>rc[ch] for ch in use): continue
                        g=[r[:] for r in bd]
                        for i,((r,c),ch) in enumerate(new): g[r][c]=ch.lower() if i in bl else ch
                        v=naive_score(g,{q for q,_ in new})
                        if v is None: break
                        best=v if best is None else max(best,v)
                    if best is not None: res[key]=best
    return res
def play_positions(seed,games):
    rng=random.Random(seed);out=[]
    for g in range(games):
        bd=[['.']*15 for _ in range(15)];bag=list(B.COUNTS.elements());rng.shuffle(bag);racks=[[bag.pop() for _ in range(7)] for _ in range(2)];side=0;stuck=0
        while stuck<2 and racks[side]:
            rack=''.join(sorted(racks[side])); mv=B.generate(root,bd,rack)
            pr,un,_=B.check_board(root,bd,rack); assert not pr+un,pr+un
            out.append(([''.join(r) for r in bd],rack,any(len(m.placed)==7 for m in mv),len(bag)))
            if not mv: stuck+=1;side^=1;continue
            stuck=0;mv.sort(key=lambda m:-m.score);m=mv[min(len(mv)-1,int(rng.expovariate(.5)))]
            for (r,c),x in m.placed.items(): bd[r][c]=x
            racks[side]=list(m.leave)
            while bag and len(racks[side])<7: racks[side].append(bag.pop())
            side^=1
    return out
if __name__=='__main__':
    t=time.time();P=play_positions(int(sys.argv[1]) if len(sys.argv)>1 else 1,8);print(len(P),'self-play positions,',sum(p[2] for p in P),'with a sweep, %.1fs'%(time.time()-t),flush=True)
    rng=random.Random(5);sw=[p for p in P if p[2] and p[1].count('?')<2];no=[p for p in P if not p[2] and p[1].count('?')<2]
    test=P[:1]+rng.sample(sw,min(2,len(sw)))+rng.sample(no,2);n=0;b1=0;end=time.time()+500;done=0
    for bd,rack,_,_ in test:
        if time.time()>end: break
        g=[list(r) for r in bd];a={frozenset((q,c.upper()) for q,c in m.placed.items()):m.score for m in B.generate(root,g,rack)};b=brute(g,rack)
        if a!=b:
            d=[k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)];print('MISMATCH',rack,len(a),len(b));[print(sorted(k),a.get(k),b.get(k)) for k in d[:5]];print('\n'.join(bd));sys.exit(1)
        n+=len(a);done+=1;b1+='?' in rack
    print('positions agreed:',done,'of',len(test),'| moves and scores identical:',n,'| positions with a blank:',b1)
