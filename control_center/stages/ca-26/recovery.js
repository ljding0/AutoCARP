"use strict";
const byId = id => document.getElementById(id);
const trace = byId("trace");
const fmt = n => n == null ? "Unavailable" : n.toFixed(2) + " ms";
function draw(tag, attrs, content) {
  const element = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, value);
  if (content != null) element.textContent = content;
  trace.append(element);
}
function redraw() {
  const prep = byId("preparation").value;
  const cycle = byId("cycle").value;
  const index = Number(byId("recovery").value);
  const {points, first, sustained} = recordingDemo.traces[prep + "-" + cycle];
  const a = first.recoveries[index], b = sustained.recoveries[index];
  const left = 65, right = 674, top = 40, bottom = 290;
  const x = t => left + (right-left)*(t+25)/395;
  const y = mv => bottom - (mv+100)*(bottom-top)/150;
  const line = (x1,y1,x2,y2,style) => draw("line", {x1,y1,x2,y2,...style});
  const text = (tx,ty,content,anchor="middle",style="") =>
    draw("text", {x:tx,y:ty,"text-anchor":anchor,class:style}, content);
  const desc = !first.captured ? "No capture met the onset and amplitude requirements." :
    !b || b.time == null ? "The recording ends before sustained recovery." :
    a.time === b.time ? "The first crossing also meets the sustained recovery rule." :
    "The voltage rebounds. Sustained recovery takes " + fmt(b.duration - a.duration) + " longer.";
  byId("difference").textContent = desc;
  byId("first").textContent = fmt(a?.duration);
  byId("sustained").textContent = fmt(b?.duration);
  byId("details").textContent = !first.captured ?
    "The response fails the capture test. This recording has no measurable duration under the selected rule." :
    "Onset at " + fmt(first.onset) + " · Peak " + first.peak.toFixed(1) + " mV · Recovery threshold " +
    a.level.toFixed(1) + " mV";
  trace.replaceChildren();
  draw("title",{id:"plot-title"}, "Preparation " + prep + " · " + cycle + " ms cycle");
  draw("desc",{id:"plot-desc"},desc + " " + byId("details").textContent);
  for (const level of [-100,-60,-20,20]) {
    line(left,y(level),right,y(level),{class:"rule"});
    text(left-10,y(level)+6,String(level),"end");
  }
  for (const t of [0,60,120,180,240,300,360]) {
    line(x(t),top,x(t),bottom,{class:"rule"});
    text(x(t),bottom+24,String(t));
  }
  text(left,22,"Voltage (mV)","start","axis");
  text((left+right)/2,344,"Time after stimulus (ms)","middle","axis");
  if (first.captured) {
    line(left,y(a.level),right,y(a.level),{class:"guide",stroke:"#71776e"});
    line(x(first.onset),y(-20),x(first.onset),bottom,{class:"guide",stroke:"#233e56"});
  }
  draw("polyline",{points:points.map(([t,v]) => [x(t),y(v)].join(",")).join(" "),class:"signal"});
  for (const [t,v] of points) draw("circle",{cx:x(t),cy:y(v),r:4.5,class:"sample"});
  if (!first.captured) return;
  draw("circle",{cx:x(first.onset),cy:y(-20),r:6,fill:"#fff",stroke:"#233e56","stroke-width":3});
  if (a.time != null) {
    draw("circle",{cx:x(a.time),cy:y(a.level),r:10,stroke:"#a05416",fill:"#fff9ef","stroke-width":3.5});
  }
  if (b.time != null) {
    const cx=x(b.time), cy=y(b.level);
    draw("rect",{x:cx-5,y:cy-5,width:10,height:10,fill:"#176249",transform:"rotate(45 "+cx+" "+cy+")"});
  }
}
document.querySelectorAll(".controls select").forEach(select => select.addEventListener("change",redraw));
redraw();
