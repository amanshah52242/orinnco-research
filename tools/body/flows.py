# Paths for moving blood, air, food, urine and nerve signals, taken from the middle of the real vessel meshes.
from scipy.spatial import cKDTree
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
rng=np.random.default_rng(1)
def pts_of(sp,n,sd=''):
    for (s,pk),S in OUT.items():
        if s==sp:
            for (a,b),g in S.items():
                if a==n and(b==sd or not sd or not b):return np.concatenate([V for _,V,_ in g])
    raise KeyError((sp,n,sd))
def ctr(sp,n,sd=''):
    v=pts_of(sp,n,sd);return (v.min(0)+v.max(0))/2
def line(P,start,end=None,R=.006,n=14):
    P=np.unique(np.round(P,5),axis=0)
    if len(P)>2500:P=P[rng.choice(len(P),2500,False)]
    t=cKDTree(P);d,j=t.query(P,k=min(12,len(P)));i=np.repeat(np.arange(len(P)),d.shape[1]);G=csr_matrix((d.ravel()+1e-6,(i,j.ravel())),shape=(len(P),)*2)
    s=t.query(start)[1];D,pr=dijkstra(G,False,indices=s,return_predecessors=True);ok=np.isfinite(D)
    e=np.where(ok)[0][np.argmin(np.linalg.norm(P[ok]-end,axis=1))] if end is not None else np.argmax(np.where(ok,D,-1))
    path=[e]
    while path[-1]!=s and pr[path[-1]]>=0:path.append(pr[path[-1]])
    q=P[path[::-1]];c=np.array([P[t.query_ball_point(x,R)].mean(0) for x in q])
    if len(c)<2:c=np.array([P.mean(0)]*2)
    L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))];u=np.linspace(0,L[-1]+1e-9,n);return np.stack([np.interp(u,L,c[:,k]) for k in range(3)],1)
def smooth(p,k=2):
    p=np.asarray(p,float)
    for _ in range(k):p[1:-1]=(p[:-2]+2*p[1:-1]+p[2:])/4
    return p
def chain(sp,start,names,end=None,R=.006):
    cur=np.asarray(start,float);out=[cur]
    for k,(n,sd) in enumerate(names):
        P=pts_of(sp,n,sd);nx=None
        if k+1<len(names):
            Q=pts_of(sp,*names[k+1]);d,j=cKDTree(P).query(Q);nx=P[j[np.argmin(d)]]
        l=line(P,cur,nx,R);out+=list(l);cur=l[-1]
    if end is not None:out.append(np.asarray(end,float))
    return smooth(out)
