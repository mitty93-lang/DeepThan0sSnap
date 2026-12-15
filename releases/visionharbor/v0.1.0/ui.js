'use strict';
const el=id=>document.getElementById(id);
let session=null,revision=0,active=false,busy=false;
const setBusy=b=>{busy=b;for(const key of ['send','reset','image','question'])el(key).disabled=b;};
const clear=()=>{active=false;el('history').replaceChildren();el('image').value='';el('question').value='';};
const err={session_expired_or_unknown:'Session ended. Choose an image to start again.',stale_revision:'Conversation changed. Reset or start again.',invalid_image_or_request:'Invalid image or request.',session_limit:'Four sessions are active. Reuse a tab or let an idle session expire.',context_limit:'Text limit reached. Replace the image or reset.',turn_limit:'Six turns reached. Replace the image or reset.',local_runtime_failed:'The model did not finish. Try again.'};
const post=async(path,body)=>{
  const res=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  const out=await res.json();
  if(!res.ok){
    if([409,410].includes(res.status)){
      if(res.status===410){session=null;revision=0;clear();}
      else {active=false;el('history').replaceChildren();}
    }
    throw Error(err[out.error]||out.error||'Request failed.');
  }
  return out;
};
const sha=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),n=>n.toString(16).padStart(2,'0')).join('');
el('composer').addEventListener('submit',async event=>{
  event.preventDefault();
  if(busy)return;
  const f=el('image').files[0], question=el('question').value;
  if ((!f&&!active) || (f&&f.size>4194304) || !question.trim()){el('status').textContent='Choose a supported image and enter a question.';return;}
  setBusy(true);el('status').textContent='Running local inference';
  try {
    if(!session){const started=await post('/chat/start',{});session=started.session;revision=started.revision;}
    let body={session,revision,question,mode:f?'replace':'follow'};
    if(f){
      const b=await f.arrayBuffer(), bytes=new Uint8Array(b);
      let packed='';
      for(let i=0;i<bytes.length;i+=16384)packed+=String.fromCharCode(...bytes.subarray(i,i+16384));
      body={...body,image:btoa(packed),sha256:await sha(b)};
    }
    const answer=await post('/chat/turn',body);revision=answer.revision;active=true;
    if(f){el('history').replaceChildren();el('image').value='';}
    const item=document.createElement('li');
    const label=document.createElement('strong');label.textContent=question;
    const out=document.createElement('p');out.textContent=answer.answer;
    const proof=document.createElement('small');proof.textContent=answer.image_sha256+' · '+answer.finish;
    item.append(label,out,proof);el('history').append(item);
    el('question').value='';el('status').textContent='Answer ready';
  }catch(error){el('status').textContent=String(error.message);}
  finally{setBusy(false);}
});
el('reset').addEventListener('click',async()=>{
  if(busy)return;
  setBusy(true);
  try{
    if(session){const result=await post('/chat/reset',{session,revision});revision=result.revision;}
    clear();el('status').textContent='Conversation reset. Choose an image.';
  }catch(e){
    if(String(e.message)===err.stale_revision){session=null;revision=0;clear();el('status').textContent='Session changed. Choose an image to start again.';}
    else el('status').textContent=e.message;
  }finally{setBusy(false);}
});
