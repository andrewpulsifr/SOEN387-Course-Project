// ClearFolio workspace client (#24, #25). Same-origin, no build step.
//
// The page calls the documented HTTP operations and renders their responses.
// It holds no SQL, signing authority, financial calculation or permission
// rule: the service decides every 400/401/404/422. Demo tokens stay in this
// closure (page memory) and are never written to storage, the DOM or logs.
// sessionStorage (per tab) keeps the chosen group and profile, and per group
// the proposal IDs this tab created or opened plus the active one. Those IDs
// are lookup candidates only: every choice is read again from the service
// under the current identity, which may answer 401 or 404.
"use strict";

(() => {
  const DEFAULT_GROUP = "1";
  const DEFAULT_SUBJECT = "g1-member";
  const RELAUNCH = "python3 scripts/demo.py";
  const SIDES = ["BUY", "SELL"];
  const SECURITIES = ["A", "B", "C"];
  const tokens = new Map(); // subject -> bearer token (memory only)
  const profiles = new Map(); // subject -> {groupId, role}
  let expiresAt = null;
  let portfolioGeneration = 0; // bumped on every context change or portfolio refresh
  let inflight = null; // AbortController of the current portfolio read
  let contextGeneration = 0; // bumped when the group or profile changes
  let proposalGeneration = 0; // bumped when the current proposal selection changes
  let proposalInflight = null; // AbortController of the current proposal read
  let creating = false; // one draft POST at a time; never retried automatically

  const $ = (id) => document.getElementById(id);
  const session = {
    get(key) { try { return window.sessionStorage.getItem(key); } catch { return null; } },
    set(key, value) { try { window.sessionStorage.setItem(key, value); } catch { /* optional */ } },
    remove(key) { try { window.sessionStorage.removeItem(key); } catch { /* optional */ } },
  };

  function roleLabel(profile) {
    if (profile.role === "outsider") return "no membership";
    return `Group ${profile.groupId} ${profile.role}`;
  }

  function clockTime(seconds) {
    return new Date(seconds * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }

  function credentialsExpired() {
    return expiresAt !== null && Date.now() >= expiresAt * 1000;
  }

  function showCredentials() {
    const status = $("credentials-status");
    const section = $("credentials");
    section.classList.toggle("expired", credentialsExpired());
    if (expiresAt === null) return;
    status.textContent = credentialsExpired()
      ? `Demo credentials expired at ${clockTime(expiresAt)}. Rerun ${RELAUNCH} `
        + "(your demo data is kept) and reload this page to receive fresh ones."
      : `${profiles.size} demo profiles prepared for this launch. Their tokens expire at `
        + `${clockTime(expiresAt)}; after that, rerun ${RELAUNCH} and reload this page.`;
  }

  async function loadProfiles() {
    const status = $("credentials-status");
    let response;
    try {
      response = await fetch("/demo/bootstrap", { cache: "no-store" });
    } catch {
      status.textContent = "The demo profiles could not be loaded (network error). "
        + `Check that ${RELAUNCH} is running, then reload.`;
      return;
    }
    if (response.status === 404) {
      status.textContent = "Demo mode is off for this service, so only Unauthenticated is "
        + `available. Start the demo with ${RELAUNCH}.`;
      return;
    }
    const body = await response.json().catch(() => null);
    if (!response.ok || !body || !Array.isArray(body.profiles)) {
      status.textContent = `The demo profiles could not be loaded (HTTP ${response.status}).`;
      return;
    }
    const select = $("profile");
    for (const p of body.profiles) {
      tokens.set(p.subject, p.token);
      profiles.set(p.subject, { groupId: p.groupId, role: p.role });
      const option = document.createElement("option");
      option.value = p.subject;
      option.textContent = `${p.subject} · ${roleLabel(p)}`;
      select.append(option);
    }
    expiresAt = body.expiresAt;
    showCredentials();
    const remaining = expiresAt * 1000 - Date.now();
    if (remaining > 0) window.setTimeout(showCredentials, remaining);
  }

  function context() {
    return { group: $("group").value, subject: $("profile").value };
  }

  function who(ctx) {
    return ctx.subject || "Unauthenticated";
  }

  // One HTTP call. `response` is null when no response arrived (network error
  // or abort); the caller decides what that means for its operation.
  async function call(method, path, ctx, { json, signal } = {}) {
    const headers = { Accept: "application/json" };
    const token = ctx.subject ? tokens.get(ctx.subject) : null;
    if (token) headers.Authorization = `Bearer ${token}`;
    const init = { method, headers, cache: "no-store", signal };
    if (json !== undefined) {
      headers["Content-Type"] = "application/json";
      init.body = json;
    }
    try {
      const response = await fetch(path, init);
      const body = await response.json().catch(() => undefined);
      return { response, body };
    } catch {
      return { response: null, body: undefined };
    }
  }

  // A new identity or group must not inherit the previous context's response body.
  function clearDetails() {
    $("details-empty").hidden = false;
    $("details-list").hidden = true;
    for (const id of ["detail-request", "detail-identity", "detail-authorization",
      "detail-request-body", "detail-status", "detail-request-id", "detail-body"]) {
      $(id).textContent = "";
    }
  }

  function recordDetails(method, path, ctx, response, body, requestBody) {
    $("details-empty").hidden = true;
    $("details-list").hidden = false;
    $("detail-request").textContent = `${method} ${path}`;
    $("detail-identity").textContent = who(ctx);
    $("detail-authorization").textContent = ctx.subject
      ? "Bearer token sent (value hidden)" : "none sent";
    $("detail-request-body").textContent = requestBody === undefined ? "none" : requestBody;
    $("detail-status").textContent = response ? `${response.status} ${response.statusText}` : "no response";
    $("detail-request-id").textContent = (response && response.headers.get("X-Request-ID")) || "none";
    $("detail-body").textContent = body === undefined ? "" : JSON.stringify(body, null, 2);
  }

  // `what` names the resource ("Group 1's portfolio"); `retry` names the control.
  function explain(status, body, ctx, what, retry) {
    const code = body && typeof body.code === "string" ? body.code : `HTTP ${status}`;
    if (status === 401 && !ctx.subject) {
      return [`401 ${code}: no identity`, "No bearer token was sent, so the service refuses "
        + "the request. Choose a profile to send that identity's token."];
    }
    if (status === 401) {
      return [`401 ${code}: credential rejected`, `The service did not accept ${who(ctx)}'s demo `
        + "token. Demo tokens last one hour and are replaced on every launch: rerun "
        + `${RELAUNCH} (your demo data is kept) and reload this page.`];
    }
    if (status === 404) {
      return [`404 ${code}: not visible to ${who(ctx)}`, `The service did not show ${what} to `
        + `${who(ctx)}. It answers 404 to a caller without access instead of revealing `
        + "whether it exists."];
    }
    if (status === 503) {
      return [`503 ${code}: service unavailable`, "The database is unavailable. Wait a moment, "
        + `then select ${retry}.`];
    }
    if (status === 400 || status === 422) {
      const message = body && body.message ? `${body.message} ` : "";
      return [`${status} ${code}: request refused`, `${message}The service's validation `
        + "decides; nothing was saved."];
    }
    return [`${status} ${code}`, (body && body.message) || `${what} could not be read.`];
  }

  // ---- portfolio ----

  function clearPortfolio() {
    $("portfolio-view").hidden = true;
    $("portfolio-error").hidden = true;
    $("portfolio-cash").textContent = "";
    $("portfolio-version").textContent = "";
    $("holdings-body").replaceChildren();
    $("no-holdings").hidden = true;
  }

  function isPortfolio(body, group) {
    return body && body.groupId === Number(group)
      && typeof body.cashCad === "string" && /^-?\d+\.\d{2}$/.test(body.cashCad)
      && Number.isInteger(body.version) && Array.isArray(body.holdings)
      && body.holdings.every((h) => h && typeof h.securityId === "string"
        && Number.isInteger(h.quantity));
  }

  function renderPortfolio(body) {
    $("portfolio-cash").textContent = `CAD ${body.cashCad}`;
    $("portfolio-version").textContent = String(body.version);
    const rows = body.holdings.map((h) => {
      const row = document.createElement("tr");
      const security = document.createElement("th");
      security.scope = "row";
      security.textContent = h.securityId;
      const quantity = document.createElement("td");
      quantity.className = "num";
      quantity.textContent = String(h.quantity);
      row.append(security, quantity);
      return row;
    });
    $("holdings-body").replaceChildren(...rows);
    $("holdings").hidden = rows.length === 0;
    $("no-holdings").hidden = rows.length !== 0;
    $("portfolio-view").hidden = false;
  }

  function showError(heading, text) {
    $("portfolio-error-heading").textContent = heading;
    $("portfolio-error-text").textContent = text;
    $("portfolio-error").hidden = false;
  }

  async function refreshPortfolio() {
    const mine = ++portfolioGeneration;
    if (inflight) inflight.abort();
    const controller = new AbortController();
    inflight = controller;
    const ctx = context();
    const path = `/groups/${ctx.group}/portfolio`;
    const button = $("refresh-portfolio");
    clearPortfolio();
    $("portfolio-heading").textContent = `Group ${ctx.group} portfolio`;
    $("portfolio-status").textContent = `Loading Group ${ctx.group} as ${who(ctx)}…`;
    $("portfolio").setAttribute("aria-busy", "true");
    button.disabled = true;

    const { response, body } = await call("GET", path, ctx, { signal: controller.signal });
    // A newer context or refresh owns the page now: render nothing from this one.
    if (mine !== portfolioGeneration) return;
    inflight = null;
    $("portfolio").setAttribute("aria-busy", "false");
    button.disabled = false;
    recordDetails("GET", path, ctx, response, body);
    if (response === null) {
      $("portfolio-status").textContent = "";
      showError("No response", "The request did not complete (network error). "
        + "Check that the demo is running, then select Refresh portfolio.");
      return;
    }
    if (response.status === 200 && isPortfolio(body, ctx.group)) {
      renderPortfolio(body);
      $("portfolio-status").textContent = `Live portfolio read as ${ctx.subject} at `
        + `${new Date().toLocaleTimeString()}.`;
      return;
    }
    $("portfolio-status").textContent = "";
    if (response.status === 200) {
      showError("Invalid response", "The service returned a portfolio this page cannot "
        + "read, so nothing is shown.");
      return;
    }
    const [heading, text] = explain(response.status, body, ctx, `Group ${ctx.group}'s portfolio`,
      "Refresh portfolio");
    showError(heading, text);
    showCredentials();
  }

  // ---- proposal input feedback (the service's validation stays authoritative) ----

  function quantityProblem(raw) {
    if (raw.trim() === "") return "Enter a quantity: a whole number of shares, 1 or more.";
    if (/^-\s*\d*\.?\d+$/.test(raw.trim())) {
      return `Quantity cannot be negative (${raw}). To reduce a holding, choose SELL with a `
        + "positive quantity.";
    }
    if (/^\d*\.\d*$/.test(raw) && /\d/.test(raw)) {
      return `Quantity must be whole shares written without a decimal point. ${raw} is not `
        + "rounded.";
    }
    if (/^0+$/.test(raw)) return "Quantity must be at least 1 share; 0 is not a trade.";
    if (/^0\d+$/.test(raw)) return `Write the quantity without leading zeros (${raw}).`;
    if (!/^[1-9]\d*$/.test(raw)) {
      return `Quantity must be digits only, for example 3. "${raw}" is not a number of shares.`;
    }
    if (!Number.isSafeInteger(Number(raw))) {
      return `${raw} is too large for this page to send exactly, so it is not sent.`;
    }
    return null;
  }

  function setFieldError(field, message) {
    const input = $(field);
    const error = $(`${field}-error`);
    if (message) input.setAttribute("aria-invalid", "true");
    else input.removeAttribute("aria-invalid");
    error.textContent = message || "";
    error.hidden = !message;
  }

  function checkDraft() {
    const side = $("side").value;
    const security = $("security").value;
    const quantity = $("quantity").value;
    const problems = {
      side: SIDES.includes(side) ? null : `Choose BUY or SELL; "${side}" is not a side.`,
      security: SECURITIES.includes(security) ? null
        : `Choose security A, B or C; "${security}" is not offered.`,
      quantity: quantityProblem(quantity),
    };
    for (const [field, message] of Object.entries(problems)) setFieldError(field, message);
    const first = Object.keys(problems).find((field) => problems[field]);
    return first ? { first } : { terms: { side, securityId: security, quantity: Number(quantity) } };
  }

  // ---- remembered proposals (per tab, per group; lookup candidates only) ----

  function rememberedKey(group) { return `clearfolio.proposals.g${group}`; }
  function activeKey(group) { return `clearfolio.activeProposal.g${group}`; }

  function rememberedIds(group) {
    try {
      const ids = JSON.parse(session.get(rememberedKey(group)) || "[]");
      return Array.isArray(ids) ? ids.filter((id) => Number.isSafeInteger(id) && id > 0) : [];
    } catch {
      return [];
    }
  }

  function activeId(group) {
    const id = Number(session.get(activeKey(group)));
    return Number.isSafeInteger(id) && id > 0 ? id : null;
  }

  function setActive(group, id) {
    if (id === null) session.remove(activeKey(group));
    else session.set(activeKey(group), String(id));
  }

  function remember(group, id) {
    const ids = rememberedIds(group);
    if (!ids.includes(id)) ids.push(id);
    session.set(rememberedKey(group), JSON.stringify(ids));
  }

  function renderRemembered() {
    const { group } = context();
    const ids = rememberedIds(group);
    const active = activeId(group);
    $("remembered-label").textContent = `Opened in this tab (Group ${group})`;
    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = ids.length ? "Choose a proposal…" : `None opened in Group ${group}`;
    const options = ids.map((id) => {
      const option = document.createElement("option");
      option.value = String(id);
      option.textContent = `Proposal ${id}`;
      return option;
    });
    $("remembered").replaceChildren(placeholder, ...options);
    $("remembered").value = active !== null && ids.includes(active) ? String(active) : "";
    $("refresh-proposal").disabled = creating || $("remembered").value === "";
  }

  // ---- saved proposal view ----

  function clearProposal() {
    $("proposal-view").hidden = true;
    $("proposal-error").hidden = true;
    for (const id of ["proposal-title", "proposal-id", "proposal-side", "proposal-security",
      "proposal-quantity", "proposal-state", "proposal-draft-version", "proposal-analysis"]) {
      $(id).textContent = "";
    }
  }

  function showProposalError(heading, text) {
    $("proposal-error-heading").textContent = heading;
    $("proposal-error-text").textContent = text;
    $("proposal-error").hidden = false;
  }

  function isProposal(body, group, id) {
    const latest = body && body.latestScenario;
    return body && Number.isSafeInteger(body.proposalId) && body.proposalId > 0
      && (id === undefined || body.proposalId === id)
      && body.groupId === Number(group)
      && SIDES.includes(body.side) && typeof body.securityId === "string"
      && Number.isSafeInteger(body.quantity) && body.quantity >= 1
      && (body.state === "DRAFT" || body.state === "COMMITTED")
      && Number.isInteger(body.draftVersion) && body.draftVersion >= 0
      && Array.isArray(body.scenarios)
      && (latest === null || (typeof latest === "object" && typeof latest.status === "string"
        && Number.isInteger(latest.scenarioId) && Number.isInteger(latest.portfolioVersion)));
  }

  function renderProposal(body) {
    $("proposal-title").textContent = `Proposal ${body.proposalId}: ${body.side} `
      + `${body.quantity} ${body.securityId}`;
    $("proposal-id").textContent = String(body.proposalId);
    $("proposal-side").textContent = body.side;
    $("proposal-security").textContent = body.securityId;
    $("proposal-quantity").textContent = String(body.quantity);
    $("proposal-state").textContent = body.state;
    $("proposal-draft-version").textContent = String(body.draftVersion);
    const latest = body.latestScenario;
    const analysis = latest === null ? "Latest analysis: none requested yet."
      : `Latest analysis: ${latest.status} (scenario ${latest.scenarioId}, at portfolio version `
        + `${latest.portfolioVersion}).`;
    $("proposal-analysis").textContent = body.state === "DRAFT"
      ? `${analysis} The proposal stays DRAFT until an approver commits it.`
      : `${analysis} The proposal was committed.`;
    $("proposal-view").hidden = false;
  }

  function beginProposal(message) {
    const mine = ++proposalGeneration;
    if (proposalInflight) proposalInflight.abort();
    proposalInflight = null;
    clearProposal();
    $("proposal-status").textContent = message;
    $("proposal").setAttribute("aria-busy", "true");
    return mine;
  }

  function endProposal() {
    $("proposal").setAttribute("aria-busy", "false");
    $("refresh-proposal").disabled = creating || $("remembered").value === "";
  }

  // Read one saved proposal under the current identity. Resolves true on success.
  async function loadProposal(id, message) {
    const mine = beginProposal(message);
    const controller = new AbortController();
    proposalInflight = controller;
    const ctx = context();
    const path = `/groups/${ctx.group}/proposals/${id}`;
    $("refresh-proposal").disabled = true;
    const { response, body } = await call("GET", path, ctx, { signal: controller.signal });
    // A newer selection, open, create or context owns the view now.
    if (mine !== proposalGeneration) return false;
    proposalInflight = null;
    endProposal();
    recordDetails("GET", path, ctx, response, body);
    $("proposal-status").textContent = "";
    if (response === null) {
      showProposalError("No response", "The read did not complete (network error). Nothing "
        + "changed by reading; select Refresh proposal or Open again.");
      return false;
    }
    if (response.status === 200 && isProposal(body, ctx.group, id)) {
      renderProposal(body);
      $("proposal-status").textContent = `Saved proposal ${id} read as ${ctx.subject} at `
        + `${new Date().toLocaleTimeString()}.`;
      return true;
    }
    if (response.status === 200) {
      showProposalError("Invalid response", "The service returned a proposal this page cannot "
        + "read, so nothing is shown.");
      return false;
    }
    const [heading, text] = explain(response.status, body, ctx,
      `proposal ${id} in Group ${ctx.group}`, "Refresh proposal");
    showProposalError(heading, text);
    showCredentials();
    return false;
  }

  function showActiveProposal() {
    const { group } = context();
    renderRemembered();
    const active = activeId(group);
    if (active !== null && rememberedIds(group).includes(active)) {
      loadProposal(active, `Loading proposal ${active} as ${who(context())}…`);
    } else {
      beginProposal("");
      endProposal();
    }
  }

  // While a draft POST is in flight, Create and the same-group lookup controls are
  // locked, so its outcome (including a lost response) is the one the view shows.
  function setCreating(on) {
    creating = on;
    for (const id of ["create-proposal", "open-proposal", "remembered"]) $(id).disabled = on;
    $("refresh-proposal").disabled = on || $("remembered").value === "";
  }

  async function createProposal(event) {
    event.preventDefault();
    if (creating) return; // a draft POST is in flight: never send a second one
    const checked = checkDraft();
    if (!checked.terms) {
      $(checked.first).focus();
      return;
    }
    setCreating(true);
    const ctx = context();
    const ctxAtSend = contextGeneration;
    const mine = beginProposal(`Creating ${checked.terms.side} ${checked.terms.quantity} `
      + `${checked.terms.securityId} in Group ${ctx.group} as ${who(ctx)}…`);
    const path = `/groups/${ctx.group}/proposals`;
    const json = JSON.stringify(checked.terms);
    // No AbortController: aborting cannot undo a draft the service may already hold.
    const { response, body } = await call("POST", path, ctx, { json });
    setCreating(false);
    const created = response !== null && response.status === 201
      && isProposal(body, ctx.group);
    // Remember the new ID only for the group and identity it was created under.
    if (created && ctxAtSend === contextGeneration) {
      remember(ctx.group, body.proposalId);
    }
    if (mine !== proposalGeneration || ctxAtSend !== contextGeneration) return;
    endProposal();
    recordDetails("POST", path, ctx, response, body, json);
    $("proposal-status").textContent = "";
    if (response === null) {
      showProposalError("No response: the proposal may have been created",
        "The connection failed before the service answered, so this page cannot tell whether "
        + "the draft was saved. It does not retry automatically. If you know the proposal ID, "
        + "enter it under Proposal ID and select Open to read what was saved. Select Create "
        + "proposal again only if you want another draft.");
      return;
    }
    if (created) {
      setActive(ctx.group, body.proposalId);
      renderRemembered();
      renderProposal(body);
      $("proposal-status").textContent = `Proposal ${body.proposalId} saved by the service as `
        + `${ctx.subject}. No cash or shares were reserved.`;
      return;
    }
    if (response.status === 201 || response.status === 200) {
      showProposalError("Invalid response: the proposal may have been created",
        "The service answered, but with a body this page cannot read, so nothing is shown. "
        + "Open the proposal by ID to read what was saved.");
      return;
    }
    if (response.status >= 500) {
      // A server or gateway failure does not confirm that nothing was saved.
      const code = body && typeof body.code === "string" ? body.code : `HTTP ${response.status}`;
      showProposalError(`${response.status} ${code}: the proposal may have been created`,
        "The service reported a failure, so this page cannot confirm whether the draft was "
        + "saved. It does not retry automatically. If you know the proposal ID, enter it under "
        + "Proposal ID and select Open to read what was saved. Select Create proposal again "
        + "only if you want another draft.");
      return;
    }
    const [heading, text] = explain(response.status, body, ctx, `Group ${ctx.group}`,
      "Create proposal");
    showProposalError(heading, text);
    showCredentials();
  }

  async function openProposal(event) {
    event.preventDefault();
    if (creating) return;
    const raw = $("open-id").value;
    const message = /^[1-9]\d*$/.test(raw) && Number.isSafeInteger(Number(raw)) ? null
      : `Enter a proposal ID: digits only, 1 or more. "${raw}" is not an ID.`;
    setFieldError("open-id", message);
    if (message) {
      $("open-id").focus();
      return;
    }
    const id = Number(raw);
    const { group } = context();
    setActive(group, null);
    renderRemembered();
    if (await loadProposal(id, `Opening proposal ${id} as ${who(context())}…`)) {
      remember(group, id);
      setActive(group, id);
      renderRemembered();
    }
  }

  function onRememberedChange() {
    const { group } = context();
    const id = $("remembered").value === "" ? null : Number($("remembered").value);
    setActive(group, id);
    if (id === null) {
      beginProposal("");
      endProposal();
      return;
    }
    loadProposal(id, `Loading proposal ${id} as ${who(context())}…`);
  }

  function refreshProposal() {
    const id = activeId(context().group);
    if (id !== null) loadProposal(id, `Refreshing proposal ${id} as ${who(context())}…`);
  }

  function onContextChange() {
    const ctx = context();
    contextGeneration += 1;
    session.set("clearfolio.group", ctx.group);
    session.set("clearfolio.subject", ctx.subject);
    clearDetails();
    refreshPortfolio();
    showActiveProposal();
  }

  async function start() {
    await loadProfiles();
    const group = session.get("clearfolio.group");
    const subject = session.get("clearfolio.subject");
    // A fresh tab opens as the Group 1 member; a reloaded tab keeps its own choice.
    $("group").value = group === "1" || group === "2" ? group : DEFAULT_GROUP;
    const wanted = subject !== null ? subject : DEFAULT_SUBJECT;
    $("profile").value = tokens.has(wanted) ? wanted : "";
    $("group").addEventListener("change", onContextChange);
    $("profile").addEventListener("change", onContextChange);
    $("refresh-portfolio").addEventListener("click", refreshPortfolio);
    $("context").addEventListener("submit", (event) => event.preventDefault());
    $("draft-form").addEventListener("submit", createProposal);
    for (const field of ["side", "security", "quantity"]) {
      $(field).addEventListener("input", () => {
        if ($(field).getAttribute("aria-invalid") === "true") checkDraft();
      });
    }
    $("open-form").addEventListener("submit", openProposal);
    $("remembered").addEventListener("change", onRememberedChange);
    $("refresh-proposal").addEventListener("click", refreshProposal);
    refreshPortfolio();
    showActiveProposal();
  }

  start();
})();
