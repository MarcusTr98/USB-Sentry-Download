const el=id=>document.getElementById(id);
const tabs=document.querySelectorAll('button');
tabs.forEach((b,i)=>b.onclick=()=>{
  tabs.forEach(t=>t.setAttribute('aria-pressed',String(t===b)));
  el('shot').src=i?'history.png':'devices.png';
  el('shot').alt=b.textContent;
});
const repo='MarcusTr98/USB-Sentry-Download';
const number=n=>n.toLocaleString('vi-VN');
function display(counts,stamp){
 const total=Object.values(counts).reduce((a,b)=>a+b,0);
 el('total').textContent=number(total);
 el('stamp').textContent=stamp;
 el('rows').replaceChildren();
 for(const [tag,n] of Object.entries(counts)){
    const line=document.createElement('div'),bar=document.createElement('progress'),value=document.createElement('b');
    value.textContent=number(n);
    bar.max=total||1;bar.value=n;bar.setAttribute('aria-label',tag);
    line.append(tag,bar,value);
    el('rows').append(line);
 }
}
async function load(){
 const s=await (await fetch('stats.json',{cache:'no-cache'})).json();
 el('get').href='https://github.com/'+repo+'/releases/download/'+s.tag+'/Setup.exe';
 el('version').textContent=s.tag.replace('-preview.',' thử nghiệm ');
 el('size').textContent=(s.size/1e6).toFixed(1).replace('.',',')+' MB';
 el('hash').href=el('get').href+'.sha256';
 display(s.counts,'Số liệu ngày '+Object.keys(s.history).at(-1));
 const live=await fetch('https://api.github.com/repos/'+repo+'/releases?per_page=100');
 if(!live.ok)return;
 const counts={...s.counts};
 for(const r of await live.json()){
   const file=r.assets.find(a=>a.name==='Setup.exe');
   if(file&&Object.hasOwn(counts,r.tag_name))counts[r.tag_name]=file.download_count;
 }
 display(counts,'GitHub Releases · '+new Date().toLocaleString('vi-VN'));
}
load().catch(()=>{if(el('total').textContent==='—')el('stamp').textContent='Chưa tải được số liệu. Vui lòng xem mục Các bản phát hành.'});
