import json,re,base64,collections
import numpy as np
from scipy.interpolate import RBFInterpolator
A='/tmp/an/'
def raw(s):
    b=open(A+f'raw_{s}.bin','rb').read()
    return [(x['n'],x['m'],x['p'],np.frombuffer(b,'f4',x['v'][1],x['v'][0]).reshape(-1,3).astype(float),np.frombuffer(b,'u4',x['i'][1],x['i'][0]).reshape(-1,3).astype(int)) for x in json.load(open(A+f'raw_{s}.json'))]
OUT=collections.OrderedDict()  # (species,pack)->{(name,side):[(mat,V,F)]}
def add(sp,pack,name,side,mat,V,F): OUT.setdefault((sp,pack),collections.OrderedDict()).setdefault((name,side),[]).append((mat,np.asarray(V,float),np.asarray(F,int)))
# ---- procedural shapes
def tube(pts,r,n=10,cap=True):
    pts=np.asarray(pts,float);r=np.broadcast_to(np.asarray(r,float),(len(pts),)) if np.ndim(r)<2 else np.asarray(r); V=[];F=[]
    t=np.gradient(pts,axis=0);up=np.array([0.,1,0]) if abs(t[0][1])<.9*np.linalg.norm(t[0]) else np.array([0,0,1.])
    for k,p in enumerate(pts):
        d=t[k]/(np.linalg.norm(t[k])+1e-12);u=np.cross(up,d);u/=np.linalg.norm(u)+1e-12;w=np.cross(d,u);up=w
        rr=r[k] if np.ndim(r)==2 else (r[k],r[k])
        for a in np.arange(n)/n*2*np.pi:V.append(p+u*np.cos(a)*rr[0]+w*np.sin(a)*rr[1])
    for k in range(len(pts)-1):
        for a in range(n):
            i,j=k*n+a,k*n+(a+1)%n;F+=[[i,j,i+n],[j,j+n,i+n]]
    if cap:
        for k,s in((0,1),(len(pts)-1,0)):
            c=len(V);V.append(pts[k])
            for a in range(n):i,j=k*n+a,k*n+(a+1)%n;F.append([c,j,i] if s else [c,i,j])
    return np.array(V),np.array(F)
def ball(c,r,n=14):
    r=np.broadcast_to(np.asarray(r,float),(3,));V=[];F=[]
    for i in range(n+1):
        for j in range(2*n):
            a,b=np.pi*i/n,np.pi*j/n;V.append([c[0]+r[0]*np.sin(a)*np.cos(b),c[1]+r[1]*np.cos(a),c[2]+r[2]*np.sin(a)*np.sin(b)])
    for i in range(n):
        for j in range(2*n):
            p,q=i*2*n+j,i*2*n+(j+1)%(2*n);F+=[[p,q,p+2*n],[q,q+2*n,p+2*n]]
    return np.array(V),np.array(F)
def join(*g):
    V=[];F=[];o=0
    for v,f in g:V.append(v);F.append(f+o);o+=len(v)
    return np.concatenate(V),np.concatenate(F)
def curve(p,n=24):
    from scipy.interpolate import make_interp_spline
    p=np.asarray(p,float);k=min(3,len(p)-1);t=np.linspace(0,1,len(p));return make_interp_spline(t,p,k=k)(np.linspace(0,1,n))
# ---- human
Z={s:raw('z_'+s) for s in ('skeletal','joints','muscular','visceral','nervous','lymphatic','cardiovascular')}
TOE={'first':'big toe','second':'second toe','third':'third toe','fourth':'fourth toe','fifth':'little toe'}
FIN={'first':'thumb','second':'index finger','third':'middle finger','fourth':'ring finger','fifth':'little finger'}
def nm(n):
    side=''
    m=re.search(r'\.(\w+)$',n)
    if m and m[1] in('l','r'): side=m[1]; n=n[:-2]
    n=re.sub(r"^\((.*)\)$",r'\1',n.strip());n=re.sub(r'\*|\?','',n).strip().replace('  ',' ').rstrip(".'")
    n=re.sub(r'(first|second|third|fourth|fifth) finger of foot',lambda k:TOE[k[1]],n);n=re.sub(r'(first|second|third|fourth|fifth) finger of hand',lambda k:FIN[k[1]],n)
    return n,side
