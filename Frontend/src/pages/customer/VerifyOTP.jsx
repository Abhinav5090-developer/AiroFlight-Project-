
import { useState, useEffect, useRef } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Plane, ShieldCheck, MailCheck } from "lucide-react";

import { publicApi } from "../../api/axios";
import { useAuth } from "../../context/useAuth";
import ThemeToggle from "../../components/ThemeToggle";

import "../../styles/Admin.css";
import "../../styles/Auth.css";

export default function VerifyOTP() {

    const navigate = useNavigate();
    const { loginWithTokens } = useAuth();
    const inputRefs = useRef([]);

    const [email] = useState(
        () => sessionStorage.getItem("verification_email")
    );

    const [otp, setOtp] = useState(Array(6).fill(""));
    const [timer, setTimer] = useState(300);
    const [resendTimer, setResendTimer] = useState(60);

    const [error, setError] = useState("");
    const [message, setMessage] = useState("");
    const [loading, setLoading] = useState(false);

    useEffect(() => {
        if (!email) {
            navigate("/register", { replace: true });
        }
    }, [email, navigate]);

    useEffect(() => {

        const interval = setInterval(() => {
            setTimer((prev) => Math.max(prev - 1, 0));
            setResendTimer((prev) => Math.max(prev - 1, 0));
        }, 1000);

        return () => clearInterval(interval);

    }, []);

    const handleChange = (index, value) => {

        if (!/^\d?$/.test(value)) return;

        const updatedOtp = [...otp];
        updatedOtp[index] = value;

        setOtp(updatedOtp);
        setError("");

        if (value && index < 5) {
            inputRefs.current[index + 1]?.focus();
        }
    };

    const handleKeyDown = (index, event) => {

        if (
            event.key === "Backspace" &&
            !otp[index] &&
            index > 0
        ) {
            inputRefs.current[index - 1]?.focus();
        }
    };

    const handlePaste = (event) => {

        event.preventDefault();

        const pasted = event.clipboardData
            .getData("text")
            .replace(/\D/g, "")
            .slice(0, 6);

        const updatedOtp = Array(6).fill("");

        pasted.split("").forEach((digit, index) => {
            updatedOtp[index] = digit;
        });

        setOtp(updatedOtp);
        setError("");

        inputRefs.current[
            Math.min(pasted.length, 5)
        ]?.focus();
    };

    const handleVerify = async (event) => {

        event.preventDefault();

        setError("");
        setMessage("");

        const otpCode = otp.join("");

        if (!/^\d{6}$/.test(otpCode)) {
            setError("Enter a valid 6-digit OTP.");
            return;
        }

        if (timer === 0) {
            setError("OTP expired. Please resend.");
            return;
        }

        setLoading(true);

        try {

            const response = await publicApi.post(
                "/accounts/verify-otp/",
                {
                    email,
                    otp: otpCode
                }
            );

            const access =
                response.data?.access ||
                response.data?.tokens?.access;

            const refresh =
                response.data?.refresh ||
                response.data?.tokens?.refresh;

            sessionStorage.removeItem("verification_email");

            if (access && refresh) {

                try {
                    await loginWithTokens(access, refresh);
                    navigate("/", { replace: true });
                } catch {
                    navigate("/login", { replace: true });
                }

            } else {

                navigate("/login", { replace: true });

            }

        } catch (err) {

            const data = err.response?.data;

            setError(
                data?.message ||
                data?.detail ||
                data?.otp?.[0] ||
                "OTP verification failed."
            );

        } finally {
            setLoading(false);
        }
    };

    const handleResend = async () => {

        if (resendTimer > 0 || loading) return;

        setError("");
        setMessage("");
        setLoading(true);

        try {

            await publicApi.post(
                "/accounts/resend-otp/",
                { email }
            );

            setTimer(300);
            setResendTimer(60);
            setOtp(Array(6).fill(""));

            setMessage("If eligible, a new OTP has been sent.");

        } catch (err) {

            setError(
                err.response?.data?.message ||
                err.response?.data?.detail ||
                "Unable to resend OTP."
            );

        } finally {
            setLoading(false);
        }
    };

    const minutes = Math.floor(timer / 60);

    const seconds = String(timer % 60)
        .padStart(2, "0");

    if (!email) return null;

    return (

        <main className="admin-login-page auth-portal-page">

            <section className="admin-login-aside">

                <div className="admin-login-topline">

                    <Link className="admin-brand" to="/">
                        <Plane size={25} /> AeroFlight
                    </Link>

                    <ThemeToggle
                        className="theme-toggle-dark-surface"
                    />

                </div>

                <div className="admin-login-message">

                    <span className="admin-eyebrow">
                        SECURE VERIFICATION
                    </span>

                    <h1>
                        Your journey is one step away.
                    </h1>

                    <p>
                        Verify your email address to activate
                        your AeroFlight account.
                    </p>

                </div>

                <div className="admin-login-footnote">
                    <ShieldCheck size={17} />
                    Secure account verification
                </div>

            </section>

            <section className="admin-login-content auth-portal-content">

                <form
                    className="admin-login-card auth-portal-card"
                    onSubmit={handleVerify}
                >

                    <div className="verify-otp-icon">
                        <MailCheck size={30} />
                    </div>

                    <span className="admin-eyebrow">
                        EMAIL VERIFICATION
                    </span>

                    <h2>Verify your email</h2>

                    <p>Enter the 6-digit OTP sent to</p>

                    <strong className="verify-otp-email">
                        {email}
                    </strong>

                    {error && (
                        <div className="admin-alert" role="alert">
                            {error}
                        </div>
                    )}

                    {message && (
                        <div className="verify-otp-success" role="status">
                            {message}
                        </div>
                    )}

                    <div className="verify-otp-boxes">

                        {otp.map((digit, index) => (

                            <input
                                key={index}
                                ref={(element) => {
                                    inputRefs.current[index] = element;
                                }}
                                type="text"
                                inputMode="numeric"
                                autoComplete={
                                    index === 0
                                        ? "one-time-code"
                                        : "off"
                                }
                                maxLength={1}
                                value={digit}
                                placeholder="0"
                                aria-label={`OTP digit ${index + 1}`}
                                onChange={(event) =>
                                    handleChange(
                                        index,
                                        event.target.value
                                    )
                                }
                                onKeyDown={(event) =>
                                    handleKeyDown(index, event)
                                }
                                onPaste={handlePaste}
                                disabled={loading}
                                required
                            />

                        ))}

                    </div>

                    <p className="verify-otp-timer">

                        {timer > 0
                            ? `OTP expires in ${minutes}:${seconds}`
                            : "OTP expired. Please resend."}

                    </p>

                    <button
                        className="admin-primary-btn"
                        type="submit"
                        disabled={
                            loading ||
                            timer === 0 ||
                            otp.join("").length !== 6
                        }
                    >
                        {loading
                            ? "Please wait..."
                            : "Verify OTP"}
                    </button>

                    <div className="verify-otp-resend">

                        <p>Didn't receive the code?</p>

                        <button
                            type="button"
                            onClick={handleResend}
                            disabled={resendTimer > 0 || loading}
                        >
                            {resendTimer > 0
                                ? `Resend OTP in ${resendTimer}s`
                                : "Resend OTP"}
                        </button>

                    </div>

                    <Link
                        className="admin-back-link"
                        to="/login"
                    >
                        Return to sign in
                    </Link>

                </form>

            </section>

        </main>
    );
}
