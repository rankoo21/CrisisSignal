import { createClient } from "https://esm.sh/genlayer-js@latest";
import * as chains from "https://esm.sh/genlayer-js@latest/chains";
import { TransactionStatus } from "https://esm.sh/genlayer-js@latest/types";
import { CONFIG } from "./config.js";
const $ = (s) => document.querySelector(s);
let account = null,
  read,
  write,
  lastId = "";
const parse = (x) => {
  const o = {};
  String(x || "")
    .split(/\r?\n/)
    .forEach((l) => {
      const i = l.indexOf(":");
      if (i > 0) o[l.slice(0, i).trim()] = l.slice(i + 1).trim();
    });
  return o;
};
function clients() {
  read = createClient({ chain: chains[CONFIG.network] });
  write = account
    ? createClient({
        chain: chains[CONFIG.network],
        account,
        provider: window.ethereum,
      })
    : null;
}
function stat(x) {
  $("#status").textContent = x;
}
async function connect() {
  if (!window.ethereum) return stat("MetaMask required");
  const a = await ethereum.request({ method: "eth_requestAccounts" });
  account = a[0];
  clients();
  try {
    await write.connect(CONFIG.network);
  } catch {}
  $("#wallet").textContent = account.slice(0, 6) + "…" + account.slice(-4);
}
async function call(f, args = []) {
  return read.readContract({ address: CONFIG.contract, functionName: f, args });
}
async function refresh() {
  if (!CONFIG.contract) return stat("Contract deployment pending");
  const [rb, id, t, c, r] = await Promise.all([
    call("get_runbook"),
    call("get_last_incident_id"),
    call("get_total_incidents"),
    call("get_critical_incidents"),
    call("get_resolved_incidents"),
  ]);
  lastId = String(id || "");
  const run = parse(rb);
  $("#runbook").textContent =
    `${run.NAME || "RUNBOOK"} / ${run.VERSION || "—"}`;
  $("#total").textContent = Number(t);
  $("#critical").textContent = Number(c);
  $("#resolved").textContent = Number(r);
  if (lastId) {
    const meta = parse(await call("get_incident", [lastId]));
    const round = parse(await call("get_round", [lastId, Number(meta.ROUNDS)]));
    $("#ticket-id").textContent = lastId + " · ROUND " + meta.ROUNDS;
    $("#severity").textContent = round.SEVERITY;
    $("#confidence").textContent =
      (round.CONFIDENCE || 0) + " / 100 CONFIDENCE";
    $("#domain").textContent = round.DOMAIN || "—";
    $("#action").textContent = round.ACTION || "—";
    $("#consequence").textContent = meta.REQUIRED_CONSEQUENCE || "—";
    $("#reason").textContent = round.REASON || "—";
    $("#radar-state").innerHTML = round.SEVERITY + "<br>" + meta.STATUS;
    $("#case-meta").textContent =
      `${meta.TITLE} · ${meta.STATUS} · ${meta.ROUNDS} assessment round(s)`;
  }
}
async function send(method, args, msg) {
  if (!write) return stat("Connect wallet first");
  stat("APPROVE / wallet signature required");
  const h = await write.writeContract({
    address: CONFIG.contract,
    functionName: method,
    args,
    value: 0n,
  });
  stat("TRANSMITTED / " + h + "\n" + msg);
  await read.waitForTransactionReceipt({
    hash: h,
    status: TransactionStatus.ACCEPTED,
    retries: 120,
    interval: 2500,
  });
  await refresh();
  stat("ACCEPTED / on-chain lifecycle updated");
}
$("#wallet").onclick = connect;
$("#report-btn").onclick = () =>
  send(
    "report_incident",
    [
      $("#incident-id").value.trim(),
      $("#title").value.trim(),
      $("#report").value.trim(),
    ],
    "validators assessing impact",
  ).catch((e) => stat(e.message));
$("#evidence-btn").onclick = () =>
  send(
    "add_evidence",
    [
      lastId,
      $("#source-ref").value.trim(),
      $("#evidence").value.trim(),
    ],
    "validators re-evaluating the authenticated full dossier",
  ).catch((e) => stat(e.message));
$("#ack-btn").onclick = () =>
  send(
    "acknowledge_response",
    [lastId, $("#response-proof").value.trim()],
    "authority recording execution of the required consequence",
  ).catch((e) => stat(e.message));
$("#resolve-btn").onclick = () =>
  send(
    "resolve_incident",
    [lastId, $("#resolution").value.trim()],
    "authority closing incident",
  ).catch((e) => stat(e.message));
$("#refresh").onclick = refresh;
$("#copy").onclick = () => navigator.clipboard.writeText(CONFIG.contract);
clients();
refresh();
