const assert = require("node:assert/strict");

module.exports = async function verifyAssurance({
  page,
  nav,
  btn,
  heading,
  request,
  screenshot,
}) {
  const criticality = await page.request.patch(
    new URL("/api/services/exam", page.url()).href,
    { data: { criticality: "critical" } },
  );
  assert.ok(
    criticality.ok(),
    "Restore a critical service before the survivability experiment",
  );
  await nav("overview");
  await page.getByLabel("Simulation scenario").selectOption("link_failure");
  const observation = await request("/api/simulate", () =>
    btn("Run scenario").click(),
  );
  await nav("assurance");
  await page
    .getByLabel("Research observation")
    .selectOption(String(observation.id));
  const decision = await request("/api/assurance/evaluate", () =>
    btn("Evaluate decision").click(),
  );
  await heading("ContraMind decision lab").waitFor();
  assert.ok(decision.assurance.contramind.hypotheses.length);
  await btn("APRE").click();
  await heading("APRE experiment center").waitFor();
  assert.ok(decision.assurance.apre.steps.length);
  await btn("RISE").click();
  await heading("RISE resilience center").waitFor();
  assert.ok(decision.assurance.rise.rows.some((row) => row.admissible));
  await screenshot("sentravyon-rise");
  await btn("Certificate and receipts").click();
  await heading("SAME-NET certificate").waitFor();
  const recovery = "/api/recovery/" + decision.id + "/";
  await btn("Approve selected action").click();
  await request(recovery + "approve", () => btn("Confirm approval").click());
  const executed = await request(recovery + "execute", () =>
    btn("Execute approved action").click(),
  );
  assert.equal(executed.verified, true);
  const rolled = await request(recovery + "rollback", () =>
    btn("Roll back action").click(),
  );
  assert.equal(rolled.status, "rolled_back");

  await nav("receipts");
  await btn("Record test attempt").click();
  await page
    .getByText("Client attempt saved and local endpoint acknowledged receipt.")
    .waitFor();
  await btn("Synchronize receipts").click();
  await page
    .getByRole("cell", { name: "matched", exact: true })
    .first()
    .waitFor();
  await page.getByLabel("Connection condition").selectOption("disconnected");
  await btn("Record test attempt").click();
  await page.getByText(/Client attempt saved in this browser/).waitFor();
  await btn("Synchronize receipts").click();
  await page
    .getByRole("cell", { name: "client only", exact: true })
    .first()
    .waitFor();
  await page.getByLabel("Receipt category").selectOption("client_only");
  assert.equal(await page.getByRole("cell", {name:"matched", exact:true}).count(), 0);
  await page.getByLabel("Receipt category").selectOption("");
  await screenshot("sentravyon-receipts");
  await btn("Record test attempt").click();
  await page.getByText(/Client attempt saved in this browser/).waitFor();
  const originalService = await page.evaluate(
    () =>
      new Promise((resolve, reject) => {
        const open = indexedDB.open("netsaviour-voluntary-receipts-v1", 1);
        open.onerror = () => reject(open.error);
        open.onsuccess = () => {
          const db = open.result;
          const transaction = db.transaction("pending", "readwrite");
          const store = transaction.objectStore("pending");
          const rows = store.getAll();
          let original;
          rows.onsuccess = () => {
            original = {
              attempt_id: rows.result[0].attempt_id,
              service_id: rows.result[0].service_id,
            };
            store.put({ ...rows.result[0], service_id: "tampered" });
          };
          transaction.oncomplete = () => {
            db.close();
            resolve(original);
          };
          transaction.onerror = () => reject(transaction.error);
        };
      }),
  );
  let attemptedSync = 0;
  const watchSync = (r) => {
    if (r.url().endsWith("/api/ghost/sync")) attemptedSync++;
  };
  page.on("request", watchSync);
  await btn("Synchronize receipts").click();
  await page
    .getByRole("alert")
    .filter({ hasText: "local integrity check" })
    .waitFor();
  page.off("request", watchSync);
  assert.equal(
    attemptedSync,
    0,
    "A corrupt journal record must be withheld before synchronization",
  );
  await page.evaluate(
    (original) =>
      new Promise((resolve, reject) => {
        const open = indexedDB.open("netsaviour-voluntary-receipts-v1", 1);
        open.onerror = () => reject(open.error);
        open.onsuccess = () => {
          const db = open.result;
          const transaction = db.transaction("pending", "readwrite");
          const store = transaction.objectStore("pending");
          const record = store.get(original.attempt_id);
          record.onsuccess = () =>
            store.put({ ...record.result, service_id: original.service_id });
          transaction.oncomplete = () => {
            db.close();
            resolve();
          };
          transaction.onerror = () => reject(transaction.error);
        };
      }),
    originalService,
  );
  await btn("Synchronize receipts").click();
  await page
    .getByText("Journal entries synchronized · 1. Remaining · 0.", {
      exact: true,
    })
    .waitFor();
  await nav("mirrors");
  await page
    .getByLabel("Research observation")
    .selectOption(String(observation.id));
  const certificate = await request("/api/same-net/audit", () =>
    btn("Run semantic audit").click(),
  );
  assert.equal(certificate.outcome, "consistent");
  await heading("Decision certificate").waitFor();
  const replayed = await request("/api/same-net/certificates/" + certificate.certificate_id + "/replay", () =>
    btn("Replay certificate").click());
  assert.equal(replayed.identical, true);
  await page.getByText("Replay matches the saved certificate", {exact:true}).waitFor();
  await screenshot("sentravyon-mirror");
  const download = page.waitForEvent("download");
  await btn("Export certificate").click();
  assert.match((await download).suggestedFilename(), /\.json$/);

  await nav("reliability");
  await page
    .getByText("Submit an authorized flow summary", { exact: true })
    .click();
  await page.getByLabel("Flows per second").fill("60");
  await page.getByLabel("Failed flow ratio").fill("0.04");
  await page.getByLabel("Distinct destinations").fill("12");
  await page.getByLabel("Mean bytes per flow").fill("985");
  await request("/api/assurance/flows", () => btn("Save flow summary").click());
  await btn("Label ordinary").first().click();
  await page
    .getByText("Independent label recorded.", { exact: true })
    .waitFor();
  await heading("TrustMesh device evidence").waitFor();
  await nav("reports");
  await heading("SENTRAVYON research experiments").waitFor();
  await btn("Export research results").waitFor();
  await page.getByLabel("Study mode").selectOption("full");
  const study = await request("/api/assurance/study-jobs", () => btn("Run research studies").click());
  assert.equal(Boolean(study.reduced), false);
  await nav("overview");
  await nav("reports");
  await page.getByRole("status").filter({hasText: "Research run #" + study.id + " · Full"}).waitFor();
  assert.equal(await page.getByLabel("Study mode").inputValue(), "full");
  if (await btn("Cancel research run").count()) {
    await request("/api/assurance/study-jobs/" + study.id + "/cancel", () => btn("Cancel research run").click());
  }
  await page.setViewportSize({ width: 390, height: 844 });
  for (const [hash, title] of [
    ["assurance", "Evaluate an observation"],
    ["receipts", "Local request recorder"],
    ["mirrors", "Semantic mirror experiment"],
    ["reliability", "Collector health"],
  ]) {
    await nav(hash);
    await heading(title).waitFor();
    assert.ok(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
      hash + " mobile overflow",
    );
    await screenshot("sentravyon-mobile-" + hash);
  }
  await page.setViewportSize({ width: 1440, height: 980 });
  return {
    trial: decision.id,
    diagnosis: decision.assurance.contramind.state,
    experiments: decision.assurance.apre.steps.length,
    verified: executed.verified,
    rollback: rolled.status,
    certificate: certificate.outcome,
    receiptCategories: ["matched", "client_only"],
    flowLabel: "ordinary",
    corruptedJournalWithheld: true,
    mobile: 390,
  };
};
