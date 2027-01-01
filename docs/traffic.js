// NextNearby public page traffic. No cookies, user identifiers or query strings.
(()=>{
  if(window.nnTrafficActive)return;
  const blocked=()=>navigator.globalPrivacyControl||navigator.doNotTrack==='1'||navigator.doNotTrack==='yes'||window.doNotTrack==='1';
  const choice='nn-analytics-v1',dayKey='nn-last-traffic-day';
  function permitted(){
    try{return !blocked()&&Number(localStorage.getItem(choice))>Date.now()}catch{return false}
  }
  // Consent is required before any analytics request, including page counts.
  let base='https://nextnearby.onrender.com/';
  /* legacy-start */
  const sourceURL=new URL(location.href);
  if(sourceURL.origin==='https://thecodechronicle.github.io'){
    const prefix=['/nextnearby/','/wake-watch/'].find(p=>sourceURL.pathname.startsWith(p));
    if(!prefix)return;
    base=sourceURL.origin+prefix;
  }
  /* legacy-end */
  const allowed=new Set(["home","aberdeen","angier","apex","archer-lodge","benson","broadway","business-verification","cameron","candor","carrboro","carthage","cary","chapel-hill","clayton","coats","counties","counties/alamance","counties/alexander","counties/alleghany","counties/anson","counties/ashe","counties/avery","counties/beaufort","counties/bertie","counties/bladen","counties/brunswick","counties/buncombe","counties/burke","counties/cabarrus","counties/caldwell","counties/camden","counties/carteret","counties/caswell","counties/catawba","counties/chatham","counties/cherokee","counties/chowan","counties/clay","counties/cleveland","counties/columbus","counties/craven","counties/cumberland","counties/currituck","counties/dare","counties/davidson","counties/davie","counties/duplin","counties/durham","counties/edgecombe","counties/forsyth","counties/franklin","counties/gaston","counties/gates","counties/graham","counties/granville","counties/greene","counties/guilford","counties/halifax","counties/harnett","counties/haywood","counties/henderson","counties/hertford","counties/hoke","counties/hyde","counties/iredell","counties/jackson","counties/johnston","counties/jones","counties/lee","counties/lenoir","counties/lincoln","counties/macon","counties/madison","counties/martin","counties/mcdowell","counties/mecklenburg","counties/mitchell","counties/montgomery","counties/moore","counties/nash","counties/new-hanover","counties/northampton","counties/onslow","counties/orange","counties/pamlico","counties/pasquotank","counties/pender","counties/perquimans","counties/person","counties/pitt","counties/polk","counties/randolph","counties/richmond","counties/robeson","counties/rockingham","counties/rowan","counties/rutherford","counties/sampson","counties/scotland","counties/stanly","counties/stokes","counties/surry","counties/swain","counties/transylvania","counties/tyrrell","counties/union","counties/vance","counties/wake","counties/warren","counties/washington","counties/watauga","counties/wayne","counties/wilkes","counties/wilson","counties/yadkin","counties/yancey","dunn","durham","durham-county","eastover","erwin","falcon","fayetteville","four-oaks","foxfire","fuquay-varina","garner","godwin","goldston","harnett-county","hillsborough","holly-springs","hope-mills","kenly","knightdale","lee-county","lillington","linden","map","mebane","micro","morrisville","pine-level","pinebluff","pinehurst","pittsboro","princeton","raeford","raleigh","red-springs","regions","regions/nc-fayetteville","regions/nc-triangle","robbins","rolesville","sanford","search","selma","siler-city","smithfield","southern-pines","spring-lake","stedman","taylortown","updates","vass","wade","wake-forest","wendell","whispering-pines","wilsons-mills","zebulon","business-discovery","businesses","businesses/coming-soon","businesses/announced","businesses/proposed","businesses/reported-open","business-detail","business-town","opening-calendar","centers","center-detail","radar","progress","local-events","replacements","community-digest","project-detail","developments","development-detail","projects","project-category","project-index","market","local","regional-projects","transportation","transportation-detail","commercial-properties","real-estate","advertise","announcement-leads","county-leads/cumberland","county-leads/durham-region","county-leads/harnett-projects","county-leads/harnett","county-leads/johnston","county-leads/orange","county-leads/wake","county-leads/wilson","nearby","regions/nc-asheville","regions/nc-charlotte","regions/nc-mebane","regions/nc-triad","regions/nc-wayne","regions/nc-wilmington","research-leads","source-health"]);
  if(base==='https://explorenextnearby.com/'&&location.origin==='https://www.explorenextnearby.com')base=location.origin+'/';
  function route(url){
    if(!url.href.startsWith(base))return null;
    const slug=url.pathname.slice(new URL(base).pathname.length).replace(/^es\//,'').replace(/index\.html$/,'').replace(/\/$/,'')||'home';
    if(allowed.has(slug))return slug;
    if(/^centers\/[a-z0-9-]+$/.test(slug))return 'center-detail';
    if(/^project\/[a-f0-9]{32}$/.test(slug))return 'project-detail';
    if(/^developments\/[a-z0-9-]+$/.test(slug))return 'development-detail';
    if(/^projects\/[a-z0-9-]+(?:\/[a-z0-9-]+)?$/.test(slug))return 'project-category';
    if(/^project-index\/[a-z0-9-]+$/.test(slug))return 'project-index';
    if(/^transportation\/[a-z0-9-]+$/.test(slug))return 'transportation-detail';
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
    if(panel.childNodes.length)document.body.append(panel);
    // Non-modal, fixed-position notice; no layout shift or forced choice.
    let undecided=false;
    try{undecided=!blocked()&&(()=>{const saved=localStorage.getItem(choice);return saved===null||(Number(saved)>0&&Number(saved)<=Date.now());})()}catch{}
    let openBanner=null;
    function showBanner(expanded=false){
      if(openBanner){if(expanded)openBanner.nnExpand?.();return;}
      const box=document.createElement('aside');
      const t=(en,es)=>document.documentElement?.lang?.startsWith('es')?es:en;
      box.className='nn-cookie-banner';
      box.setAttribute('aria-label',t('Your privacy choices','Tu privacidad'));
      const style=document.createElement('style');
      style.textContent=`
.nn-cookie-banner{position:fixed;right:max(16px,env(safe-area-inset-right));bottom:calc(16px + env(safe-area-inset-bottom));z-index:10000;width:min(390px,calc(100vw - 32px));box-sizing:border-box;padding:20px;border:1px solid var(--line,#dce4eb);border-radius:18px;background:var(--panel,#fff);color:var(--ink,#12243a);box-shadow:0 12px 40px #0004;font:14px/1.5 system-ui,-apple-system,sans-serif;max-height:calc(100dvh - 32px);overflow:auto;text-align:left}
.nn-cookie-banner h2{font-size:18px;line-height:1.3;margin:0 0 8px;color:inherit}.nn-cookie-banner p{margin:0 0 14px;color:inherit}.nn-cookie-actions{display:grid;grid-template-columns:1fr 1fr;gap:8px}.nn-cookie-banner button{font:inherit;font-weight:700;border:1px solid #40d9b0;background:#40d9b0;color:#0b1524;border-radius:10px;min-height:44px;padding:9px 8px;cursor:pointer}.nn-cookie-banner a{color:var(--brand,#08745f);text-decoration:underline}.nn-cookie-banner .nn-cookie-manage{display:block;text-align:center;margin-top:12px;padding:8px;min-height:44px;box-sizing:border-box}.nn-cookie-banner button:focus-visible,.nn-cookie-banner a:focus-visible{outline:3px solid var(--brand,#08745f);outline-offset:3px}
body[data-theme=dark] .nn-cookie-banner{background:#17273a;color:#f2f7fc;border-color:#304256}body[data-theme=dark] .nn-cookie-banner a{color:#40d9b0}
@media(prefers-color-scheme:dark){body:not([data-theme=light]) .nn-cookie-banner{background:#17273a;color:#f2f7fc;border-color:#304256}body:not([data-theme=light]) .nn-cookie-banner a{color:#40d9b0}}
@media(max-width:767px){.nn-cookie-banner{left:12px;right:12px;bottom:calc(76px + env(safe-area-inset-bottom));width:auto;padding:12px;font:13px/1.4 system-ui;max-height:calc(100dvh - 100px)}.nn-cookie-banner h2{font-size:16px;margin-bottom:4px}.nn-cookie-banner p{margin-bottom:8px}.nn-cookie-banner .nn-cookie-manage{margin-top:6px}}`;
      openBanner=box;
      function close(){box.remove();openBanner=null;}
      const title=document.createElement('h2');title.textContent=t('Your privacy choices','Tu privacidad');
      const note=document.createElement('p');
      note.append(t('Optional analytics help us improve this site. ','Las estadísticas opcionales nos ayudan a mejorar el sitio. '));
      const policy=document.createElement('a');policy.href=base+'privacy/';policy.textContent=t('Privacy Policy','Política de privacidad');note.append(policy,'.');
      const actions=document.createElement('div');actions.className='nn-cookie-actions';
      function save(accept){
        try{
          if(blocked())accept=false;
          localStorage.setItem(choice,accept?String(Date.now()+90*86400000):'0');
          if(!accept){localStorage.removeItem(dayKey);update();}
          close();
          if(accept)start(false);
        }catch{note.textContent=t('Unable to save preferences. Check your browser storage settings.','No se pudieron guardar las preferencias. Revisa el almacenamiento del navegador.')}
      }
      for(const accept of [true,false]){
        const button=document.createElement('button');button.type='button';button.textContent=accept?t('Accept all','Aceptar todo'):t('Essential only','Solo esenciales');
        button.disabled=accept&&!!blocked();
        button.onclick=()=>save(accept);
        actions.append(button);
      }
      const manage=document.createElement('button');manage.type='button';manage.className='nn-cookie-manage';manage.textContent=t('Manage preferences','Ajustar preferencias');
      manage.style.cssText='width:100%;background:transparent;color:inherit;border:1px solid currentColor;';
      const settings=document.createElement('div');settings.hidden=true;
      const detail=document.createElement('p');detail.textContent=t('Essential storage is always active for necessary website functions. You can choose whether to allow optional analytics.','El almacenamiento esencial siempre está activo. Puedes permitir o rechazar las estadísticas opcionales.');
      const label=document.createElement('label');label.style.cssText='display:flex;align-items:center;gap:10px;padding:12px 0;';
      const optional=document.createElement('input');optional.type='checkbox';optional.checked=permitted();optional.disabled=!!blocked();
      label.append(optional,t('Performance and analytics','Rendimiento y estadísticas'));
      const saveButton=document.createElement('button');saveButton.type='button';saveButton.textContent=t('Save preferences','Guardar preferencias');saveButton.style.width='100%';saveButton.onclick=()=>save(optional.checked);
      const back=document.createElement('button');back.type='button';back.textContent=t('Back','Volver');back.style.cssText='width:100%;margin-top:8px;background:transparent;color:inherit;border:1px solid currentColor;';
      function changeView(show){settings.hidden=!show;actions.hidden=show;actions.style.display=show?'none':'grid';manage.hidden=show;manage.style.display=show?'none':'block';note.hidden=show;title.textContent=show?t('Privacy preferences','Preferencias de privacidad'):t('Your privacy choices','Tu privacidad');}
      box.nnExpand=()=>{optional.checked=permitted();changeView(true);};
      manage.onclick=box.nnExpand;
      back.onclick=()=>changeView(false);
      const reject=document.createElement('button');
      reject.type='button';reject.style.cssText=back.style.cssText;
      reject.textContent=t('Reject all','Rechazar todo');reject.onclick=()=>save(false);
      settings.append(detail,label,saveButton,reject,back);
      box.append(style,title,note,actions,manage,settings);document.body.append(box);
      if(expanded)changeView(true);
    }
    if(undecided)showBanner();
    // The footer link opens settings on the current page; the privacy page remains the fallback.
    document.addEventListener('click',e=>{
      const link=e.target?.closest?.('a[href]');
      if(!link||e.defaultPrevented||e.button>0||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
      try{const u=new URL(link.href,location.href);if(u.href!==base+'privacy/#preferences')return;}catch{return}
      e.preventDefault();showBanner(true);
    });
    window.addEventListener('storage',e=>{if(e.key===choice&&openBanner){openBanner.remove();openBanner=null;}});

    window.addEventListener('storage',()=>{update();if(permitted())start(false);});
    if(!permitted())try{localStorage.removeItem(dayKey)}catch{}
  }
  const width=window.innerWidth;
  const screen=!width?'unknown':width<768?'small':width<1024?'medium':'large';
  function send(event,via,item=''){
    if(!permitted())return;
    try{
      // Fresh random key per consented event only; not stored in browser storage.
      const eventKey=typeof globalThis.crypto?.randomUUID==='function'?globalThis.crypto.randomUUID():undefined;
      fetch('https://nextnearby-traffic.onrender.com/event',{
        method:'POST',body:JSON.stringify({event,page,via,screen,item,consent:1,eventKey,...(event.startsWith("sponsor_")?{sponsorConsent:1,screen:"unknown"}:{})}),keepalive:true,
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
    if(!permitted())return;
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
    if(!active)return;
    visibility();active=false;
    send('leave',visible<10000?'0-9s':visible<60000?'10-59s':visible<300000?'1-4m':'5m+');
  });
  window.addEventListener('pageshow',e=>start(e.persisted));
  start(false);
})();