FL={};H='human';h=lambda n,s='':ctr(H,n,s)
LV,RV,LA_,RA=h('Left ventricle'),h('Right ventricle'),h('Left atrium'),h('Right atrium')
f={'art':[],'vein':[],'pa':[],'pv':[],'air':[],'gut':[],'urine':[],'nerve':[],'lymph':[]}
AO=[('Ascending aorta',''),('Aortic arch','')];DN_=AO+[('Thoracic aorta',''),('Abdominal aorta','')]
for s in'lr':
    f['art'].append(chain(H,LV,DN_+[(x,s) for x in('Common iliac artery','External iliac artery','Femoral artery','Popliteal artery','Posterior tibial artery')]+[('Lateral plantar artery',s)]))
    sub=[('Left subclavian artery','')] if s=='l' else [('Brachiocephalic trunk',''),('Right subclavian artery','')]
    f['art'].append(chain(H,LV,AO+sub+[(x,s) for x in('Axillary artery','Brachial artery','Radial artery','Deep palmar arch')]));f['art'].append(chain(H,LV,AO+sub+[(x,s) for x in('Axillary artery','Brachial artery','Ulnar artery','Superficial palmar arch')]))
    car=[('Left common carotid artery','')] if s=='l' else [('Brachiocephalic trunk',''),('Right common carotid artery','')]
    f['art'].append(chain(H,LV,AO+car+[('Internal carotid artery',s)],h('Middle frontal gyrus',s)));f['art'].append(chain(H,LV,AO+car+[('External carotid artery',s),('Superficial temporal artery',s)]))
    f['art'].append(chain(H,LV,DN_+[(('Left' if s=='l' else 'Right')+' renal artery','')],h('Kidney',s)))
    iv=[('Inferior vena cava (abdominal part)',''),('Inferior vena cava (thoracic part)','')]
    f['vein'].append(chain(H,h('Calcaneus',s),[(x,s) for x in('Posterior tibial veins','Popliteal vein','Femoral vein','External iliac vein','Common iliac vein')]+iv,RA));f['vein'].append(chain(H,h('Talus',s),[(x,s) for x in('Great saphenous vein','Femoral vein','External iliac vein','Common iliac vein')]+iv,RA))
    bc=[(('Left' if s=='l' else 'Right')+' brachiocephalic vein',''),('Superior vena cava','')];sv=[(('Left' if s=='l' else 'Right')+' subclavian vein','')]
    f['vein'].append(chain(H,h('Capitate bone',s),[(x,s) for x in('Basilic vein','Axillary vein')]+sv+bc,RA));f['vein'].append(chain(H,h('Trapezium bone',s),[(x,s) for x in('Cephalic vein','Axillary vein')]+sv+bc,RA))
    f['vein'].append(chain(H,h('Occipital lobe',s),[('Transverse sinus',s),('Sigmoid sinus',s),('Internal jugular vein',s)]+bc,RA));f['vein'].append(chain(H,h('Kidney',s),[(('Left' if s=='l' else 'Right')+' renal vein','')]+iv,RA))
    W_='left' if s=='l' else 'right';C_=W_.capitalize()
    for lb in('Superior','Inferior'):
        t=h(f'{lb} lobe of {W_} lung');f['pa'].append(chain(H,RV,[('Pulmonary trunk',''),(f'{C_} pulmonary artery','')],t))
        f['pv'].append(chain(H,t,[(f'{C_} {lb.lower()} pulmonary vein','')],LA_));f['air'].append(chain(H,h('Nasopharynx')+[0,.0,.05],[('Nasopharynx',''),('Laryngopharynx',''),('Trachea',''),(f'{C_} main bronchus',''),(f'{C_} {lb.lower()} lobar bronchus','')],t,.01))
    f['urine'].append(chain(H,h('Kidney',s),[('Ureter',s)],h('Urinary bladder')))
    cord=line(pts_of(H,'Spinal cord'),[0,1.6,0],None,.02,20);brain=h('Precentral gyrus',s)
    kn=[c for c in cord if c[1]>1.40];f['nerve'].append(smooth(np.array([brain,h('Pons')]+kn+list(chain(H,kn[-1],[('Roots of brachial plexus',s)] +[(x,s) for x in('Median nerve',)],h('Distal phalanx of index finger',s))[1:]))))
    f['nerve'].append(smooth(np.array([brain,h('Pons')]+list(cord)+list(chain(H,cord[-1],[('Sciatic nerve',s),('Tibial nerve',s),('Medial plantar nerve',s)])[1:]))))
    f['lymph'].append(smooth(np.array([h('Distal phalanx of big toe',s),h('Superficial popliteal nodes',s),h('Superomedial superficial inguinal nodes',s),h('Medial external iliac nodes',s),h('Pre-aortic nodes'),[0,1.15,-.02],[0,1.3,-.03],h('Left subclavian vein')])));f['lymph'].append(smooth(np.array([h('Distal phalanx of index finger',s),h('Cubital nodes',s),h('Central axillary nodes',s),h('Apical axillary nodes',s),h(('Left' if s=='l' else 'Right')+' subclavian vein')])))
