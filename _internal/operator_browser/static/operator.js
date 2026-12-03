"use strict";

const byId = (id) => document.getElementById(id);
const list = byId("scenario-list");
const listMessage = byId("list-message");
const detail = byId("scenario-detail");
const detailMessage = byId("detail-message");
const evidencePanel = byId("evidence");
const refresh = byId("refresh-provider");
const dateFormat = new Intl.DateTimeFormat(undefined, {dateStyle: "medium", timeStyle: "short"});
const checkedFormat = new Intl.DateTimeFormat(undefined, {dateStyle: "medium", timeStyle: "medium"});

const analysisLabels = {QUEUED: "Queued", RUNNING: "Running", READY: "Ready", FAILED: "Failed"};
const outcomes = {
  CAPTURED: {
    state: "Captured", charge: "1 plan unit charged", tone: "confirmed",
    note: "The provider returned a committed capture for this scenario.",
  },
  VOIDED: {
    state: "Voided", charge: "No unit charged", tone: "confirmed",
    note: "The provider released the reserved unit.",
  },
  EXPIRED: {
    state: "Expired", charge: "No unit charged", tone: "confirmed",
    note: "The hold expired without a capture.",
  },
  HELD: {
    state: "Held", charge: "Awaiting payment outcome", tone: "pending",
    note: "One unit is reserved while the hold is open.",
  },
  MISSING: {
    state: "Missing", charge: "Charge unknown", tone: "attention",
    note: "The current provider instance has no hold record.",
  },
  UNAVAILABLE: {
    state: "Unavailable", charge: "Provider unavailable", tone: "attention",
    note: "Try refreshing the provider lookup.",
  },
};
const dispositions = {
  CONFIRMED_CAPTURED: "Previously confirmed captured",
  CONFIRMED_UNCHARGED: "Previously confirmed uncharged",
  UNKNOWN: "Prior finding was inconclusive",
};

let selected = null;
let requestNumber = 0;

async function readJson(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error("Operator read failed");
  return response.json();
}

function textElement(tag, text, className) {
  const element = document.createElement(tag);
  element.textContent = text;
  if (className) element.className = className;
  return element;
}

function scenarioRow(row) {
  const button = document.createElement("button");
  button.type = "button";
  button.dataset.scenarioId = row.scenarioId;
  button.setAttribute("aria-controls", "scenario-detail");
  button.setAttribute("aria-pressed", "false");

  const description = document.createElement("span");
  description.append(
    textElement("strong", "Scenario #" + row.scenarioId),
    textElement("small", "Proposal #" + row.proposalId + " · " +
      dateFormat.format(new Date(row.createdAt)), "muted"),
  );
  const status = textElement("span", analysisLabels[row.analysisStatus], "analysis-status");
  if (row.needsReview) {
    status.dataset.tone = "attention";
    status.append(textElement("small", "Needs review"));
  } else if (row.analysisStatus === "READY") {
    status.dataset.tone = "confirmed";
  }
  button.append(description, status);
  button.addEventListener("click", () => inspect(row.scenarioId));

  const item = document.createElement("li");
  item.append(button);
  return item;
}

function renderEvidence(result) {
  const {provider, savedFinding, checkedAt} = result;
  const {state, charge, tone, note} = outcomes[provider.status];
  byId("provider-charge").textContent = charge;
  byId("provider-status").textContent = state;
  byId("provider-status").dataset.tone = tone;
  byId("provider-note").textContent = note;
  byId("snapshot-key").textContent = provider.snapshotKey ?? "—";
  byId("capture-key").textContent = provider.captureKey ?? "—";
  byId("provider-instance").textContent = provider.providerInstance ?? "—";
  byId("checked-at").textContent = checkedFormat.format(new Date(checkedAt));

  byId("finding-disposition").textContent = savedFinding
    ? dispositions[savedFinding.disposition]
    : "No saved finding";
  byId("finding-details").textContent = savedFinding
    ? dateFormat.format(new Date(savedFinding.recordedAt)) +
      " · " + savedFinding.operator + " · Provider " + savedFinding.providerInstance
    : "";
  byId("finding-follow-up").textContent = savedFinding?.followUp ?? "";
}

async function inspect(id) {
  const request = ++requestNumber;
  selected = id;
  for (const button of list.querySelectorAll("button")) {
    button.setAttribute("aria-pressed", String(button.dataset.scenarioId === id));
  }
  byId("detail-heading").textContent = "Scenario #" + id;
  detail.hidden = false;
  refresh.setAttribute("aria-disabled", "true");
  evidencePanel.hidden = true;
  detailMessage.textContent = "Checking provider…";
  detailMessage.hidden = false;
  try {
    const result = await readJson("/api/scenarios/" + encodeURIComponent(id));
    if (request !== requestNumber) return;
    renderEvidence(result);
    detailMessage.hidden = true;
    evidencePanel.hidden = false;
  } catch {
    if (request !== requestNumber) return;
    detailMessage.textContent = "Scenario details are unavailable. Try refreshing.";
  } finally {
    if (request === requestNumber) refresh.setAttribute("aria-disabled", "false");
  }
}

async function loadScenarios() {
  try {
    const {scenarios} = await readJson("/api/scenarios");
    if (!scenarios.length) {
      listMessage.textContent = "No metered scenarios yet.";
      return;
    }
    list.replaceChildren(...scenarios.map(scenarioRow));
    listMessage.hidden = true;
    await inspect(scenarios[0].scenarioId);
  } catch {
    listMessage.textContent = "Scenarios are unavailable. Try reloading the page.";
  }
}

refresh.addEventListener("click", () => {
  if (selected && refresh.getAttribute("aria-disabled") !== "true") inspect(selected);
});
loadScenarios();
