import { useEffect, useState, useRef } from "react";
import { QRCodeSVG } from "qrcode.react";
import {
  Link,
  NavLink,
  useNavigate,
  useParams,
  useSearchParams,
} from "react-router-dom";
import api from "../../api/axios";
import { useAuth } from "../../context/useAuth";
import "../../styles/airoTravelUpgrade.css";

const classes = ["economy", "business", "first"];

const money = (value) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
  }).format(Number(value));
const dateTime = (value) =>
  value ? new Date(value).toLocaleString("en-IN") : "—";
const rows = (data) => (Array.isArray(data) ? data : (data?.results ?? []));
const localDate = () => {
  const now = new Date();
  return new Date(now.getTime() - now.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 10);
};

function errorText(error) {
  const data = error.response?.data;
  if (typeof data === "string") return data;
  if (data && typeof data === "object") {
    return Object.entries(data)
      .map(
        ([key, val]) =>
          key + ": " + (typeof val === "object" ? JSON.stringify(val) : val),
      )
      .join(" · ");
  }
  return error.message || "Request failed. Please try again.";
}

// Read-only requests; ignore stale results when the URL changes.
function useResource(path) {
  const [revision, setRevision] = useState(0);
  const [state, setState] = useState(null);
  const requestKey = JSON.stringify([path, revision]);

  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    let active = true;

    api
      .get(path, { signal: controller.signal })
      .then(({ data }) => {
        if (active) {
          setState({ key: requestKey, data, error: "" });
        }
      })
      .catch((err) => {
        if (active) {
          setState({ key: requestKey, data: null, error: errorText(err) });
        }
      });

    return () => {
      active = false;
      controller.abort();
    };
  }, [path, requestKey]);

  const current = path && state?.key === requestKey ? state : null;

  return {
    data: current?.data ?? null,
    loading: Boolean(path && !current),
    error: current?.error ?? "",
    reload: () => setRevision((n) => n + 1),
  };
}

