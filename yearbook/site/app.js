(() => {
"use strict";
const $=s=>document.querySelector(s), el=(tag,content,cls)=>{const x=document.createElement(tag);if(content!==undefined)x.textContent=content;if(cls)x.className=cls;return x};
let data,selected,renderCounter=0,shareSnapshot=null;
const status=$("#lookup-status"),shareStatus=$("#share-status"),fmt=n=>new Intl.NumberFormat("en-US").format(n||0);
const handle=s=>String(s||"").trim().replace(/^@/,"").toLowerCase();
function valid(s){return /^[a-z\d](?:[a-z\d-]{0,37}[a-z\d])?$/i.test(s)}
function lookup(login,scroll=true){
 const normalized=handle(login);if(!valid(normalized)){status.textContent="Enter a valid GitHub handle.";return}
 const r=data?.people.find(p=>handle(p.login)===normalized);
 if(!r){selected=null;renderCounter++;resetShare();$("#result").hidden=true;status.textContent="No matching contributor in this edition. Check your handle or the dates covered.";return}
 selected=r;$("#handle").value=r.login;status.textContent="Your year is ready.";$("#result").hidden=false;
 $("#result-title").textContent=r.name||r.login;
 $("#result-summary").textContent="@"+r.login+" · "+(r.newcomer?"First merged PR in "+data.meta.year:"Kubeflow contributor");
 const rules=new Map((data.achievement_rules||[]).map(v=>[v.name,v]));
 const b=$("#badge-list");b.replaceChildren(...r.badges.map(v=>{const rule=rules.get(v),badge=el("span",(rule?.icon?rule.icon+" ":"")+v);if(rule)badge.title=rule.rule;return badge}));
 setURL();render();if(scroll)$("#result").scrollIntoView({behavior:"smooth",block:"start"});
}
function setURL(){if(!selected)return;history.replaceState(null,"",YearbookShare.personalURL(location.href,selected.login))}
async function render(){
 if(!selected)return;
 const serial=++renderCounter;resetShare();shareStatus.textContent="Preparing your PNG…";
 const s=selected;try{
  const ok=await YearbookPoster.draw($("#poster"),s,data.meta,data.community,()=>serial===renderCounter,data.people,undefined,data.achievement_rules);
  if(ok){
   const blob=await new Promise(resolve=>$("#poster").toBlob(resolve,"image/png"));
   if(serial!==renderCounter)return;
   if(!blob)throw Error("PNG encoding failed");
   const name=YearbookShare.filename(data.meta.year,s.login);
   shareSnapshot={blob,name,caption:YearbookShare.caption(data.meta,s,YearbookPoster.profileMode(s))};
   $("#download").disabled=false;
   const link=$("#linkedin-share");
   link.href=YearbookShare.linkedinURL(shareSnapshot.caption);
   link.setAttribute("aria-disabled","false");link.removeAttribute("tabindex");
   shareStatus.textContent="";
   $("#poster").setAttribute("aria-label",s.name+" yearbook poster: "+s.stats.merged+" merged PRs and "+s.stats.reviewed+" reviewed PRs.");
  }
 }catch(e){if(serial===renderCounter)shareStatus.textContent="Could not render the card. Please try again.";console.error(e)}
}
function avatar(r){const im=el("img");im.loading="lazy";im.alt="";if(/^https:\/\/avatars\.githubusercontent\.com\//i.test(r.avatar||""))im.src=r.avatar;im.addEventListener("error",()=>im.remove());return im}
function personButton(p){const b=el("button",undefined,"person");b.type="button";if(p.avatar)b.append(avatar(p));b.append(el("span",p.name||p.login),el("span","@"+p.login));b.addEventListener("click",()=>lookup(p.login));return b}
function showBoard(id,people){const list=$(id);list.replaceChildren();for(const p of people){const li=el("li"),b=el("button");b.type="button";b.append(el("span",String(p.rank).padStart(2,"0"),"rank"),el("span",p.name||p.login,"name"),el("strong",fmt(p.count)));b.addEventListener("click",()=>lookup(p.login));li.append(b);list.append(li)}if(!people.length)list.append(el("li","No qualifying activity in this edition."))}
function showEdition(){
 const m=data.meta,c=data.community;
 $("#achievement-rules").replaceChildren(...(data.achievement_rules||[]).map(v=>{const item=el("div",undefined,"achievement-rule");item.append(el("strong",v.icon+" "+v.name),el("p",v.rule));return item}));
 $("#hero-year").textContent=String(m.year);$("#edition").textContent="Kubeflow community · "+m.year+" edition"+(m.demo?" · DEMO":"");document.title="Kubeflow Yearbook "+m.year;
 $("#scope").textContent=m.repositories.length+" repositories · "+m.from.slice(0,10)+" to "+m.as_of.slice(0,10)+" UTC"+"";
 $("#class-title").textContent="Class of "+m.year;$("#repo-list").replaceChildren(...m.repositories.map(r=>{const li=el("li"),a=el("a",r);a.href="https://github.com/"+r;a.rel="noopener";li.append(a);return li}));
 const nums=$("#numbers");nums.replaceChildren();for(const [n,l] of [[c.contributors,"Active contributors"],[c.newcomers,"First-time PR authors"],[c.merged,"Merged PRs"],[c.reviewed,"Reviewer–PR count"]]){
  const d=el("div",undefined,"num");d.append(el("strong",fmt(n)),el("span",l));nums.append(d)}
 const nc=$("#newcomers");const all=data.people.filter(p=>p.newcomer).sort((a,b)=>a.first.date.localeCompare(b.first.date));nc.replaceChildren(...all.map(personButton));if(!all.length)nc.append(el("p","No new merged-PR authors in this edition."));
 showBoard("#merged-board",data.boards.merged);showBoard("#reviewed-board",data.boards.reviewed);
 $("#method-text").textContent=m.repositories.join(", ")+". "+c.review_definition+" "+c.newcomer_definition+" People who opted out (data/optout.txt) and bots are excluded.";
}
function showHistory(x){
 const d=el("details"),summary=el("summary",x.meta.year+" · "+fmt(x.community.contributors)+" active contributors · "+fmt(x.community.newcomers)+" newcomers");d.append(summary);
 const grid=el("div",undefined,"history-entry");
 for(const [label,rows] of [["Top code contributors",x.boards.merged],["Top review contributors",x.boards.reviewed],["New contributors",x.newcomers]]){
  const box=el("div");box.append(el("h4",label));const list=el("ol");for(const p of rows){const li=el("li"),a=el("a",p.name||p.login);a.href="https://github.com/"+encodeURIComponent(p.login);a.rel="noopener";li.append(a);if(p.count!==undefined)li.append(document.createTextNode(" · "+fmt(p.count)));list.append(li)}box.append(list);grid.append(box)
 }d.append(grid);$("#history-list").append(d)
}
async function load(){
 $("#unwrap").disabled=true;
 try{
  const response=await fetch("data/edition.json",{cache:"no-cache"});if(!response.ok)throw Error("edition unavailable");data=await response.json();
  if(!data.meta||!Array.isArray(data.people))throw Error("invalid edition");
  showEdition();$("#unwrap").disabled=false;status.textContent=data.meta.demo?"Demo edition — fictional contributors, not real Kubeflow statistics.":"Enter your handle to find your personal story.";
  const params=new URLSearchParams(location.search);if(params.get("user"))lookup(params.get("user"),false);
 }catch(e){status.textContent="The yearbook data has not been published yet.";$("#numbers").textContent="No published edition yet.";console.error(e)}
 try{
  const res=await fetch("data/history/index.json");if(!res.ok)throw Error("history unavailable");const years=await res.json();
  for(const y of years){if(!/^\d{4}$/.test(String(y)))continue;const r=await fetch("data/history/"+y+".json");if(r.ok)showHistory(await r.json())}
 }catch(e){console.warn(e)}
 if(!$("#history-list").children.length)$("#history-list").textContent="The archive will grow with each annual edition.";
}
$("#lookup").addEventListener("submit",e=>{e.preventDefault();lookup($("#handle").value)});
function resetShare(){
 shareSnapshot=null;$("#download").disabled=true;
 const link=$("#linkedin-share");
 link.removeAttribute("href");link.setAttribute("aria-disabled","true");link.setAttribute("tabindex","-1");
}
function downloadPNG(snapshot){
 if(!snapshot)return false;
 const url=URL.createObjectURL(snapshot.blob),a=el("a");a.href=url;a.download=snapshot.name;
 document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);return true;
}
$("#download").addEventListener("click",()=>{if(downloadPNG(shareSnapshot))shareStatus.textContent="Your PNG download is ready."});
$("#linkedin-share").addEventListener("click",e=>{
 if(!shareSnapshot)e.preventDefault();
});
load();
})();