MAT={'Bone-1':'bone','Bone-4':'bone','Cartilage':'cart','Suture-1':'bone','Suture-2':'bone','Teeth':'tooth','Teeth-roots':'tooth','Dentine':'tooth','Ligament':'lig','Articular capsule':'lig','Tendon':'tendon','Fascia':'tendon','Bursa':'cart','Fat':'fat','Artery':'art','Pulmonary artery':'vein','Vein':'vein','Pulmonary vein':'art','Nerve':'nerve','Lymph-1':'lymph','Gland':'gland','Bronchi':'cart','Lung-6':'lung','Lung-base':'lung','Mucosa':'gut','Intestine':'gut','Gallbladder':'gall','Ductus':'gall','Peritoneum':'fat','Cornea':'eye','Iris':'iris','Eye':'eye'}
BONES={}
for s,L in Z.items():
    for n,m,p,V,F in L:
        n0=n;n,side=nm(n)
        if len(n)<3 or not len(F):continue
        mat=MAT.get(m,'')
        if s=='skeletal':
            if n in('Incus','Malleus','Stapes'):BONES[(n,side)]=V;continue
            if len(V)>30:BONES.setdefault((n,side),V) if m.startswith(('Bone','Sut')) else 0
            add('human','bones',n,side,mat or 'bone',V,F)
        elif s=='joints': add('human','joints',n,side,mat or 'lig',V,F)
        elif s=='muscular':
            low=n.lower()
            if 'bursa' in low or 'sheath' in low: add('human','joints',n,side,mat or 'cart',V,F)
            elif 'tarsus' in low or 'trochlea' in low or 'ring' in low: add('human','nerves',n,side,mat or 'lig',V,F)
            elif 'fascia' in low and 'tensor' not in low or 'septum' in low: add('human','fascia',n,side,'tendon',V,F)
            else: add('human','muscles',n,side,mat if mat in('tendon','lig','cart') else 'muscle',V,F)
        elif s=='visceral':
            if n in('Kidney','Renal pelvis','Liver'):continue
            if re.search('penis|Ductus def|Ejac|Epidid|Prostate|Seminal|Testis',n): add('human','repro',n,side,'gland',V,F);continue
            mat2='pleura' if n=='Pleura' else 'fat' if 'omentum' in n or 'esocolon' in n else 'liver' if 'liver' in n else 'gall' if n in('Gallbladder','Bile duct') else 'gland' if n in('Urinary bladder','Ureter','Urethra') else 'lung' if 'lobe of' in n else mat or 'gut'
            add('human','organs' if n!='Pleura' and mat2!='fat' else 'membranes',n,side,mat2,V,F)
        elif s=='lymphatic': add('human','organs' if n in('Spleen','Palatine tonsil') or 'thymus' in n else 'lymph',n,side,'spleen' if n=='Spleen' else 'gland' if 'thymus' in n or 'tonsil' in n else 'lymph',V,F)
        elif s=='cardiovascular':
            if 'Intrarenal' in n:continue
            if re.search('atrium|ventricle$|papillary|leaflet',n): add('human','heart',n,side,'heart',V,F)
            elif re.search('coronary|interventricular|ircumflex artery of heart|ardiac vein|vein of left ventricle$',n): add('human','heart',n,side,mat or 'art',V,F)
            elif re.search('penis',n): add('human','repro',n,side,mat or 'art',V,F)
            else: add('human','arteries' if m in('Artery','Pulmonary artery') else 'veins',n,side,mat or 'vein',V,F)
        else:
            if n=='Spinal dura':DURA=V;continue
            if m=='Nerve' or m in('Cornea','Iris','Eye') or re.search('acrimal|eyeball|Zonular|Lens|Vitreous|Retina|Sclera|Ganglia|Sympathetic|ganglion',n): add('human','nerves',n,side,mat or 'eye',V,F)
