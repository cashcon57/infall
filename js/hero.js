// The black hole behind the name. One screenshot out of Unreal; the gas is moved along its own streaks.
// flow.webp says for each point which way the streaks run (red, green) and how far they may move (blue).
// Without WebGL, or if the visitor prefers less motion, the plain picture stays.
const box = document.querySelector(".hole"), img = box?.querySelector("img");
const calm = matchMedia("(prefers-reduced-motion: reduce)");

// Scrolling: the name is pulled in and the hole grows until its shadow fills the screen.
const hero = box?.closest(".hero"), stage = hero?.parentElement;
const fall = () => {
  if (calm.matches) return;
  const way = stage.offsetHeight - hero.offsetHeight, p = Math.min(1, Math.max(0, scrollY / (way || 1)));
  hero.style.setProperty("--p", p.toFixed(4));
  box.style.setProperty("--z", Math.exp(p * p * 2.9).toFixed(3));
};
if (hero) {
  const set = () => { document.documentElement.classList.toggle("moves", !calm.matches); hero.style.removeProperty("--p"); box.style.removeProperty("--z"); fall(); };
  addEventListener("scroll", fall, { passive: true }); addEventListener("resize", fall); calm.addEventListener("change", set); set();
}

const load = src => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = src; });

const VERT = `attribute vec2 p; varying vec2 uv; void main(){ uv = vec2(p.x, 1. - p.y); gl_Position = vec4(p * 2. - 1., 0., 1.); }`;
const FRAG = `precision highp float;
varying vec2 uv; uniform sampler2D pic, flow; uniform float t;
void main(){
  vec4 f = texture2D(flow, uv);
  vec2 way = (f.rg - .5) * 2. * f.b * vec2(1., 2.4) * .034;
  // Two copies, half a turn apart: each fades out before its stretch shows. The start differs from place to place, so nothing pulses.
  float late = uv.x * 1.7 + uv.y * 1.1;
  float a = fract(t + late), b = fract(a + .5);
  vec3 one = texture2D(pic, uv - way * (a - .5)).rgb, two = texture2D(pic, uv - way * (b - .5)).rgb;
  float k = abs(a * 2. - 1.);
  gl_FragColor = vec4(mix(one, two, k), 1.);
}`;

async function start() {
  const c = document.createElement("canvas");
  const gl = c.getContext("webgl", { alpha: false, antialias: false, powerPreference: "low-power" });
  if (!gl) return;
  const [pic, flow] = await Promise.all([load(img.currentSrc || img.src), load(box.dataset.flow)]);
  const prog = gl.createProgram();
  for (const [kind, text] of [[gl.VERTEX_SHADER, VERT], [gl.FRAGMENT_SHADER, FRAG]]) {
    const s = gl.createShader(kind); gl.shaderSource(s, text); gl.compileShader(s); gl.attachShader(prog, s);
  }
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return;
  gl.useProgram(prog);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 2, 0, 0, 2]), gl.STATIC_DRAW);
  const P = gl.getAttribLocation(prog, "p");
  gl.enableVertexAttribArray(P); gl.vertexAttribPointer(P, 2, gl.FLOAT, false, 0, 0);
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
  [pic, flow].forEach((source, n) => {
    gl.activeTexture(gl.TEXTURE0 + n); gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, source);
    for (const [k, v] of [["MIN_FILTER", "LINEAR"], ["MAG_FILTER", "LINEAR"], ["WRAP_S", "CLAMP_TO_EDGE"], ["WRAP_T", "CLAMP_TO_EDGE"]])
      gl.texParameteri(gl.TEXTURE_2D, gl["TEXTURE_" + k], gl[v]);
    gl.uniform1i(gl.getUniformLocation(prog, n ? "flow" : "pic"), n);
  });
  const T = gl.getUniformLocation(prog, "t");
  const size = () => {
    const w = Math.min(1920, Math.round(box.clientWidth * Math.min(devicePixelRatio, 1.5)));
    c.width = w; c.height = Math.round(w * 800 / 1920); gl.viewport(0, 0, c.width, c.height);
  };
  size(); addEventListener("resize", size);
  let seen = true, last = 0, clock = 0, on = false;
  const draw = now => {
    if (!on) return;
    requestAnimationFrame(draw);
    if (now - last < 31) return;                       // 30 pictures a second are enough for slow gas
    clock += Math.min(now - last, 100) / 1000; last = now;
    gl.uniform1f(T, clock / 7);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  };
  const check = () => {
    const want = seen && !document.hidden && !calm.matches;
    c.hidden = calm.matches;
    if (want && !on) { on = true; last = performance.now(); requestAnimationFrame(draw); } else if (!want) on = false;
  };
  c.addEventListener("webglcontextlost", () => { on = false; c.remove(); });
  c.setAttribute("aria-hidden", "true");
  img.after(c);
  new IntersectionObserver(e => { seen = e[0].isIntersecting; check(); }).observe(box);
  document.addEventListener("visibilitychange", check);
  calm.addEventListener("change", check);
  check();
}
if (box) (img.complete ? Promise.resolve() : new Promise(ok => { img.onload = ok; })).then(start).catch(() => {});