function useAction() {
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function run(operation, success = "Saved successfully.") {
    if (busy) return;
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await operation();
      setMessage(success);
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  return { busy, message, error, run };
}

function Notice({ resource, action }) {
  return (
    <>
      {resource?.loading && (
        <p className="at-notice" role="status">
          Loading…
        </p>
      )}
      {(resource?.error || action?.error) && (
        <p className="at-error" role="alert">
          {resource?.error || action.error}
        </p>
      )}
      {action?.message && (
        <p className="at-success" role="status">
          {action.message}
        </p>
      )}
    </>
  );
}

function Shell({ title, subtitle, children }) {
  const navigate = useNavigate();
  return (
    <div className="at-page">
      <main className="airo-travel">
        <nav className="at-nav" aria-label="Travel navigation">
          <NavLink to="/travel/search">Find flights</NavLink>

          <NavLink to="/travel/saved">Wishlist</NavLink>

          <NavLink to="/travel/cart">Cart</NavLink>

          <NavLink to="/travel/passengers">Passengers</NavLink>

          <NavLink to="/travel/bookings">My bookings</NavLink>
        </nav>

        <header className="at-header">
          <h1>{title}</h1>
          {subtitle && <p>{subtitle}</p>}
        </header>

        {children}
        <button
          type="button"
          className="at-back-button"
          onClick={() => navigate(-1)}
        >
          ← Back
        </button>
      </main>
    </div>
  );
}

function Pager({ data, page, onPage }) {
  if (!data || Array.isArray(data)) return null;
  return (
    <div className="at-pagination">
      <button
        type="button"
        disabled={!data.previous}
        onClick={() => onPage(page - 1)}
      >
        Previous
      </button>
      <span>
        Page {page} · {data.count ?? 0} results
      </span>
      <button
        type="button"
        disabled={!data.next}
        onClick={() => onPage(page + 1)}
      >
        Next
      </button>
    </div>
  );
}

function FlightCard({ flight, onSave, busy, passengers }) {
  const fares = flight.fares ?? [];
  const lowest = fares.length
    ? Math.min(...fares.map((f) => Number(f.final_price)))
    : null;
  return (
    <article className="at-card at-flight">
      <div className="at-flight-top">
        <span className="at-airline">
          {flight.airline_name} <small>{flight.flight_number}</small>
        </span>
        {onSave && (
          <button className="at-secondary" disabled={busy} onClick={onSave}>
            Save flight
          </button>
        )}
      </div>
      <div className="at-route">
        <div>
          <strong>
            {flight.departure_airport_code || flight.departure_airport_name}
          </strong>
          <small>{dateTime(flight.departure_time)}</small>
          <small>{flight.departure_airport_name}</small>
        </div>
        <div className="at-duration">
          <span>{flight.duration || "Direct"}</span>
          <span className="at-route-line">✈</span>
        </div>
        <div>
          <strong>
            {flight.arrival_airport_code || flight.arrival_airport_name}
          </strong>
          <small>{dateTime(flight.arrival_time)}</small>
          <small>{flight.arrival_airport_name}</small>
        </div>
      </div>
      <div className="at-flight-bottom">
        <span>{flight.aircraft_name}</span>
        <div>
          {lowest !== null && (
            <strong className="at-price">
              {money(lowest)} <small>/ person</small>
            </strong>
          )}
          <Link
            className="at-button"
            to={
              "/travel/flights/" +
              flight.id +
              (passengers
                ? "?passengers=" + encodeURIComponent(passengers)
                : "")
            }
          >
            View fares
          </Link>
        </div>
      </div>
    </article>
  );
}

const searchDefaults = {
  departure_airport: "1",
  arrival_airport: "2",
  departure_date: "",
  passengers: "1",
  travel_class: "economy",
  airline: "",
  min_price: "",
  max_price: "",
  ordering: "departure_time",
  page_size: "10",
};

function SearchForm({ airports, airlines, initial, onSearch }) {
  const [form, setForm] = useState(initial);
  const [error, setError] = useState("");
  const set = (key, value) => setForm((old) => ({ ...old, [key]: value }));

  function submit(event) {
    event.preventDefault();
    setError("");
    if (form.departure_airport === form.arrival_airport)
      return setError("Choose different airports.");
    if (
      form.min_price !== "" &&
      form.max_price !== "" &&
      Number(form.min_price) > Number(form.max_price)
    )
      return setError("Minimum price cannot exceed maximum price.");
    onSearch(form);
  }

  function airportField(key, label) {
    return (
      <label>
        {label}
        {airports.length ? (
          <select
            required
            value={form[key]}
            onChange={(e) => set(key, e.target.value)}
          >
            <option value="">Select airport</option>
            {airports.map((a) => (
              <option key={a.id} value={a.id}>
                {a.airport_code} — {a.city || a.airport_name}
              </option>
            ))}
          </select>
        ) : (
          <input
            type="number"
            min="1"
            required
            value={form[key]}
            onChange={(e) => set(key, e.target.value)}
          />
        )}
      </label>
    );
  }

  return (
    <form className="at-card at-search-form" onSubmit={submit}>
      <div className="at-grid at-grid-main">
        {airportField(
          "departure_airport",
          airports.length ? "From" : "Departure airport ID",
        )}
        <button
          type="button"
          className="at-secondary at-swap"
          aria-label="Swap airports"
          onClick={() =>
            setForm((old) => ({
              ...old,
              departure_airport: old.arrival_airport,
              arrival_airport: old.departure_airport,
            }))
          }
        >
          ⇄
        </button>
        {airportField(
          "arrival_airport",
          airports.length ? "To" : "Arrival airport ID",
        )}
        <label>
          Departure
          <input
            type="date"
            min={localDate()}
            required
            value={form.departure_date}
            onChange={(e) => set("departure_date", e.target.value)}
          />
        </label>
        <label>
          Travellers
          <input
            type="number"
            min="1"
            max="9"
            required
            value={form.passengers}
            onChange={(e) => set("passengers", e.target.value)}
          />
        </label>
        <label>
          Class
          <select
            value={form.travel_class}
            onChange={(e) => set("travel_class", e.target.value)}
          >
            {classes.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
        </label>
      </div>
      {!airports.length && (
        <p className="at-muted">
          Enter airport database IDs. Your previous test used 1 (COK) and 2
          (DXB). Add the public catalog endpoints in the guide to select real
          airport names.
        </p>
      )}
      <div className="at-grid at-filters">
        <label>
          Airline
          {airlines.length ? (
            <select
              value={form.airline}
              onChange={(e) => set("airline", e.target.value)}
            >
              <option value="">All airlines</option>
              {airlines.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.airline_name}
                </option>
              ))}
            </select>
          ) : (
            <input
              type="number"
              min="1"
              placeholder="Any airline ID"
              value={form.airline}
              onChange={(e) => set("airline", e.target.value)}
            />
          )}
        </label>
        <label>
          Min price (₹)
          <input
            type="number"
            min="0"
            step="0.01"
            value={form.min_price}
            onChange={(e) => set("min_price", e.target.value)}
          />
        </label>
        <label>
          Max price (₹)
          <input
            type="number"
            min="0"
            step="0.01"
            value={form.max_price}
            onChange={(e) => set("max_price", e.target.value)}
          />
        </label>
        <label>
          Sort by
          <select
            value={form.ordering}
            onChange={(e) => set("ordering", e.target.value)}
          >
            <option value="departure_time">Earliest departure</option>
            <option value="-departure_time">Latest departure</option>
            <option value="price">Lowest price</option>
            <option value="-price">Highest price</option>
            <option value="duration">Shortest duration</option>
          </select>
        </label>
        <label>
          Results per page
          <select
            value={form.page_size}
            onChange={(e) => set("page_size", e.target.value)}
          >
            {[5, 10, 20, 50].map((n) => (
              <option key={n}>{n}</option>
            ))}
          </select>
        </label>
      </div>
      {error && (
        <p className="at-error" role="alert">
          {error}
        </p>
      )}
      <div className="at-actions">
        <button type="submit">Search flights</button>
        <button
          type="button"
          className="at-secondary"
          onClick={() =>
            setForm((old) => ({
              ...old,
              airline: "",
              min_price: "",
              max_price: "",
              ordering: "departure_time",
              page_size: "10",
            }))
          }
        >
          Clear filters
        </button>
      </div>
    </form>
  );
}

