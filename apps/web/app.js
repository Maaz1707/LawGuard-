const state = { annotationOffset: 0, currentAnnotation: null };

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}
function setMessage(id, text, kind = "") { const node = document.getElementById(id); node.textContent = text; node.className = `message ${kind}`; }
async function api(path, options = {}) {
  const response = await fetch(path, { ...options, headers: { "Content-Type": "application/json", ...(options.headers || {}) } });
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.detail || `Request failed (${response.status})`);
  return payload;
}

document.querySelectorAll(".nav-button").forEach((button) => button.addEventListener("click", () => {
  document.querySelectorAll(".nav-button").forEach((item) => item.classList.remove("active"));
  document.querySelectorAll(".tab-panel").forEach((item) => item.classList.remove("active"));
  button.classList.add("active"); document.getElementById(`tab-${button.dataset.tab}`).classList.add("active");
}));

async function loadStatus() {
  try {
    const status = await api("/v1/system/status");
    document.getElementById("system-status").replaceChildren(
      element("span", "pill good", "IPC model ready"),
      element("span", "pill warn", "BNS mappings are candidates"),
      element("span", "pill neutral", `${status.active_qualified_reviewers} active reviewers`),
    );
    document.getElementById("reviewer-gate").classList.toggle("hidden", status.active_qualified_reviewers > 0);
  } catch (error) { document.getElementById("system-status").replaceChildren(element("span", "pill bad", error.message)); }
}

function renderIPC(items) {
  const container = document.getElementById("ipc-results"); container.replaceChildren();
  if (!items.length) return container.append(element("p", "meta", "No IPC label crossed its frozen Phase 1 threshold."));
  items.forEach((item) => {
    const row = element("div", "result-item"); row.append(element("strong", "", item.ipc_label));
    row.append(element("div", "meta", `Calibrated probability ${(item.calibrated_probability * 100).toFixed(1)}% · ${item.uncertainty_state}`));
    const tags = element("div", "tag-row"); item.evidence.forEach((evidence) => tags.append(element("span", "tag", `${evidence.term} (${evidence.contribution.toFixed(3)})`)));
    row.append(tags); container.append(row);
  });
}
function renderBNS(items) {
  const container = document.getElementById("bns-results"); container.replaceChildren();
  if (!items.length) return container.append(element("p", "meta", "No correspondence candidate is available for the predicted labels."));
  items.forEach((item) => {
    const row = element("div", "result-item"); row.append(element("strong", "", `BNS ${item.bns_section} ← IPC ${item.ipc_section}`));
    row.append(element("div", "meta", `${item.mapping_relationship} · ${item.human_review_status} · candidate only`));
    row.append(element("p", "meta", item.relevant_changes)); container.append(row);
  });
}
function renderList(containerId, items, emptyText) {
  const container = document.getElementById(containerId); container.replaceChildren();
  if (!items.length) return container.append(element("p", "meta", emptyText));
  const list = element("ul", "clean"); items.forEach((item) => list.append(element("li", "", typeof item === "string" ? item : JSON.stringify(item)))); container.append(list);
}

document.getElementById("analysis-form").addEventListener("submit", async (event) => {
  event.preventDefault(); setMessage("analysis-message", "Running the frozen IPC model and uncertainty pipeline…");
  try {
    const payload = await api("/v1/analyze", { method: "POST", body: JSON.stringify({ narrative: document.getElementById("narrative").value, event_date: document.getElementById("event-date").value || null }) });
    renderIPC(payload.ipc_model_predictions); renderBNS(payload.candidate_bns_mappings);
    renderList("reviewed-results", payload.legally_reviewed_bns_recommendations, "None. Unreviewed mappings cannot appear here.");
    renderList("uncertainty-results", [...payload.missing_information, ...payload.clarification_questions], "No additional item was generated.");
    document.getElementById("analysis-results").classList.remove("hidden");
    setMessage("analysis-message", `Analysis complete. ${payload.privacy.finding_count} privacy finding(s) redacted before inference.`, "success");
  } catch (error) { setMessage("analysis-message", error.message, "error"); }
});

