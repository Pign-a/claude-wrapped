// Captures exact frames of wrapped.html with headless Chrome (DevTools protocol, no packages).
// Stills:  node frames.mjs stills <dir>        (one picture per card)
// Video:   node frames.mjs video <file.mp4>    (30 fps, needs ffmpeg)
// Thumb:   node frames.mjs thumb <file.jpg>    (the cover at rest, for LinkedIn and others)
// Frames:  node frames.mjs at <dir> 1.5 12 ...  (exact moments, to check a cut)
// Live:    node frames.mjs live <shot.png>     (plays 12 s in real time and reports where it got)
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, writeFileSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const [mode, target] = process.argv.slice(2);
// Chrome or Edge, wherever this system keeps it (or set CHROME to its path).
const chrome = [process.env.CHROME,
  "C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
  path.join(process.env.LOCALAPPDATA || "", "Google/Chrome/Application/chrome.exe"),
  "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", "C:/Program Files/Microsoft/Edge/Application/msedge.exe",
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
  "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium", "/usr/bin/chromium-browser", "/usr/bin/microsoft-edge",
].find((p) => p && existsSync(p));
if (!chrome) { console.error("No encontré Chrome ni Edge. Instalá uno o poné su ruta en la variable CHROME."); process.exit(1); }
const profile = mkdtempSync(path.join(tmpdir(), "wrapped-chrome-"));
const proc = spawn(chrome, ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`,
  "--hide-scrollbars", "--force-device-scale-factor=1", "--autoplay-policy=no-user-gesture-required", "about:blank"], { stdio: ["ignore", "ignore", "pipe"] });

const endpoint = await new Promise((resolve, reject) => {
  let log = "";
  proc.stderr.on("data", (d) => { log += d; const m = log.match(/ws:\/\/\S+/); if (m) resolve(m[0]); });
  setTimeout(() => reject(new Error("Chrome did not start")), 20000);
});

const ws = new WebSocket(endpoint);
await new Promise((r) => ws.addEventListener("open", r, { once: true }));
let id = 0;
const waiting = new Map();
ws.addEventListener("message", (e) => {
  const m = JSON.parse(e.data);
  const w = waiting.get(m.id);
  if (!w) return;
  waiting.delete(m.id);
  m.error ? w.reject(new Error(m.error.message)) : w.resolve(m.result);
});
const send = (method, params = {}, sessionId) => new Promise((resolve, reject) => {
  waiting.set(++id, { resolve, reject });
  ws.send(JSON.stringify({ id, method, params, sessionId }));
});

const { targetId } = await send("Target.createTarget", { url: "about:blank" });
const { sessionId } = await send("Target.attachToTarget", { targetId, flatten: true });
const page = (method, params) => send(method, params, sessionId);
await page("Emulation.setDeviceMetricsOverride", { width: 1080, height: 1920, deviceScaleFactor: 1, mobile: false });
await page("Page.enable");
await page("Page.navigate", { url: pathToFileURL(path.join(here, "wrapped.html")).href + "?capture&t=0" });
const evaluate = async (expression) => {
  const r = await page("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text);
  return r.result.value;
};
for (let i = 0; i < 100 && !(await evaluate("typeof window.ready !== 'undefined'")); i++) await new Promise((r) => setTimeout(r, 100));
await evaluate("window.ready.then(() => true)");

const shot = async (t, format) => {
  await evaluate(`render(${t}); new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(true))))`);
  const { data } = await page("Page.captureScreenshot", format === "jpeg" ? { format, quality: 95 } : { format });
  return Buffer.from(data, "base64");
};

const timing = JSON.parse(readFileSync(path.join(here, "timing.json"), "utf8"));
if (mode === "stills") {
  mkdirSync(target, { recursive: true });
  for (const [i, t] of timing.stills.entries()) writeFileSync(path.join(target, `${String(i + 1).padStart(2, "0")}.png`), await shot(t, "png"));
  console.log("stills:", timing.stills.length);
} else if (mode === "at") {
  mkdirSync(target, { recursive: true });
  for (const t of process.argv.slice(4).map(Number)) writeFileSync(path.join(target, `t${String(t).replace(".", "_")}.png`), await shot(t, "png"));
} else if (mode === "live") {
  // Plays the story as a person would see it, in real time, and checks that it advances.
  await page("Page.navigate", { url: pathToFileURL(path.join(here, "wrapped.html")).href });
  await evaluate("window.ready.then(() => { start(); return true })");
  await new Promise((r) => setTimeout(r, 12000));
  console.log("audio:", await evaluate("JSON.stringify({t: au.currentTime, paused: au.paused, error: !!au.error})"));
  const state = await evaluate(`JSON.stringify({ visible: [...document.querySelectorAll('.scene')].findIndex(e => e.style.visibility === 'visible') + 1, bars: [...document.querySelectorAll('#bars i')].filter(i => i.style.transform === 'scaleX(1)').length })`);
  console.log("tras 12 s:", state);
  const { data } = await page("Page.captureScreenshot", { format: "png" });
  writeFileSync(target, Buffer.from(data, "base64"));
} else if (mode === "thumb") {
  // The cover at rest, without the progress bar: the picture people see before they press play.
  await evaluate(`document.getElementById("bars").style.visibility = "hidden"; true`);
  const at = timing.cards[0] - 1.1;
  writeFileSync(target, await shot(at, "jpeg"));
  console.log("miniatura:", target, "en", at, "s");
} else if (mode === "video") {
  const fps = 30;
  const frames = Math.round((Number(process.argv[4]) || timing.seconds) * fps);
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(fps), "-i", "-", "-i", path.join(here, "soundtrack.wav"),
    "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", target],
    { stdio: ["pipe", "inherit", "inherit"] });
  for (let f = 0; f < frames; f++) {
    if (!ff.stdin.write(await shot(f / fps, "jpeg"))) await new Promise((r) => ff.stdin.once("drain", r));
  }
  ff.stdin.end();
  const code = await new Promise((r) => ff.on("close", r));
  console.log("video:", frames, "frames, ffmpeg exit", code);
}
ws.close();
proc.kill();
await new Promise((r) => proc.once("exit", r));
try { rmSync(profile, { recursive: true, force: true }); } catch {}
process.exit(0);
