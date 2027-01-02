# Admin flight and catalog management

Copy the three JSX files into Frontend/src/pages/admin/. Keep existing admin dashboard and wallet components.
All pages use the existing named adminApi and publicApi exports in src/api/axios.js and the existing airoTravelUpgrade.css.

In App.jsx import:
```jsx
import FlightManagement from "./pages/admin/FlightManagement";
import FareManagement from "./pages/admin/FareManagement";
import AdminCatalog from "./pages/admin/AdminCatalog";
```
Inside Routes add or replace these paths, retaining your existing ProtectedRoute and role="admin":
```jsx
<Route path="/admin/flights" element={<ProtectedRoute role="admin"><FlightManagement /></ProtectedRoute>} />
<Route path="/admin/flights/:id/fares" element={<ProtectedRoute role="admin"><FareManagement /></ProtectedRoute>} />
<Route path="/admin/airlines" element={<ProtectedRoute role="admin"><AdminCatalog key="airlines" kind="airlines" /></ProtectedRoute>} />
<Route path="/admin/airports" element={<ProtectedRoute role="admin"><AdminCatalog key="airports" kind="airports" /></ProtectedRoute>} />
<Route path="/admin/aircraft" element={<ProtectedRoute role="admin"><AdminCatalog key="aircraft" kind="aircraft" /></ProtectedRoute>} />
```

In AdminDashboard.jsx (inside its navigation; import Link exactly once if not there):
```jsx
<Link to="/admin/flights">Flights & fares</Link>
<Link to="/admin/airlines">Airlines</Link>
<Link to="/admin/airports">Airports</Link>
<Link to="/admin/aircraft">Aircraft</Link>
```

API requirements (check actual adminpanel/urls.py before changing paths):
- /api/admin/flights/, /api/admin/flights/<pk>/ (GET/POST and GET/PATCH respectively)
- /api/admin/flights/<pk>/delete/ DELETE, /restore/ PATCH
- /api/admin/flights/deleted/ GET
- /api/admin/flights/<pk>/fares/ GET/POST
- /api/admin/flights/<pk>/fares/<fare_id>/ GET/PATCH
- /api/admin/flights/<pk>/fares/<fare_id>/status/ PATCH {"is_active":false}
- /api/admin/airlines/, /api/admin/airports/, /api/admin/aircrafts/ with GET/POST, <pk>/ GET/PATCH, <pk>/status/ PATCH, <pk>/delete/ DELETE, <pk>/restore/ PATCH, deleted/ GET.
- /api/travel/airports/, /api/travel/airlines/ public catalog GET.
Do not add duplicate URL patterns. If any existing paths differ, correct the corresponding URL strings in JSX. Your earlier backend snapshot contains the flight and fare view classes. Current routing and serializers were not provided. Existing backend app must enforce super-admin permissions and check capacity, reservations and valid flight state. Never use real airline inventory from this demo. Existing backend soft-delete implementation may not guard confirmed bookings; verify backend policy before production use. Deleting or drastically changing a booked flight needs a real cancellation/rebooking workflow. Reserved seats are display-only, not manually editable. Flight departure and arrival are entered in admin browser local time and sent in UTC ISO format. All views show server validation errors. Aircraft image upload, full reports and booked-flight cancellation workflow are not included.
Run npm run lint and npm run build, start both servers, log in as admin, and test add airline, add aircraft, add flight, set scheduled status, add fare/capacity, update, deactivate/activate fare, and soft delete/restore unbooked test records. Customer search should reflect the active scheduled flights and fares.
