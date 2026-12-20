/* Pure helpers for static, consent-based sharing. No OAuth or third-party SDK. */
(() => {
"use strict";
function personalURL(pageURL,login){
 const url=new URL(pageURL);
 const handle=login??url.searchParams.get("user");
 url.search="";url.hash="";
 if(handle)url.searchParams.set("user",handle);
 return url.href;
}
function linkedinURL(message){
 // Open the normal composer, not LinkedIn's link-only sharing dialog.
 // Text prefill is best effort; the user attaches the downloaded PNG.
 const endpoint=new URL("https://www.linkedin.com/feed/");
 endpoint.searchParams.set("shareActive","true");
 if(message)endpoint.searchParams.set("text",message);
 return endpoint.href;
}
function filename(year,login){return "kubeflow-"+year+"-"+login+".png"}
function caption(meta,person,mode){
 const s=person.stats||{},actions=[];
 if(s.merged>0)actions.push("contribute changes");
 else if(s.opened>0)actions.push("propose changes");
 if(s.reviewed>0)actions.push("review others’ work");
 if(s.issues>0)actions.push("report issues");
 const activity=actions.length===1?actions[0]:actions.length===2?actions.join(" and "):actions.slice(0,-1).join(", ")+", and "+actions[actions.length-1];
 const opening=person.newcomer
  ? "🌱 "+meta.year+" was a new milestone in my open source journey. I'm excited to be part of the Kubeflow community!"
  : mode==="impact"
    ? "I'm proud to have contributed to Kubeflow in "+meta.year+" and to be part of a community shaping the future of open AI and ML on Kubernetes."
    : "I'm grateful to have been part of the Kubeflow community in "+meta.year+", contributing to open source AI and ML on Kubernetes.";
 const lines=[opening];
 if(actions.length)lines.push("Along the way, I had the opportunity to "+activity+".");
 lines.push("Thank you to everyone in the community who shared their knowledge and time. Here’s to another year of building in the open!");
 lines.push("#Kubeflow #KubeflowWrapped"+meta.year+" #OpenSource #CNCF #Kubernetes #MLOps");
 if(meta.demo)lines.unshift("Demo card — fictional data.");
 return lines.join("\n\n");
}
window.YearbookShare={personalURL,linkedinURL,filename,caption};
})();