export function FlightSearch() {
  const [params, setParams] = useSearchParams();
  const { customerAuth } = useAuth();
  const navigate = useNavigate();
  const airports = useResource("travel/airports/");
  const airlines = useResource("travel/airlines/");
  const initial = Object.fromEntries(
    Object.entries(searchDefaults).map(([k, v]) => [k, params.get(k) ?? v]),
  );
  const hasSearch = Boolean(params.get("departure_date"));
  const page = Number(params.get("page") || 1);
  const result = useResource(
    hasSearch ? "travel/search/?" + params.toString() : null,
  );
  const action = useAction();

  function search(form) {
    const next = new URLSearchParams(
      Object.entries(form).filter(([, v]) => v !== ""),
    );
    next.set("page", "1");
    setParams(next);
  }
  function save(id) {
    if (!customerAuth) return navigate("/login");
    action.run(
      () => api.post("travel/saved-flights/", { flight: id }),
      "Flight saved.",
    );
  }
  return (
    <Shell
      title="Find your next flight"
      subtitle="Compare fares, filter departure times and choose your travel class."
    >
      <SearchForm
        key={JSON.stringify(initial)}
        initial={initial}
        airports={rows(airports.data)}
        airlines={rows(airlines.data)}
        onSearch={search}
      />
      <Notice resource={result} action={action} />
      {hasSearch && result.data && (
        <h2>{result.data.count ?? rows(result.data).length} flights found</h2>
      )}
      {hasSearch && result.data && !rows(result.data).length && (
        <p className="at-card">
          No matching flights. Try a different date or clear filters.
        </p>
      )}
      <div className="at-list">
        {rows(result.data).map((f) => (
          <FlightCard
            key={f.id}
            flight={f}
            passengers={params.get("passengers")}
            busy={action.busy}
            onSave={() => save(f.id)}
          />
        ))}
      </div>
      <Pager
        data={result.data}
        page={page}
        onPage={(n) => {
          const p = new URLSearchParams(params);
          p.set("page", String(n));
          setParams(p);
        }}
      />
    </Shell>
  );
}

export function FlightDetails() {
  const { id } = useParams();
  const { customerAuth } = useAuth();
  const navigate = useNavigate();
  const resource = useResource("travel/flights/" + id + "/");
  const action = useAction();
  const [query] = useSearchParams();
  const [quantity, setQuantity] = useState(() => {
    const n = Number(query.get("passengers") || 1);
    return Number.isInteger(n) && n >= 1 && n <= 9 ? n : 1;
  });
  const flight = resource.data;
  function add(fare) {
    const token = localStorage.getItem("customer_access");

    if (!customerAuth || !token) {
      return navigate("/login");
    }

    action.run(async () => {
      await api.post(
        "travel/cart/",
        {
          fare: fare.id,
          quantity: quantity,
        },
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        },
      );

      navigate("/travel/cart");
    }, "Added to cart.");
  }
  return (
    <Shell title="Flight details">
      <Notice resource={resource} action={action} />
      {flight && (
        <>
          <FlightCard
            flight={flight}
            busy={action.busy}
            onSave={() =>
              customerAuth
                ? action.run(
                    () =>
                      api.post("travel/saved-flights/", { flight: flight.id }),
                    "Flight saved.",
                  )
                : navigate("/login")
            }
          />
          <div className="at-card">
            <label>
              Number of travellers
              <input
                type="number"
                min="1"
                max="9"
                value={quantity}
                onChange={(e) => setQuantity(Number(e.target.value))}
              />
            </label>
          </div>
          <div className="at-grid">
            {(flight.fares ?? []).map((fare) => (
              <article key={fare.id} className="at-card">
                <h2 className="at-capitalize">{fare.travel_class}</h2>
                <p className="at-price">
                  {money(fare.final_price)} <small>/ person</small>
                </p>
                {Number(fare.discount) > 0 && (
                  <p>
                    <s>{money(fare.price)}</s> · Save {money(fare.discount)}
                  </p>
                )}
                <p>{fare.available_seats} seats available</p>
                <p>
                  Total:{" "}
                  <strong>{money(Number(fare.final_price) * quantity)}</strong>
                </p>
                <button
                  disabled={
                    action.busy ||
                    !Number.isInteger(quantity) ||
                    quantity < 1 ||
                    quantity > 9 ||
                    quantity > fare.available_seats ||
                    fare.is_active === false
                  }
                  onClick={() => add(fare)}
                >
                  Add to cart
                </button>
              </article>
            ))}
          </div>
          {!flight.fares?.length && (
            <p className="at-card">No available fares.</p>
          )}
        </>
      )}
    </Shell>
  );
}

export function SavedFlights() {
  const [page, setPage] = useState(1);
  const resource = useResource("travel/saved-flights/?page=" + page);
  const action = useAction();
  return (
    <Shell title="My Wishlist">
      <Notice resource={resource} action={action} />
      {resource.data && !rows(resource.data).length && (
        <p className="at-card">
          Your wishlist is empty.{" "}
          <Link to="/travel/search">Explore flights </Link>
        </p>
      )}
      <div className="at-list">
        {rows(resource.data).map((item) => (
          <div key={item.id}>
            <FlightCard flight={item.flight_details} />
            <button
              className="at-danger"
              disabled={action.busy}
              onClick={() =>
                action.run(async () => {
                  await api.delete("travel/saved-flights/" + item.id + "/");
                  if (page > 1 && rows(resource.data).length === 1)
                    setPage(page - 1);
                  else resource.reload();
                }, "Removed from saved flights.")
              }
            >
              Remove saved flight
            </button>
          </div>
        ))}
      </div>
      <Pager data={resource.data} page={page} onPage={setPage} />
    </Shell>
  );
}

