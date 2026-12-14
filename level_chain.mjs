// Evidence only: connect labelled vertical dimension segments to an already
// supported GL-to-maximum-height datum. Never converts labels to geometry.
const norm=s=>String(s??'').normalize('NFKC').trim().replace(/^[▽▼△▲]\s*/,'');
const eq=(a,b,t=.02)=>Math.abs(a-b)<=t;
const finite=p=>Array.isArray(p)&&p.length>=4&&p.slice(0,4).every(Number.isFinite);
const near=(x,a,b,t=.05)=>x>=Math.min(a,b)-t&&x<=Math.max(a,b)+t;
function records(doc){return doc.entities.flatMap((e,id)=>finite(e.p)?[{...e,id}]:[])}
function textLabels(es){return es.filter(e=>e.type==='CDataMoji'&&eq(e.p[1],e.p[3],.1)).map(e=>({id:e.id,group:e.group,layer:e.layer,x:(e.p[0]+e.p[2])/2,y:e.p[1],text:norm(e.text)}));}
const rounded=n=>+n.toFixed(3);
export function levelChainEvidence(doc,anchorReport){
 const reject=(status,reason)=>({status,reason,candidates:[]});
 if(anchorReport?.status!=='candidate'||anchorReport.candidates?.length!==1)return reject('unsupported','GL最高高アンカーが一意でない');
 const anchor=anchorReport.candidates[0],es=records(doc),scale=anchor.scale,lines=es.filter(e=>e.type==='CDataSen'&&e.group===anchor.group),labels=textLabels(es).filter(e=>e.group===anchor.group),base=doc.entities[anchor.dimension_line_id],topLabel=labels.find(e=>e.id===anchor.top_label_id),baseLabel=labels.find(e=>e.id===anchor.base_label_id);
 if(!base||!topLabel||!baseLabel||!finite(base.p)||!Number.isFinite(scale)||scale<=0)return reject('unsupported','アンカー根拠欠損');
 const [x,y,X,Y]=base.p,lo=Math.min(y,Y),hi=Math.max(y,Y),offset=(topLabel.y-hi+baseLabel.y-lo)/2,segments=[];
 const dims=es.filter(e=>e.type==='CDataMoji'&&e.group===anchor.group&&e.layer===base.layer&&Math.abs(e.p[0]-e.p[2])<=.02&&Math.abs(e.p[1]-e.p[3])>.1&&/^(?:\d{1,3}(?:,\d{3})+|\d+)$/.test(norm(e.text))).map(e=>({...e,value:Number(norm(e.text).replaceAll(',',''))})).filter(e=>e.value>=50&&e.value<anchor.value_mm);
 if(dims.length>256)return reject('ambiguous','寸法候補上限');
 for(const e of lines){if(e.style!==1||e.layer!==base.layer||e.id===anchor.dimension_line_id)continue;let [a,b,A,B]=e.p,L=Math.min(b,B),H=Math.max(b,B);if(!eq(a,A,.01)||Math.abs(a-x)>30||L<lo-.02||H>hi+.02||H-L<.1)continue;let match=dims.filter(d=>Math.abs((d.p[0]+d.p[2])/2-a)<=3&&Math.abs((d.p[1]+d.p[3])/2-(L+H)/2)<=3&&Math.abs((H-L)*scale-d.value)<=Math.min(10,d.value*.02));if(match.length===1)segments.push({id:e.id,label_id:match[0].id,value_mm:match[0].value,x:a,lo:L,hi:H});}
 if(segments.length>256)return reject('ambiguous','寸法線候補上限');
 let paths=[],steps=0;
 function walk(path,at,axis){if(++steps>10000)return;if(eq(at,hi)){if(path.length>=2&&Math.abs(path.reduce((s,e)=>s+e.value_mm,0)-anchor.value_mm)<=1)paths.push(path);return;}if(path.length>=12)return;for(const e of segments)if(eq(e.x,axis)&&eq(e.lo,at)&&e.hi>at+.02&&!path.some(v=>v.id===e.id||v.label_id===e.label_id))walk([...path,e],e.hi,axis);}
 for(const e of segments.filter(e=>eq(e.lo,lo)))walk([e],e.hi,e.x);
 if(steps>10000||paths.length!==1)return reject(paths.length?'ambiguous':'unsupported',paths.length?'連続寸法列が複数':'連続寸法列未照合');
 let path=paths[0],axis=path[0].x;const levels=[];let cumulative=0;
 const levelName=t=>/^(?:軒高\(水下\)|水下軒高)$/.test(t)?'low_eave':/^(?:軒高\(水上\)|水上軒高)$/.test(t)?'high_eave':/^(?:FL|床高)$/i.test(t)?'floor':null;
 for(let i=0;i<path.length;i++){
  let e=path[i];cumulative+=e.value_mm;let y=e.hi;
  if(i===path.length-1){levels.push({field:'maximum_height',value_mm:cumulative,measured_mm:rounded((y-lo)*scale),label_id:anchor.top_label_id,witness_id:anchor.top_witness_id});continue;}
  const named=labels.filter(l=>levelName(l.text)&&Math.abs(l.y-y-offset)<=.5&&Math.abs(l.x-axis)<=100);
  const supported=named.flatMap(l=>lines.filter(w=>{const [a,b,A,B]=w.p;return eq(b,B,.01)&&eq(b,y,.05)&&near(axis,a,A)&&near(l.x,a,A)&&Math.abs(A-a)>1;}).map(w=>({field:levelName(l.text),value_mm:cumulative,measured_mm:rounded((y-lo)*scale),label_id:l.id,witness_id:w.id})));
  levels.push(supported.length===1?supported[0]:{field:'unnamed_level',value_mm:cumulative,measured_mm:rounded((y-lo)*scale),status:supported.length?'ambiguous':'unnamed'});
 }
 return {status:'candidate',note:'GLからの連続寸法。軒高と屋根仕上げ線の対応・向きは未確定。名称未照合の段は床高と断定しない。',candidates:[{group:anchor.group,scale,base_witness_id:anchor.base_witness_id,maximum_dimension_id:anchor.dimension_line_id,segments:path.map(e=>({line_id:e.id,label_id:e.label_id,value_mm:e.value_mm})),levels}]};
}
// Identify GL from a same-scale label and a long horizontal line within the
// same vertical region, retaining group IDs; this is a coordinate datum, not
// a licence to merge groups or treat nearby lines as building edges.
export function elevationDatumEvidence(doc,region,heights=[]){
 const es=records(doc),scale=region.scale,lo=region.paper_y_min,hi=region.paper_y_max??Infinity;
 if(!Number.isFinite(scale)||scale<=0||!Number.isFinite(lo))return {status:'unsupported',candidates:[]};
 const same=e=>doc.groups[e.group]?.scale===scale&&Math.min(e.p[1],e.p[3])>=lo&&Math.max(e.p[1],e.p[3])<hi;
 const lines=es.filter(e=>e.type==='CDataSen'&&same(e)),labs=textLabels(es.filter(same)).filter(e=>/^GL$/i.test(e.text));
 const pairs=[];for(const e of lines){let [a,b,A,B]=e.p;if(e.style!==1||!eq(b,B,.01)||Math.abs(A-a)*scale<8000)continue;const ids=labs.filter(l=>Math.abs(l.y-b)*scale<=100&&near(l.x,a,A)).map(l=>({id:l.id,group:l.group}));if(ids.length)pairs.push({line_id:e.id,group:e.group,layer:e.layer,paper_y:b,label_ids:ids});}
 if(pairs.length!==1)return {status:pairs.length?'ambiguous':'unsupported',candidates:pairs.slice(0,32)};
 const datum=pairs[0],targets=heights.filter(v=>Number.isFinite(v)&&v>1000),nearHeight=[];
 for(const e of lines){let [a,b,A,B]=e.p;if(e.style!==1||Math.abs(A-a)*scale<2000)continue;const h=[(b-datum.paper_y)*scale,(B-datum.paper_y)*scale];if(h.some(v=>v<Math.min(...targets)-150||v>Math.max(...targets)+150)||!h.some(v=>targets.some(t=>Math.abs(t-v)<=150)))continue;nearHeight.push({line_id:e.id,group:e.group,layer:e.layer,endpoint_heights_mm:h.map(rounded),horizontal_span_mm:rounded(Math.abs(A-a)*scale)});}
 return {status:'candidate',datum,candidate_segments:nearHeight.sort((a,b)=>b.horizontal_span_mm-a.horizontal_span_mm).slice(0,100),total_candidate_segments:nearHeight.length,note:'同縮尺のGL注記と長水平線の位置照合。近傍線は屋根・軒・寸法補助線等の候補で用途未確定。'};
}

