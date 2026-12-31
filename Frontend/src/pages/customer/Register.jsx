import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { publicApi } from "../../api/axios";
import "../../styles/Auth.css";
import PasswordInput from "../../components/PasswordInput";

export default function Register() {

    const navigate = useNavigate();

    const [form, setForm] = useState({
        username: "",
        email: "",
        phone: "",
        first_name: "",
        last_name: "",
        password: "",
        confirm_password: ""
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

        if (form.password !== form.confirm_password) {
            setError("Passwords do not match.");
            return;
        }

        setLoading(true);

        try {

            await publicApi.post(
                "/accounts/register/",
                form
            );

            sessionStorage.setItem(
                "verification_email",
                form.email
            );

            navigate("/verify-otp");

        } catch (err) {

            const data = err.response?.data;

            const message = typeof data === "object" && data
                ? Object.values(data).flat().join(" ")
                : "Registration failed.";

            setError(message);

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

                <h1>Create account</h1>
                <p>Start your journey with Airo.</p>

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
                    placeholder="Choose a username"
                    required
                />

                <label>Email</label>
                <input
                    type="email"
                    name="email"
                    value={form.email}
                    onChange={handleChange}
                    placeholder="Enter your email address"
                    required
                />

                <label htmlFor="register-phone">Phone Number</label>
                <input
                    id="register-phone"
                    type="tel"
                    name="phone"
                    value={form.phone}
                    onChange={handleChange}
                    inputMode="numeric"
                    autoComplete="tel"
                    placeholder="Enter 10–15 digit phone number"
                    pattern="[0-9]{10,15}"
                    title="Use 10 to 15 digits"
                    required
                />

                <label>First Name</label>
                <input
                    name="first_name"
                    value={form.first_name}
                    onChange={handleChange}
                    placeholder="Enter your first name"
                    required
                />

                <label>Last Name</label>
                <input
                    name="last_name"
                    value={form.last_name}
                    onChange={handleChange}
                    placeholder="Enter your last name"
                    required
                />

                <label>Password</label>
                <PasswordInput
                    name="password"
                    value={form.password}
                    onChange={handleChange}
                    placeholder="Create a password"
                    minLength={8}
                    autoComplete="new-password"
                    required
                />

                <label>Confirm Password</label>
                <PasswordInput
                    name="confirm_password"
                    value={form.confirm_password}
                    onChange={handleChange}
                    placeholder="Re-enter your password"
                    autoComplete="new-password"
                    required
                />

                <button
                    className="primary-btn"
                    type="submit"
                    disabled={loading}
                >
                    {loading ? "Creating account..." : "Register"}
                </button>

                <p>
                    Already registered?{" "}
                    <Link to="/login">Login</Link>
                </p>

            </form>

        </div>
    );
}
