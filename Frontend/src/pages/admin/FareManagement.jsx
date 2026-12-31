import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { adminApi } from "../../api/axios";
import {  Armchair, UsersRound, CheckCircle } from "lucide-react";
import "../../styles/Admin.css";


const initial = {
  travel_class: "economy",
  price: "",
  discount: "0",
  capacity: "",
};
const rows = (data) => (Array.isArray(data) ? data : data?.results || []);
const money = (n) =>
  Number(n).toLocaleString("en-IN", { style: "currency", currency: "INR" });
const errorText = (e) => JSON.stringify(e.response?.data || e.message);

export default function FareManagement() {
  const { id } = useParams();
  const base = "admin/flights/" + id + "/fares/";
  const [flight, setFlight] = useState(null);
  const [fares, setFares] = useState([]);
  const [form, setForm] = useState(initial);
  const [editing, setEditing] = useState(null);
  const [revision, setRevision] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");const navigate = useNavigate();

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      adminApi.get("admin/flights/" + id + "/", { signal: controller.signal }),
      adminApi.get(base, { signal: controller.signal }),
    ])
      .then(([a, b]) => {
        if (!controller.signal.aborted) {
          setFlight(a.data);
          setFares(rows(b.data));
        }
      })
      .catch((e) => {
        if (!controller.signal.aborted) setError(errorText(e));
      });
    return () => controller.abort();
  }, [id, base, revision]);

  function reset() {
    setForm(initial);
    setEditing(null);
  }
  function field(e) {
    setForm((old) => ({ ...old, [e.target.name]: e.target.value }));
  }
  async function run(work) {
    if (busy) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await work();
      setRevision((n) => n + 1);
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  }
  function submit(e) {
    e.preventDefault();
    if (Number(form.discount) > Number(form.price)) {
      setError("Discount cannot exceed price.");
      return;
    }
    run(async () => {
      const data = { ...form, capacity: Number(form.capacity) };
      if (editing !== null) await adminApi.patch(base + editing + "/", data);
      else await adminApi.post(base, data);
      setNotice(editing !== null ? "Fare updated." : "Fare added.");
      reset();
    });
  }
  function edit(f) {
    setEditing(f.id);
    setForm({
      travel_class: f.travel_class,
      price: String(f.price),
      discount: String(f.discount),
      capacity: String(f.capacity),
    });
  }
  function toggle(f) {
    if (
      !window.confirm(
        (f.is_active ? "Deactivate " : "Activate ") + f.travel_class + " fare?",
      )
    )
      return;
    run(async () => {
      await adminApi.patch(base + f.id + "/status/", {
        is_active: !f.is_active,
      });
      setNotice("Fare availability updated.");
    });
  }

  return (
    <div className="admin-catalog">
      {/* Page heading */}

      <section className="admin-page-heading">
        <div>
          <span className="admin-eyebrow">FLIGHT OPERATIONS</span>

          <h1>Fare Management</h1>

          <p>
            {flight
              ? `${flight.flight_number} · ${flight.departure_airport_name} → ${flight.arrival_airport_name}`
              : "Loading flight..."}
          </p>
        </div>

        <button
          type="button"
          className="at-fare-back"
          onClick={() => navigate(-1)}
        >
          ← Back to flights
        </button>
      </section>

      {/* Messages */}

      {error && (
        <p className="admin-alert admin-alert-inline" role="alert">
          {error}
        </p>
      )}

      {notice && (
        <p className="admin-notice" role="status">
          {notice}
        </p>
      )}

      {/* Seat statistics */}

      <section className="admin-stat-grid admin-fare-stats">
        <article className="admin-stat-card">
          <span className="admin-stat-icon blue">
            <Armchair size={19} />
          </span>

          <span className="admin-stat-label">Allocated seats</span>

          <strong>{fares.reduce((n, f) => n + Number(f.capacity), 0)}</strong>

          <small>Total configured seat capacity</small>
        </article>

        <article className="admin-stat-card">
          <span className="admin-stat-icon violet">
            <UsersRound size={19} />
          </span>

          <span className="admin-stat-label">Reserved seats</span>

          <strong>{fares.reduce((n, f) => n + Number(f.reserved), 0)}</strong>

          <small>Total reserved seats</small>
        </article>

        <article className="admin-stat-card">
          <span className="admin-stat-icon green">
            <CheckCircle size={19} />
          </span>

          <span className="admin-stat-label">Available seats</span>

          <strong>
            {fares
              .filter((f) => f.is_active)
              .reduce((n, f) => n + Number(f.available_seats), 0)}
          </strong>

          <small>Available seats in active fares</small>
        </article>
      </section>

      {/* Create and edit fare form */}

      <form className="admin-panel admin-catalog-form" onSubmit={submit}>
        <h2>{editing !== null ? "Edit fare" : "Add fare"}</h2>

        <div className="admin-form-grid">
          <label>
            Travel class
            <select
              name="travel_class"
              value={form.travel_class}
              onChange={field}
            >
              <option value="economy">Economy</option>
              <option value="business">Business</option>
              <option value="first">First</option>
            </select>
          </label>

          <label>
            Price (INR)
            <input
              type="number"
              name="price"
              min="0"
              step="0.01"
              placeholder="Enter fare price"
              required
              value={form.price}
              onChange={field}
            />
          </label>

          <label>
            Discount (INR)
            <input
              type="number"
              name="discount"
              min="0"
              step="0.01"
              placeholder="Enter discount"
              required
              value={form.discount}
              onChange={field}
            />
          </label>

          <label>
            Seat capacity
            <input
              type="number"
              name="capacity"
              min="1"
              step="1"
              placeholder="Enter seat capacity"
              required
              value={form.capacity}
              onChange={field}
            />
          </label>
        </div>

        <div className="admin-form-actions">
          {editing !== null && (
            <button
              type="button"
              className="admin-row-action"
              onClick={reset}
              disabled={busy}
            >
              Cancel
            </button>
          )}

          <button
            type="submit"
            className="admin-primary-btn"
            disabled={busy || !flight}
          >
            {busy
              ? "Saving..."
              : editing !== null
                ? "Save changes"
                : "Add fare"}
          </button>
        </div>
      </form>

      {/* Fare table */}

      <section className="admin-panel">
        <div className="admin-panel-heading">
          <div>
            <h2>Flight fares</h2>
            <p>Manage pricing and seat availability.</p>
          </div>
        </div>

        <div className="admin-table-wrap">
          <table className="admin-user-table">
            <thead>
              <tr>
                <th>Travel class</th>
                <th>Price</th>
                <th>Discount</th>
                <th>Final price</th>
                <th>Capacity</th>
                <th>Reserved</th>
                <th>Available</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>

            <tbody>
              {!flight && (
                <tr>
                  <td colSpan={9} className="admin-table-state">
                    Loading fares...
                  </td>
                </tr>
              )}

              {flight && fares.length === 0 && (
                <tr>
                  <td colSpan={9} className="admin-table-state">
                    No fares available.
                  </td>
                </tr>
              )}

              {fares.map((f) => (
                <tr key={f.id}>
                  <td className="admin-fare-class">
                    <strong>{f.travel_class}</strong>
                  </td>

                  <td>{money(f.price)}</td>

                  <td>{money(f.discount)}</td>

                  <td>
                    <strong>{money(f.final_price)}</strong>
                  </td>

                  <td>{f.capacity}</td>

                  <td>{f.reserved}</td>

                  <td>{f.available_seats}</td>

                  <td>
                    <span
                      className={`admin-status ${
                        f.is_active ? "active" : "inactive"
                      }`}
                    >
                      <span />

                      {f.is_active ? "Active" : "Inactive"}
                    </span>
                  </td>

                  <td>
                    <div className="admin-record-actions">
                      <button
                        type="button"
                        className="admin-row-action"
                        disabled={busy}
                        onClick={() => edit(f)}
                      >
                        Edit
                      </button>

                      <button
                        type="button"
                        className="admin-row-action"
                        disabled={busy}
                        onClick={() => toggle(f)}
                      >
                        {f.is_active ? "Deactivate" : "Activate"}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
