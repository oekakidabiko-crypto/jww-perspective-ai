// Existing v0.3.26 narrow CAD reader. Explicitly stop on unsupported data.
import {readFileSync,writeFileSync,statSync} from 'node:fs';
import {basename,extname} from 'node:path';
import {readDxf,parseJww,normalizeNativeJww,reconstructDxf,sha256,inspectNativeJww} from './project_core.mjs';
const args=process.argv.slice(2),inspect=args[0]==='--inspect';if(inspect)args.shift();const [out,...paths]=args;
try{
if(!out||!paths.length||paths.length>12)throw Error('使用法 node cad.mjs model.json 図面1 ...（12枚以下）');
const ext=extname(paths[0]).toLowerCase();if(!['.dxf','.jww'].includes(ext)||paths.some(p=>extname(p).toLowerCase()!==ext))throw Error('DXF/JWWの混在・他形式は未対応');
const names=paths.map(p=>basename(p).normalize('NFC').toLowerCase());if(new Set(names).size!==names.length)throw Error('同名資料');
const sizes=paths.map(p=>statSync(p).size);if(sizes.some(n=>n>4*1024*1024)||sizes.reduce((a,b)=>a+b,0)>12*1024*1024)throw Error('容量上限');
if(inspect&&ext!=='.jww')throw Error('資料診断は現版JWW専用');
const native=ext==='.jww'?paths.map(p=>{const b=readFileSync(p),doc=parseJww(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength));return {name:basename(p),doc,hash:sha256(b)}}):null;
if(inspect){const report=inspectNativeJww(native);writeFileSync(out,JSON.stringify(report),{flag:'wx'});console.log(JSON.stringify({status:report.generation.status,drawings:report.drawings.length}));}else{
const m=native?normalizeNativeJww(native):reconstructDxf(paths.map(p=>readDxf(new TextDecoder('utf-8',{fatal:true}).decode(readFileSync(p)),basename(p))));
if(!m.faces?.length)throw Error('形状なし');writeFileSync(out,JSON.stringify(m),{flag:'wx'});console.log(JSON.stringify({faces:m.faces.length,warnings:m.project?.warnings??[]}));
}}catch(e){console.error(e.message);process.exitCode=1;}
