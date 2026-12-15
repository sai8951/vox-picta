// Loaded only with ?debug. Coordinates and indices refer to the exported trace.
let url;

export function inspect(art, bytes, elapsed) {
  document.querySelector("#inspector")?.remove();
  if (url) URL.revokeObjectURL(url);
  art.onclick = null;
  if (!bytes) return;
  const { meta, frames, strokes } = JSON.parse(new TextDecoder().decode(bytes));
  const panel = document.createElement("section");
  panel.id = "inspector";
  panel.className = "shell";
  panel.innerHTML = `
    <h2>Vox Picta · Debug</h2>
    <form>
      <input type="hidden" name="debug" value="1">
      <label>Layout <select name="layout"><option>field</option><option>sweep</option><option>phrase</option><option>spiral</option><option>current</option></select></label>
      <label>Palette <select name="palette"><option>iwa</option><option>hue</option><option>mineral</option></select></label>
      <label>Layers <select name="layers"><option>glaze</option><option>timbre</option><option>articulation</option><option>impasto</option><option>reserve</option><option>balanced</option><option>recent</option></select></label>
      <label>Whisper <select name="whisper"><option value="">Off</option><option value="cool">White + cool wash</option><option value="pure">Pure white</option><option value="pitch">Pitched only</option></select></label>
      <button>Apply &amp; reload</button>
    </form>
    <p></p><a download="vox-picta.json">↓ JSON</a>
    <canvas width="1160" height="280"></canvas>
    <label>Event ID <input type="number" min="0" value="0"></label>
    <output></output>
    <canvas width="1160" height="290"></canvas>
    <canvas width="1160" height="300"></canvas>`;
  document.querySelector("main").after(panel);
  for (const select of panel.querySelectorAll("select")) select.value = meta.style[select.name] ?? "";
  const summary = panel.querySelector("p");
  if (elapsed !== null) meta.timings.stop_to_preview = elapsed;
  const times = Object.entries(meta.timings).map(([k,v]) => k+" "+v.toFixed(3)+" s");
  summary.textContent = [
    meta.events+" events", meta.voiced_s.toFixed(2)+(meta.style.whisper ? " s drawn" : " s voiced"),
    "extent "+(meta.occupancy*100).toFixed(1)+"%", "coverage ×"+meta.coverage.toFixed(2),
    "features + commands "+((meta.feature_bytes+meta.command_bytes)/1e6).toFixed(2)+" MB", ...times,
  ].join(" · ");
  url = URL.createObjectURL(new Blob([bytes], {type: "application/json"}));
  panel.querySelector("a").href = url;
  if (meta.summary_only) {
    summary.textContent += " · > 10 min · summary only";
    panel.querySelectorAll("canvas, output, :scope > label").forEach(el => el.remove());
    return;
  }
  const [overview, local, trajectory] = panel.querySelectorAll("canvas");
  if (frames.f1_hz) overview.height = 364;
  const picker = panel.querySelector('input[type="number"]');
  picker.max = strokes.length-1;
  const output = panel.querySelector("output");
  const pad = 126;
  const width = overview.width-pad-8;
  const n = frames.rms.length;

  function plot(ctx, values, label, center, scale, color) {
    ctx.fillStyle = "#253832";
    ctx.font = "15px monospace";
    ctx.fillText(label, 8, center+4);
    ctx.strokeStyle = color;
    ctx.beginPath();
    let pen = false;
    const stride = Math.max(1, Math.floor(values.length / (width*2)));
    for (let i=0; i<values.length; i+=stride) {
      if (values[i] === null) { pen = false; continue; }
      const x = pad+i*width/Math.max(1, values.length-1);
      const y = center-values[i]*scale;
      if (pen) ctx.lineTo(x,y);
      else ctx.moveTo(x,y);
      pen = true;
    }
    ctx.stroke();
  }

  const ctx = overview.getContext("2d");
  const f0 = frames.f0_hz.map(v => v ? Math.log2(v/220) : null);
  const db = frames.rms.map(v => Math.max(-70, 20*Math.log10(v)));
  const base = Array(n).fill(null);
  const vib = Array(n).fill(null);
  for (const s of strokes) {
    s.semitones.forEach((v, i) => {
      base[s.first+i] = v === null ? null : v/12;
      if (s.white?.[i]) f0[s.first+i] = null;
      else vib[s.first+i] = s.vibrato[i];
    });
  }
  function select(id) {
    const s = strokes[id];
    ctx.clearRect(0,0,overview.width,overview.height);
    ctx.fillStyle = "#dfeee8";
    for (let i=0; i<n; i++) {
      if (frames.voiced[i]) ctx.fillRect(pad+i*width/n, 0, Math.max(1,width/n), 274);
    }
    ctx.fillStyle = "#354a603a";
    for (const stroke of strokes) ctx.fillRect(pad+stroke.first*width/n,0,1,274);
    if (s) {
      ctx.fillStyle = "#f6c86555";
      ctx.fillRect(pad+s.first*width/n, 0, (s.stop-s.first)*width/n, 274);
    }
    plot(ctx, frames.maximum, "wave", 30, 26, "#34635c");
    plot(ctx, frames.minimum, "", 30, 26, "#34635c");
    plot(ctx, f0, "F0 / trend", 113, 17, "#7059b8");
    plot(ctx, base, "", 113, 17, "#bd682a");
    plot(ctx, frames.confidence, "confidence", 183, 34, "#256382");
    plot(ctx, db, "dBFS", 190, .57, "#81357d");
    plot(ctx, vib, "vibrato", 253, 14, "#387a46");
    if (frames.f1_hz) {
      plot(ctx, frames.f1_hz, "F1 / F2 est.", 358, .022, "#237f73");
      plot(ctx, frames.f2_hz, "", 358, .022, "#a05374");
    }
    if (!s) return;
    picker.value = id;
    output.textContent = [
      s.start.toFixed(3)+"–"+s.end.toFixed(3)+" s", s.length.toFixed(1)+" px",
      ...(s.white ? ["unpitched "+s.white.filter(Boolean).length+" frames"] : []),
      "accent "+s.accent.toFixed(2), "dot "+s.dot.toFixed(2), "drops "+s.drops.length, s.linked ? "legato" : "attack",
    ].join(" · ");
    const g = local.getContext("2d");
    g.clearRect(0,0,local.width,local.height);
    s.rgb.forEach((rgb,i) => {
      g.fillStyle = "rgb("+rgb.join(",")+")";
      const w = width/s.rgb.length;
      g.fillRect(pad+i*w,57-s.width[i]/2,w+1,s.width[i]);
    });
    plot(g, s.displacement, "normal px", 128, 1, "#386859");
    plot(g, s.curvature.map(v=>Math.tanh(v*10)), "curvature", 166, 17, "#7b4778");
    plot(g, s.splash, "splash", 218, 32, "#b24e36");
    if (s.technique) {
      plot(g, s.technique, "impasto 1", 278, 40, "#904536");
      g.fillText("reserve 0", 8, 281);
    }
    g.fillText("RGB / width",8,58);
    const path = trajectory.getContext("2d");
    path.clearRect(0,0,trajectory.width,trajectory.height);
    path.fillStyle = "#253832";
    path.font = "15px monospace";
    path.fillText("Path / px",8,24);
    path.save();
    path.translate(364,8);
    path.scale(.31,.31);
    path.strokeStyle = "#cfcbc0";
    path.strokeRect(0,0,1600,900);
    for (let i=1; i<s.xy.length; i++) {
      path.strokeStyle = "rgb("+s.rgb[i].join(",")+")";
      path.lineWidth = Math.max(4,s.width[i]);
      path.lineCap = "round";
      path.beginPath();
      path.moveTo(...s.xy[i-1]);
      path.lineTo(...s.xy[i]);
      path.stroke();
    }
    for (const [i,x,y,radius] of s.drops) {
      path.fillStyle = "rgb("+s.rgb[i].join(",")+")";
      path.beginPath();
      path.arc(s.xy[i][0]+x,s.xy[i][1]+y,radius,0,2*Math.PI);
      path.fill();
    }
    path.restore();
  }

  picker.onchange = () => select(Math.min(strokes.length-1,Math.max(0,Math.round(+picker.value))));
  overview.onclick = event => {
    const frame = (event.offsetX*overview.width/overview.clientWidth-pad)*n/width;
    const hit = strokes.find(s => s.first <= frame && s.stop > frame);
    if (hit) select(hit.id);
  };
  art.onclick = event => {
    const x = event.offsetX*1600/art.clientWidth;
    const y = event.offsetY*900/art.clientHeight;
    let best = Infinity;
    let hit;
    for (const s of strokes) {
      function check(a,b) {
        const d = (a-x)**2 + (b-y)**2;
        if (d <= best) { best = d; hit = s.id; }
      }
      for (const [a,b] of s.xy) check(a,b);
      for (const [i,dx,dy] of s.drops) check(s.xy[i][0]+dx,s.xy[i][1]+dy);
    }
    select(hit);
  };
  select(0);
}
