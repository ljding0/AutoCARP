"use strict";
const byId = id => document.getElementById(id);
const {fields, cells} = recordings;
const labels = ["Transmembrane · rising", "Extracellular · falling"];
let x = 49, y = 25;
const maps = fields.map((values, k) => {
  const panel = document.createElement("figure");
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 510;
  canvas.tabIndex = 0;
  canvas.setAttribute("aria-label", labels[k] + ". Select a node with the arrow keys.");
  const title = document.createElement("figcaption");
  title.textContent = labels[k];
  panel.append(canvas, title);
  document.querySelector(".maps").append(panel);
  canvas.onpointermove = canvas.onclick = e => {
    const b = canvas.getBoundingClientRect();
    x = Math.min(50, Math.max(0, Math.floor(51 * (e.clientX - b.left) / b.width)));
    y = 50 - Math.min(50, Math.max(0, Math.floor(51 * (e.clientY - b.top) / b.height)));
    draw();
  };
  canvas.onkeydown = e => {
    const dir = {ArrowRight:[1,0], ArrowLeft:[-1,0], ArrowUp:[0,1], ArrowDown:[0,-1]}[e.key];
    if (!dir) return;
    e.preventDefault();
    x = Math.max(0, Math.min(50, x + dir[0]));
    y = Math.max(0, Math.min(50, y + dir[1]));
    draw();
  };
  const surface = canvas.getContext("2d");
  values.forEach((t, i) => {
    const f = t / 22;
    surface.fillStyle = t === null ? "#d5d7d5" : `rgb(${253-228*f},${210-138*f},${105-32*f})`;
    surface.fillRect(10*(i%51), 500-10*Math.floor(i/51), 10, 10);
  });
  return {surface, raster:surface.getImageData(0,0,510,510)};
});
function draw() {
  for (const {surface, raster} of maps) {
    surface.putImageData(raster,0,0);
    surface.lineWidth = 4;
    for (const [size,color] of [[12,"#172e2a"],[8,"white"]]) {
      surface.beginPath();
      surface.arc(x*10+5,505-y*10,size,0,Math.PI*2);
      surface.strokeStyle = color;
      surface.stroke();
    }
  }
  const i = y*51+x;
  const ms = t => t === null ? "no crossing" : t.toFixed(2)+" ms";
  byId("node").textContent = `Node ${i} at (${(x/5).toFixed(1)}, ${(y/5).toFixed(1)}) mm · Vm ${ms(fields[0][i])} · φe ${ms(fields[1][i])}`;
}
draw();
const choices = ["gna","gsi"].map((key,k) => {
  const label = document.createElement("label");
  label.textContent = k ? "Gsi multiplier " : "GNa multiplier ";
  const select = document.createElement("select");
  const values = [...new Set(cells.map(c=>c[key]))].sort((a,b)=>a-b);
  for(const v of values) select.add(new Option(v.toFixed(1)+"×",v));
  select.value = k ? 2 : 1;
  label.append(select);
  document.querySelector(".choices").append(label);
  select.onchange = plot;
  return select;
});
function plot() {
  const choice = cells.find(c=>c.gna===+choices[0].value && c.gsi===+choices[1].value);
  const at = t => 58 + 1.35*t;
  const height = v => 245-(v+100)*1.45;
  let svg = '<text x="12" y="16">Vm (mV)</text><text x="363" y="293">Time (ms)</text>';
  for(const v of [-100,-50,0,50]) {
    svg += `<path stroke="#d9dfd8" d="M58 ${height(v)}H733"/><text text-anchor="end" x="48" y="${height(v)+4}">${v}</text>`;
  }
  for(let t=0;t<=500;t+=100) svg += `<text text-anchor="middle" x="${at(t)}" y="264">${t}</text>`;
  for(const c of [...cells.filter(c=>c!==choice),choice]) {
    const path = c.vm.map((v,i)=>at(i).toFixed(2)+","+height(v).toFixed(3)).join(" ");
    svg += `<polyline points="${path}" stroke="${c===choice?'#006455':'#bec6c0'}" stroke-width="${c===choice?3:1.4}" fill="none"/>`;
  }
  byId("beats").innerHTML = svg;
  const peak = Math.max(...choice.vm.slice(1,62));
  byId("detail").textContent = `Selected trace · peak ${peak.toFixed(2)} mV · amplitude ${(peak-choice.vm[0]).toFixed(2)} mV`;
}
plot();
