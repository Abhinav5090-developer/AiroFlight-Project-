import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Plane, ShieldCheck, UserRound } from "lucide-react";
import { publicApi } from "../api/axios";
import { useAuth } from "../context/useAuth";
import PasswordInput from "../components/PasswordInput";
import ThemeToggle from "../components/ThemeToggle";
import "../styles/Admin.css";

const initialForm = {
    username: "",
    email: "",
    phone: "",
    first_name: "",
    last_name: "",
    password: "",
    confirm_password: "",
};

function getErrorMessage(error, fallback) {
    const data = error.response?.data;
    if (typeof data === "string") return data;
    if (data?.detail || data?.message) return data.detail || data.message;
    if (data && typeof data === "object") return Object.values(data).flat().join(" ");
    return fallback;
}

export default function AuthPortal({ initialRole = "user", initialMode = "login" }) {
    const { adminAuth, customerAuth, login } = useAuth();
    const navigate = useNavigate();
    const [role, setRole] = useState(initialRole);
    const [mode, setMode] = useState(initialRole === "admin" ? "login" : initialMode);
    const [form, setForm] = useState(initialForm);
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);
    const isAdmin = role === "admin";
    const isRegistering = !isAdmin && mode === "register";

    useEffect(() => {
        if (isAdmin && adminAuth) navigate("/admin/dashboard", { replace: true });
        if (!isAdmin && customerAuth) navigate("/", { replace: true });
    }, [adminAuth, customerAuth, isAdmin, navigate]);

    const handleRoleChange = (nextRole) => {
        setRole(nextRole);
        setMode("login");
        setError("");
        navigate(nextRole === "admin" ? "/admin/login" : "/login", { replace: true });
    };

    const handleModeChange = (nextMode) => {
        setMode(nextMode);
        setError("");
        navigate(nextMode === "register" ? "/register" : "/login", { replace: true });
    };

    const handleChange = (event) => {
        setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
    };

    const handleSubmit = async (event) => {
        event.preventDefault();
        setError("");

        if (isRegistering && form.password !== form.confirm_password) {
            setError("Passwords do not match.");
            return;
        }

        setLoading(true);
        try {
            if (isRegistering) {
                await publicApi.post("/accounts/register/", form);
                sessionStorage.setItem("verification_email", form.email);
                navigate("/verify-otp", { replace: true });
                return;
            }

            await login(form.username, form.password, isAdmin ? "admin" : "customer");
            navigate(isAdmin ? "/admin/dashboard" : "/", { replace: true });
        } catch (requestError) {
            setError(getErrorMessage(
                requestError,
                isRegistering ? "Registration failed." : "Sign in failed. Check your credentials."
            ));
        } finally {
            setLoading(false);
        }
    };

    return (
        <main className="admin-login-page auth-portal-page">
            <section className="admin-login-aside">
                <div className="admin-login-topline">
                    <Link className="admin-brand" to="/">
                        <Plane size={25} /> AeroFlight
                    </Link>
                    <ThemeToggle className="theme-toggle-dark-surface" />
                </div>
                <div className="admin-login-message">
                    <span className="admin-eyebrow">AEROFLIGHT ACCOUNT</span>
                    <h1>{isAdmin ? "Manage every journey from one place." : "Your next journey starts here."}</h1>
                    <p>{isAdmin ? "Sign in to review customer accounts and manage the AeroFlight community." : "Sign in or create your traveler account to get started."}</p>
                </div>
                <div className="admin-login-footnote"><ShieldCheck size={17} /> Secure account access</div>
            </section>

            <section className="admin-login-content auth-portal-content">
                <form className="admin-login-card auth-portal-card" onSubmit={handleSubmit}>
                    <span className="admin-eyebrow">{isRegistering ? "CREATE YOUR ACCOUNT" : isAdmin ? "ADMINISTRATOR ACCESS" : "WELCOME BACK"}</span>
                    <h2>{isRegistering ? "Join AeroFlight" : isAdmin ? "Admin sign in" : "Sign in"}</h2>
                    <p>{isRegistering ? "Create your account to start planning trips." : isAdmin ? "Use your administrator account to continue." : "Sign in to your AeroFlight account."}</p>

                    <div className="auth-portal-role-switch" role="group" aria-label="Choose account type">
                        <button className={!isAdmin ? "active" : ""} type="button" aria-pressed={!isAdmin} onClick={() => handleRoleChange("user")}><UserRound size={16} /> User</button>
                        <button className={isAdmin ? "active" : ""} type="button" aria-pressed={isAdmin} onClick={() => handleRoleChange("admin")}><ShieldCheck size={16} /> Admin</button>
                    </div>

                    {!isAdmin && <div className="auth-portal-mode-switch" role="group" aria-label="Choose sign-in or registration">
                        <button className={!isRegistering ? "active" : ""} type="button" aria-pressed={!isRegistering} onClick={() => handleModeChange("login")}>Sign in</button>
                        <button className={isRegistering ? "active" : ""} type="button" aria-pressed={isRegistering} onClick={() => handleModeChange("register")}>Create account</button>
                    </div>}

                    {error && <div className="admin-alert" role="alert">{error}</div>}

                    {isAdmin && <>
                        <label htmlFor="portal-admin-phone">Phone number</label>
                        <input id="portal-admin-phone" type="tel" autoComplete="tel" placeholder="Enter phone number" />
                        <small className="admin-login-fields-note">Phone is informational. Sign in with your administrator username and password.</small>
                    </>}

                    {isRegistering && <>
                        <label htmlFor="portal-first-name">First name</label>
                        <input id="portal-first-name" name="first_name" value={form.first_name} onChange={handleChange} autoComplete="given-name" placeholder="Enter your first name" required />

                        <label htmlFor="portal-last-name">Last name</label>
                        <input id="portal-last-name" name="last_name" value={form.last_name} onChange={handleChange} autoComplete="family-name" placeholder="Enter your last name" required />

                        <label htmlFor="portal-email">Email</label>
                        <input id="portal-email" type="email" name="email" value={form.email} onChange={handleChange} autoComplete="email" placeholder="Enter your email address" required />

                        <label htmlFor="portal-user-phone">Phone number</label>
                        <input id="portal-user-phone" type="tel" name="phone" value={form.phone} onChange={handleChange} inputMode="numeric" autoComplete="tel" placeholder="Enter 10–15 digit phone number" pattern="[0-9]{10,15}" title="Use 10 to 15 digits" required />
                    </>}

                    <label htmlFor="portal-username">Username</label>
                    <input id="portal-username" name="username" value={form.username} onChange={handleChange} autoComplete="username" placeholder="Enter your username" required />

                    <label htmlFor="portal-password">Password</label>
                    <PasswordInput id="portal-password" name="password" value={form.password} onChange={handleChange} autoComplete={isRegistering ? "new-password" : "current-password"} placeholder={isRegistering ? "Create a password" : "Enter your password"} minLength={isRegistering ? 8 : undefined} required />

                    {isRegistering && <>
                        <label htmlFor="portal-confirm-password">Confirm password</label>
                        <PasswordInput id="portal-confirm-password" name="confirm_password" value={form.confirm_password} onChange={handleChange} autoComplete="new-password" placeholder="Re-enter your password" required />
                    </>}

                    <button className="admin-primary-btn" type="submit" disabled={loading}>
                        {loading ? (isRegistering ? "Creating account…" : "Signing in…") : (isRegistering ? "Create account" : isAdmin ? "Sign in as Admin" : "Sign in as User")}
                    </button>

                    {isAdmin
                        ? <small className="auth-portal-admin-note">Admin accounts must be created by an existing superuser.</small>
                        : <button className="auth-portal-admin-link" type="button" onClick={() => handleRoleChange("admin")}>Administrator? Sign in here</button>}

                    <Link className="admin-back-link" to="/">Return to AeroFlight</Link>
                </form>
            </section>
        </main>
    );
}
