import { useState } from "react";
import ReturnsList from "./ReturnsList";
import { createReturn } from "./api";

// Root component of the Returns Desk UI. Holds the "log a return" form state and
// the "acting as" agent name, then renders the list of returns below the form.
export default function App() {
  // Agent name sent to the backend in the X-Agent header with every write.
  const [agent, setAgent] = useState("priya");
  // Controlled inputs for the new-return form.
  const [customer, setCustomer] = useState("");
  const [orderNumber, setOrderNumber] = useState("");
  // Feedback line shown under the form: success text or the server's error message.
  const [message, setMessage] = useState("");

  // Submit handler for the form. Business logic: POSTs a new return for the given
  // customer and order number, on success shows "Logged return #<id>" and clears the
  // form. On failure (network error or backend error) shows the error message and
  // keeps the typed values so the user can correct them.
  async function handleCreate(event) {
    // Stop the browser's default full-page form submission.
    event.preventDefault();
    try {
      const created = await createReturn({ customer, order_number: orderNumber }, agent);
      setMessage(`Logged return #${created.id}`);
      setCustomer("");
      setOrderNumber("");
    } catch (err) {
      setMessage(err.message);
    }
  }

  // Layout: heading, "Acting as" agent input, the create form, the status message
  // (only when non-empty), and the returns list.
  return (
    <main>
      <h1>Returns Desk</h1>
      <label>
        Acting as
        {/* Changing this value changes which agent name is sent with future writes. */}
        <input value={agent} onChange={(e) => setAgent(e.target.value)} />
      </label>
      <form onSubmit={handleCreate}>
        <input placeholder="Customer" value={customer} onChange={(e) => setCustomer(e.target.value)} />
        <input
          placeholder="Order number"
          value={orderNumber}
          onChange={(e) => setOrderNumber(e.target.value)}
        />
        <button type="submit">Log return</button>
      </form>
      {message && <p>{message}</p>}
      {/* Self-contained: ReturnsList fetches its own data and has its own state. */}
      <ReturnsList />
    </main>
  );
}
