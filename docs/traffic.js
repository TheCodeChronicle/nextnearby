// NextNearby public page traffic. No cookies, user identifiers or query strings.
(()=>{
  if(window.nnTrafficActive||navigator.globalPrivacyControl||navigator.doNotTrack==='1')return;
  const base='https://thecodechronicle.github.io/wake-watch/';
  const allowed=new Set(["home","aberdeen","angier","apex","archer-lodge","benson","broadway","business-verification","cameron","candor","carrboro","carthage","cary","chapel-hill","clayton","coats","counties","counties/alamance","counties/alexander","counties/alleghany","counties/anson","counties/ashe","counties/avery","counties/beaufort","counties/bertie","counties/bladen","counties/brunswick","counties/buncombe","counties/burke","counties/cabarrus","counties/caldwell","counties/camden","counties/carteret","counties/caswell","counties/catawba","counties/chatham","counties/cherokee","counties/chowan","counties/clay","counties/cleveland","counties/columbus","counties/craven","counties/cumberland","counties/currituck","counties/dare","counties/davidson","counties/davie","counties/duplin","counties/durham","counties/edgecombe","counties/forsyth","counties/franklin","counties/gaston","counties/gates","counties/graham","counties/granville","counties/greene","counties/guilford","counties/halifax","counties/harnett","counties/haywood","counties/henderson","counties/hertford","counties/hoke","counties/hyde","counties/iredell","counties/jackson","counties/johnston","counties/jones","counties/lee","counties/lenoir","counties/lincoln","counties/macon","counties/madison","counties/martin","counties/mcdowell","counties/mecklenburg","counties/mitchell","counties/montgomery","counties/moore","counties/nash","counties/new-hanover","counties/northampton","counties/onslow","counties/orange","counties/pamlico","counties/pasquotank","counties/pender","counties/perquimans","counties/person","counties/pitt","counties/polk","counties/randolph","counties/richmond","counties/robeson","counties/rockingham","counties/rowan","counties/rutherford","counties/sampson","counties/scotland","counties/stanly","counties/stokes","counties/surry","counties/swain","counties/transylvania","counties/tyrrell","counties/union","counties/vance","counties/wake","counties/warren","counties/washington","counties/watauga","counties/wayne","counties/wilkes","counties/wilson","counties/yadkin","counties/yancey","dunn","durham","durham-county","eastover","erwin","falcon","fayetteville","four-oaks","foxfire","fuquay-varina","garner","godwin","goldston","harnett-county","hillsborough","holly-springs","hope-mills","kenly","knightdale","lee-county","lillington","linden","map","mebane","micro","morrisville","pine-level","pinebluff","pinehurst","pittsboro","princeton","raeford","raleigh","red-springs","regions","regions/nc-fayetteville","regions/nc-triangle","robbins","rolesville","sanford","search","selma","siler-city","smithfield","southern-pines","spring-lake","stedman","taylortown","updates","vass","wade","wake-forest","wendell","whispering-pines","wilsons-mills","zebulon"]);
  function route(url){
    if(!url.href.startsWith(base))return null;
    const slug=url.pathname.slice('/wake-watch/'.length).replace(/index\.html$/,'').replace(/\/$/,'')||'home';
    return allowed.has(slug)?slug:null;
  }
  const page=route(new URL(location.href));
  if(!page)return;
  window.nnTrafficActive=true;
  const width=window.innerWidth;
  const screen=!width?'unknown':width<768?'small':width<1024?'medium':'large';
  function send(event,via,item=''){
    try{
      fetch('https://nextnearby-traffic.onrender.com/event',{
        method:'POST',body:JSON.stringify({event,page,via,screen,item}),keepalive:true,
        credentials:'omit',referrerPolicy:'no-referrer',cache:'no-store'
      }).catch(()=>{});
    }catch{}
  }
  let visible=0,since=null,active=false;
  function visibility(){
    if(!active)return;
    if(since!==null)visible+=performance.now()-since;
    since=document.visibilityState==='visible'?performance.now():null;
  }
  function start(restored){
    if(active||document.prerendering)return;
    active=true;visible=0;since=null;visibility();
    let ref;
    try{ref=new URL(document.referrer)}catch{}
    const type=performance.getEntriesByType('navigation')[0]?.type;
    const via=restored||type==='back_forward'?'restored':type==='reload'?'reload':
      ref?.href.startsWith(base)?'internal':'entry';
    send('view',via);
    if(via==='entry')send('entry',ref?.hostname||'direct');
  }
  function click(e){
    if(!active||!e.isTrusted||e.defaultPrevented||e.button>1)return;
    const link=e.target?.closest?.('a[href]');
    if(!link)return;
    let url;
    try{url=new URL(link.href,location.href)}catch{return}
    if(!['https:','http:'].includes(url.protocol))return;
    if(url.href.startsWith(base)){
      const dest=route(url);
      if(dest&&dest!==page)send('internal',dest);
    }else{
      const card=page==='business-verification'?link.closest?.('#directory article[id]'):null;
      send('outbound',url.hostname,card?.id||'');
    }
  }
  document.addEventListener('change',e=>{
    if(!active||!e.isTrusted||!['town','map-town','business-town'].includes(e.target.id))return;
    const town=e.target.value.toLowerCase().trim().replace(/ +/g,'-');
    if(allowed.has(town))send('town',town);
  });
  document.addEventListener('visibilitychange',visibility);
  document.addEventListener('prerenderingchange',()=>start(false));
  window.addEventListener('click',click);
  window.addEventListener('auxclick',click);
  window.addEventListener('pagehide',()=>{
    if(!active)return;
    visibility();active=false;
    send('leave',visible<10000?'0-9s':visible<60000?'10-59s':visible<300000?'1-4m':'5m+');
  });
  window.addEventListener('pageshow',e=>start(e.persisted));
  start(false);
})();
