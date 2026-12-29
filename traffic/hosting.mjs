// Explicit HTTPS origins; never derive trusted origins from incoming headers.
export function httpsOrigin(value, fallback) {
  const raw = value === undefined ? fallback : value;
  const url = new URL(raw);
  if (url.protocol !== 'https:' || url.username || url.password || url.pathname !== '/' || url.search || url.hash) throw new Error('Invalid hosting origin');
  return url.origin;
}
export const ownerOrigin = httpsOrigin(process.env.NN_OWNER_ORIGIN, 'https://nextnearby-traffic.onrender.com');
export const publicOrigin = httpsOrigin(process.env.NN_PUBLIC_ORIGIN, 'https://nextnearby.onrender.com');
// Search Console property remains independent of the hosting migration.
export const searchProperty = httpsOrigin(process.env.NN_SEARCH_PROPERTY, 'https://nextnearby.onrender.com') + '/';
export const analyticsOrigins = new Set(['https://thecodechronicle.github.io', 'https://nextnearby.onrender.com', publicOrigin]);
