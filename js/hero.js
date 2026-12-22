// The black hole behind the name. The pictures are calculated offline with the ray code of the game; the gas is moved along its own streaks.
// flow.webp says for each point which way the streaks run (red, green) and how far they may move (blue).
// hole.webp shows the whole view. near and close are parts of the same view, rendered again at a higher resolution, for the zoom.
// Without WebGL 2, or if the visitor prefers less motion, the plain picture stays.
const box = document.querySelector(".hole"), img = box?.querySelector("img");
const hero = box?.closest(".hero"), stage = hero?.parentElement;
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const PIVOT = [.796, .37];                             // the point the zoom runs into, the same as transform-origin in site.css
const PARTS = [["near", .5, .03, .5, .75], ["close", .671, .18, .25, .375]];   // name, then left, top, width and height within hole.webp

// Scrolling: the name is pulled in and the hole grows until its shadow fills the screen.
let p = 0, zoom = 1, redraw = () => {};
const fall = () => {
  if (calm.matches) return;
  const way = stage.offsetHeight - hero.offsetHeight;
  p = Math.min(1, Math.max(0, scrollY / (way || 1))); zoom = Math.exp(p * p * 2.9);
  hero.style.setProperty("--p", p.toFixed(4));
  box.style.setProperty("--z", zoom.toFixed(3));
  redraw();
};
if (hero) {
  const set = () => { document.documentElement.classList.toggle("moves", !calm.matches); hero.style.removeProperty("--p"); box.style.removeProperty("--z"); fall(); };
  addEventListener("scroll", fall, { passive: true }); addEventListener("resize", fall); calm.addEventListener("change", set); set();
}

const load = async src => { const i = new Image(); i.src = src; await i.decode(); return i; };

const VERT = `#version 300 es
in vec2 p; void main(){ gl_Position = vec4(p * 2. - 1., 0., 1.); }`;
const FRAG = `#version 300 es
precision highp float;
uniform sampler2D whole, near, close, flow;
uniform vec4 place;                                    // left, top, width, height of the picture on the canvas
uniform vec4 nearAt, closeAt; uniform vec2 there;      // where the parts lie, and whether they are loaded (0 to 1)
uniform vec2 pivot; uniform float zoom, t, high, dark;
out vec4 colour;

float cover(vec2 u){ vec2 e = smoothstep(vec2(0.), vec2(.07), u) * smoothstep(vec2(0.), vec2(.07), 1. - u); return e.x * e.y; }
vec3 look(vec2 u, vec2 dx, vec2 dy){
  vec2 a = (u - nearAt.xy) / nearAt.zw, b = (u - closeAt.xy) / closeAt.zw;
  if (nearAt.x + nearAt.z > .999) a.x = min(a.x, .93);
  float ka = cover(a) * there.x, kb = cover(b) * there.y;
  vec3 c = vec3(0.);
  if (kb < 1. && ka < 1.) c = textureGrad(whole, u, dx, dy).rgb;
  a = (u - nearAt.xy) / nearAt.zw;
  if (ka > 0. && kb < 1.) c = mix(c, textureGrad(near, a, dx / nearAt.zw, dy / nearAt.zw).rgb, ka);
  if (kb > 0.) c = mix(c, textureGrad(close, b, dx / closeAt.zw, dy / closeAt.zw).rgb, kb);
  return c;
}
void main(){
  vec2 at = vec2(gl_FragCoord.x, high - gl_FragCoord.y);
  vec2 u = pivot + ((at - place.xy) / place.zw - pivot) / zoom;
  vec2 dx = dFdx(u), dy = dFdy(u);
  if (any(lessThan(u, vec2(0.))) || any(greaterThan(u, vec2(1.)))) { colour = vec4(0., 0., 0., 1.); return; }
  vec4 f = texture(flow, u);
  vec2 way = (f.rg - .5) * 2. * f.b * vec2(1., 2.4) * .034;
  // Two copies, half a turn apart: each fades out before its stretch shows. The start differs from place to place, so nothing pulses.
  float a = fract(t + u.x * 1.7 + u.y * 1.1), b = fract(a + .5);
  vec3 c = mix(look(u - way * (a - .5), dx, dy), look(u - way * (b - .5), dx, dy), abs(a * 2. - 1.));
  c *= smoothstep(0., .24, u.y) * smoothstep(1., .82, u.y) * dark;
  float grain = fract(52.9829189 * fract(dot(at, vec2(.06711056, .00583715))));   // half a step of noise, against bands in the dark
  colour = vec4(c + (grain - .5) / 255. * step(.002, c.r + c.g + c.b), 1.);
}`;

