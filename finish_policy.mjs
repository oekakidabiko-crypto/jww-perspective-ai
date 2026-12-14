// Shared deterministic approximation. No material catalog lookup or AI API.
// User-provided fields are retained independently from what the renderer can display.
const finishPalette=Object.freeze({'白':'#f1f0e9','白色':'#f1f0e9','黒':'#30343a','黒色':'#30343a','グレー':'#92999e','灰色':'#92999e','濃いグレー':'#51565b','ダークグレー':'#51565b','ライトグレー':'#c2c5c7','茶色':'#967b61','ブラウン':'#967b61','ベージュ':'#d2c1a5','アイボリー':'#eee7d1','紺':'#35475b','ネイビー':'#35475b','青':'#486f97','緑':'#5e7962','赤':'#a34e46','木目':'#b89b76'});
const normFinish=v=>String(v??'').normalize('NFKC').trim();
function finishTargets(model,r){
 const [id,,position,name]=r.values.map(normFinish),fs=model.faces;
 let candidates=fs.filter(f=>f.part_id===id);
 if(candidates.length)return candidates;
 if(/^EXT-WALL-[SENW]$/.test(id)&&(name==='外壁'||(r.simple&&!name))){
  const side=id.at(-1),idx={S:0,E:1,N:2,W:3}[side];return fs.filter(f=>f.finish==='wall'&&(f.part_id==='wall-'+side||f.part_id==='wall-'+idx));
 }
 if(!r.simple||r.explicit_id===true||!/^simple-row-\d+$/.test(id))return [];
 // Never turn a room-specific specification into an all-room/global assignment.
 const side={'南':'S','東':'E','北':'N','西':'W'};
 const label=name.replace(/\s+/g,'');const match=label.match(/^([南東北西])(?:面)?外壁$/);
 const pos=position.match(/^([南東北西])(?:面)?$/);
 if(match&&position&&(!pos||pos[1]!==match[1]))return [];
 if((label==='外壁'&&pos)||match){const s=side[(match||pos)[1]],i={S:0,E:1,N:2,W:3}[s];return fs.filter(f=>f.finish==='wall'&&["wall-"+s,"wall-"+i].includes(f.part_id));}
 if(position||r.values[1])return [];
 const types={'外壁':'wall','屋根':'roof','室内床':'room_floor','天井':'ceiling','間仕切り':'partition','外部建具':'door','窓ガラス':'glass'};
 return Object.hasOwn(types,label)?fs.filter(f=>f.finish===types[label]):[];
}
export function applyFinishRows(model,rows){
 const m=JSON.parse(JSON.stringify(model)),applied=[],held=[],details=[],used=new Set();
 const jobs=[];
 for(const r of rows){const [id,,position,name,material,maker,product,sku,color]=r.values;const requested={part_id:id,position,name,material,maker,product,sku,color,confirmed_status:r.values[15]||'未記入',sheet:r.sheet,row:r.row};if(![material,maker,product,sku,color].some(v=>normFinish(v)))continue;jobs.push({r,requested,candidates:finishTargets(m,r)});}
 // Overlap is ambiguous even if the input order changes. Don't silently choose a row.
 const counts=new Map();for(const j of jobs)for(const f of j.candidates)counts.set(f.id,(counts.get(f.id)||0)+1);
 for(const {r,requested,candidates} of jobs){const {part_id:id,color,material,maker,product,sku}=requested;
  const label=r.simple?normFinish(requested.name||id):id;const rowLabel='行'+r.row+' '+label;
  if(!candidates.length||candidates.some(f=>counts.get(f.id)>1)){const reason=candidates.length?'指定部位が重複':'対応部位が特定できない';held.push(id);details.push({id,row:r.row,part:label,state:'unmatched',reason,requested,face_ids:candidates.map(f=>f.id)});continue;}
  const c0=normFinish(color),hex=/^#[a-fA-F0-9]{6}$/.test(c0)?c0.toLowerCase():null,near=Object.hasOwn(finishPalette,c0)?finishPalette[c0]:null;
  const c=hex||near,materialRequested=[material,maker,product,sku].some(v=>normFinish(v));const state=hex&&!materialRequested?'specified_rgb':c?'approximate':'default';
  const reason=state==='specified_rgb'?'指定RGB反映（材質・柄未確定）':state==='approximate'?(hex?'指定RGB反映・建材未確認（仮仕上げ）':'色名の近似色・仮仕上げ（正式色/柄未確認）'):'色・柄未確認、モデル既定色で仮仕上げ（AI推定未実施）';
  for(const f of candidates){used.add(f.id);f.finish_spec={...requested,rendered_color:c||f.color,finish_state:state,reason};if(c)f.color=c;f.status=(f.status?f.status+'／':'')+'仕上表 '+rowLabel+'：'+reason;}
  applied.push({id,count:candidates.length,color:c??null,state});details.push({id,row:r.row,part:label,state,reason,requested,rendered_colors:[...new Set(candidates.map(f=>f.color))],face_ids:candidates.map(f=>f.id)});
 }
 const unspecified=[...new Set(m.faces.filter(f=>!used.has(f.id)).map(f=>f.part_id||f.finish||f.name))];return {model:m,applied,held,details,unspecified};
}
