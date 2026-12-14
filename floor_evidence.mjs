// Evidence only; no footprint or height is inferred from axis labels.
import {createHash} from 'node:crypto';
import {parseJww} from './geometry_engine.mjs';
const norm=s=>String(s).normalize('NFKC').replace(/\s+/g,'');
const median=a=>{a=[...a].sort((x,y)=>x-y);return a.length%2?a[(a.length-1)/2]:(a[a.length/2-1]+a[a.length/2])/2};
const hash=b=>createHash('sha256').update(b).digest('hex');
// Detached numeric text is only a dimension candidate when a unique aligned
// line and perpendicular witness lines at BOTH endpoints corroborate it.
export function detachedDimensions(d,groupLayers){
 const out=[], byLayer=new Map();for(const [id,e] of d.entities.entries()){if(e.type!=='CDataSen')continue;const key=`${e.group}/${e.layer}`;if(!byLayer.has(key))byLayer.set(key,[]);byLayer.get(key).push({id,p:e.p});}
 for(const [id,e] of d.entities.entries()){
  if(e.type!=='CDataMoji'||!groupLayers.has(`${e.group}/${e.layer}`))continue;
  const t=norm(e.text);if(!/^\d+(?:,\d{3})*(?:\.\d+)?$/.test(t))continue;
  const value=Number(t.replace(/,/g,'')),scale=d.groups[e.group].scale;if(!(value>0&&Number.isFinite(value)&&scale>0&&Number.isFinite(scale)))continue;
  const p=e.p,c=[(p[0]+p[2])/2,(p[1]+p[3])/2],axis=Math.abs(p[2]-p[0])>=Math.abs(p[3]-p[1])?0:1,other=1-axis;
  if(Math.abs(p[other+2]-p[other])>0.05)continue;
  const lines=byLayer.get(`${e.group}/${e.layer}`)??[];
  const hits=lines.filter(l=>Math.abs(l.p[other+2]-l.p[other])<=0.05&&Math.abs(Math.hypot(l.p[2]-l.p[0],l.p[3]-l.p[1])*scale-value)<=1.000001&&Math.abs((l.p[axis]+l.p[axis+2])/2-c[axis])<=1.5&&Math.abs((l.p[other]+l.p[other+2])/2-c[other])<=1.5);
  if(hits.length!==1)continue;const l=hits[0];const witness=[0,2].map(k=>lines.filter(w=>w.id!==l.id&&Math.abs(w.p[axis+2]-w.p[axis])<=0.05&&Math.abs(w.p[axis]-l.p[k+axis])<=0.05&&Math.abs(w.p[other+2]-w.p[other])>=1&&Math.min(w.p[other],w.p[other+2])-0.05<=l.p[k+other]&&Math.max(w.p[other],w.p[other+2])+0.05>=l.p[k+other]).map(w=>w.id));
  if(witness.some(w=>!w.length))continue;
  out.push({text_id:id,line_id:l.id,witness_ids:witness,value_mm:value,length_mm:Math.hypot(l.p[2]-l.p[0],l.p[3]-l.p[1])*scale,axis,span_mm:[l.p[axis]*scale,l.p[axis+2]*scale].sort((a,b)=>a-b),line_mm:l.p.map(x=>x*scale),status:'dimension_candidate_not_envelope'});
 }return out;
}
export function extractEvidence(bytes){
 const d=parseJww(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength));
 return evidenceFromDoc(d,hash(bytes));
}
export function evidenceFromDoc(d,sha){
 const axes=[], ambiguous=[], dimensions=[], floorTitles=[];
 const circles=new Map();for(const [id,e] of d.entities.entries()){if(e.type!=='CDataEnko'||e.full!==1||e.p[2]<2||e.p[2]>10||Math.abs(e.p[6]-1)>=1e-6)continue;const key=`${e.group}/${e.layer}`;if(!circles.has(key))circles.set(key,[]);circles.get(key).push({id,e});}
 for(const [id,e] of d.entities.entries()){
  if(e.type==='CDataMoji'){
   const label=norm(e.text),f=label.match(/^([1-9]\d*)階平面図$/);if(f)floorTitles.push({id,floor:+f[1]});
   if(!/^[XY]\d{1,3}$/.test(label))continue;
   const scale=d.groups[e.group].scale;if(!(scale>0&&Number.isFinite(scale)))continue;
   const center=[(e.p[0]+e.p[2])/2,(e.p[1]+e.p[3])/2];
   const hits=(circles.get(`${e.group}/${e.layer}`)??[]).flatMap(({id:j,e:a})=>Math.hypot(a.p[0]-center[0],a.p[1]-center[1])<=a.p[2]*0.85?[{id:j,xy:a.p.slice(0,2).map(x=>x*scale),radius_paper_mm:a.p[2]}]:[]);
   if(hits.length!==1){ambiguous.push({label,text_id:id,reason:'circle candidate count '+hits.length});continue;}
   axes.push({label,text_id:id,circle_id:hits[0].id,xy_mm:hits[0].xy,group:e.group,layer:e.layer,scale});
  }else if(e.type==='CDataSunpou'){
   const line=e.dimensionLine,scale=d.groups[line.group].scale,txt=norm(e.dimensionText.text),numeric=/^\d+(?:,\d{3})*(?:\.\d+)?$/.test(txt),value=numeric?Number(txt.replace(/,/g,'')):null;
   const p=line.p.map(x=>x*scale),length=Math.hypot(p[2]-p[0],p[3]-p[1]),error=value===null?null:length-value;
   dimensions.push({id,text:txt,value_mm:value,length_mm:length,error_mm:error,group:line.group,layer:line.layer,scale,line_mm:p,witness_mm:e.witnessLines.map(w=>w.p.map(x=>x*d.groups[w.group].scale)),status:[e.dimensionText,...e.witnessLines,...e.dimensionPoints].some(w=>d.groups[w.group]?.scale!==scale)?'mixed_scale_review':value===null?'non_numeric':Math.abs(error)<=1.000001?'matches_1mm':Math.abs(error)<=5.000001?'review_5mm':'mismatch'});
  }
 }
 const unique=axes.filter(a=>axes.filter(b=>b.label===a.label).length===1);for(const a of axes)if(!unique.includes(a))ambiguous.push({label:a.label,text_id:a.text_id,reason:'duplicate label'});
 return {sha256:sha,count:d.count,remaining:d.remaining,floorTitles,axes:unique,ambiguous,dimensions,detached_dimensions:detachedDimensions(d,new Set([...axes.map(a=>`${a.group}/${a.layer}`),...dimensions.map(a=>`${a.group}/${a.layer}`)]))};
}
export function register(ref,target,{tolerance_mm=1,review_mm=15}={}){
 if(!Number.isFinite(tolerance_mm)||!Number.isFinite(review_mm)||tolerance_mm<=0||review_mm<tolerance_mm)throw Error('invalid tolerance');
 const pairs=ref.axes.flatMap(a=>{const h=target.axes.filter(b=>a.label===b.label);if(h.length!==1||ref.axes.filter(b=>b.label===a.label).length!==1)return [];const b=h[0],k=a.label[0]==='X'?0:1;return [{label:a.label,axis:k,delta_mm:a.xy_mm[k]-b.xy_mm[k],ref_ids:[a.text_id,a.circle_id],target_ids:[b.text_id,b.circle_id]}]});
 const xs=pairs.filter(p=>p.axis===0),ys=pairs.filter(p=>p.axis===1);
 if(xs.length<2||ys.length<2)return {status:'insufficient_axes',pairs};
 // Median alone can average contradictory offsets when there are only two axes.
 // Require at least two agreeing anchors per direction and a strict majority if >=3.
 function solve(p){let delta=median(p.map(x=>x.delta_mm));let inliers=p.filter(x=>Math.abs(x.delta_mm-delta)<=tolerance_mm+1e-8);if(inliers.length<2||inliers.length<=p.length/2)return null;return median(inliers.map(x=>x.delta_mm));}
 const dx=solve(xs),dy=solve(ys);if(dx===null||dy===null)return {status:'inconsistent_axes',pairs};
 const offsets=[dx,dy],residuals=pairs.map(p=>({...p,residual_mm:p.delta_mm-offsets[p.axis]})),max=Math.max(...residuals.map(p=>Math.abs(p.residual_mm)));
 return {status:max>review_mm?'blocked_large_residual':max>tolerance_mm?'candidate_review':'candidate_aligned',offset_mm:offsets,max_residual_mm:max,residuals,warning:'Translation only. Rotation, grid geometry, semantic interpretation, and building envelope not verified.'};
}

