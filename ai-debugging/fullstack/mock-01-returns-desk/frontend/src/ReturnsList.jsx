import { useEffect, useState } from "react";
import { fetchReturns } from "./api";

// Options for the status dropdown. The empty string means "no status filter" and is
// shown as "active statuses".
const STATUSES = ["", "requested", "approved", "received", "refunded", "rejected", "cancelled"];
// Options for the reason dropdown. Empty string means "no reason filter".
const REASONS = ["", "damaged", "wrong_item", "not_needed", "other"];
// Sort options as [value sent to the API, label shown to the user].
const SORTS = [
  ["newest", "Newest first"],
  ["oldest", "Oldest first"],
  ["refund_desc", "Highest refund"],
];
// Number of returns per page. Used for both the request limit and the page-step math.
const PAGE_SIZE = 4;

// Converts an integer amount in cents to a dollar string, e.g. 1234 -> "$12.34".
function formatCents(cents) {
  return `$${(cents / 100).toFixed(2)}`;
}

// Searchable, filterable, paginated list of returns. Owns its filter state, the current
// page offset, the last fetched page, and any load error. Fetches from the backend
// whenever the filters or the offset change.
export default function ReturnsList() {
  // Current filter values. Passed to the API as query parameters.
  const [filters, setFilters] = useState({ status: "", reason: "", q: "", sort: "newest" });
  // Index of the first row on the current page (0, PAGE_SIZE, 2*PAGE_SIZE, ...).
  const [offset, setOffset] = useState(0);
  // Last successful response: the page of results, the total match count, and whether
  // another page exists after this one.
  const [data, setData] = useState({ results: [], total: 0, has_more: false });
  // Error message from the last failed fetch; empty string when the last fetch worked.
  const [error, setError] = useState("");

  // Fetches the current page whenever the filters or offset change (and once on mount).
  // On success, replaces the displayed page and clears any error. On failure, shows the
  // error text and leaves the previously displayed page in place.
  useEffect(() => {
    fetchReturns({ ...filters, limit: PAGE_SIZE, offset })
      .then((body) => {
        setData(body);
        setError("");
      })
      .catch((err) => setError(err.message));
  }, [filters, offset]);

  // Changes one filter and resets to the first page, since the result set changes.
  // Used by the status, reason, search and sort controls.
  function updateFilter(name, value) {
    setFilters((current) => ({ ...current, [name]: value }));
    setOffset(0);
  }

  // Layout: heading, filter controls (status, reason, search text, sort), the error
  // line when set, the list of returns, and the Previous/Next pager with a count.
  return (
    <section>
      <h2>Returns</h2>
      <div className="filters">
        {/* Status dropdown. */}
        <select value={filters.status} onChange={(e) => updateFilter("status", e.target.value)}>
          {STATUSES.map((status) => (
            <option key={status} value={status}>
              {status || "active statuses"}
            </option>
          ))}
        </select>
        {/* Reason dropdown. */}
        <select value={filters.reason} onChange={(e) => updateFilter("reason", e.target.value)}>
          {REASONS.map((reason) => (
            <option key={reason} value={reason}>
              {reason || "any reason"}
            </option>
          ))}
        </select>
        {/* Free-text search across customer, order number and note (matched by the backend). */}
        <input
          placeholder="search customer, order or note"
          value={filters.q}
          onChange={(e) => updateFilter("q", e.target.value)}
        />
        {/* Sort dropdown. */}
        <select value={filters.sort} onChange={(e) => updateFilter("sort", e.target.value)}>
          {SORTS.map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </div>
      {error && <p className="error">{error}</p>}
      {/* One row per return on the current page: order number, customer, status, and the
          refund total formatted as dollars. */}
      <ul>
        {data.results.map((ret) => (
          <li key={ret.id}>
            <strong>{ret.order_number}</strong> {ret.customer} · {ret.status} ·{" "}
            {formatCents(ret.refund_total_cents)}
          </li>
        ))}
      </ul>
      <div className="pager">
        {/* Previous is disabled on the first page. Going back never drops below 0. */}
        <button disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}>
          Previous
        </button>
        {/* Shows the total match count and the 1-based position of the first row on this page. */}
        <span>
          {data.total} returns, showing from {offset + 1}
        </span>
        {/* Next is enabled only when the backend reports more results after this page. */}
        <button disabled={!data.has_more} onClick={() => setOffset(offset + PAGE_SIZE)}>
          Next
        </button>
      </div>
    </section>
  );
}
