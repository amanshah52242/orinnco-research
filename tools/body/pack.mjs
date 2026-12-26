// Shrinks the joined anatomy into small packs for phones. Input: all.bin/all.json from assemble.py. Output: docs/body/data
import {MeshoptEncoder as E} from './old/node_modules/meshoptimizer/index.module.js';import {MeshoptSimplifier as S} from 'meshoptimizer';import fs from 'fs';
await E.ready;await S.ready;const D='/home/claude/orinnco-research/docs/body/data/';fs.rmSync(D,{recursive:true,force:true});fs.mkdirSync(D,{recursive:true});
const M=JSON.parse(fs.readFileSync('/tmp/an/all.json')),B=fs.readFileSync('/tmp/an/all.bin');
const BUD={'human/bones':150e3,'human/joints':60e3,'human/fascia':26e3,'human/muscles':210e3,'human/nerves':120e3,'human/membranes':16e3,'human/organs':100e3,'human/heart':46e3,'cat/organs':50e3,'horse/organs':50e3,'cat/heart':14e3,'horse/heart':14e3,'dog/heart':14e3,'human/repro':12e3,'human/lymph':24e3,'human/arteries':130e3,'human/veins':85e3,'human/brain':90e3,'human/skin':30e3,'cat/bones':90e3,'horse/bones':90e3,'dog/bones':100e3,'dog/organs':70e3};
const MATS=['bone','cart','tooth','lig','tendon','muscle','art','vein','nerve','lymph','gland','lung','gut','gall','fat','eye','iris','liver','heart','spleen','kidney','brain','cereb','white','deep','pleura','skin'];
const packs=new Map();for(const m of M){const k=m[0]+'/'+m[1];(packs.get(k)||packs.set(k,[]).get(k)).push(m)}
const idx={mats:MATS,packs:{}};let total=0;
for(const [k,L] of packs){
 const T=L.reduce((a,m)=>a+m[7],0),bud=BUD[k]||1e9;
 // share the budget by square root of size, so small parts keep their shape
 let lo=0,hi=1e4;const want=q=>L.reduce((a,m)=>a+Math.min(m[7],Math.max(24,q*Math.sqrt(m[7]))),0);for(let i=0;i<50;i++){const q=(lo+hi)/2;want(q)>bud?hi=q:lo=q}
 const V=[],I=[],parts=[];let mn=[9,9,9],mx=[-9,-9,-9],names=new Map(),shift=[];
 for(const m of L){const P=new Float32Array(B.buffer.slice(B.byteOffset+m[5],B.byteOffset+m[5]+m[6]*12)),F=new Uint32Array(B.buffer.slice(B.byteOffset+m[5]+m[6]*12,B.byteOffset+m[5]+m[6]*12+m[7]*12));
  // weld equal points
  const mp=new Map(),re=new Uint32Array(m[6]),W=[];for(let i=0;i<m[6];i++){const q=[0,1,2].map(j=>Math.round(P[3*i+j]*2e5)).join();let v=mp.get(q);if(v===undefined){v=W.length/3;mp.set(q,v);W.push(P[3*i],P[3*i+1],P[3*i+2])}re[i]=v}
  let ix=Uint32Array.from(F,i=>re[i]),pos=new Float32Array(W);const g=[];for(let i=0;i<ix.length;i+=3)if(ix[i]!==ix[i+1]&&ix[i+1]!==ix[i+2]&&ix[i]!==ix[i+2])g.push(ix[i],ix[i+1],ix[i+2]);ix=new Uint32Array(g);
  const t=Math.floor(Math.min(m[7],Math.max(24,lo*Math.sqrt(m[7]))))*3;
  if(ix.length>t){let r=S.simplify(ix,pos,3,t,.06)[0];if(r.length>t*1.6)r=S.simplifySloppy?S.simplifySloppy(ix,pos,3,null,t,.1)[0]:r;if(r.length>=12)ix=r}
  const key=m[2]+'|'+m[3];if(!names.has(key)){names.set(key,parts.length);parts.push([m[2],m[3]])}
  const used=new Map(),o=V.length;for(let i=0;i<ix.length;i++){let u=used.get(ix[i]);if(u===undefined){u=V.length;used.set(ix[i],u);const p=[pos[3*ix[i]],pos[3*ix[i]+1],pos[3*ix[i]+2]];for(let j=0;j<3;j++){mn[j]=Math.min(mn[j],p[j]);mx[j]=Math.max(mx[j],p[j])}V.push([...p,names.get(key),MATS.indexOf(m[4])])}I.push([names.get(key),u])}
 }
 // triangles sorted by part
 const tri=[];for(let i=0;i<I.length;i+=3)tri.push([I[i][0],I[i][1],I[i+1][1],I[i+2][1]]);tri.sort((a,b)=>a[0]-b[0]);
 const s=Math.max(mx[0]-mn[0],mx[1]-mn[1],mx[2]-mn[2])/65535;const vb=new Uint16Array(V.length*4);
 V.forEach((v,i)=>{if(v[4]<0)throw Error('mat');for(let j=0;j<3;j++)vb[4*i+j]=Math.round((v[j]-mn[j])/s);vb[4*i+3]=v[3]|v[4]<<11});
 // order triangles inside each part for good compression, then vertices by first use
 const ib=new Uint32Array(tri.length*3);tri.forEach((t,i)=>{ib[3*i]=t[1];ib[3*i+1]=t[2];ib[3*i+2]=t[3]});
 const st=[];{let p=-1;tri.forEach((t,i)=>{while(p<t[0])st[++p]=i})}
 for(let p=0;p<parts.length;p++){const a=st[p]*3,b=(st[p+1]??tri.length)*3;const sub=ib.slice(a,b);const [rm]=E.reorderMesh(sub.slice(),true,true);void rm;const map=new Map();const loc=sub.map(v=>{let u=map.get(v);if(u===undefined){u=map.size;map.set(v,u)}return u});const inv=[...map.keys()];const [re2,c]=E.reorderMesh(loc,true,true);const back=new Map();re2.forEach((n,o)=>{if(n!==0xffffffff)back.set(n,inv[o])});for(let i=0;i<loc.length;i++)ib[a+i]=back.get(loc[i])}
 const [remap,uniq]=E.reorderMesh(ib.slice(),false,false).length?(()=>{const r=new Uint32Array(V.length).fill(0xffffffff);let n=0;for(const v of ib)if(r[v]===0xffffffff)r[v]=n++;return[r,n]})():[];
 const vb2=new Uint16Array(uniq*4);remap.forEach((n,o)=>{if(n!==0xffffffff)vb2.set(vb.subarray(o*4,o*4+4),n*4)});for(let i=0;i<ib.length;i++)ib[i]=remap[ib[i]];
 const ev=E.encodeVertexBuffer(new Uint8Array(vb2.buffer),uniq,8),ei=E.encodeIndexBuffer(new Uint8Array(ib.buffer),ib.length,4);
 const f=k.replace('/','-')+'.bin';fs.writeFileSync(D+f,Buffer.concat([ev,ei]));total+=ev.length+ei.length;
 idx.packs[k]={f,v:uniq,i:ib.length,vl:ev.length,o:mn.map(x=>+x.toFixed(6)),s,p:parts.map((p,i)=>[p[0],p[1],st[i]*3])};
 console.log(k,parts.length,'parts',T,'->',ib.length/3,'tris',((ev.length+ei.length)/1024|0)+' KB');
}
fs.writeFileSync('/tmp/an/index.json',JSON.stringify(idx));fs.writeFileSync(D+'index.json',JSON.stringify({...idx,...JSON.parse(fs.readFileSync('/tmp/an/flows.json'))}));console.log('total KB',total/1024|0);
