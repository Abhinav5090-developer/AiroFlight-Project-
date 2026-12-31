import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Plane,
  ArrowLeftRight,
  Search,
  CalendarDays,
  MapPin,
  ShieldCheck,
  Headphones,
  Network,
  RefreshCw,
} from "lucide-react";
import "../../styles/Home.css";
import taj from "../../assets/airo/taj.png";
import china from "../../assets/airo/china.png";
import rio from "../../assets/airo/rio.png";
import rome from "../../assets/airo/rome.png";
import dubai from "../../assets/airo/dubai.png";
import paris from "../../assets/airo/paris.png";
const destinations = [
  ["Taj Mahal", "Agra, Uttar Pradesh", "44,800", "4.8", taj],
  [
    "The Great Wall Of China",
    "Shanhaiguan, Northern China",
    "56,500",
    "4.9",
    china,
  ],
  ["Christ the Redeemer", "Rio de Janeiro, Brazil", "59,800", "4.7", rio],
  ["The Colosseum", "Rome, Italy", "40,800", "4.8", rome],
  ["The Burj Khalifa", "Dubai, United Arab Emirates", "49,500", "4.9", dubai],
  ["The Eiffel Tower", "Paris, France", "38,600", "4.8", paris],
];
const features = [
  [
    ShieldCheck,
    "Best Fare Guarantee",
    "Compare fares and find a journey that fits your budget.",
  ],
  [
    RefreshCw,
    "Flexible Changes",
    "Change your travel dates or passenger details on eligible tickets.",
  ],
  [
    Headphones,
    "24/7 Global Concierge",
    "Travel support to assist with your itinerary.",
  ],
  [
    Network,
    "500+ Partner Airlines",
    "Explore cross-alliance itineraries and destinations.",
  ],
];
export default function Home() {
const [trip, setTrip] = useState("Round Trip");
const [from, setFrom] = useState("San Francisco");
const [to, setTo] = useState("Tokyo Narita");
const [depart, setDepart] = useState("2026-11-23");
const navigate = useNavigate();
const [ret, setRet] = useState("2026-11-28");
const [notice, setNotice] = useState("");
const [filters, setFilters] = useState([]);
const [day, setDay] = useState(23);
const demo = () =>
    setNotice(
      "Flight search and live fares will be available when the flight API is connected.",
    );
  return (
    <main className="af-home">
      <section className="af-hero">
        <div className="af-hero-copy">
          <span className="af-eyebrow">✦ ELEVATE YOUR TRAVEL JOURNEY</span>
          <h1>
            Experience
            <br />
            The Flight!
          </h1>
          <p>
            Curated global journeys, crystal-clear fares, and a frictionless
            booking experience for modern wanderers.
          </p>
          <a href="#flights" className="af-white-btn">
            Explore Routes ↓
          </a>
        </div>
      </section>
      <form
    className="af-search"
    id="flights"
    onSubmit={(e) => {
        e.preventDefault();
        navigate("/travel/search");
    }}
      >
        <div className="af-search-top">
          <div className="af-tabs">
            {["Round Trip", "One Way", "Multi-City"].map((t) => (
              <button
                type="button"
                key={t}
                className={trip === t ? "active" : ""}
                onClick={() => {
                  setTrip(t);
                  if (t === "Multi-City")
                    setNotice("Multi-city itinerary support is planned.");
                  else setNotice("");
                }}
              >
                {t}
              </button>
            ))}
          </div>
          <div className="af-travel-options">
            <select aria-label="Passengers" defaultValue="1 Adult">
              {["1 Adult", "2 Adults", "3 Adults", "4 Adults"].map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
            <select aria-label="Cabin">
              <option>Economy</option>
              <option>Business</option>
              <option>First</option>
            </select>
          </div>
        </div>
        <div className="af-search-fields">
          <label>
            <Plane />
            <span>
              FROM WHERE
              <input
                value={from}
                onChange={(e) => setFrom(e.target.value)}
                placeholder="Enter departure city"
                required
              />
            </span>
          </label>
          <button
            className="af-swap"
            type="button"
            aria-label="Swap cities"
            onClick={() => {
              setFrom(to);
              setTo(from);
            }}
          >
            <ArrowLeftRight size={18} />
          </button>
          <label>
            <Plane />
            <span>
              TO WHERE
              <input
                value={to}
                onChange={(e) => setTo(e.target.value)}
                placeholder="Enter destination city"
                required
              />
            </span>
          </label>
          <label className="af-dates">
            <CalendarDays />
            <span>
              DEPARTURE
              <input
                type="date"
                value={depart}
                onChange={(e) => setDepart(e.target.value)}
                required
              />
              {trip !== "One Way" && (
                <input
                  aria-label="Return date"
                  type="date"
                  min={depart}
                  value={ret}
                  onChange={(e) => setRet(e.target.value)}
                  required
                />
              )}
            </span>
          </label>
          <button className="af-blue" type="submit">
            <Search size={18} /> Search
          </button>
        </div>
        <div className="af-filters">
          FAST FILTERS:{" "}
          {[
            "Direct Flights Only",
            "Star Alliance & SkyTeam",
            "Free Cancellation",
            "Under ₹55,000",
          ].map((f) => (
            <button
              type="button"
              key={f}
              aria-pressed={filters.includes(f)}
              className={filters.includes(f) ? "active" : ""}
              onClick={() =>
                setFilters((old) =>
                  old.includes(f) ? old.filter((x) => x !== f) : [...old, f],
                )
              }
            >
              {f}
            </button>
          ))}
        </div>
        {notice && (
          <p role="status" className="af-notice">
            {notice}
          </p>
        )}
      </form>

<nav className="af-quick-links">

    <Link to="/travel/saved">
        My Wishlist
    </Link>

    <Link to="/travel/cart">
        My Cart
    </Link>

    <Link to="/travel/passengers">
        Passengers
    </Link>

    <Link to="/travel/bookings">
        My Bookings
    </Link>

    <Link to="/profile">
        My Profile
    </Link>

</nav>

<section className="af-fare">

</section>
      <section className="af-fare">
        <small>FLIGHT TIMING PRECISION</small>
        <h2>Calendar &amp; Low Fare Matrix</h2>
        <p className="af-muted">
          Selected Travel Window: November 2026 · Demo fares
        </p>
        <div className="af-fare-grid">
          <div className="af-calendar">
            <h3>November 2026</h3>
            <div className="af-cal-dates">
              <span>
                DEPART
                <br />
                <b>Nov {day}</b>
              </span>
              <span>
                RETURN
                <br />
                <b>Nov 28</b>
              </span>
            </div>
            <div className="af-days">
              {["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"].map((d) => (
                <span key={d}>{d}</span>
              ))}
              {Array.from({ length: 30 }, (_, i) => i + 1).map((d) => (
                <button
                  type="button"
                  key={d}
                  className={
                    d === day ? "chosen" : d > day && d <= 28 ? "range" : ""
                  }
                  onClick={() => setDay(d)}
                >
                  {d}
                </button>
              ))}
            </div>
            <button
              className="af-dark"
              onClick={() => {
                setDepart(`2026-11-${String(day).padStart(2, "0")}`);
                if (day > 28) setRet(`2026-11-${day}`);
              }}
            >
              Apply dates
            </button>
          </div>
          <div className="af-predict-wrap">
            <div className="af-predict">
              <small>FARE HORIZON</small>
              <h3>Optimal Flight Booking Predictor</h3>
              <p>
                Fares for SFO → NRT are currently <b>18% lower than average</b>{" "}
                in this design example.
              </p>
              <div className="af-chart">
                <div>
                  Nov 19Nov 21<b>Nov 23 (₹51,800 Best)</b>Nov
                  26Nov 29
                </div>
                <svg
                  viewBox="0 0 600 110"
                  role="img"
                  aria-label="Illustrative fare trend"
                >
                  <defs>
                    <linearGradient id="af-fill" x1="0" x2="0" y1="0" y2="1">
                      <stop stopColor="#0050df" stopOpacity=".24" />
                      <stop offset="1" stopColor="#0050df" stopOpacity="0" />
                    </linearGradient>
                  </defs>
                  <path
                    d="M0 80 Q65 100 155 68 T310 30 T440 75 T600 90 V110 H0Z"
                    fill="url(#af-fill)"
                  />
                  <path
                    d="M0 80 Q65 100 155 68 T310 30 T440 75 T600 90"
                    stroke="#0050df"
                    strokeWidth="4"
                    fill="none"
                  />
                  <circle
                    cx="310"
                    cy="30"
                    r="8"
                    fill="#0050df"
                    stroke="white"
                    strokeWidth="3"
                  />
                </svg>
              </div>
            </div>
            <div className="af-flight">
              <span>
                JL <b>Japan Airlines • JL 001</b>
                <br />
                <small>11h 15m · Boeing 787-9 Dreamliner</small>
              </span>
              <b>₹51,800</b>
              <button className="af-blue" onClick={demo}>
                Select
              </button>
            </div>
          </div>
        </div>
      </section>
      <section id="destinations" className="af-section">
        <small>WORLD WONDERS</small>
        <h2>Popular Destinations</h2>
        <p className="af-muted">
          Handpicked legendary landmarks with traveler ratings and sample fares.
        </p>
        <div className="af-destination-grid">
          {destinations.map(([name, place, price, rating, img]) => (
            <article className="af-destination" key={name}>
              <div className="af-photo">
                <img src={img} alt={name} />
                <span>★ {rating}</span>
              </div>
              <div className="af-destination-body">
                <h3>{name}</h3>
                <p>
                  <MapPin size={13} />
                  {place}
                </p>
                <div className="af-price">
                  <div>
                    <small>Fares from</small>
                    <br />
                    <b>₹{price}</b>
                  </div>
                  <button
                    onClick={() => {
                      setTo(place);
                      document
                        .getElementById("flights")
                        .scrollIntoView({ behavior: "smooth" });
                    }}
                  >
                    Book Flight
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>
      </section>
      <section className="af-promos" id="offers">
        <article>
          <small>FLASH SALE</small>
          <h2>25% Off Across European Capitals</h2>
          <p>London, Amsterdam, Zurich and Madrid.</p>
          <a href="#flights" className="af-white-btn">
            Claim Promo
          </a>
        </article>
        <article>
          <small>ISLAND HORIZONS</small>
          <h2>Winter Escapes to Bali &amp; Maldives</h2>
          <p>Discover premium island journeys.</p>
          <a href="#flights" className="af-white-btn">
            View Escapes
          </a>
        </article>
      </section>
      <section className="af-section af-why" id="about">
        <small>ENGINEERED FOR TRAVEL</small>
        <h2>Why Fly With AeroFlight</h2>
        <p className="af-muted">
          Setting the standard in transparent flight booking and effortless
          journeys.
        </p>
        <div className="af-feature-grid">
          {features.map(([Icon, title, description]) => (
            <article key={title}>
              <Icon />
              <h3>{title}</h3>
              <p>{description}</p>
            </article>
          ))}
        </div>
      </section>
      <section className="af-reviews">
        <small>TRAVELER EXPERIENCES · DESIGN EXAMPLES</small>
        <h2>Loved by Jetsetters</h2>
        <div className="af-review-grid">
          {[
            ["Marcus Vance", "The low-fare calendar makes planning easy."],
            ["Sophia Lauren", "A simple and flexible booking experience."],
            [
              "David Al-Mansoor",
              "A clean design with clear baggage information.",
            ],
          ].map(([name, quote]) => (
            <article key={name}>
              <p>“{quote}”</p>
              <b>{name}</b>
              <small>Sample testimonial</small>
            </article>
          ))}
        </div>
      </section>
    </main>
  );
}
