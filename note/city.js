/* 청약·분양 노트 머리 화면: 해 질 녘 아파트 단지 3D.
   불 켜진 창 하나 = 지금 열린 공고 하나. 지역·탭을 바꾸면 해당하는 창만 밝게 남는다.
   라이브러리 없이 WebGL만 쓴다. 노트가 'note:render' 이벤트로 window.NOTE_OPEN(열린 공고 목록)을 넘긴다. */
(function () {
  var cv = document.getElementById('city'), hero = document.getElementById('hero'), tip = document.getElementById('citytip'), cap = document.getElementById('citycap');
  if (!cv || !hero) return;
  var gl = cv.getContext('webgl', { alpha: true, antialias: true, premultipliedAlpha: true, powerPreference: 'low-power' });
  if (!gl) { hero.classList.add('flat'); cap.hidden = true; return; }
  var still = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;

  // ── 단지 배치: x, z, 가로 칸, 세로 칸, 층수
  var BAY = 0.5, FL = 0.34;
  var T = [
    [-5.4, -1.6, 6, 4, 21], [-1.7, -3.4, 5, 4, 30], [2.1, -2.2, 6, 4, 25], [6.0, -3.6, 5, 4, 28],
    [-3.3, 1.9, 5, 4, 14], [0.6, 1.5, 4, 4, 18], [4.6, 1.3, 6, 4, 12], [-8.8, -4.2, 5, 4, 17], [9.6, -1.2, 5, 4, 19]
  ];
  var seed = 7; function rnd() { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }

  // 꼭짓점 = 위치3 · 법선3 · 종류1(0 벽, 1 창, 2 옥상 조명, 3 나무) · 난수1
  var V = [], WIN = [];
  function quad(a, b, c, d2, n, k, r) { [a, b, c, a, c, d2].forEach(function (p) { V.push(p[0], p[1], p[2], n[0], n[1], n[2], k, r); }); }
  function box(x0, y0, z0, x1, y1, z1, k, r) {
    quad([x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], [0, 0, 1], k, r);
    quad([x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], [0, 0, -1], k, r);
    quad([x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], [1, 0, 0], k, r);
    quad([x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], [-1, 0, 0], k, r);
    quad([x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0], [0, 1, 0], k, r);
  }
  function win(p, u, n, w, h) {
    var hw = w / 2, hh = h / 2, first = V.length / 8, r = rnd();
    quad([p[0] - u[0] * hw, p[1] - hh, p[2] - u[2] * hw], [p[0] + u[0] * hw, p[1] - hh, p[2] + u[2] * hw],
      [p[0] + u[0] * hw, p[1] + hh, p[2] + u[2] * hw], [p[0] - u[0] * hw, p[1] + hh, p[2] - u[2] * hw], n, 1, r);
    WIN.push({ p: p, n: n, v: first, lit: 0, to: 0, tone: 0, at: 0, item: null });
  }
  T.forEach(function (t) {
    var w = t[2] * BAY, dp = t[3] * BAY, h = t[4] * FL + 0.5, x = t[0], z = t[1], e = 0.012;
    box(x - w / 2, 0, z - dp / 2, x + w / 2, h, z + dp / 2, 0, 0);
    box(x - w / 2 - 0.09, 0, z - dp / 2 - 0.09, x + w / 2 + 0.09, 0.42, z + dp / 2 + 0.09, 0, 0.4);       // 필로티
    box(x - w * 0.28, h, z - dp * 0.28, x + w * 0.28, h + 0.42, z + dp * 0.28, 0, 0.2);                    // 옥탑
    box(x - w / 2 - 0.04, h - 0.05, z - dp / 2 - 0.04, x + w / 2 + 0.04, h + 0.02, z + dp / 2 + 0.04, 2, 0); // 옥상 간접조명
    [0, 1].forEach(function (s) { var fx = s ? x + w / 2 : x - w / 2; box(fx - 0.035, 0.42, z + dp / 2, fx + 0.035, h, z + dp / 2 + 0.07, 0, 0.7); }); // 모서리 세로선
    var core = Math.floor(t[2] / 2);
    for (var f = 0; f < t[4]; f++) {
      var y = 0.42 + FL * (f + 0.55);
      if (y > h - 0.2) continue;
      for (var i = 0; i < t[2]; i++) {
        var cx = x - w / 2 + BAY * (i + 0.5), nar = (t[2] % 2 && i === core) ? 0.16 : 0.37;
        win([cx, y, z + dp / 2 + e], [1, 0, 0], [0, 0, 1], nar, 0.19);
      }
      for (var j = 0; j < t[3]; j++) {
        var cz = z - dp / 2 + BAY * (j + 0.5);
        win([x + w / 2 + e, y, cz], [0, 0, -1], [1, 0, 0], 0.3, 0.19);
        win([x - w / 2 - e, y, cz], [0, 0, 1], [-1, 0, 0], 0.3, 0.19);
      }
    }
  });
  // 먼 도시 윤곽
  for (var i = 0; i < 46; i++) { var a = -1.5 + 3 * i / 45, R = 25 + rnd() * 7, bx = Math.sin(a) * R, bz = -Math.cos(a) * R * 0.7 - 4, bw = 0.7 + rnd() * 1.3; box(bx - bw, 0, bz - 0.6, bx + bw, 1.6 + rnd() * rnd() * 7, bz + 0.6, 0, 0.1); }
  // 나무: 납작한 팔면체
  function tree(x, z, r) { var y = r * 1.15, top = [x, y + r * 1.2, z], bot = [x, y - r, z], ring = []; for (var k = 0; k < 6; k++) ring.push([x + Math.cos(k * 1.047) * r, y, z + Math.sin(k * 1.047) * r]);
    for (k = 0; k < 6; k++) { var A = ring[k], B = ring[(k + 1) % 6], m = (k + .5) * 1.047, n = [Math.cos(m) * .8, .6, Math.sin(m) * .8], n2 = [Math.cos(m) * .8, -.6, Math.sin(m) * .8]; [[A, n], [top, n], [B, n], [A, n2], [B, n2], [bot, n2]].forEach(function (q) { V.push(q[0][0], q[0][1], q[0][2], q[1][0], q[1][1], q[1][2], 3, 0); }); } }
  for (i = 0; i < 90; i++) { var tx = -11 + rnd() * 22, tz = -5 + rnd() * 9.6; if (T.some(function (t) { return Math.abs(tx - t[0]) < t[2] * BAY / 2 + .35 && Math.abs(tz - t[1]) < t[3] * BAY / 2 + .35; })) continue; tree(tx, tz, 0.10 + rnd() * 0.10); }

  // ── 셰이더
  function sh(type, src) { var s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; }
  function prog(vs, fs, attrs) { var p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, vs)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, fs)); attrs.forEach(function (n, k) { gl.bindAttribLocation(p, k, n); }); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p)); return p; }
  function U(p, names) { var o = {}; names.forEach(function (n) { o[n] = gl.getUniformLocation(p, n); }); return o; }
  var P1, P2, P3;
  try {
    P1 = prog('attribute vec3 p;attribute vec3 n;attribute vec2 k;attribute vec2 l;uniform mat4 m;uniform mediump vec3 eye;uniform mediump float flip;varying vec3 vn;varying vec3 vw;varying vec2 vk;varying vec2 vl;void main(){vn=n;vw=p;vk=k;vl=l;gl_Position=m*vec4(p.x,p.y*flip,p.z,1.);}',
      'precision mediump float;varying vec3 vn;varying vec3 vw;varying vec2 vk;varying vec2 vl;uniform vec3 eye;uniform float flip;uniform float cam;void main(){vec3 n=normalize(vn);vec3 v=normalize(eye-vw);'
      + 'float sky=max(dot(n,normalize(vec3(-.45,.75,.55))),0.);float glow=max(dot(n,normalize(vec3(-.85,.12,-.35))),0.);'
      + 'vec3 c=vec3(.105,.155,.235)+vec3(.20,.27,.36)*sky+vec3(.62,.36,.24)*glow;c*=.80+.24*smoothstep(0.,9.,vw.y);c+=vk.y*.05;'
      + 'if(vk.x>2.5){c=vec3(.05,.10,.12)+vec3(.09,.14,.14)*sky+vec3(.2,.12,.08)*glow;}else if(vk.x>1.5){c=vec3(1.,.80,.55);}'
      + 'else if(vk.x>.5){float fr=pow(1.-abs(dot(n,v)),2.);vec3 g=mix(vec3(.045,.075,.125),vec3(.36,.45,.55),.16+.5*fr+.16*vk.y);g+=vec3(.55,.32,.2)*glow*.7+vec3(.30,.17,.10)*(1.-smoothstep(1.,8.,vw.y))*(.4+.6*vk.y);'
      + 'vec3 w=mix(vec3(1.,.72,.40),vec3(1.,.84,.60),vk.y);w=mix(w,vec3(1.,.50,.27),vl.y);c=mix(g,w,vl.x);}'
      + 'float dist=length(eye-vw);float fog=smoothstep(cam+2.,cam+30.,dist);c=mix(c,vec3(.60,.55,.55),fog*.86);float a=1.;'
      + 'if(flip<0.){a=.42*exp(-vw.y*.30);c*=.85;}gl_FragColor=vec4(c*a,a);}', ['p', 'n', 'k', 'l']);
    P2 = prog('attribute vec3 p;attribute vec2 l;uniform mat4 m;uniform float s;uniform mediump float flip;uniform vec3 eye;varying vec2 vl;void main(){vl=l;vec3 q=p+normalize(eye-p)*.9;gl_Position=m*vec4(q.x,q.y*flip,q.z,1.);gl_PointSize=s*(.7+l.x*.5)/gl_Position.w;}',
      'precision mediump float;varying vec2 vl;uniform float flip;void main(){float d=length(gl_PointCoord-.5)*2.;float a=pow(max(1.-d,0.),2.6)*vl.x*.42;if(flip<0.)a*=.35;vec3 c=mix(vec3(1.,.54,.24),vec3(1.,.34,.16),vl.y);gl_FragColor=vec4(c*a,0.);}', ['p', 'l']);
    P3 = prog('attribute vec3 p;uniform mat4 m;varying vec3 vw;void main(){vw=p;gl_Position=m*vec4(p,1.);}',
      'precision mediump float;varying vec3 vw;void main(){float r=length(vw.xz*vec2(.75,1.));float a=.80*(1.-smoothstep(9.,30.,r));vec3 c=mix(vec3(.075,.12,.19),vec3(.20,.24,.31),smoothstep(3.,22.,r));gl_FragColor=vec4(c*a,a);}', ['p']);
  } catch (e) { if (window.console) console.warn('city', e.message); hero.classList.add('flat'); cap.hidden = true; return; }
  var u1 = U(P1, ['m', 'eye', 'flip', 'cam']), u2 = U(P2, ['m', 's', 'flip', 'eye']), u3 = U(P3, ['m']);

  var nV = V.length / 8, L = new Float32Array(nV * 2), GP = new Float32Array(WIN.length * 3), GL = new Float32Array(WIN.length * 2);
  WIN.forEach(function (w, k) { GP[k * 3] = w.p[0] + w.n[0] * .05; GP[k * 3 + 1] = w.p[1]; GP[k * 3 + 2] = w.p[2] + w.n[2] * .05; });
  function buf(data, mode) { var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, mode || gl.STATIC_DRAW); return b; }
  var bV = buf(new Float32Array(V)), bL = buf(L, gl.DYNAMIC_DRAW), bGP = buf(GP), bGL = buf(GL, gl.DYNAMIC_DRAW), bF = buf(new Float32Array([-60, 0, -60, 60, 0, -60, 60, 0, 30, -60, 0, -60, 60, 0, 30, -60, 0, 30]));

  // ── 카메라
  function mul(a, b) { var o = new Float32Array(16); for (var c = 0; c < 4; c++) for (var r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; }
  function look(e, t) { var z = nrm([e[0] - t[0], e[1] - t[1], e[2] - t[2]]), x = nrm([z[2], 0, -z[0]]), y = [z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0]];
    return new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -dot(x, e), -dot(y, e), -dot(z, e), 1]); }
  function nrm(v) { var l = Math.hypot(v[0], v[1], v[2]) || 1; return [v[0] / l, v[1] / l, v[2] / l]; }
  function dot(a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
  var W = 0, H = 0, dpr = 1, M = null, EYE = [0, 0, 0], yaw = 0.42, vel = 0, drag = null, px = 0, py = 0, sx = 0, sy = 0;
  function camera(t) {
    var wide = W > 820, asp = W / H, sway = still ? 0 : Math.sin(t * 0.00016) * 0.14;
    var ang = yaw + sway + sx * 0.10, scr = Math.min(1, Math.max(0, window.scrollY / Math.max(1, H)));
    var dist = wide ? 30 : Math.max(33, Math.min(46, 25 / Math.min(asp, 1)));
    var pitch = 0.13 + scr * 0.34 - sy * 0.035, tgt = [0, 4.2, -1];
    EYE = [tgt[0] + Math.sin(ang) * Math.cos(pitch) * dist, tgt[1] - 1.5 + Math.sin(pitch) * dist, tgt[2] + Math.cos(ang) * Math.cos(pitch) * dist];
    var f = 1 / Math.tan(0.30), n = 1, r = 90;
    var P = new Float32Array([f / asp, 0, 0, 0, 0, f, 0, 0, wide ? -0.38 : 0, wide ? 0.13 : 0.16, (r + n) / (n - r), -1, 0, 0, 2 * r * n / (n - r), 0]);
    M = mul(P, look(EYE, tgt));
  }
  function project(p) { var w = M[3] * p[0] + M[7] * p[1] + M[11] * p[2] + M[15]; return [((M[0] * p[0] + M[4] * p[1] + M[8] * p[2] + M[12]) / w * .5 + .5) * W, (.5 - (M[1] * p[0] + M[5] * p[1] + M[9] * p[2] + M[13]) / w * .5) * H]; }
  function blocked(p, eye) { // 앞 건물에 가린 창인지
    var dx = eye[0] - p[0], dy = eye[1] - p[1], dz = eye[2] - p[2];
    return T.some(function (t) { var a = 0.002, b = 1, lo = [t[0] - t[2] * BAY / 2, 0, t[1] - t[3] * BAY / 2], hi = [t[0] + t[2] * BAY / 2, t[4] * FL + .5, t[1] + t[3] * BAY / 2], D = [dx, dy, dz];
      for (var k = 0; k < 3; k++) { if (Math.abs(D[k]) < 1e-6) { if (p[k] < lo[k] || p[k] > hi[k]) return false; continue; } var q = (lo[k] - p[k]) / D[k], s = (hi[k] - p[k]) / D[k]; a = Math.max(a, Math.min(q, s)); b = Math.min(b, Math.max(q, s)); }
      return a < b; });
  }

  // ── 공고 ↔ 창
  var POOL = null, BY = {}, dirty = true, t0 = 0;
  function pool() { // 여러 각도에서 모두 보이는 창만 공고에 배정
    var eyes = [0.24, 0.42, 0.60].map(function (g) { return [Math.sin(g) * 19, 5, Math.cos(g) * 19]; });
    var ok = WIN.filter(function (w) { return eyes.every(function (e) { return dot(w.n, [e[0] - w.p[0], e[1] - w.p[1], e[2] - w.p[2]]) > 1 && !blocked(w.p, e); }); });
    for (var k = ok.length - 1; k > 0; k--) { var j = Math.floor(rnd() * (k + 1)), x = ok[k]; ok[k] = ok[j]; ok[j] = x; }
    return ok;
  }
  function sync() {
    var open = window.NOTE_OPEN || []; if (!POOL) POOL = pool();
    var keep = {}; open.forEach(function (o) { keep[o.id] = 1; });
    Object.keys(BY).forEach(function (id) { if (!keep[id]) { BY[id].item = null; BY[id].to = 0; delete BY[id]; } });
    var free = POOL.filter(function (w) { return !w.item; }), now = performance.now(), on = 0;
    open.forEach(function (o) {
      if (o.on) on++; var w = BY[o.id]; if (!w) { w = free.pop(); if (!w) return; BY[o.id] = w; w.at = now + (still ? 0 : 250 + rnd() * 1900); }
      w.item = o; w.to = o.on ? 1 : 0.13; w.tone = o.hot ? 1 : 0;
    });
    cap.innerHTML = on ? '<b>' + (window.NOTE_WHERE || '전국') + ' ' + on + '건</b> 열려 있어요. 불 켜진 창을 누르면 그 공고가 나와요.' : /공고$/.test(window.NOTE_WHERE || '') ? NOTE_WHERE + ' 중에 지금 열린 것이 없어요.' : (window.NOTE_WHERE || '') + '에 지금 열린 공고가 없어요.';
    if (sel && (!sel.item || !sel.item.on)) pick(null);
    dirty = true; kick();
  }
  function lights(now, dt) {
    if (!dirty) return; var moving = false;
    WIN.forEach(function (w, k) {
      if (w.at > now) { moving = true; return; }
      var df = w.to - w.lit; if (Math.abs(df) > .004) { w.lit += still ? df : df * Math.min(1, dt * 0.0045); moving = true; } else w.lit = w.to;
      var v = w === sel ? 1.5 : w.lit; for (var j = 0; j < 6; j++) { L[(w.v + j) * 2] = Math.min(v, 1); L[(w.v + j) * 2 + 1] = w.tone; }
      GL[k * 2] = v; GL[k * 2 + 1] = w.tone;
    });
    gl.bindBuffer(gl.ARRAY_BUFFER, bL); gl.bufferSubData(gl.ARRAY_BUFFER, 0, L); gl.bindBuffer(gl.ARRAY_BUFFER, bGL); gl.bufferSubData(gl.ARRAY_BUFFER, 0, GL);
    dirty = moving;
  }

  // ── 그리기
  function at(i, b, n, stride, off) { gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, stride, off); }
  function solids(flip) { gl.useProgram(P1); at(0, bV, 3, 32, 0); at(1, bV, 3, 32, 12); at(2, bV, 2, 32, 24); at(3, bL, 2, 0, 0); gl.uniformMatrix4fv(u1.m, false, M); gl.uniform3fv(u1.eye, EYE); gl.uniform1f(u1.flip, flip); gl.uniform1f(u1.cam, Math.hypot(EYE[0], EYE[1], EYE[2])); gl.drawArrays(gl.TRIANGLES, 0, nV); }
  function glows(flip) { gl.useProgram(P2); at(0, bGP, 3, 0, 0); at(1, bGL, 2, 0, 0); gl.disableVertexAttribArray(2); gl.disableVertexAttribArray(3); gl.uniformMatrix4fv(u2.m, false, M); gl.uniform1f(u2.s, H * dpr * 2.7); gl.uniform1f(u2.flip, flip); gl.uniform3fv(u2.eye, EYE); gl.depthMask(false); gl.drawArrays(gl.POINTS, 0, WIN.length); gl.depthMask(true); }
  function draw(t) {
    camera(t);
    gl.viewport(0, 0, cv.width, cv.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.useProgram(P3); at(0, bF, 3, 0, 0); [1, 2, 3].forEach(function (k) { gl.disableVertexAttribArray(k); }); gl.uniformMatrix4fv(u3.m, false, M); gl.depthMask(false); gl.drawArrays(gl.TRIANGLES, 0, 6); gl.depthMask(true);
    solids(-1); glows(-1); gl.clear(gl.DEPTH_BUFFER_BIT); solids(1); glows(1);
    if (sel) place();
  }
  var raf = 0, last = 0, seen = true;
  function frame(now) {
    raf = 0; if (!seen || document.hidden) return;
    var dt = Math.min(60, now - last);
    if (now - last < 30 && !drag) { raf = requestAnimationFrame(frame); return; } // 초당 약 30장이면 충분 (배터리)
    last = now; sx += (px - sx) * .06; sy += (py - sy) * .06;
    if (!drag) { yaw += vel; vel *= .93; if (yaw < 0.16) yaw += (0.16 - yaw) * .1; if (yaw > 0.66) yaw += (0.66 - yaw) * .1; }
    lights(now, dt); draw(now);
    if (!still || dirty || drag || Math.abs(vel) > .0005) raf = requestAnimationFrame(frame);
  }
  function kick() { if (!raf && seen) raf = requestAnimationFrame(frame); }
  function size() { var r = cv.getBoundingClientRect(); W = r.width; H = r.height; dpr = Math.min(window.devicePixelRatio || 1, 2); cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); kick(); }
  if (window.ResizeObserver) new ResizeObserver(size).observe(cv); else addEventListener('resize', size);
  if (window.IntersectionObserver) new IntersectionObserver(function (e) { seen = e[e.length - 1].isIntersecting; kick(); }).observe(hero);
  document.addEventListener('visibilitychange', kick); if (still) addEventListener('scroll', kick, { passive: true });
  cv.addEventListener('webglcontextlost', function (e) { e.preventDefault(); seen = false; hero.classList.add('flat'); pick(null); cap.hidden = true; });

  // ── 만지기: 좌우로 끌면 돌아가고, 창을 누르면 공고 이름표
  var sel = null;
  function near(e, lim) { var r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, best = null, bd = lim; if (!M) return null;
    POOL && POOL.forEach(function (w) { if (!w.item || !w.item.on) return; var s = project(w.p), q = Math.hypot(s[0] - x, s[1] - y); if (q < bd && !blocked(w.p, EYE)) { bd = q; best = w; } }); return best; }
  function pick(w) { if (w === sel) return; sel = w; dirty = true; tip.hidden = !w; if (w) { tip.innerHTML = ''; var a = document.createElement('small'), b = document.createElement('b'); a.textContent = w.item.label; b.textContent = w.item.name; if (w.item.hot) a.className = 'hot'; tip.appendChild(a); tip.appendChild(b); place(); } kick(); }
  function place() { var s = project(sel.p), tw = tip.offsetWidth, x = Math.max(12, Math.min(W - tw - 12, s[0] - tw / 2)); tip.style.transform = 'translate(' + x.toFixed(1) + 'px,' + (s[1] - tip.offsetHeight - 14).toFixed(1) + 'px)'; }
  cv.addEventListener('pointerdown', function (e) { drag = { x: e.clientX, y: e.clientY, m: 0 }; vel = 0; try { cv.setPointerCapture(e.pointerId); } catch (x) { } kick(); });
  cv.addEventListener('pointermove', function (e) {
    if (drag) { var dx = e.clientX - drag.x; drag.m += Math.abs(dx); drag.x = e.clientX; vel = -dx * 0.0035; yaw += vel; yaw = Math.max(0.02, Math.min(0.80, yaw)); return; }
    if (e.pointerType === 'mouse') { px = e.clientX / W * 2 - 1; py = e.clientY / H * 2 - 1; var w = near(e, 16); if (w || !sel || !sel.held) pick(w); cv.style.cursor = w ? 'pointer' : 'grab'; }
  });
  function up(e) { if (!drag) return; var m = drag.m; drag = null; if (e.type === 'pointerup' && m < 6) { var w = near(e, e.pointerType === 'mouse' ? 16 : 30); if (w && e.pointerType === 'mouse') return go(w); pick(w); } }
  cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
  function go(w) { var id = w.item.id; pick(null); if (window.noteGo) noteGo(id); }
  tip.addEventListener('click', function () { if (sel) go(sel); });

  document.addEventListener('note:render', sync); size(); if (window.NOTE_OPEN) sync();
  window.__city = { pool: function () { return POOL.length; }, win: function () { return WIN.filter(function (w) { return w.item && w.item.on; }).map(function (w) { var s = project(w.p); return { id: w.item.id, x: s[0], y: s[1], hid: blocked(w.p, EYE) }; }); } };
})();
