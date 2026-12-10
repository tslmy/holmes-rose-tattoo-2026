// Interactive figures for "The Rose Tattoo, redrawn". No dependencies.
// Every figure shows a usable still without JavaScript; this file adds the controls.
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const press = (btns, on) => btns.forEach((b) => b.setAttribute("aria-pressed", String(b === on)));
  const STRIPS = JSON.parse($("#strips")?.textContent || "{}");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;

  // ---------- tooltip shared by charts
  const tip = document.createElement("div");
  tip.className = "tip";
  document.body.append(tip);
  const showTip = (e, html) => {
    tip.innerHTML = html;
    tip.classList.add("on");
    const x = Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8);
    tip.style.left = x + "px";
    tip.style.top = e.clientY + 14 + "px";
  };
  const hideTip = () => tip.classList.remove("on");

  // ---------- hand-drawn circles: [cx%, cy%, rx%, ry%, label] drawn as if by a red pen
  const SVGNS = "http://www.w3.org/2000/svg";
  const scribble = (svg, list, W, H) => {
    svg.innerHTML = "";
    list.forEach(([cx, cy, rx, ry, label], n) => {
      const X = cx / 100 * W, Y = cy / 100 * H, RX = rx / 100 * W, RY = ry / 100 * H;
      const a0 = -2.4 + n * 0.9, turns = Math.PI * 2 + 0.55, pts = [];
      for (let k = 0; k <= 64; k++) {
        const t = k / 64 * turns;
        const f = 1 + 0.045 * Math.sin(3 * t + n * 1.7) + 0.07 * t / turns;
        pts.push(`${(X + RX * f * Math.cos(a0 + t)).toFixed(1)},${(Y + RY * f * Math.sin(a0 + t)).toFixed(1)}`);
      }
      const p = document.createElementNS(SVGNS, "path");
      p.setAttribute("d", "M" + pts.join(" L"));
      p.setAttribute("class", "pen");
      svg.append(p);
      const len = p.getTotalLength();
      p.style.strokeDasharray = len;
      p.style.strokeDashoffset = reduced ? 0 : len;
      if (label) {
        const above = Y - RY > H * 0.12;
        const tx = document.createElementNS(SVGNS, "text");
        tx.setAttribute("x", Math.min(Math.max(X, W * 0.16), W * 0.84));
        tx.setAttribute("y", above ? Y - RY * 1.08 - H * 0.015 : Y + RY * 1.08 + H * 0.05);
        tx.setAttribute("text-anchor", "middle");
        tx.setAttribute("class", "pen-label");
        tx.style.fontSize = Math.max(W * 0.026, 21).toFixed(1) + "px";
        tx.textContent = label;
        svg.append(tx);
        tx.style.transitionDelay = (0.55 + n * 0.5) + "s";
      }
      p.style.transitionDelay = (n * 0.5) + "s";
    });
    requestAnimationFrame(() => requestAnimationFrame(() => svg.classList.add("drawn")));
    svg.classList.remove("drawn");
    $$("path.pen", svg).forEach((p) => { if (!reduced) requestAnimationFrame(() => requestAnimationFrame(() => { p.style.strokeDashoffset = 0; })); });
  };

  // ---------- before/after slider, with optional buttons that swap either side
  $$("figure[data-compare]").forEach((fig) => {
    const box = $(".compare", fig);
    const range = $("input[type=range]", box);
    const set = (v) => box.style.setProperty("--split", v + "%");
    range.addEventListener("input", () => set(range.value));
    // Click or drag anywhere on the picture (the range input covers it).
    set(range.value);
    const before = $("img.before", box), after = $("img.after", box);
    const tagL = $(".tag.l", box), tagR = $(".tag.r", box);
    const verdict = $(".verdict", fig);
    const btns = $$(".pick button", fig);
    const choose = (b) => {
      press(btns, b);
      if (b.dataset.after) { after.src = b.dataset.after; tagR.textContent = b.dataset.tag; after.alt = b.dataset.alt || b.dataset.tag; }
      if (b.dataset.before) { before.src = b.dataset.before; tagL.textContent = b.dataset.tagl; }
      if (verdict) verdict.innerHTML = $("template", b)?.innerHTML ?? "";
    };
    btns.forEach((b) => b.addEventListener("click", () => choose(b)));
    if (btns.length) choose(btns.find((b) => b.getAttribute("aria-pressed") === "true") || btns[0]);
    fig._choose = choose;
    fig._set = (v) => { range.value = v; set(v); };
  });

  // ---------- iteration scrubber: one room through the pipeline's history
  $$("figure.scrub").forEach((fig) => {
    const imgs = $$(".stage img", fig);
    const btns = $$(".steps button", fig);
    const verdict = $(".verdict", fig);
    const circles = fig.dataset.circles ? JSON.parse(fig.dataset.circles) : null;
    const svg = $("svg.scribble", fig);
    let room = $(".pick button[aria-pressed=true]", fig)?.dataset.room || "";
    const go = (i) => {
      imgs.forEach((im, j) => im.classList.toggle("on", j === i));
      press(btns, btns[i]);
      if (verdict) verdict.innerHTML = $("template", btns[i])?.innerHTML ?? "";
      if (svg && circles) scribble(svg, circles[room]?.[imgs[i].dataset.stage] || [], 1200, 900);
      fig._i = i;
    };
    btns.forEach((b, i) => {
      b.addEventListener("click", () => go(i));
      b.addEventListener("keydown", (e) => {
        const d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
        if (d) { e.preventDefault(); const j = (i + d + btns.length) % btns.length; btns[j].focus(); go(j); }
      });
    });
    // Room switcher: rebuild the stage from data-room on the room buttons.
    const rooms = $$(".pick button", fig);
    const setRoom = (rb, i) => {
      press(rooms, rb);
      room = rb.dataset.room;
      imgs.forEach((im) => { im.src = `img/${room}-${im.dataset.stage}.webp`; });
      $$("template", fig).forEach((t) => {
        const alt = t.dataset[room.replace("-", "")];
        if (alt) t.innerHTML = alt;
      });
      go(i ?? btns.findIndex((b) => b.getAttribute("aria-pressed") === "true"));
    };
    rooms.forEach((rb) => rb.addEventListener("click", () => setRoom(rb)));
    fig._go = go; fig._setRoom = setRoom; fig._rooms = rooms; fig._n = btns.length;
    go(btns.findIndex((b) => b.getAttribute("aria-pressed") === "true") >= 0 ? btns.findIndex((b) => b.getAttribute("aria-pressed") === "true") : 0);
  });

  // ---------- sprite player: several versions of one animation in lockstep,
  // with an optional frame-difference view that makes texture crawl visible.
  const loadImg = (src) => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = src; });

  $$("figure.player").forEach(async (fig) => {
    const group = STRIPS[fig.dataset.strip];
    if (!group) return;
    const cols = $$(".col", fig);
    const ctl = $(".ctl", fig);
    const frLabel = $(".fr", ctl);
    const sets = [];
    for (const col of cols) {
      const m = group[col.dataset.set];
      if (!m) { col.remove(); continue; }
      const img = await loadImg("img/" + m.file).catch(() => null);
      if (!img) continue;
      const cv = $("canvas", col);
      cv.width = m.w; cv.height = m.h;
      const s = { col, m, img, cv, g: cv.getContext("2d"), data: null, diffs: [] };
      // Per-frame pixel data for the difference view (fails on file:// pages).
      try {
        const off = document.createElement("canvas");
        off.width = img.width; off.height = img.height;
        const og = off.getContext("2d", { willReadFrequently: true });
        og.drawImage(img, 0, 0);
        s.data = [];
        for (let i = 0; i < m.n; i++) s.data.push(og.getImageData(i * m.w, 0, m.w, m.h));
        for (let i = 0; i < m.n; i++) {
          const a = s.data[i].data, b = s.data[(i - 1 + m.n) % m.n].data;
          let sum = 0, cnt = 0;
          for (let p = 0; p < a.length; p += 4) {
            if (a[p + 3] < 8 && b[p + 3] < 8) continue;
            cnt++;
            sum += (Math.abs(a[p] - b[p]) + Math.abs(a[p + 1] - b[p + 1]) + Math.abs(a[p + 2] - b[p + 2])) / 3 + Math.abs(a[p + 3] - b[p + 3]) / 3;
          }
          s.diffs.push(cnt ? sum / cnt : 0);
        }
      } catch { s.data = null; }
      sets.push(s);
    }
    if (!sets.length) return;
    const n = Math.min(...sets.map((s) => s.m.n));
    const maxDiff = Math.max(1, ...sets.flatMap((s) => s.diffs));
    let i = 0, playing = !reduced, fps = +fig.dataset.fps || 8, mode = "plain", timer = null;
    const diffBtn = $("[data-mode=diff]", ctl);
    if (sets.some((s) => !s.data) && diffBtn) {
      diffBtn.disabled = true;
      diffBtn.title = "Open the page over http (not file://) to enable this view";
    }
    const draw = () => {
      for (const s of sets) {
        const { g, m, img } = s;
        g.clearRect(0, 0, m.w, m.h);
        if (mode === "diff" && s.data) {
          const a = s.data[i].data, b = s.data[(i - 1 + m.n) % m.n].data;
          const out = g.createImageData(m.w, m.h), o = out.data;
          for (let p = 0; p < a.length; p += 4) {
            const d = Math.min(255, 3 * ((Math.abs(a[p] - b[p]) + Math.abs(a[p + 1] - b[p + 1]) + Math.abs(a[p + 2] - b[p + 2])) / 3 + Math.abs(a[p + 3] - b[p + 3]) / 2));
            const ghost = Math.max(a[p + 3], b[p + 3]) > 8 ? 34 : 18;
            o[p] = Math.max(ghost, d); o[p + 1] = Math.max(ghost - 6, d * 0.55); o[p + 2] = Math.max(ghost - 12, d * 0.25); o[p + 3] = 255;
          }
          g.putImageData(out, 0, 0);
        } else {
          g.drawImage(img, i * m.w, 0, m.w, m.h, 0, 0, m.w, m.h);
        }
        const bar = $(".meter i", s.col), val = $(".meter+small", s.col);
        if (bar && s.diffs.length) {
          bar.style.width = (100 * s.diffs[i] / maxDiff).toFixed(1) + "%";
          val.textContent = `change from last frame: ${s.diffs[i].toFixed(1)}`;
        }
      }
      if (frLabel) frLabel.textContent = `frame ${i + 1} / ${n}`;
    };
    const tick = () => { i = (i + 1) % n; draw(); };
    const run = () => { clearInterval(timer); if (playing) timer = setInterval(tick, 1000 / fps); };
    $$("button", ctl).forEach((b) => b.addEventListener("click", () => {
      if (b.dataset.act === "play") { playing = !playing; b.textContent = playing ? "Pause" : "Play"; run(); }
      if (b.dataset.act === "step") { playing = false; $("[data-act=play]", ctl).textContent = "Play"; run(); tick(); }
      if (b.dataset.fps) { fps = +b.dataset.fps; press($$("[data-fps]", ctl), b); run(); }
      if (b.dataset.mode) { mode = b.dataset.mode; press($$("[data-mode]", ctl), b); fig.classList.toggle("dark", mode === "diff"); draw(); }
    }));
    const pb = $("[data-act=play]", ctl);
    if (pb) pb.textContent = playing ? "Pause" : "Play";
    // Only animate while visible.
    new IntersectionObserver(([e]) => { if (!e.isIntersecting) clearInterval(timer); else run(); }).observe(fig);
    draw();
  });

  // ---------- smooth movement toy: the game steps every 130 ms; the renderer
  // either shows each step as it lands or slides between the last two.
  $$("figure.toy-fig").forEach(async (fig) => {
    const m = STRIPS["walk-holmes"]?.r2c7;
    if (!m) return;
    const img = await loadImg("img/" + m.file).catch(() => null);
    if (!img) return;
    const box = $(".toy", fig), cv = $("canvas", box), g = cv.getContext("2d");
    cv.width = m.w; cv.height = m.h;
    const STEP = 130, PX = 0.055; // fraction of the box per step
    let lerp = true, slow = 1, last = performance.now(), acc = 0, step = 0, prevX = 0, curX = 0, frame = 0;
    const ctl = $(".ctl", fig);
    $$("button", ctl).forEach((b) => b.addEventListener("click", () => {
      if (b.dataset.lerp) { lerp = b.dataset.lerp === "on"; press($$("[data-lerp]", ctl), b); }
      if (b.dataset.slow) { slow = +b.dataset.slow; press($$("[data-slow]", ctl), b); }
    }));
    const loop = (t) => {
      const W = box.clientWidth, h = box.clientHeight * 0.8, w = h * m.w / m.h;
      cv.style.height = h + "px";
      acc += (t - last) * slow; last = t;
      while (acc >= STEP) {
        acc -= STEP; step++; frame = (frame + 1) % m.n;
        prevX = curX; curX += PX;
        if (curX > 1.05) { curX = -0.15; prevX = curX; }
      }
      const f = lerp ? acc / STEP : 1;
      const x = (prevX + (curX - prevX) * f) * W;
      cv.style.transform = `translateX(${x - w / 2}px)`;
      g.clearRect(0, 0, m.w, m.h);
      g.drawImage(img, frame * m.w, 0, m.w, m.h, 0, 0, m.w, m.h);
      requestAnimationFrame(loop);
    };
    if (!reduced) requestAnimationFrame((t) => { last = t; loop(t); });
    else g.drawImage(img, 0, 0, m.w, m.h, 0, 0, m.w, m.h);
  });

  // ---------- charts (SVG, drawn from the data-* JSON on each figure)
  const NS = "http://www.w3.org/2000/svg";
  const el = (tag, attrs = {}, parent) => {
    const e = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    parent?.append(e);
    return e;
  };
  const roundTop = (x, y, w, h, r = 3) => {
    r = Math.min(r, w / 2, h);
    return `M${x},${y + h}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h}Z`;
  };

  // Vertical bars, one series; optional highlighted categories and phase bands.
  $$("figure.chart[data-bars]").forEach((fig) => {
    const d = JSON.parse(fig.dataset.bars);
    const W = 640, H = 230, L = 34, B = 40, T = 26;
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": fig.dataset.label || "" }, $(".plot", fig));
    const max = Math.max(...d.values.map((v) => v[1]));
    const step = (W - L) / d.values.length, bw = Math.max(4, step - 2);
    const y = (v) => H - B - (H - B - T) * v / max;
    const ax = el("g", { class: "axis" }, svg);
    for (const t of d.ticks) {
      el("line", { x1: L, x2: W, y1: y(t), y2: y(t), class: "grid", stroke: "currentColor", "stroke-opacity": .15 }, ax);
      el("text", { x: L - 6, y: y(t) + 4, "text-anchor": "end" }, ax).textContent = t;
    }
    d.values.forEach(([lab, v, note], k) => {
      const x = L + k * step + 1;
      const p = el("path", { d: roundTop(x, y(v), bw, H - B - y(v)), class: "bar" + (note ? " hi" : "") }, svg);
      if (v) el("text", { x: x + bw / 2, y: y(v) - 5, "text-anchor": "middle", class: "lbl" }, svg).textContent = v;
      el("text", { x: x + bw / 2, y: H - B + 15, "text-anchor": "middle", class: "axis" }, svg).textContent = lab;
      const hit = el("rect", { x: x - 1, y: T, width: step, height: H - B - T, fill: "transparent" }, svg);
      hit.addEventListener("mousemove", (e) => showTip(e, `<b>${lab}</b>: ${v} ${d.unit}${note ? "<br>" + note : ""}`));
      hit.addEventListener("mouseleave", hideTip);
    });
    if (d.caption) el("text", { x: L, y: H - 6, class: "axis" }, svg).textContent = d.caption;
  });

  // Grouped horizontal bars with a dashed gate line (crawl ratios).
  $$("figure.chart[data-hbars]").forEach((fig) => {
    const d = JSON.parse(fig.dataset.hbars);
    const rowH = 30, L = 120, R = 40, T = 10, W = 640;
    const H = T + d.rows.length * rowH + 30;
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": fig.dataset.label || "" }, $(".plot", fig));
    const max = d.max;
    const x = (v) => L + (W - L - R) * Math.min(v, max) / max;
    const ax = el("g", { class: "axis" }, svg);
    for (const t of d.ticks) {
      el("line", { x1: x(t), x2: x(t), y1: T, y2: H - 24, stroke: "currentColor", "stroke-opacity": .15 }, ax);
      el("text", { x: x(t), y: H - 8, "text-anchor": "middle" }, ax).textContent = t + "×";
    }
    const series = d.series.length;
    const bh = (rowH - 8) / series - 2;
    d.rows.forEach(([lab, ...vals], r) => {
      const y0 = T + r * rowH + 4;
      el("text", { x: L - 8, y: y0 + (rowH - 8) / 2 + 4, "text-anchor": "end", class: "lbl" }, svg).textContent = lab;
      vals.forEach((v, s) => {
        if (v == null) return;
        const y = y0 + s * (bh + 2);
        el("rect", { x: L, y, width: Math.max(1, x(v) - L), height: bh, rx: 2, class: "s" + (s + 1) }, svg);
        el("text", { x: x(v) + 4, y: y + bh - 1, class: "axis", "font-size": 10 }, svg).textContent = v.toFixed(2) + (v > max ? " ▸" : "");
        const hit = el("rect", { x: L, y: y - 1, width: W - L - R, height: bh + 2, fill: "transparent" }, svg);
        hit.addEventListener("mousemove", (e) => showTip(e, `<b>${lab}</b>, ${d.series[s]}: ${v.toFixed(2)}× the 1996 floor${v <= d.gate ? " (passes)" : ""}`));
        hit.addEventListener("mouseleave", hideTip);
      });
    });
    el("line", { x1: x(d.gate), x2: x(d.gate), y1: T - 4, y2: H - 24, class: "gate" }, svg);
    el("text", { x: x(d.gate) + 4, y: T + 2, class: "lbl", "font-size": 11 }, svg).textContent = `gate ${d.gate}×`;
  });

  // ---------- self-playing comparisons: the divider sweeps across to reveal each option in turn
  const tween = (fn, from, to, ms, alive) => new Promise((res) => {
    const t0 = performance.now();
    const step = (t) => {
      if (!alive()) return res();
      const u = Math.min(1, (t - t0) / ms), e = u < .5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2;
      fn(from + (to - from) * e);
      if (u < 1) requestAnimationFrame(step); else res();
    };
    requestAnimationFrame(step);
  });
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const watchVisible = (el) => {
    const st = { on: false };
    new IntersectionObserver(([e]) => { st.on = e.isIntersecting; }, { threshold: 0.35 }).observe(el);
    return st;
  };
  const autoButton = (fig, start, stop) => {
    const b = document.createElement("button");
    b.type = "button"; b.className = "auto";
    const set = (on) => { b.textContent = on ? "❚❚ Pause tour" : "▶ Play tour"; b.setAttribute("aria-pressed", "false"); };
    b.addEventListener("click", (e) => { e.stopPropagation(); if (fig._auto) stop(); else start(); set(!!fig._auto); });
    ($(".pick", fig) || fig).append(b);
    return set;
  };

  $$("figure[data-compare][data-auto]").forEach((fig) => {
    const btns = $$(".pick button:not(.auto)", fig);
    if (btns.length < 2 || !fig._set) return;
    const vis = watchVisible(fig);
    let k = Math.max(0, btns.findIndex((b) => b.getAttribute("aria-pressed") === "true"));
    let run = 0;
    const loop = async (id) => {
      const alive = () => fig._auto && run === id;
      fig._set(100);
      while (alive()) {
        if (!vis.on) { await sleep(400); continue; }
        fig._choose(btns[k]);
        await tween(fig._set, 100, 0, 1500, alive);
        await sleep(2800);
        if (!alive()) break;
        await tween(fig._set, 0, 100, 650, alive);
        await sleep(450);
        k = (k + 1) % btns.length;
      }
    };
    const start = () => { fig._auto = true; fig.classList.add("auto-on"); loop(++run); };
    const stop = () => { fig._auto = false; fig.classList.remove("auto-on"); };
    const setLabel = autoButton(fig, start, stop);
    const takeOver = () => { if (fig._auto) { stop(); setLabel(false); } };
    btns.forEach((b) => b.addEventListener("click", () => { takeOver(); k = btns.indexOf(b); }));
    $(".compare", fig).addEventListener("pointerdown", takeOver);
    $(".compare input", fig).addEventListener("keydown", takeOver);
    if (!reduced) { start(); setLabel(true); } else setLabel(false);
  });

  // ---------- self-playing iteration figure
  $$("figure.scrub[data-auto]").forEach((fig) => {
    if (!fig._go) return;
    const vis = watchVisible(fig);
    let run = 0;
    const loop = async (id) => {
      const alive = () => fig._auto && run === id;
      while (alive()) {
        await sleep(vis.on ? 3600 : 400);
        if (!alive() || !vis.on) continue;
        let i = (fig._i ?? 0) + 1;
        if (i >= fig._n) {
          const r = fig._rooms, cur = r.findIndex((b) => b.getAttribute("aria-pressed") === "true");
          fig._setRoom(r[(cur + 1) % r.length], 0);
        } else fig._go(i);
      }
    };
    const start = () => { fig._auto = true; fig.classList.add("auto-on"); loop(++run); };
    const stop = () => { fig._auto = false; fig.classList.remove("auto-on"); };
    const setLabel = autoButton(fig, start, stop);
    $$(".steps button, .pick button:not(.auto)", fig).forEach((b) => b.addEventListener("click", () => { if (fig._auto) { stop(); setLabel(false); } }));
    if (!reduced) { start(); setLabel(true); } else setLabel(false);
  });

  // ---------- red-pen circles over a player column, drawn when it comes into view
  $$("[data-scribble]").forEach((col) => {
    const list = JSON.parse(col.dataset.scribble);
    const cv = $("canvas", col);
    if (!cv) return;
    const svg = document.createElementNS(SVGNS, "svg");
    svg.setAttribute("class", "scribble col-scribble");
    svg.setAttribute("aria-hidden", "true");
    const fit = () => {
      svg.setAttribute("viewBox", `0 0 ${cv.width} ${cv.height}`);
      svg.style.width = cv.offsetWidth + "px"; svg.style.height = cv.offsetHeight + "px";
      svg.style.left = cv.offsetLeft + "px"; svg.style.top = cv.offsetTop + "px";
    };
    col.style.position = "relative";
    col.append(svg);
    let shown = false;
    new IntersectionObserver(([e]) => {
      if (e.isIntersecting && !shown) { shown = true; fit(); setTimeout(() => scribble(svg, list, cv.width, cv.height), 500); }
      if (!e.isIntersecting) shown = false;
    }, { threshold: 0.6 }).observe(col);
    addEventListener("resize", fit);
  });

  // ---------- the room, taken apart
  $$("figure.layers").forEach((fig) => {
    const box = $(".l3d", fig), btns = $$(".pick button", fig);
    const set = (b) => { press(btns, b); box.classList.toggle("exploded", b.dataset.l === "exploded"); };
    btns.forEach((b) => b.addEventListener("click", () => set(b)));
    if (reduced) { set(btns.find((b) => b.dataset.l === "exploded")); return; }
    set(btns.find((b) => b.dataset.l === "flat"));
    const io = new IntersectionObserver(([e]) => {
      if (e.isIntersecting) { io.disconnect(); setTimeout(() => set(btns.find((b) => b.dataset.l === "exploded")), 900); }
    }, { threshold: 0.5 });
    io.observe(fig);
  });

  // ---------- how the room mapping is found: matches, flow, anchors, grid
  $$("figure.mapfig").forEach((fig) => {
    const M = STRIPS.mapping;
    const svg = $(".mapbox svg", fig), box = $(".mapbox", fig);
    if (!M || !svg) return;
    const btns = $$(".pick button", fig), verdict = $(".verdict", fig);
    const AX = 0, BX = 1080, IW = 960, IH = 720;
    const A = ([x, y]) => [AX + x * IW, y * IH], B = ([x, y]) => [BX + x * IW, y * IH];
    const mk = (tag, attrs, parent = svg) => { const e = document.createElementNS(SVGNS, tag); for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v); parent.append(e); return e; };
    let gridRaf = 0;
    const defs = () => {
      const d = mk("defs", {});
      const m = mk("marker", { id: "mf-arrow", viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 5, markerHeight: 5, orient: "auto-start-reverse" }, d);
      mk("path", { d: "M0,0 L10,5 L0,10 z", fill: "#fff" }, m);
    };
    const draw = (view) => {
      cancelAnimationFrame(gridRaf);
      svg.innerHTML = ""; defs();
      box.classList.toggle("show-flow", view === "flow");
      if (view === "sift") {
        M.rejected.forEach(([a, b]) => { const [x1, y1] = A(a), [x2, y2] = B(b); mk("line", { x1, y1, x2, y2, class: "m-bad" }); });
        M.matches.forEach(([a, b], n) => {
          const [x1, y1] = A(a), [x2, y2] = B(b);
          const l = mk("line", { x1, y1, x2, y2, class: "m-good" });
          const len = Math.hypot(x2 - x1, y2 - y1);
          l.style.strokeDasharray = len; l.style.strokeDashoffset = reduced ? 0 : len; l.style.transitionDelay = n * 0.08 + "s";
          mk("circle", { cx: x1, cy: y1, r: 7, class: "m-pt" }); mk("circle", { cx: x2, cy: y2, r: 7, class: "m-pt" });
        });
        requestAnimationFrame(() => requestAnimationFrame(() => $$("line.m-good", svg).forEach((l) => { l.style.strokeDashoffset = 0; })));
      } else if (view === "flow") {
        M.arrows.forEach(([x, y, dx, dy]) => {
          const [x1, y1] = B([x, y]);
          mk("line", { x1, y1, x2: x1 + dx * IW * 5, y2: y1 + dy * IH * 5, class: "m-arrow", "marker-end": "url(#mf-arrow)" });
        });
      } else if (view === "anchors") {
        M.anchors.forEach((o, n) => {
          const [ax, ay, aw, ah] = o.a, [bx, by, bw, bh] = o.b;
          mk("rect", { x: AX + ax * IW, y: ay * IH, width: aw * IW, height: ah * IH, class: "m-box" });
          mk("rect", { x: BX + bx * IW, y: by * IH, width: bw * IW, height: bh * IH, class: "m-box" });
          mk("line", { x1: AX + (ax + aw / 2) * IW, y1: (ay + ah / 2) * IH, x2: BX + (bx + bw / 2) * IW, y2: (by + bh / 2) * IH, class: "m-link" });
          const t = mk("text", { x: BX + bx * IW + 4, y: by * IH - 8, class: "m-lbl" }); t.textContent = o.label;
        });
      } else if (view === "grid") {
        const G = M.grid, X = 5;
        const rows = G.map(() => mk("polyline", { class: "m-grid" })), cols = G[0].map(() => mk("polyline", { class: "m-grid" }));
        G.forEach((r) => r.forEach(() => {}));
        const frame = (t) => {
          const u = reduced ? 1 : (1 - Math.cos(t / 1400)) / 2;
          const P = (i, j) => { const [x, y, dx, dy] = G[i][j]; return [BX + (x + dx * X * u) * IW, (y + dy * X * u) * IH]; };
          rows.forEach((pl, i) => pl.setAttribute("points", G[i].map((_, j) => P(i, j).join(",")).join(" ")));
          cols.forEach((pl, j) => pl.setAttribute("points", G.map((_, i) => P(i, j).join(",")).join(" ")));
          if (!reduced) gridRaf = requestAnimationFrame(frame);
        };
        frame(0);
      }
    };
    const choose = (b) => { press(btns, b); draw(b.dataset.view); if (verdict) verdict.innerHTML = $("template", b)?.innerHTML ?? ""; };
    btns.forEach((b) => b.addEventListener("click", () => choose(b)));
    const det = fig.closest("details");
    const first = () => choose(btns.find((b) => b.getAttribute("aria-pressed") === "true") || btns[0]);
    if (det && !det.open) det.addEventListener("toggle", () => { if (det.open) first(); }, { once: true });
    else first();
  });

  // ---------- floating table of contents with the current chapter marked (wide screens)
  (() => {
    const art = $("article"), heads = $$("article h2[id]");
    if (!art || heads.length < 4 || document.body.classList.contains("doc")) return;
    const nav = document.createElement("nav");
    nav.className = "toc-float"; nav.setAttribute("aria-label", "Contents");
    const ol = document.createElement("ol");
    heads.forEach((h) => {
      const li = document.createElement("li");
      const label = [...h.childNodes].filter((n) => !(n.classList && n.classList.contains("num"))).map((n) => n.textContent).join("").trim();
      const num = $(".num", h)?.textContent || "";
      if (h.classList.contains("part")) { li.className = "part"; li.innerHTML = `<a href="#${h.id}">${num}: ${label}</a>`; }
      else li.innerHTML = `<a href="#${h.id}">${label}</a>`;
      ol.append(li);
    });
    nav.append(ol);
    document.body.append(nav);
    const links = $$("a", nav);
    const spy = () => {
      let cur = 0;
      heads.forEach((h, i) => { if (h.getBoundingClientRect().top < innerHeight * 0.3) cur = i; });
      links.forEach((a, i) => a.toggleAttribute("aria-current", i === cur));
      nav.classList.toggle("on", heads[0].getBoundingClientRect().top < innerHeight * 0.6);
    };
    addEventListener("scroll", spy, { passive: true });
    spy();
  })();
})();
