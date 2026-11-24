const { chromium } = require(process.env.NSX_PLAYWRIGHT || "playwright");
const { spawn } = require("node:child_process");
const { randomBytes } = require("node:crypto");
const { join, resolve } = require("node:path");
const fs = require("node:fs");
const net = require("node:net");
const os = require("node:os");
const assert = require("node:assert/strict");

async function freePort() {
  const server = net.createServer();
  await new Promise((ok) => server.listen(0, "127.0.0.1", ok));
  const port = server.address().port;
  await new Promise((ok) => server.close(ok));
  return port;
}

async function main() {
  const port = await freePort();
  const base = "http://127.0.0.1:" + port;
  const project = resolve(__dirname, "../..");
  const scratch = fs.mkdtempSync(join(os.tmpdir(), "netsaviour-browser-"));
  const output = join(scratch, "screenshots");
  fs.mkdirSync(output, { recursive: true });
  const server = spawn(
    join(project, ".venv/Scripts/python.exe"),
    [
      "-m",
      "uvicorn",
      "backend.main:app",
      "--host",
      "127.0.0.1",
      "--port",
      String(port),
    ],
    {
      cwd: project,
      windowsHide: true,
      env: {
        ...process.env,
        NETSAVIOUR_DB_PATH: join(scratch, "isolated.sqlite3"),
        PYTHONDONTWRITEBYTECODE: "1",
      },
      stdio: ["ignore", "ignore", "pipe"],
    },
  );
  let log = "";
  server.stderr.on("data", (chunk) => {
    log += chunk;
  });
  let browser, page;
  const errors = [];
  const browserWarnings = new Set();
  const externalRequests = new Set();
  try {
    for (let n = 0; n < 90; n++) {
      if (server.exitCode != null) throw new Error(log);
      try {
        if ((await fetch(base + "/api/status")).ok) break;
      } catch {}
      await new Promise((done) => setTimeout(done, 300));
    }
    browser = await chromium.launch({
      channel: "msedge",
      headless: true,
      args: ["--disable-background-networking", "--disable-component-update"],
    });
    page = await browser.newPage({ viewport: { width: 1440, height: 980 } });
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("console", (message) => {
      if (message.type() === "warning") browserWarnings.add(message.text());
    });
    page.on("request", (request) => {
      const url = new URL(request.url());
      if (/^https?:$/.test(url.protocol) && url.origin !== base) externalRequests.add(url.origin);
    });
    const btn = (name) => page.getByRole("button", { name, exact: true });
    const heading = (name) => page.getByRole("heading", { name, exact: true });
    async function nav(hash) {
      if (page.viewportSize().width <= 880)
        await page.getByLabel("Open navigation").click();
      await page.locator('nav a[href="#' + hash + '"]').click();
      await page.waitForURL("**/#" + hash);
    }
    async function request(path, action, method = "POST") {
      const [res] = await Promise.all([
        page.waitForResponse(
          (r) => r.url().endsWith(path) && r.request().method() === method,
        ),
        action(),
      ]);
      assert.ok(
        res.ok(),
        String(res.status()) + " " + (await res.text()).slice(0, 200),
      );
      return res.json();
    }
    async function screenshot(file) {
      await page.evaluate(() => document.fonts.ready);
      await page.screenshot({
        path: join(output, "advanced-" + file + ".png"),
      });
    }
    await page.goto(base);
    await page.getByRole("button", {name:"Create administrator"}).waitFor();
    await screenshot("sentravyon-entry");
    await page.getByPlaceholder("Username").fill("ui-reviewer");
    await page
      .getByPlaceholder("Password", { exact: true })
      .fill(randomBytes(20).toString("hex"));
    await btn("Create administrator").click();
    await heading("Network overview").waitFor();
    await heading("Incident worklist").waitFor();
    await page.getByText("No active incidents in the loaded history.").waitFor();
    await nav("predictions");
    const run = await request("/api/lab/runs", () =>
      btn("Start lab run").click(),
    );
    await page.getByLabel("Windows to collect").selectOption("6");
    const windows = await request("/api/lab/runs/" + run.id + "/advance", () =>
      btn("Collect telemetry").click(),
    );
    assert.equal(windows.observations.length, 6);
    assert.ok(
      windows.observations.some((x) => x.fault_forecast.status === "unknown"),
    );
    const scored = windows.observations.findLast(
      (x) => x.fault_forecast.status === "scored",
    );
    assert.ok(scored);
    await page.getByLabel("Forecast window").selectOption(String(scored.id));
    await page
      .getByText("High-risk warning threshold", { exact: true })
      .waitFor();
    assert.ok((await page.locator(".contribution-list li").count()) > 0);
    await screenshot("forecast");
    await page.getByLabel("Windows to collect").selectOption("24");
    const middle = await request("/api/lab/runs/" + run.id + "/advance", () =>
      btn("Collect telemetry").click(),
    );
    await page.getByText("Step 30 of 48", { exact: true }).waitFor();
    const end = await request("/api/lab/runs/" + run.id + "/advance", () =>
      btn("Collect telemetry").click(),
    );
    await page.getByText("Step 48 of 48", { exact: true }).waitFor();
    await btn("Timeline complete").waitFor();
    const full = [
      ...windows.observations,
      ...middle.observations,
      ...end.observations,
    ];
    assert.equal(full.length, 48);
    const warning = full.find(
      (row) =>
        row.fault_forecast.status === "scored" &&
        row.fault_forecast.risk_level === "high",
    );
    const down = full.find(
      (row) => row.fault_forecast.status === "already_down",
    );
    assert.ok(down);
    await page.getByLabel("Forecast window").selectOption(String(down.id));
    await heading("already down").waitFor();
    assert.ok(warning);
    await page.getByLabel("Forecast window").selectOption(String(warning.id));
    await page
      .getByText("High-risk warning threshold", { exact: true })
      .waitFor();
    const warningScore =
      (warning.fault_forecast.probability * 100).toFixed(1) + "%";
    const explanation = page
      .locator("section.panel")
      .filter({ has: heading("Fault model explanation") });
    await heading(warningScore).waitFor();
    await request(
      "/api/dashboard",
      () => btn("Refresh dashboard").click(),
      "GET",
    );
    assert.equal(
      await page.getByLabel("Forecast window").inputValue(),
      String(warning.id),
    );
    assert.equal(
      await explanation.locator(".contribution-list li").count(),
      warning.fault_forecast.contributions.length,
    );
    assert.equal(
      await explanation.locator(".contribution-axis i.up").count(),
      warning.fault_forecast.contributions.filter((x) => x.contribution >= 0)
        .length,
    );
    assert.equal(
      await explanation.locator(".contribution-axis i.down").count(),
      warning.fault_forecast.contributions.filter((x) => x.contribution < 0)
        .length,
    );
    await heading("Failure risk over virtual time").scrollIntoViewIfNeeded();
    await screenshot("risk-trend");
    const evidencePair = explanation.locator("..");
    await heading(warningScore).waitFor();
    await page.evaluate(() => document.fonts.ready);
    await evidencePair.screenshot({
      path: join(output, "advanced-risk-evidence.png"),
    });
    assert.equal(
      await page.getByLabel("Forecast window").inputValue(),
      String(warning.id),
    );
    await btn("Flow classification").click();
    await heading("Security model explanation").waitFor();
    await nav("overview");
    await page.getByLabel("Simulation scenario").selectOption("link_failure");
    const fault = await request("/api/simulate", () =>
      btn("Run scenario").click(),
    );
    await page
      .getByRole("status")
      .filter({ hasText: "observation saved" })
      .waitFor();
    await screenshot("sentravyon-dashboard");
    const queued = page.locator(".worklist a").first();
    const caseLink = await queued.getAttribute("href");
    const caseNumber = new URLSearchParams(caseLink.split("?")[1]).get("case");
    await queued.click();
    await heading("Review incident #" + caseNumber).waitFor();
    await page.getByLabel("Resolution status").selectOption("investigating");
    await page.getByLabel("Administrator action").fill("Reviewed the latest campus evidence.");
    await request("/api/incidents/" + caseNumber + "/review", () => btn("Save review").click());
    await nav("overview");
    await btn("Investigating").click();
    await page.getByRole("link", { name: "Review incident #" + caseNumber, exact: true }).waitFor();
    await page.getByRole("link", { name: "Review incident #" + caseNumber, exact: true }).click();
    await page.getByRole("link", { name: "Inspect latest evidence" }).click();
    await heading("Root-cause ranking").waitFor();
    await nav("overview");
    await page.setViewportSize({ width: 390, height: 844 });
    assert.ok(await page.getByLabel("Refresh dashboard").isVisible());
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.setViewportSize({ width: 1440, height: 980 });
    await nav("diagnosis");
    await heading("Root-cause ranking").waitFor();
    assert.equal(fault.diagnosis.causes.length > 0, true);
    await screenshot("diagnosis");
    await nav("twin");
    const trial = await request("/api/recovery/evaluate", () =>
      btn("Evaluate strategies").click(),
    );
    assert.ok(trial.candidates.length > 1);
    const prefix = "/api/recovery/" + trial.id;
    const approve = btn("Approve selected strategy");
    await approve.click();
    await page.getByRole("dialog", {name:"Confirm recovery approval"}).waitFor();
    await page.keyboard.press("Escape");
    assert.equal(await approve.evaluate(el => el === document.activeElement), true);
    const historyAfterCancel = await page.request.get(base + "/api/recovery/history");
    assert.ok(historyAfterCancel.ok());
    assert.equal((await historyAfterCancel.json()).runs.find(r => r.id === trial.id).status, "evaluated");
    await approve.click();
    const approval = await request(prefix + "/approve", () => btn("Confirm approval").click());
    assert.equal(approval.status, "approved");
    const executed = await request(prefix + "/execute", () =>
      btn("Execute in twin").click(),
    );
    assert.equal(executed.status, "executed");
    assert.ok(executed.after.reachable_pairs > executed.before.reachable_pairs);
    await btn("Roll back trial").waitFor();
    await screenshot("recovery");
    const reverted = await request(prefix + "/rollback", () =>
      btn("Roll back trial").click(),
    );
    assert.equal(reverted.status, "rolled_back");
    assert.equal(
      reverted.before.reachable_pairs,
      reverted.rollback_metrics.reachable_pairs,
    );
    await page.getByText("After rollback", { exact: true }).first().waitFor();
    await nav("incidents");
    await page.getByRole("link", { name: "Review incident #" + reverted.incident_id, exact: true }).click();
    await heading("Recovery outcomes").waitFor();
    await page.getByRole("cell", {name:"rolled back",exact:true}).first().waitFor();
    await nav("services");
    const criticality = page.getByLabel("Service criticality").first();
    const [updated] = await Promise.all([
      page.waitForResponse(
        (r) =>
          r.url().includes("/api/services/") &&
          r.request().method() === "PATCH",
      ),
      criticality.selectOption("medium"),
    ]);
    assert.equal((await updated.json()).criticality, "medium");
    await nav("reports");
    await heading("Fault forecast validation").waitFor();
    await page.getByLabel("Comparison metric").selectOption("precision");
    const research = await (await page.request.get(base + "/api/reports")).json();
    const bar = page.getByRole("progressbar", {name:"Model C precision"});
    assert.equal(await bar.evaluate(el => el.value), research.models.find(m => m.name === "C").precision);
    const exported = page.waitForEvent("download");
    await btn("Export evaluation").click();
    assert.equal((await exported).suggestedFilename(), "netsaviour-held-out-evaluation.json");
    await heading("Recovery and diagnosis study").waitFor();
    await screenshot("reports");
    await page.setViewportSize({ width: 390, height: 844 });
    for (const [hash, title] of [
      ["predictions", "Predictive fault lab"],
      ["diagnosis", "Root-cause ranking"],
      ["twin", "Recovery control center"],
      ["reports", "Fault forecast validation"],
      ["incidents", "Incident timeline"],
    ]) {
      await nav(hash);
      await heading(title).waitFor();
      const sizes = await page.evaluate(() => [
        document.documentElement.scrollWidth,
        innerWidth,
      ]);
      assert.ok(sizes[0] <= sizes[1], hash + " mobile overflow: " + sizes);
      if (hash === "predictions") await screenshot("mobile-forecast");
    }
    await page.setViewportSize({ width: 1440, height: 980 });
    for (let seed = 0; seed < 5; seed++) {
      const newer = await page.request.post(base + "/api/lab/runs", {
        data: { profile: "healthy", seed, horizon_seconds: 30 },
      });
      assert.ok(newer.ok());
      const id = (await newer.json()).id;
      for (const step of [0, 24]) {
        const response = await page.request.post(
          base + "/api/lab/runs/" + id + "/advance",
          { data: { steps: 24, expected_step: step } },
        );
        assert.ok(response.ok(), "Archival test timeline " + id);
      }
    }
    await page.reload();
    await nav("predictions");
    const allWindows = page.waitForResponse((r) =>
      r.url().endsWith("/api/lab/runs/" + run.id + "/observations"),
    );
    await page.getByLabel("Lab run").selectOption(String(run.id));
    assert.ok((await allWindows).ok());
    await page.getByLabel("Forecast window").selectOption(String(warning.id));
    assert.equal(
      await page.getByLabel("Forecast window").locator("option").count(),
      48,
    );
    await page.goto(base + "/#diagnosis?observation=" + down.id);
    await heading("Root-cause ranking").waitFor();
    await heading("Observation #" + down.id).waitFor();
    assert.equal(
      await page.getByRole("combobox", { name: /^Observation/ }).inputValue(),
      String(down.id),
    );
    await page.goto(base + "/#twin?observation=" + fault.id);
    await heading("Recovery control center").waitFor();
    await page.waitForFunction(
      (wanted) =>
        Array.from(document.querySelectorAll("select")).some(
          (s) => s.value === String(wanted),
        ),
      fault.id,
    );
    assert.equal(
      await page.getByLabel("Starting observation").inputValue(),
      String(fault.id),
    );
    const assurance = await require("./assurance.cjs")({page, nav, btn, heading, request, screenshot});
    await page.emulateMedia({reducedMotion:"reduce"});
    const routes = await page.locator('nav a').evaluateAll(links => links.map(link => link.hash.slice(1)));
    assert.equal(routes.length,16);
    for (const [width,height] of [[390,844],[768,1024],[1366,768],[1920,1080]]) {
      await page.setViewportSize({width,height});
      for (const route of routes) {
        await nav(route);
        await page.locator('nav a[aria-current="page"][href="#' + route + '"]').waitFor({state:"attached"});
        await page.waitForFunction(() => !!document.querySelector("main h1")?.textContent);
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), route + " overflow at " + width);
      }
    }
    assert.deepEqual(errors, []);
    assert.deepEqual([...externalRequests], []);
    console.log(
      JSON.stringify({
        result: "passed",
        assurance,
        screenshots: output,
        virtualWindows: full.length,
        forecastStatuses: [
          ...new Set(full.map((x) => x.fault_forecast.status)),
        ],
        warningProbability: warning.fault_forecast.probability,
        warningThreshold: warning.fault_forecast.warning_threshold,
        before: executed.before.reachable_pairs,
        after: executed.after.reachable_pairs,
        rollback: reverted.rollback_metrics.reachable_pairs,
        auditStages: reverted.audit.map((x) => x.stage),
        archivedEvidenceVerifiedAfter: 240,
        mobileWidth: 390,
        uncaughtErrors: errors,
        browserWarnings: [...browserWarnings],
        offlineOrigins: [...externalRequests],
        responsiveRoutes: routes.length,
        verifiedWidths: [390,768,1366,1920],
      }),
    );
  } catch (e) {
    if (page) {
      await page
        .screenshot({ path: join(output, "advanced-failure.png") })
        .catch(() => {});
      console.error(
        "Browser state:",
        page.url(),
        (
          await page
            .locator("main")
            .innerText()
            .catch(() => "")
        ).slice(-1700),
        errors,
      );
    }
    throw e;
  } finally {
    if (browser) await browser.close();
    server.kill();
  }
}
main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
