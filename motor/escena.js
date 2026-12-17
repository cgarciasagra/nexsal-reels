// ---------- FOTOS DE ESCENA (va después de persona.js) ----------
// SP.escena = {fotos: [[t0, "img/escena/asado/1.jpg"], ...]}: una foto hiperrealista de fondo, a pantalla completa, que cambia
// cada ~3 s con fundido y un movimiento lento de cámara. Arriba y abajo se oscurece con el color del tema para que el título,
// las tarjetas y los subtítulos se lean siempre.
(function () {
  const E = SP.escena;
  if (!E || !E.fotos || !E.fotos.length) return;
  const B = TM.bg;
  const rgb = h => { h = h.replace('#', ''); return [0, 2, 4].map(i => parseInt(h.substr(i, 2), 16)).join(','); };
  const c3 = rgb(B[3]), c2 = rgb(B[2]);
  document.body.classList.add('con-escena');
  const caja = document.createElement('div'); caja.id = 'escena';
  const ref = document.getElementById('bg');
  ref.parentNode.insertBefore(caja, ref.nextSibling);
  const capas = E.fotos.map(([t0, src], i) => {
    const z = document.createElement('div'); z.className = 'ez';
    const im = document.createElement('img'); im.src = src; z.appendChild(im);
    caja.appendChild(z);
    return { el: z, t0: t0, t1: i + 1 < E.fotos.length ? E.fotos[i + 1][0] : SP.dur + 1, dir: i % 2 ? -1 : 1 };
  });
  const tono = document.createElement('div'); tono.className = 'etono'; tono.style.background = 'rgb(' + c2 + ')'; caja.appendChild(tono);
  const vel = document.createElement('div'); vel.className = 'evelo';
  vel.style.background = 'linear-gradient(180deg,rgba(' + c3 + ',.90) 0%,rgba(' + c3 + ',.62) 17%,rgba(' + c3 + ',.30) 34%,' +
    'rgba(' + c3 + ',.26) 52%,rgba(' + c3 + ',.55) 66%,rgba(' + c3 + ',.90) 80%,rgba(' + c3 + ',.97) 100%)';
  caja.appendChild(vel);
  const XF = 0.45;
  const sm = v => v <= 0 ? 0 : v >= 1 ? 1 : v * v * (3 - 2 * v);
  window.escenaFrame = function (t) {
    for (const c of capas) {
      const ini = c.t0 < 0 ? -1 : c.t0;
      let op = 0;
      if (t >= ini && t < c.t1 + XF) {
        op = c.t0 < 0 ? 1 : sm((t - ini) / XF);
        if (t >= c.t1) op = 1;   // la de arriba tapa con su fundido: esta queda hasta que la siguiente está entera
      }
      if (op <= 0) { c.el.style.opacity = 0; continue; }
      const largo = Math.max(1.5, c.t1 - Math.max(0, ini) + XF);
      const p = Math.min(1, Math.max(0, (t - Math.max(0, ini)) / largo));
      const s = 1.04 + 0.09 * p, dx = c.dir * (p - 0.5) * 36, dy = (0.5 - p) * 18;
      c.el.style.opacity = op;
      c.el.style.transform = 'translate(' + dx.toFixed(2) + 'px,' + dy.toFixed(2) + 'px) scale(' + s.toFixed(4) + ')';
    }
  };
  const R1 = render;
  render = function (t) { R1(t); escenaFrame(t); };
})();
