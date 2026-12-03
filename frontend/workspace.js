// ClearFolio workspace client (#24, #25, #26, #27, #28, #29). Same-origin, no build step.
// The saved history charts are drawn by history-chart.js, loaded first.
//
// The page calls the documented HTTP operations and renders their responses.
// It holds no SQL, signing authority, financial calculation or permission
// rule: the service decides every 400/401/404/409/422, and every figure in a
// scenario review is a saved value from the service, only formatted here.
// Demo tokens stay in this closure (page memory) and are never written to
// storage, the DOM or logs. sessionStorage (per tab) keeps the chosen group
// and profile, and per group the proposal IDs this tab created or opened plus
// the active one. Those IDs are lookup candidates only: every choice is read
// again from the service under the current identity, which may answer 401 or 404.
"use strict";

(() => {
  const RELAUNCH = "python3 scripts/demo.py";
  const SIDES = ["BUY", "SELL"];
  const SECURITIES = ["A", "B", "C"];
  const SCENARIO_STATUSES = ["QUEUED", "RUNNING", "READY", "FAILED"];
  const UNITS = "daily decimal historical observations";
  // Contract ScenarioHistory constants: a history that differs is malformed.
  const HISTORY_METHOD = {
    methodVersion: "fixed-weight-daily-rebalanced-v1",
    weighting: "fixed valuation-date weights",
    rebalancing: "daily",
    positions: "fractional analytical",
    costs: "none",
    growthBase: 100,
    growthUnits: "growth index",
    volatilityUnits: "daily decimal",
    rollingWindow: 20,
    degreesOfFreedomAdjustment: 1,
  };
  const tokens = new Map(); // Only the signed-in account; bearer held in memory.
  let expiresAt = null;
  let portfolioGeneration = 0; // bumped on every context change or portfolio refresh
  let inflight = null; // AbortController of the current portfolio read
  let contextGeneration = 0; // bumped when the group or profile changes
  let proposalGeneration = 0; // bumped when the current proposal selection changes
  let proposalInflight = null; // AbortController of the current proposal read
  let creating = false; // one draft POST at a time; never retried automatically
  let proposalLoading = false; // a proposal read or create owns the proposal view
  let reviewed = null; // the validated proposal read the scenario review belongs to
  let revisionHistory = null; // authoritative revision-aware read for this proposal
  let editing = false;
  let reviewGeneration = 0; // bumped when the reviewed proposal or the context changes
  let scenarioGeneration = 0; // bumped when the scenario, proposal or context changes
  let scenarioInflight = null; // AbortController of the current scenario read
  let analyzing = false; // one Analyze POST at a time; never retried automatically
  let selectedScenario = null; // scenario ID whose saved result is shown or loading
  let shownScenario = null; // the validated scenario body on screen
  let failedScenario = null; // terminal details, including an absent failure object
  let livePortfolio = null; // {version, at} of the last portfolio read in this context
  // group -> {request: the frozen commit attempt, unknown: its outcome is not known}
  const attempts = new Map();
  // group -> Map(scenario ID -> {currentVersion, request}): reviewed scenarios
  // whose commit this tab saw refused with 409 STALE_PORTFOLIO (#29). The label
  // only describes a scenario the service shows again; it grants nothing.
  const refusals = new Map();
  let committing = false; // one commit POST (new or replayed) at a time
  let replaying = false; // the commit POST in flight is a replay
  let listsGeneration = 0;
  let submittingReview = false;
  let accessGeneration = 0; // a denial invalidates earlier successful reads
  let enteringPage = true;
  let browsingDetails = false; // restore a group's active detail after a group round trip

  const $ = (id) => document.getElementById(id);
  // Reuse the same accessible chart markup and controls as proposal history.
  // IDs and their label/ARIA references belong to this independent instance.
  const portfolioHistoryRoot = $("history").cloneNode(true);
  for (const element of [portfolioHistoryRoot, ...portfolioHistoryRoot.querySelectorAll("*")]) {
    if (element.id) element.id = `portfolio-${element.id}`;
    for (const attribute of ["for", "aria-labelledby", "aria-describedby", "aria-controls"]) {
      if (element.hasAttribute(attribute)) element.setAttribute(attribute,
        element.getAttribute(attribute).split(" ").map((id) => `portfolio-${id}`).join(" "));
    }
  }
  $("portfolio-history-slot").replaceWith(portfolioHistoryRoot);
  const portfolioHistoryHeading = document.createElement("h2");
  portfolioHistoryHeading.id = "portfolio-history-heading";
  portfolioHistoryHeading.textContent = "Historical analysis";
  $("portfolio-history-heading").replaceWith(portfolioHistoryHeading);
  $("portfolio-history-assumptions").lastElementChild.textContent =
    "Current-allocation illustration including cash: cash has zero return. This historical illustration "
    + "is not a forecast or recorded portfolio performance, and does not guarantee future results.";
  $("portfolio-history-table-disclosure").querySelector("summary").textContent =
    "Data table: every analyzed date";
  const portfolioCharts = window.ClearFolioHistory.create(portfolioHistoryRoot, "portfolio-");
  const session = {
    get(key) { try { return window.sessionStorage.getItem(key); } catch { return null; } },
    set(key, value) { try { window.sessionStorage.setItem(key, value); } catch { /* optional */ } },
    remove(key) { try { window.sessionStorage.removeItem(key); } catch { /* optional */ } },
  };

  // Workspace URLs carry lookup identifiers only. Protected reads still decide
  // whether this account may see the group and proposal, including on reload.
  function pageRoute() {
    const query = new URLSearchParams(location.search);
    const match = location.pathname.match(/^\/workspace\/groups\/(\d+)\/proposals\/(\d+)$/);
    if (match) return { name: "detail", group: match[1], id: Number(match[2]),
      filter: history.state?.filter === "awaiting" ? "awaiting" : "author" };
    const filter = query.get("filter") === "awaiting" ? "awaiting" : "author";
    const name = location.pathname !== "/proposals" ? "portfolio"
      : query.get("view") === "new" ? "new" : "proposals";
    return { name, filter };
  }

  function detailUrl(group, id) { return `/workspace/groups/${group}/proposals/${id}`; }

  function proposalsUrl(filter, creating = false) {
    const query = new URLSearchParams();
    if (creating) query.set("view", "new");
    if (filter === "awaiting") query.set("filter", "awaiting");
    return "/proposals" + (query.size ? "?" + query : "");
  }

  function place(id, container) {
    const element = $(id);
    if (element.parentElement !== $(container)) $(container).append(element);
  }

  function renderPage() {
    const { name, filter } = pageRoute();
    const detail = name === "detail";
    $("portfolio").hidden = name !== "portfolio";
    $("proposal").hidden = !detail && name !== "new";
    $("proposal-lists").hidden = name !== "proposals";
    $("proposal-tools").hidden = name !== "new";
    $("proposal-lookup").hidden = name === "portfolio";
    for (const id of ["scenario", "commit-section"]) $(id).hidden = !detail;
    if (!detail) $("proposal-review").hidden = true;
    $("proposal-heading").textContent = detail ? "Proposal" : "New proposal";
    $("proposal-heading").hidden = detail && !$("proposal-view").hidden;
    $("proposal").setAttribute("aria-labelledby", $("proposal-heading").hidden ? "proposal-title" : "proposal-heading");
    $("back-proposals").href = proposalsUrl(filter);
    $("cancel-proposal").href = proposalsUrl(filter);
    $("new-proposal").href = proposalsUrl(filter, true);
    place("refresh-proposal", detail ? "proposal-refresh" : "lookup-refresh");
    place("refresh-lists", name === "proposals" ? "list-refresh" : "lookup-refresh");
    renderFilter();
    for (const id of ["nav-portfolio", "nav-proposals"]) {
      const active = id === (name === "portfolio" ? "nav-portfolio" : "nav-proposals");
      if (active) $(id).setAttribute("aria-current", "page");
      else $(id).removeAttribute("aria-current");
    }
  }

  function setPage(url) {
    const current = pageRoute();
    if (url.startsWith("/workspace/")) browsingDetails = true;
    if (location.pathname + location.search !== url) {
      history.pushState({ filter: current.filter }, "", url);
    }
    renderPage();
  }

  function openPage() {
    const route = pageRoute();
    browsingDetails = route.name === "detail";
    if (route.name === "detail") {
      $("group").value = route.group;
      setActive(route.group, route.id);
      remember(route.group, route.id);
    }
    onContextChange();
  }

  function roleLabel(profile) {
    if (profile.role === "outsider") return "no membership";
    return `Group ${profile.groupId} Write`;
  }

  function clockTime(seconds) {
    return new Date(seconds * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }

  function credentialsExpired() {
    return expiresAt !== null && Date.now() >= expiresAt * 1000;
  }

  function showCredentials() {
    const status = $("session-status");
    const section = $("credentials");
    section.classList.toggle("expired", credentialsExpired());
    if (expiresAt === null) return;
    if (credentialsExpired()) {
      signedOut("Session expired. Sign in again.");
    } else {
      status.textContent = `Session expires at ${clockTime(expiresAt)}.`;
    }
  }

  async function loadProfiles() {
    const status = $("credentials-status");
    let response;
    try {
      response = await fetch("/demo/bootstrap", { cache: "no-store" });
    } catch {
      status.textContent = "The demo session could not be loaded (network error). "
        + `Check that ${RELAUNCH} is running, then reload.`;
      return;
    }
    if (response.status === 404) {
      status.textContent = `Demo mode is off. Start the local demo with ${RELAUNCH}. `
        + "Ordinary clients can authorize with a bearer at API docs.";
      $("sign-in-form").hidden = true;
      return;
    }
    if (response.status === 401) {
      signedOut("Sign in to your demo account.");
      return;
    }
    const body = await response.json().catch(() => null);
    if (!response.ok || !body || typeof body.subject !== "string" || typeof body.token !== "string") {
      status.textContent = `The demo session could not be loaded (HTTP ${response.status}).`;
      return;
    }
    const select = $("profile");
    tokens.clear();
    select.replaceChildren();
    tokens.set(body.subject, body.token);
    const option = document.createElement("option");
    option.value = body.subject;
    option.textContent = `${body.subject} · ${roleLabel(body)}`;
    select.append(option);
    expiresAt = body.expiresAt;
    select.value = body.subject;
    $("group").value = String(body.groupId);
    $("signed-in-identity").textContent = `${body.subject} · Group ${body.groupId}`
      + (roleLabel(body) === "no membership" ? " · No membership" : " · Writer");
    status.textContent = "";
    $("credentials").hidden = true;
    $("workspace-nav").hidden = false;
    $("demo-tools").open = false;
    $("sign-in-form").hidden = true;
    $("sign-out").hidden = false;
    $("context").hidden = false;
    $("workspace").hidden = false;
    showCredentials();
    const remaining = expiresAt * 1000 - Date.now();
    if (remaining > 0) window.setTimeout(showCredentials, remaining);
    if (enteringPage) {
      enteringPage = false;
      openPage();
    } else {
      onContextChange();
    }
  }

  function signedOut(message) {
    tokens.clear();
    expiresAt = null;
    contextGeneration += 1;
    portfolioGeneration += 1;
    accessGeneration += 1;
    if (inflight) inflight.abort();
    clearPortfolio();
    clearProtectedProposals();
    clearDetails();
    clearCommitOutcome();
    $("profile").replaceChildren(new Option("Signed out", ""));
    $("workspace").hidden = true;
    $("workspace-nav").hidden = true;
    $("credentials").hidden = false;
    $("session-status").textContent = "";
    $("demo-tools").open = false;
    $("sign-out").hidden = true;
    $("context").hidden = true;
    $("sign-in-form").hidden = false;
    $("signed-in-identity").textContent = "";
    $("proposal-lookup").hidden = true;
    $("credentials-status").textContent = message;
    $("passcode").value = "";
  }

  async function signIn(event) {
    event.preventDefault();
    $("sign-in").disabled = true;
    $("sign-in-error").hidden = true;
    try {
      const response = await fetch("/demo/session", { method: "POST", cache: "no-store",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: $("username").value, passcode: $("passcode").value }) });
      $("passcode").value = "";
      if (response.status !== 204) {
        $("sign-in-error").textContent = response.status === 401
          ? "Username or passcode was not accepted. Try again."
          : `Sign-in failed (HTTP ${response.status}). Try again.`;
        $("sign-in-error").hidden = false;
        return;
      }
      await loadProfiles();
    } catch {
      $("passcode").value = "";
      $("sign-in-error").textContent = "Sign-in could not reach the service. Try again.";
      $("sign-in-error").hidden = false;
    } finally {
      $("sign-in").disabled = false;
    }
  }

  async function signOut() {
    try {
      const response = await fetch("/demo/session", { method: "DELETE", cache: "no-store" });
      if (response.status !== 204) throw new Error();
      signedOut("Signed out. Sign in to continue.");
    } catch {
      $("session-status").textContent = "Sign-out could not reach the service. Try again.";
      $("demo-tools").open = true;
    }
  }

  function context() {
    return { group: $("group").value, subject: $("profile").value };
  }

  function who(ctx) {
    return ctx.subject || "Unauthenticated";
  }

  // One HTTP call. `response` is null when no response arrived (network error
  // or abort); the caller decides what that means for its operation.
  async function call(method, path, ctx, { json, signal, key } = {}) {
    const identityAtSend = contextGeneration;
    const headers = { Accept: "application/json" };
    const token = ctx.subject ? tokens.get(ctx.subject) : null;
    if (token) headers.Authorization = `Bearer ${token}`;
    if (key !== undefined) headers["Idempotency-Key"] = key;
    const init = { method, headers, cache: "no-store", signal };
    if (json !== undefined) {
      headers["Content-Type"] = "application/json";
      init.body = json;
    }
    try {
      const response = await fetch(path, init);
      const body = await response.json().catch(() => undefined);
      if (response.status === 401 && ctx.subject && identityAtSend === contextGeneration) {
        signedOut("Session rejected. Sign in again.");
      }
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
      "detail-request-body", "detail-key", "detail-status", "detail-request-id", "detail-body"]) {
      $(id).textContent = "";
    }
  }

  function recordDetails(method, path, ctx, response, body, requestBody, key) {
    $("details-empty").hidden = true;
    $("details-list").hidden = false;
    $("detail-request").textContent = `${method} ${path}`;
    $("detail-identity").textContent = who(ctx);
    $("detail-authorization").textContent = ctx.subject
      ? "Bearer token sent (value hidden)" : "none sent";
    $("detail-request-body").textContent = requestBody === undefined ? "none" : requestBody;
    $("detail-key").textContent = key === undefined ? "none" : key;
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
        + "token. Sign in again to continue."];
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

  function clearPortfolio(preserveError = false) {
    portfolioCharts.clear();
    $("portfolio-history-state").textContent = "";
    $("portfolio-view").hidden = true;
    if (!preserveError) $("portfolio-error").hidden = true;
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

  function isPortfolioAnalysis(body, group) {
    if (!body || !isPortfolio(body.snapshot, group)) return false;
    const zeroValue = body.snapshot.cashCad === "0.00" && body.snapshot.holdings.length === 0;
    return isText(body.fixtureVersion) && isDate(body.valuationDate)
      && body.dateRange && isDate(body.dateRange.start) && isDate(body.dateRange.end)
      && body.valuationDate === body.dateRange.end && body.observationCount === 60
      && (zeroValue
        ? body.history === null && body.unavailableReason === "ZERO_PORTFOLIO_VALUE"
        : !("unavailableReason" in body) && isHistory(body.history, body, ["portfolio"]));
  }

  function showError(heading, text) {
    $("portfolio-error-heading").textContent = heading;
    $("portfolio-error-text").textContent = text;
    $("portfolio-error").hidden = false;
  }

  async function refreshPortfolio() {
    const mine = ++portfolioGeneration;
    const accessAtSend = accessGeneration;
    if (inflight) inflight.abort();
    const controller = new AbortController();
    inflight = controller;
    const ctx = context();
    const path = `/groups/${ctx.group}/portfolio/history`;
    const button = $("refresh-portfolio");
    clearPortfolio();
    livePortfolio = null;
    renderFreshness();
    $("portfolio-heading").textContent = `Group ${ctx.group} portfolio`;
    $("portfolio-status").classList.remove("quiet-status");
    $("portfolio-status").textContent = `Loading Group ${ctx.group} as ${who(ctx)}…`;
    $("portfolio").setAttribute("aria-busy", "true");
    button.disabled = true;

    const { response, body } = await call("GET", path, ctx, { signal: controller.signal });
    // A newer context or refresh owns the page now: render nothing from this one.
    if (mine !== portfolioGeneration) return;
    inflight = null;
    $("portfolio").setAttribute("aria-busy", "false");
    button.disabled = false;
    if (response && response.ok && accessAtSend !== accessGeneration) return;
    recordDetails("GET", path, ctx, response, body);
    if (response === null) {
      $("portfolio-status").textContent = "";
      showError("No response", "The request did not complete (network error). "
        + "Check that the demo is running, then select Refresh portfolio.");
      return;
    }
    if (response.status === 200 && isPortfolioAnalysis(body, ctx.group)) {
      // One response owns every displayed value; no separately fetched holdings
      // can be paired with this history. Generation guards reject obsolete reads.
      renderPortfolio(body.snapshot);
      if (body.history !== null) portfolioCharts.render(body.history, body, [["portfolio", "Portfolio"]]);
      $("portfolio-history-state").textContent = `Current allocation at Portfolio version ${body.snapshot.version}. `
        + (body.history === null
          ? `Synthetic fixture ${body.fixtureVersion}. Historical analysis unavailable: `
            + "this Portfolio has zero total value, so allocation weights are undefined."
          : "Read-only illustration using synthetic prices.");
      livePortfolio = { version: body.snapshot.version, at: new Date() };
      renderFreshness();
      $("portfolio-status").classList.add("quiet-status");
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
    if (response.status === 401 || response.status === 404) {
      clearProtectedProposals(true);
      $("lists-status").textContent = `${response.status} ${body && body.code}: access lost.`;
    }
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

  function clearProposal(preserveError = false) {
    $("proposal-view").hidden = true;
    $("proposal-heading").hidden = false;
    $("proposal").setAttribute("aria-labelledby", "proposal-heading");
    $("edit-proposal").setAttribute("aria-expanded", "false");
    $("review-demo").open = false;
    if (!preserveError) $("proposal-error").hidden = true;
    $("legacy-copy").hidden = true;
    $("copy-proposal").hidden = true;
    $("proposal-review").hidden = true;
    $("proposal-reviews").replaceChildren();
    $("proposal-review-status").textContent = "";
    $("review-reason").value = "";
    $("edit-form").hidden = true;
    $("revision-history-list").replaceChildren();
    $("revision-notice").textContent = "";
    $("proposal-revision").textContent = "";
    for (const id of ["proposal-title", "proposal-id", "proposal-side", "proposal-security",
      "proposal-quantity", "proposal-state", "proposal-author", "proposal-draft-version", "proposal-analysis",
      "proposal-next-action"]) {
      $(id).textContent = "";
    }
  }

  function showProposalError(heading, text, denied = false) {
    $("proposal-error-heading").textContent = heading;
    $("proposal-error-text").textContent = text;
    $("proposal-error").toggleAttribute("data-access-denied", denied);
    $("proposal-error").hidden = false;
  }

  function isSummary(s, group) {
    return s !== null && typeof s === "object"
      && Number.isSafeInteger(s.scenarioId) && s.scenarioId > 0
      && SCENARIO_STATUSES.includes(s.status)
      && Number.isInteger(s.portfolioVersion) && s.portfolioVersion >= 0
      && s.statusUrl === `/groups/${group}/scenarios/${s.scenarioId}`;
  }

  function isProposal(body, group, id) {
    const latest = body && body.latestScenario;
    return body && Number.isSafeInteger(body.proposalId) && body.proposalId > 0
      && (id === undefined || body.proposalId === id)
      && body.groupId === Number(group)
      && SIDES.includes(body.side) && typeof body.securityId === "string"
      && Number.isSafeInteger(body.quantity) && body.quantity >= 1
      && (body.state === "DRAFT" || body.state === "COMMITTED")
      && (body.author === null || (typeof body.author === "string" && body.author.length > 0))
      && (body.reviewStatus === undefined
        || ["UNREVIEWED", "APPROVED", "CHANGES_REQUESTED"].includes(body.reviewStatus))
      && (body.reviews === undefined || (Array.isArray(body.reviews) && body.reviews.every((r) =>
        r && r.proposalId === body.proposalId && isText(r.reviewer)
        && ["APPROVE", "REQUEST_CHANGES"].includes(r.verdict)
        && (r.reason === null || typeof r.reason === "string"))))
      && Number.isInteger(body.draftVersion) && body.draftVersion >= 0
      && Array.isArray(body.scenarios) && body.scenarios.every((s) => isSummary(s, group))
      && (latest === null || isSummary(latest, group));
  }

  function renderProposal(body) {
    $("proposal-title").textContent = tradeTitle(body);
    $("proposal-heading").hidden = true;
    $("proposal").setAttribute("aria-labelledby", "proposal-title");
    $("proposal-id").textContent = String(body.proposalId);
    $("proposal-revision").textContent = String(revisionHistory.currentRevision);
    $("edit-proposal").hidden = body.state !== "DRAFT" || body.author !== context().subject;
    $("edit-proposal").setAttribute("aria-expanded", "false");
    $("edit-form").hidden = true;
    $("edit-side").value = body.side;
    $("edit-security").value = body.securityId;
    $("edit-quantity").value = String(body.quantity);
    $("save-revision").disabled = editing;
    renderRevisionHistory();
    $("proposal-side").textContent = body.side;
    $("proposal-security").textContent = body.securityId;
    $("proposal-quantity").textContent = String(body.quantity);
    $("proposal-state").textContent = body.state;
    $("proposal-author").textContent = body.author === null ? "Unknown (legacy)" : body.author;
    const copyable = body.author === null && body.state === "DRAFT";
    $("legacy-copy").hidden = !copyable;
    $("copy-proposal").hidden = !copyable;
    $("copy-proposal").disabled = creating;
    $("proposal-draft-version").textContent = String(body.draftVersion);
    const latest = body.latestScenario;
    const analysis = latest === null ? "Latest analysis: none requested yet."
      : `Latest analysis: ${latest.status} (scenario ${latest.scenarioId}, at portfolio version `
        + `${latest.portfolioVersion}).`;
    $("proposal-analysis").textContent = body.state === "DRAFT"
      ? `${analysis} The proposal stays DRAFT until its author applies it after approval.`
      : `${analysis} The proposal was committed.`;
    const own = body.author === context().subject;
    const ready = currentScenarios().some((scenario) => scenario.status === "READY");
    const [label, tone] = proposalBadge(body, ready);
    $("proposal-stage").textContent = label;
    $("proposal-stage").className = `badge ${tone}`;
    $("proposal-next-action").textContent = body.state === "COMMITTED" ? ""
      : body.author === null ? "This saved proposal has an unknown author."
      : !ready ? own ? "Analyze this revision to open review." : "Waiting for a ready analysis of this revision."
      : body.reviewStatus === "CHANGES_REQUESTED" ? "Check the outstanding change requests below."
      : body.reviewStatus !== "APPROVED" ? own ? "Waiting for an independent review." : "Compare the scenario, then submit your review."
      : own ? "Approval recorded. Check the analyzed Portfolio before applying." : "Approval recorded. The author can apply when the analysis is current.";
    const selfReview = body.state === "DRAFT" && ready && own;
    $("review-demo").hidden = !selfReview;
    place("review-form", selfReview ? "review-demo" : "review-main");
    $("review-form").hidden = !selfReview && (own || !ready || body.state !== "DRAFT");
    $("revision-history").hidden = revisionHistory.revisions.length < 2;

    $("proposal-view").hidden = false;
    $("proposal-review").hidden = false;
    $("proposal-review-status").textContent = body.reviewStatus || "UNREVIEWED";
    $("proposal-review-status").dataset.status = body.reviewStatus || "UNREVIEWED";
    $("review-permission").textContent = body.author === null
      ? "Unknown author: this saved proposal cannot receive new reviews or Apply."
      : body.state === "COMMITTED" ? "Applied proposal: saved reviews remain readable; new reviews are refused."
      : body.author === context().subject
        ? "You authored this proposal. Another Writer reviews it."
        : !currentScenarios().some((s) => s.status === "READY")
          ? "Analysis required: a READY result for the current revision must be saved before you may independently review."
        : "You may independently review this Writer's READY proposal. Only its author may Apply.";
    $("proposal-reviews").replaceChildren(...(body.reviews || []).map((review) => {
      const item = document.createElement("li");
      item.textContent = `${review.reviewer}: ${review.verdict}`
        + (review.reason === null ? "" : ` — ${review.reason}`);
      return item;
    }));
  }

  function currentScenarios() {
    return revisionHistory === null ? [] : revisionHistory.revisions.find(
      (r) => r.revision === revisionHistory.currentRevision).scenarios;
  }

  function scenarioRevision(id) {
    return revisionHistory && revisionHistory.revisions.find(
      (r) => r.scenarios.some((s) => s.scenarioId === id));
  }

  function isRevisionHistory(body, group, id) {
    return body && isProposal(body.proposal, group, id)
      && Number.isSafeInteger(body.currentRevision) && body.currentRevision > 0
      && Array.isArray(body.revisions) && body.revisions.length === body.currentRevision
      && body.revisions.every((r, i) => r && r.revision === i + 1
        && SIDES.includes(r.side) && isText(r.securityId)
        && Number.isSafeInteger(r.quantity) && r.quantity > 0
        && Array.isArray(r.scenarios) && r.scenarios.every((s) => isSummary(s, group))
        && Array.isArray(r.reviews) && r.reviews.every((v) => v && v.proposalId === id
          && isText(v.reviewer) && ["APPROVE", "REQUEST_CHANGES"].includes(v.verdict)
          && (v.reason === null || typeof v.reason === "string")))
      && ["side", "securityId", "quantity"].every(
        (key) => body.revisions[body.currentRevision - 1][key] === body.proposal[key]);
  }

  function renderRevisionHistory() {
    $("revision-history-list").replaceChildren(...revisionHistory.revisions.map((r) => {
      const section = document.createElement("section");
      const heading = document.createElement("h4");
      heading.textContent = `Revision ${r.revision}: ${r.side} ${r.quantity} ${r.securityId}`
        + (r.revision === revisionHistory.currentRevision ? " · current" : " · historical");
      section.append(heading);
      for (const v of r.reviews) {
        const line = document.createElement("p");
        line.textContent = `${v.reviewer}: ${v.verdict}` + (v.reason ? ` — ${v.reason}` : "");
        section.append(line);
      }
      if (!r.reviews.length) section.append(document.createTextNode("No reviews saved. "));
      for (const s of r.scenarios) {
        const line = document.createElement("p");
        const button = document.createElement("button");
        button.type = "button";
        button.className = "secondary";
        button.textContent = `View scenario ${s.scenarioId}`;
        button.addEventListener("click", () => loadScenario(s.scenarioId, s.statusUrl,
          `Loading revision ${r.revision} evidence…`));
        line.append(button, ` · ${s.status} · portfolio version ${s.portfolioVersion}`);
        section.append(line);
      }
      if (!r.scenarios.length) section.append(document.createTextNode("No analyses saved."));
      return section;
    }));
  }

  // Changed intent is never retried automatically. Re-read current terms, then
  // let the Writer make another deliberate choice under the newly shown revision.
  async function recoverRevision(response, body, id) {
    if (!response || response.status !== 409
      || !["STALE_REVISION", "REVISION_REQUIRED", "PROPOSAL_ALREADY_COMMITTED"].includes(body && body.code)) return false;
    const generation = contextGeneration;
    const loaded = await loadProposal(id, "Reading current revision after conflict…");
    if (!loaded || generation !== contextGeneration || !reviewed || reviewed.proposalId !== id) return true;
    $("revision-notice").textContent = `${body.code}: Current state refreshed. Your previous action was not resent. Check the terms before acting again.`;
    refreshLists();
    return true;
  }

  async function saveRevision(event) {
    event.preventDefault();
    if (editing || analyzing || committing || proposalLoading || !reviewed || !revisionHistory) return;
    const ctx = context();
    const id = reviewed.proposalId;
    const generation = proposalGeneration;
    const access = accessGeneration;
    const path = `/groups/${ctx.group}/proposals/${id}/revisions`;
    const json = JSON.stringify({ expectedRevision: revisionHistory.currentRevision,
      side: $("edit-side").value, securityId: $("edit-security").value,
      quantity: Number($("edit-quantity").value) });
    editing = true;
    $("save-revision").disabled = true;
    updateScenarioControls();
    const key = newKey("revision");
    const { response, body } = await call("POST", path, ctx, { json, key });
    editing = false;
    $("save-revision").disabled = false;
    updateScenarioControls();
    if (generation !== proposalGeneration || access !== accessGeneration) return;
    recordDetails("POST", path, ctx, response, body, json, key);
    if (await recoverRevision(response, body, id)) return;
    if (response && response.status === 200) {
      const loaded = await loadProposal(id, "Reading saved revision…");
      if (!loaded || !reviewed || reviewed.proposalId !== id || access !== accessGeneration) return;
      refreshLists();
      $("revision-notice").textContent = "Terms saved. Analyze the new revision before review.";
      $("edit-proposal").focus();
    } else if (response && [401, 404].includes(response.status)) {
      clearProtectedProposals(true);
    } else {
      $("revision-notice").textContent = response ? `${response.status} ${body && body.code}: ${body && body.message}`
        : "No response: the edit outcome is unknown. Refresh proposal before editing again; nothing is resent automatically.";
    }
  }

  // These lists show service predicates; the client does not infer eligibility.
  function clearLists() {
    listsGeneration += 1;
    $("lists-status").classList.remove("quiet-status");
    $("my-proposals").replaceChildren();
    $("awaiting-proposals").replaceChildren();
    $("my-count").textContent = "0";
    $("awaiting-count").textContent = "0";
    $("list-empty").textContent = "";
  }

  function renderFilter() {
    const mine = pageRoute().filter === "author";
    $("filter-author").setAttribute("aria-pressed", String(mine));
    $("filter-awaiting").setAttribute("aria-pressed", String(!mine));
    $("my-list").hidden = !mine;
    $("awaiting-list").hidden = mine;
    const list = $(mine ? "my-proposals" : "awaiting-proposals");
    $("list-empty").textContent = !$("lists-status").classList.contains("quiet-status") || list.children.length
      ? "" : mine ? "You haven’t created any proposals yet." : "No proposals awaiting your review.";
  }

  function clearProtectedProposals(preserveRefusalDetails = false) {
    accessGeneration += 1;
    proposalLoading = false;
    $("proposal").setAttribute("aria-busy", "false");
    clearProposal(true);
    clearPortfolio(true);
    livePortfolio = null;
    resetScenario();
    clearCommitOutcome();
    clearLists();
    if (!preserveRefusalDetails) clearDetails();
  }

  function tradeTitle(proposal) {
    const side = proposal.side === "BUY" ? "Buy" : "Sell";
    return `${side} ${proposal.quantity} ${proposal.quantity === 1 ? "share" : "shares"} of ${proposal.securityId}`;
  }

  function proposalBadge(proposal, ready) {
    if (proposal.state === "COMMITTED") return ["Applied", "positive"];
    if (proposal.reviewStatus === "CHANGES_REQUESTED") return ["Changes requested", "warning"];
    if (proposal.reviewStatus === "APPROVED") return ["Approved", "positive"];
    return ready ? ["Ready for review", "neutral"] : ["Draft", "neutral"];
  }

  function proposalList(items, awaiting = false) {
    return items.map((proposal) => {
      const item = document.createElement("li");
      const link = document.createElement("a");
      link.href = detailUrl(context().group, proposal.proposalId);
      link.addEventListener("click", async (event) => {
        if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        const ctx = context();
        remember(ctx.group, proposal.proposalId);
        setActive(ctx.group, proposal.proposalId);
        renderRemembered();
        setPage(link.getAttribute("href"));
        if (await loadProposal(proposal.proposalId, `Opening proposal ${proposal.proposalId}…`)) {
          $("proposal-title").focus();
        }
      });
      const latest = proposal.latestScenario;
      const [label, tone] = proposalBadge(proposal, awaiting);
      const heading = document.createElement("strong");
      heading.textContent = tradeTitle(proposal);
      const meta = document.createElement("span");
      meta.className = "row-meta";
      meta.textContent = `#${proposal.proposalId} · ${proposal.author || "Unknown author"}`
        + (latest ? ` · Last analysis ${latest.status.toLowerCase()}` : "");
      const description = document.createElement("span");
      description.append(heading, meta);
      const badge = document.createElement("span");
      badge.className = `badge ${tone}`;
      badge.textContent = label;
      link.append(description, badge);
      item.append(link);
      return item;
    });
  }

  async function refreshLists() {
    clearLists();
    const mine = listsGeneration;
    const ctx = context();
    $("lists-status").textContent = `Loading lists as ${who(ctx)}…`;
    const results = await Promise.all(["author", "awaiting"].map(async (filter) => {
      const result = await call("GET", `/groups/${ctx.group}/proposals?${filter}=me`, ctx);
      if (mine === listsGeneration && result.response
        && (result.response.status === 401 || result.response.status === 404)) {
        // Invalidate immediately; the sibling request may never complete.
        clearProtectedProposals();
        $("lists-status").textContent = `${result.response.status} `
          + `${result.body && result.body.code}: access lost.`;
      }
      return result;
    }));
    if (mine !== listsGeneration) return;
    const failed = results.find(({ response, body }) => !response || response.status !== 200
      || !body || !Array.isArray(body.proposals)
      || !body.proposals.every((p) => p && isProposal({ ...p, scenarios: [] }, ctx.group)));
    if (failed) {
      const status = failed.response && failed.response.status;
      if (status === 401 || status === 404) clearProtectedProposals();
      $("lists-status").textContent = status
        ? `${status} ${failed.body && failed.body.code || "Invalid response"}: lists unavailable.`
        : "No response. Refresh lists to try again.";
      return;
    }
    $("my-proposals").replaceChildren(...proposalList(results[0].body.proposals));
    $("awaiting-proposals").replaceChildren(...proposalList(results[1].body.proposals, true));
    $("my-count").textContent = String(results[0].body.proposals.length);
    $("awaiting-count").textContent = String(results[1].body.proposals.length);
    $("lists-status").classList.add("quiet-status");
    renderFilter();
    $("lists-status").textContent = `Lists read as ${who(ctx)}. `
      + `My proposals: ${results[0].body.proposals.length}; `
      + `awaiting my review: ${results[1].body.proposals.length}.`;
  }

  async function submitReview(event) {
    event.preventDefault();
    if (submittingReview || editing || reviewed === null || revisionHistory === null || proposalLoading) return;
    const ctx = context();
    const generation = contextGeneration;
    const accessAtSend = accessGeneration;
    const selection = proposalGeneration;
    const proposalId = reviewed.proposalId;
    const path = `/groups/${ctx.group}/proposals/${proposalId}/reviews`;
    const terms = { verdict: $("review-verdict").querySelector("input:checked").value, expectedRevision: revisionHistory.currentRevision };
    if ($("review-reason").value !== "") terms.reason = $("review-reason").value;
    const json = JSON.stringify(terms);
    const key = newKey("review");
    submittingReview = true;
    $("submit-review").disabled = true;
    $("proposal-review-status").textContent = "Submitting review…";
    const { response, body } = await call("POST", path, ctx, { json, key });
    submittingReview = false;
    $("submit-review").disabled = false;
    if (generation !== contextGeneration || selection !== proposalGeneration) return;
    if (response && response.ok && accessAtSend !== accessGeneration) return;
    recordDetails("POST", path, ctx, response, body, json, key);
    if (await recoverRevision(response, body, proposalId)) return;
    if (response && response.status === 200) {
      await loadProposal(proposalId, "Reading saved reviews…");
      refreshLists();
      return;
    }
    if (response && (response.status === 401 || response.status === 404)) {
      clearProtectedProposals(true);
      $("lists-status").textContent = `${response.status} ${body && body.code}: access lost.`;
      return;
    }
    $("proposal-review-status").textContent = response
      ? `${response.status} ${body && body.code}: ${body && body.message}`
      : "No response. The review outcome is unknown. Refresh proposal before submitting again.";
  }

  // `id` is the proposal about to be read; only a re-read of the proposal the
  // scenario review belongs to keeps that review (and its saved snapshot).
  function beginProposal(message, id = null) {
    const mine = ++proposalGeneration;
    if (proposalInflight) proposalInflight.abort();
    proposalInflight = null;
    if (id === null || reviewed === null || reviewed.proposalId !== id) resetScenario();
    proposalLoading = true;
    clearProposal();
    $("proposal-status").classList.remove("quiet-status");
    $("proposal-status").textContent = message;
    $("proposal").setAttribute("aria-busy", "true");
    updateScenarioControls();
    return mine;
  }

  function endProposal() {
    proposalLoading = false;
    $("proposal").setAttribute("aria-busy", "false");
    $("refresh-proposal").disabled = creating || $("remembered").value === "";
    updateScenarioControls();
  }

  // Read one saved proposal under the current identity. Resolves true on success.
  async function loadProposal(id, message) {
    const mine = beginProposal(message, id);
    const accessAtSend = accessGeneration;
    const controller = new AbortController();
    proposalInflight = controller;
    const ctx = context();
    const path = `/groups/${ctx.group}/proposals/${id}`;
    $("refresh-proposal").disabled = true;
    let { response, body } = await call("GET", path, ctx, { signal: controller.signal });
    // Keep the legacy read usable for existing consumers; this workspace needs
    // one authoritative revision-aware snapshot before enabling any command.
    let revisions = null;
    if (response && response.status === 200 && isProposal(body, ctx.group, id)
      && mine === proposalGeneration && accessAtSend === accessGeneration) {
      const result = await call("GET", path + "/revisions", ctx, { signal: controller.signal });
      if (result.response && result.response.status === 200
        && isRevisionHistory(result.body, ctx.group, id)) {
        revisions = result.body;
        body = revisions.proposal;
      } else {
        response = result.response;
        body = result.body;
      }
    }
    // A newer selection, open, create or context owns the view now.
    if (mine !== proposalGeneration) return false;
    proposalInflight = null;
    endProposal();
    if (response && response.ok && accessAtSend !== accessGeneration) return false;
    recordDetails("GET", path, ctx, response, body);
    $("proposal-status").textContent = "";
    // A refusal (401/404/other 4xx) or an unreadable proposal clears its protected
    // analyses. A transient failure (no response, 5xx) of a re-read of the same
    // proposal keeps the saved snapshot already shown.
    const transient = response === null || response.status >= 500;
    if (!transient && (response.status !== 200 || !isProposal(body, ctx.group, id))) {
      resetScenario();
      if (response.status === 401 || response.status === 404) {
        clearLists();
        $("lists-status").textContent = `${response.status} ${body && body.code}: access lost.`;
      }
    }
    if (response === null) {
      revisionHistory = null;
      updateScenarioControls();
      showProposalError("No response", "The read did not complete (network error). Nothing "
        + "changed by reading; select Refresh proposal or Open again.");
      return false;
    }
    if (response.status === 200 && revisions !== null) {
      const changed = revisionHistory !== null && revisionHistory.proposal.proposalId === id
        && revisionHistory.currentRevision !== revisions.currentRevision;
      if (changed) resetScenario();
      revisionHistory = revisions;
      renderProposal(body);
      reviewScenarios(body);
      $("proposal-status").classList.add("quiet-status");
      $("proposal-status").textContent = `Saved proposal ${id} read as ${ctx.subject} at `
        + `${new Date().toLocaleTimeString()}.`;
      if (body.state === "COMMITTED" && $("receipt").hidden) {
        await loadReceipt(id, mine, accessAtSend);
      }
      return mine === proposalGeneration && accessAtSend === accessGeneration;
    }
    if (response.status === 200) {
      showProposalError("Invalid response", "The service returned a proposal this page cannot "
        + "read, so nothing is shown.");
      return false;
    }
    const [heading, text] = explain(response.status, body, ctx,
      `proposal ${id} in Group ${ctx.group}`, "Refresh proposal");
    showProposalError(heading, text, response.status === 401 || response.status === 404);
    showCredentials();
    return false;
  }

  function showActiveProposal() {
    const { group } = context();
    renderRemembered();
    const active = pageRoute().name === "detail" ? activeId(group) : null;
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
    for (const id of ["create-proposal", "copy-proposal", "open-proposal", "remembered"]) $(id).disabled = on;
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
    await createDraft(checked.terms);
  }

  async function copyProposal() {
    if (creating || proposalLoading || reviewed === null
      || reviewed.author !== null || reviewed.state !== "DRAFT") return;
    // Copy only the saved immutable terms, never the independent draft form,
    // author, scenarios or receipt. The service assigns the current identity.
    const { side, securityId, quantity } = reviewed;
    await createDraft({ side, securityId, quantity });
  }

  async function createDraft(terms) {
    const accessAtSend = accessGeneration;
    setCreating(true);
    const ctx = context();
    const ctxAtSend = contextGeneration;
    const mine = beginProposal(`Creating ${terms.side} ${terms.quantity} `
      + `${terms.securityId} in Group ${ctx.group} as ${who(ctx)}…`);
    const path = `/groups/${ctx.group}/proposals`;
    const json = JSON.stringify(terms);
    // No AbortController: aborting cannot undo a draft the service may already hold.
    const { response, body } = await call("POST", path, ctx, { json, key: newKey("draft") });
    setCreating(false);
    const created = response !== null && response.status === 201
      && isProposal(body, ctx.group);
    // Remember the new ID only for the group and identity it was created under.
    if (created && ctxAtSend === contextGeneration) {
      remember(ctx.group, body.proposalId);
    }
    if (mine !== proposalGeneration || ctxAtSend !== contextGeneration) return;
    endProposal();
    if (response && response.ok && accessAtSend !== accessGeneration) return;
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
      setPage(detailUrl(ctx.group, body.proposalId));
      const result = await call("GET", path + `/${body.proposalId}/revisions`, ctx);
      if (mine !== proposalGeneration || ctxAtSend !== contextGeneration || accessAtSend !== accessGeneration) return;
      if (!result.response || result.response.status !== 200
        || !isRevisionHistory(result.body, ctx.group, body.proposalId)) {
        resetScenario();
        if (result.response && [401, 404].includes(result.response.status)) clearProtectedProposals(true);
        showProposalError("Revision read unavailable", "The draft was saved. Refresh proposal to read its current revision before acting.");
        return;
      }
      revisionHistory = result.body;
      const current = result.body.proposal;
      renderProposal(current);
      reviewScenarios(current);
      refreshLists();
      $("proposal-status").classList.add("quiet-status");
      $("proposal-status").textContent = `Proposal ${body.proposalId} saved by the service as `
        + `${ctx.subject}. No cash or shares were reserved.`;
      $("proposal-title").focus();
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
    if (response.status === 401 || response.status === 404) {
      clearProtectedProposals(true);
      $("lists-status").textContent = `${response.status} ${body && body.code}: access lost.`;
    }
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
    $("demo-tools").open = false;
    const { group } = context();
    setPage(detailUrl(group, id));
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
    $("demo-tools").open = false;
    setPage(detailUrl(group, id));
    loadProposal(id, `Loading proposal ${id} as ${who(context())}…`);
  }

  function refreshProposal() {
    const ctx = context();
    const id = activeId(ctx.group);
    if (id !== null) {
      setPage(detailUrl(ctx.group, id));
      loadProposal(id, `Refreshing proposal ${id} as ${who(ctx)}…`);
    }
  }

  // ---- scenario analysis and review (#26) ----
  //
  // Analyze posts once and follows the status URL of its own 202 (never the
  // proposal's latestScenario, which a concurrent request may have replaced).
  // The first read may be any state. Poll until READY or FAILED by status;
  // optional failure vocabulary never controls terminality.

  function option(value, text) {
    const element = document.createElement("option");
    element.value = value;
    element.textContent = text;
    return element;
  }

  function isMoney(value) { return typeof value === "string" && /^\d+\.\d{2}$/.test(value); }
  function isDate(value) { return typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value); }
  function isFraction(value) { return Number.isFinite(value) && value >= 0 && value <= 1; }
  function isText(value) { return typeof value === "string" && value.length > 0; }

  function isView(view) {
    return view !== null && typeof view === "object"
      && isMoney(view.totalValueCad) && isMoney(view.cashCad) && isFraction(view.cashWeight)
      && Array.isArray(view.holdings) && view.holdings.every((h) => h !== null
        && typeof h === "object" && isText(h.securityId)
        && Number.isSafeInteger(h.quantity) && h.quantity >= 1
        && isMoney(h.valueCad) && isFraction(h.weight))
      && Number.isFinite(view.meanDailyReturn)
      && Number.isFinite(view.volatility) && view.volatility >= 0;
  }

  function isHistoryValue(value) {
    return value !== null && typeof value === "object"
      && Number.isFinite(value.growthIndex) && value.growthIndex > 0
      && (value.rollingVolatility === null
        || (Number.isFinite(value.rollingVolatility) && value.rollingVolatility >= 0));
  }

  // A present history must be complete and agree with its source's window.
  function isHistory(history, scenario, series = ["current", "proposed"]) {
    if (history === null || typeof history !== "object" || Array.isArray(history)) return false;
    if (Object.entries(HISTORY_METHOD).some(([key, value]) => history[key] !== value)) return false;
    const { points } = history;
    if (!Array.isArray(points) || points.length !== scenario.observationCount + 1) return false;
    // Rolling values are null exactly while fewer than `rollingWindow` returns exist.
    const warmingUp = (i, v) => (v.rollingVolatility === null) === (i < history.rollingWindow);
    const valid = points.every((p, i) => p !== null && typeof p === "object" && isDate(p.date)
      && (i === 0 || p.date > points[i - 1].date)
      && series.every((name) => isHistoryValue(p[name]) && warmingUp(i, p[name])));
    if (!valid) return false;
    const [first] = points;
    return first.date === scenario.dateRange.start
      && points[points.length - 1].date === scenario.dateRange.end
      && series.map((name) => first[name]).every((v) => v.growthIndex === 100
        && v.rollingVolatility === null);
  }

  // "READY", "PENDING" (a valid non-READY scenario) or null (invalid response).
  function scenarioKind(body, id, proposalId) {
    if (body === null || typeof body !== "object" || body.scenarioId !== id
      || body.proposalId !== proposalId || !SCENARIO_STATUSES.includes(body.status)
      || !Number.isInteger(body.portfolioVersion) || body.portfolioVersion < 0
      || !isDate(body.valuationDate) || body.dateRange === null
      || typeof body.dateRange !== "object" || !isDate(body.dateRange.start)
      || !isDate(body.dateRange.end) || !isText(body.fixtureVersion)
      || !isText(body.calculationVersion) || !Number.isInteger(body.observationCount)
      || body.observationCount < 2 || body.units !== UNITS) {
      return null;
    }
    if (body.status !== "READY") {
      return body.current === null && body.proposed === null && !("history" in body)
        ? "PENDING" : null;
    }
    if (!isView(body.current) || !isView(body.proposed)) return null;
    // Absent history is a legacy READY result; present-but-malformed is invalid.
    if ("history" in body && !isHistory(body.history, body)) return null;
    return "READY";
  }

  function decimal(value) { return value.toFixed(6); }
  function percent(value) { return `${(value * 100).toFixed(2)} %`; }

  // Display rounding only: the exact saved value stays in data-value and title.
  function cell(tag, text, exact) {
    const element = document.createElement(tag);
    element.textContent = text;
    if (tag === "td") element.className = "num";
    if (exact !== undefined) {
      element.dataset.value = String(exact);
      if (typeof exact === "number") element.title = String(exact);
    }
    return element;
  }

  function header(text) {
    const element = document.createElement("th");
    element.scope = "row";
    element.textContent = text;
    return element;
  }

  function compareRow(label, current, proposed, format) {
    const row = document.createElement("tr");
    const measure = header(label);
    const qualifier = label.indexOf(" (");
    if (qualifier !== -1) {
      measure.textContent = label.slice(0, qualifier);
      const units = document.createElement("small");
      units.textContent = label.slice(qualifier);
      measure.append(units);
    }
    row.append(measure, cell("td", format(current), current),
      cell("td", format(proposed), proposed));
    return row;
  }

  // E-prime fallback: metadata derives labels, while the existing formatters
  // keep money strings, daily decimals and displayed percentages unchanged.
  function metricUnit(view, key, fallback) {
    const meta = view.metricUnits && view.metricUnits[key];
    if (!meta || !["CAD", "fraction", "decimal"].includes(meta.unit)) return fallback;
    if (meta.period === "daily") return `daily ${meta.unit}`;
    if (meta.period === "valuation-date") return `${meta.unit} at valuation date`;
    return fallback;
  }

  function metricRow(label, key, current, proposed, fallback, format, qualifier = "") {
    const a = metricUnit(current, key, fallback);
    const b = metricUnit(proposed, key, fallback);
    const units = a === b ? a : `Current: ${a}; Proposed: ${b}`;
    return compareRow(`${label} (${units}${qualifier})`, current[key], proposed[key], format);
  }

  function positionRows(view) {
    const rows = view.holdings.map((h) => {
      const row = document.createElement("tr");
      row.append(header(h.securityId), cell("td", String(h.quantity), h.quantity),
        cell("td", h.valueCad, h.valueCad), cell("td", percent(h.weight), h.weight));
      return row;
    });
    const cash = document.createElement("tr");
    cash.append(header("Cash"), cell("td", "—"), cell("td", view.cashCad, view.cashCad),
      cell("td", percent(view.cashWeight), view.cashWeight));
    const total = document.createElement("tr");
    total.append(header("Total"), cell("td", ""), cell("td", view.totalValueCad,
      view.totalValueCad), cell("td", ""));
    return [...rows, cash, total];
  }

  function provenance(body, url) {
    const history = body.history;
    const method = history === undefined
      ? "None saved: this older analysis predates saved history."
      : `${history.methodVersion}: ${history.weighting}, ${history.rebalancing} rebalancing, `
        + `${history.positions} positions, costs ${history.costs}; rolling volatility over `
        + `${history.rollingWindow} daily returns (sample, n − ${history.degreesOfFreedomAdjustment}); `
        + `growth index base ${history.growthBase}.`;
    return [
      ["Scenario", `${body.scenarioId} (read from ${url})`],
      ["Proposal", String(body.proposalId)],
      ["Valuation date", body.valuationDate],
      ["Historical window", `${body.dateRange.start} to ${body.dateRange.end}`],
      ["Observations", `${body.observationCount} daily returns`],
      ["Units", body.units],
      ["Price fixture", body.fixtureVersion],
      ["Calculation", body.calculationVersion],
      ...["current", "proposed"].map((side) => [
        `${side === "current" ? "Current" : "Proposed"} metric units`,
        [["totalValueCad", "Total value", "CAD"], ["cashCad", "Cash", "CAD"],
          ["cashWeight", "Cash weight", "fraction"],
          ["meanDailyReturn", "Mean daily return", "daily decimal"],
          ["volatility", "Volatility", "daily decimal"]]
          .map(([key, label, fallback]) => `${label}: ${metricUnit(body[side], key, fallback)}`)
          .join("; "),
      ]),
      ["History method", method],
    ];
  }

  function clearScenarioView() {
    $("scenario-view").hidden = true;
    $("scenario-error").hidden = true;
    for (const id of ["scenario-title", "scenario-state", "scenario-proposal-state",
      "scenario-version", "scenario-draft-version", "scenario-live-version",
      "scenario-freshness", "scenario-approval", "compare-date", "history-state",
      "scenario-stale-heading", "scenario-stale-text"]) {
      $(id).textContent = "";
    }
    $("scenario-freshness").classList.remove("differs");
    $("scenario-stale").hidden = true;
    for (const id of ["compare-body", "current-holdings-body", "proposed-holdings-body",
      "provenance-list"]) {
      $(id).replaceChildren();
    }
    renderCommitControls();
    window.ClearFolioHistory.clear(); // no obsolete plot survives a load, error or switch
  }

  function showScenarioError(heading, text) {
    $("scenario-error-heading").textContent = heading;
    $("scenario-error-text").textContent = text;
    const pending = / is (QUEUED|RUNNING):/.test(heading);
    $("scenario-error").classList.toggle("progress", pending);
    $("scenario-error").setAttribute("role", pending ? "status" : "alert");
    $("scenario-error").hidden = false;
  }

  function failureAction(body) {
    const detail = body && body.failure;
    const actions = {
      PROVIDER_UNAVAILABLE: "REQUEST_NEW_SCENARIO",
      PRICES_TEMPORARILY_UNAVAILABLE: "REQUEST_LATER",
      PRICE_DATA_INVALID: "NONE",
      PROPOSAL_ALREADY_COMMITTED: "NONE",
      ANALYSIS_REQUIRES_SUPPORT: "NONE",
    };
    return detail && Object.hasOwn(actions, detail.code)
      && actions[detail.code] === detail.recommendedAction ? detail.recommendedAction : null;
  }

  function currentFailure() {
    return failedScenario && currentScenarios().some((s) => s.scenarioId === failedScenario.scenarioId)
      ? failedScenario : null;
  }

  function updateScenarioControls() {
    const p = reviewed;
    const button = $("analyze");
    const failure = currentFailure();
    const retry = failureAction(failure) === "REQUEST_NEW_SCENARIO";
    button.hidden = failure !== null && !retry;
    button.classList.toggle("primary", shownScenario === null || retry);
    button.classList.toggle("secondary", shownScenario !== null && !retry);
    button.textContent = analyzing ? "Analyzing…" : retry ? "Request new scenario"
      : p !== null && p.scenarios.length ? "Analyze again" : "Analyze proposal";
    button.disabled = analyzing || committing || editing || proposalLoading || p === null || revisionHistory === null
      || p.state !== "DRAFT";
    $("scenario-select").disabled = analyzing || p === null
      || $("scenario-select").options.length < 2;
    $("refresh-scenario").disabled = analyzing || proposalLoading || p === null;
    $("save-revision").disabled = editing || analyzing || committing || proposalLoading;
    $("submit-review").disabled = submittingReview || editing || proposalLoading || revisionHistory === null
      || !currentScenarios().some((s) => s.status === "READY");
    $("analyze-note").textContent = p === null ? "Open or create a proposal to analyze it."
      : p.state === "COMMITTED" ? `Proposal ${p.proposalId} is COMMITTED, so a new analysis `
        + "is not offered. Its earlier analyses stay readable here."
        : `Analyze saves a new scenario for proposal ${p.proposalId} against the live `
          + "portfolio. It reserves nothing and does not approve the proposal.";
    renderCommitControls();
  }

  // Supersede any scenario read and clear the shown result (selection included).
  function dropShownScenario() {
    scenarioGeneration += 1;
    if (scenarioInflight) scenarioInflight.abort();
    scenarioInflight = null;
    selectedScenario = null;
    shownScenario = null;
    failedScenario = null;
    clearScenarioView();
    $("scenario-status").textContent = "";
    updateScenarioControls();
  }

  // Drop the review: a new proposal, identity or group, or a refused proposal read.
  function resetScenario() {
    reviewGeneration += 1;
    // A commit outcome belongs to the proposal it was shown with, not the next one.
    if (!committing) clearCommitOutcome();
    dropShownScenario();
    reviewed = null;
    revisionHistory = null;
    $("scenario-revision").textContent = "";
    $("scenario").setAttribute("aria-busy", "false");
    $("scenario-select").replaceChildren(option("", "Open a proposal first"));
    updateScenarioControls();
  }

  function ensureOption(id) {
    const select = $("scenario-select");
    if (![...select.options].some((o) => o.value === String(id))) {
      select.append(option(String(id), `Scenario ${id} (just requested)`));
    }
  }

  function statusUrlFor(id) {
    const summary = reviewed && reviewed.scenarios.find((s) => s.scenarioId === id);
    return summary ? summary.statusUrl : `/groups/${context().group}/scenarios/${id}`;
  }

  // List the saved analyses from a proposal read. A re-read of the same
  // proposal keeps the current selection and its shown snapshot (including the
  // scenario an Analyze returned); a newly opened proposal selects its latest
  // analysis and reads it.
  function reviewScenarios(body) {
    const same = reviewed !== null && reviewed.proposalId === body.proposalId;
    reviewed = body;
    const current = currentScenarios();
    const latest = current.length ? current[0].scenarioId : null;
    const want = same ? selectedScenario : latest;
    const options = body.scenarios.map((s) => option(String(s.scenarioId),
      `Scenario ${s.scenarioId} · ${s.status} · portfolio version ${s.portfolioVersion}`
        + (scenarioRevision(s.scenarioId) ? ` · revision ${scenarioRevision(s.scenarioId).revision}` : "")
        + (s.scenarioId === latest ? " · latest" : "")
        + (refusalFor(s.scenarioId) ? REFUSED_LABEL : "")));
    $("scenario-select").replaceChildren(option("", body.scenarios.length
      ? "Choose a saved analysis…" : "No analyses saved yet"), ...options);
    if (want !== null) ensureOption(want);
    $("scenario-select").value = want === null ? "" : String(want);
    updateScenarioControls();
    renderScenarioContext();
    if (want !== null && want !== selectedScenario) {
      loadScenario(want, statusUrlFor(want), `Loading scenario ${want} as ${who(context())}…`);
    }
  }

  // Versions and freshness compare what this page last loaded; they never
  // claim the service has not changed since.
  function renderFreshness() {
    renderCommitControls();
    if (shownScenario === null) return;
    const analyzed = shownScenario.portfolioVersion;
    const line = $("scenario-freshness");
    const caveat = " This compares what this page last loaded; the service may have changed "
      + "since, so select Refresh portfolio to check.";
    if (livePortfolio === null) {
      $("scenario-live-version").textContent = "not loaded";
      line.classList.remove("differs", "quiet-status");
      line.textContent = "The live portfolio is not loaded, so this page cannot compare "
        + "versions. Select Refresh portfolio.";
      return;
    }
    line.classList.toggle("quiet-status", livePortfolio.version === analyzed);
    const at = livePortfolio.at.toLocaleTimeString();
    $("scenario-live-version").textContent = String(livePortfolio.version);
    line.classList.toggle("differs", livePortfolio.version !== analyzed);
    line.textContent = livePortfolio.version === analyzed
      ? `The analyzed version ${analyzed} equals the live portfolio version last loaded at ${at}.`
        + caveat
      : `The live portfolio was at version ${livePortfolio.version} when last loaded at ${at}; `
        + `this analysis describes version ${analyzed}. Current shows that analyzed snapshot, `
        + "not the live portfolio." + caveat;
  }

  // ---- stale reviewed evidence (#29) ----
  //
  // A scenario whose commit the service refused as stale keeps its saved
  // figures exactly as reviewed; this label says why approval failed and what
  // a fresh approval needs. It never rewrites the scenario or its version.

  const REFUSED_LABEL = " · approval refused (stale)";
  // The one recovery path after a stale refusal, shown wherever it is explained.
  const APPROVE_AGAIN = "To approve against the current portfolio, select Analyze again, "
    + "review the new scenario, then select Apply trade: a new attempt with a new key.";

  function refusalFor(id) {
    const byScenario = refusals.get(context().group);
    return (byScenario && byScenario.get(id)) || null;
  }

  function recordRefusal(request, body) {
    if (!refusals.has(request.group)) refusals.set(request.group, new Map());
    refusals.get(request.group).set(request.scenarioId,
      { currentVersion: body.currentVersion, request });
    const entry = [...$("scenario-select").options]
      .find((o) => o.value === String(request.scenarioId));
    if (entry && !entry.textContent.endsWith(REFUSED_LABEL)) entry.textContent += REFUSED_LABEL;
    renderStale();
    renderCommitControls();
  }

  function renderStale() {
    const refusal = shownScenario === null ? null : refusalFor(shownScenario.scenarioId);
    $("scenario-stale").hidden = refusal === null;
    if (refusal === null) {
      $("scenario-stale-heading").textContent = "";
      $("scenario-stale-text").textContent = "";
      return;
    }
    const r = refusal.request;
    const draft = reviewed !== null && reviewed.state === "DRAFT";
    $("scenario-stale-heading").textContent = "Reviewed evidence kept: approval refused "
      + "(409 STALE_PORTFOLIO)";
    $("scenario-stale-text").textContent = `Scenario ${r.scenarioId} is the analysis reviewed for `
      + `the commit attempt sent with key ${r.key} and expectedVersion ${r.expectedVersion}. `
      + `The service refused it because the portfolio had moved to version `
      + `${refusal.currentVersion}. Its saved figures and provenance below are kept exactly as `
      + "reviewed; they are not updated to the live portfolio. "
      + (draft ? APPROVE_AGAIN : "The proposal's state is shown above; this analysis stays readable as history.");
  }

  function renderScenarioContext() {
    renderStale();
    renderFreshness();
    if (shownScenario === null || reviewed === null) return;
    renderScenarioRevision(shownScenario.scenarioId);
    $("scenario-proposal-state").textContent = reviewed.state;
    $("scenario-draft-version").textContent = String(reviewed.draftVersion);
    $("scenario-approval").textContent = reviewed.state === "DRAFT"
      ? `Scenario status ${shownScenario.status} is not approval: proposal `
        + `${reviewed.proposalId} stays DRAFT until its author applies it after approval.`
      : `Proposal ${reviewed.proposalId} is COMMITTED. This analysis stays readable as `
        + "history; it is not a fresh analysis.";
  }

  function renderScenarioRevision(id) {
    const revision = scenarioRevision(id);
    $("scenario-revision").textContent = !revision ? "Revision association is being refreshed."
      : revision.revision === revisionHistory.currentRevision
        ? `Current revision ${revision.revision}: ${revision.side} ${revision.quantity} ${revision.securityId}`
        : `Historical revision ${revision.revision}: ${revision.side} ${revision.quantity} ${revision.securityId}. This evidence cannot enable review or Apply for current terms.`;
  }

  function renderApplyBlocker() {
    const p = reviewed;
    const current = currentScenarios();
    const s = shownScenario;
    $("apply-blocker").textContent = !p || !revisionHistory ? "Open a proposal to inspect Apply eligibility."
      : p.state === "COMMITTED" ? "Applied. Saved evidence remains readable below."
      : !current.some((v) => v.status === "READY") ? `Analysis required for revision ${revisionHistory.currentRevision}. Explicitly request fresh analysis.`
      : p.reviewStatus === "CHANGES_REQUESTED" ? "Outstanding change request: each requesting reviewer must approve the current revision."
      : p.reviewStatus !== "APPROVED" ? "Independent approval required for the current revision."
      : !s || s.status !== "READY" || !current.some((v) => v.scenarioId === s.scenarioId)
        ? "Select a READY analysis of the current revision. Historical results cannot enable Apply."
      : livePortfolio === null ? "Refresh the Portfolio snapshot to check freshness."
      : s.portfolioVersion !== livePortfolio.version ? "Analysis uses a stale Portfolio. Analyze again; current-revision approval is retained."
      : p.author !== context().subject ? "Only the author may Apply this independently reviewed revision."
      : "Ready to Apply. Confirm the current revision and analyzed Portfolio before sending.";
  }

  function renderScenario(body, url) {
    const { current, proposed } = body;
    $("scenario-title").textContent = `Scenario ${body.scenarioId} for proposal `
      + `${body.proposalId}`;
    $("scenario-state").textContent = body.status;
    $("scenario-version").textContent = String(body.portfolioVersion);
    $("compare-date").textContent = body.valuationDate;
    $("compare-body").replaceChildren(
      metricRow("Cash", "cashCad", current, proposed, "CAD", String),
      metricRow("Total value", "totalValueCad", current, proposed, "CAD", String),
      metricRow("Mean daily return", "meanDailyReturn", current, proposed, "daily decimal", decimal),
      metricRow("Volatility", "volatility", current, proposed, "daily decimal", decimal,
        ", sample, full window"));
    $("current-holdings-body").replaceChildren(...positionRows(current));
    $("proposed-holdings-body").replaceChildren(...positionRows(proposed));
    const history = body.history;
    $("history-state").textContent = history === undefined
      ? "Historical chart unavailable for this saved analysis. The comparison table is still available."
      : "Synthetic prices · historical illustration";
    // The charts change in the same task as the tables (history-chart.js).
    if (history === undefined) window.ClearFolioHistory.clear();
    else window.ClearFolioHistory.render(history, body);
    $("provenance-list").replaceChildren(...provenance(body, url).map(([term, value]) => {
      const row = document.createElement("div");
      const dt = document.createElement("dt");
      dt.textContent = term;
      const dd = document.createElement("dd");
      dd.textContent = value;
      row.append(dt, dd);
      return row;
    }));
    renderScenarioContext();
    $("scenario-view").hidden = false;
  }

  // Read one saved scenario at `url`. Resolves true when its READY result is shown.
  async function loadScenario(id, url, message) {
    const mine = ++scenarioGeneration;
    if (scenarioInflight) scenarioInflight.abort();
    const controller = new AbortController();
    scenarioInflight = controller;
    selectedScenario = id;
    renderScenarioRevision(id);
    shownScenario = null;
    failedScenario = null;
    updateScenarioControls();
    ensureOption(id);
    $("scenario-select").value = String(id);
    clearScenarioView();
    $("scenario-status").classList.remove("quiet-status");
    $("scenario-status").textContent = message;
    $("scenario").setAttribute("aria-busy", "true");
    const ctx = context();
    const proposalId = reviewed.proposalId;
    const { response, body } = await call("GET", url, ctx, { signal: controller.signal });
    // A newer scenario, proposal or context owns the review now.
    if (mine !== scenarioGeneration) return false;
    scenarioInflight = null;
    $("scenario").setAttribute("aria-busy", "false");
    recordDetails("GET", url, ctx, response, body);
    $("scenario-status").textContent = "";
    if (response === null) {
      showScenarioError("No response", "The read did not complete (network error). Reading "
        + "changes nothing; select Refresh analyses to try again.");
      return false;
    }
    const kind = response.status === 200 ? scenarioKind(body, id, proposalId) : null;
    if (kind === "READY") {
      shownScenario = body;
      renderScenario(body, url);
      $("scenario-status").classList.add("quiet-status");
      $("scenario-status").textContent = `Saved scenario ${id} read as ${ctx.subject} at `
        + `${new Date().toLocaleTimeString()}.`;
      return true;
    }
    if (kind === "PENDING") {
      if (body.status === "FAILED") failedScenario = body;
      const later = failureAction(body) === "REQUEST_LATER" ? " Try again later." : "";
      showScenarioError(`Scenario ${id} is ${body.status}: no results to compare`,
        body.status === "FAILED"
          ? (body.failure && typeof body.failure.message === "string"
            ? body.failure.message + later : "Analysis failed. No saved comparison is available.")
          : "Analysis is processing. This page polls automatically; no portfolio assets change.");
      updateScenarioControls();
      if (body.status !== "FAILED") {
        await new Promise((resolve) => setTimeout(resolve, 250));
        if (mine === scenarioGeneration && selectedScenario === id) {
          return loadScenario(id, url, `Polling scenario ${id}…`);
        }
      }
      return false;
    }
    if (response.status === 200) {
      showScenarioError("Invalid response", "The service returned a scenario this page cannot "
        + "read (for example a malformed history), so nothing from it is shown.");
      return false;
    }
    const [heading, text] = explain(response.status, body, ctx,
      `scenario ${id} in Group ${ctx.group}`, "Refresh analyses");
    // A real 401/404 also clears the protected list of saved analyses.
    if (response.status === 401 || response.status === 404) clearProtectedProposals(true);
    showScenarioError(heading, text);
    showCredentials();
    return false;
  }

  // The 202's own status URL, once its body and Location header agree with the contract.
  function acceptedUrl(response, body, group) {
    if (!body || !Number.isSafeInteger(body.scenarioId) || body.scenarioId < 1) return null;
    const location = response.headers.get("Location");
    return body.statusUrl === `/groups/${group}/scenarios/${body.scenarioId}`
      && location === body.statusUrl ? location : null;
  }

  function analysisUncertain(heading) {
    showScenarioError(`${heading}: an analysis may have been saved`, "The service did not "
      + "confirm the outcome, so this page cannot tell whether a scenario was saved. It does "
      + "not retry automatically. Select Refresh analyses to read the proposal's saved "
      + "analyses; select Analyze again only if you want another one.");
  }

  async function analyze() {
    if (analyzing || committing || editing || proposalLoading || reviewed === null || revisionHistory === null
      || reviewed.state !== "DRAFT"
      || (currentFailure() !== null && failureAction(currentFailure()) !== "REQUEST_NEW_SCENARIO")) return;
    const proposal = reviewed;
    const revision = revisionHistory.currentRevision;
    const ctx = context();
    analyzing = true;
    // Only a new proposal, identity or group supersedes this POST's outcome; a
    // re-read of the same proposal meanwhile does not.
    const mine = reviewGeneration;
    dropShownScenario();
    $("scenario-select").value = "";
    updateScenarioControls();
    $("scenario-status").classList.remove("quiet-status");
    $("scenario-status").textContent = `Analyzing proposal ${proposal.proposalId} `
      + `(${proposal.side} ${proposal.quantity} ${proposal.securityId}) as ${who(ctx)}…`;
    $("scenario").setAttribute("aria-busy", "true");
    const path = `/groups/${ctx.group}/proposals/${proposal.proposalId}/scenarios`;
    // No AbortController: aborting cannot undo a scenario the service may have saved.
    const { response, body } = await call("POST", path, ctx,
      { json: JSON.stringify({ expectedRevision: revision }), key: newKey("analysis") });
    analyzing = false;
    updateScenarioControls();
    if (mine !== reviewGeneration) return; // another proposal or context owns the review now
    $("scenario").setAttribute("aria-busy", "false");
    recordDetails("POST", path, ctx, response, body);
    if (await recoverRevision(response, body, proposal.proposalId)) return;
    $("scenario-status").textContent = "";
    if (response === null) {
      analysisUncertain("No response");
      return;
    }
    const code = body && typeof body.code === "string" ? body.code : `HTTP ${response.status}`;
    if (response.status === 202) {
      const url = acceptedUrl(response, body, ctx.group);
      if (url === null) {
        analysisUncertain("Invalid response");
        return;
      }
      const id = body.scenarioId;
      await loadScenario(id, url, `Scenario ${id} accepted (202). Reading ${url} as `
        + `${who(ctx)}…`);
      // Re-read the proposal's summaries; the current selection is kept.
      if (mine === reviewGeneration) {
        loadProposal(proposal.proposalId, `Refreshing proposal ${proposal.proposalId} as `
          + `${who(ctx)}…`);
      }
      return;
    }
    const message = body && typeof body.message === "string" ? `${body.message} ` : "";
    const terms = `${proposal.side} ${proposal.quantity} ${proposal.securityId}`;
    if (response.status === 409 && (code === "INSUFFICIENT_CASH"
      || code === "INSUFFICIENT_SHARES")) {
      const lacking = code === "INSUFFICIENT_CASH" ? "enough cash" : "enough shares";
      showScenarioError(`409 ${code}: this draft cannot be analyzed`, `${message}The live `
        + `portfolio does not hold ${lacking} for ${terms}, so the trade cannot execute and no `
        + "scenario was saved. The draft stays saved and unchanged and nothing was reserved; "
        + "there is no valid result to review or commit unless the portfolio changes.");
      return;
    }
    if (response.status === 409 && code === "PROPOSAL_ALREADY_COMMITTED") {
      showScenarioError(`409 ${code}: the proposal is already committed`, "It was committed "
        + "after this page read it, so no new analysis was saved. Select Refresh proposal to "
        + "read its current state; its earlier analyses stay readable.");
      return;
    }
    if (response.status >= 500) {
      analysisUncertain(`${response.status} ${code}`);
      return;
    }
    const [heading, text] = explain(response.status, body, ctx,
      `proposal ${proposal.proposalId} in Group ${ctx.group}`, "Analyze proposal");
    if (response.status === 401 || response.status === 404) clearProtectedProposals(true);
    showScenarioError(heading, text);
    showCredentials();
  }

  function onScenarioChange() {
    const value = $("scenario-select").value;
    if (value === "") {
      dropShownScenario();
      $("scenario").setAttribute("aria-busy", "false");
      return;
    }
    const id = Number(value);
    loadScenario(id, statusUrlFor(id), `Loading scenario ${id} as ${who(context())}…`);
  }

  // Re-read the proposal's saved analyses, then the selected scenario itself.
  async function refreshScenarios() {
    if (reviewed === null || analyzing) return;
    const proposalId = reviewed.proposalId;
    const keep = selectedScenario;
    const ok = await loadProposal(proposalId, `Refreshing proposal ${proposalId} as `
      + `${who(context())}…`);
    if (ok && keep !== null && selectedScenario === keep && reviewed !== null
      && reviewed.proposalId === proposalId) {
      loadScenario(keep, statusUrlFor(keep), `Refreshing scenario ${keep} as `
        + `${who(context())}…`);
    }
  }

  // ---- commit and exact replay (#28) ----
  //
  // Commit sends the proposal, the shown READY scenario and the portfolio
  // version that scenario analyzed: the values actually reviewed. A portfolio
  // refresh never rewrites them, so a moved portfolio is the service's 409
  // STALE_PORTFOLIO, not a silently newer expectedVersion. Each Commit click
  // freezes one attempt (group, method, path, serialized body and a fresh
  // Idempotency-Key) before sending. Retry/replay resends exactly that frozen
  // attempt with the current profile's token, so the service rechecks
  // authorization and replays the outcome stored for the key. A lost or
  // unconfirmed response is Outcome unknown, never a confirmed failure.

  function newKey(operation = "commit") {
    const bytes = new Uint8Array(16);
    window.crypto.getRandomValues(bytes);
    return `${operation}-${Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("")}`;
  }

  // The reviewed values a new commit would send, or null when there are none.
  function commitTarget() {
    const p = reviewed;
    const s = shownScenario;
    if (p === null || s === null || p.state !== "DRAFT" || s.status !== "READY"
      || s.proposalId !== p.proposalId || revisionHistory === null
      || !currentScenarios().some((v) => v.scenarioId === s.scenarioId)) {
      return null;
    }
    return { proposalId: p.proposalId, scenarioId: s.scenarioId,
      expectedVersion: s.portfolioVersion, expectedRevision: revisionHistory.currentRevision };
  }

  function renderCommitControls() {
    renderApplyBlocker();
    const { group } = context();
    const target = commitTarget();
    const record = attempts.get(group) || null;
    $("commit-section").classList.toggle("has-attempt", record !== null);
    // An attempt whose outcome is unknown is resolved by its own exact replay,
    // never by a second attempt with a new key for the same proposal.
    const blocked = record !== null && record.unknown && target !== null
      && record.request.proposalId === target.proposalId;
    // A scenario already refused as stale would be refused again (versions only
    // grow): approval needs a fresh analysis, never a resend of the old one.
    const refused = target === null ? null : refusalFor(target.scenarioId);
    $("commit-target").hidden = target === null;
    $("commit-proposal-id").textContent = target ? String(target.proposalId) : "";
    $("commit-scenario-id").textContent = target ? String(target.scenarioId) : "";
    $("commit-expected-version").textContent = target ? String(target.expectedVersion) : "";
    const button = $("commit");
    const p = reviewed;
    const nonAuthor = p !== null && p.author !== context().subject;
    const stale = target !== null && livePortfolio !== null && target.expectedVersion !== livePortfolio.version;
    const verifiedReceipt = !$("receipt").hidden;
    const demo = (nonAuthor || stale) && target !== null && !verifiedReceipt;
    $("apply-demo").hidden = !demo;
    $("apply-demo").querySelector("summary").textContent = p?.author === null
      ? "Demo tools · test legacy Apply"
      : nonAuthor ? "Demo tools · test non-author Apply" : "Demo tools · test stale Apply";
    place("commit", demo ? "apply-demo" : "apply-main");
    button.hidden = verifiedReceipt || p?.state === "COMMITTED" || (nonAuthor && !demo);
    button.textContent = committing && !replaying ? "Applying…" : "Apply trade";
    button.disabled = committing || analyzing || editing || proposalLoading || target === null || blocked
      || refused !== null || reviewed.reviewStatus !== "APPROVED";
    $("apply-blocker").hidden = verifiedReceipt;
    const applied = verifiedReceipt || p?.state === "COMMITTED";
    place("detail-refresh-portfolio", applied ? "apply-details" : "snapshot-refresh");
    $("commit-note").textContent = blocked
      ? `The outcome of the last commit attempt for proposal ${target.proposalId} is unknown. `
        + "Select Retry/replay last commit to resolve it with the same key; a new attempt is not "
        + "offered until then."
      : refused !== null
        ? `The service refused scenario ${target.scenarioId} at expectedVersion `
          + `${target.expectedVersion} as stale (409 STALE_PORTFOLIO; the portfolio was at version `
          + `${refused.currentVersion}), so it is not offered again. ${APPROVE_AGAIN}`
      : target !== null
        ? `Commit sends scenario ${target.scenarioId} and expectedVersion `
          + `${target.expectedVersion}, exactly as reviewed. Refreshing the portfolio does not `
          + "change them: if the portfolio has moved, the service refuses with 409 "
          + "STALE_PORTFOLIO and nothing is traded."
        : p === null ? "Open a DRAFT proposal and choose a READY analysis to commit it."
          : p.state === "COMMITTED" ? `Proposal ${p.proposalId} is COMMITTED, so a new commit `
            + "is not offered. Retry/replay last commit stays available for this tab's last "
            + "attempt."
            : `Choose a READY analysis of proposal ${p.proposalId} to commit it.`;
    if (p && p.author !== null && p.author !== context().subject) {
      $("commit-note").textContent = "Only the author may Apply. A non-author attempt returns 403. "
        + $("commit-note").textContent;
    }
    const replay = $("replay-commit");
    replay.textContent = committing && replaying ? "Replaying…" : "Retry/replay last commit";
    replay.disabled = committing || analyzing || record === null;
    place("replay-commit", record?.unknown ? "replay-recovery" : "replay-request");
    $("apply-details").hidden = !applied && target === null && record === null;
    $("attempt-list").hidden = record === null;
    if (record === null) {
      $("attempt-note").textContent = `No commit attempted in Group ${group} from this tab.`;
      for (const id of ["attempt-request", "attempt-body", "attempt-key"]) $(id).textContent = "";
      return;
    }
    const r = record.request;
    $("attempt-request").textContent = `${r.method} ${r.path} (proposal ${r.proposalId}, `
      + `scenario ${r.scenarioId}, expectedVersion ${r.expectedVersion})`;
    $("attempt-body").textContent = r.json;
    $("attempt-key").textContent = r.key;
    $("attempt-note").textContent = "Retry/replay last commit resends this frozen attempt: the "
      + "same method, path, body bytes and key, whatever is selected now, with the current "
      + "profile's token. The service checks current membership and authorship again; if it already stored an "
      + "outcome for this key it returns that outcome and does not trade again.";
  }

  function clearCommitOutcome() {
    $("commit-status").classList.remove("quiet-status");
    $("commit-status").textContent = "";
    $("commit-error").hidden = true;
    $("commit-unknown").hidden = true;
    $("receipt").hidden = true;
    for (const id of ["commit-error-heading", "commit-error-text", "commit-unknown-text",
      "receipt-transaction", "receipt-proposal", "receipt-version", "receipt-cash",
      "receipt-note"]) {
      $(id).textContent = "";
    }
    $("receipt-holdings-body").replaceChildren();
  }

  function showCommitError(heading, text) {
    $("commit-error-heading").textContent = heading;
    $("commit-error-text").textContent = text;
    $("commit-error").hidden = false;
  }

  function showUnknown(reason) {
    $("commit-unknown-heading").textContent = `Outcome unknown (${reason})`;
    $("commit-unknown-text").textContent = "The service did not confirm this commit, so this "
      + "page cannot tell whether the trade was applied. This is not a confirmed failure, and "
      + "the page does not retry automatically. Select Retry/replay last commit to resend the "
      + "same request with the same Idempotency-Key: if the service applied it, it returns the "
      + "saved receipt without trading again.";
    $("commit-unknown").hidden = false;
  }

  function isCommitResult(body, request) {
    return body !== null && typeof body === "object"
      && Number.isSafeInteger(body.transactionId) && body.transactionId > 0
      && body.proposalId === request.proposalId
      && Number.isInteger(body.portfolioVersion) && body.portfolioVersion >= 0
      && isMoney(body.cashCad) && Array.isArray(body.holdings)
      && body.holdings.every((h) => h !== null && typeof h === "object"
        && isText(h.securityId) && Number.isSafeInteger(h.quantity) && h.quantity >= 1);
  }

  async function loadReceipt(id, generation, access) {
    const ctx = context();
    const { response, body } = await call("GET", `/groups/${ctx.group}/proposals/${id}/receipt`, ctx);
    if (generation !== proposalGeneration || access !== accessGeneration) return;
    if (response && response.status === 200 && body && isCommitResult(body.receipt, { proposalId: id })
      && currentScenarios().some((s) => s.scenarioId === body.scenarioId)) {
      showReceipt(body.receipt);
      // Show the evidence actually used by Apply, even if a newer attempt failed.
      if (selectedScenario !== body.scenarioId) {
        loadScenario(body.scenarioId, statusUrlFor(body.scenarioId), "Loading applied scenario evidence…");
      }
    } else if (response && response.status === 401) {
      clearProtectedProposals(true);
    } else {
      $("commit-status").textContent = "Saved receipt unavailable. Refresh proposal to try reading it again. No command was sent.";
    }
  }

  function showReceipt(body, replay = false) {
    $("receipt-title").textContent = `Commit receipt: transaction ${body.transactionId}`;
    $("receipt-transaction").textContent = String(body.transactionId);
    $("receipt-proposal").textContent = String(body.proposalId);
    $("receipt-version").textContent = String(body.portfolioVersion);
    $("receipt-cash").textContent = `CAD ${body.cashCad}`;
    const rows = body.holdings.map((h) => {
      const row = document.createElement("tr");
      row.append(header(h.securityId), cell("td", String(h.quantity)));
      return row;
    });
    $("receipt-holdings-body").replaceChildren(...rows);
    $("receipt-holdings").hidden = rows.length === 0;
    $("receipt-no-holdings").hidden = rows.length !== 0;
    $("receipt-note").textContent = (replay ? "Replay returned the saved receipt. " : "")
      + "Cash and holdings reflect the trade at the version shown.";
    $("receipt").hidden = false;
    renderCommitControls();
  }

  // Business conflicts (409) are outcomes the service stored for the key.
  function conflictText(code, body, request) {
    const sent = `scenario ${request.scenarioId} at expectedVersion ${request.expectedVersion}`;
    switch (code) {
      case "CHANGES_REQUESTED":
        return ["changes requested", "Resolve every outstanding change request with the reviewers."];
      case "APPROVAL_REQUIRED":
        return ["approval required", "Ask another Writer to independently review this proposal."];
      case "STALE_PORTFOLIO":
        return ["the portfolio changed after this review", `The service's portfolio is at `
          + `version ${body.currentVersion}; this attempt sent the reviewed ${sent}. The reviewed `
          + "values are kept as they were, and the reviewed analysis stays shown above, labelled "
          + `as refused. ${APPROVE_AGAIN}`];
      case "STALE_SCENARIO":
        return ["the scenario was analyzed at another version", `This attempt sent ${sent}, `
          + "but that scenario describes a different portfolio version. Analyze again and "
          + "review the new scenario before a new commit."];
      case "SCENARIO_MISMATCH":
        return ["the scenario does not belong to this proposal", `This attempt sent ${sent}.`];
      case "SCENARIO_NOT_READY":
        return ["the scenario has no READY result", `This attempt sent ${sent}.`];
      case "INSUFFICIENT_CASH":
      case "INSUFFICIENT_SHARES":
        return ["the trade cannot execute", `The live portfolio does not hold enough `
          + `${code === "INSUFFICIENT_CASH" ? "cash" : "shares"} for proposal `
          + `${request.proposalId}.`];
      case "PROPOSAL_ALREADY_COMMITTED":
        return ["the proposal is already committed", "Select Refresh proposal to read its "
          + "current state."];
      default:
        return ["commit refused", ""];
    }
  }

  // Send one frozen attempt; `replay` marks the Retry/replay control.
  async function sendCommit(request, replay) {
    committing = true;
    replaying = replay;
    const ctx = context();
    const mine = contextGeneration;
    // The proposal and scenario selection this outcome would be shown beside.
    const review = reviewGeneration;
    const scenario = selectedScenario;
    clearCommitOutcome();
    updateScenarioControls();
    $("commit-section").setAttribute("aria-busy", "true");
    $("commit-status").textContent = `${replay ? "Replaying the last commit of" : "Committing"} `
      + `proposal ${request.proposalId} (scenario ${request.scenarioId}, expectedVersion `
      + `${request.expectedVersion}) as ${who(ctx)}…`;
    // No AbortController: aborting cannot undo a trade the service may have applied.
    const { response, body } = await call(request.method, request.path, ctx,
      { json: request.json, key: request.key });
    committing = false;
    replaying = false;
    const record = attempts.get(request.group);
    const current = record !== undefined && record.request === request;
    const status = response === null ? null : response.status;
    const valid = status === 201 && isCommitResult(body, request);
    if (mine !== contextGeneration || review !== reviewGeneration
      || scenario !== selectedScenario) {
      // A newer identity, group, proposal or scenario selection owns the page:
      // show nothing from this one (no receipt, error, status or details). Its
      // outcome was never shown, so it stays unresolved until replayed.
      if (current) record.unknown = true;
      if (mine === contextGeneration) clearCommitOutcome();
      $("commit-section").setAttribute("aria-busy", "false");
      updateScenarioControls();
      return;
    }
    if (current) {
      if (response === null || status >= 500 || (status >= 200 && status < 300 && !valid)) {
        record.unknown = true;
      } else if (valid || status === 409) {
        record.unknown = false;
      }
    }
    $("commit-section").setAttribute("aria-busy", "false");
    updateScenarioControls();
    recordDetails(request.method, request.path, ctx, response, body, request.json, request.key);
    $("commit-status").textContent = "";
    if (response === null) {
      showUnknown("no response");
      return;
    }
    const code = body && typeof body.code === "string" ? body.code : `HTTP ${status}`;
    if (valid) {
      showReceipt(body, replay);
      $("commit-status").classList.add("quiet-status");
      $("commit-status").textContent = `${replay ? "Replay returned" : "Committed:"} transaction `
        + `${body.transactionId} as ${ctx.subject}. The live portfolio and proposal above are `
        + "read again from the service.";
      refreshPortfolio();
      if (reviewed !== null && reviewed.proposalId === request.proposalId) {
        loadProposal(request.proposalId, `Refreshing proposal ${request.proposalId} as `
          + `${who(ctx)}…`);
      }
      return;
    }
    if (status >= 200 && status < 300) {
      showUnknown("invalid response");
      return;
    }
    if (status >= 500) {
      showUnknown(`${status} ${code}`);
      return;
    }
    const message = body && typeof body.message === "string" ? `${body.message} ` : "";
    if (status === 409 && code === "IDEMPOTENCY_KEY_REUSED") {
      showCommitError(`409 ${code}: the key belongs to a different request`, `${message}The `
        + "service already holds this key for another request, so nothing was traded.");
      return;
    }
    if (status === 409) {
      if (await recoverRevision(response, body, request.proposalId)) return;
      if (code === "STALE_PORTFOLIO" && Number.isInteger(body.currentVersion)) {
        recordRefusal(request, body);
      }
      const [summary, detail] = conflictText(code, body, request);
      showCommitError(`409 ${code}: ${summary}`, `${message}${detail} Nothing was traded. `
        + "The service stored this refusal for the key, so Retry/replay last commit returns it "
        + "unchanged.");
      return;
    }
    if (status === 403) {
      showCommitError(`403 ${code}: author required`, `${who(ctx)} is not the author of proposal `
        + `${request.proposalId} in Group ${request.group}, so the service refused Apply before `
        + "reading the request. Nothing was traded and the key was not used. Choose the author "
        + "profile, then select Retry/replay last commit or Commit proposal.");
      return;
    }
    const [heading, text] = explain(status, body, ctx,
      `proposal ${request.proposalId} in Group ${request.group}`, "Retry/replay last commit");
    if (status === 401 || status === 404) {
      // An access failure clears every protected view of this group.
      clearLists();
      resetScenario();
      clearProposal();
      clearPortfolio();
      livePortfolio = null;
      $("portfolio-status").textContent = "Not shown after the refused commit. Select Refresh "
        + `portfolio to read it again as ${who(ctx)}.`;
    }
    showCommitError(heading, text);
    showCredentials();
  }

  function commitProposal() {
    const target = commitTarget();
    if (committing || analyzing || editing || proposalLoading || target === null
      || reviewed.reviewStatus !== "APPROVED") return;
    const { group } = context();
    const prior = attempts.get(group);
    if (prior && prior.unknown && prior.request.proposalId === target.proposalId) return;
    if (!window.confirm(`Apply revision ${target.expectedRevision}: ${reviewed.side} ${reviewed.quantity} ${reviewed.securityId}?\nScenario ${target.scenarioId}, Portfolio version ${target.expectedVersion}. This updates the shared ledger.`)) return;
    // Freeze everything that identifies the request before it is sent.
    const request = Object.freeze({
      group,
      method: "POST",
      path: `/groups/${group}/proposals/${target.proposalId}/commit`,
      json: JSON.stringify({ scenarioId: target.scenarioId,
        expectedVersion: target.expectedVersion, expectedRevision: target.expectedRevision }),
      key: newKey(),
      ...target,
    });
    attempts.set(group, { request, unknown: false });
    sendCommit(request, false);
  }

  function replayCommit() {
    const record = attempts.get(context().group);
    if (committing || analyzing || record === undefined) return;
    sendCommit(record.request, true);
  }

  function onContextChange() {
    const ctx = context();
    const route = pageRoute();
    if (browsingDetails && route.group !== ctx.group) {
      const active = activeId(ctx.group);
      setPage(active === null ? "/proposals" : detailUrl(ctx.group, active));
    }
    if (location.pathname === "/") history.replaceState(null, "", "/portfolio");
    renderPage();
    contextGeneration += 1;
    accessGeneration += 1;
    clearLists();
    session.set("clearfolio.group", ctx.group);
    session.set("clearfolio.subject", ctx.subject);
    // A new identity or group never inherits the previous context's analyses
    // or commit outcome (its frozen attempt stays, bound to its own group).
    clearCommitOutcome();
    $("commit-section").setAttribute("aria-busy", "false");
    resetScenario();
    clearDetails();
    refreshPortfolio();
    showActiveProposal();
    refreshLists();
  }

  async function start() {
    const destinations = {
      "nav-portfolio": "portfolio-heading", "nav-proposals": "lists-heading",
      "new-proposal": "proposal-heading", "cancel-proposal": "lists-heading",
      "back-proposals": "lists-heading", "receipt-portfolio": "portfolio-heading",
    };
    for (const [id, heading] of Object.entries(destinations)) {
      $(id).addEventListener("click", (event) => {
        if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        browsingDetails = false;
        if (id === "cancel-proposal") {
          $("draft-form").reset();
          for (const field of ["side", "security", "quantity"]) setFieldError(field, null);
        }
        setPage($(id).getAttribute("href"));
        $("demo-tools").open = false;
        if (id !== "new-proposal" && id !== "cancel-proposal") openPage();
        $(heading).focus();
      });
    }
    window.addEventListener("popstate", openPage);
    for (const filter of ["author", "awaiting"]) {
      $(`filter-${filter}`).addEventListener("click", () => setPage(proposalsUrl(filter)));
    }
    $("sign-in-form").addEventListener("submit", signIn);
    $("sign-out").addEventListener("click", signOut);
    $("group").addEventListener("change", () => {
      $("demo-tools").open = false;
      onContextChange();
    });
    document.addEventListener("pointerdown", (event) => {
      if (!$("demo-tools").contains(event.target)) $("demo-tools").open = false;
    });
    $("demo-tools").addEventListener("keydown", (event) => {
      if (event.key === "Escape" && $("demo-tools").open) {
        $("demo-tools").open = false;
        $("demo-tools").querySelector("summary").focus();
      }
    });
    $("profile").addEventListener("change", onContextChange);
    $("refresh-portfolio").addEventListener("click", refreshPortfolio);
    $("detail-refresh-portfolio").addEventListener("click", refreshPortfolio);
    $("context").addEventListener("submit", (event) => event.preventDefault());
    $("draft-form").addEventListener("submit", createProposal);
    $("copy-proposal").addEventListener("click", copyProposal);
    for (const field of ["side", "security", "quantity"]) {
      $(field).addEventListener("input", () => {
        if ($(field).getAttribute("aria-invalid") === "true") checkDraft();
      });
    }
    $("open-form").addEventListener("submit", openProposal);
    $("remembered").addEventListener("change", onRememberedChange);
    $("refresh-proposal").addEventListener("click", () => {
      $("demo-tools").open = false;
      refreshProposal();
    });
    $("refresh-lists").addEventListener("click", () => {
      $("demo-tools").open = false;
      refreshLists();
    });
    $("review-form").addEventListener("submit", submitReview);
    $("edit-form").addEventListener("submit", saveRevision);
    $("edit-proposal").addEventListener("click", () => {
      if ($("edit-proposal").getAttribute("aria-expanded") === "true") {
        $("cancel-revision").click();
        return;
      }
      $("edit-form").hidden = false;
      $("edit-proposal").setAttribute("aria-expanded", "true");
      $("edit-side").focus();
    });
    $("cancel-revision").addEventListener("click", () => {
      if (editing || !reviewed) return;
      $("edit-side").value = reviewed.side;
      $("edit-security").value = reviewed.securityId;
      $("edit-quantity").value = String(reviewed.quantity);
      $("edit-form").hidden = true;
      $("edit-proposal").setAttribute("aria-expanded", "false");
      $("edit-proposal").focus();
    });
    $("review-verdict").addEventListener("change", () => {
      $("review-reason").required = $("review-verdict").querySelector("input:checked").value === "REQUEST_CHANGES";
    });
    $("analyze").addEventListener("click", analyze);
    $("scenario-select").addEventListener("change", onScenarioChange);
    $("refresh-scenario").addEventListener("click", refreshScenarios);
    $("commit").addEventListener("click", commitProposal);
    $("replay-commit").addEventListener("click", replayCommit);
    await loadProfiles();
  }

  start();
})();
