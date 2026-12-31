
import { useState } from "react";
import { publicApi } from "../api/axios";
import { AuthContext } from "./auth";

export function AuthProvider({ children }) {

    const [access, setAccess] = useState(
        () => localStorage.getItem("customer_access")
    );

    const [adminAuth, setAdminAuth] = useState(
        () => Boolean(localStorage.getItem("admin_access"))
    );

    const customerAuth = Boolean(access);

    // Login after OTP verification

    const loginWithTokens = (accessToken, refreshToken) => {

        if (!accessToken) {
            throw new Error("Access token not received.");
        }

        localStorage.setItem(
            "customer_access",
            accessToken
        );

        if (refreshToken) {
            localStorage.setItem(
                "customer_refresh",
                refreshToken
            );
        } else {
            localStorage.removeItem("customer_refresh");
        }

        setAccess(accessToken);
    };

    // Customer and admin login

    const login = async (
        username,
        password,
        role = "customer"
    ) => {

        const endpoint =
            role === "admin"
                ? "/admin/login/"
                : "/accounts/login/";

        const credentials =
            typeof username === "object"
                ? username
                : { username, password };

        const response = await publicApi.post(
            endpoint,
            credentials
        );

        const accessToken =
            response.data.access ||
            response.data.tokens?.access;

        const refreshToken =
            response.data.refresh ||
            response.data.tokens?.refresh;

        if (!accessToken || !refreshToken) {
            throw new Error("JWT tokens not received.");
        }

        if (role === "admin") {

            localStorage.setItem(
                "admin_access",
                accessToken
            );

            localStorage.setItem(
                "admin_refresh",
                refreshToken
            );

            setAdminAuth(true);

        } else {

            loginWithTokens(
                accessToken,
                refreshToken
            );
        }

        return response.data;
    };

    // Customer and admin logout

    const logout = (role = "customer") => {

        localStorage.removeItem(`${role}_access`);
        localStorage.removeItem(`${role}_refresh`);

        if (role === "admin") {

            setAdminAuth(false);

        } else {

            setAccess(null);
        }
    };

    return (
        <AuthContext.Provider
            value={{
                access,
                customerAuth,
                adminAuth,
                isAuthenticated: customerAuth,
                login,
                loginWithTokens,
                logout
            }}
        >
            {children}
        </AuthContext.Provider>
    );
}

