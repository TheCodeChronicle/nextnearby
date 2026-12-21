// NextNearby public page traffic. No cookies, user identifiers or query strings.
(()=>{
  if(window.nnTrafficActive)return;
  const blocked=()=>navigator.globalPrivacyControl||navigator.doNotTrack==='1'||navigator.doNotTrack==='yes'||window.doNotTrack==='1';
  const choice='nn-analytics-v1',dayKey='nn-last-traffic-day';
  function permitted(){
    try{return !blocked()&&Number(localStorage.getItem(choice))>Date.now()}catch{return false}
  }
  // Only an undecided browser can use the minimal counter. A previous refusal
  // or expired opt-in is never silently converted to permission.
  function basicEligible(){
    try{return !blocked()&&localStorage.getItem(choice)===null}catch{return false}
  }
  let basicAttempted=false;
  function basicView(){
    if(basicAttempted||!basicEligible()||document.prerendering)return;
    basicAttempted=true;
    try{fetch('https://nextnearby-traffic.onrender.com/event',{
      method:'POST',body:JSON.stringify({event:'view',page,aggregate:1}),
      credentials:'omit',referrerPolicy:'no-referrer',cache:'no-store',keepalive:true
    }).catch(()=>{})}catch{}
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
  const allowed=new Set(["home","aberdeen","angier","apex","archer-lodge","benson","broadway","business-verification","cameron","candor","carrboro","carthage","cary","chapel-hill","clayton","coats","counties","counties/alamance","counties/alexander","counties/alleghany","counties/anson","counties/ashe","counties/avery","counties/beaufort","counties/bertie","counties/bladen","counties/brunswick","counties/buncombe","counties/burke","counties/cabarrus","counties/caldwell","counties/camden","counties/carteret","counties/caswell","counties/catawba","counties/chatham","counties/cherokee","counties/chowan","counties/clay","counties/cleveland","counties/columbus","counties/craven","counties/cumberland","counties/currituck","counties/dare","counties/davidson","counties/davie","counties/duplin","counties/durham","counties/edgecombe","counties/forsyth","counties/franklin","counties/gaston","counties/gates","counties/graham","counties/granville","counties/greene","counties/guilford","counties/halifax","counties/harnett","counties/haywood","counties/henderson","counties/hertford","counties/hoke","counties/hyde","counties/iredell","counties/jackson","counties/johnston","counties/jones","counties/lee","counties/lenoir","counties/lincoln","counties/macon","counties/madison","counties/martin","counties/mcdowell","counties/mecklenburg","counties/mitchell","counties/montgomery","counties/moore","counties/nash","counties/new-hanover","counties/northampton","counties/onslow","counties/orange","counties/pamlico","counties/pasquotank","counties/pender","counties/perquimans","counties/person","counties/pitt","counties/polk","counties/randolph","counties/richmond","counties/robeson","counties/rockingham","counties/rowan","counties/rutherford","counties/sampson","counties/scotland","counties/stanly","counties/stokes","counties/surry","counties/swain","counties/transylvania","counties/tyrrell","counties/union","counties/vance","counties/wake","counties/warren","counties/washington","counties/watauga","counties/wayne","counties/wilkes","counties/wilson","counties/yadkin","counties/yancey","dunn","durham","durham-county","eastover","erwin","falcon","fayetteville","four-oaks","foxfire","fuquay-varina","garner","godwin","goldston","harnett-county","hillsborough","holly-springs","hope-mills","kenly","knightdale","lee-county","lillington","linden","map","mebane","micro","morrisville","pine-level","pinebluff","pinehurst","pittsboro","princeton","raeford","raleigh","red-springs","regions","regions/nc-fayetteville","regions/nc-triangle","robbins","rolesville","sanford","search","selma","siler-city","smithfield","southern-pines","spring-lake","stedman","taylortown","updates","vass","wade","wake-forest","wendell","whispering-pines","wilsons-mills","zebulon","business-discovery","businesses","businesses/coming-soon","businesses/announced","businesses/proposed","businesses/reported-open","business-detail","business-town","opening-calendar","centers","center-detail","radar","progress","local-events","replacements","community-digest","project-detail"]);
  function route(url){
    if(!url.href.startsWith(base))return null;
    const slug=url.pathname.slice(new URL(base).pathname.length).replace(/index\.html$/,'').replace(/\/$/,'')||'home';
    if(allowed.has(slug))return slug;
    if(/^centers\/[a-z0-9-]+$/.test(slug))return 'center-detail';
    if(/^project\/[a-f0-9]{32}$/.test(slug))return 'project-detail';
    // Never send arbitrary URL components, business names or search parameters.
    if(/^businesses\/locations\/[a-z0-9-]+$/.test(slug))return 'business-town';
    return /^businesses\/[a-z0-9-]+$/.test(slug)?'business-detail':null;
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
    const panel=document.createElement('div');
    panel.className='nn-traffic-privacy';
    const link=document.createElement('a');link.href=base+'privacy/#preferences';link.textContent='Cookie preferences';
    // The shared footer already provides privacy links; retain a fallback for older pages.
    if(!document.querySelector('.nn-privacy-links'))panel.append(link);
    function update(){if(!permitted()){active=false;if(sponsorChoice)sponsorChoice.checked=false;}}
    if(sponsor){
      const label=document.createElement('label');label.style.display='block';
      sponsorChoice=document.createElement('input');sponsorChoice.type='checkbox';sponsorChoice.autocomplete='off';
      label.append(sponsorChoice,' Also count sponsor displays and clicks on this page for aggregate sponsor reports. Requires analytics. Applies only to this visit.');
      sponsorChoice.onchange=watchSponsor;panel.append(label);
    }
    // Basic page totals only in eligible regions; additional analytics require consent.
    let undecided=false;
    try{undecided=!blocked()&&localStorage.getItem(choice)===null}catch{}
    if(undecided){
      const box=document.createElement('section');
      box.className='nn-analytics-choice';
      const note=document.createElement('p');
      note.textContent='Basic page counts may be on where permitted. Optional click and engagement analytics are off. Choose your preferences: ';
      note.append(link);box.append(note);
      for(const accept of [false,true]){
        const button=document.createElement('button');
        button.type='button';button.textContent=accept?'Allow optional analytics':'Turn all analytics off';
        button.onclick=()=>{
          try{
            if(accept&&blocked())return box.remove();
            localStorage.setItem(choice,accept?String(Date.now()+90*86400000):'0');
            box.remove();
            if(accept)start(false);else {localStorage.removeItem(dayKey);update();}
          }catch{note.textContent='Unable to save preferences. Analytics remain off.'}
        };
        box.append(button);
      }
      const hero=document.querySelector('main > .hero');
      if(hero)hero.after(box);
      else (document.querySelector('main')||document.body).prepend(box);
      window.addEventListener('storage',e=>{if(e.key===choice)box.remove()});
    }
    if(panel.childNodes.length)document.body.append(panel);
    window.addEventListener('storage',()=>{update();if(permitted())start(false);});
    if(!permitted())try{localStorage.removeItem(dayKey)}catch{}
  }
  const width=window.innerWidth;
  const screen=!width?'unknown':width<768?'small':width<1024?'medium':'large';
  function send(event,via,item=''){
    if(!permitted())return;
    try{
      fetch('https://nextnearby-traffic.onrender.com/event',{
        method:'POST',body:JSON.stringify({event,page,via,screen,item,consent:1,...(event==='view'&&basicAttempted?{afterBasic:1}:{}),...(event.startsWith("sponsor_")?{sponsorConsent:1,screen:"unknown"}:{})}),keepalive:true,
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
    if(!permitted()){basicView();return;}
    active=true;visible=0;since=null;visibility();
    let ref;
    try{ref=new URL(document.referrer)}catch{}
    const type=performance.getEntriesByType('navigation')[0]?.type;
    const via=restored||type==='back_forward'?'restored':type==='reload'?'reload':
      ref?.href.startsWith(base)?'internal':'entry';
    // The server knows whether this page qualified for the earlier minimal count.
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
      const card=link.closest?.('[data-nn-id],#directory article[id]');
      send('outbound',url.hostname,card?.dataset?.nnId||card?.id||'');
    }
  }
  document.addEventListener('change',e=>{
    if(!active||!e.isTrusted||!['town','map-town','business-town','business-discovery-town','calendar-town'].includes(e.target.id))return;
    const town=e.target.value.toLowerCase().trim().replace(/ +/g,'-');
    if(allowed.has(town))send('town',town);
  });
  document.addEventListener('visibilitychange',visibility);
  document.addEventListener('prerenderingchange',()=>start(false));
  window.addEventListener('click',click);
  window.addEventListener('auxclick',click);
  window.addEventListener('pagehide',()=>{
    basicAttempted=false;
    if(!active)return;
    visibility();active=false;
    send('leave',visible<10000?'0-9s':visible<60000?'10-59s':visible<300000?'1-4m':'5m+');
  });
  window.addEventListener('pageshow',e=>start(e.persisted));
  start(false);
})();
