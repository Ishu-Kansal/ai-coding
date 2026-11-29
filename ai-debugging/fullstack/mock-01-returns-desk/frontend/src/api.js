// Base path for all API calls. Relative, so requests go to the same origin as the page.
const BASE = "/api";

// Builds the JSON request headers. X-Agent carries the acting agent's name, which the
// backend uses to record who performed a write.
function jsonHeaders(agent) {
  return { "Content-Type": "application/json", "X-Agent": agent };
}

// Reads the JSON body of a response. Returns the parsed body when the HTTP status is OK,
// otherwise throws an Error with the backend's "error" message (or a generic one).
async function handle(response) {
  const body = await response.json();
  if (!response.ok) {
    throw new Error(body.error || "Request failed");
  }
  return body;
}

// GET /api/returns/ with optional filters, sort and pagination. Empty filter values are
// left out of the query string so the backend applies no filter for them.
// Defaults: newest first, 4 per page, starting at the first row.
export async function fetchReturns({ status, reason, q, sort = "newest", limit = 4, offset = 0 }) {
  const params = new URLSearchParams({ sort, limit, offset });
  if (status) params.set("status", status);
  if (reason) params.set("reason", reason);
  if (q) params.set("q", q);
  return handle(await fetch(`${BASE}/returns/?${params}`));
}

// GET /api/returns/summary/ with an optional reason filter. Returns the backend's
// summary payload. Not called from the components in this folder.
export async function fetchSummary(reason) {
  const params = new URLSearchParams();
  if (reason) params.set("reason", reason);
  return handle(await fetch(`${BASE}/returns/summary/?${params}`));
}

// POST /api/returns/ to create a return. payload is the new return's fields, and agent
// is recorded as the actor. Resolves to the created return, or throws on error.
export async function createReturn(payload, agent) {
  return handle(
    await fetch(`${BASE}/returns/`, {
      method: "POST",
      headers: jsonHeaders(agent),
      body: JSON.stringify(payload),
    })
  );
}

// POST /api/returns/<id>/items/ to add an item to an existing return. Resolves to the
// backend's response, or throws on error. Not called from the components in this folder.
export async function addItem(returnId, item, agent) {
  return handle(
    await fetch(`${BASE}/returns/${returnId}/items/`, {
      method: "POST",
      headers: jsonHeaders(agent),
      body: JSON.stringify(item),
    })
  );
}

// POST /api/returns/<id>/transition/ to move a return to a new status (`to`).
// Resolves to the backend's response, or throws with the backend's reason on error.
// Not called from the components in this folder.
export async function transitionReturn(returnId, to, agent) {
  return handle(
    await fetch(`${BASE}/returns/${returnId}/transition/`, {
      method: "POST",
      headers: jsonHeaders(agent),
      body: JSON.stringify({ to }),
    })
  );
}
