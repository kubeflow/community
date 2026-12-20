/* Original, dependency-free 1080x1350 Kubeflow Yearbook share card. */
(() => {
"use strict";
const W=1080,H=1350,F="Arial, sans-serif";
const colors={
 journey:{bg:"#112C31",top:"#154743",dark:"#0D2A2D",ink:"#F7FBF5",muted:"#C1D9D2",accent:"#A4F3B9",second:"#E2F99C",line:"#527E77",tile:"#193F40"},
 community:{bg:"#1A2552",top:"#2A3A7A",dark:"#121A3D",ink:"#F7F9FF",muted:"#C5D0F0",accent:"#A9C4FF",second:"#FFE2A5",line:"#5A6BA8",tile:"#26336E"},
 impact:{bg:"#101D3A",top:"#193C68",dark:"#101D35",ink:"#F4F8FF",muted:"#B7CBE3",accent:"#72E4F6",second:"#FFDE88",line:"#45658C",tile:"#1C3453"}
};
function txt(c,s,x,y,o={}){c.font=(o.weight||"normal")+" "+(o.size||28)+"px "+F;c.fillStyle=o.color||"#fff";c.textAlign=o.align||"left";c.textBaseline="alphabetic";c.fillText(String(s),x,y)}
function fit(c,s,x,y,w,o={}){let size=o.size||28,label=String(s??"");for(;size>18;size-=1){c.font=(o.weight||"normal")+" "+size+"px "+F;if(c.measureText(label).width<=w)break}while(label&&c.measureText(label).width>w)label=label.slice(0,-1);if(label!==String(s??"")){while(label&&c.measureText(label+"…").width>w)label=label.slice(0,-1);label+="…"}txt(c,label,x,y,{...o,size})}
function line(c,x,y,x2,y2,color,width=1){c.beginPath();c.moveTo(x,y);c.lineTo(x2,y2);c.lineWidth=width;c.strokeStyle=color;c.stroke()}
function box(c,x,y,w,h,r,fill,stroke){c.beginPath();c.roundRect(x,y,w,h,r);if(fill){c.fillStyle=fill;c.fill()}if(stroke){c.strokeStyle=stroke;c.lineWidth=1.3;c.stroke()}}
function circle(c,x,y,r,fill,stroke){c.beginPath();c.arc(x,y,r,0,2*Math.PI);if(fill){c.fillStyle=fill;c.fill()}if(stroke){c.strokeStyle=stroke;c.lineWidth=2;c.stroke()}}
function gradient(c,x,y,x2,y2,stops){let g=c.createLinearGradient(x,y,x2,y2);for(const [a,b] of stops)g.addColorStop(a,b);return g}
function number(n){return new Intl.NumberFormat("en-US").format(n||0)}
function img(url){return new Promise(resolve=>{if(typeof Image==="undefined"||!/^https:\/\/avatars\.githubusercontent\.com\//i.test(url||""))return resolve(null);let im=new Image(),done=false;let end=v=>{if(!done){done=true;clearTimeout(timer);resolve(v)}};const timer=setTimeout(()=>end(null),1900);im.crossOrigin="anonymous";im.onload=()=>end(im);im.onerror=()=>end(null);im.src=url})}
function avatar(c,img,login,x,y,r,p){circle(c,x,y,r+4,p.dark,p.accent);c.save();c.beginPath();c.arc(x,y,r,0,2*Math.PI);c.clip();if(img){let w=img.naturalWidth||img.width,h=img.naturalHeight||img.height,d=Math.min(w,h);c.drawImage(img,(w-d)/2,(h-d)/2,d,d,x-r,y-r,r*2,r*2)}else{circle(c,x,y,r,p.tile);txt(c,(login||"?").slice(0,2).toUpperCase(),x,y+r*.35,{size:r*.76,weight:"bold",color:p.accent,align:"center"})}c.restore()}
function symbol(c,kind,x,y,p){c.save();c.translate(x,y);c.strokeStyle=p.accent;c.fillStyle=p.accent;c.lineCap="round";c.lineJoin="round";c.lineWidth=3.5;
 const path=points=>{c.beginPath();c.moveTo(...points[0]);for(let i=1;i<points.length;i++)c.lineTo(...points[i]);c.stroke()};
 if(/First/.test(kind)){path([[-10,13],[0,-13],[10,13]]);path([[-10,3],[10,3]]);circle(c,0,-14,3,p.second)}
 else if(/Review|Eyes/.test(kind)){path([[-14,0],[-5,9],[14,-12]]);path([[-7,-2],[-4,1],[7,-10]])}
 else if(/Knowledge/.test(kind)){path([[-14,-11],[-2,-9],[0,-3],[2,-9],[14,-11],[14,10],[2,12],[0,15],[-2,12],[-14,10],[-14,-11]]);path([[0,-3],[0,15]])}
 else if(/Helping|Bridge/.test(kind)){path([[-10,10],[0,-9],[10,10],[-10,10]]);for(const [a,b] of [[-10,10],[0,-9],[10,10]])circle(c,a,b,4,p.second)}
 else if(/Inference|Code|Release/.test(kind)){path([[-5,-12],[-15,0],[-5,12]]);path([[5,-12],[15,0],[5,12]]);path([[3,-14],[-3,14]])}
 else{path([[-12,0],[0,-12],[12,0],[0,12],[-12,0]]);circle(c,0,0,4,p.second)}c.restore()}
function bestRank(r){return Object.entries(r.ranks||{}).filter(([,v])=>v.population>=10&&v.top_percent<=10).sort((a,b)=>a[1].top_percent-b[1].top_percent||a[0].localeCompare(b[0]))[0]}
const IMPACT_BADGES=new Set(["Pillar of Kubeflow","Review Champion","Community Mentor","Master Architect"]);
function profileMode(r){
 if(r.newcomer)return "journey";
 if(bestRank(r)||(r.badges||[]).some(b=>IMPACT_BADGES.has(b)))return "impact";
 return "community";
}
function topology(c,p,art){
 const g=gradient(c,0,0,W,H,[[0,p.top],[.44,p.bg],[1,p.dark]]);c.fillStyle=g;c.fillRect(0,0,W,H);
 if(art){
  // Feather the illustration into the background without a rectangular edge.
  c.save();const w=550,h=380,step=10;
  for(let x=0;x<w;x+=step)for(let y=0;y<h;y+=step){
   const fade=Math.min(1,(x+step/2)/220)*Math.min(1,(y+step/2)/65,(h-y-step/2)/95);
   c.globalAlpha=.55*Math.max(0,fade);
   c.drawImage(art,395+x*685/w,230+y*575/h,Math.min(step,w-x)*685/w,Math.min(step,h-y)*575/h,530+x,102+y,Math.min(step,w-x),Math.min(step,h-y));
  }c.restore();
 }
 // Original pipeline-graph topology, used as a subtle upper-right brand texture.
 c.save();c.globalAlpha=.17;c.translate(900,110);c.rotate(-.3);
 for(let i=0;i<7;i++){let x=i*43-100;line(c,x,-120,x,370,p.accent,2)}
 for(let i=0;i<6;i++){let y=i*68-95;line(c,-145,y,220,y,p.accent,2)}
 for(let i=0;i<5;i++){let x=(i%3)*43-57,y=i*68-95;circle(c,x,y,9,p.accent);circle(c,x,y,17,null,p.accent)}
 c.restore();
 // Distinctive asymmetric top edge and narrow accent rule.
 c.fillStyle=p.accent;c.beginPath();c.moveTo(0,0);c.lineTo(600,0);c.lineTo(580,12);c.lineTo(0,12);c.closePath();c.fill();
}
function section(c,label,x,y,p){txt(c,label,x,y,{size:23,weight:"bold",color:p.muted})}
function wrap(c,s,x,y,w,p,size=26){let words=String(s).split(/\s+/),lineText="",lines=[];c.font=size+"px "+F;for(let word of words){if(lineText&&c.measureText(lineText+" "+word).width>w){lines.push(lineText);lineText=word}else lineText+=(lineText?" ":"")+word}if(lineText)lines.push(lineText);lines.slice(0,2).forEach((v,i)=>fit(c,v+(i===1&&lines.length>2?"…":""),x,y+i*(size+9),w,{size,color:p.ink}));}
function date(s){return new Date(s).toLocaleDateString("en-US",{month:"long",day:"numeric",year:"numeric",timeZone:"UTC"})}
const artCache=new Map();
function localImage(file){
 if(typeof Image==="undefined")return Promise.resolve(null);
 if(!artCache.has(file))artCache.set(file,new Promise(resolve=>{
  const im=new Image();let done=false;const end=v=>{if(!done){done=true;clearTimeout(timer);resolve(v)}};
  const timer=setTimeout(()=>end(null),2000);im.onload=()=>end(im);im.onerror=()=>end(null);im.src="assets/"+file;
 }));
 return artCache.get(file);
}
function artwork(mode){return localImage(mode==="journey"?"journey.jpg":"impact.jpg")}
async function draw(canvas,r,meta,community,stillCurrent=()=>true,people=[],artOverride,rules=[],logoOverride){
 const mode=profileMode(r),p=colors[mode],journey=mode==="journey",impact=mode==="impact",collabs=(r.collaborators||[]).slice(0,4);
 const byLogin=new Map((Array.isArray(people)?people:[]).map(v=>[v.login.toLowerCase(),v]));
 const [art,logo,head,...faces]=await Promise.all([artOverride===undefined?artwork(mode):Promise.resolve(artOverride),logoOverride===undefined?localImage("kubeflow-horizontal-white.svg"):Promise.resolve(logoOverride),img(r.avatar),...collabs.map(v=>img(byLogin.get(v.login.toLowerCase())?.avatar))]);
 if(!stillCurrent())return false;canvas.width=W;canvas.height=H;const c=canvas.getContext("2d");topology(c,p,art);
 // Header/profile
 // Official Kubeflow logo (CNCF artwork), white variant for the dark card. Falls back to a text wordmark if it can't load.
 const brandX=58;
 if(logo){c.drawImage(logo,44,8,190,95);}
 else{txt(c,"kubeflow",brandX,65,{size:44,weight:"bold",color:p.ink})}
 const lx=logo?250:brandX+c.measureText("kubeflow").width+16;
 txt(c,"YEARBOOK",lx,60,{size:30,weight:"bold",color:p.accent});
 txt(c,"A CNCF Graduated Project",logo?250:brandX,90,{size:20,weight:"bold",color:p.muted});
 txt(c,String(meta.year),1020,83,{size:56,weight:"bold",color:p.ink,align:"right"});
 line(c,58,107,1022,107,p.line,1.5);
 avatar(c,head,r.login,119,187,53,p);fit(c,r.name||r.login,196,180,820,{size:51,weight:"bold",color:p.ink});fit(c,"@"+r.login,198,217,800,{size:30,color:p.muted});
 // Recognition and playful individual roles are the focal point.
 let rank=bestRank(r),recognition=journey?"CLASS OF "+meta.year+"  /  FIRST MERGED PR":impact&&rank?"TOP "+rank[1].top_percent+"% OF "+number(rank[1].population)+(rank[0]==="reviewed"?" REVIEW CONTRIBUTORS":" MERGED-PR AUTHORS"):impact?"YOUR CONTRIBUTIONS MADE A DIFFERENCE":"BUILDING OPEN SOURCE TOGETHER";
 fit(c,recognition,60,280,960,{size:28,weight:"bold",color:p.second});
 const icons=new Map((rules||[]).map(v=>[v.name,v.icon]));
 const badges=(r.badges||[]).slice(0,3);const featured=badges.length?badges:["Open Source Explorer"];
 for(let i=0;i<featured.length;i++){const yy=featured.length===1?395:featured.length===2?365+i*70:345+i*59;box(c,60,yy-38,49,49,12,p.tile,p.line);const icon=icons.get(featured[i]);if(icon){c.font="31px 'Apple Color Emoji', 'Segoe UI Emoji', 'Noto Color Emoji', sans-serif";c.textAlign="center";c.textBaseline="middle";c.fillStyle=p.accent;c.fillText(icon,84,yy-13)}else symbol(c,featured[i],84,yy-14,p);fit(c,featured[i],126,yy,880,{size:49,weight:"bold",color:i===0?p.accent:p.ink})}
 line(c,60,482,1020,482,p.line,1.5);
 // A bold, modular scoreboard, designed to be legible at social-feed size.
 const s=r.stats;
 let candidates=!impact?[[s.merged,"PRs merged"],[s.collaborators,"Collaborators"],[s.reviewed,"PRs reviewed"],[s.weeks,"Active weeks"]]:[[s.merged,"PRs merged"],[s.reviewed,"PRs reviewed"],[s.newcomers,"New authors reviewed"],[s.collaborators,"Collaborators"]];
 candidates.push([s.opened,"PRs opened"],[s.issues,"Issues opened"],[s.weeks,"Active weeks"],[s.approved,"Positive reviews"]);
 let metrics=[];for(const m of candidates)if(m[0]>0&&!metrics.some(v=>v[1]===m[1]))metrics.push(m);
 metrics=metrics.slice(0,4);
 for(let i=0;i<metrics.length;i++){let few=metrics.length<=2,full=metrics.length===1||(metrics.length===3&&i===2),x=60+(i%2)*486,y=507+Math.floor(i/2)*139,w=full?960:474,h=few?266:127;
 box(c,x,y,w,h,17,p.tile);fit(c,number(metrics[i][0]),x+22,y+(few?145:75),w-48,{size:few?105:72,weight:"bold",color:i<2?p.accent:p.ink});fit(c,metrics[i][1],x+24,y+(few?196:106),w-48,{size:few?34:25,color:p.muted})}
 // Two complementary stories: areas of work, and actual people.
 const detailY=829;section(c,journey&&r.newcomer&&r.first?"YOUR FIRST MERGED PR":"YOUR TOP AREAS",60,detailY,p);
 section(c,"YOUR COLLABORATORS",565,detailY,p);
 line(c,540,850,540,1086,p.line,1);
 if(journey&&r.newcomer&&r.first){
  fit(c,date(r.first.date),60,876,457,{size:36,weight:"bold",color:p.ink});wrap(c,r.first.title||"Your first merged PR",60,916,455,p,26);
  if(r.first_reviewer){txt(c,"First reviewer",60,1014,{size:22,color:p.muted});fit(c,"@"+r.first_reviewer,60,1047,455,{size:29,weight:"bold",color:p.accent})}
 }else{
  const items=[...(r.components||[])].sort((a,b)=>b.count-a.count||a.name.localeCompare(b.name)).slice(0,4);
  if(items.length)items.forEach((a,i)=>{let y=873+58*i;fit(c,a.name,60,y,390,{size:29,weight:"bold",color:p.ink});let bw=425*Math.min(1,Math.max(0,a.count/(items[0].count||1)));box(c,60,y+12,Math.max(8,bw),5,3,p.accent)});
  else wrap(c,"Making open source better, one contribution at a time.",60,876,455,p,28)
 }
 if(collabs.length)collabs.forEach((a,i)=>{let y=879+i*58;avatar(c,faces[i],a.login,588,y-9,17,p);fit(c,"@"+a.login,618,y,400,{size:27,weight:"bold",color:p.ink})});
 else wrap(c,"Your next collaboration is a new opportunity.",565,876,450,p,27);
 // Closing celebration.
 line(c,60,1102,1020,1102,p.line,1.5);
 const phrase=journey?"Your first PR. Our shared future.":impact?"You helped build the future of open AI.":"You showed up. You made a difference.";
 fit(c,phrase,60,1168,960,{size:45,weight:"bold",color:p.ink});txt(c,"Thank you for building Kubeflow.",60,1210,{size:30,color:p.accent});
 txt(c,"#KubeflowWrapped"+meta.year,60,1260,{size:27,weight:"bold",color:p.second});
 txt(c,"cncf.io/projects/kubeflow/",1020,1260,{size:23,weight:"bold",color:p.ink,align:"right"});
 txt(c,"kubeflow.org",60,1290,{size:23,weight:"bold",color:p.ink});
 txt(c,"Independent community yearbook",1020,1290,{size:18,color:p.muted,align:"right"});
 txt(c,"Data through "+String(meta.as_of||"").slice(0,10)+" UTC",60,1318,{size:18,color:p.muted});
 if(meta.demo)txt(c,"DEMO · FICTIONAL DATA",1020,1318,{size:18,weight:"bold",color:p.second,align:"right"});else if(typeof location!=="undefined")fit(c,location.host+location.pathname.replace(/index\.html$/,""),1020,1318,520,{size:17,color:p.muted,align:"right"});
 return true;
}
window.YearbookPoster={draw,profileMode};
})();
