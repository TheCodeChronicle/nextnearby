// Public registry values only. A reported location or stage is not proof of opening.
const clean=(value,max=180)=>typeof value==='string'?value.replace(/\s+/g,' ').trim().slice(0,max):'';
function parts(evidence){
 const location=clean(evidence?.location),center=clean(evidence?.center);
 return {location,center};
}
export function businessSearchDescription({label,place,state,evidence}){
 const {location,center}=parts(evidence);
 const start=clean(label,100)+' in '+clean(place,70)+', NC: '+clean(state,110)+'.';
 const detail=location?' Reported location: '+location+'.':center?' Reported center: '+center+'.':'';
 const combined=start+detail;
 return combined.length<=200?combined:combined.slice(0,197).replace(/\s+\S*$/,'')+'…';
}
export function businessLocationContext(evidence,esc){
 const {location,center}=parts(evidence);
 if(!location&&!center)return '';
 return '<p class="nn-discovery-note">'+(location?'<strong>Reported location:</strong> '+esc(location):'')+(location&&center?' · ':'')+(center?'<strong>Reported shopping center:</strong> '+esc(center):'')+'</p>';
}