async function start() {
  const c = document.createElement("canvas");
  const gl = c.getContext("webgl2", { alpha: false, antialias: false, powerPreference: "low-power" });
  if (!gl) return;
  const [whole, flow] = await Promise.all([load(img.currentSrc || img.src), load(box.dataset.flow)]);
  const prog = gl.createProgram();
  for (const [kind, text] of [[gl.VERTEX_SHADER, VERT], [gl.FRAGMENT_SHADER, FRAG]]) {
    const s = gl.createShader(kind); gl.shaderSource(s, text); gl.compileShader(s); gl.attachShader(prog, s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(s));
  }
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return;
  gl.useProgram(prog);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 2, 0, 0, 2]), gl.STATIC_DRAW);
  const P = gl.getAttribLocation(prog, "p");
  gl.enableVertexAttribArray(P); gl.vertexAttribPointer(P, 2, gl.FLOAT, false, 0, 0);
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
  const U = n => gl.getUniformLocation(prog, n);
  const put = (n, name, source) => {
    gl.activeTexture(gl.TEXTURE0 + n); gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB8, gl.RGB, gl.UNSIGNED_BYTE, source);
    gl.generateMipmap(gl.TEXTURE_2D);
    for (const [k, v] of [["MIN_FILTER", "LINEAR_MIPMAP_LINEAR"], ["MAG_FILTER", "LINEAR"], ["WRAP_S", "CLAMP_TO_EDGE"], ["WRAP_T", "CLAMP_TO_EDGE"]])
      gl.texParameteri(gl.TEXTURE_2D, gl["TEXTURE_" + k], gl[v]);
    gl.uniform1i(U(name), n);
  };
  put(0, "whole", whole); put(1, "flow", flow);
  const black = new ImageData(1, 1), there = [0, 0], here = [false, false];
  PARTS.forEach(([name, ...at], n) => { put(2 + n, name, black); gl.uniform4f(U(name + "At"), ...at); });
  gl.uniform2f(U("pivot"), ...PIVOT);
  const [T, PLACE, ZOOM, HIGH, DARK, THERE] = ["t", "place", "zoom", "high", "dark", "there"].map(U);

  let fine = 1, seen = true, last = 0, clock = 0, on = false, late = 0;
  const size = () => {
    fine = Math.min(devicePixelRatio, 2);
    c.width = Math.round(hero.clientWidth * fine); c.height = Math.round(hero.clientHeight * fine);
    gl.viewport(0, 0, c.width, c.height);
  };
  const paint = () => {
    gl.uniform1f(T, clock / 7);
    gl.uniform4f(PLACE, box.offsetLeft * fine, box.offsetTop * fine, box.offsetWidth * fine, box.offsetHeight * fine);
    gl.uniform1f(ZOOM, zoom); gl.uniform1f(HIGH, c.height); gl.uniform1f(DARK, Math.min(1, (1 - p) * 7));
    gl.uniform2f(THERE, ...there);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  };
  const draw = now => {
    if (!on) return;
    requestAnimationFrame(draw);
    if (!late && now - last < 31) return;              // 30 pictures a second are enough for slow gas; while scrolling, every picture counts
    const step = Math.min(now - last, 100) / 1000; last = now; late = 0;
    if (p < 1) clock += step;
    here.forEach((h, n) => { if (h) there[n] = Math.min(1, there[n] + step * 2); });
    paint();
  };
  const check = () => {
    const want = seen && !document.hidden && !calm.matches;
    hero.classList.toggle("drawn", !calm.matches);
    if (want && !on) { on = true; last = performance.now(); requestAnimationFrame(draw); } else if (!want) on = false;
  };
  redraw = () => { late = 1; };
  size(); addEventListener("resize", () => { size(); paint(); });
  c.addEventListener("webglcontextlost", () => { on = false; hero.classList.remove("drawn"); c.remove(); });
  c.setAttribute("aria-hidden", "true");
  box.after(c); paint();
  new IntersectionObserver(e => { seen = e[0].isIntersecting; check(); }).observe(hero);
  document.addEventListener("visibilitychange", check);
  calm.addEventListener("change", check);
  check();
  if (navigator.connection?.saveData) return;
  const small = Math.max(c.width, c.height) < 2000 ? "-small" : "";
  for (const [n, [name]] of PARTS.entries()) { put(2 + n, name, await load(`assets/hero/${name}${small}.webp`)); here[n] = true; }
}
if (box) (img.complete ? Promise.resolve() : new Promise(ok => { img.onload = ok; })).then(start).catch(e => console.error(e));
