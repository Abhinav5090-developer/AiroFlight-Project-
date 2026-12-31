import { useEffect, useState } from "react";
import { adminApi, publicApi } from "../../api/axios";
import "../../styles/airoTravelUpgrade.css";
import "../../styles/Admin.css";
import {
    Search,
    ChevronLeft,
    ChevronRight
} from "lucide-react";

const configs = {
  airlines: {
    title: "Airlines",
    path: "airlines",
    fields: [
      ["airline_name", "Airline name"],
      ["airline_code", "Airline code"],
    ],
    name: "airline_name",
    code: "airline_code",
  },
  airports: {
    title: "Airports",
    path: "airports",
    fields: [
      ["airport_name", "Airport name"],
      ["airport_code", "Airport code"],
      ["city", "City"],
      ["country", "Country"],
    ],
    name: "airport_name",
    code: "airport_code",
  },
  aircraft: {
    title: "Aircraft",
    path: "aircrafts",
    fields: [
      ["aircraft_name", "Aircraft name"],
      ["registration_number", "Registration number"],
      ["airline", "Airline"],
      ["total_seats", "Total seats"],
    ],
    name: "aircraft_name",
    code: "registration_number",
  },
};
const rows = (data) => (Array.isArray(data) ? data : data?.results || []);
const errorText = (e) => JSON.stringify(e.response?.data || e.message);

