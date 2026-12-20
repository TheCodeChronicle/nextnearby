// NextNearby public page traffic. No cookies, user identifiers or query strings.
(()=>{
  if(window.nnTrafficActive)return;
  const blocked=()=>navigator.globalPrivacyControl||navigator.doNotTrack==='1';
  const choice='nn-analytics-v1',dayKey='nn-last-traffic-day';
  function permitted(){
    try{return !blocked()&&Number(localStorage.getItem(choice))>Date.now()}catch{return false}
  }
  let base='https://nextnearby.onrender.com/';
  /* legacy-start */
  const sourceURL=new URL(location.href);
  if(sourceURL.origin==='https://thecodechronicle.github.io'){
    const prefix=['/nextnearby/','/wake-watch/'].find(p=>sourceURL.pathname.startsWith(p));
    if(!prefix)return;
    base=sourceURL.origin+prefix;
  }
  /* legacy-end */
  const allowed=new Set(["home","aberdeen","angier","apex","archer-lodge","benson","broadway","business-verification","cameron","candor","carrboro","carthage","cary","chapel-hill","clayton","coats","counties","counties/alamance","counties/alexander","counties/alleghany","counties/anson","counties/ashe","counties/avery","counties/beaufort","counties/bertie","counties/bladen","counties/brunswick","counties/buncombe","counties/burke","counties/cabarrus","counties/caldwell","counties/camden","counties/carteret","counties/caswell","counties/catawba","counties/chatham","counties/cherokee","counties/chowan","counties/clay","counties/cleveland","counties/columbus","counties/craven","counties/cumberland","counties/currituck","counties/dare","counties/davidson","counties/davie","counties/duplin","counties/durham","counties/edgecombe","counties/forsyth","counties/franklin","counties/gaston","counties/gates","counties/graham","counties/granville","counties/greene","counties/guilford","counties/halifax","counties/harnett","counties/haywood","counties/henderson","counties/hertford","counties/hoke","counties/hyde","counties/iredell","counties/jackson","counties/johnston","counties/jones","counties/lee","counties/lenoir","counties/lincoln","counties/macon","counties/madison","counties/martin","counties/mcdowell","counties/mecklenburg","counties/mitchell","counties/montgomery","counties/moore","counties/nash","counties/new-hanover","counties/northampton","counties/onslow","counties/orange","counties/pamlico","counties/pasquotank","counties/pender","counties/perquimans","counties/person","counties/pitt","counties/polk","counties/randolph","counties/richmond","counties/robeson","counties/rockingham","counties/rowan","counties/rutherford","counties/sampson","counties/scotland","counties/stanly","counties/stokes","counties/surry","counties/swain","counties/transylvania","counties/tyrrell","counties/union","counties/vance","counties/wake","counties/warren","counties/washington","counties/watauga","counties/wayne","counties/wilkes","counties/wilson","counties/yadkin","counties/yancey","dunn","durham","durham-county","eastover","erwin","falcon","fayetteville","four-oaks","foxfire","fuquay-varina","garner","godwin","goldston","harnett-county","hillsborough","holly-springs","hope-mills","kenly","knightdale","lee-county","lillington","linden","map","mebane","micro","morrisville","pine-level","pinebluff","pinehurst","pittsboro","princeton","raeford","raleigh","red-springs","regions","regions/nc-fayetteville","regions/nc-triangle","robbins","rolesville","sanford","search","selma","siler-city","smithfield","southern-pines","spring-lake","stedman","taylortown","updates","vass","wade","wake-forest","wendell","whispering-pines","wilsons-mills","zebulon"]);
  function route(url){
    if(!url.href.startsWith(base))return null;
    const slug=url.pathname.slice(new URL(base).pathname.length).replace(/index\.html$/,'').replace(/\/$/,'')||'home';
    return allowed.has(slug)?slug:null;
  }
  const page=route(new URL(location.href));
  if(!page)return;
  window.nnTrafficActive=true;
  const sponsor=document.querySelector?.('a[data-campaign]');
  let sponsorChoice=null,observed=false;
  function watchSponsor(){
    if(!sponsorChoice?.checked||!permitted()||observed||!window.IntersectionObserver)return;
    const observer=new IntersectionObserver(entries=>{
      if(entries.some(x=>x.intersectionRatio>=0.5)&&document.visibilityState==='visible'&&sponsorChoice.checked&&permitted()&&!observed){
        observed=true;send('sponsor_display',sponsor.dataset.campaign);observer.disconnect();
      }
    },{threshold:0.5});
    observer.observe(sponsor);
  }
  if(document.createElement){
    const panel=document.createElement('details');
    panel.style.cssText='position:relative;margin:24px auto calc(110px + env(safe-area-inset-bottom));max-width:640px;background:#f1f6fa;color:#153449;border-radius:12px;padding:14px;font:15px/1.5 system-ui';
    panel.innerHTML='<summary style="cursor:pointer;font-weight:650">Privacy &amp; analytics</summary><p>Optional analytics help us understand popular pages and links. We count visits, approximate screen width, referral and destination domains, town selections, business link clicks, time ranges and country when available. Your last visit date stays in this browser to estimate return visits. No visitor ID or personalized ads. Allow for 90 days or decline. Change your mind here anytime.</p><a style="color:#005d56;text-decoration:underline">Read the privacy notice</a><p>Privacy questions or requests? Email <a href="mailto:nextnearby.privacy@proton.me" style="color:#005d56;overflow-wrap:anywhere;text-decoration:underline">nextnearby.privacy@proton.me</a>.</p><p role="status"></p>';
    panel.querySelector('a').href=base+'privacy/';
    const note=panel.querySelector('p[role]');
    function update(){note.textContent=blocked()?'Off. Your browser privacy signal takes priority.':permitted()?'Optional analytics are on.':'Optional analytics are off.'}
    for(const yes of [true,false]){
      const button=document.createElement('button');button.type='button';
      button.style.cssText='margin:4px;padding:12px;background:#075f5b;color:white;border:none;border-radius:8px;font:inherit';
      button.textContent=yes?'Allow analytics':'Decline or turn off';
      button.disabled=yes&&!!blocked();
      button.onclick=()=>{
        try{
          if(yes&&!blocked())localStorage.setItem(choice,String(Date.now()+90*86400000));
          else{localStorage.removeItem(choice);localStorage.removeItem(dayKey);active=false;if(sponsorChoice)sponsorChoice.checked=false}
          update();if(permitted())start(false);
        }catch{note.textContent='Browser storage unavailable. Analytics are off.'}
      };
      panel.append(button);
    }
    if(sponsor){
      const label=document.createElement('label');label.style.display='block';
      sponsorChoice=document.createElement('input');sponsorChoice.type='checkbox';sponsorChoice.autocomplete='off';
      label.append(sponsorChoice,' Also count sponsor displays and clicks on this page for aggregate sponsor reports. Requires analytics. Applies only to this visit.');
      sponsorChoice.onchange=watchSponsor;panel.append(label);
    }
    document.body.append(panel);update();
    window.addEventListener('storage',()=>{update();if(!permitted()){active=false;if(sponsorChoice)sponsorChoice.checked=false}});
    if(!permitted())try{localStorage.removeItem(dayKey)}catch{}
  }
  const width=window.innerWidth;
  const screen=!width?'unknown':width<768?'small':width<1024?'medium':'large';
  function send(event,via,item=''){
    if(!permitted())return;
    try{
      fetch('https://nextnearby-traffic.onrender.com/event',{
        method:'POST',body:JSON.stringify({event,page,via,screen,item,consent:1,...(event.startsWith("sponsor_")?{sponsorConsent:1,screen:"unknown"}:{})}),keepalive:true,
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
    if(!permitted()||active||document.prerendering)return;
    active=true;visible=0;since=null;visibility();
    let ref;
    try{ref=new URL(document.referrer)}catch{}
    const type=performance.getEntriesByType('navigation')[0]?.type;
    const via=restored||type==='back_forward'?'restored':type==='reload'?'reload':
      ref?.href.startsWith(base)?'internal':'entry';
    send('view',via);watchSponsor();
    // Only the date stays in the browser. No token links today's counts to yesterday's.
    try{
      const today=new Intl.DateTimeFormat('sv-SE',{timeZone:'America/New_York'}).format(new Date());
      const key=dayKey;
      if(!permitted())return;
      const previous=localStorage.getItem(key);
      if(previous!==today){
        localStorage.setItem(key,today);
        send('browser',previous?'returning':'first');
      }
    }catch{ /* Storage disabled: omit this estimate. */ }
    if(via==='entry')send('entry',ref?.hostname||'direct');
  }
  function click(e){
    if(!active||!e.isTrusted||e.defaultPrevented||e.button>1)return;
    const link=e.target?.closest?.('a[href]');
    if(!link)return;
    if(link===sponsor){if(sponsorChoice?.checked)send('sponsor_click',link.dataset.campaign);return}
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
