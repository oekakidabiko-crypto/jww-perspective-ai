// Section-derived roof profile evidence, not a geometry generator.
// Require an annotated plan span, a dimension baseline, labelled GL and
// a connected pair of long slopes. Do not assume the line is a finish edge.
const norm=s=>String(s??'').normalize('NFKC').replace(/\s/g,'').replace(/^[▽▼△▲]/,'');
const rnd=x=>+x.toFixed(3);
export function sectionRoofEvidence(doc,spans,maximum){
 const reject=(status,reason,candidates=[])=>({status,reason,candidates});
 if(!Array.isArray(spans)||!spans.length||!spans.every(v=>Number.isFinite(v)&&v>=1000)||!Number.isFinite(maximum)||maximum<1000)return reject('unsupported','平面幅または最高高の根拠なし');
 const es=doc.entities.flatMap((e,id)=>Array.isArray(e.p)&&e.p.length===4&&e.p.every(Number.isFinite)&&doc.groups[e.group]?.scale>0?[{...e,id,scale:doc.groups[e.group].scale}]:[]);
 const lines=es.filter(e=>e.type==='CDataSen'),labels=es.filter(e=>e.type==='CDataMoji'&&Math.abs(e.p[1]-e.p[3])<=.02);
 const dims=labels.filter(e=>/^\d+(?:,\d{3})*$/.test(norm(e.text))&&spans.some(v=>Math.abs(v-Number(norm(e.text).replaceAll(',','')))<=10));
 if(dims.length>64)return reject('ambiguous','幅注記候補上限');
 const anchors=[];
 for(const d of dims){const v=Number(norm(d.text).replaceAll(',','')),s=d.scale,x=(d.p[0]+d.p[2])/2;
  const matches=lines.filter(l=>l.group===d.group&&l.layer===d.layer&&l.style===1&&Math.abs(l.p[1]-l.p[3])*s<=2&&Math.abs(Math.abs(l.p[0]-l.p[2])*s-v)<=10&&Math.abs((l.p[0]+l.p[2])/2-x)*s<=100&&Math.abs(l.p[1]-d.p[1])*s<=500);
  for(const l of matches){const lo=Math.min(l.p[0],l.p[2]),hi=Math.max(l.p[0],l.p[2]),y=l.p[1];
   const gl=lines.filter(g=>g.scale===s&&[1,6].includes(g.style)&&Math.abs(g.p[1]-g.p[3])*s<=2&&Math.min(g.p[0],g.p[2])<=lo&&Math.max(g.p[0],g.p[2])>=hi&&(y-g.p[1])*s>=maximum&&(y-g.p[1])*s<=maximum+6000).flatMap(g=>{const ids=labels.filter(t=>t.scale===s&&/^GL$/i.test(norm(t.text))&&Math.abs(t.p[1]-g.p[1])*s<=100&&(t.p[0]+t.p[2])/2>=Math.min(g.p[0],g.p[2])&&(t.p[0]+t.p[2])/2<=Math.max(g.p[0],g.p[2])).map(t=>t.id);return ids.length?[{g,ids}]:[]});
   if(gl.length!==1)continue;anchors.push({d,l,v,s,lo,hi,y,gl:gl[0]});
  }
 }
 if(anchors.length>32)return reject('ambiguous','断面基準候補上限');
 const candidates=[];
 for(const a of anchors){const {s,lo,hi,v,gl}=a,gy=gl.g.p[1];const slopes=lines.flatMap(l=>{if(l.scale!==s||l.style!==1)return [];let [x,y,X,Y]=l.p,high=y>Y?[x,y]:[X,Y],low=y>Y?[X,Y]:[x,y],run=Math.abs(high[0]-low[0])*s,rise=(high[1]-low[1])*s,top=(high[1]-gy)*s;if(run<v*.2||run>v*.85||rise/run<.005||rise/run>.5||Math.abs(top-maximum)>150||high[0]<=lo||high[0]>=hi||low[0]<lo-v*.05/s||low[0]>hi+v*.05/s)return [];return [{l,high,low,run,rise,top}];});
 if(slopes.length>128)return reject('ambiguous','断面斜線候補上限');
 for(const L of slopes.filter(t=>t.low[0]<t.high[0]))for(const R of slopes.filter(t=>t.low[0]>t.high[0])){if(L.l.group!==R.l.group||L.l.layer!==R.l.layer||L.l.color!==R.l.color||Math.hypot(L.high[0]-R.high[0],L.high[1]-R.high[1])*s>10||Math.abs(L.low[0]-lo)*s>v*.05||Math.abs(R.low[0]-hi)*s>v*.05)continue;
 const profile={width_label_id:a.d.id,width_line_id:a.l.id,annotated_span_mm:v,gl_line_id:gl.g.id,gl_label_ids:gl.ids,roof_line_ids:[L.l.id,R.l.id],group:L.l.group,layer:L.l.layer,scale:s,top_mm:rnd((L.top+R.top)/2),span_mm:rnd((R.low[0]-L.low[0])*s),ridge_fraction:rnd(((L.high[0]+R.high[0])/2-L.low[0])/(R.low[0]-L.low[0])),eaves_mm:[L,R].map(t=>rnd((t.low[1]-gy)*s)),slopes_percent:[L,R].map(t=>rnd(t.rise/t.run*100)),highest_annotation_residual_mm:rnd((L.top+R.top)/2-maximum)};
 candidates.push(profile);if(candidates.length>32)return reject('ambiguous','断面屋根候補上限',candidates.slice(0,32));
 }
 }
 return {status:candidates.length===1?'candidate':candidates.length?'ambiguous':'unsupported',candidates,note:'断面の幅注記・寸法線・GL・接続斜線の照合。最高高との差を保持。仕上げ面・庇・立面との一致は未確定。'};
}
