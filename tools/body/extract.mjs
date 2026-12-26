import {NodeIO} from '@gltf-transform/core'; import {ALL_EXTENSIONS} from '@gltf-transform/extensions'; import draco3d from 'draco3dgltf'; import fs from 'fs'; import {MeshoptDecoder} from 'meshoptimizer';
await MeshoptDecoder.ready;
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'draco3d.decoder':await draco3d.createDecoderModule(),'meshopt.decoder':MeshoptDecoder});
const jobs=[...['skeletal','joints','muscular','visceral','nervous','lymphatic','cardiovascular'].map(s=>['z_'+s,`/tmp/an/3d-anatomy/public/models/${s}.glb`]),['cat','/tmp/an/vet/models/skeletons/cat.glb'],['horse','/tmp/an/vet/models/skeletons/horse.glb']];
for(const [o,f] of jobs){const d=await io.read(f);const L=[],B=[];let off=0;
 for(const n of d.getRoot().listNodes()){const m=n.getMesh();if(!m)continue;const M=n.getWorldMatrix();
  for(const p of m.listPrimitives()){const a=p.getAttribute('POSITION'),P=new Float32Array(a.getCount()*3),e=[];
   for(let i=0;i<a.getCount();i++){a.getElement(i,e);for(let k=0;k<3;k++)P[3*i+k]=M[k]*e[0]+M[4+k]*e[1]+M[8+k]*e[2]+M[12+k];}
   const ix=p.getIndices();const I=ix?new Uint32Array(ix.getArray()):Uint32Array.from({length:a.getCount()},(_,i)=>i);
   if(M[0]*(M[5]*M[10]-M[6]*M[9])-M[4]*(M[1]*M[10]-M[2]*M[9])+M[8]*(M[1]*M[6]-M[2]*M[5])<0)for(let i=0;i<I.length;i+=3){const t=I[i];I[i]=I[i+1];I[i+1]=t}
   L.push({n:n.getExtras().za_name||n.getName(),p:n.getParentNode()?.getExtras?.()?.za_name||null,m:p.getMaterial()?.getName()||'',v:[off,P.length],i:[off+P.byteLength,I.length]});B.push(Buffer.from(P.buffer),Buffer.from(I.buffer));off+=P.byteLength+I.byteLength;}}
 fs.writeFileSync(`/tmp/an/raw_${o}.bin`,Buffer.concat(B));fs.writeFileSync(`/tmp/an/raw_${o}.json`,JSON.stringify(L));console.log(o,L.length,off);}
