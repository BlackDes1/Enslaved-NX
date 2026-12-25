# ue3_records.py OUT.json : the fewest files that hold every shader of out/renut_shader_dump, from ue3/rec's listings
import os,re,sys,json,hashlib,collections
r=os.path.expanduser('~/ue3/'); D='out/renut_shader_dump/'
def load(f):
    by=collections.defaultdict(dict); cur=None
    for l in open(r+f):
        if l[0]=='F': cur=l[2:].rsplit(' ',1)[0]
        elif l[0]=='H':
            _,n,at,ln,src=l.split(' ',4) if l.count(' ')>=4 else l.split(' ')
            by[cur].setdefault(n,(int(at),int(ln),src.strip()[2:]))
    return by
def cover(by,want):
    want=set(want); out=[]
    left={f:set(h)&want for f,h in by.items()}
    while want:
        f=max(left,key=lambda k:(len(left[k]),k)); g=left.pop(f)
        if not g: raise SystemExit(f'{len(want)} not found: {sorted(want)[:3]}')
        out.append((f,g)); want-=g
        for k in left: left[k]-=g
    return out
def recs(by,cov,**extra):
    out=[]
    for f,g in cov:
        groups=collections.defaultdict(list)
        for n in g: at,ln,src=by[f][n]; groups[src].append((at,ln,n))
        for src,cs in groups.items():
            b=[tuple(map(int,x.split(','))) for x in src.strip(';').split(';')]
            o=b[0][0]; e=max(x[0]+x[1] for x in b)
            out.append(dict(file=f,offset=o,stored=e-o,size=sum(x[2] for x in b),codec='ue3',blocks=[[x[0]-o,x[1],x[2],x[3]] for x in b],
                containers=[dict(at=a,length=l,sha256=hashlib.sha256(open(D+n+'.bin','rb').read()).hexdigest()) for a,l,n in sorted(cs)],**extra))
    return sorted(out,key=lambda x:(x['file'],x['offset']))
g,d=load('game.txt'),load('dlc.txt'); disc={n for h in g.values() for n in h}; dl={n for h in d.values() for n in h}-disc
cg,cd=cover(g,disc),cover(d,dl); print(len(cg),'disc files,',len(cd),'dlc files')
R=recs(g,cg)+recs(d,cd,dlc=True); print(len(R),'records',sum(len(x['containers']) for x in R),'containers',sum(x['stored'] for x in R)>>20,'MB stored',sum(x['size'] for x in R)>>20,'MB unpacked')
json.dump(R,open(sys.argv[1],'w'),separators=(',',':')); print(os.path.getsize(sys.argv[1]))