# spinal cord drawn by ORINNCO along the canal
ys=np.linspace(DURA[:,1].max()+.02,DURA[:,1].min()+.0,40);c=[]
for y in ys:
    q=DURA[np.abs(DURA[:,1]-min(max(y,DURA[:,1].min()+.004),DURA[:,1].max()-.004))<.006];c.append([0,y,(q[:,2].min()+q[:,2].max())/2])
c=np.array(c);u=np.linspace(0,1,40);r=.0045+.0016*np.exp(-((u-.17)/.07)**2)+.0014*np.exp(-((u-.86)/.05)**2);r[-4:]*=[.85,.6,.35,.1]
add('human','nerves','Spinal cord','','brain',*tube(c,np.stack([r*1.15,r*.85],1),14))
# ear: simple drawings at the true place
for sd,k in(('l',1),('r',-1)):
    M,I,S=[BONES[(x,sd)] for x in('Malleus','Incus','Stapes')]
    def seg(P):
        c=P.mean(0);w,v=np.linalg.eigh(np.cov((P-c).T));d=v[:,2];t=(P-c)@d;return c,d,t.min(),t.max()
    for n,P in(('Malleus',M),('Incus',I)):
        c0,d,a,b=seg(P);d=d if d[1]>0 else -d;L=max(b,-a);top=c0+d*L*.62
        g=[ball(top,L*.36),tube([top,c0,c0-d*L*.95],[L*.2,L*.13,L*.07],8)]
        if n=='Incus':g.append(tube([top,top+np.array([0,-.1,-1])*L*.9],[L*.2,L*.06],8))
        add('human','bones',n,sd,'bone',*join(*g))
    c0=S.mean(0);e=(S.max(0)-S.min(0));w=max(e)/2;x=np.array([-k,0,0.])
    arc=[c0-x*w*.8+(x*w*1.5*np.sin(a))*0+np.array([0,0,np.cos(a)])*w*.45+x*w*(-1.0*np.sin(a)+1.6) for a in np.linspace(0,np.pi,14)]
    add('human','bones','Stapes',sd,'bone',*join(tube(arc,w*.09,6),ball(c0+x*w*.8,[w*.1,w*.3,w*.6],8)))
    C=c0+x*.006+np.array([0,-.002,.004]);sp=[C+np.array([-k*.0012*t/6.28*.9,0,0])+np.array([0,np.cos(t),np.sin(t)])*.0042*(1-t/20) for t in np.linspace(0,15.7,70)]
    ve=c0+x*.005;cn=[]
    for a1,a2 in((np.array([0,1.,0]),np.array([.7,0,.7])),(np.array([0,1.,0]),np.array([.7,0,-.7])),(np.array([k*.8,0,.2]),np.array([.1,0,-1.]))):
        o=ve+a1*.0045+np.array([0,.001,-.003]);cn.append(tube([o+a1*np.cos(t)*.0036+a2*np.sin(t)*.0036 for t in np.linspace(0,6.283,26)],.0006,7,False))
    add('human','nerves','Cochlea',sd,'nerve',*tube(sp,np.linspace(.0013,.0004,70),8));add('human','nerves','Semicircular canals',sd,'nerve',*join(*cn))
# BodyParts3D brain, kidneys and skin, bent to fit the skeleton above
ha=json.load(open(A+'ha/public/models/atlas.json'));bins={}
def hp(p):
    b=bins.setdefault(p['chunk'],open(A+f"ha/public/models/body-{p['chunk']}.bin",'rb').read())
    return np.frombuffer(b,'<f4',p['vertexCount']*3,p['positions']).reshape(-1,3).astype(float),np.frombuffer(b,'<u4',p['indexCount'],p['indices']).reshape(-1,3).astype(int)
