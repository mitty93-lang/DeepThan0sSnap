"use strict";
const $=id=>document.getElementById(id);
const storage="threadharbor-v1";
let rows=[];
let pending=false;
function save(){try{localStorage.setItem(storage,JSON.stringify(rows));}catch(_){$("status").textContent="Browser history could not be saved.";}}
try{const d=JSON.parse(localStorage.getItem(storage)||"[]");if(Array.isArray(d)&&d.length<=16&&d.length%2===0&&d.every((r,i)=>r&&r.role===(i%2?"assistant":"user")&&typeof r.content==="string"))rows=d;}catch(_){}
function show(){
 const target=$("messages");
 target.replaceChildren(...rows.map(r=>{
  const li=document.createElement("li");
  li.className=r.role;
  const name=document.createElement("strong");name.textContent=r.role==="user"?"You":"Assistant";
  const p=document.createElement("p");p.textContent=r.content;
  li.append(name,p);return li;
 }));
}
show();
$("clear").addEventListener("click",()=>{if(pending||!window.confirm("Clear this conversation from the browser?"))return;rows=[];save();show();$("status").textContent="Conversation cleared.";});
$("form").addEventListener("submit",async e=>{
 e.preventDefault();if(pending)return;
 const text=$("message").value.trim();const f=$("file").files[0];if(!text)return;
 if(rows.length>=16){$("status").textContent="Clear the conversation before adding another turn.";return;}
 pending=true;$("send").disabled=true;$("clear").disabled=true;$("status").textContent="Waiting for the local model…";
 try{
  let content=text;
  if(f){
   if(f.size>2000)throw Error("Use a text file of 2000 bytes or less.");
   const buffer=await f.arrayBuffer();
   content+="\n\nAttached text:\n"+new TextDecoder("utf-8",{fatal:true}).decode(buffer);
  }
  const packet=[...rows,{role:"user",content}];
  const res=await fetch("/api/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({messages:packet})});
  const answer=await res.json();if(!res.ok)throw Error(answer.error||"Chat request failed.");
  rows=[...packet,{role:"assistant",content:answer.answer}];$("message").value="";$("file").value="";show();
  $("status").textContent=answer.limited?"Reply reached the local token limit.":"Reply ready.";
  save();
 }catch(err){$("status").textContent=err.message||"Chat request failed.";}
 finally{pending=false;$("send").disabled=false;$("clear").disabled=false;$("message").focus();}
});
