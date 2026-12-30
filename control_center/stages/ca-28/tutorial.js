"use strict";
const get = id => document.getElementById(id);
const maps = tutorialSheet.ms;
const change = maps.GradientWise.map((v,i) => v - maps.RegionWise[i]);
const field = get("field");
const mix = (a,b,t) => "rgb("+a.map((v,i)=>Math.round(v+(b[i]-v)*t)).join(",")+")";
const warm = [169,64,22], neutral = [249,244,213], cool = [24,76,121];
function drawMap() {
  const mode = get("mode").value;
  const delta = mode === "delta";
  const values = delta ? change : maps[mode];
  const [min,max] = delta ? [-5,5] : [160,216];
  const color = v => {
    const q = Math.min(1,Math.max(0,(v-min)/(max-min)));
    return q < .5 ? mix(cool,neutral,q*2) : mix(neutral,warm,2*q-1);
  };
  get("scale").style.background = "linear-gradient(to right,"+[min,(min+max)/2,max].map(color).join(",")+")";
  get("low").textContent = min+" ms";
  get("high").textContent = max+" ms";
  const x = +get("x").value, y = +get("y").value;
  const n = x+21*y;
  field.innerHTML = values.map((v,i) => {
    const px = (i%21)*20, py = (20-Math.floor(i/21))*20;
    return `<rect x="${px}" y="${py}" width="20" height="20" fill="${color(v)}"><title>Node ${i} · ${v.toFixed(3)} ms</title></rect>`;
  }).join("") + `<path d="M120 0V420" stroke="#152a2b" stroke-width="2" stroke-dasharray="6 4"/><circle cx="${10+x*20}" cy="${410-y*20}" r="8" fill="none" stroke="white" stroke-width="4"/><circle cx="${10+x*20}" cy="${410-y*20}" r="8" fill="none" stroke="#142927" stroke-width="2"/>`;
  get("location").textContent = `Node ${n} · (${x/2}, ${y/2}) mm`;
  get("zone").textContent = x < 6 ? "Direct stimulus · Excluded from the task" : "Propagated response · Included in the task";
  get("values").innerHTML = [["Four bands",maps.RegionWise[n]],["Smooth gradient",maps.GradientWise[n]],["Change",change[n]]].map(([label,v])=>`<div><dt>${label}</dt><dd>${v.toFixed(3)} ms</dd></div>`).join("");
}
field.addEventListener("click",event=>{
  const rect = field.getBoundingClientRect();
  const cell = v => Math.max(0,Math.min(20,Math.floor(21*v)));
  get("x").value = cell((event.clientX-rect.left)/rect.width);
  get("y").value = 20-cell((event.clientY-rect.top)/rect.height);
  drawMap();
});
for (const key of ["mode","x","y"]) get(key).addEventListener("input",drawMap);
drawMap();

function drawCurves() {
  const mode=get("signal").value, vm=mode==="voltage";
  const ticks=vm ? [-100,-50,0,50] : [0,35,70,105,140];
  const X=t=>58+(t+10)*1.28, Y=v=>233-208*(v-ticks[0])/(ticks.at(-1)-ticks[0]);
  let svg=ticks.map(t=>`<path d="M58 ${Y(t)}h640" stroke="#d8dfd6"/><text x="48" y="${Y(t)+5}" text-anchor="end">${t}</text>`).join("");
  svg+=[0,100,200,300,400,490].map(t=>`<text x="${X(t)}" y="252" text-anchor="middle">${t}</text>`).join("");
  svg+='<text x="375" y="276" text-anchor="middle">Time from stimulus (ms)</text>';
  let legend="";
  for (const [name,label,color] of [["stress_niederer11","Niederer 2011","#205f94"],["stress_land17","Land 2017","#ac481a"]]) {
    const group = tutorialBeats[name][get("stretchValue").value];
    const tension=group.Tension_kPa;
    const baseline=tension.slice(0,10).reduce((a,b)=>a+b,0)/10;
    const values=vm ? group.Vm_mV : tension.map(v=>v-(mode==="corrected"?baseline:0));
    const d=values.map((v,i)=>(i===0?"M":"L")+X(i-10).toFixed(2)+" "+Y(v).toFixed(2)).join(" ");
    const peak=Math.max(...tension.slice(10,311)), index=tension.indexOf(peak,10);
    svg+=`<path d="${d}" stroke="${color}" stroke-width="2.6" ${vm && name==="stress_land17"?'stroke-dasharray="6 5"':""} fill="none"/>`;
    if (!vm) svg+=`<circle r="4.5" cx="${X(index-10)}" cy="${Y(values[index])}" fill="${color}"/>`;
    legend+=`<div style="border-color:${color}"><b>${label}</b><br>Tension amplitude ${(peak-baseline).toFixed(2)} kPa<br>Peak at ${index-10} ms</div>`;
  }
  get("curves").innerHTML=svg;
  get("legend").innerHTML=legend;
}
for (const key of ["stretchValue","signal"]) get(key).addEventListener("change",drawCurves);
drawCurves();
