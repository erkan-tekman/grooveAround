const $ = id => document.getElementById(id);
let tracks = [], scrubbing = false, busy = false;
const fmt = s => s == null ? "—" : Math.floor(s/60)+":"+String(Math.floor(s%60)).padStart(2,"0");
async function api(path, body) {
  const r = await fetch(path, body === undefined ? {} : {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
  if(!r.ok) throw Error((await r.json()).error || "Request failed");
  return r.json();
}
function render(s){
  const t = tracks.find(t=>t.id===s.track_id);
  if(!t) return;
  $("title").textContent=t.title; $("artist").textContent=t.artist;
  $("elapsed").textContent=fmt(s.position); $("duration").textContent=fmt(s.duration);
  if(!scrubbing){$("position").max=Math.max(1,(s.duration??1)-0.01);$("position").value=s.position;}
  $("position").disabled=busy || s.duration==null || !["playing","stopped"].includes(s.state);
  $("play").textContent=s.play_label; $("play").disabled=busy||s.state==="playing";
  $("stop").disabled=busy||s.state!=="playing";
  $("state").textContent=s.state==="flip"?"Flip record · Side "+s.side:s.state==="finished"?"Record finished":s.state==="playing"?"Playing · Side "+s.side:"Stopped · Side "+s.side;
  for(const b of document.querySelectorAll("[data-track]")){b.classList.toggle("active",b.dataset.track===s.track_id);b.disabled=busy;}
}
function error(e){$("connection").textContent="Disconnected";$("state").textContent=e.message;}
async function command(action, params={}){
  if(busy)return;
  busy=true;
  try { const s=await api("/api/control",{action,...params});busy=false;render(s);$("connection").textContent="Demo"; }
  catch(e){busy=false;error(e);}
}
async function refresh(){
  if(busy)return;
  try{const s=await api("/api/status");if(!busy){render(s);$("connection").textContent="Demo";}}catch(e){error(e);}
}
async function boot(){
  tracks=(await api("/api/tracks")).tracks;
  let side;
  for(const t of tracks){
    if(t.side!==side){side=t.side;const h=document.createElement("h3");h.className="around-section-title side";h.textContent="SIDE "+side;$("tracks").append(h);}
    const b=document.createElement("button");b.className="around-list-row";b.dataset.track=t.id;
    const n=document.createElement("span");n.className="track-name";n.textContent=t.title;
    const d=document.createElement("span");d.className="track-time";d.textContent=fmt(t.duration);
    b.append(n,d);b.onclick=()=>command("select",{track_id:t.id});$("tracks").append(b);
  }
  $("play").onclick=()=>command("play");$("stop").onclick=()=>command("stop");
  $("position").oninput=()=>{scrubbing=true;$("elapsed").textContent=fmt(Number($("position").value));};
  $("position").onchange=()=>{scrubbing=false;command("seek",{position:Number($("position").value)});};
  await refresh();setInterval(refresh,1000);
}
boot().catch(error);
