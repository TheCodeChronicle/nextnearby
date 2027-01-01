// Explicit HTTPS origins; never derive trusted origins from incoming headers.
export function httpsOrigin(value, fallback) {
  const raw = value === undefined ? fallback : value;
  const url = new URL(raw);
  if (url.protocol !== 'https:' || url.username || url.password || url.pathname !== '/' || url.search || url.hash) throw new Error('Invalid hosting origin');
  return url.origin;
}
export const ownerOrigin = httpsOrigin(process.env.NN_OWNER_ORIGIN, 'https://nextnearby-traffic.onrender.com');
const production = 'https://explorenextnearby.com';
const hostingerOwner = ownerOrigin === 'https://early-olivedrab-koala-24.hostingersite.com';
export const publicOrigin = httpsOrigin(process.env.NN_PUBLIC_ORIGIN, hostingerOwner ? production : 'https://nextnearby.onrender.com');
export const publicOrigins = new Set([publicOrigin]);
if (hostingerOwner || publicOrigin === production) {
  publicOrigins.add(production);
  publicOrigins.add('https://www.explorenextnearby.com');
}
// Search Console property remains independent of the hosting migration.
const selected = process.env.NN_SEARCH_PROPERTY;
const domainProperty = 'sc-domain:explorenextnearby.com';
export const searchProperty = selected === domainProperty ? domainProperty
  : httpsOrigin(selected, 'https://nextnearby.onrender.com') + '/';
// Google uses a property identifier for API calls and an HTTPS URL for individual pages.
export const searchBase = searchProperty === domainProperty ? production + '/' : searchProperty;
export const analyticsOrigins = new Set(['https://thecodechronicle.github.io', 'https://nextnearby.onrender.com', ...publicOrigins]);
