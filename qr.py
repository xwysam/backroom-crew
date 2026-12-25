"""A QR code without any library: bytes, error level M, versions 1 to 6 (up to 106 characters). rows(text) gives lists of 0 and 1."""
EXP=[1]*512; LOG=[0]*256
for i in range(1,512): EXP[i]=(EXP[i-1]<<1)^(0x11d if EXP[i-1]&128 else 0)
for i in range(255): LOG[EXP[i]]=i
SIZE={1:(10,[16]),2:(16,[28]),3:(26,[44]),4:(18,[32]*2),5:(24,[43]*2),6:(16,[27]*4)}   # version: (check bytes per block, data bytes of each block)
def check(data,n):
    g=[1]
    for i in range(n): g=[a^b for a,b in zip(g+[0],[0]+[EXP[LOG[x]+i] if x else 0 for x in g])]
    r=list(data)+[0]*n
    for i in range(len(data)):
        if r[i]:
            k=LOG[r[i]]
            for j,x in enumerate(g): r[i+j]^=EXP[LOG[x]+k] if x else 0
    return r[-n:]
def rows(text):
    b=text.encode(); v=next(v for v,(e,d) in SIZE.items() if sum(d)>=len(b)+2); e,d=SIZE[v]; n=17+4*v
    s="0100"+f"{len(b):08b}"+"".join(f"{x:08b}" for x in b)+"0000"; s+="0"*(-len(s)%8); w=[int(s[i:i+8],2) for i in range(0,len(s),8)][:sum(d)]; w+=[(236,17)[i%2] for i in range(sum(d)-len(w))]
    bl=[]
    for k in d: bl.append(w[:k]); w=w[k:]
    ec=[check(x,e) for x in bl]; out=[x[i] for i in range(max(d)) for x in bl if i<len(x)]+[x[i] for i in range(e) for x in ec]; bits="".join(f"{x:08b}" for x in out)+"0"*7
    m=[[None]*n for _ in range(n)]
    def box(r,c,f,z):
        for y in range(-z,z+1):
            for x in range(-z,z+1):
                if 0<=r+y<n and 0<=c+x<n: m[r+y][c+x]=int(f(max(abs(y),abs(x))))
    for r,c in((3,3),(3,n-4),(n-4,3)): box(r,c,lambda q:q not in(2,4),4)
    if v>1: box(n-7,n-7,lambda q:q!=1,2)
    for i in range(8,n-8): m[6][i]=m[i][6]=1-i%2
    m[n-8][8]=1; spots=[[(8,i) for i in(0,1,2,3,4,5,7,8)]+[(i,8) for i in(7,5,4,3,2,1,0)],[(n-1-i,8) for i in range(7)]+[(8,n-8+i) for i in range(8)]]
    for q in spots:
        for r,c in q: m[r][c]=m[r][c] or 0
    fixed=[[x is not None for x in r] for r in m]; it=iter(bits); c=n-1; up=True
    while c>0:
        if c==6: c-=1
        for r in(range(n-1,-1,-1) if up else range(n)):
            for x in(c,c-1):
                if not fixed[r][x]: m[r][x]=int(next(it,"0"))
        up=not up; c-=2
    masks=[lambda r,c:(r+c)%2,lambda r,c:r%2,lambda r,c:c%3,lambda r,c:(r+c)%3,lambda r,c:(r//2+c//3)%2,lambda r,c:r*c%2+r*c%3,lambda r,c:(r*c%2+r*c%3)%2,lambda r,c:((r+c)%2+r*c%3)%2]
    def make(k):
        q=[[x if fixed[r][c] else x^(masks[k](r,c)==0) for c,x in enumerate(row)] for r,row in enumerate(m)]; f=x=k<<10   # level M is 00
        for i in range(14,9,-1):
            if x>>i&1: x^=0x537<<(i-10)
        f=(f|x)^0x5412
        for z in spots:
            for i,(r,c) in enumerate(z): q[r][c]=f>>(14-i)&1
        return q
    def bad(q):
        t=0
        for l in q+[list(x) for x in zip(*q)]:
            s="".join(map(str,l)); t+=sum(len(x)-2 for y in("0","1") for x in s.replace("1" if y=="0" else "0"," ").split() if len(x)>4)+40*(s.count("10111010000")+s.count("00001011101"))
        t+=3*sum(q[r][c]==q[r][c+1]==q[r+1][c]==q[r+1][c+1] for r in range(n-1) for c in range(n-1)); return t+10*int(abs(sum(map(sum,q))*100/n/n-50)//5)
    return min((make(k) for k in range(8)),key=bad)
def svg(text):
    q=rows(text); n=len(q)+8; return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n} {n}" shape-rendering="crispEdges"><path fill="#fff" d="M0 0h{n}v{n}H0z"/><path d="'+"".join(f"M{c+4} {r+4}h1v1h-1z" for r,l in enumerate(q) for c,x in enumerate(l) if x)+'"/></svg>'
