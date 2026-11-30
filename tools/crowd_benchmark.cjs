// Measure rendered frames and draw submissions in the exported Sindri host.
const assert = require("node:assert/strict");
const { readFile, readdir, mkdir, writeFile } = require("node:fs/promises");
const { createServer } = require("node:http");
const { extname, join, resolve, sep } = require("node:path");
const { chromium } = require("playwright");

const mime = {
  ".html": "text/html", ".js": "text/javascript", ".wasm": "application/wasm",
  ".json": "application/json", ".manifest": "application/json",
};
const sizes = [[1280, 720], [390, 844]];
const sampleSize = 30;

function installProbe() {
  const samples = [];
  let queued = 0;
  let submitted = 0;
  let queuedInstances = 0;
  let submittedInstances = 0;
  let lastFrame = null;
  let warmup = 10;
  let revealed = false;
  addEventListener("sindri:revealed", () => { revealed = true; }, { once: true });

  for (const method of ["draw", "drawIndexed", "drawIndirect", "drawIndexedIndirect"]) {
    const original = GPURenderPassEncoder.prototype[method];
    GPURenderPassEncoder.prototype[method] = function (...args) {
      const result = original.apply(this, args);
      queued++;
      if (method === "draw" || method === "drawIndexed") queuedInstances += args[1] ?? 1;
      return result;
    };
  }
  const originalSubmit = GPUQueue.prototype.submit;
  GPUQueue.prototype.submit = function (...args) {
    const result = originalSubmit.apply(this, args);
    submitted += queued;
    submittedInstances += queuedInstances;
    queued = 0;
    queuedInstances = 0;
    return result;
  };

  function sample(now) {
    if (revealed && submitted > 0) {
      if (warmup > 0) warmup--;
      else if (lastFrame !== null) {
        samples.push({
          interval_ms: now - lastFrame, draw_calls: submitted, direct_instances: submittedInstances,
        });
      }
      lastFrame = now;
    }
    submitted = 0;
    submittedInstances = 0;
    requestAnimationFrame(sample);
  }
  window.crowdProbe = { samples };
  requestAnimationFrame(sample);
}

function percentile(values, fraction) {
  const sorted = values.slice().sort((a, b) => a - b);
  return sorted[Math.ceil(fraction * sorted.length) - 1];
}

async function measure(launch, origin, name, width, height, out) {
  const browser = await chromium.launch(launch);
  const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 1 });
  const errors = [];
  const logs = [];
  let reportDeviceFailure;
  const deviceFailure = new Promise((done) => { reportDeviceFailure = done; });
  let failure;
  function watchDevice(message) {
    const allocation = message.match(/createBuffer failed[^\n]*mappedAtCreation[^\n]*/);
    const instance = message.match(/A valid external Instance reference no longer exists\./);
    if (allocation) failure = { status: "allocation-failed", error: allocation[0] };
    else if (instance) failure = { status: "device-instance-lost", error: instance[0] };
    if (failure) reportDeviceFailure();
  }
  page.on("pageerror", (error) => {
    errors.push(error.message);
    watchDevice(error.message);
  });
  page.on("console", (message) => {
    logs.push(message.text());
    if (message.type() === "error") errors.push(message.text());
    watchDevice(message.text());
  });
  try {
    await page.addInitScript(installProbe);
    await page.goto(`${origin}/${name}/`);
    await page.bringToFront();
    await Promise.race([
      page.waitForFunction((count) => window.crowdProbe?.samples.length >= count
        || document.querySelector("#sindri-error[data-visible=true]"), sampleSize, { timeout: 90000 }),
      deviceFailure,
    ]);
    if (failure) return { name, viewport: [width, height], browser: browser.version(), ...failure };
    const samples = await page.evaluate((count) => window.crowdProbe.samples.slice(0, count), sampleSize);
    assert.equal(samples.length, sampleSize, errors.join("\n") || `${name}: no rendered frame samples`);
    assert.deepEqual(errors, [], `${name}: browser console errors`);
    const result = {
      name, viewport: [width, height], browser: browser.version(), status: "rendered", samples,
      p50_interval_ms: percentile(samples.map((f) => f.interval_ms), 0.5),
      p95_interval_ms: percentile(samples.map((f) => f.interval_ms), 0.95),
      p50_draw_calls: percentile(samples.map((f) => f.draw_calls), 0.5),
      p50_direct_instances: percentile(samples.map((f) => f.direct_instances), 0.5),
    };
    if (process.env.BOROUGH_CROWD_SOFTWARE !== "1") {
      await page.screenshot({ path: join(out, `${name}-${width}x${height}.png`) });
    }
    return result;
  } catch (error) {
    console.error(`${name} ${width}x${height}: ${logs.slice(-12).join(" | ")}`);
    throw error;
  } finally {
    await browser.close();
  }
}

