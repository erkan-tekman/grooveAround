const $ = id => document.getElementById(id);
let tracks = [], scrubbing = false, busy = false, remaining = false, lastStatus = null, requestVersion = 0, refreshing = false;
const fmt = s => s == null ? "—" : Math.floor(s/60)+":"+String(Math.floor(s%60)).padStart(2,"0");
async function api(path, body) {
    const r = await fetch(path, body === undefined ? {} : {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
    if(!r.ok) throw Error((await r.json()).error || "Request failed");
    return r.json();
}
function showTime(position,duration) {
    $("elapsed").textContent=fmt(position);
    $("duration").textContent=remaining&&duration!=null?"−"+fmt(Math.max(0,duration-position)):fmt(duration);
    $("duration").setAttribute("aria-pressed",String(remaining));
}
function render(s){
    const t = tracks.find(t=>t.id===s.track_id);
    if(!t) return;
    lastStatus=s;
    $("trackname").textContent=t.title;
    $("trackartist").textContent=t.artist;
    $("trackartist").hidden=!t.artist;
    $("player").dataset.playing=String(s.state==="playing");
    if(!scrubbing) {
        showTime(s.position,s.duration);
        $("position").max=Math.max(0.1,(s.duration??1)-0.1);
        $("position").value=s.position;
        $("progress").max=s.duration??1;
        $("progress").value=s.duration==null?0:s.position;
    }
    const playing=s.state==="playing"||s.state==="gap";
    $("position").disabled=busy||s.duration==null||!["playing","stopped"].includes(s.state);
    $("play").disabled=busy||playing;
    $("play").setAttribute("aria-label",s.play_label);
    $("play").title=s.play_label;
    $("play-label").textContent=s.play_label;
    $("play-label").hidden=s.play_label==="Play";
    $("stop").disabled=busy||!playing;
    const labels={flip:"FLIP RECORD · SIDE "+s.side,finished:"RECORD FINISHED",playing:"PLAYING · SIDE "+s.side,gap:"BETWEEN TRACKS · SIDE "+s.side,stopped:"STOPPED · SIDE "+s.side};
    $("state").textContent=labels[s.state]??s.state.toUpperCase();
    for(const b of document.querySelectorAll("[data-track]")){
        const active=b.dataset.track===s.track_id;
        b.classList.toggle("active",active);
        if(active)b.setAttribute("aria-current","true");else b.removeAttribute("aria-current");
        b.querySelector(".equalizer").hidden=!active;
        b.querySelector(".track-number").hidden=active;
        b.disabled=busy;
    }
    $("connection").textContent="Demo";
    $("error").textContent="";
}
function error(e){
    $("connection").textContent="Offline";$("state").textContent="OFFLINE";$("error").textContent=e.message;
    $("player").dataset.playing="false";
    $("position").disabled=true;
    document.querySelectorAll(".controls button, #tracks button").forEach(b=>b.disabled=true);
}
async function command(action, params={}){
    if(busy)return;
    busy=true;requestVersion++;if(lastStatus)render(lastStatus);
    try {const s=await api("/api/control",{action,...params});busy=false;render(s);}
    catch(e){busy=false;error(e);}
}
async function refresh(){
    if(busy||refreshing)return;
    refreshing=true;
    const version=requestVersion;
    try{const s=await api("/api/status");if(!busy&&version===requestVersion)render(s);}
    catch(e){if(!busy&&version===requestVersion)error(e);}
    finally{refreshing=false;}
}
async function boot(){
    tracks=(await api("/api/tracks")).tracks;
    let side,pos=0;
    for(const t of tracks){
        if(t.side!==side){side=t.side;pos=0;const h=document.createElement("h3");h.className="section-title side-title";h.textContent="SIDE "+side;$("tracks").append(h);}
        const b=document.createElement("button");b.className="track around-list-row";b.dataset.track=t.id;b.type="button";
        const number=document.createElement("span");number.className="number";
        const numberText=document.createElement("span");numberText.className="track-number";numberText.textContent=side+(++pos);
        const eq=document.createElement("span");eq.className="equalizer";eq.hidden=true;eq.setAttribute("aria-hidden","true");
        for(let i=0;i<3;i++)eq.append(document.createElement("i"));
        number.append(numberText,eq);
        const n=document.createElement("span");n.className="name";n.textContent=t.title+(t.artist&&t.artist!==$("artist").textContent?" · "+t.artist:"");
        const d=document.createElement("span");d.className="length";d.textContent=fmt(t.duration);
        b.append(number,n,d);b.onclick=()=>command("select",{track_id:t.id});$("tracks").append(b);
    }
    $("play").onclick=()=>command("play");$("stop").onclick=()=>command("stop");
    $("duration").onclick=()=>{remaining=!remaining;if(lastStatus)showTime(lastStatus.position,lastStatus.duration)};
    $("position").oninput=()=>{scrubbing=true;const p=Number($("position").value);$("progress").value=p;showTime(p,lastStatus?.duration);};
    $("position").onchange=()=>{scrubbing=false;command("seek",{position:Number($("position").value)});};
    $("position").addEventListener("pointercancel",()=>{scrubbing=false;if(lastStatus)render(lastStatus)});
    await refresh();setInterval(refresh,1000);
}
boot().catch(error);
