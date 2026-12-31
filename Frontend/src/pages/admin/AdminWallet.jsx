import { useEffect, useState, useRef } from "react";
import { Link } from "react-router-dom";
import { adminApi } from "../../api/axios";
import "../../styles/airoTravelUpgrade.css";
import "../../styles/Admin.css";
import { Wallet, ArrowDownLeft, ArrowUpRight, RotateCcw } from "lucide-react";
const money = (value) =>
  Number(value || 0).toLocaleString("en-IN", {
    style: "currency",
    currency: "INR",
  });
const rows = (data) => (Array.isArray(data) ? data : data?.results || []);
const message = (error) =>
  JSON.stringify(error.response?.data || error.message);

export default function AdminWallet() {
  const [summary, setSummary] = useState(null);
  const [customers, setCustomers] = useState(null);
  const [history, setHistory] = useState(null);
  const [customerPage, setCustomerPage] = useState(1);
  const [historyPage, setHistoryPage] = useState(1);
  const [search, setSearch] = useState("");
  const [bookingId, setBookingId] = useState("");
  const [revision, setRevision] = useState(0);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [selectedTransaction, setSelectedTransaction] = useState(null);
  const transactionDialog = useRef(null);

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      adminApi.get("admin/wallet/", { signal: controller.signal }),
      adminApi.get("admin/wallet/customers/", {
        params: { page: customerPage, search },
        signal: controller.signal,
      }),
      adminApi.get("admin/wallet/transactions/", {
        params: { page: historyPage },
        signal: controller.signal,
      }),
    ])
      .then(([a, b, c]) => {
        setSummary(a.data);
        setCustomers(b.data);
        setHistory(c.data);
      })
      .catch((err) => {
        if (!controller.signal.aborted) setError(message(err));
      });
    return () => controller.abort();
  }, [customerPage, historyPage, search, revision]);

  async function refund(e) {
    e.preventDefault();
    if (
      busy ||
      !window.confirm("Cancel and refund this confirmed demo-wallet booking?")
    )
      return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await adminApi.post("admin/bookings/" + bookingId + "/wallet-refund/");
      setNotice("Demo booking cancelled and refunded.");
      setBookingId("");
      setHistoryPage(1);
      setRevision((n) => n + 1);
    } catch (err) {
      setError(message(err));
    } finally {
      setBusy(false);
    }
  }

  function openTransaction(item) {
    setSelectedTransaction(item);

    transactionDialog.current?.showModal();
  }

  function closeTransaction() {
    transactionDialog.current?.close();

    setSelectedTransaction(null);
  }

  return (
    <main className="admin-wallet">
      <nav className="at-nav">
        <Link to="/admin/dashboard">Admin dashboard</Link>
      </nav>
      <header className="admin-page-heading">
        <div>
          <h1>Wallet Management</h1>
          <p>Monitor payments, refunds and wallet balances.</p>
        </div>
      </header>
      {error && (
        <p className="at-error" role="alert">
          {error}
        </p>
      )}
      {notice && (
        <p className="at-success" role="status">
          {notice}
        </p>
      )}
      <section className="admin-stat-grid">
        {[
          ["Net Balance", summary?.balance, Wallet, "blue"],
          ["Total Credits", summary?.credits, ArrowDownLeft, "green"],
          ["Total Debits", summary?.debits, ArrowUpRight, "amber"],
          ["Refunds Issued", summary?.refunds, RotateCcw, "violet"],
        ].map(([name, value, Icon, color]) => (
          <article className="admin-stat-card" key={name}>
            <span className={`admin-stat-icon ${color}`}>
              <Icon size={19} />
            </span>

            <span className="admin-stat-label">{name}</span>

            <strong>{summary ? money(value) : "Loading…"}</strong>
          </article>
        ))}
      </section>
      <section className="admin-panel admin-wallet-panel"
      onSubmit={refund}>
        <h2>Customer wallets</h2>
        <label>
          Search customer
          <input
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setCustomerPage(1);
            }}
          />
        </label>
        {customers && !rows(customers).length && <p>No matching wallets.</p>}
        {rows(customers).map((item) => (
          <div className="at-flight-bottom" key={item.id}>
            <strong>{item.username || "Customer " + item.user}</strong>
            <span>{money(item.balance)}</span>
          </div>
        ))}
        <div className="at-pagination">
          <button
            disabled={!customers?.previous}
            onClick={() => setCustomerPage((n) => n - 1)}
          >
            Previous
          </button>
          <span>Page {customerPage}</span>
          <button
            disabled={!customers?.next}
            onClick={() => setCustomerPage((n) => n + 1)}
          >
            Next
          </button>
        </div>
      </section>
      <section className="Admin-panel">
        <h2>Platform transactions</h2>

        {history && !rows(history).length && <p>No transactions.</p>}

        <div className="admin-table-wrap">
          <table className="admin-user-table">
            <thead>
              <tr>
                <th>Customer</th>
                <th>Booking ID</th>
                <th>Transaction Type</th>
                <th>Amount</th>
                <th>Balance After</th>
                <th>Date</th>
                <th>Actions</th>
              </tr>
            </thead>

            <tbody>
              {rows(history).map((item) => (
                <tr key={item.id}>
                  <td>{item.customer_name || item.customer_username || "—"}</td>

                  <td>{item.booking ?? "—"}</td>

                  <td>{item.kind_display || item.kind}</td>

                  <td
                    style={{
                      color: Number(item.amount) < 0 ? "#dc2626" : "#16a34a",
                      fontWeight: 600,
                    }}
                  >
                    {money(item.amount)}
                  </td>

                  <td>{money(item.balance_after)}</td>

                  <td>{new Date(item.created_at).toLocaleString("en-IN")}</td>
                  <td>
                    <button
                      className="admin-row-action"
                      onClick={() => openTransaction(item)}
                    >
                      View
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="at-pagination">
          <button
            disabled={!history?.previous}
            onClick={() => setHistoryPage((n) => n - 1)}
          >
            Previous
          </button>

          <span>Page {historyPage}</span>

          <button
            disabled={!history?.next}
            onClick={() => setHistoryPage((n) => n + 1)}
          >
            Next
          </button>
        </div>
      </section>
  {summary?.demo_enabled && (

    <form
        className="admin-panel admin-wallet-panel admin-wallet-refund"
        onSubmit={refund}
    >

        <h2>Refund a Demo Booking</h2>

        <div className="wallet-refund-field">

            <label htmlFor="refund-booking-id">
                Booking ID
            </label>

            <input
                id="refund-booking-id"
                type="number"
                min="1"
                required
                placeholder="Enter booking ID"
                value={bookingId}
                onChange={(e) => setBookingId(e.target.value)}
            />

        </div>

        <div className="at-actions">
            <button
                type="submit"
                className="at-danger"
                disabled={busy}
            >
                {busy ? "Processing..." : "Cancel and refund booking"}
            </button>
        </div>

    </form>

)}
      <dialog
        ref={transactionDialog}
        className="admin-wallet-dialog"
        onClose={() => setSelectedTransaction(null)}
        aria-labelledby="transaction-title"
      >
        {selectedTransaction && (
          <>
            <div className="admin-panel-heading">
              <h2 id="transaction-title">Transaction Details</h2>

              <button className="admin-row-action" onClick={closeTransaction}>
                Close
              </button>
            </div>

            <h3>Transaction Information</h3>

            <p>Transaction ID: {selectedTransaction.id}</p>

            <p>Type: {selectedTransaction.kind_display}</p>

            <p>Amount: {money(selectedTransaction.amount)}</p>

            <p>Balance After: {money(selectedTransaction.balance_after)}</p>

            <p>Reference: {selectedTransaction.reference}</p>

            <hr />

            <h3>Customer Information</h3>

            <p>Customer ID: {selectedTransaction.customer_id ?? "—"}</p>

            <p>Name: {selectedTransaction.customer_name || "—"}</p>

            <p>Username: {selectedTransaction.customer_username || "—"}</p>

            <p>Email: {selectedTransaction.customer_email || "—"}</p>

            <hr />

            <h3>Booking Information</h3>

            <p>Booking ID: {selectedTransaction.booking ?? "—"}</p>

            <p>
              Booking Reference: {selectedTransaction.booking_reference || "—"}
            </p>

            <p>Booking Status: {selectedTransaction.booking_status || "—"}</p>

            <hr />

            <h3>Flight Information</h3>

            <p>
              Airline: {selectedTransaction.flight_snapshot?.airline || "—"}
            </p>

            <p>
              Departure: {selectedTransaction.flight_snapshot?.departure || "—"}
            </p>

            <p>
              Arrival: {selectedTransaction.flight_snapshot?.arrival || "—"}
            </p>
          </>
        )}
      </dialog>
    </main>
  );
}