byn={}
for p in ha['parts']:byn.setdefault(p['name'].lower(),p)
src=[];dst=[];used=[]
for (n,sd),V in BONES.items():
    base=re.sub(r' bone$','',n.lower());pre={'l':'left ','r':'right '}.get(sd,'')
    m=re.match(r'vertebra ([ctl])(\d+)',base)
    if m:base='first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth'.split()[int(m[2])-1]+' '+{'c':'cervical','t':'thoracic','l':'lumbar'}[m[1]]+' vertebra'
    base={'atlas (c1)':'atlas','axis (c2)':'axis'}.get(base,base)
    p=byn.get(pre+base) or byn.get(pre+base+' bone')
    if not p:continue
    a=hp(p)[0];lo,hi=a.min(0),a.max(0);l2,h2=V.min(0),V.max(0)
    if np.abs((hi-lo)-(h2-l2)).max()>.045:continue
    used.append(n)
    for t in((.5,.5,.5),(0,0,0),(1,1,1),(0,1,.5),(1,0,.5)):t=np.array(t);src.append(lo+(hi-lo)*t);dst.append(l2+(h2-l2)*t)
src=np.array(src);dst=np.array(dst);print('matched bones',len(used),np.abs(src-dst).max(0))
W=RBFInterpolator(src,dst-src,kernel='thin_plate_spline',smoothing=1e-4,degree=1)
for p in ha['parts']:
    n=p['name'];low=n.lower();sd='l' if low.startswith('left ') or ' left ' in low else 'r' if low.startswith('right ') or ' right ' in low else ''
    cn=re.sub(r'\b(left|right) ','',n,flags=re.I);cn=cn[0].upper()+cn[1:]
    if p['system']=='nervous' and not re.search('nerve|ganglion|Central canal|Cerebral aqueduct|fossa',n):
        V,F=hp(p);inner=re.search('gyrus|lobe|lobule|insula',low);add('human','brain',cn,sd,'cereb' if low.startswith('cerebellum') else 'brain' if inner else 'white' if re.search('white|callos|fornix|commiss|capsule|tract|stria',low) else 'deep',V+W(V),F)
    elif cn in('Kidney',): V,F=hp(p);add('human','organs',cn,sd,'kidney',V+W(V),F)
    elif n in('Skin',) or 'xternal ear' in n: V,F=hp(p);add('human','skin',cn,sd,'skin',V+W(V),F)
# ---- cat, horse
vb=json.load(open(A+'vet/data/bones.json'))
def vn(n):
    sd='';m=re.match(r'(.*)_([LR])$',n)
    if m:n,sd=m[1],m[2].lower()
    m=re.match(r'vertebra_([a-z]+)(\d+)',n)
    if m:return {'c':'Cervical vertebra C','t':'Thoracic vertebra T','l':'Lumbar vertebra L','cd':'Tail vertebra Cd'}[m[1]]+m[2],sd
    return {'os_coxae':'Hip bone','atlas':'Atlas (C1)','axis':'Axis (C2)','carpus':'Carpal bones','tarsus':'Tarsal bones','metacarpus':'Metacarpal bones','metatarsus':'Metatarsal bones','phalanges_fore':'Toe bones of forelimb','phalanges_hind':'Toe bones of hindlimb'}.get(n,n.replace('_',' ').capitalize()),sd
for sp in('cat','horse'):
    for n,m,p,V,F in raw(sp):
        k,sd=vn(n);add(sp,'bones',k,sd,'tooth' if n=='teeth' else 'bone',V,F)
