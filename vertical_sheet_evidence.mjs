// Candidate evidence only. Never treat sheet regions as building envelopes.
import {parseJww} from './geometry_engine.mjs';
import {createHash} from 'node:crypto';
const norm=s=>String(s).normalize('NFKC').replace(/\s+/g,'');
const near=(a,b,t=.01)=>Math.abs(a-b)<=t;
const eq=(a,b)=>near(a[0],b[0])&&near(a[1],b[1]);
const labels=['設計GL','1FL','2FL','3FL','最高軒高','最高高さ','平均地盤面'];
const orient={'北立面図':'N','南立面図':'S','東立面図':'E','西立面図':'W'};
const pair=e=>[e.p.slice(0,2),e.p.slice(2,4)];
const finite=p=>Array.isArray(p)&&p.every(Number.isFinite);
const round=x=>Math.round(x*1e6)/1e6;
export function horizontalRegions(doc){
 const titles=doc.entities.flatMap((e,id)=>e.type==='CDataMoji'&&Object.hasOwn(orient,norm(e.text))&&finite(e.p)&&near(e.p[1],e.p[3],.05)?[{id,side:orient[norm(e.text)],x:(e.p[0]+e.p[2])/2,y:e.p[1],group:e.group,layer:e.layer,span:[Math.min(e.p[0],e.p[2]),Math.max(e.p[0],e.p[2])]}]:[]).sort((a,b)=>a.x-b.x);
 if(titles.length!==2||titles[0].side===titles[1].side||!near(titles[0].y,titles[1].y,2)||titles[0].group!==titles[1].group||titles[0].layer!==titles[1].layer||titles[1].span[0]-titles[0].span[1]<20)return {status:'unsupported_or_ambiguous',titles};
 const cut=(titles[0].x+titles[1].x)/2,y=Math.max(...titles.map(t=>t.y));
 const regions=titles.map(t=>({side:t.side,title_id:t.id,line_ids:[]})),shared=[],outside=[];
 for(const [id,e] of doc.entities.entries())if(e.type==='CDataSen'){
  if(!finite(e.p)||e.p.length!==4)throw Error('invalid line');
  const [a,b]=pair(e);if(Math.min(a[1],b[1])<y){outside.push(id);continue;}
  if(Math.max(a[0],b[0])<cut)regions[0].line_ids.push(id);else if(Math.min(a[0],b[0])>cut)regions[1].line_ids.push(id);else shared.push(id);
 }
 return {status:'horizontal_candidate',titles,cut_paper_x:cut,title_baseline_y:y,regions,shared_line_ids:shared,outside_line_ids:outside,note:'Spatial partition only. Borders, annotations, shared datums, and non-building lines are not classified as walls.'};
}
export function levelEvidence(doc){
 const lines=doc.entities.flatMap((e,id)=>e.type==='CDataSen'&&finite(e.p)&&e.p.length===4?[{...e,id}]:[]),marks=[];
 for(const [id,e] of doc.entities.entries()){
  if(e.type!=='CDataMoji'||!labels.includes(norm(e.text))||!finite(e.p)||!near(e.p[1],e.p[3],.05))continue;
  const [x,y,X]=e.p,lo=Math.min(x,X),hi=Math.max(x,X),local=lines.filter(l=>l.group===e.group&&l.layer===e.layer&&l.p.every(Number.isFinite)&&Math.min(l.p[0],l.p[2])>=lo-.5&&Math.max(l.p[0],l.p[2])<=hi+.5&&Math.abs(l.p[1]-y)<=7&&Math.abs(l.p[3]-y)<=7);
  const hits=[];
  for(const base of local){const [a,b]=pair(base);if(!near(a[1],b[1])||Math.abs(a[1]-y)>3||Math.abs(a[0]-b[0])<1||Math.abs(a[0]-b[0])>5)continue;
   const attached=(p)=>local.flatMap(l=>{if(l.id===base.id)return [];const [u,v]=pair(l);return eq(u,p)?[{id:l.id,p:v}]:eq(v,p)?[{id:l.id,p:u}]:[];});
   for(const l of attached(a))for(const r of attached(b))if(l.id!==r.id&&eq(l.p,r.p)&&(y-a[1])*(l.p[1]-a[1])<0&&near(l.p[0],(a[0]+b[0])/2,.05)&&Math.abs(l.p[1]-a[1])>=.5&&Math.abs(l.p[1]-a[1])<=4)hits.push({y:l.p[1],ids:[base.id,l.id,r.id]});
  }
  if(hits.length!==1)continue;const scale=doc.groups[e.group]?.scale;if(!(scale>0&&Number.isFinite(scale)))continue;
  marks.push({label:norm(e.text),text_id:id,marker_ids:hits[0].ids,y_paper:hits[0].y,scale,group:e.group,layer:e.layer});
 }
 const dims=doc.entities.flatMap((e,id)=>{if(e.type!=='CDataSunpou')return [];const l=e.dimensionLine,p=l?.p,t=norm(e.dimensionText?.text);if(!finite(p)||p.length!==4||!near(p[0],p[2])||!/^\d+(?:,\d{3})*(?:\.\d+)?$/.test(t))return [];const s=doc.groups[l.group]?.scale,v=Number(t.replace(/,/g,''));if(!(s>0&&v>0)||Math.abs(Math.abs(p[3]-p[1])*s-v)>1)return [];return [{id,group:l.group,layer:l.layer,scale:s,ys:[p[1],p[3]].sort((a,b)=>a-b),value_mm:v}];});
 const required=labels.slice(0,6);if(required.some(k=>marks.filter(m=>m.label===k).length!==1))return {status:'missing_or_ambiguous_markers',marks};
 const chain=required.map(k=>marks.find(m=>m.label===k)),gl=chain[0];if(chain.some(m=>m.group!==gl.group||m.layer!==gl.layer||m.scale!==gl.scale)||chain.some((m,i)=>i&&m.y_paper<=chain[i-1].y_paper))return {status:'inconsistent_markers',marks};
 const match=(a,b)=>dims.filter(d=>d.group===gl.group&&d.layer===gl.layer&&d.scale===gl.scale&&near(d.ys[0],a.y_paper)&&near(d.ys[1],b.y_paper));
 const spans=chain.slice(1).map((b,i)=>({from:chain[i].label,to:b.label,mm:round((b.y_paper-chain[i].y_paper)*gl.scale),dimension_ids:match(chain[i],b).map(d=>d.id)}));
 const total=match(gl,chain.at(-1));if(spans.some(s=>!s.dimension_ids.length)||!total.length)return {status:'unverified_dimension_chain',marks,spans,total_dimension_ids:total.map(d=>d.id)};
 const levels=chain.map(m=>({...m,relative_mm:round((m.y_paper-gl.y_paper)*gl.scale)}));
 const avg=marks.filter(m=>m.label==='平均地盤面'&&m.group===gl.group&&m.layer===gl.layer&&m.scale===gl.scale&&m.y_paper<gl.y_paper);let average_ground=null;if(avg.length===1&&match(avg[0],gl).length)average_ground={...avg[0],relative_mm:round((avg[0].y_paper-gl.y_paper)*gl.scale),dimension_ids:match(avg[0],gl).map(d=>d.id)};
 return {status:'corroborated_candidate',levels,spans,total_dimension_ids:total.map(d=>d.id),average_ground,note:'Relative to design GL, not local terrain. Repeated sheets may share copied annotation; no roof or wall selection.'};
}
export function analyze(bytes){const doc=parseJww(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength));return {sha256:createHash('sha256').update(bytes).digest('hex'),count:doc.count,regions:horizontalRegions(doc),vertical:levelEvidence(doc)};}

// Reuse already parsed drawings and retain per-file provenance. A match is
// annotation agreement, not independent surveying or model geometry.
export function verticalSheetEvidence(files){
 const entries=files.map(f=>({drawing:f.name,sha256:f.hash,regions:horizontalRegions(f.doc),vertical:levelEvidence(f.doc)}));
 const good=entries.filter(e=>e.vertical.status==='corroborated_candidate');
 const values=good.map(e=>e.vertical.levels.map(l=>[l.label,l.relative_mm]));
 const agreement=good.length<2?'insufficient':values.every(v=>JSON.stringify(v)===JSON.stringify(values[0]))?'matching_annotations':'conflicting_annotations';
 const grounds=good.filter(e=>e.vertical.average_ground).map(e=>e.vertical.average_ground.relative_mm);
 return {schema:'vertical-sheet-evidence/1',entries,agreement,average_ground_agreement:grounds.length<2?'insufficient':grounds.every(v=>v===grounds[0])?'matching_annotations':'conflicting_annotations',warning:'位置分離と注記の照合のみ。複製注記の可能性あり。平均地盤面と設計GLを区別。'};
}
