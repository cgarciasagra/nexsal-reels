// ---------- PERSONA DE APOYO + FONDOS (va después del motor) ----------
// SP.persona = {fotos:{pose:"img/persona/x.jpg"}, mates:{pose:"img/persona/x_matte.png"}, poses:[[t0,"pose"],...], lado:"der"|"izq", h}
// SP.fondo   = "degrade" | "foco" | "diagonal" | "bokeh"
(function () {
  const acc = getComputedStyle(document.documentElement).getPropertyValue('--accrgb').trim() || '227,192,106';
  const B = TM.bg;
  // ---- fondos ----
  const bg = document.getElementById('bg'), fx = document.getElementById('fx');
  const lado = SP.persona ? (SP.persona.lado || 'der') : 'der';
  const cx = lado === 'der' ? 76 : 24;
  const FX = [];
  if (SP.fondo === 'foco') bg.style.background = 'radial-gradient(900px 1100px at ' + cx + '% 48%,' + B[0] + ' 0%,' + B[1] + ' 40%,' + B[2] + ' 72%,' + B[3] + ' 100%)';
  if (SP.fondo === 'diagonal') bg.style.background = 'linear-gradient(160deg,' + B[0] + ' 0%,' + B[1] + ' 38%,' + B[2] + ' 70%,' + B[3] + ' 100%)';
  if (SP.fondo === 'bokeh') {
    const cols = ['rgba(' + acc + ',.20)', 'rgba(' + TM.glow + ',.30)', 'rgba(' + TM.glow + ',.18)', 'rgba(' + acc + ',.12)'];
    for (let i = 0; i < 9; i++) {
      const e = document.createElement('i'), r = 140 + (i * 53) % 220;
      Object.assign(e.style, { width: r + 'px', height: r + 'px', background: cols[i % 4] });
      fx.appendChild(e); FX.push([e, (i * 311) % 1080, (i * 467) % 1500 + 120, 0.6 + (i % 3) * 0.35, i]);
    }
  }
  const fade = document.getElementById('pfade');
  fade.style.background = 'linear-gradient(180deg,transparent,' + B[3] + 'aa 60%,' + B[3] + 'dd)';
  // ---- persona ----
  const P = SP.persona;
  if (P) {
    document.body.classList.add('p-' + lado);
    const box = document.getElementById('persona'); box.className = lado;
    const H = P.h || 1380, W = Math.round(H * 0.8);
    const x = lado === 'der' ? (P.x != null ? P.x : 330) : (P.x != null ? P.x : 1080 - 330 - W);
    Object.assign(box.style, { left: x + 'px', top: (1920 - H) + 'px', width: W + 'px', height: H + 'px' });
    const gl = document.getElementById('pglow');
    const gx = x + W * (lado === 'der' ? 0.55 : 0.45);
    Object.assign(gl.style, { left: (gx - 520) + 'px', top: (1920 - H + 0.25 * H - 520) + 'px', width: '1040px', height: '1040px',
      background: 'radial-gradient(circle,rgba(' + acc + ',.30) 0%,rgba(' + TM.glow + ',.18) 35%,rgba(' + TM.glow + ',0) 68%)' });
    const IM = {};
    for (const [k, src] of Object.entries(P.fotos)) {
      const z = document.createElement('div'); z.className = 'pz';
      const im = document.createElement('img'); im.src = src; z.appendChild(im);
      if (P.mates && P.mates[k] && SP.tema !== 'noche') {   // etalonaje: el fondo/sombras de la foto toman el color del tema
        const t = document.createElement('div'); t.className = 'tin';
        t.style.background = B[1];
        t.style.webkitMaskImage = t.style.maskImage = 'url(' + P.mates[k] + ')';
        z.appendChild(t);
      }
      const t2 = document.createElement('div'); t2.className = 'tin2'; t2.style.background = 'rgb(' + TM.glow + ')'; z.appendChild(t2);
      box.appendChild(z); IM[k] = z;
    }
    const sm = v => v <= 0 ? 0 : v >= 1 ? 1 : v * v * (3 - 2 * v);
    const XF = 0.32, flip = lado === 'izq' ? -1 : 1;
    window.personaFrame = function (t) {
      const ps = P.poses; let k = 0;
      for (let i = 0; i < ps.length; i++) if (t >= ps[i][0]) k = i;
      const [t0, cur] = ps[k], t1 = k + 1 < ps.length ? ps[k + 1][0] : SP.dur, prev = k > 0 ? ps[k - 1][1] : null;
      const f = k === 0 ? 1 : sm((t - t0) / XF);
      const z = 1 + 0.035 * Math.min(1, Math.max(0, (t - t0) / Math.max(1, t1 - t0)));
      const br = Math.sin(t * 1.7) * 0.0045, dx = Math.sin(t * 0.33) * 7, dy = Math.sin(t * 1.7) * 2.5;
      for (const [n, el] of Object.entries(IM)) {
        let op = 0, s = z;
        if (n === cur) { op = f; s = z * (0.985 + 0.015 * f); } else if (n === prev && f < 1) { op = 1 - f; s = 1.035; }
        el.style.opacity = op;
        el.style.transform = 'translate(' + dx.toFixed(2) + 'px,' + dy.toFixed(2) + 'px) scale(' + (flip * s).toFixed(4) + ',' + (s * (1 + br)).toFixed(4) + ')';
      }
      gl.style.opacity = 0.85 + 0.15 * Math.sin(t * 0.9);
    };
  }
  const R0 = render;
  render = function (t) {
    R0(t);
    for (const [e, x0, y0, v, i] of FX) e.style.transform = 'translate(' + (x0 + Math.sin(t * 0.25 * v + i) * 60) + 'px,' + (y0 - t * 18 * v) + 'px)';
    if (window.personaFrame) personaFrame(t);
  };
})();
