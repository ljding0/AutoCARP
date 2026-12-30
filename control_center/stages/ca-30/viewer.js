"use strict";
function chart(id, names) {
  const target = document.getElementById(id);
  target.insertAdjacentHTML("beforeend", `<label>Recovery threshold
    <select class="switch"><option value="90">APD90</option><option value="80">APD80</option></select></label>
    <svg class="trace" viewBox="0 0 760 300" role="img" aria-label="Voltage traces aligned at stimulus for ${names.join(", ")}"></svg>
    <div class="legend"></div><p class="delta" aria-live="polite"></p>`);
  const select = target.querySelector("select");
  const x = t => 65 + t * 1.35;
  const y = v => 95 - v * 1.45;
  const colors = ["#1a6570", "#b45419", "#7559a2"];
  function draw() {
    const metrics = names.map(name => signals[name].recovery[select.value]);
    let plot = '<text x="12" y="16">Vm (mV)</text><text text-anchor="middle" x="380" y="292">Time since stimulus (ms)</text>';
    for(let v=-100;v<=50;v+=50) {
      plot += `<path d="M50 ${y(v)} H730" stroke="#dee4df"/><text x="42" text-anchor="end" y="${y(v)+5}">${v}</text>`;
    }
    for(let t=0;t<=400;t+=100) plot += `<text x="${x(t)}" y="263" text-anchor="middle">${t}</text>`;
    let dots = "";
    names.forEach((name,i) => {
      const pts = signals[name].vm.map((v,j) => x(j-10).toFixed(2)+","+y(v).toFixed(2)).join(" ");
      plot += `<polyline points="${pts}" fill="none" stroke="${colors[i]}" stroke-width="2.1"/>`;
      const m = metrics[i];
      dots += `<circle cx="${x(m.time)}" cy="${y(m.level)}" r="4.8" fill="${colors[i]}" stroke="white"/>`;
    });
    target.querySelector("svg").innerHTML = plot + dots;
    target.querySelector(".legend").innerHTML = names.map((name,i) =>
      `<span style="border-color:${colors[i]}">${name} · ${metrics[i].duration.toFixed(3)} ms</span>`).join("");
    const diff = metrics.at(-1).duration - metrics[0].duration;
    target.querySelector(".delta").textContent = `APD${select.value} is ${Math.abs(diff).toFixed(3)} ms ${diff>0?"longer":"shorter"} ${id==="pacing"?"on beat 3 than on beat 1":"in the perturbed cell than in the control"}.`;
  }
  select.addEventListener("change",draw);
  draw();
}
chart("pacing",["Beat 1","Beat 2","Beat 3"]);
chart("contrast",["Control","Perturbed"]);
