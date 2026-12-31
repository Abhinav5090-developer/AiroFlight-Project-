import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../../api/axios";
import "../../styles/airoTravelUpgrade.css";

const money = value => Number(value || 0).toLocaleString("en-IN", { style: "currency", currency: "INR" });
const message = error => JSON.stringify(error.response?.data || error.message);
const rows = data => Array.isArray(data) ? data : data?.results || [];

export default function Wallet() {
    const [summary, setSummary] = useState(null);
    const [history, setHistory] = useState(null);
    const [page, setPage] = useState(1);
    const [revision, setRevision] = useState(0);
    const [amount, setAmount] = useState("10000");
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState("");
    const [notice, setNotice] = useState("");
    // Preserve request ID through a network failure so a retry cannot double-credit.
    const [request, setRequest] = useState(null);

    useEffect(() => {
        const controller = new AbortController();
        Promise.all([
            api.get("travel/wallet/", { signal: controller.signal }),
            api.get("travel/wallet/transactions/", { params: { page }, signal: controller.signal }),
        ]).then(([a, b]) => {
            setSummary(a.data);
            setHistory(b.data);
        }).catch(err => {
            if (!controller.signal.aborted) setError(message(err));
        });
        return () => controller.abort();
    }, [page, revision]);

    async function recharge(e) {
        e.preventDefault();
        if (busy) return;
        setBusy(true);
        setError("");
        setNotice("");
        const pending = request && request.amount === amount
            ? request : { amount, request_id: crypto.randomUUID() };
        setRequest(pending);
        try {
            await api.post("travel/wallet/recharge/", pending);
            setRequest(null);
            setNotice("Demo wallet credited. No real money was charged.");
            setPage(1);
            setRevision(n => n + 1);
        } catch (err) {
            setError(message(err));
        } finally {
            setBusy(false);
        }
    }

    return (
        <main className="airo-travel">
            <nav className="at-nav">
                <Link to="/travel/search">Find flights</Link>
                <Link to="/travel/cart">Cart</Link>
                <Link to="/travel/bookings">My bookings</Link>
            </nav>
            <header className="at-header"><h1>My wallet</h1><p>Demonstration credits only. No real money.</p></header>
            {error && <p className="at-error" role="alert">{error}</p>}
            {notice && <p className="at-success" role="status">{notice}</p>}
            <section className="at-card">
                <h2>Available demo balance</h2>
                <p className="at-price">{summary ? money(summary.balance) : "Loading…"}</p>
                {summary?.demo_enabled && (
                    <form onSubmit={recharge}>
                        <label>Recharge amount (INR)
                            <input type="number" min="1" max="50000" step="0.01" required
                                value={amount} disabled={busy} onChange={e => { setAmount(e.target.value); setRequest(null); }} />
                        </label>
                        <div className="at-actions"><button disabled={busy}>Add demo money</button></div>
                    </form>
                )}
            </section>
            <section className="at-card">
                <h2>Transaction history</h2>
                {history && !rows(history).length && <p>No transactions.</p>}
                {rows(history).map(item => (
                    <article className="at-flight-bottom" key={item.id}>
                        <div><strong>{item.kind.replaceAll("_", " ")}</strong><small>{new Date(item.created_at).toLocaleString()}</small></div>
                        <div><strong>{money(item.amount)}</strong><small>Balance: {money(item.balance_after)}</small></div>
                    </article>
                ))}
                <div className="at-pagination">
                    <button disabled={!history?.previous} onClick={() => setPage(n => n - 1)}>Previous</button>
                    <span>Page {page}</span>
                    <button disabled={!history?.next} onClick={() => setPage(n => n + 1)}>Next</button>
                </div>
            </section>
        </main>
    );
}