# ---- dog
s=open(A+'dog/bones_data.js').read();D=json.loads(s[s.index('{'):s.rindex('}')+1])
ORD={'I':'1','II':'2','III':'3','IV':'4','V':'5'}
DN={'skull':'Skull','mandible':'Mandible','C1':'Atlas (C1)','C2':'Axis (C2)','S1':'Sacrum','st1':'Manubrium of sternum','st8':'Xiphoid process','carpal_ci':'Intermedioradial carpal bone','carpal_cu':'Ulnar carpal bone','carpal_ca':'Accessory carpal bone','tarsal_talus':'Talus','tarsal_calc':'Calcaneus','tarsal_tc':'Central tarsal bone','fabella':'Fabellae','ospenis':'Os penis','spinalcord':'Spinal cord','cvc':'Caudal vena cava','cecum':'Caecum','bladder':'Urinary bladder','testis':'Testis','thyroid':'Thyroid gland','brain_white':'White matter of brain','brain_cerebellum':'Cerebellum','brain_stem':'Brainstem','brain_olfactory':'Olfactory bulb','brain_cingulate':'Cingulate gyrus','brain_sensorimotor':'Sensorimotor cortex','lung_lcr':'Cranial lobe of left lung','lung_lcd':'Caudal lobe of left lung','lung_rcr':'Cranial lobe of right lung','lung_rmid':'Middle lobe of right lung','lung_rcd':'Caudal lobe of right lung','lung_acc':'Accessory lobe of right lung','esophagus':'Oesophagus','adrenal_l':'Adrenal gland','adrenal_r':'Adrenal gland'}
DM={'heart':'heart','aorta':'art','cvc':'vein','liver':'liver','gallbladder':'gall','spleen':'spleen','kidney_l':'kidney','kidney_r':'kidney','trachea':'cart','larynx':'cart','diaphragm':'muscle','brain_white':'white','brain_stem':'deep','brain_cerebellum':'cereb','spinalcord':'nerve','pancreas':'gland','thyroid':'gland','adrenal_l':'gland','adrenal_r':'gland','prostate':'gland','testis':'gland'}
for b in D['bones']:
    i=b['id'];v=np.frombuffer(base64.b64decode(b['v']),'<i2').reshape(-1,3).astype(float);F=np.frombuffer(base64.b64decode(b['i']),'<u2').reshape(-1,3).astype(int)
    v=(np.array(b['o'])+(v+32500)*b['q'])/1000
    n=DN.get(i)
    if not n:
        m=re.match(r'([CTL]|Cd)(\d+)$',i)
        if m:n={'C':'Cervical vertebra C','T':'Thoracic vertebra T','L':'Lumbar vertebra L','Cd':'Tail vertebra Cd'}[m[1]]+m[2]
        elif i[:3]=='rib':n='Rib '+i[3:]
        elif re.match(r'cc\d',i):n='Costal cartilage '+i[2:]
        elif re.match(r'st\d',i):n='Sternebra '+i[2:]
        elif re.match(r'carpal_c\d',i):n='Carpal bone '+i[-1]
        elif re.match(r'tarsal_t\d',i):n='Tarsal bone '+i[-1]
        elif re.match(r'(fore|hind)_m[ct]\d',i):n=('Metacarpal' if 'mc' in i and i[0]=='f' else 'Metatarsal')+' bone '+i[-1]
        elif re.match(r'(fore|hind)_p\d_\d',i):n={'1':'Proximal','2':'Middle','3':'Distal'}[i[-1]]+' phalanx of digit '+i[-3]+(' (forelimb)' if i[0]=='f' else ' (hindlimb)')
        elif i.startswith('brain_'):n=i[6:].capitalize()+' lobe of brain'
        else:n=re.sub('_[lr]$','',i).capitalize()
    sd=i[-1] if i.endswith(('_l','_r')) else ''
    pack='bones' if b['layer']=='bone' else 'heart' if i=='heart' else 'organs'
    if i in('ospenis','prostate','testis'):pack='repro'
    mat='cart' if i.startswith('cc') else 'bone' if pack=='bones' else DM.get(i) or('brain' if i.startswith('brain') else 'lung' if i.startswith('lung') else 'gut')
    for mir in ([0,1] if b['paired'] else [0]):
        y=v[:,1]*(-1 if mir else 1);V=np.stack([v[:,0],v[:,2],-y],1);add('dog',pack,n,('r' if mir else 'l') if b['paired'] else sd,mat,V,F[:,::-1] if mir else F)
exec(open(A+'bird.py').read())

# ---- organs for cat and horse: dog organs bent to fit their own skeleton
def cen(sp,n,sd=None):
    g=[V for (a,s),L in OUT[(sp,'bones')].items() if a==n and (sd is None or s==sd) for _,V,_ in L];return np.concatenate(g) if g else None
