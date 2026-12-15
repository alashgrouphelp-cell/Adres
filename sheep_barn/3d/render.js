// node render.js OUT_DIR [view ...]  — рендер видов через headless Chromium
const { chromium } = require("playwright");
const http = require("http"), fs = require("fs"), path = require("path");
const root = __dirname;
const three = process.env.THREE_DIR || path.join(root, "node_modules/three");
const types = { ".js": "text/javascript", ".html": "text/html" };
const srv = http.createServer((req, res) => {
  let p = decodeURIComponent(req.url.split("?")[0]);
  const f = p.startsWith("/three/") ? path.join(three, p.slice(7)) : path.join(root, p === "/" ? "index.html" : p);
  fs.readFile(f, (e, d) => { if (e) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { "Content-Type": types[path.extname(f)] || "application/octet-stream" }); res.end(d); });
}).listen(0);
(async () => {
  const out = process.argv[2] || "renders";
  fs.mkdirSync(out, { recursive: true });
  const W = 3200, H = 1800;
  const browser = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
  const page = await browser.newPage({ viewport: { width: 800, height: 450 } });
  page.on("console", (m) => console.log("[page]", m.text()));
  page.on("pageerror", (e) => console.log("[err]", e.message));
  await page.goto(`http://localhost:${srv.address().port}/index.html?w=${W}&h=${H}&mode=${process.env.MODE || "barn"}`);
  await page.waitForFunction("window.ready === true", null, { timeout: 600000 });
  const views = process.argv.slice(3).length ? process.argv.slice(3) : await page.evaluate("window.VIEWS");
  for (const v of views) {
    const t = Date.now();
    const url = await page.evaluate((n) => window.renderView(n), v);
    fs.writeFileSync(path.join(out, `${v}.png`), Buffer.from(url.split(",")[1], "base64"));
    console.log(v, ((Date.now() - t) / 1000).toFixed(1) + "s");
  }
  await browser.close(); srv.close();
})();
