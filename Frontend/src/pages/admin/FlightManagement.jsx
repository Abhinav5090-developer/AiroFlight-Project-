import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { adminApi, publicApi } from "../../api/axios";
import usePageState from "../../hooks/usePageState";

import {
    Search,
    ChevronLeft,
    ChevronRight
} from "lucide-react";

import "../../styles/Admin.css";

const empty = {
    flight_number: "", aircraft: "", departure_airport: "", arrival_airport: "",
    departure_time: "", arrival_time: "", description: "", status: "draft"
};
const rows = data => Array.isArray(data) ? data : data?.results || [];
const errorText = error => JSON.stringify(error.response?.data || error.message);
const localInput = value => {
    if (!value) return "";
    const d = new Date(value);
    return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
};
const displayDate = value => value ? new Date(value).toLocaleString() : "—";

export default function FlightManagement() {
    const [flights, setFlights] = useState(null);
    const [airports, setAirports] = useState([]);
    const [aircraft, setAircraft] = useState([]);
    const [form, setForm] = useState(empty);
    const [editing, setEditing] = useState(null);
    const [search, setSearch] = useState("");
    const [ordering, setOrdering] = useState("-created_at");
    const [deleted, setDeleted] = useState(false);
    const [page, setPage] = usePageState("page", 1);
    const [revision, setRevision] = useState(0);
    const [busy, setBusy] = useState(false);
    const [loading, setLoading] = useState(true);
    const [catalogError, setCatalogError] = useState("");
    const [error, setError] = useState("");
    const [notice, setNotice] = useState("");

    useEffect(() => {
        const controller = new AbortController();
        // Airport catalog is public; aircraft data is admin-only.
        async function loadCatalogs() {
            const ap = await publicApi.get("travel/airports/", { signal: controller.signal });
            const all = [];
            let p = 1;
            while (true) {
                const res = await adminApi.get("admin/aircrafts/", {
                    params: { page: p, page_size: 100 }, signal: controller.signal
                });
                all.push(...rows(res.data));
                if (!res.data.next) break;
                p += 1;
            }
            if (!controller.signal.aborted) {
                setAirports(rows(ap.data));
                setAircraft(all.filter(a => a.is_active && !a.is_deleted));
            }
        }
        loadCatalogs().catch(e => {
            if (!controller.signal.aborted) setCatalogError(errorText(e));
        });
        return () => controller.abort();
    }, []);

    useEffect(() => {
        const controller = new AbortController();
        const endpoint = deleted ? "admin/flights/deleted/" : "admin/flights/";
        adminApi.get(endpoint, {
            params: { search, ordering, page, page_size: 10 }, signal: controller.signal
        }).then(res => {
            if (!controller.signal.aborted) { setFlights(res.data); setLoading(false); }
        }).catch(e => {
            if (!controller.signal.aborted) { setError(errorText(e)); setFlights(null); setLoading(false); }
        });
        return () => controller.abort();
    }, [search, ordering, deleted, page, revision]);

    function reload() { setLoading(true); setRevision(n => n + 1); }
    function reset() { setEditing(null); setForm(empty); }
    function change(e) { setForm(old => ({ ...old, [e.target.name]: e.target.value })); }

    async function perform(work) {
        if (busy) return;
        setBusy(true); setError(""); setNotice("");
        try { await work(); }
        catch (e) { setError(errorText(e)); }
        finally { setBusy(false); }
    }

    function edit(id) {
        perform(async () => {
            const { data: f } = await adminApi.get("admin/flights/" + id + "/");
            setEditing(id);
            setForm({
                flight_number: f.flight_number || "",
                aircraft: String(f.aircraft),
                departure_airport: String(f.departure_airport),
                arrival_airport: String(f.arrival_airport),
                departure_time: localInput(f.departure_time),
                arrival_time: localInput(f.arrival_time),
                description: f.description || "",
                status: f.status || "draft"
            });
            window.scrollTo({ top: 0, behavior: "smooth" });
        });
    }

    function save(e) {
        e.preventDefault();
        if (form.departure_airport === form.arrival_airport) {
            setError("Departure and arrival airports must be different."); return;
        }
        if (new Date(form.arrival_time) <= new Date(form.departure_time)) {
            setError("Arrival must be after departure."); return;
        }
        perform(async () => {
            const payload = {
                ...form,
                flight_number: form.flight_number.trim().toUpperCase(),
                aircraft: Number(form.aircraft),
                departure_airport: Number(form.departure_airport),
                arrival_airport: Number(form.arrival_airport),
                departure_time: new Date(form.departure_time).toISOString(),
                arrival_time: new Date(form.arrival_time).toISOString()
            };
            if (editing !== null) await adminApi.patch("admin/flights/" + editing + "/", payload);
            else await adminApi.post("admin/flights/", payload);
            setNotice(editing !== null ? "Flight updated." : "Flight added.");
            reset(); setDeleted(false); setPage(1); reload();
        });
    }

    function remove(f) {
        if (!window.confirm("Soft-delete flight " + f.flight_number + "?")) return;
        perform(async () => {
            await adminApi.delete("admin/flights/" + f.id + "/delete/");
            if (editing === f.id) reset();
            setNotice("Flight deleted.");
            if (page > 1 && rows(flights).length === 1) { setLoading(true); setPage(n => n - 1); }
            else reload();
        });
    }

    function restore(f) {
        if (!window.confirm("Restore flight " + f.flight_number + "?")) return;
        perform(async () => {
            await adminApi.patch("admin/flights/" + f.id + "/restore/");
            setNotice("Flight restored.");
            if (page > 1 && rows(flights).length === 1) { setLoading(true); setPage(n => n - 1); }
            else reload();
        });
    }

    const airportOptions = airports.map(a => (
        <option key={a.id} value={a.id}>{a.city} ({a.airport_code}) — {a.airport_name}</option>
    ));

    return (
    <div className="admin-catalog admin-flight-management">

        {/* Page heading */}

        <section className="admin-page-heading">
            <div>
                <span className="admin-eyebrow">
                    FLIGHT OPERATIONS
                </span>

                <h1>Flight Management</h1>

                <p>
                    Manage flight schedules and aircraft assignments.
                </p>
            </div>
        </section>


        {/* Messages */}

        {error && (
            <p className="admin-alert admin-alert-inline" role="alert">
                {error}
            </p>
        )}

        {catalogError && (
            <p className="admin-alert admin-alert-inline" role="alert">
                Could not load choices: {catalogError}
            </p>
        )}

        {notice && (
            <p className="admin-notice" role="status">
                {notice}
            </p>
        )}


        {/* Flight form */}

        {!deleted && (

            <form
                className="admin-panel admin-catalog-form"
                onSubmit={save}
            >

                <h2>
                    {editing !== null
                        ? "Edit flight #" + editing
                        : "Create new flight"}
                </h2>

                <div className="admin-form-grid">

                    <label>
                        Flight number

                        <input
                            name="flight_number"
                            placeholder="e.g. AI102"
                            value={form.flight_number}
                            onChange={change}
                            required
                        />
                    </label>


                    <label>
                        Aircraft

                        <select
                            name="aircraft"
                            value={form.aircraft}
                            onChange={change}
                            required
                        >
                            <option value="">Select aircraft</option>

                            {form.aircraft &&
                                !aircraft.some(
                                    (a) => String(a.id) === form.aircraft
                                ) && (
                                    <option value={form.aircraft}>
                                        Current aircraft #{form.aircraft}
                                    </option>
                                )}

                            {aircraft.map((a) => (
                                <option key={a.id} value={a.id}>
                                    {a.aircraft_name} — {a.registration_number}
                                    {a.airline_name
                                        ? " — " + a.airline_name
                                        : ""}
                                </option>
                            ))}
                        </select>
                    </label>


                    <label>
                        Departure airport

                        <select
                            name="departure_airport"
                            value={form.departure_airport}
                            onChange={change}
                            required
                        >
                            <option value="">Select airport</option>

                            {form.departure_airport &&
                                !airports.some(
                                    (a) =>
                                        String(a.id) === form.departure_airport
                                ) && (
                                    <option value={form.departure_airport}>
                                        Current airport #{form.departure_airport}
                                    </option>
                                )}

                            {airportOptions}
                        </select>
                    </label>


                    <label>
                        Arrival airport

                        <select
                            name="arrival_airport"
                            value={form.arrival_airport}
                            onChange={change}
                            required
                        >
                            <option value="">Select airport</option>

                            {form.arrival_airport &&
                                !airports.some(
                                    (a) =>
                                        String(a.id) === form.arrival_airport
                                ) && (
                                    <option value={form.arrival_airport}>
                                        Current airport #{form.arrival_airport}
                                    </option>
                                )}

                            {airportOptions}
                        </select>
                    </label>


                    <label>
                        Departure time (local)

                        <input
                            type="datetime-local"
                            name="departure_time"
                            value={form.departure_time}
                            onChange={change}
                            required
                        />
                    </label>


                    <label>
                        Arrival time (local)

                        <input
                            type="datetime-local"
                            name="arrival_time"
                            value={form.arrival_time}
                            onChange={change}
                            required
                        />
                    </label>


                    <label>
                        Status

                        <select
                            name="status"
                            value={form.status}
                            onChange={change}
                        >
                            {!["draft", "scheduled"].includes(form.status) && (
                                <option value={form.status}>
                                    {form.status}
                                </option>
                            )}

                            <option value="draft">Draft</option>
                            <option value="scheduled">Scheduled</option>
                        </select>
                    </label>


                    <label>
                        Description

                        <input
                            name="description"
                            placeholder="Enter flight description"
                            value={form.description}
                            onChange={change}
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
                            Cancel editing
                        </button>
                    )}

                    <button
                        type="submit"
                        className="admin-primary-btn"
                        disabled={busy || !!catalogError}
                    >
                        {busy
                            ? "Saving..."
                            : editing !== null
                            ? "Save changes"
                            : "Create flight"}
                    </button>

                </div>

            </form>

        )}


        {/* Flight directory */}

        <section className="admin-panel">

            <div className="admin-panel-heading">

                <div>
                    <h2>Flight directory</h2>
                    <p>Search and manage flight schedules.</p>
                </div>

                <div className="admin-record-tabs">

                    <button
                        type="button"
                        className="admin-row-action"
                        aria-pressed={!deleted}
                        onClick={() => {
                            setLoading(true);
                            setDeleted(false);
                            setPage(1);
                            setOrdering("-created_at");
                            reload();
                        }}
                    >
                        Current flights
                    </button>

                    <button
                        type="button"
                        className="admin-row-action"
                        aria-pressed={deleted}
                        onClick={() => {
                            setLoading(true);
                            setDeleted(true);
                            setPage(1);
                            setOrdering("-updated_at");
                            reset();
                            reload();
                        }}
                    >
                        Deleted flights
                    </button>

                </div>

            </div>


            {/* Search and sorting */}

            <div className="admin-table-tools">

                <label className="admin-search">

                    <Search size={17} />

                    <input
                        value={search}
                        aria-label="Search flights"
                        placeholder="Flight number, airline or airport"
                        onChange={(e) => {
                            setLoading(true);
                            setSearch(e.target.value);
                            setPage(1);
                        }}
                    />

                </label>

                <label className="admin-filter">

                    <select
                        aria-label="Sort flights"
                        value={ordering}
                        onChange={(e) => {
                            setLoading(true);
                            setOrdering(e.target.value);
                            setPage(1);
                        }}
                    >
                        <option
                            value={deleted ? "-updated_at" : "-created_at"}
                        >
                            Latest records
                        </option>

                        <option value="departure_time">
                            Earliest departure
                        </option>

                        <option value="-departure_time">
                            Latest departure
                        </option>

                        <option value="flight_number">
                            Flight number
                        </option>
                    </select>

                </label>

            </div>


            {/* Flight table */}

            <div className="admin-table-wrap">

                <table className="admin-user-table">

                    <thead>
                        <tr>
                            <th>Flight</th>
                            <th>Route</th>
                            <th>Departure</th>
                            <th>Arrival</th>
                            <th>Status</th>
                            <th>Actions</th>
                        </tr>
                    </thead>

                    <tbody>

                        {loading && (
                            <tr>
                                <td colSpan={6} className="admin-table-state">
                                    <span className="admin-spinner" />
                                    Loading flights...
                                </td>
                            </tr>
                        )}

                        {!loading && flights && !rows(flights).length && (
                            <tr>
                                <td colSpan={6} className="admin-table-state">
                                    No matching flights.
                                </td>
                            </tr>
                        )}

                        {!loading && rows(flights).map((f) => (

                            <tr key={f.id}>

                                <td>
                                    <div className="admin-flight-name">

                                        <strong>{f.flight_number}</strong>

                                        <small>{f.airline_name}</small>

                                        <small>{f.aircraft_name}</small>

                                    </div>
                                </td>

                                <td>
                                    <div className="admin-flight-route">
                                        <span>{f.departure_airport_name}</span>
                                        <span>↓</span>
                                        <span>{f.arrival_airport_name}</span>
                                    </div>
                                </td>

                                <td>{displayDate(f.departure_time)}</td>

                                <td>{displayDate(f.arrival_time)}</td>

                                <td>

                                    <span
                                        className={`admin-status ${
                                            !deleted &&
                                            f.status === "scheduled" &&
                                            f.is_active !== false
                                                ? "active"
                                                : "inactive"
                                        }`}
                                    >
                                        <span />

                                        {deleted ? "Deleted" : f.status}

                                        {!deleted && f.is_active === false
                                            ? " · Inactive"
                                            : ""}

                                    </span>

                                </td>

                                <td>

                                    <div className="admin-record-actions">

                                        {deleted ? (

                                            <button
                                                type="button"
                                                className="admin-row-action"
                                                disabled={busy}
                                                onClick={() => restore(f)}
                                            >
                                                Restore
                                            </button>

                                        ) : (

                                            <>
                                                <button
                                                    type="button"
                                                    className="admin-row-action"
                                                    disabled={busy}
                                                    onClick={() => edit(f.id)}
                                                >
                                                    Edit
                                                </button>

                                                <Link
                                                    className="admin-row-action"
                                                    to={`/admin/flights/${f.id}/fares`}
                                                >
                                                    Fares &amp; Seats
                                                </Link>

                                                <button
                                                    type="button"
                                                    className="admin-delete-button"
                                                    disabled={busy}
                                                    onClick={() => remove(f)}
                                                >
                                                    Delete
                                                </button>
                                            </>

                                        )}

                                    </div>

                                </td>

                            </tr>

                        ))}

                    </tbody>

                </table>

            </div>


            {/* Pagination */}

            <footer className="admin-table-footer">

                <span>
                    {loading
                        ? "Loading..."
                        : `${flights?.count ?? rows(flights).length} flights`}
                </span>

                <div className="admin-pagination">

                    <button
                        aria-label="Previous page"
                        disabled={loading || !flights?.previous}
                        onClick={() => {
                            setLoading(true);
                            setPage((n) => n - 1);
                        }}
                    >
                        <ChevronLeft size={17} />
                    </button>

                    <span>Page {page}</span>

                    <button
                        aria-label="Next page"
                        disabled={loading || !flights?.next}
                        onClick={() => {
                            setLoading(true);
                            setPage((n) => n + 1);
                        }}
                    >
                        <ChevronRight size={17} />
                    </button>

                </div>

            </footer>

        </section>

    </div>
);
}