def marks(sp,nT,nL,ribs):
    P={}
    for a in('Skull','Mandible','Atlas (C1)','Axis (C2)','Sacrum')+tuple(f'Cervical vertebra C{i}' for i in range(3,8)):
        v=cen(sp,a);P[a]=(v.min(0)+v.max(0))/2
        if a=='Skull':
            for k,e in(('x0',v.min(0)),('x1',v.max(0))):P['S'+k]=np.array([e[0],P[a][1],0]);P['Y'+k]=np.array([P[a][0],e[1],0]);P['Z'+k]=np.array([P[a][0],P[a][1],e[2]])
    T=[ (lambda v:(v.min(0)+v.max(0))/2)(cen(sp,f'Thoracic vertebra T{i+1}')) for i in range(nT)];L=[(lambda v:(v.min(0)+v.max(0))/2)(cen(sp,f'Lumbar vertebra L{i+1}')) for i in range(nL)]
    for nme,A,n in(('T',np.array(T),7),('L',np.array(L),4)):
        for k,u in enumerate(np.linspace(0,1,n)):P[nme+str(k)]=np.array([np.interp(u*(len(A)-1),np.arange(len(A)),A[:,j]) for j in range(3)])
    R=ribs;lo,hi=R.min(0),R.max(0)
    for k,u in enumerate(np.linspace(.12,.88,5)):
        x=lo[0]+(hi[0]-lo[0])*u;q=R[np.abs(R[:,0]-x)<(hi[0]-lo[0])*.08]
        P[f'R{k}b']=np.array([x,q[:,1].min(),0]);P[f'R{k}l']=np.array([x,q[:,1].mean(),q[:,2].min()]);P[f'R{k}r']=np.array([x,q[:,1].mean(),q[:,2].max()])
    h=[(cen(sp,'Hip bone') if cen(sp,'Hip bone') is not None else np.concatenate([cen(sp,x) for x in('Ilium','Ischium','Pubis')]))][0];P['H0']=np.array([h[:,0].min(),h[:,1].mean(),0]);P['H1']=np.array([h[:,0].max(),h[:,1].max(),0]);P['H2']=np.array([h[:,0].mean(),h[:,1].min(),0])
    return P
dr=np.concatenate([cen('dog',f'Rib {i}') for i in range(1,14)]);md=marks('dog',13,7,dr)
LAND={'dog':md}
for sp,nT,nL in(('cat',13,7),('horse',18,6)):
    r=np.concatenate([cen(sp,'Ribs','l'),cen(sp,'Ribs','r')]);mk=marks(sp,nT,nL,r);LAND[sp]=mk;ks=sorted(set(md)&set(mk));a=np.array([md[k] for k in ks]);b=np.array([mk[k] for k in ks]);g=(b.max(0)-b.min(0)).max()/(a.max(0)-a.min(0)).max()
    W2=RBFInterpolator(a,b-a*g,kernel='thin_plate_spline',smoothing=2e-3,degree=1)
    for pk in('organs','heart'):
        for (n,sd),L in list(OUT[('dog',pk)].items()):
            if sp=='horse' and n in('Stomach','Duodenum','Jejunum','Ileum','Caecum','Colon','Rectum','Gallbladder','Pancreas'):continue
            for mat,V,F in L:add(sp,pk,n,sd,mat,V*g+W2(V),F)
exec(open(A+'flows.py').read())
# ---- save
off=0;B=[];M=[]
for (sp,pack),S in OUT.items():
    for (n,sd),g in S.items():
        for mat,V,F in g:
            V=V.astype('<f4');F=F.astype('<u4');M.append([sp,pack,n,sd,mat,off,len(V),len(F)]);B+= [V.tobytes(),F.tobytes()];off+=V.nbytes+F.nbytes
open(A+'all.bin','wb').write(b''.join(B));json.dump(M,open(A+'all.json','w'))
c=collections.Counter();t=collections.Counter()
for m in M:t[(m[0],m[1])]+=m[7]
for k,S in OUT.items():print(k,len(S),t[k])