async function loadMappingHistory() {
  try {
    const payload = await api("/v1/reviews/mappings?limit=100"); const container = document.getElementById("mapping-history"); container.replaceChildren();
    if (!payload.reviews.length) return container.append(element("p", "meta", "No human mapping review has been recorded."));
    const table = element("table"); const head = element("tr"); ["IPC", "BNS", "Status", "Reviewer", "Timestamp"].forEach((value) => head.append(element("th", "", value)));
    const thead = element("thead"); thead.append(head); table.append(thead); const body = element("tbody");
    payload.reviews.forEach((review) => { const row = element("tr"); [review.ipc_section, review.bns_section, review.status, review.reviewer_id, review.reviewed_at].forEach((value) => row.append(element("td", "", value))); body.append(row); });
    table.append(body); container.append(table);
  } catch (error) { setMessage("mapping-message", error.message, "error"); }
}
async function loadMappingQueue() {
  try {
    const payload = await api("/v1/mappings/candidates?offset=0&limit=25"); const container = document.getElementById("mapping-queue"); container.replaceChildren();
    const table = element("table"); const head = element("tr"); ["IPC", "BNS", "Relationship", "Human status", "Action"].forEach((value) => head.append(element("th", "", value)));
    const thead = element("thead"); thead.append(head); table.append(thead); const body = element("tbody");
    payload.records.forEach((candidate) => {
      const row = element("tr"); row.append(element("td", "", candidate.ipc_section)); row.append(element("td", "", candidate.bns_section)); row.append(element("td", "", candidate.mapping_relationship));
      row.append(element("td", "", candidate.latest_human_review ? candidate.latest_human_review.status : "unreviewed"));
      const action = element("td"); const button = element("button", "secondary", "Review");
      button.addEventListener("click", () => { document.getElementById("mapping-ipc").value = candidate.ipc_section; document.getElementById("mapping-bns").value = candidate.bns_section; document.getElementById("mapping-source").value = candidate.source_reference; document.getElementById("mapping-reviewer").focus(); });
      action.append(button); row.append(action); body.append(row);
    });
    table.append(body); container.append(table);
  } catch (error) { setMessage("mapping-message", error.message, "error"); }
}
document.getElementById("mapping-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = { reviewer_id: document.getElementById("mapping-reviewer").value, ipc_section: document.getElementById("mapping-ipc").value.toUpperCase(), bns_section: document.getElementById("mapping-bns").value.toUpperCase(), status: document.getElementById("mapping-status").value, evidence_reference: document.getElementById("mapping-source").value, notes: document.getElementById("mapping-notes").value };
  try { await api("/v1/reviews/mappings", { method: "POST", body: JSON.stringify(payload) }); setMessage("mapping-message", "Review event recorded.", "success"); await loadMappingHistory(); await loadMappingQueue(); }
  catch (error) { setMessage("mapping-message", error.message, "error"); }
});

function lines(id) { return document.getElementById(id).value.split("\n").map((value) => value.trim()).filter(Boolean); }
async function loadAnnotation() {
  try {
    const payload = await api(`/v1/annotations/candidates?offset=${state.annotationOffset}&limit=1`);
    if (!payload.records.length) { state.annotationOffset = Math.max(0, payload.total - 1); return loadAnnotation(); }
    const item = payload.records[0]; state.currentAnnotation = item; document.getElementById("annotation-position").textContent = `${state.annotationOffset + 1} of ${payload.total}`;
    document.getElementById("annotation-id").textContent = item.record_id; document.getElementById("annotation-narrative").textContent = item.narrative;
    const tags = document.getElementById("annotation-labels"); tags.replaceChildren(); item.original_ipc_labels.forEach((label) => tags.append(element("span", "tag", label)));
    setMessage("annotation-message", item.latest_review ? `Latest status: ${item.latest_review.status}` : "Unreviewed candidate.");
  } catch (error) { setMessage("annotation-message", error.message, "error"); }
}
document.getElementById("annotation-prev").addEventListener("click", () => { state.annotationOffset = Math.max(0, state.annotationOffset - 1); loadAnnotation(); });
document.getElementById("annotation-next").addEventListener("click", () => { state.annotationOffset += 1; loadAnnotation(); });
document.getElementById("annotation-form").addEventListener("submit", async (event) => {
  event.preventDefault(); if (!state.currentAnnotation) return;
  const payload = { record_id: state.currentAnnotation.record_id, reviewer_id: document.getElementById("annotation-reviewer").value, status: document.getElementById("annotation-status").value, statutory_conditions: lines("annotation-conditions"), missing_information: lines("annotation-missing"), clarification_questions: lines("annotation-questions"), contradictions: lines("annotation-contradictions"), candidate_bns_decisions: {}, source_references: state.currentAnnotation.source_references, notes: document.getElementById("annotation-notes").value };
  try { await api("/v1/annotations/review", { method: "POST", body: JSON.stringify(payload) }); setMessage("annotation-message", "Annotation review recorded.", "success"); }
  catch (error) { setMessage("annotation-message", error.message, "error"); }
});

loadStatus(); loadMappingHistory(); loadMappingQueue(); loadAnnotation();