async function main() {
  const [directory, output] = process.argv.slice(2);
  assert(directory && output, "Usage: node tools/crowd_benchmark.cjs <export-dir> <report-dir>");
  const root = resolve(directory);
  const out = resolve(output);
  await mkdir(out, { recursive: true });
  const server = createServer(async (request, response) => {
    try {
      const path = decodeURIComponent(new URL(request.url, "http://localhost").pathname);
      if (path.endsWith("/favicon.ico")) { response.writeHead(204).end(); return; }
      const file = resolve(root, `.${path.endsWith("/") ? `${path}index.html` : path}`);
      if (!file.startsWith(root + sep)) { response.writeHead(404).end(); return; }
      const body = await readFile(file);
      response.writeHead(200, { "content-type": mime[extname(file)] || "application/octet-stream" }).end(body);
    } catch { response.writeHead(404).end(); }
  });
  await new Promise((done) => server.listen(0, "127.0.0.1", done));
  try {
    const software = process.env.BOROUGH_CROWD_SOFTWARE === "1";
    const args = ["--enable-unsafe-webgpu"];
    if (software) args.push("--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist");
    const launch = { executablePath: process.env.CHROMIUM_PATH || undefined, args };
    const origin = `http://127.0.0.1:${server.address().port}`;
    const cases = (await readdir(root))
      .filter((name) => /^(overview|street)-\d+$/.test(name))
      .sort((a, b) => a.localeCompare(b, "en", { numeric: true }));
    assert.equal(cases.length, 6, "Expected six exported benchmark scenes");
    const results = [];
    for (const name of cases) {
      for (const [width, height] of sizes) {
        console.log(`Starting ${name} ${width}x${height}`);
        const earlierAttempts = [];
        let r = await measure(launch, origin, name, width, height, out);
        while (r.status !== "rendered" && earlierAttempts.length < 2) {
          console.log(`${name} ${width}x${height}: ${r.status}, retrying in a fresh browser`);
          earlierAttempts.push({ status: r.status, error: r.error });
          r = await measure(launch, origin, name, width, height, out);
        }
        if (earlierAttempts.length) r.earlier_attempts = earlierAttempts;
        results.push(r);
        if (r.status === "rendered") {
          console.log(`${name} ${width}x${height}: ${r.p50_draw_calls} draws, ${r.p50_direct_instances} direct instances, ${r.p50_interval_ms.toFixed(1)} ms median, ${r.p95_interval_ms.toFixed(1)} ms p95`);
        } else {
          console.log(`${name} ${width}x${height}: ${r.status} (${r.error})`);
        }
      }
    }
    const controls = results.filter((r) => r.name === "overview-0" && r.status === "rendered");
    const comparableViewports = controls.filter((control) => results.some((r) =>
      r.name === "overview-2500" && r.status === "rendered" && r.viewport[0] === control.viewport[0]
    )).map((r) => r.viewport);
    await writeFile(join(out, "report.json"), JSON.stringify({
      browser: results[0].browser, software_requested: software, device_scale_factor: 1,
      comparable_overview_viewports: comparableViewports, results,
    }, null, 2) + "\n");
    if (!comparableViewports.length) {
      const message = "No complete overview pair. The report is diagnostic and cannot establish a crowd baseline.";
      if (software) console.warn(message);
      else throw new Error(message);
    }
    for (const [width, height] of sizes) {
      const scene = (name) => results.find((r) => r.name === name && r.viewport[0] === width && r.status === "rendered");
      const base = scene("overview-0");
      const full = scene("overview-2500");
      const streetBase = scene("street-0");
      const streetFull = scene("street-2500");
      if (!base || !full) continue;
      const crowdInstances = full.p50_direct_instances - base.p50_direct_instances;
      assert(crowdInstances > 0, `crowd did not add direct instances at ${width}x${height}`);
      assert(full.p50_draw_calls - base.p50_draw_calls < crowdInstances,
        `expected crowd instancing to reduce submissions at ${width}x${height}`);
      if (streetBase && streetFull) {
        const streetInstances = streetFull.p50_direct_instances - streetBase.p50_direct_instances;
        assert(streetInstances > 0 && streetInstances < crowdInstances,
          `expected the close camera to cull more crowd instances at ${width}x${height}`);
      }
    }
  } finally {
    server.close();
  }
}

main().catch((error) => { console.error(error); process.exitCode = 1; });