// A translation is not permission to transform geometry. Independently compare
// dimension intervals on each axis; ambiguous matches are retained, not selected.
export function compareSpans(ref,target,registration,tolerance=1){
 if(!['candidate_aligned','candidate_review'].includes(registration.status))return {status:'not_compared',matches:[],ambiguous:[]};
 const matches=[],ambiguous=[];const seen=new Set();
 for(const a of ref.detached_dimensions??[]){
  const key=`${a.axis}/${a.value_mm}/${a.span_mm.map(v=>Math.round(v/tolerance)).join('/')}`;
  if(seen.has(key))continue;seen.add(key);
  const candidates=(target.detached_dimensions??[]).filter(b=>b.axis===a.axis&&Math.abs(b.value_mm-a.value_mm)<=tolerance&&b.span_mm.every((v,i)=>Math.abs(v+registration.offset_mm[b.axis]-a.span_mm[i])<=tolerance));
  if(!candidates.length)continue;
  const refs=(ref.detached_dimensions??[]).filter(b=>b.axis===a.axis&&Math.abs(b.value_mm-a.value_mm)<=tolerance&&b.span_mm.every((v,i)=>Math.abs(v-a.span_mm[i])<=tolerance));
  const entry={axis:a.axis,value_mm:a.value_mm,ref_text_id:a.text_id,ref_line_id:a.line_id,ref_span_mm:a.span_mm,ref_candidates:refs.map(b=>({text_id:b.text_id,line_id:b.line_id})),target_candidates:candidates.map(b=>({text_id:b.text_id,line_id:b.line_id,aligned_span_mm:b.span_mm.map(v=>v+registration.offset_mm[b.axis])}))};
  if(candidates.length===1&&refs.length===1)matches.push(entry);else ambiguous.push(entry);
 }
 const axes=[...new Set(matches.map(m=>m.axis))];return {status:axes.length===2?'two_axis_span_support':axes.length?'one_axis_span_support':'no_unique_span_support',matches,ambiguous,note:'寸法区間の一致のみ。外周・回転・階高・同一物件は未確定。'};
}
export function floorEvidence(files){
 const entries=files.map(f=>({name:f.name,...evidenceFromDoc(f.doc,f.hash)}));
 const counts=new Map(),usable=[];
 for(const e of entries){const floors=[...new Set(e.floorTitles.map(t=>t.floor))];if(floors.length!==1)continue;const floor=floors[0];counts.set(floor,(counts.get(floor)||0)+1);usable.push({...e,floor});}
 const distinct=usable.filter(e=>counts.get(e.floor)===1).sort((a,b)=>a.floor-b.floor);
 const registrations=distinct.slice(1).map(e=>{const ref=distinct[0],r=register(ref,e);return {reference:ref.name,reference_floor:ref.floor,target:e.name,target_floor:e.floor,...r,span_comparison:compareSpans(ref,e,r)};});
 return {schema:'jww-floor-evidence/1',purpose:'階別通り芯・寸法照合の候補。原図を移動せず、モデルには反映しない。',entries,registrations,duplicate_floor_titles:[...counts].filter(([k,v])=>v>1),ambiguous_floor_drawings:entries.filter(e=>new Set(e.floorTitles.map(t=>t.floor)).size>1).map(e=>e.name)};
}