// Candidate two-sided roof profile from meeting long sloping segments. Source
// sheet coordinates are compared in mm, not inferred from group/layer names.
export function roofProfileEvidence(doc,region,datumReport,wallSpan,maximum){
 if(datumReport?.status!=='candidate'||!Number.isFinite(wallSpan)||wallSpan<1000||!Number.isFinite(maximum)||maximum<1000)return {status:'unsupported',candidates:[]};
 const scale=region.scale,lo=region.paper_y_min,hi=region.paper_y_max??Infinity,gy=datumReport.datum.paper_y;
 const lines=records(doc).filter(e=>e.type==='CDataSen'&&e.style===1&&doc.groups[e.group]?.scale===scale&&Math.min(e.p[1],e.p[3])>=lo&&Math.max(e.p[1],e.p[3])<hi).flatMap(e=>{const [a,b,A,B]=e.p;let high=b>B?[a,b]:[A,B],low=b>B?[A,B]:[a,b],run=Math.abs(high[0]-low[0])*scale,rise=(high[1]-low[1])*scale,top=(high[1]-gy)*scale;if(run<wallSpan*.2||run>wallSpan*.85||rise/run<.005||rise/run>.5||Math.abs(top-maximum)>150)return [];return [{id:e.id,group:e.group,layer:e.layer,color:e.color,high,low,run,rise,top}];});
 if(lines.length>256)return {status:'ambiguous',reason:'屋根斜線候補上限',candidates:[]};
 let pairs=[];for(let i=0;i<lines.length;i++)for(let j=i+1;j<lines.length;j++){
  let a=lines[i],b=lines[j];if(a.group!==b.group||a.layer!==b.layer||a.color!==b.color||Math.sign(a.low[0]-a.high[0])===Math.sign(b.low[0]-b.high[0]))continue;
  if(Math.hypot(a.high[0]-b.high[0],a.high[1]-b.high[1])*scale>100)continue;
  let left=a.low[0]<b.low[0]?a:b,right=left===a?b:a,span=(right.low[0]-left.low[0])*scale;if(span<wallSpan*.95||span>wallSpan*1.1)continue;
  pairs.push({line_ids:[left.id,right.id],group:a.group,layer:a.layer,top_mm:rounded((a.top+b.top)/2),span_mm:rounded(span),ridge_fraction:rounded(((a.high[0]+b.high[0])/2-left.low[0])*scale/span),eaves_mm:[left,right].map(v=>rounded((v.low[1]-gy)*scale)),slopes_percent:[left,right].map(v=>rounded(100*v.rise/v.run))});
 }
 // Geometrically equivalent lines may be drawn multiple times. Keep all IDs
 // rather than silently selecting a material edge. Group only close profiles.
 const clustered=[];for(const p of pairs){let q=clustered.find(q=>Math.abs(q.top_mm-p.top_mm)<=20&&Math.abs(q.span_mm-p.span_mm)<=100&&Math.abs(q.ridge_fraction-p.ridge_fraction)<=.003&&q.eaves_mm.every((v,i)=>Math.abs(v-p.eaves_mm[i])<=20));if(q)q.source_pairs.push(p.line_ids);else clustered.push({...p,source_pairs:[p.line_ids]});}
 return {status:clustered.length===1?'candidate':clustered.length?'ambiguous':'unsupported',candidates:clustered.slice(0,32),note:'長斜線2本・棟近接・平面幅で絞った候補。仕上げ面の用途、庇、他立面との高さ差は未確定。'};
}