export function Cart() {
  const resource = useResource("travel/cart/");
  const action = useAction();
  const items = rows(resource.data);
  function update(item, quantity) {
    action.run(async () => {
      await api.patch("travel/cart/" + item.id + "/", { quantity });
      resource.reload();
    }, "Quantity updated.");
  }
  function remove(item) {
    action.run(async () => {
      const token = localStorage.getItem("customer_access");

      await api.delete(`travel/cart/${item.id}/`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      resource.reload();
    }, "Item removed successfully.");
  }
  return (
    <Shell title="Your cart">
      <Notice resource={resource} action={action} />

      <div className="at-cart-page">
        {resource.data && !items.length && (
          <div className="at-cart-empty">
            <h2>Your cart is empty</h2>
            <p>Find a flight and choose your preferred fare.</p>
            <Link className="at-button" to="/travel/search">
              Find flights
            </Link>
          </div>
        )}

        {items.length > 0 && (
          <div className="at-cart-layout">
            <div className="at-cart-list">
              {items.map((item) => (
                <article key={item.id} className="at-cart-item">
                  <div className="at-cart-top">
                    <div>
                      <h2>
                        {item.flight_details?.airline_name ||
                          item.flight_details?.flight_number}
                      </h2>
                      <small>{item.flight_details?.flight_number}</small>
                    </div>

                    <span className="at-cart-class">
                      {item.fare_details?.travel_class}
                    </span>
                  </div>

                  <div className="at-cart-route">
                    <div>
                      <h2>{item.flight_details?.departure_airport_code}</h2>
                      <small>
                        {dateTime(item.flight_details?.departure_time)}
                      </small>
                    </div>

                    <span>──── ✈ ────</span>

                    <div>
                      <h2>{item.flight_details?.arrival_airport_code}</h2>
                      <small>
                        {dateTime(item.flight_details?.arrival_time)}
                      </small>
                    </div>
                  </div>

                  <div className="at-cart-quantity-row">
                    <div>
                      <small>Price per traveller</small>
                      <h3>{money(item.fare_details?.final_price)}</h3>
                    </div>

                    <div className="at-cart-quantity">
                      <button
                        type="button"
                        disabled={action.busy || item.quantity <= 1}
                        onClick={() => update(item, Number(item.quantity) - 1)}
                      >
                        −
                      </button>

                      <strong>{item.quantity}</strong>

                      <button
                        type="button"
                        disabled={
                          action.busy ||
                          item.quantity >=
                            Math.min(9, item.fare_details?.available_seats ?? 9)
                        }
                        onClick={() => update(item, Number(item.quantity) + 1)}
                      >
                        +
                      </button>
                    </div>
                  </div>

                  <div className="at-cart-bottom">
                    <button
                      type="button"
                      className="at-cart-remove"
                      disabled={action.busy}
                      onClick={() => remove(item)}
                    >
                      Remove
                    </button>

                    <strong className="at-cart-price">
                      {money(item.total_price)}
                    </strong>
                  </div>

                  <Link
                    className="at-cart-checkout"
                    to={"/travel/checkout/" + item.id}
                  >
                    Continue to checkout →
                  </Link>
                </article>
              ))}
            </div>

            <aside className="at-cart-summary">
              <h2>Cart summary</h2>

              <div className="at-cart-summary-row">
                <span>Selected fares</span>
                <strong>{items.length}</strong>
              </div>

              <div className="at-cart-summary-row">
                <span>Total travellers</span>
                <strong>
                  {items.reduce((sum, item) => sum + Number(item.quantity), 0)}
                </strong>
              </div>

              <div className="at-cart-summary-total">
                <span>Cart total</span>
                <strong>
                  {money(
                    items.reduce(
                      (sum, item) => sum + Number(item.total_price),
                      0,
                    ),
                  )}
                </strong>
              </div>

              <small>Checkout is performed separately for each fare.</small>

              <Link to="/travel/search" className="at-cart-more">
                + Add another flight
              </Link>
            </aside>
          </div>
        )}
      </div>
    </Shell>
  );
}

const blankPassenger = {
  first_name: "",
  last_name: "",
  date_of_birth: "",
  gender: "male",
  nationality: "",
  passport_number: "",
  passport_expiry: "",
};

function PassengerForm({ existing, onSave, onCancel, busy }) {
  const [form, setForm] = useState(() => ({
    ...blankPassenger,
    ...existing,
    passport_number: "",
    passport_expiry: existing?.passport_expiry || "",
  }));
  const set = (key, value) => setForm((old) => ({ ...old, [key]: value }));
  function submit(e) {
    e.preventDefault();
    const payload = { ...form, passport_expiry: form.passport_expiry || null };
    delete payload.id;
    delete payload.created_at;
    delete payload.updated_at;
    // Passport number is write-only in supplied backend. Preserve existing number unless entered.
    if (existing && !payload.passport_number) delete payload.passport_number;
    onSave(payload);
  }
  return (
    <form className="at-card" onSubmit={submit}>
      <h2>{existing ? "Edit passenger" : "Add passenger"}</h2>
      <div className="at-grid">
        {[
          ["first_name", "First name"],
          ["last_name", "Last name"],
          ["nationality", "Nationality"],
          ["date_of_birth", "Date of birth"],
          ["passport_number", "Passport number"],
          ["passport_expiry", "Passport expiry"],
        ].map(([key, label]) => (
          <label key={key}>
            {label}
            <input
              type={
                key.includes("date") || key.includes("expiry") ? "date" : "text"
              }
              required={!key.startsWith("passport")}
              max={key === "date_of_birth" ? localDate() : undefined}
              value={form[key]}
              onChange={(e) => set(key, e.target.value)}
            />
          </label>
        ))}
        <label>
          Gender
          <select
            value={form.gender}
            onChange={(e) => set("gender", e.target.value)}
          >
            {["male", "female", "other"].map((g) => (
              <option key={g}>{g}</option>
            ))}
          </select>
        </label>
      </div>
      {existing && (
        <p className="at-muted">
          Leave passport number empty to retain the saved number.
        </p>
      )}
      <div className="at-actions">
        <button disabled={busy}>Save passenger</button>
        {onCancel && (
          <button type="button" className="at-secondary" onClick={onCancel}>
            Cancel edit
          </button>
        )}
      </div>
    </form>
  );
}

export function Passengers() {
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState(null);
  const [formKey, setFormKey] = useState(0);
  const resource = useResource("travel/passengers/?page=" + page);
  const action = useAction();
  return (
    <Shell title="Passenger profiles">
      <Notice resource={resource} action={action} />
      <PassengerForm
        key={formKey}
        existing={editing}
        busy={action.busy}
        onCancel={
          editing
            ? () => {
                setEditing(null);
                setFormKey((n) => n + 1);
              }
            : null
        }
        onSave={(payload) =>
          action.run(async () => {
            if (editing)
              await api.patch("travel/passengers/" + editing.id + "/", payload);
            else await api.post("travel/passengers/", payload);
            setEditing(null);
            setFormKey((n) => n + 1);
            resource.reload();
          }, "Passenger saved.")
        }
      />
      <div className="at-list">
        {rows(resource.data).map((p) => (
          <article className="at-card" key={p.id}>
            <h2>
              {p.first_name} {p.last_name}
            </h2>
            <p>
              {p.nationality} · {p.date_of_birth}
            </p>
            <div className="at-actions">
              <button
                className="at-secondary"
                disabled={action.busy}
                onClick={() => {
                  setEditing(p);
                  setFormKey((n) => n + 1);
                }}
              >
                Edit
              </button>
              <button
                className="at-danger"
                disabled={action.busy}
                onClick={() => {
                  if (!window.confirm("Remove this passenger profile?")) return;
                  action.run(async () => {
                    await api.delete("travel/passengers/" + p.id + "/");
                    if (page > 1 && rows(resource.data).length === 1)
                      setPage(page - 1);
                    else resource.reload();
                  }, "Passenger removed.");
                }}
              >
                Delete
              </button>
            </div>
          </article>
        ))}
      </div>
      <Pager data={resource.data} page={page} onPage={setPage} />
    </Shell>
  );
}

export function Checkout() {
  const { id } = useParams();
  const navigate = useNavigate();
  const cart = useResource("travel/cart/" + id + "/");
  const [page, setPage] = useState(1);
  const passengers = useResource("travel/passengers/?page=" + page);
  const [selected, setSelected] = useState({});
  const action = useAction();
  const ids = Object.keys(selected).map(Number);
  const item = cart.data;
  const seatResource = useResource("travel/cart/" + id + "/seats/");

  const [seatByPassenger, setSeatByPassenger] = useState({});
  const [activePassengerId, setActivePassengerId] = useState(null);

  const cabins = seatResource.data?.cabins ?? [];

  const selectableSeats = cabins
    .filter((cabin) => cabin.selectable)
    .flatMap((cabin) => cabin.seats);

  const activeId = ids.includes(activePassengerId)
    ? activePassengerId
    : (ids.find((pid) => !seatByPassenger[pid]) ?? ids[0]);

  const seatNumbers = ids.map((pid) => seatByPassenger[pid]);

  const canReserve =
    item &&
    ids.length === Number(item.quantity) &&
    !seatResource.loading &&
    !seatResource.error &&
    seatNumbers.every((number) =>
      selectableSeats.some((seat) => seat.number === number && seat.available),
    ) &&
    new Set(seatNumbers).size === ids.length;
  return (
    <Shell
      title="Checkout"
      subtitle="Choose one passenger profile for each ticket."
    >
      <Notice resource={cart} action={action} />
      <Notice resource={passengers} />
      {item && (
        <article className="at-card">
          <h2>
            {item.flight_details?.flight_number} ·{" "}
            {item.fare_details?.travel_class}
          </h2>
          <p>
            {item.quantity} tickets · <strong>{money(item.total_price)}</strong>
          </p>
        </article>
      )}
      <article className="at-card">
        <h2>
          Select passengers ({ids.length}/{item?.quantity ?? "—"})
        </h2>
        <Link to="/travel/passengers">Create or edit passenger profiles</Link>
        <div className="at-list">
          {rows(passengers.data).map((p) => (
            <label className="at-check" key={p.id}>
              <input
                type="checkbox"
                checked={Boolean(selected[p.id])}
                disabled={
                  !selected[p.id] && (!item || ids.length >= item.quantity)
                }
                onChange={(e) => {
                  const { checked } = e.target;

                  setSelected((old) => {
                    const next = { ...old };

                    if (checked) {
                      next[p.id] = p.first_name + " " + p.last_name;
                    } else {
                      delete next[p.id];
                    }

                    return next;
                  });

                  if (!checked) {
                    setSeatByPassenger((old) => {
                      const next = { ...old };
                      delete next[p.id];
                      return next;
                    });

                    setActivePassengerId(null);
                  }
                }}
              />
              {p.first_name} {p.last_name}
            </label>
          ))}
        </div>
        <Pager data={passengers.data} page={page} onPage={setPage} />
        <p>{Object.values(selected).join(", ")}</p>
        <section className="at-seat-panel">
          <h2>Select your seats</h2>

          <Notice resource={seatResource} />

          <div className="at-seat-passengers">
            {ids.map((pid) => (
              <button
                key={pid}
                type="button"
                className={`at-seat-passenger ${
                  activeId === pid ? "active" : ""
                }`}
                onClick={() => setActivePassengerId(pid)}
              >
                {selected[pid]} — {seatByPassenger[pid] || "Select seat"}
              </button>
            ))}
          </div>

          <div className="at-seat-legend">
            <span>Class colour — Available</span>
            <span>White border — Selected</span>
            <span>Grey — Unavailable</span>
            <span>Dimmed — Other class</span>
          </div>

          {!seatResource.loading &&
            !seatResource.error &&
            cabins.length > 0 && (
              <div className="at-aircraft-stage">
                <div className="at-aircraft">
                  <div className="at-aircraft-cockpit"></div>

                  <div className="at-aircraft-front">Front of aircraft</div>

                  {cabins.map((cabin) => {
                    const { columns } = cabin;
                    const half = columns.length / 2;

                    const rowNumbers = [
                      ...new Set(
                        cabin.seats.map(
                          (seat) => seat.number.match(/^\d+/)?.[0],
                        ),
                      ),
                    ];

                    return (
                      <section
                        key={cabin.travel_class}
                        className={`at-cabin at-cabin-${cabin.travel_class}`}
                      >
                        <h3 className="at-cabin-title">
                          {cabin.travel_class === "first"
                            ? "First Class"
                            : cabin.travel_class === "business"
                              ? "Business Class"
                              : "Economy Class"}
                        </h3>

                        <div
                          className="at-cabin-grid"
                          style={{
                            gridTemplateColumns: `repeat(${half}, minmax(0, 1fr))
                                    var(--at-aisle, 28px)
                                    repeat(${half}, minmax(0, 1fr))`,
                          }}
                        >
                          {cabin.seats.map((seat) => {
                            const owner = ids.find(
                              (pid) => seatByPassenger[pid] === seat.number,
                            );

                            const rowNumber = seat.number.match(/^\d+/)?.[0];

                            const letter = seat.number.replace(/^\d+/, "");

                            const columnIndex = columns.indexOf(letter);

                            return (
                              <button
                                key={seat.number}
                                type="button"
                                className={`at-seat ${
                                  owner !== undefined ? "selected" : ""
                                } ${seat.available ? "" : "unavailable"} ${
                                  cabin.selectable ? "" : "locked"
                                }`}
                                style={{
                                  gridColumn:
                                    columnIndex +
                                    1 +
                                    (columnIndex >= half ? 1 : 0),

                                  gridRow: rowNumbers.indexOf(rowNumber) + 1,
                                }}
                                disabled={
                                  !cabin.selectable ||
                                  !seat.available ||
                                  !activeId ||
                                  action.busy ||
                                  (owner !== undefined && owner !== activeId)
                                }
                                onClick={() => {
                                  setSeatByPassenger((old) => ({
                                    ...old,
                                    [activeId]: seat.number,
                                  }));

                                  setActivePassengerId(null);
                                }}
                              >
                                <span className="at-seat-logo">
                                  <span className="at-seat-number">
                                    {seat.number}
                                  </span>
                                </span>
                              </button>
                            );
                          })}
                        </div>
                      </section>
                    );
                  })}

                  <div className="at-aircraft-tail"></div>
                </div>
              </div>
            )}
        </section>

        {seatResource.data && !cabins.length && (
          <p className="at-muted">No cabin information is available.</p>
        )}

        <button
          type="button"
          disabled={action.busy || !canReserve}
          onClick={() =>
            action.run(async () => {
              try {
                await api.post("travel/bookings/", {
                  cart_item: Number(id),
                  passenger_ids: ids,
                  seat_numbers: seatNumbers,
                });

                navigate("/travel/bookings");
              } catch (err) {
                seatResource.reload();
                throw err;
              }
            }, "Reservation created.")
          }
        >
          {action.busy ? "Reserving..." : "Reserve booking"}
        </button>
        <p className="at-muted">
          The server rechecks fares and availability. Unpaid reservations expire
          according to backend settings.
        </p>
      </article>
    </Shell>
  );
}

function PaymentMethods({ booking, wallet, busy, onPay, onCardPay }) {
  const [method, setMethod] = useState("wallet");
  const [qr, setQr] = useState(null);
  const [qrError, setQrError] = useState("");

  useEffect(() => {
    if (method !== "qr") return;

    let active = true;
    const controller = new AbortController();

    const generateQR = async () => {
      try {
        const response = await api.post(
          `travel/bookings/${booking.id}/demo-qr/`,
          {},
          { signal: controller.signal },
        );

        const paymentURL = new URL(
          "/demo-qr-payment",
          import.meta.env.VITE_PUBLIC_APP_URL || window.location.origin,
        );

        paymentURL.hash = new URLSearchParams({
          token: response.data.token,
        }).toString();

        if (!active) return;

        setQr({ value: paymentURL.toString() });
        setQrError("");
      } catch (error) {
        if (!active || error.name === "CanceledError") return;

        const status = error.response?.status;
        const data = error.response?.data;

        const detail =
          typeof data?.detail === "string"
            ? data.detail
            : Array.isArray(data) && typeof data[0] === "string"
              ? data[0]
              : error.message;

        console.error("QR Payment Error:", status, detail);

        setQr(null);
        setQrError(status ? `${status}: ${detail}` : detail);
      }
    };

    generateQR();

    return () => {
      active = false;
      controller.abort();
    };
  }, [method, booking.id]);

  return (
    <section className="at-payment-methods">
      <h2>Choose payment method</h2>

      <div className="at-payment-options">
        <button
          type="button"
          className={method === "wallet" ? "payment-active" : ""}
          disabled={busy}
          onClick={() => setMethod("wallet")}
        >
          AiroFlight Wallet
        </button>

        <button
          type="button"
          className={method === "qr" ? "payment-active" : ""}
          disabled={busy}
          onClick={() => {
            if (method !== "qr") {
              setQr(null);
              setQrError("");
              setMethod("qr");
            }
          }}
        >
          QR Payment
        </button>

        <button
          type="button"
          className={method === "card" ? "payment-active" : ""}
          disabled={busy}
          onClick={() => setMethod("card")}
        >
          Credit / Debit Card
        </button>
      </div>

      {/* WALLET PAYMENT */}
      {method === "wallet" && (
        <div className="at-payment-details">
          <h3>Available balance</h3>

          <h2>{money(wallet.data?.balance ?? 0)}</h2>

          <button
            type="button"
            disabled={
              busy ||
              wallet.loading ||
              !wallet.data ||
              wallet.data.demo_enabled === false ||
              Number(wallet.data.balance) < Number(booking.total_price)
            }
            onClick={() => onPay(booking)}
          >
            Pay {money(booking.total_price)}
          </button>
        </div>
      )}

      {/* QR PAYMENT */}
      {method === "qr" && (
        <div className="at-qr-payment">
          <h3>{money(booking.total_price)}</h3>

          {qrError ? (
            <p className="at-error">{qrError}</p>
          ) : qr ? (
            <>
              <QRCodeSVG value={qr.value} size={200} level="M" marginSize={4} />

              <small>Test payment mode</small>
            </>
          ) : (
            <p>Generating QR code...</p>
          )}
        </div>
      )}

      {/* RAZORPAY CARD PAYMENT */}
      {method === "card" && (
        <div className="at-payment-details">
          <h3>Credit / Debit Card</h3>

          <p>
            Amount to pay: <strong>{money(booking.total_price)}</strong>
          </p>

          <p className="at-muted">
            You will be redirected to the Razorpay secure test payment window.
          </p>

          <button
            type="button"
            disabled={busy}
            onClick={() => onCardPay(booking, "card")}
          >
            {busy
              ? "Processing..."
              : `Pay ${money(booking.total_price)} by Card`}
          </button>
        </div>
      )}
    </section>
  );
}

export function MyBookings() {
  const [page, setPage] = useState(1);

  const resource = useResource("travel/bookings/?page=" + page);

  const wallet = useResource("travel/wallet/");

  const action = useAction();

  const [cancelTarget, setCancelTarget] = useState(null);

  const cancelDialogRef = useRef(null);

  function downloadTicket(booking) {
    action.run(async () => {
      const response = await api.get(
        `travel/bookings/${booking.id}/ticket/pdf/`,
        {
          responseType: "blob",
        },
      );

      const url = URL.createObjectURL(response.data);

      const link = document.createElement("a");

      link.href = url;
      link.download = `AiroFlight-${booking.reference}.pdf`;

      document.body.appendChild(link);

      link.click();
      link.remove();

      setTimeout(() => {
        URL.revokeObjectURL(url);
      }, 2000);
    }, "Ticket download started.");
  }

  function payBooking(booking) {
    if (
      !window.confirm(
        `Confirm payment of ${money(booking.total_price)} using wallet?`,
      )
    )
      return;

    action.run(async () => {
      await api.post(`travel/bookings/${booking.id}/wallet-payment/`);

      resource.reload();
      wallet.reload();
    }, "Payment successful.");
  }

  function payWithCard(booking, paymentMethod = "card") {
    action.run(async () => {
      if (!window.Razorpay) {
        throw new Error("Razorpay SDK is not loaded.");
      }

      const { data: order } = await api.post(
        `travel/bookings/${booking.id}/razorpay/order/`,
      );

      const key = order.key_id ?? order.razorpay_key_id ?? order.key;

      const orderId = order.order_id ?? order.razorpay_order_id ?? order.id;

      const amount = Number(order.amount_paise ?? order.amount);

      if (!key?.startsWith("rzp_test_")) {
        throw new Error("Only Razorpay Test Mode is allowed.");
      }

      if (
        !orderId?.startsWith("order_") ||
        !Number.isSafeInteger(amount) ||
        amount <= 0 ||
        amount !== Math.round(Number(booking.total_price) * 100)
      ) {
        throw new Error("Invalid Razorpay order response.");
      }

      const payment = await new Promise((resolve, reject) => {
        const razorpay = new window.Razorpay({
          key: key,

          amount: amount,

          currency: "INR",

          name: "AiroFlight",

          description: "Flight ticket booking",

          order_id: orderId,

          theme: {
            color: "#2563eb",
          },

          config: {
            display: {
              blocks: {
                cards: {
                  name:
                    paymentMethod === "upi"
                      ? "UPI Payment"
                      : "Credit / Debit Card",
                  instruments: [
                    {
                      method: paymentMethod,
                    },
                  ],
                },
              },

              sequence: ["block.cards"],

              preferences: {
                show_default_blocks: false,
              },
            },
          },

          handler: resolve,

          modal: {
            ondismiss: () => {
              reject(new Error("Payment window closed."));
            },
          },
        });

        razorpay.open();
      });

      try {
        const { data } = await api.post(
          `travel/bookings/${booking.id}/razorpay/verify/`,
          {
            razorpay_order_id: payment.razorpay_order_id,

            razorpay_payment_id: payment.razorpay_payment_id,

            razorpay_signature: payment.razorpay_signature,
          },
        );

        if (data.booking_status !== "confirmed") {
          throw new Error("Booking confirmation is pending.");
        }
      } finally {
        resource.reload();
        wallet.reload();
      }
    }, "Test payment successful. Booking confirmed.");
  }

  function cancelBooking(booking) {
    action.run(async () => {
      await api.post(`travel/bookings/${booking.id}/cancel/`);

      resource.reload();
    }, "Reservation cancelled successfully.");
  }

  return (
    <Shell title="My bookings">
      <Notice resource={resource} action={action} />

      <Notice resource={wallet} />

      {wallet.data && (
        <div className="at-card at-payment-wallet">
          <div>
            <small>Available wallet balance</small>

            <h2>{money(wallet.data.balance)}</h2>
          </div>
        </div>
      )}

      {resource.data && !rows(resource.data).length && (
        <div className="at-card">
          <h2>No bookings yet</h2>

          <Link to="/travel/search">Find flights</Link>
        </div>
      )}

      <div className="at-list">
        {rows(resource.data).map((b) => (
          <article className="at-card" key={b.id}>
            <div className="at-flight-top">
              <h2>
                {b.flight_snapshot?.flight_number || "Booking"}
                {" · "}
                {b.flight_snapshot?.departure}
                {" → "}
                {b.flight_snapshot?.arrival}
              </h2>

              <span className="at-badge">{b.status}</span>
            </div>

            <p>Reference: {b.reference}</p>

            <p>
              {b.quantity} tickets · {money(b.total_price)}
            </p>

            <h3>Passengers</h3>

            {b.passengers?.map((p, index) => (
              <p key={p.id ?? index}>
                {p.first_name} {p.last_name}
                {" · Seat: "}
                <strong>{p.seat_number || "—"}</strong>
              </p>
            ))}

            {b.status === "pending" && (
              <>
                <p>Hold expires: {dateTime(b.expires_at)}</p>

                <PaymentMethods
                  booking={b}
                  wallet={wallet}
                  busy={action.busy}
                  onPay={payBooking}
                  onCardPay={payWithCard}
                />

                <div className="at-actions">
                  <button
                    type="button"
                    className="at-danger"
                    disabled={action.busy}
                    onClick={() => {
                      setCancelTarget(b);
                      cancelDialogRef.current?.showModal();
                    }}
                  >
                    Cancel reservation
                  </button>
                </div>
              </>
            )}

            {b.status === "confirmed" && (
              <button
                type="button"
                className="at-ticket-download"
                disabled={action.busy}
                onClick={() => downloadTicket(b)}
              >
                Download PDF ticket
              </button>
            )}
          </article>
        ))}
      </div>
      <dialog
        ref={cancelDialogRef}
        className="at-cancel-dialog"
        aria-labelledby="at-cancel-title"
        onClose={() => setCancelTarget(null)}
      >
        {cancelTarget && (
          <>
            <div className="at-cancel-icon">!</div>

            <h2 id="at-cancel-title">Cancel reservation?</h2>

            <p className="at-muted">
              Are you sure you want to cancel this reservation? Your reserved
              seats will be released if cancellation succeeds.
            </p>

            <div className="at-cancel-summary">
              <h3>{cancelTarget.flight_snapshot?.flight_number}</h3>

              <h2>
                {cancelTarget.flight_snapshot?.departure}
                {" → "}
                {cancelTarget.flight_snapshot?.arrival}
              </h2>

              <p>{cancelTarget.quantity} ticket(s)</p>

              <strong>{money(cancelTarget.total_price)}</strong>
            </div>

            <div className="at-cancel-actions">
              <button
                type="button"
                className="at-secondary"
                onClick={() => cancelDialogRef.current?.close()}
              >
                Keep reservation
              </button>

              <button
                type="button"
                className="at-danger"
                disabled={action.busy}
                onClick={() => {
                  cancelDialogRef.current?.close();
                  cancelBooking(cancelTarget);
                }}
              >
                Confirm cancellation
              </button>
            </div>
          </>
        )}
      </dialog>

      <Pager data={resource.data} page={page} onPage={setPage} />
    </Shell>
  );
}
