import { api } from "./data.js";

const MAX_PENDING = 500;
const RETENTION_MS = 7 * 24 * 60 * 60 * 1000;
let opening;

function openJournal() {
  if (opening) return opening;
  opening = new Promise((resolve, reject) => {
    const request = indexedDB.open("netsaviour-voluntary-receipts-v1", 1);
    request.onupgradeneeded = () => {
      request.result.createObjectStore("pending", { keyPath: "attempt_id" });
      request.result.createObjectStore("keys");
    };
    request.onerror = () => reject(request.error);
    request.onsuccess = () => resolve(request.result);
  }).catch((error) => {
    opening = null;
    throw error;
  });
  return opening;
}

function transact(db, storeName, mode, task) {
  return new Promise((resolve, reject) => {
    const tx = db.transaction(storeName, mode);
    let value;
    let failure;
    tx.oncomplete = () => resolve(value);
    tx.onabort = () => reject(failure || tx.error || new Error("Browser journal transaction failed."));
    task(tx.objectStore(storeName), (result) => { value = result; }, (error) => {
      failure = error;
      tx.abort();
    });
  });
}

async function signingKey(db) {
  const find = () => transact(db, "keys", "readonly", (store, done) => {
    const request = store.get("hmac");
    request.onsuccess = () => done(request.result);
  });
  const saved = await find();
  if (saved) return saved;
  const candidate = await crypto.subtle.generateKey(
    { name: "HMAC", hash: "SHA-256" }, false, ["sign", "verify"],
  );
  // Another tab can create the key during generation. Choose the first key under a write lock.
  return transact(db, "keys", "readwrite", (store, done) => {
    const request = store.get("hmac");
    request.onsuccess = () => {
      if (!request.result) store.add(candidate, "hmac");
      done(request.result || candidate);
    };
  });
}

function signedBytes(record) {
  return new TextEncoder().encode(JSON.stringify([record.attempt_id, record.service_id, record.client_at]));
}

async function inspect(db, newRecord = null) {
  const boundary = Date.now() - RETENTION_MS;
  return transact(db, "pending", "readwrite", (store, done, fail) => {
    const read = store.getAll();
    read.onsuccess = () => {
      const current = [];
      for (const record of read.result) {
        if (Date.parse(record.client_at) < boundary) store.delete(record.attempt_id);
        else current.push(record);
      }
      if (newRecord) {
        if (current.length >= MAX_PENDING) {
          fail(new Error("The browser journal is full. Sync pending evidence first."));
          return;
        }
        store.add(newRecord);
      }
      done(current);
    };
  });
}

export async function pendingCount() {
  return (await inspect(await openJournal())).length;
}

export async function recordAttempt(serviceId, deliver = true) {
  const db = await openJournal();
  const key = await signingKey(db);
  const record = { attempt_id: crypto.randomUUID(), service_id: serviceId, client_at: new Date().toISOString() };
  const mac = await crypto.subtle.sign("HMAC", key, signedBytes(record));
  await inspect(db, { ...record, mac });
  if (!deliver) return { ...record, delivered: false, reason: "Client-only lab mode." };
  try {
    await api("ghost/probe", "POST", { attempt_id: record.attempt_id, service_id: serviceId });
    return { ...record, delivered: true };
  } catch (error) {
    // A lost response can follow successful delivery. Reconciliation determines server visibility.
    return { ...record, delivered: false, reason: error.message || "Server response unavailable." };
  }
}

export async function syncJournal() {
  const db = await openJournal();
  const all = await inspect(db);
  const key = await signingKey(db);
  let synced = 0;
  for (let offset = 0; offset < all.length; offset += 100) {
    const batch = all.slice(offset, offset + 100);
    const records = [];
    for (const { mac, ...record } of batch) {
      if (!await crypto.subtle.verify("HMAC", key, mac, signedBytes(record))) {
        throw new Error("Stored receipt failed its local integrity check. This batch was withheld.");
      }
      records.push(record);
    }
    const result = await api("ghost/sync", "POST", { records });
    const sent = new Set(records.map((r) => r.attempt_id));
    const acknowledged = result.accepted.filter((id) => sent.has(id));
    await transact(db, "pending", "readwrite", (store) => {
      for (const id of acknowledged) store.delete(id);
    });
    synced += acknowledged.length;
  }
  return { synced, pending: await pendingCount() };
}
