import { Routes, Route, Link, useLocation, Navigate } from "react-router-dom";

import {
  FlightSearch,
  FlightDetails,
  SavedFlights,
  Cart,
  Passengers,
  Checkout,
  MyBookings,
} from "./pages/customer/AiroTravel";

import { useAuth } from "./context/useAuth";

import Navbar from "./components/Navbar";
import Footer from "./components/Footer";
import GuestRoute from "./components/GuestRoute";
import ProtectedRoute from "./components/ProtectedRoute";

import Home from "./pages/customer/Home";
import VerifyOTP from "./pages/customer/VerifyOTP";
import Profile from "./pages/customer/Profile";
import AuthPortal from "./pages/AuthPortal";

import AdminDashboard from "./pages/admin/AdminDashboard";
import FlightManagement from "./pages/admin/FlightManagement";
import FareManagement from "./pages/admin/FareManagement";
import AdminCatalog from "./pages/admin/AdminCatalog";
import AdminLayout from "./components/AdminLayout";
import AdminWallet from "./pages/admin/AdminWallet";
import DemoQRPayment from "./pages/customer/DemoQRPayment";

import "./App.css";

// Customer travel route protection

function AiroProtected({ children }) {
  const { customerAuth } = useAuth();

  return customerAuth ? children : <Navigate to="/login" replace />;
}

function App() {
  const { pathname } = useLocation();

  const isAdminRoute = pathname === "/admin" || pathname.startsWith("/admin/");

  const isAuthRoute = ["/login", "/register", "/verify-otp"].includes(pathname);

  const showSiteChrome = !isAdminRoute && !isAuthRoute;

  return (
    <>
      {showSiteChrome && <Navbar />}

      <Routes>
        {/* Homepage */}

        <Route path="/" element={<Home />} />

        {/* Customer authentication */}

        <Route
          path="/login"
          element={
            <GuestRoute>
              <AuthPortal initialRole="user" initialMode="login" />
            </GuestRoute>
          }
        />

        <Route
          path="/register"
          element={
            <GuestRoute>
              <AuthPortal initialRole="user" initialMode="register" />
            </GuestRoute>
          }
        />

        <Route
          path="/verify-otp"
          element={
            <GuestRoute>
              <VerifyOTP />
            </GuestRoute>
          }
        />

        {/* Customer profile */}

        <Route
          path="/profile"
          element={
            <ProtectedRoute>
              <Profile />
            </ProtectedRoute>
          }
        />

        {/* Flight search */}

        <Route path="/travel/search" element={<FlightSearch />} />

        {/* Flight details */}

        <Route path="/travel/flights/:id" element={<FlightDetails />} />

        {/* Wishlist */}

        <Route
          path="/travel/saved"
          element={
            <AiroProtected>
              <SavedFlights />
            </AiroProtected>
          }
        />

        {/* Flight cart */}

        <Route
          path="/travel/cart"
          element={
            <AiroProtected>
              <Cart />
            </AiroProtected>
          }
        />

        {/* Passenger management */}

        <Route
          path="/travel/passengers"
          element={
            <AiroProtected>
              <Passengers />
            </AiroProtected>
          }
        />

        {/* Checkout */}

        <Route
          path="/travel/checkout/:id"
          element={
            <AiroProtected>
              <Checkout />
            </AiroProtected>
          }
        />

        {/* Customer bookings */}

        <Route
          path="/travel/bookings"
          element={
            <AiroProtected>
              <MyBookings />
            </AiroProtected>
          }
        />

        {/* Admin authentication */}

        <Route
          path="/admin/login"
          element={<AuthPortal initialRole="admin" />}
        />
        {/*Admin dashboard */}
        <Route
          path="/admin"
          element={
            <ProtectedRoute role="admin">
              <AdminLayout />
            </ProtectedRoute>
          }
        >
          <Route path="dashboard" element={<AdminDashboard />} />

          <Route path="users" element={<AdminDashboard />} />

          <Route
            path="airports"
            element={<AdminCatalog key="airports" kind="airports" />}
          />

          <Route
            path="airlines"
            element={<AdminCatalog key="airlines" kind="airlines" />}
          />

          <Route
            path="aircraft"
            element={<AdminCatalog key="aircraft" kind="aircraft" />}
          />

          <Route path="flights" element={<FlightManagement />} />

          <Route path="flights/:id/fares" element={<FareManagement />} />

          <Route path="wallet" element={<AdminWallet />} />
        </Route>

        <Route path="/demo-qr-payment" element={<DemoQRPayment />} />

        {/* 404 page — Keep at the bottom */}

        <Route
          path="*"
          element={
            <div className="placeholder-page">
              <h1>404 - Page Not Found</h1>

              <Link to="/">Return Home</Link>
            </div>
          }
        />
      </Routes>

      {showSiteChrome && <Footer />}
    </>
  );
}

export default App;
