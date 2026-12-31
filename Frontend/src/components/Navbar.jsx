import { Link, useNavigate } from 'react-router-dom';
import { Plane, UserCircle } from 'lucide-react';
import { useAuth } from "../context/useAuth";
import ThemeToggle from "./ThemeToggle";
import '../styles/AeroLayout.css';
export default function Navbar() {
    const { customerAuth, logout } = useAuth();
    const navigate = useNavigate(); return <nav className="af-nav"><Link className="af-brand" to="/"><Plane size={25} /> AeroFlight</Link>
        <div className="af-nav-links"><Link to="/">Home</Link><a href="/#flights">Flights</a><a href="/#destinations">Destinations</a><a href="/#offers">Offers</a></div>
        <div className="af-nav-actions"><ThemeToggle />{customerAuth ? <><Link to="/profile" aria-label="Profile"><UserCircle /></Link><button onClick={() => { logout('customer'); navigate('/login'); }}>Logout</button></> : <><Link to="/login">Login</Link><Link className="af-nav-signup" to="/register">Sign Up</Link></>}</div>
    </nav>
}
