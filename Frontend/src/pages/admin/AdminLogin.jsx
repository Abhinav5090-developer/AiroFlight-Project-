import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Plane, ShieldCheck } from "lucide-react";
import { useAuth } from "../../context/useAuth";
import PasswordInput from "../../components/PasswordInput";
import ThemeToggle from "../../components/ThemeToggle";
import "../../styles/Admin.css";

export default function AdminLogin() {
    const { adminAuth, login } = useAuth();
    const navigate = useNavigate();
    const [username, setUsername] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    useEffect(() => {
        if (adminAuth) navigate("/admin/dashboard", { replace: true });
    }, [adminAuth, navigate]);

    const handleSubmit = async (event) => {
        event.preventDefault();
        setError("");
        setLoading(true);

        try {
            await login(username, password, "admin");
            navigate("/admin/dashboard", { replace: true });
        } catch (err) {
            const data = err.response?.data;
            setError(
                data?.detail ||
                data?.non_field_errors?.[0] ||
                data?.username?.[0] ||
                "Unable to sign in. Check your administrator credentials."
            );
        } finally {
            setLoading(false);
        }
    };

    return (
        <main className="admin-login-page">
            <section className="admin-login-aside">
                <div className="admin-login-topline">
                    <Link className="admin-brand" to="/">
                        <Plane size={25} /> AeroFlight
                    </Link>
                    <ThemeToggle className="theme-toggle-dark-surface" />
                </div>
                <div className="admin-login-message">
                    <span className="admin-eyebrow">OPERATIONS PORTAL</span>
                    <h1>Manage every journey from one place.</h1>
                    <p>Sign in to review customer accounts and keep the AeroFlight community moving.</p>
                </div>
                <div className="admin-login-footnote"><ShieldCheck size={17} /> Secure administrator access</div>
            </section>

            <section className="admin-login-content">
                <form className="admin-login-card" onSubmit={handleSubmit}>
                    <span className="admin-eyebrow">WELCOME BACK</span>
                    <h2>Admin sign in</h2>
                    <p>Use your administrator account to continue.</p>

                    {error && <div className="admin-alert" role="alert">{error}</div>}

                    <label htmlFor="admin-role">Role</label>
                    <input
                        id="admin-role"
                        value="Administrator"
                        readOnly
                        aria-describedby="admin-login-fields-note"
                    />

                    <label htmlFor="admin-phone">Phone number</label>
                    <input
                        id="admin-phone"
                        type="tel"
                        autoComplete="tel"
                        placeholder="Enter phone number"
                    />
                    <small className="admin-login-fields-note" id="admin-login-fields-note">
                        Role and phone are informational. Sign in with your username and password.
                    </small>

                    <label htmlFor="admin-username">Username</label>
                    <input
                        id="admin-username"
                        value={username}
                        onChange={(event) => setUsername(event.target.value)}
                        autoComplete="username"
                        placeholder="Enter your username"
                        required
                    />

                    <label htmlFor="admin-password">Password</label>
                    <PasswordInput
                        id="admin-password"
                        value={password}
                        onChange={(event) => setPassword(event.target.value)}
                        autoComplete="current-password"
                        placeholder="Enter your password"
                        required
                    />

                    <button className="admin-primary-btn" type="submit" disabled={loading}>
                        {loading ? "Signing in..." : "Sign in to dashboard"}
                    </button>
                    <Link className="admin-back-link" to="/">Return to AeroFlight</Link>
                </form>
            </section>
        </main>
    );
}