export default function AdminCatalog({ kind }) {
  const config = configs[kind];
  const base = "admin/" + config.path + "/";
  const blank = () =>
    Object.fromEntries(config.fields.map(([key]) => [key, ""]));
  const [form, setForm] = useState(blank);
  const [editing, setEditing] = useState(null);
  const [data, setData] = useState(null);
  const [airlines, setAirlines] = useState([]);
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [deleted, setDeleted] = useState(false);
  const [revision, setRevision] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    if (kind !== "aircraft") return;
    const c = new AbortController();
    publicApi
      .get("travel/airlines/", { signal: c.signal })
      .then((r) => {
        if (!c.signal.aborted) setAirlines(rows(r.data));
      })
      .catch((e) => {
        if (!c.signal.aborted) setError(errorText(e));
      });
    return () => c.abort();
  }, [kind]);

  useEffect(() => {
    const c = new AbortController();
    adminApi
      .get(base + (deleted ? "deleted/" : ""), {
        params: { search, page, page_size: 10 },
        signal: c.signal,
      })
      .then((r) => {
        if (!c.signal.aborted) setData(r.data);
      })
      .catch((e) => {
        if (!c.signal.aborted) setError(errorText(e));
      });
    return () => c.abort();
  }, [base, deleted, search, page, revision]);

  function reset() {
    setEditing(null);
    setForm(blank());
  }
  function reload() {
    setRevision((n) => n + 1);
  }
  async function run(operation) {
    if (busy) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await operation();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  }
  function edit(item) {
    run(async () => {
      const { data: detail } = await adminApi.get(base + item.id + "/");
      setEditing(item.id);
      setForm(
        Object.fromEntries(
          config.fields.map(([key]) => [key, String(detail[key] ?? "")]),
        ),
      );
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  }
  function submit(e) {
    e.preventDefault();
    run(async () => {
      const payload = Object.fromEntries(
        Object.entries(form).map(([key, value]) => [key, value.trim()]),
      );
      if (kind === "aircraft") {
        payload.airline = Number(payload.airline);
        payload.total_seats = Number(payload.total_seats);
      }
      if (editing !== null) await adminApi.patch(base + editing + "/", payload);
      else await adminApi.post(base, payload);
      setNotice(editing !== null ? "Record updated." : "Record created.");
      reset();
      setPage(1);
      reload();
    });
  }
  function operate(item, operation) {
    const text =
      operation === "delete"
        ? "Soft-delete"
        : operation === "restore"
          ? "Restore"
          : item.is_active
            ? "Deactivate"
            : "Activate";
    if (!window.confirm(text + " " + item[config.name] + "?")) return;
    run(async () => {
      if (operation === "delete")
        await adminApi.delete(base + item.id + "/delete/");
      else if (operation === "restore")
        await adminApi.patch(base + item.id + "/restore/");
      else
        await adminApi.patch(base + item.id + "/status/", {
          is_active: !item.is_active,
        });
      setNotice("Record updated.");
      if (editing === item.id) reset();
      if (operation !== "status" && page > 1 && rows(data).length === 1)
        setPage((n) => n - 1);
      else reload();
    });
  }

  return (
    <div className="admin-catalog">
      <section className="admin-page-heading">
        <div>
          <span className="admin-eyebrow">FLIGHT OPERATIONS</span>

          <h1>
            {kind === "airports"
              ? "Airport Management"
              : kind === "airlines"
                ? "Airline Management"
                : "Aircraft Management"}
          </h1>

          <p>Manage your flight operations.</p>
        </div>
      </section>
      {error && (
        <p className="admin-alert" role="alert">
          {error}
        </p>
      )}
      {notice && (
        <p className="admin-notice" role="status">
          {notice}
        </p>
      )}
      {!deleted && (
    <form
        className="admin-panel admin-catalog-form"
        onSubmit={submit}
    >
        <h2>
            {editing !== null ? "Edit record" : "Add record"}
        </h2>

        <div className="admin-form-grid">

            {config.fields.map(([key, label]) => (
                <label key={key}>
                    {label}

                    {key === "airline" ? (
                        <select
                            value={form[key]}
                            onChange={(e) =>
                                setForm((s) => ({
                                    ...s,
                                    [key]: e.target.value
                                }))
                            }
                            required
                        >
                            <option value="">
                                Select airline
                            </option>

                            {form[key] &&
                                !airlines.some(
                                    (a) => String(a.id) === form[key]
                                ) && (
                                    <option value={form[key]}>
                                        Current airline #{form[key]}
                                    </option>
                                )}

                            {airlines.map((a) => (
                                <option key={a.id} value={a.id}>
                                    {a.airline_name} ({a.airline_code})
                                </option>
                            ))}
                        </select>
                    ) : (
                        <input
                            type={key === "total_seats" ? "number" : "text"}
                            placeholder={`Enter ${label.toLowerCase()}`}
                            min={key === "total_seats" ? 1 : undefined}
                            step={key === "total_seats" ? 1 : undefined}
                            value={form[key]}
                            required
                            onChange={(e) =>
                                setForm((s) => ({
                                    ...s,
                                    [key]: e.target.value
                                }))
                            }
                        />
                    )}
                </label>
            ))}

        </div>

        <div className="admin-form-actions">

            <button
                type="submit"
                className="admin-primary-btn"
                disabled={busy}
            >
                {editing !== null ? "Save changes" : "Create"}
            </button>

            {editing !== null && (
                <button
                    type="button"
                    className="admin-row-action"
                    onClick={reset}
                >
                    Cancel
                </button>
            )}

        </div>

    </form>
)}

      <section className="admin-panel">

    <div className="admin-panel-heading">
        <div>
            <h2>{config.title} directory</h2>
            <p>Search and manage records.</p>
        </div>

        <div className="admin-record-tabs">

            <button
                type="button"
                className="admin-row-action"
                aria-pressed={!deleted}
                onClick={() => {
                    setDeleted(false);
                    setPage(1);
                    setData(null);
                    reload();
                }}
            >
                Current records
            </button>

            <button
                type="button"
                className="admin-row-action"
                aria-pressed={deleted}
                onClick={() => {
                    setDeleted(true);
                    setPage(1);
                    setData(null);
                    reset();
                    reload();
                }}
            >
                Deleted records
            </button>

        </div>
    </div>

    {/* Search */}

    <div className="admin-table-tools">
        <label className="admin-search">

            <Search size={17} />

            <input
                placeholder={`Search ${config.title.toLowerCase()}...`}
                aria-label={`Search ${config.title}`}
                value={search}
                onChange={(e) => {
                    setSearch(e.target.value);
                    setPage(1);
                }}
            />

        </label>
    </div>

    {/* Records table */}

    <div className="admin-table-wrap">

        <table className="admin-user-table">

            <thead>
                <tr>
                    <th>Name</th>
                    <th>Code / Registration</th>

                    {kind !== "airlines" && (
                        <th>Details</th>
                    )}

                    <th>Status</th>
                    <th>Actions</th>
                </tr>
            </thead>

            <tbody>

                {!data && (
                    <tr>
                        <td
                            colSpan={kind === "airlines" ? 4 : 5}
                            className="admin-table-state"
                        >
                            Loading records...
                        </td>
                    </tr>
                )}

                {data && rows(data).length === 0 && (
                    <tr>
                        <td
                            colSpan={kind === "airlines" ? 4 : 5}
                            className="admin-table-state"
                        >
                            No records found.
                        </td>
                    </tr>
                )}

                {rows(data).map((item) => (

                    <tr key={item.id}>

                        <td>
                            <strong>{item[config.name]}</strong>
                        </td>

                        <td>{item[config.code]}</td>

                        {kind === "airports" && (
                            <td>
                                {item.city}, {item.country}
                            </td>
                        )}

                        {kind === "aircraft" && (
                            <td>{item.total_seats} seats</td>
                        )}

                        <td>
                            <span
                                className={`admin-status ${
                                    !deleted && item.is_active
                                        ? "active"
                                        : "inactive"
                                }`}
                            >
                                <span />

                                {deleted
                                    ? "Deleted"
                                    : item.is_active
                                    ? "Active"
                                    : "Inactive"}
                            </span>
                        </td>

                        <td>

                            <div className="admin-record-actions">

                                {deleted ? (

                                    <button
                                        type="button"
                                        className="admin-row-action"
                                        disabled={busy}
                                        onClick={() => operate(item, "restore")}
                                    >
                                        Restore
                                    </button>

                                ) : (

                                    <>
                                        <button
                                            type="button"
                                            className="admin-row-action"
                                            disabled={busy}
                                            onClick={() => edit(item)}
                                        >
                                            Edit
                                        </button>

                                        <button
                                            type="button"
                                            className="admin-row-action"
                                            disabled={busy}
                                            onClick={() => operate(item, "status")}
                                        >
                                            {item.is_active
                                                ? "Deactivate"
                                                : "Activate"}
                                        </button>

                                        <button
                                            type="button"
                                            className="admin-delete-button"
                                            disabled={busy}
                                            onClick={() => operate(item, "delete")}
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
            {data
                ? `${data.count ?? rows(data).length} records`
                : "Loading..."}
        </span>

        <div className="admin-pagination">

            <button
                aria-label="Previous page"
                disabled={!data?.previous}
                onClick={() => setPage((n) => n - 1)}
            >
                <ChevronLeft size={17} />
            </button>

            <span>Page {page}</span>

            <button
                aria-label="Next page"
                disabled={!data?.next}
                onClick={() => setPage((n) => n + 1)}
            >
                <ChevronRight size={17} />
            </button>

        </div>

    </footer>

</section>
</div>
);
}