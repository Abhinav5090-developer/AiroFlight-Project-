import { Mail, Share2, MessageSquare } from 'lucide-react';
import '../styles/AeroLayout.css';
export default function Footer() {
    return <footer className="af-footer"><div className="af-footer-grid">
        <div><h3>AeroFlight</h3><p>Effortless aerodynamic travel engineered for modern journeys. Book premier flights worldwide with transparent fares and horizon clarity.</p>
        <div className="af-social"><Share2 /><MessageSquare /><Mail /></div>
        </div>
        <div><h4>EXPLORE</h4><a href="/#flights">Flight Search</a><a href="/#destinations">Top Destinations</a>
        <span>Route Network</span><a href="/#offers">Special Offers</a></div>
        <div><h4>SUPPORT &amp; TRUST</h4><span>Manage Booking</span><span>Flight Status</span><span>Baggage Rules</span><span>Help Center</span><span>Corporate Policy</span></div>
        <div><h4>FLIGHT CLUB NEWSLETTER</h4><p>Receive fare drops and travel inspiration directly to your inbox.</p><input type="email" placeholder="Your email" aria-label="Newsletter email" disabled /><button disabled>Subscribe</button><small>Coming soon</small></div></div>
        <div className="af-footer-bottom"><span>© {new Date().getFullYear()} AeroFlight Corporation. All rights reserved.</span><div><span>Privacy Policy</span><span>Terms of Carriage</span><span>Accessibility</span></div></div>
        </footer>
}