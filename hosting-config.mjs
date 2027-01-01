// Deployment addresses are explicit, never derived from request headers.
const legacyPublic='https://nextnearby.onrender.com';
const legacyOwner='https://nextnearby-traffic.onrender.com';
function origin(value,allowed,label){
 if(!allowed.includes(value))throw Error('Invalid '+label);
 return value;
}
export function hosting(env=process.env){
 const publicOrigin=origin(env.NN_PUBLIC_ORIGIN||legacyPublic,[legacyPublic,'https://explorenextnearby.com'],'public origin');
 const ownerOrigin=origin(env.NN_OWNER_ORIGIN||legacyOwner,[legacyOwner,'https://owner.explorenextnearby.com','https://early-olivedrab-koala-24.hostingersite.com'],'owner origin');
 const reportOrigin=publicOrigin===legacyPublic?legacyPublic:'https://www.explorenextnearby.com';
 return Object.freeze({publicOrigin,reportOrigin,ownerOrigin,googleCallback:ownerOrigin+'/google/callback',publicOrigins:publicOrigin===legacyPublic?[legacyPublic,'https://thecodechronicle.github.io']:[publicOrigin,'https://www.explorenextnearby.com']});
}
