import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../../context/useAuth";
import { errorText } from "../../api/airoClient";
export default function AiroLogin() {
  const { login } = useAuth(),
    navigate = useNavigate();
  const [username, U] = useState(""),
    [password, P] = useState(""),
    [error, E] = useState(""),
    [busy, B] = useState(false);
  return (
    <section className="airo-panel">
      <h1>Sign in</h1>
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          B(true);
          E("");
          try {
            await login(username, password);
            navigate("/", { replace: true });
          } catch (e) {
            E(errorText(e));
          } finally {
            B(false);
          }
        }}
      >
        <label>
          Username
          <input
            required
            value={username}
            onChange={(e) => U(e.target.value)}
          />
        </label>
        <label>
          Password
          <input
            required
            type="password"
            value={password}
            onChange={(e) => P(e.target.value)}
          />
        </label>
        <button disabled={busy}>Sign in</button>
      </form>
      <p role="alert">{error}</p>
    </section>
  );
}
