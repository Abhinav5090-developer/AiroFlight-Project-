import {
    Link,
    NavLink,
    Outlet,
    useNavigate
} from "react-router-dom";

import {
    LayoutDashboard,
    UsersRound,
    MapPin,
    Plane,
    PlaneTakeoff,
    CalendarDays,
    Wallet,
    ShieldCheck,
    LogOut,
    CircleUserRound
} from "lucide-react";

import { useAuth } from "../context/useAuth";
import ThemeToggle from "./ThemeToggle";

import "../styles/Admin.css";


export default function AdminLayout() {

    const navigate = useNavigate();
    const { logout } = useAuth();

    const handleLogout = () => {
        logout("admin");
        navigate("/admin/login", { replace: true });
    };

    return (
        <div className="admin-shell">

            <aside className="admin-sidebar">

                <Link
                    className="admin-brand"
                    to="/admin/dashboard"
                >
                    <span className="admin-brand-mark">A</span>

                    <span>
                        AeroFlight
                        <small>ADMIN CONSOLE</small>
                    </span>
                </Link>

                <div className="admin-sidebar-label">
                    WORKSPACE
                </div>

                <nav
                    className="admin-side-nav"
                    aria-label="Admin navigation"
                >

                    <NavLink to="/admin/dashboard" end>
                        <LayoutDashboard size={18} />
                        <span>Overview</span>
                    </NavLink>

                    <NavLink to="/admin/users" end>
                        <UsersRound size={18} />
                        <span>Customers</span>
                    </NavLink>

                    <div className="admin-sidebar-label admin-menu-label">
                        FLIGHT OPERATIONS
                    </div>

                    <NavLink to="/admin/airports">
                        <MapPin size={18} />
                        <span>Airports</span>
                    </NavLink>

                    <NavLink to="/admin/airlines">
                        <Plane size={18} />
                        <span>Airlines</span>
                    </NavLink>

                    <NavLink to="/admin/aircraft">
                        <PlaneTakeoff size={18} />
                        <span>Aircraft</span>
                    </NavLink>

                    <NavLink to="/admin/flights">
                        <CalendarDays size={18} />
                        <span>Flights &amp; Fares</span>
                    </NavLink>

                    <div className="admin-sidebar-label admin-menu-label">
                        FINANCE
                    </div>

                    <NavLink to="/admin/wallet">
                        <Wallet size={18} />
                        <span>Wallet Management</span>
                    </NavLink>

                </nav>

                <div className="admin-sidebar-bottom">

                    <div className="admin-secure-note">
                        <ShieldCheck size={17} />
                        <span>Protected admin session</span>
                    </div>

                    <button
                        className="admin-logout"
                        onClick={handleLogout}
                    >
                        <LogOut size={17} />
                        Sign out
                    </button>

                </div>

            </aside>

            <div className="admin-main">

                <header className="admin-topbar">

                    <div>
                        <span className="admin-breadcrumb">
                            AEROFLIGHT <span>/</span> ADMIN
                        </span>

                        <p>Operations workspace</p>
                    </div>

                    <div className="admin-topbar-actions">

                        <ThemeToggle />

                        <div className="admin-account-chip">
                            <span className="admin-avatar">
                                <CircleUserRound size={18} />
                            </span>

                            <span>Administrator</span>
                        </div>

                    </div>

                </header>

                <main className="admin-content">
                    <Outlet />
                </main>

            </div>

        </div>
    );


}