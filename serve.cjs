const http = require("node:http");
const fs = require("node:fs");
const path = require("node:path");
const { spawn } = require("node:child_process");

const backendPort = 8000;
const frontendPort = 5173;
let child;
let web;
let stopping = false;

function health() {
  return new Promise(resolve => {
    const req = http.get({ hostname: "127.0.0.1", port: backendPort, path: "/api/health", timeout: 1200 }, res => {
      let body = "";
      res.on("data", chunk => { body += chunk; });
      res.on("end", () => {
        try {
          const data = JSON.parse(body);
          resolve(res.statusCode === 200 && data.app === "CropXGB" && data.version === "production-history-v1" ? "ready" : "other");
        } catch { resolve("other"); }
      });
    });
    req.on("timeout", () => req.destroy());
    req.on("error", () => resolve("offline"));
  });
}

function stop(code = 0) {
  if (stopping) return;
  stopping = true;
  if (web) web.close();
  if (child && child.exitCode === null) child.kill();
  process.exit(code);
}

function startPython() {
  const executable = process.env.PYTHON || (process.platform === "win32" ? "py" : "python3");
  child = spawn(executable, ["server.py"], { cwd: __dirname, stdio: "inherit" });
  child.on("error", error => {
    console.error("Could not start Python. Install Python or set PYTHON to its executable.", error.message);
    stop(1);
  });
  child.on("exit", code => {
    if (!stopping) {
      console.error("Python stopped before the dashboard could use it. Check the message above and whether port 8000 is already in use.");
      stop(code || 1);
    }
  });
}

async function main() {
  const existing = await health();
  if (existing === "other") {
    console.error("Port 8000 is serving an older or different app. Stop its terminal with Ctrl+C, then run npm run dev again.");
    return stop(1);
  }
  if (existing !== "ready") {
    console.log("Starting the crop prediction service. Loading district production records.");
    startPython();
    let ready = false;
    for (let i = 0; i < 180 && !stopping; i++) {
      if (await health() === "ready") { ready = true; break; }
      await new Promise(resolve => setTimeout(resolve, 500));
    }
    if (!ready) { console.error("Python did not become ready on port 8000."); return stop(1); }
  } else {
    console.log("Using the running CropXGB prediction service on port 8000.");
  }
  web = http.createServer((req, res) => {
    if (req.url.startsWith("/api/")) {
      const upstream = http.request({
        hostname: "127.0.0.1", port: backendPort, path: req.url,
        method: req.method, headers: { ...req.headers, host: "127.0.0.1:" + backendPort }
      }, reply => { res.writeHead(reply.statusCode, reply.headers); reply.pipe(res); });
      upstream.on("error", () => {
        if (!res.headersSent) res.writeHead(502, { "Content-Type": "application/json" });
        res.end(JSON.stringify({ error: "Python prediction service is unavailable." }));
      });
      req.pipe(upstream);
      return;
    }
    if (req.url.split("?")[0] !== "/" && req.url.split("?")[0] !== "/icarus.html") {
      res.writeHead(404); res.end("Page not found"); return;
    }
    fs.readFile(path.join(__dirname, "icarus.html"), (error, data) => {
      if (error) { res.writeHead(500); res.end("Could not read dashboard"); return; }
      res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" }); res.end(data);
    });
  });
  web.on("error", error => { console.error("Could not open the dashboard:", error.message); stop(1); });
  web.listen(frontendPort, "127.0.0.1", () => console.log("Open http://127.0.0.1:" + frontendPort));
}

process.on("SIGINT", () => stop());
process.on("SIGTERM", () => stop());
main().catch(error => { console.error(error.message); stop(1); });

