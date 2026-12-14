// Place beside the existing v0.2.6+ geometry_engine and vertical_sheet_evidence modules.
import fs from 'node:fs';import {createHash} from 'node:crypto';
import {parseJww} from './geometry_engine.mjs';
import {horizontalRegions,levelEvidence} from './vertical_sheet_evidence.mjs';
const [input,output]=process.argv.slice(2);if(!input||!output)throw Error('usage: node export_elevation.mjs input.jww output.json');
const b=fs.readFileSync(input),d=parseJww(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength));
const regions=horizontalRegions(d),vertical=levelEvidence(d);if(regions.status!=='horizontal_candidate'||vertical.status!=='corroborated_candidate')throw Error('unverified region or datum');
fs.writeFileSync(output,JSON.stringify({sha256:createHash('sha256').update(b).digest('hex'),rows:d.entities.map((e,id)=>({...e,id,scale:d.groups[e.group].scale})),regions,vertical}),{flag:'wx'});
