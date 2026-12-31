import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../../context/useAuth";
import PasswordInput from "../../components/PasswordInput";
import "../../styles/Auth.css";

export default function Login() {

    const { login } = useAuth();
    const navigate = useNavigate();

    const [form, setForm] = useState({
        username: "",
        password: ""
    });

    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    const handleChange = (e) => {
        setForm({
            ...form,
            [e.target.name]: e.target.value
        });
    };

    const handleSubmit = async (e) => {

        e.preventDefault();
        setError("");
        setLoading(true);

        try {

            await login(
                form.username,
                form.password,
                "customer"
            );

            navigate("/");

        } catch (err) {

            const data = err.response?.data;

            setError(
                data?.detail ||
                data?.non_field_errors?.[0] ||
                "Login failed. Check your credentials."
            );

        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="auth-page">

            <form
                className="auth-card"
                onSubmit={handleSubmit}
            >

                <h1>Welcome back</h1>
                <p>Sign in to your Airo account.</p>

                {error && (
                    <div className="error-message">
                        {error}
                    </div>
                )}

                <label>Username</label>

                <input
                    name="username"
                    value={form.username}
                    onChange={handleChange}
                    placeholder="Enter username"
                    required
                />

                <label>Password</label>

                <PasswordInput
                    name="password"
                    value={form.password}
                    onChange={handleChange}
                    placeholder="Enter password"
                    autoComplete="current-password"
                    required
                />

                <button
                    className="primary-btn"
                    type="submit"
                    disabled={loading}
                >
                    {loading ? "Signing in..." : "Sign In"}
                </button>

                <p>
                    Don't have an account?{" "}
                    <Link to="/register">Register</Link>
                </p>
                <p className="auth-admin-link">
                    Administrator? <Link to="/admin/login">Sign in here</Link>
                </p>

            </form>

        </div>
    );
}
