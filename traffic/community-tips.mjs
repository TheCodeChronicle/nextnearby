import {hosting} from '../hosting-config.mjs';
import {createHash} from 'node:crypto';
export const tipKinds=['announcement','opening','closure','construction','replacement','correction','event','offer'];
export function normalizeTip(raw,towns){
 if(!raw||typeof raw!=='object'||Array.isArray(raw)||Object.keys(raw).some(k=>!['town','kind','subject','source','website'].includes(k))||raw.website)return null;
 if(typeof raw.town!=='string'||!Object.hasOwn(towns,raw.town)||!tipKinds.includes(raw.kind)||typeof raw.subject!=='string'||typeof raw.source!=='string')return null;
 if(/[\u0000-\u001f\u007f]/.test(raw.subject.replace(/[\t\n\r]/g,' '))||/[\u0000-\u0020\u007f]/.test(raw.source.trim()))return null;
 const subject=raw.subject.trim().replace(/\s+/g,' ');
 if(!subject||subject.length>160||/[<>\u0000-\u001f]/.test(subject)||/@|\b\d{3}[-. ]\d{3}[-. ]\d{4}\b/.test(subject)||raw.source.length>1000)return null;
 let u;try{u=new URL(raw.source);if(u.protocol!=='https:'||u.username||u.password||!u.hostname.includes('.')||u.hostname==='localhost'||/^\d+(?:\.\d+){3}$/.test(u.hostname))return null}catch{return null}
 // Keep URLs as text for manual review. Never fetch submitted URLs.
 if(u.port&&u.port!=='443')return null;
 if(/(?:^|\.)(?:localhost|local|internal|invalid|test)$/.test(u.hostname.toLowerCase()))return null;
 // Reject links with obvious credential parameters; never access submitted URLs.
 for(const name of u.searchParams.keys())if(/^(?:access_token|refresh_token|token|password|secret|api_key|apikey|signature|authorization)$/i.test(name))return null;
 // Remove only known marketing tags; keep parameters that identify the evidence.
 for(const name of [...u.searchParams.keys()])if(/^(?:utm_(?:source|medium|campaign|term|content|id)|fbclid|gclid|msclkid)$/i.test(name))u.searchParams.delete(name);
 u.hash='';const source=u.href;
 if(source.length>1000)return null;
 const fingerprint=createHash('sha256').update(JSON.stringify([raw.town,raw.kind,subject.toLowerCase(),source])).digest('hex');
 return {town:raw.town,kind:raw.kind,subject,source,fingerprint};
}
export async function boundedJson(req,max=4096){
 let size=0,chunks=[];for await(const part of req){size+=part.length;if(size<=max)chunks.push(part)}
 if(size>max)return null;try{return JSON.parse(Buffer.concat(chunks).toString('utf8'))}catch{return null}
}
export function validDecision(x){return !!(x&&typeof x.id==='string'&&/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/.test(x.id)&&['reviewed','rejected'].includes(x.status)&&Object.keys(x).length===2)}

export const observationCounties={'wake-county':'Wake County','lee-county':'Lee County','durham-county':'Durham County','harnett-county':'Harnett County'};
// Only accept 160 x 120 raw RGB pixels. No file containers, metadata or executable formats.
export function observation(raw,towns,photos=false,day=new Date().toISOString().slice(0,10)){
 if(!raw||!Object.hasOwn(raw,'observation'))return normalizeTip(raw,towns);
 const {town,observation,route,photo_rgb}=raw;
 const labels={opening:'Looks open',construction:'Still under construction',closure:'Closed / Cancelled'};
 if(Object.keys(raw).some(k=>!['town','observation','route','photo_rgb'].includes(k))||
    typeof observation!=='string'||!Object.hasOwn(labels,observation)||typeof route!=='string'||
    !/^\/(businesses|project|developments)\/[a-z0-9-]{1,120}\/$/.test(route))return null;
 if(photo_rgb!==undefined&&(!photos||typeof photo_rgb!=='string'||photo_rgb.length!==76800||!/^[A-Za-z0-9+/]+$/.test(photo_rgb)))return null;
 const tip=normalizeTip({town,kind:observation,subject:'Unverified sighting · '+labels[observation]+' · '+day,source:hosting().publicOrigin+route},{...towns,...observationCounties});
 if(tip&&photo_rgb)tip.photo_rgb=photo_rgb;
 return tip;
}
