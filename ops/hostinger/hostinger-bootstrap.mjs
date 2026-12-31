// Deployment-specific configuration, evaluated before the application imports.
// Explicit approved addresses; never derive origins from request headers.
const expected={NN_PUBLIC_ORIGIN:'https://explorenextnearby.com',NN_OWNER_ORIGIN:'https://owner.explorenextnearby.com',NN_GOOGLE_SCHEDULER:'disabled',NN_MUNICIPAL_SCHEDULER:'disabled',NN_HOSTINGER_STAGING:'true'};
for(const [name,value] of Object.entries(expected)){
 if(process.env[name]!==undefined && process.env[name]!==value) console.warn('NN_HOSTINGER_CONFIG: using approved deployment setting for '+name);
 process.env[name]=value;
}
console.log('NN_HOSTINGER_CONFIG: approved permanent-domain configuration loaded');
