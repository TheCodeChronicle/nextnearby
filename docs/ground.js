'use strict';
for(const panel of document.querySelectorAll('[data-ground]')){
 const photo=panel.querySelector('input'),status=panel.querySelector('[role=status]'),buttons=panel.querySelectorAll('button');
 for(const button of buttons)button.onclick=async()=>{
  buttons.forEach(b=>b.disabled=true);
  status.textContent='Sending for private review…';
  try{
   const body={town:panel.dataset.ground,route:panel.dataset.route,observation:button.value};
   const file=photo?.files[0];
   if(file){
    if(file.size>6000000||!['image/png','image/jpeg','image/webp'].includes(file.type))throw Error('Choose a JPG, PNG or WebP under 6 MB.');
    const bitmap=await createImageBitmap(file),c=document.createElement('canvas');
    c.width=160;c.height=120;
    const ctx=c.getContext('2d'),scale=Math.min(160/bitmap.width,120/bitmap.height);
    const w=scale*bitmap.width,h=scale*bitmap.height;
    ctx.drawImage(bitmap,(160-w)/2,(120-h)/2,w,h);bitmap.close();
    const data=ctx.getImageData(0,0,160,120).data;
    let rgb='';
    for(let i=0;i<data.length;i+=4)rgb+=String.fromCharCode(data[i],data[i+1],data[i+2]);
    body.photo_rgb=btoa(rgb);
   }
   const r=await fetch('https://nextnearby-traffic.onrender.com/community-tip',{method:'POST',credentials:'omit',redirect:'error',headers:{'Content-Type':'text/plain'},body:JSON.stringify(body)});
   if(r.status!==202)throw Error(r.status===429?'Please try again later.':'Report unavailable. Please try again without a photo.');
   if(photo)photo.value='';
   status.textContent='Received for review. The public record is unchanged.';
  }catch(e){status.textContent=e.message||'Unable to send.';buttons.forEach(b=>b.disabled=false)}
 };
}