f['art'].append(chain(H,LV,DN_+[('Coeliac trunk',''),('Common hepatic artery','')],h('Posterior medial segment of liver (VIII)')));f['art'].append(chain(H,LV,DN_+[('Superior mesenteric artery','')],h('Jejunum')))
f['vein'].append(chain(H,h('Jejunum'),[('Superior mesenteric vein',''),('Hepatic portal vein','')],h('Posterior medial segment of liver (VIII)')));f['vein'].append(chain(H,h('Posterior medial segment of liver (VIII)'),[('Hepatic veins',''),('Inferior vena cava (thoracic part)','')],RA))
je=pts_of(H,'Jejunum');f['gut'].append(chain(H,h('Tongue')+[0,0,.03],[('Oropharynx',''),('Laryngopharynx',''),('Oesophagus',''),('Stomach',''),('Duodenum','')],None,.02))
g2=line(je,f['gut'][0][-1],pts_of(H,'Ascending colon')[np.argmin(pts_of(H,'Ascending colon')[:,1])],.012,60);co=chain(H,g2[-1],[('Ascending colon',''),('Transverse colon',''),('Descending colon',''),('Sigmoid colon','')],None,.03);re_=h('Urinary bladder');f['gut'][0]=np.concatenate([f['gut'][0],smooth(g2),co[1:],[[0,.93,-.05],[0,.885,-.045]]])
f['heart']=[(LV+RV)/2];FL['human']=f
# animals: simple main roads drawn between their own bones and organs
def animal(sp,foreN,hindN,neck,back):
    H_=sp;b=lambda n,s='':ctr(sp,n,s);q=lambda *a:smooth(np.array([x for x in a],float),1);f={k:[] for k in('art','vein','pa','pv','air','gut','urine','nerve','lymph')};ht=b('Heart');u=np.array([0,1.,0]);sz=np.ptp(pts_of(sp,'Skull')[:,0])
    f['heart']=[ht];sp_=[b(n) for n in back];nk=[b(n) for n in neck];br=b('Brain') if sp=='bird' else b('Cerebellum')
    dn=lambda c,k:np.array(c)-u*sz*k
    top=ht+u*sz*.22
    bk=[dn(x,.13) for x in sp_ if x[0]<ht[0]+sz*.1];nn=[dn(x,.14) for x in nk]
    for s in'lr':
        fo=[b(n,s) for n in foreN];hi=[b(n,s) for n in hindN]
        f['art']+=[q(ht,top,*bk,*hi),q(ht,top,*nn[::-1],br),q(ht,top,*fo)];e=np.array([sz*.03,-sz*.02,0]);f['vein']+=[q(*[x+e for x in hi[::-1]],*[x-u*sz*.05 for x in bk[::-1]],ht),q(br,*[x-u*sz*.05 for x in nn],ht),q(*[x+e for x in fo[::-1]],ht)]
        cord=[x+u*sz*.05 for x in nk+sp_];f['nerve']+=[q(br,*[x+u*sz*.05 for x in nk],*fo),q(br,*cord,*hi)];K=b('Kidney',s);f['art'].append(q(ht,top,*[x for x in bk if x[0]>K[0]],K));f['lymph'].append(q(*hi[::-1],*[x-u*sz*.08 for x in bk[::-1]],ht))
        lg=b('Lung',s) if sp=='bird' else b(f'Caudal lobe of {"left" if s=="l" else "right"} lung');f['pa'].append(q(ht,(ht+lg)/2+u*sz*.05,lg));f['pv'].append(q(lg,(ht+lg)/2-u*sz*.04,ht));tr=line(pts_of(sp,'Trachea'),br,None,sz*.1,14);f['air'].append(q(*tr,lg))
        f['urine'].append(q(K,b('Cloaca')) if sp=='bird' else q(K,*line(pts_of(sp,'Ureter',s),K,b('Urinary bladder'),sz*.05,8),b('Urinary bladder')))
    if sp=='bird':f['gut']=[q(b('Lower jaw')+[.02,0,0],*line(pts_of(sp,'Oesophagus'),br,None,.006,20),b('Crop'),b('Proventriculus (glandular stomach)'),b('Gizzard (muscular stomach)'),*line(pts_of(sp,'Intestine'),b('Gizzard (muscular stomach)'),b('Cloaca'),.004,60),b('Cloaca'),b('Cloaca')+[-.012,-.004,0])]
    elif sp!='horse':f['gut']=[np.concatenate([chain(sp,b('Mandible'),[('Oesophagus',''),('Stomach',''),('Duodenum','')],None,sz*.1),smooth(line(pts_of(sp,'Jejunum'),b('Duodenum'),b('Caecum'),sz*.06,60)),chain(sp,b('Caecum'),[('Colon',''),('Rectum','')],None,sz*.1)])]
    else:f['gut']=[chain(sp,b('Mandible'),[('Oesophagus','')],None,sz*.1)]
    FL[sp]=f
