import { useEffect, useRef, useState } from "react";

import {
  BadgeCheck,
  CalendarDays,
  Camera,
  CheckCircle2,
  LockKeyhole,
  Mail,
  Phone,
  Save,
  ShieldCheck,
  UserRound,
} from "lucide-react";

import api from "../../api/axios";
import PasswordInput from "../../components/PasswordInput";
import "../../styles/Profile.css";

import { useAuth } from "../../context/useAuth";
import { useNavigate } from "react-router-dom";

const emptyForm = {
  first_name: "",
  last_name: "",
  phone: "",
  gender: "",
};

const emptyPasswordForm = {
  old_password: "",
  new_password: "",
  confirm_password: "",
};

const OTP_DURATION = 300;

function getMessage(error, fallback) {
  const data = error.response?.data;

  if (typeof data === "string") return data;

  if (data?.detail || data?.message) {
    return data.detail || data.message;
  }

  if (data && typeof data === "object") {
    return Object.values(data).flat().join(" ");
  }

  return fallback;
}

function formatDate(value) {
  if (!value) return "—";

  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "long",
  }).format(new Date(value));
}

export default function Profile() {
  const fileInput = useRef(null);
  const otpRefs = useRef([]);

  const { logout } = useAuth();
  const navigate = useNavigate();

  const [profile, setProfile] = useState(null);
  const [form, setForm] = useState(emptyForm);

  const [passwordForm, setPasswordForm] = useState(emptyPasswordForm);

  const [photoFile, setPhotoFile] = useState(null);
  const [photoPreview, setPhotoPreview] = useState("");

  const [loading, setLoading] = useState(true);
  const [savingProfile, setSavingProfile] = useState(false);
  const [savingPhoto, setSavingPhoto] = useState(false);
  const [changingPassword, setChangingPassword] = useState(false);

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  // Password change OTP states

  const [showPasswordOTP, setShowPasswordOTP] = useState(false);

  const [otp, setOtp] = useState(Array(6).fill(""));
  const [otpError, setOtpError] = useState("");

  const [verifyingOTP, setVerifyingOTP] = useState(false);

  const [expiresAt, setExpiresAt] = useState(0);
  const [otpTimer, setOtpTimer] = useState(OTP_DURATION);

  // Load profile

  useEffect(() => {
    let isCurrent = true;

    api
      .get("/accounts/profile/")
      .then(({ data }) => {
        if (!isCurrent) return;

        setProfile(data);

        setForm({
          first_name: data.first_name || "",
          last_name: data.last_name || "",
          phone: data.phone || "",
          gender: data.gender || "",
        });
      })
      .catch((requestError) => {
        if (isCurrent) {
          setError(getMessage(requestError, "Could not load your profile."));
        }
      })
      .finally(() => {
        if (isCurrent) {
          setLoading(false);
        }
      });

    return () => {
      isCurrent = false;
    };
  }, []);

  // Clean up photo preview

  useEffect(() => {
    if (!photoPreview) return;

    return () => URL.revokeObjectURL(photoPreview);
  }, [photoPreview]);

  // OTP countdown

  useEffect(() => {
    if (!showPasswordOTP) return;

    otpRefs.current[0]?.focus();

    const interval = setInterval(() => {
      const remaining = Math.max(0, Math.ceil((expiresAt - Date.now()) / 1000));

      setOtpTimer(remaining);
    }, 1000);

    return () => clearInterval(interval);
  }, [showPasswordOTP, expiresAt]);

  // Profile input change

  const handleProfileChange = (event) => {
    setForm((current) => ({
      ...current,
      [event.target.name]: event.target.value,
    }));
  };

  // Update profile

  const handleProfileSave = async (event) => {
    event.preventDefault();

    setError("");
    setSuccess("");
    setSavingProfile(true);

    try {
      const { data } = await api.patch("/accounts/profile/edit/", form);

      setProfile((current) => ({
        ...current,
        ...data,
      }));

      setSuccess("Your profile details have been updated.");
    } catch (requestError) {
      setError(getMessage(requestError, "Could not update your profile."));
    } finally {
      setSavingProfile(false);
    }
  };

  // Select profile image

  const handlePhotoSelect = (event) => {
    const file = event.target.files?.[0];

    if (!file) return;

    setError("");
    setSuccess("");

    if (!file.type.startsWith("image/")) {
      setError("Choose an image file to upload.");
      setPhotoFile(null);
      setPhotoPreview("");
      event.target.value = "";
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      setError("Image size must not exceed 5 MB.");
      setPhotoFile(null);
      setPhotoPreview("");
      event.target.value = "";
      return;
    }

    setPhotoFile(file);
    setPhotoPreview(URL.createObjectURL(file));

    event.target.value = "";
  };

  // Upload profile image

  const handlePhotoUpload = async () => {
    if (!photoFile) return;

    setError("");
    setSuccess("");
    setSavingPhoto(true);

    const imageData = new FormData();

    imageData.append("profile_image", photoFile);

    try {
      const { data } = await api.patch("/accounts/profile/image/", imageData);

      setProfile((current) => ({
        ...current,
        ...data,
      }));

      setPhotoFile(null);
      setPhotoPreview("");

      setSuccess("Your profile photo has been updated.");
    } catch (requestError) {
      setError(
        getMessage(requestError, "Could not upload your profile photo."),
      );
    } finally {
      setSavingPhoto(false);
    }
  };

  // Password input change

  const handlePasswordChange = (event) => {
    setPasswordForm((current) => ({
      ...current,
      [event.target.name]: event.target.value,
    }));
  };

  // Request password change OTP

  const handlePasswordSubmit = async (event) => {
    event.preventDefault();

    setError("");
    setSuccess("");

    if (passwordForm.new_password !== passwordForm.confirm_password) {
      setError("New password and confirmation do not match.");
      return;
    }

    if (passwordForm.old_password === passwordForm.new_password) {
      setError("New password must be different from your current password.");
      return;
    }

    setChangingPassword(true);

    try {
      await api.post("/accounts/profile/change-password/", passwordForm);

      // Retain passwords until OTP verification

      setOtp(Array(6).fill(""));
      setOtpError("");

      setOtpTimer(OTP_DURATION);

      setExpiresAt(Date.now() + OTP_DURATION * 1000);

      // Open OTP verification modal

      setShowPasswordOTP(true);
    } catch (requestError) {
      setError(getMessage(requestError, "Could not send verification OTP."));
    } finally {
      setChangingPassword(false);
    }
  };

  // OTP input change

  const handleOTPChange = (value, index) => {
    if (!/^\d?$/.test(value)) return;

    setOtpError("");

    setOtp((current) => {
      const updatedOTP = [...current];

      updatedOTP[index] = value;

      return updatedOTP;
    });

    if (value && index < 5) {
      otpRefs.current[index + 1]?.focus();
    }
  };

  // OTP keyboard navigation

  const handleOTPKeyDown = (event, index) => {
    if (event.key === "Backspace" && !otp[index] && index > 0) {
      otpRefs.current[index - 1]?.focus();
    }

    if (event.key === "ArrowLeft" && index > 0) {
      otpRefs.current[index - 1]?.focus();
    }

    if (event.key === "ArrowRight" && index < 5) {
      otpRefs.current[index + 1]?.focus();
    }
  };

  // Paste complete OTP

  const handleOTPPaste = (event) => {
    event.preventDefault();

    const pastedOTP = event.clipboardData
      .getData("text")
      .replace(/\D/g, "")
      .slice(0, 6);

    const updatedOTP = Array(6).fill("");

    pastedOTP.split("").forEach((digit, index) => {
      updatedOTP[index] = digit;
    });

    setOtp(updatedOTP);
    setOtpError("");

    otpRefs.current[Math.min(pastedOTP.length, 5)]?.focus();
  };

  // Close OTP modal

  const handleCloseOTP = () => {
    if (verifyingOTP) return;

    setShowPasswordOTP(false);
    setOtp(Array(6).fill(""));
    setOtpError("");
    setExpiresAt(0);
    setOtpTimer(OTP_DURATION);
    setPasswordForm(emptyPasswordForm);
  };

  // Verify password change OTP

  const handleVerifyPasswordOTP = async (event) => {
    event.preventDefault();

    setOtpError("");

    const otpCode = otp.join("");

    if (otpCode.length !== 6) {
      setOtpError("Enter the complete 6-digit OTP.");
      return;
    }

    if (Date.now() >= expiresAt) {
      setOtpError("OTP expired. Request a new OTP.");
      return;
    }

    setVerifyingOTP(true);

    try {
      const { data } = await api.post(
        "/accounts/profile/verify-password-change/",
        {
          old_password: passwordForm.old_password,
          new_password: passwordForm.new_password,
          confirm_password: passwordForm.confirm_password,
          otp: otpCode,
        },
      );

      setShowPasswordOTP(false);
      setOtp(Array(6).fill(""));
      setExpiresAt(0);

      // Clear passwords after successful verification
      setPasswordForm(emptyPasswordForm);

      setSuccess(data.message || "Password changed successfully.");
      logout("customer");
      navigate("/login", { replace: true });
    } catch (requestError) {
      setOtpError(getMessage(requestError, "OTP verification failed."));
    } finally {
      setVerifyingOTP(false);
    }
  };

  // Loading screen

  if (loading) {
    return (
      <main className="profile-page">
        <div className="profile-loading">Loading your profile…</div>
      </main>
    );
  }

  const displayName =
    [profile?.first_name, profile?.last_name].filter(Boolean).join(" ") ||
    profile?.username ||
    "Traveler";

  const photoUrl = photoPreview || profile?.profile_image;

  const initial = displayName.charAt(0).toUpperCase();

  const formattedTimer = `${Math.floor(
    otpTimer / 60,
  )}:${String(otpTimer % 60).padStart(2, "0")}`;

  return (
    <main className="profile-page">
      <div
        className="profile-content"
        inert={showPasswordOTP ? true : undefined}
      >
        {/* Profile heading */}

        <header className="profile-heading">
          <div>
            <span className="profile-eyebrow">YOUR ACCOUNT</span>

            <h1>Profile settings</h1>

            <p>Manage your personal details, photo, and password.</p>
          </div>

          <span className="profile-secure-chip">
            <ShieldCheck size={16} />
            Private account
          </span>
        </header>

        {/* Messages */}

        {error && (
          <div className="profile-message error" role="alert">
            {error}
          </div>
        )}

        {success && (
          <div className="profile-message success" role="status">
            <CheckCircle2 size={17} />
            {success}
          </div>
        )}

        {!profile ? (
          <section className="profile-card profile-load-error">
            <h2>Profile unavailable</h2>

            <p>
              We couldn’t load your account details. Please sign in again and
              try once more.
            </p>
          </section>
        ) : (
          <>
            {/* Profile summary */}

            <section className="profile-summary-card">
              <div className="profile-avatar-wrap">
                {photoUrl ? (
                  <img
                    className="profile-avatar"
                    src={photoUrl}
                    alt={`${displayName} profile`}
                  />
                ) : (
                  <div
                    className="profile-avatar profile-avatar-placeholder"
                    aria-label={`${displayName} profile photo placeholder`}
                  >
                    {initial}
                  </div>
                )}

                <button
                  className="profile-camera-button"
                  type="button"
                  onClick={() => fileInput.current?.click()}
                  aria-label="Choose profile photo"
                >
                  <Camera size={17} />
                </button>

                <input
                  ref={fileInput}
                  className="profile-file-input"
                  type="file"
                  accept="image/*"
                  onChange={handlePhotoSelect}
                />
              </div>

              <div className="profile-summary-copy">
                <span className="profile-eyebrow">TRAVELER PROFILE</span>

                <h2>{displayName}</h2>

                <p>@{profile.username}</p>
              </div>

              <div
                className={`profile-verification ${
                  profile.email_verified ? "verified" : "pending"
                }`}
              >
                {profile.email_verified ? (
                  <BadgeCheck size={17} />
                ) : (
                  <Mail size={17} />
                )}

                {profile.email_verified
                  ? "Email verified"
                  : "Email not verified"}
              </div>

              {photoFile && (
                <div className="profile-photo-actions">
                  <span>{photoFile.name}</span>

                  <button
                    className="profile-secondary-button"
                    type="button"
                    onClick={handlePhotoUpload}
                    disabled={savingPhoto}
                  >
                    {savingPhoto ? "Uploading…" : "Upload photo"}
                  </button>
                </div>
              )}
            </section>

            {/* Personal details */}

            <section className="profile-details-card profile-card">
              <div className="profile-section-heading">
                <span className="profile-section-icon">
                  <UserRound size={18} />
                </span>

                <div>
                  <h2>Personal details</h2>

                  <p>Keep your contact information up to date.</p>
                </div>
              </div>

              <div className="profile-readonly-details">
                <div className="profile-detail-item">
                  <span>Username</span>

                  <strong>{profile.username || "—"}</strong>
                </div>

                <div className="profile-detail-item">
                  <span>Email address</span>

                  <strong>{profile.email || "—"}</strong>
                </div>

                <div className="profile-detail-item">
                  <span>Member since</span>

                  <strong>
                    <CalendarDays size={15} />

                    {formatDate(profile.created_at)}
                  </strong>
                </div>
              </div>

              <form className="profile-form-grid" onSubmit={handleProfileSave}>
                <label>
                  First name
                  <input
                    name="first_name"
                    value={form.first_name}
                    onChange={handleProfileChange}
                    placeholder="Enter your first name"
                    autoComplete="given-name"
                  />
                </label>

                <label>
                  Last name
                  <input
                    name="last_name"
                    value={form.last_name}
                    onChange={handleProfileChange}
                    placeholder="Enter your last name"
                    autoComplete="family-name"
                  />
                </label>

                <label className="profile-phone-field">
                  Phone number
                  <span className="profile-input-icon">
                    <Phone size={16} />

                    <input
                      type="tel"
                      name="phone"
                      value={form.phone}
                      onChange={handleProfileChange}
                      placeholder="Enter 10–15 digit phone number"
                      inputMode="numeric"
                      autoComplete="tel"
                      pattern="[0-9]{10,15}"
                      title="Use 10 to 15 digits"
                      required
                    />
                  </span>
                </label>

                <label>
                  Gender
                  <select
                    name="gender"
                    value={form.gender}
                    onChange={handleProfileChange}
                  >
                    <option value="">Select gender</option>

                    <option value="female">Female</option>

                    <option value="male">Male</option>

                    <option value="other">Other</option>
                  </select>
                </label>

                <div className="profile-form-actions">
                  <button
                    className="profile-primary-button"
                    type="submit"
                    disabled={savingProfile}
                  >
                    <Save size={16} />

                    {savingProfile ? "Saving…" : "Save details"}
                  </button>
                </div>
              </form>
            </section>

            {/* Change password */}

            <section className="profile-card profile-password-card">
              <div className="profile-section-heading">
                <span className="profile-section-icon">
                  <LockKeyhole size={18} />
                </span>

                <div>
                  <h2>Change password</h2>

                  <p>Verify your identity before changing your password.</p>
                </div>
              </div>

              <form
                className="profile-form-grid"
                onSubmit={handlePasswordSubmit}
              >
                <label>
                  Current password
                  <PasswordInput
                    name="old_password"
                    value={passwordForm.old_password}
                    onChange={handlePasswordChange}
                    placeholder="Enter current password"
                    autoComplete="current-password"
                    required
                  />
                </label>

                <label>
                  New password
                  <PasswordInput
                    name="new_password"
                    value={passwordForm.new_password}
                    onChange={handlePasswordChange}
                    placeholder="Enter new password"
                    autoComplete="new-password"
                    minLength={8}
                    required
                  />
                </label>

                <label>
                  Confirm new password
                  <PasswordInput
                    name="confirm_password"
                    value={passwordForm.confirm_password}
                    onChange={handlePasswordChange}
                    placeholder="Confirm new password"
                    autoComplete="new-password"
                    minLength={8}
                    required
                  />
                </label>

                <div className="profile-form-actions">
                  <button
                    className="profile-primary-button"
                    type="submit"
                    disabled={changingPassword || showPasswordOTP}
                  >
                    <LockKeyhole size={16} />

                    {changingPassword ? "Sending OTP…" : "Update password"}
                  </button>
                </div>
              </form>
            </section>
          </>
        )}
      </div>

      {/* Password change OTP modal */}

      {showPasswordOTP && (
        <div className="profile-otp-overlay">
          <div
            className="profile-otp-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="password-otp-title"
          >
            <div className="profile-otp-icon">
              <ShieldCheck size={30} />
            </div>

            <span className="profile-eyebrow">SECURITY VERIFICATION</span>

            <h2 id="password-otp-title">Verify your identity</h2>

            <p>
              Enter the 6-digit verification code sent to your registered email
              address.
            </p>

            <strong className="profile-otp-email">{profile?.email}</strong>

            <form onSubmit={handleVerifyPasswordOTP}>
              <div className="profile-otp-inputs" onPaste={handleOTPPaste}>
                {otp.map((digit, index) => (
                  <input
                    key={index}
                    ref={(element) => {
                      otpRefs.current[index] = element;
                    }}
                    type="text"
                    inputMode="numeric"
                    maxLength={1}
                    value={digit}
                    aria-label={`OTP digit ${index + 1}`}
                    autoComplete={index === 0 ? "one-time-code" : "off"}
                    onChange={(event) =>
                      handleOTPChange(event.target.value, index)
                    }
                    onKeyDown={(event) => handleOTPKeyDown(event, index)}
                    disabled={verifyingOTP || otpTimer === 0}
                  />
                ))}
              </div>

              {otpError && (
                <div className="profile-message error" role="alert">
                  {otpError}
                </div>
              )}

              <div className="profile-otp-timer">
                {otpTimer > 0 ? (
                  <>
                    Code expires in <strong>{formattedTimer}</strong>
                  </>
                ) : (
                  <span>OTP expired. Cancel and request a new code.</span>
                )}
              </div>

              <button
                type="submit"
                className="profile-primary-button profile-otp-submit"
                disabled={
                  verifyingOTP || otpTimer === 0 || otp.join("").length !== 6
                }
              >
                <ShieldCheck size={17} />

                {verifyingOTP ? "Verifying…" : "Verify & change password"}
              </button>

              <button
                type="button"
                className="profile-otp-cancel"
                onClick={handleCloseOTP}
                disabled={verifyingOTP}
              >
                Cancel
              </button>
            </form>
          </div>
        </div>
      )}
    </main>
  );
}
