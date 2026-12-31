import { Navigate } from "react-router-dom";
import { useAuth } from "../context/useAuth";

export default function GuestRoute({ children }) {
    const { customerAuth } = useAuth();

    if (customerAuth) {
        return <Navigate to="/" replace />;
    }

    return children;
}