C_=[f'Cervical vertebra C{i}' for i in range(3,8)]
D_T=[f'Thoracic vertebra T{i}' for i in(1,4,7,10,13)]+[f'Lumbar vertebra L{i}' for i in(2,4,6)]+['Sacrum']
animal('dog',['Scapula','Humerus','Radius','Metacarpal bone 3','Distal phalanx of digit 3 (forelimb)'],['Femur','Tibia','Metatarsal bone 3','Distal phalanx of digit 3 (hindlimb)'],['Atlas (C1)','Axis (C2)']+C_,D_T)
animal('cat',['Scapula','Humerus','Radius','Metacarpal bones','Toe bones of forelimb'],['Femur','Tibia','Metatarsal bones','Toe bones of hindlimb'],['Atlas (C1)','Axis (C2)']+C_,D_T)
animal('horse',['Scapula','Humerus','Radius','Metacarpus' if ('Metacarpus','l') in OUT[('horse','bones')] else 'Metacarpal bones','Phalanx distal fore'],['Femur','Tibia','Metatarsal bones','Phalanx distal hind'],['Atlas (C1)','Axis (C2)']+C_,[f'Thoracic vertebra T{i}' for i in(1,5,9,13,18)]+[f'Lumbar vertebra L{i}' for i in(2,4,6)]+['Sacrum'])
animal('bird',['Scapula','Humerus','Radius','Carpometacarpus','Main finger bones of wing'],['Femur','Tibiotarsus','Tarsometatarsus','Toe 3 (middle)'],[f'Neck vertebra {i}' for i in(1,4,7,10,12)],[f'Back vertebra {i}' for i in(1,3,5,7)]+['Synsacrum (fused back and hip vertebrae)'])
# joints of the human skeleton for the camera
def end(n,s,top):
    v=pts_of(H,n,s);y=v[:,1];e=y.max()-y.min();q=v[y>y.max()-e*.09] if top else v[y<y.min()+e*.05];return q.mean(0)
J={}
for s in'lr':
    hv=pts_of(H,'Humerus',s);fv=pts_of(H,'Femur',s);sd=np.sign(hv[:,0].mean());q=fv[fv[:,1]>fv[:,1].max()-.05];J['hip'+s]=q[np.argsort(q[:,0]*sd)[:max(20,len(q)//4)]].mean(0);J['sho'+s]=end('Humerus',s,True);J['elb'+s]=end('Humerus',s,False);J['wri'+s]=h('Lunate bone',s);J['han'+s]=h('Distal phalanx of middle finger',s);J['kne'+s]=end('Femur',s,False);J['ank'+s]=h('Talus',s);J['toe'+s]=h('Distal phalanx of second toe',s);J['ear'+s]=h('Malleus',s)+[sd*.018,0,0]
J['nose']=h('Major alar cartilage')*[0,1,1]+[0,0,.012];J['neck']=h('Vertebra C7');J['atlas']=h('Atlas (C1)')
json.dump({'flows':{sp:{k:[np.round(np.asarray(p),4).tolist() if np.ndim(p)>1 else np.round(p,4).tolist() for p in v] for k,v in f.items()} for sp,f in FL.items()},'joints':{k:np.round(v,4).tolist() for k,v in J.items()}},open(A+'flows.json','w'),separators=(',',':'))
print({k:np.round(v,3).tolist() for k,v in J.items()})
for sp,f in FL.items():print(sp,{k:len(v) for k,v in f.items()})
