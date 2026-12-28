const el=id=>document.getElementById(id);
const tabs=document.querySelectorAll('.tabs button');
tabs.forEach((b,i)=>b.onclick=()=>{
  tabs.forEach(t=>t.setAttribute('aria-pressed',String(t===b)));
  el('zoom').href=el('shot').src=i?'history-2.4.png':'devices-2.4.png';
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
 el('version').href='https://github.com/'+repo+'/releases/tag/'+s.tag;
 if(s.published){
   el('published').dateTime=s.published;
   el('published').textContent=s.published.split('-').reverse().join('/');
 }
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

const outcomes={
 block:'Ổ vẫn bị chặn, mạng vẫn ngắt. Rút ổ để khôi phục mạng. Máy vẫn được bảo vệ.',
 allow:'Ổ được thêm vào danh sách tin cậy. Chế độ “Chỉ dùng USB của tôi” cho phép các ổ tin cậy khác. Mạng bật lại vì không còn ổ lạ.',
 network:'Mạng bật lại, ổ vẫn bị chặn. Nếu cắm thêm một ổ lạ, mạng sẽ ngắt lần nữa.'
};
document.querySelectorAll('[data-choice]').forEach(button=>{
 button.onclick=()=>{el('result').textContent=outcomes[button.dataset.choice]};
});
el('toggle').onclick=()=>{
 const enabled=el('toggle').getAttribute('aria-pressed')!=='true';
 el('toggle').setAttribute('aria-pressed',String(enabled));
 el('toggle').textContent=enabled?'Tắt chế độ bảo vệ':'Bật chế độ bảo vệ';
 el('example').textContent=enabled?'Mô phỏng · Đang bật bảo vệ':'Mô phỏng · Đã tắt bảo vệ';
};
