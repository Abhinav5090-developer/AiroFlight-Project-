import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useLocation, } from "react-router-dom";
import {
  Activity,
  ArrowDown,
  ArrowUp,
  ChevronLeft,
  ChevronRight,

  Clock3,
  Mail,
  Search,
  ShieldCheck,
  Trash2,
  UserCheck,
  UserRoundX,
  UsersRound,
  X,

} from "lucide-react";
import { adminApi } from "../../api/axios";
import "../../styles/Admin.css";

const PAGE_SIZE = 10;

function formatDate(value) {
  if (!value) return "—";
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
  }).format(new Date(value));
}

function getErrorMessage(error, fallback) {
  const data = error.response?.data;
  return data?.detail || data?.message || data?.error || fallback;
}

export default function AdminDashboard() {
  const { pathname } = useLocation();

  const isUsersView = pathname === "/admin/users";

  const [summary, setSummary] = useState(null);
  const [users, setUsers] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [ordering, setOrdering] = useState("-date_joined");
  const [selectedUser, setSelectedUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [listLoading, setListLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [statusUpdating, setStatusUpdating] = useState(false);
  const [confirmingDelete, setConfirmingDelete] = useState(false);
  const [deletingUser, setDeletingUser] = useState(false);

  const loadSummary = useCallback(async () => {
    try {
      const response = await adminApi.get("/admin/dashboard/");
      setSummary(response.data);
    } catch (requestError) {
      setError(
        getErrorMessage(requestError, "Could not load dashboard summary."),
      );
    }
  }, []);

  const loadUsers = useCallback(async () => {
    setListLoading(true);
    setError("");
    try {
      const params = { page, page_size: PAGE_SIZE, ordering };
      if (search.trim()) params.search = search.trim();
      if (statusFilter !== "all") params.status = statusFilter;
      const response = await adminApi.get("/admin/users/", { params });
      setUsers(response.data.results || []);
      setCount(response.data.count || 0);
    } catch (requestError) {
      setError(
        getErrorMessage(requestError, "Could not load customer accounts."),
      );
    } finally {
      setListLoading(false);
    }
  }, [ordering, page, search, statusFilter]);

  useEffect(() => {
    let active = true;
    adminApi
      .get("/admin/dashboard/")
      .then((response) => {
        if (active) setSummary(response.data);
      })
      .catch((requestError) => {
        if (active)
          setError(
            getErrorMessage(requestError, "Could not load dashboard summary."),
          );
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const timeout = window.setTimeout(() => {
      loadUsers();
    }, 250);
    return () => window.clearTimeout(timeout);
  }, [loadUsers]);

  const totalPages = Math.max(1, Math.ceil(count / PAGE_SIZE));
  const currentRange = useMemo(() => {
    if (!count) return "0 customers";
    const start = (page - 1) * PAGE_SIZE + 1;
    return `${start}–${Math.min(page * PAGE_SIZE, count)} of ${count}`;
  }, [count, page]);

  const toggleOrdering = (field) => {
    setOrdering((current) => (current === field ? `-${field}` : field));
    setPage(1);
  };

  const openUser = async (user) => {
    setConfirmingDelete(false);
    setSelectedUser({ ...user, loading: true });
    try {
      const response = await adminApi.get(`/admin/users/${user.id}/`);
      setSelectedUser(response.data);
    } catch (requestError) {
      setSelectedUser({
        ...user,
        detailError: getErrorMessage(
          requestError,
          "Could not load account details.",
        ),
      });
    }
  };

  const updateUserStatus = async (user) => {
    setStatusUpdating(true);
    setError("");
    setNotice("");
    try {
      await adminApi.patch(`/admin/users/${user.id}/status/`, {
        is_active: !user.is_active,
      });
      setNotice(
        `${user.username} is now ${user.is_active ? "blocked" : "unblocked"}.`,
      );
      setSelectedUser((current) =>
        current?.id === user.id
          ? { ...current, is_active: !user.is_active }
          : current,
      );
      await Promise.all([loadUsers(), loadSummary()]);
    } catch (requestError) {
      setError(getErrorMessage(requestError, "Could not update this account."));
    } finally {
      setStatusUpdating(false);
    }
  };

  const deleteUser = async () => {
    if (!selectedUser) return;

    const username = selectedUser.username;
    setDeletingUser(true);
    setError("");
    setNotice("");
    try {
      await adminApi.delete(`/admin/users/${selectedUser.id}/`);
      setSelectedUser(null);
      setConfirmingDelete(false);
      setNotice(`@${username} was permanently deleted.`);
      await loadSummary();

      if (users.length === 1 && page > 1) {
        setPage((current) => current - 1);
      } else {
        await loadUsers();
      }
    } catch (requestError) {
      setError(getErrorMessage(requestError, "Could not delete this account."));
    } finally {
      setDeletingUser(false);
    }
  };

  return (
      <>
          <section className="admin-page-heading">
            <div>
              <span className="admin-eyebrow">
                {isUsersView ? "CUSTOMER DIRECTORY" : "OVERVIEW"}
              </span>
              <h1>{isUsersView ? "Customer accounts" : "Good day, Admin"}</h1>
              <p>
                {isUsersView
                  ? "Review customer access and account details."
                  : "Here’s what’s happening across your customer community."}
              </p>
            </div>
            <div className="admin-live-badge">
              <span /> SYSTEM OPERATIONAL
            </div>
          </section>

          {error && (
            <div className="admin-alert admin-alert-inline" role="alert">
              {error}
              <button aria-label="Dismiss error" onClick={() => setError("")}>
                <X size={16} />
              </button>
            </div>
          )}
          {notice && (
            <div className="admin-notice" role="status">
              {notice}
              <button
                aria-label="Dismiss message"
                onClick={() => setNotice("")}
              >
                <X size={16} />
              </button>
            </div>
          )}

          <section
            className="admin-stat-grid"
            aria-label="Customer account summary"
          >
            <article className="admin-stat-card">
              <span className="admin-stat-icon blue">
                <UsersRound size={19} />
              </span>
              <span className="admin-stat-label">Total customers</span>
              <strong>
                {loading ? "—" : (summary?.total_customers ?? "—")}
              </strong>
              <small>Registered customer accounts</small>
            </article>
            <article className="admin-stat-card">
              <span className="admin-stat-icon green">
                <UserCheck size={19} />
              </span>
              <span className="admin-stat-label">Active accounts</span>
              <strong>
                {loading ? "—" : (summary?.active_customers ?? "—")}
              </strong>
              <small>Can sign in to AeroFlight</small>
            </article>
            <article className="admin-stat-card">
              <span className="admin-stat-icon amber">
                <UserRoundX size={19} />
              </span>
              <span className="admin-stat-label">Inactive accounts</span>
              <strong>
                {loading ? "—" : (summary?.inactive_customers ?? "—")}
              </strong>
              <small>Access currently disabled</small>
            </article>
            <article className="admin-stat-card">
              <span className="admin-stat-icon violet">
                <Activity size={19} />
              </span>
              <span className="admin-stat-label">Joined this week</span>
              <strong>
                {loading ? "—" : (summary?.joined_this_week ?? "—")}
              </strong>
              <small>New accounts in the last 7 days</small>
            </article>
          </section>

          <section className="admin-panel">
            <div className="admin-panel-heading">
              <div>
                <h2>{isUsersView ? "All customers" : "Recent customers"}</h2>
                <p>
                  {isUsersView
                    ? "Search, review and manage customer access."
                    : "The latest accounts registered on your platform."}
                </p>
              </div>
              {!isUsersView && (
                <Link className="admin-text-link" to="/admin/users">
                  View all customers <ChevronRight size={16} />
                </Link>
              )}
            </div>

            <div className="admin-table-tools">
              <label className="admin-search">
                <Search size={17} />
                <input
                  value={search}
                  onChange={(event) => {
                    setSearch(event.target.value);
                    setPage(1);
                  }}
                  placeholder="Search name, username or email"
                  aria-label="Search customers"
                />
              </label>
              <label className="admin-filter">
                <span className="sr-only">Filter by account status</span>
                <select
                  value={statusFilter}
                  onChange={(event) => {
                    setStatusFilter(event.target.value);
                    setPage(1);
                  }}
                >
                  <option value="all">All statuses</option>
                  <option value="active">Active</option>
                  <option value="inactive">Inactive</option>
                </select>
              </label>
            </div>

            <div className="admin-table-wrap">
              <table className="admin-user-table">
                <thead>
                  <tr>
                    <th>
                      <button onClick={() => toggleOrdering("username")}>
                        CUSTOMER{" "}
                        {ordering.replace("-", "") === "username" ? (
                          ordering.startsWith("-") ? (
                            <ArrowDown size={13} />
                          ) : (
                            <ArrowUp size={13} />
                          )
                        ) : null}
                      </button>
                    </th>
                    <th>EMAIL ADDRESS</th>
                    <th>
                      <button onClick={() => toggleOrdering("date_joined")}>
                        JOINED{" "}
                        {ordering.replace("-", "") === "date_joined" ? (
                          ordering.startsWith("-") ? (
                            <ArrowDown size={13} />
                          ) : (
                            <ArrowUp size={13} />
                          )
                        ) : null}
                      </button>
                    </th>
                    <th>STATUS</th>
                    <th>
                      <span className="sr-only">Actions</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {listLoading && (
                    <tr>
                      <td colSpan="5" className="admin-table-state">
                        <span className="admin-spinner" /> Loading customers…
                      </td>
                    </tr>
                  )}
                  {!listLoading && users.length === 0 && (
                    <tr>
                      <td colSpan="5" className="admin-table-state">
                        No customers match your search.
                      </td>
                    </tr>
                  )}
                  {!listLoading &&
                    users.map((user) => (
                      <tr key={user.id}>
                        <td>
                          <button
                            className="admin-customer-cell"
                            onClick={() => openUser(user)}
                          >
                            <span className="admin-customer-avatar">
                              {(user.first_name || user.username || "?")
                                .charAt(0)
                                .toUpperCase()}
                            </span>
                            <span>
                              <b>
                                {[user.first_name, user.last_name]
                                  .filter(Boolean)
                                  .join(" ") || user.username}
                              </b>
                              <small>@{user.username}</small>
                            </span>
                          </button>
                        </td>
                        <td className="admin-email-cell">{user.email}</td>
                        <td className="admin-date-cell">
                          <Clock3 size={14} />
                          {formatDate(user.date_joined)}
                        </td>
                        <td>
                          <span
                            className={`admin-status ${user.is_active ? "active" : "inactive"}`}
                          >
                            <span />
                            {user.is_active ? "Active" : "Inactive"}
                          </span>
                        </td>
                        <td>
                          <button
                            className="admin-row-action"
                            onClick={() => openUser(user)}
                          >
                            View
                          </button>
                        </td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>

            <footer className="admin-table-footer">
              <span>{currentRange} shown</span>
              <div className="admin-pagination">
                <button
                  aria-label="Previous page"
                  disabled={page <= 1 || listLoading}
                  onClick={() => setPage((current) => Math.max(1, current - 1))}
                >
                  <ChevronLeft size={17} />
                </button>
                <span>
                  Page {page} of {totalPages}
                </span>
                <button
                  aria-label="Next page"
                  disabled={page >= totalPages || listLoading}
                  onClick={() =>
                    setPage((current) => Math.min(totalPages, current + 1))
                  }
                >
                  <ChevronRight size={17} />
                </button>
              </div>
            </footer>
          </section>

          <footer className="admin-page-footer">
            <span>© {new Date().getFullYear()} AeroFlight Administration</span>
            <span>
              <ShieldCheck size={14} /> Secure workspace
            </span>
          </footer>

      {selectedUser && (
        <div
          className="admin-modal-backdrop"
          role="presentation"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) {
              setSelectedUser(null);
              setConfirmingDelete(false);
            }
          }}
        >
          <section
            className="admin-user-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="user-modal-title"
          >
            <button
              className="admin-modal-close"
              aria-label="Close account details"
              onClick={() => {
                setSelectedUser(null);
                setConfirmingDelete(false);
              }}
            >
              <X size={19} />
            </button>
            <div className="admin-modal-avatar">
              {(selectedUser.first_name || selectedUser.username || "?")
                .charAt(0)
                .toUpperCase()}
            </div>
            <span className="admin-eyebrow">CUSTOMER PROFILE</span>
            <h2 id="user-modal-title">
              {selectedUser.loading
                ? "Loading account…"
                : [selectedUser.first_name, selectedUser.last_name]
                    .filter(Boolean)
                    .join(" ") || selectedUser.username}
            </h2>
            <p className="admin-modal-username">@{selectedUser.username}</p>
            {selectedUser.detailError && (
              <div className="admin-alert" role="alert">
                {selectedUser.detailError}
              </div>
            )}
            <div className="admin-detail-list">
              <div>
                <Mail size={16} />
                <span>
                  <small>Email address</small>
                  {selectedUser.email}
                </span>
              </div>
              <div>
                <Clock3 size={16} />
                <span>
                  <small>Joined</small>
                  {formatDate(selectedUser.date_joined)}
                </span>
              </div>
              <div>
                <ShieldCheck size={16} />
                <span>
                  <small>Account status</small>
                  <b
                    className={`admin-status-text ${selectedUser.is_active ? "active" : "inactive"}`}
                  >
                    {selectedUser.is_active ? "Active" : "Inactive"}
                  </b>
                </span>
              </div>
            </div>
            {confirmingDelete ? (
              <div
                className="admin-delete-confirm"
                role="alertdialog"
                aria-label="Confirm customer deletion"
              >
                <strong>Delete @{selectedUser.username} permanently?</strong>
                <p>
                  This removes the customer account and its related profile and
                  addresses. This cannot be undone.
                </p>
                <div>
                  <button
                    className="admin-delete-cancel"
                    type="button"
                    disabled={deletingUser}
                    onClick={() => setConfirmingDelete(false)}
                  >
                    Cancel
                  </button>
                  <button
                    className="admin-delete-confirm-button"
                    type="button"
                    disabled={deletingUser}
                    onClick={deleteUser}
                  >
                    {deletingUser ? "Deleting…" : "Delete permanently"}
                  </button>
                </div>
              </div>
            ) : (
              <div className="admin-modal-actions">
                <button
                  className={`admin-status-button ${selectedUser.is_active ? "deactivate" : "activate"}`}
                  disabled={
                    selectedUser.loading ||
                    statusUpdating ||
                    deletingUser ||
                    Boolean(selectedUser.detailError)
                  }
                  onClick={() => updateUserStatus(selectedUser)}
                >
                  {statusUpdating
                    ? "Updating…"
                    : selectedUser.is_active
                      ? "Block account"
                      : "Unblock account"}
                </button>
                <button
                  className="admin-delete-button"
                  type="button"
                  disabled={
                    selectedUser.loading ||
                    statusUpdating ||
                    deletingUser ||
                    Boolean(selectedUser.detailError)
                  }
                  onClick={() => setConfirmingDelete(true)}
                >
                  <Trash2 size={15} />
                  Delete account
                </button>
              </div>
            )}
          </section>
        </div>
      )}
    </>
  );
}
