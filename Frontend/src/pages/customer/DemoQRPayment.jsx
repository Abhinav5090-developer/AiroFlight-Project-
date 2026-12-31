import { useEffect, useState } from "react";







const API_URL = (
  import.meta.env.VITE_API_URL?.trim() ||
  `http://${window.location.hostname}:8000/api`
).replace(/\/+$/, "");

async function paymentRequest(token, action, signal) {
  const response = await fetch(`${API_URL}/travel/bookings/demo-qr/verify/`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ token, action }),
    signal,
  });

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(
      data?.detail ||
        (Array.isArray(data) ? data[0] : null) ||
        "Payment request failed.",
    );
  }

  return data;
}

export default function DemoQRPayment() {
  const token = new URLSearchParams(window.location.hash.slice(1)).get("token");

  const [payment, setPayment] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(token ? "" : "Invalid payment link.");

  useEffect(() => {
    if (!token) return;

    const controller = new AbortController();

    paymentRequest(token, "preview", controller.signal)
      .then(setPayment)
      .catch((err) => {
        if (err.name !== "AbortError") {
          setError(err.message);
        }
      });

    return () => controller.abort();
  }, [token]);

  async function pay() {
    if (busy) return;

    setBusy(true);
    setError("");

    try {
      const data = await paymentRequest(token, "pay");

      setPayment(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="at-page">
      <section
        className="at-card"
        style={{
          maxWidth: 420,
          margin: "40px auto",
          padding: 24,
          textAlign: "center",
        }}
      >
        <h1>AiroFlight</h1>
        <h3>Demo Payment</h3>

        {error && <p className="at-error">{error}</p>}

        {!payment && !error && <p>Loading payment...</p>}

        {payment && (
          <>
            <h2>₹{Number(payment.amount).toLocaleString("en-IN")}</h2>

            {payment.status === "confirmed" ? (
              <h3 className="at-success">Booking confirmed!</h3>
            ) : payment.status === "pending" ? (
              <button disabled={busy} onClick={pay}>
                {busy ? "Processing..." : "Pay Now — Demo"}
              </button>
            ) : (
              <p>Payment is no longer available.</p>
            )}
          </>
        )}

        <p>No real money will be deducted.</p>
      </section>
    </div>
  );
}
