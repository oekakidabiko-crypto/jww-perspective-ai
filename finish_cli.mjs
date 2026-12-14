import fs from 'node:fs';
import {applyFinishRows} from './finish_policy.mjs';
const [input,table,output]=process.argv.slice(2);
try{
 const raw=JSON.parse(fs.readFileSync(input,'utf8')),rows=JSON.parse(fs.readFileSync(table,'utf8'));
 if(!Array.isArray(rows)||rows.length>2000||rows.some(r=>!r||!Array.isArray(r.values)||r.values.length!==17||r.values.some(v=>v!==null&&typeof v!=='string')||!Number.isSafeInteger(r.row)))throw Error('仕上表中間行の形式不正');
 const m=raw.model??raw,r=applyFinishRows(m,rows);
 const warnings=[...(raw.project?.warnings??[]),...r.details.filter(d=>d.state!=='specified_rgb').map(d=>`仕上表 ${d.part}：${d.reason}`)];
 if(r.unspecified.length)warnings.push('未指定部位は仮仕上げを維持');
 const out=raw.model?{...raw,model:r.model,project:{...raw.project,warnings}}:{...r.model,project:{...raw.project,warnings}};
 out.finish_review={applied:r.applied,held:r.held,details:r.details,unspecified:r.unspecified};
 fs.writeFileSync(output,JSON.stringify(out),{flag:'wx'});console.log(JSON.stringify({applied:r.applied.length,held:r.held.length}));
}catch(e){console.error(e.message);process.exitCode=1}