// GL offsets change absolute heights but cannot change ridge-to-eave rise or
// span. Opposite views may be mirrored; compare both orientations without
// choosing which source lines are the actual roof edges.
export function compareOppositeRoof(a,b,{heightTolerance=20,spanTolerance=100}={}){
 const valid=p=>p&&Number.isFinite(p.top_mm)&&Number.isFinite(p.span_mm)&&p.span_mm>0&&Array.isArray(p.eaves_mm)&&p.eaves_mm.length===2&&p.eaves_mm.every(v=>Number.isFinite(v)&&v<=p.top_mm);
 if(!valid(a)||!valid(b)||!Number.isFinite(heightTolerance)||heightTolerance<=0||!Number.isFinite(spanTolerance)||spanTolerance<=0)return {status:'unsupported'};
 const rises=p=>p.eaves_mm.map(v=>p.top_mm-v),A=rises(a),B=rises(b),span=Math.abs(a.span_mm-b.span_mm),top=a.top_mm-b.top_mm;
 const orientations=[false,true].map(mirror=>{const br=mirror?[...B].reverse():B,be=mirror?[...b.eaves_mm].reverse():b.eaves_mm;return {orientation:mirror?'mirrored':'as_drawn',rise_difference_mm:A.map((v,i)=>rounded(Math.abs(v-br[i]))),eave_offset_mm:a.eaves_mm.map((v,i)=>rounded(v-be[i])),max_rise_difference_mm:rounded(Math.max(...A.map((v,i)=>Math.abs(v-br[i]))))};});
 const possible=orientations.filter(o=>o.max_rise_difference_mm<=heightTolerance&&span<=spanTolerance);
 return {status:possible.length?'datum_shift_possible_not_verified':'datum_shift_alone_insufficient',top_offset_mm:rounded(top),span_difference_mm:rounded(span),rise_mm:{first:A.map(rounded),second:B.map(rounded)},orientations,tolerances_mm:{rise:heightTolerance,span:spanTolerance},note:'候補線同士の比較。GL差のみでは説明できない場合は屋根・庇・部材用途・尺度を原図照合。可能でも同一屋根とは確定しない。'};
}
