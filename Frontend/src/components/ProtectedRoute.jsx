import { Navigate } from "react-router-dom";
import { useAuth } from "../context/useAuth";

export default function ProtectedRoute({
    children,
    role = "customer"
}) {
    const { customerAuth, adminAuth } = useAuth();

    if (role === "admin" && !adminAuth) {
        return <Navigate to="/admin/login" replace />;
    }

    if (role === "customer" && !customerAuth) {
        return <Navigate to="/login" replace />;
    }

    return children;
}