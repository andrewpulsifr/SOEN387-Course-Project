// ClearFolio workspace client (#24). Same-origin, no build step.
//
// The page calls the documented HTTP operations and renders their responses.
// It holds no SQL, signing authority, financial calculation or permission
// rule: the service decides every 401/403/404. Demo tokens stay in this
// closure (page memory) and are never written to storage, the DOM or logs.
// Only the chosen group and profile name are kept in sessionStorage, which is
// per tab, so each tab keeps its own context across a reload.
"use strict";

(() => {
  const DEFAULT_GROUP = "1";
  const DEFAULT_SUBJECT = "g1-member";
  const RELAUNCH = "python3 scripts/demo.py";
  const tokens = new Map(); // subject -> bearer token (memory only)
  const profiles = new Map(); // subject -> {groupId, role}
  let expiresAt = null;
  let generation = 0; // bumped on every context change or refresh
  let inflight = null; // AbortController of the current portfolio read

  const $ = (id) => document.getElementById(id);
  const session = {
    get(key) { try { return window.sessionStorage.getItem(key); } catch { return null; } },
    set(key, value) { try { window.sessionStorage.setItem(key, value); } catch { /* optional */ } },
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

  function clearPortfolio() {
    $("portfolio-view").hidden = true;
    $("portfolio-error").hidden = true;
    $("portfolio-cash").textContent = "";
    $("portfolio-version").textContent = "";
    $("holdings-body").replaceChildren();
    $("no-holdings").hidden = true;
  }

  function recordDetails(path, ctx, response, body) {
    $("details-empty").hidden = true;
    $("details-list").hidden = false;
    $("detail-request").textContent = `GET ${path}`;
    $("detail-identity").textContent = who(ctx);
    $("detail-authorization").textContent = ctx.subject
      ? "Bearer token sent (value hidden)" : "none sent";
    $("detail-status").textContent = response ? `${response.status} ${response.statusText}` : "no response";
    $("detail-request-id").textContent = (response && response.headers.get("X-Request-ID")) || "none";
    $("detail-body").textContent = body === undefined ? "" : JSON.stringify(body, null, 2);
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

  function explain(status, body, ctx) {
    const code = body && typeof body.code === "string" ? body.code : `HTTP ${status}`;
    if (status === 401 && !ctx.subject) {
      return [`401 ${code}: no identity`, "No bearer token was sent, so the service refuses "
        + "the read. Choose a profile to send that identity's token."];
    }
    if (status === 401) {
      return [`401 ${code}: credential rejected`, `The service did not accept ${who(ctx)}'s demo `
        + "token. Demo tokens last one hour and are replaced on every launch: rerun "
        + `${RELAUNCH} (your demo data is kept) and reload this page.`];
    }
    if (status === 404) {
      return [`404 ${code}: not visible to ${who(ctx)}`, `The service did not show Group `
        + `${ctx.group}'s portfolio to ${who(ctx)}. It answers 404 to a caller without `
        + "access instead of revealing whether the group exists."];
    }
    if (status === 503) {
      return [`503 ${code}: service unavailable`, "The database is unavailable. Wait a moment, "
        + "then select Refresh portfolio."];
    }
    return [`${status} ${code}`, (body && body.message) || "The portfolio could not be read."];
  }

  function showError(heading, text) {
    $("portfolio-error-heading").textContent = heading;
    $("portfolio-error-text").textContent = text;
    $("portfolio-error").hidden = false;
  }

  async function refreshPortfolio() {
    const mine = ++generation;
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

    const headers = { Accept: "application/json" };
    const token = ctx.subject ? tokens.get(ctx.subject) : null;
    if (token) headers.Authorization = `Bearer ${token}`;
    let response = null;
    let body;
    try {
      response = await fetch(path, { headers, cache: "no-store", signal: controller.signal });
      body = await response.json().catch(() => undefined);
    } catch {
      response = null;
    }
    // A newer context or refresh owns the page now: render nothing from this one.
    if (mine !== generation) return;
    inflight = null;
    $("portfolio").setAttribute("aria-busy", "false");
    button.disabled = false;
    recordDetails(path, ctx, response, body);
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
    const [heading, text] = explain(response.status, body, ctx);
    showError(heading, text);
    showCredentials();
  }

  function onContextChange() {
    const ctx = context();
    session.set("clearfolio.group", ctx.group);
    session.set("clearfolio.subject", ctx.subject);
    refreshPortfolio();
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
    refreshPortfolio();
  }

  start();
})();
