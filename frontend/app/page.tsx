"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { HOSPITALS, SERVICES, getHospitalStatus } from "@/lib/data";
import { MapPin, Search, Star, Clock, Calendar, Loader2 } from "lucide-react";

const STATS = [
  { value: "500+",   label: "Hospitals" },
  { value: "2,000+", label: "Doctors" },
  { value: "₹50 Cr+",label: "Saved on Medical Bills" },
  { value: "4.8★",   label: "Average Rating" },
];

const HOW = [
  { n: "1", label: "Enter Location", desc: "Search by city or use GPS to find hospitals near you.",
    icon: <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#1B4332" strokeWidth="2" strokeLinecap="round"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg> },
  { n: "2", label: "Compare Prices", desc: "View side-by-side pricing from verified hospitals — no hidden costs.",
    icon: <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#1B4332" strokeWidth="2" strokeLinecap="round"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/><line x1="2" y1="20" x2="22" y2="20"/></svg> },
  { n: "3", label: "Book a Slot", desc: "Choose a doctor, pick a time slot, and confirm in seconds.",
    icon: <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#1B4332" strokeWidth="2" strokeLinecap="round"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg> },
  { n: "4", label: "Pay & Get Bill", desc: "Pay via UPI or card. Get an itemized digital bill with GST breakdown.",
    icon: <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#1B4332" strokeWidth="2" strokeLinecap="round"><polyline points="20 6 9 17 4 12"/></svg> },
];

function HospitalCard({ h }: { h: typeof HOSPITALS[0] }) {
  const status = getHospitalStatus(h);
  return (
    <div className="card-hover p-6">
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 14 }}>
        <span className={`badge ${h.type === "Government" ? "badge-gov" : "badge-private"}`}>{h.type} Hospital</span>
        {h.emergency && <span className="badge badge-red">24/7 Emergency</span>}
        <span className={`badge ${status.color === "green" ? "badge-green" : "badge-orange"}`}>{status.label}</span>
        <div style={{ marginLeft: "auto" }}>
          <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 11, color: "#718096" }}>MRI Scan</div>
          <div className="price" style={{ fontSize: 20 }}>₹{h.mriPrice.toLocaleString("en-IN")}</div>
          <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, color: "#718096" }}>{h.priceRange} price range</div>
        </div>
      </div>
      <h3 style={{ fontFamily: "'Playfair Display',serif", fontSize: 20, fontWeight: 700, color: "#1B4332", marginBottom: 6 }}>{h.name}</h3>
      <div style={{ display: "flex", alignItems: "center", gap: 6, fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#718096", marginBottom: 8 }}>
        <MapPin size={12} /> {h.area} · {h.distanceKm} km
      </div>
      <div style={{ display: "flex", alignItems: "center", gap: 16, marginBottom: 12 }}>
        <span style={{ display: "flex", alignItems: "center", gap: 4, fontSize: 13, color: "#4A5568" }}>
          <Star size={12} style={{ color: "#F59E0B", fill: "#F59E0B" }} /> {h.rating} ({h.reviewCount.toLocaleString("en-IN")})
        </span>
        <span style={{ display: "flex", alignItems: "center", gap: 4, fontSize: 13, color: "#718096" }}>
          <Clock size={12} /> {h.is24h ? "Open 24/7" : `${h.openTime}–${h.closeTime}`}
        </span>
      </div>
      <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 16 }}>
        {h.services.slice(0, 5).map((s) => <span key={s} className="badge badge-green" style={{ fontSize: 11 }}>{s}</span>)}
      </div>
      <Link href={`/hospitals`} className="btn-primary" style={{ width: "100%", justifyContent: "center", gap: 8 }}>
        <Calendar size={14} /> Book Appointment
      </Link>
    </div>
  );
}

function ServiceCard({ s }: { s: typeof SERVICES[0] }) {
  return (
    <div className="card-hover" style={{ padding: 24 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 6 }}>
        <h3 style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 18, fontWeight: 700, color: "#1A1A1A" }}>{s.name}</h3>
        <span style={{ display: "flex", alignItems: "center", gap: 4, fontSize: 13, fontWeight: 600, color: "#F59E0B" }}>
          <Star size={12} style={{ fill: "#F59E0B" }} /> {s.rating}
        </span>
      </div>
      <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#718096", marginBottom: 10 }}>{s.duration}</div>
      <p style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#4A5568", lineHeight: 1.5, marginBottom: 14 }}>{s.description}</p>
      <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 20 }}>
        {s.tags.map((t) => <span key={t} className="badge badge-green" style={{ fontSize: 11 }}>{t}</span>)}
      </div>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
        <div>
          <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, color: "#718096" }}>Starting from</div>
          <div className="price" style={{ fontSize: 22 }}>₹{s.startingPrice.toLocaleString("en-IN")}</div>
        </div>
        <Link href="/hospitals" className="btn-primary" style={{ padding: "8px 20px", fontSize: 14 }}>Book</Link>
      </div>
    </div>
  );
}

export default function HomePage() {
  const [search, setSearch] = useState("");
  const [location, setLocation] = useState("Greater Noida, Uttar Pradesh");
  const [gpsLoading, setGpsLoading] = useState(false);
  const [gpsError, setGpsError] = useState("");
  const router = useRouter();
  const topHospitals = HOSPITALS.slice(0, 3);

  // ── GPS: get real location ────────────────────────────────────────────────
  const handleGPS = () => {
    if (!navigator.geolocation) {
      setGpsError("GPS not supported by your browser.");
      return;
    }
    setGpsLoading(true);
    setGpsError("");
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        try {
          const { latitude, longitude } = pos.coords;
          // Free reverse-geocode via nominatim (no key needed)
          const res = await fetch(
            `https://nominatim.openstreetmap.org/reverse?lat=${latitude}&lon=${longitude}&format=json`,
            { headers: { "Accept-Language": "en" } }
          );
          const data = await res.json();
          const addr = data.address || {};
          const parts = [
            addr.suburb || addr.neighbourhood || addr.village || addr.town,
            addr.city || addr.county || addr.state_district,
            addr.state,
          ].filter(Boolean);
          const place = parts.length > 0 ? parts.join(", ") : `${latitude.toFixed(4)}, ${longitude.toFixed(4)}`;
          setLocation(place);
        } catch {
          setLocation("Location detected");
        } finally {
          setGpsLoading(false);
        }
      },
      (err) => {
        setGpsLoading(false);
        if (err.code === 1) setGpsError("Location permission denied. Please allow access.");
        else setGpsError("Could not get your location. Try again.");
      },
      { timeout: 10000, maximumAge: 60000 }
    );
  };

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    const q = search.trim() || location;
    router.push(`/hospitals?q=${encodeURIComponent(q)}`);
  };

  return (
    <>
      {/* ── HERO ── */}
      <section style={{ background: "#F0FFF4", padding: "80px 0" }}>
        <div style={{ maxWidth: 1280, margin: "0 auto", padding: "0 24px", display: "grid", gridTemplateColumns: "55% 45%", gap: 64, alignItems: "center" }}>
          <div className="animate-fade-in-up">
            <h1 style={{ fontFamily: "'Playfair Display',serif", fontSize: "clamp(2.4rem,4.5vw,3.2rem)", fontWeight: 700, color: "#1B4332", lineHeight: 1.13, marginBottom: 20 }}>
              Find the Right Care,<br />Near You.
            </h1>
            <p style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 17, color: "#4A5568", lineHeight: 1.65, marginBottom: 32 }}>
              Compare MRI, CT Scan, X-ray prices. Book doctor appointments. Pay online. All in one place.
            </p>

            {/* Location pill with GPS */}
            <div style={{ display: "flex", alignItems: "center", gap: 12, background: "#FFFFFF", border: "1.5px solid #C6F6D5", borderRadius: 50, padding: "10px 16px", marginBottom: 12, maxWidth: 480 }}>
              <MapPin size={16} style={{ color: "#1B4332", flexShrink: 0 }} />
              <span style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#4A5568", flex: 1, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                {gpsLoading ? "Detecting location…" : location}
              </span>
              <button
                id="gps-button"
                onClick={handleGPS}
                disabled={gpsLoading}
                title="Use my GPS location"
                style={{ background: "#D8F3DC", border: "none", borderRadius: 50, width: 32, height: 32, display: "flex", alignItems: "center", justifyContent: "center", cursor: gpsLoading ? "wait" : "pointer", flexShrink: 0 }}
              >
                {gpsLoading
                  ? <Loader2 size={14} style={{ color: "#1B4332", animation: "spin 1s linear infinite" }} />
                  : <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#1B4332" strokeWidth="2.5"><circle cx="12" cy="12" r="3"/><path d="M12 1v4M12 19v4M4.22 4.22l2.83 2.83M16.95 16.95l2.83 2.83M1 12h4M19 12h4M4.22 19.78l2.83-2.83M16.95 7.05l2.83-2.83"/></svg>
                }
              </button>
            </div>
            {gpsError && (
              <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, color: "#E53E3E", marginBottom: 8, paddingLeft: 16 }}>
                ⚠ {gpsError}
              </div>
            )}

            {/* Search bar */}
            <form onSubmit={handleSearch}
              style={{ display: "flex", gap: 0, background: "#FFFFFF", border: "1.5px solid #C6F6D5", borderRadius: 50, overflow: "hidden", maxWidth: 480 }}>
              <div style={{ display: "flex", alignItems: "center", flex: 1, paddingLeft: 16 }}>
                <Search size={16} style={{ color: "#A0AEC0", flexShrink: 0, marginRight: 10 }} />
                <input
                  id="home-search"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search hospital, doctor, service or area..."
                  style={{ border: "none", outline: "none", fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#1A1A1A", width: "100%", background: "transparent" }}
                />
              </div>
              <button type="submit" className="btn-primary" style={{ borderRadius: 50, margin: 4, padding: "10px 24px" }}>Search</button>
            </form>

            {/* First-time discount banner */}
            <div style={{ display: "flex", alignItems: "center", gap: 10, marginTop: 16, background: "#FFFBEB", border: "1px solid #FCD34D", borderRadius: 10, padding: "10px 16px", maxWidth: 480 }}>
              <span style={{ fontSize: 18 }}>🎁</span>
              <div>
                <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 13, fontWeight: 700, color: "#92400E" }}>First booking? Get 15% off!</div>
                <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 11, color: "#B45309" }}>Use code <strong>FIRSTCARE</strong> at checkout. Valid for 3 months.</div>
              </div>
            </div>
          </div>

          {/* Right — Hospital SVG illustration */}
          <div className="animate-fade-in-up delay-200" style={{ display: "flex", justifyContent: "center" }}>
            <svg width="380" height="320" viewBox="0 0 380 320" fill="none" xmlns="http://www.w3.org/2000/svg">
              <rect width="380" height="320" rx="24" fill="#E8F5EE"/>
              <rect y="240" width="380" height="80" rx="0" fill="#C6F6D5"/>
              <rect x="110" y="80" width="160" height="170" rx="6" fill="#FFFFFF" stroke="#C6F6D5" strokeWidth="1.5"/>
              <rect x="100" y="65" width="180" height="22" rx="4" fill="#1B4332"/>
              <rect x="184" y="30" width="12" height="42" rx="3" fill="#52B788"/>
              <rect x="172" y="42" width="36" height="12" rx="3" fill="#52B788"/>
              {[0,1,2].map((col) => [0,1,2].map((row) => (
                <rect key={`${col}-${row}`} x={135 + col * 46} y={100 + row * 44} width={28} height={28} rx={4} fill="#D8F3DC" stroke="#C6F6D5" strokeWidth={1}/>
              )))}
              <rect x="171" y="192" width="38" height="58" rx="4" fill="#1B4332"/>
              <circle cx="203" cy="222" r="3" fill="#52B788"/>
              <rect x="140" y="145" width="100" height="24" rx="4" fill="#F0FFF4"/>
              <text x="190" y="161" textAnchor="middle" fontFamily="DM Sans,sans-serif" fontSize="10" fontWeight="600" fill="#1B4332">HOSPITAL</text>
              <rect x="56" y="200" width="8" height="50" rx="2" fill="#52B788"/>
              <ellipse cx="60" cy="190" rx="22" ry="28" fill="#52B788" opacity="0.7"/>
              <ellipse cx="60" cy="180" rx="16" ry="22" fill="#2D6A4F"/>
              <rect x="316" y="200" width="8" height="50" rx="2" fill="#52B788"/>
              <ellipse cx="320" cy="190" rx="22" ry="28" fill="#52B788" opacity="0.7"/>
              <ellipse cx="320" cy="180" rx="16" ry="22" fill="#2D6A4F"/>
              <rect x="30" y="220" width="68" height="32" rx="6" fill="#FFFFFF" stroke="#C6F6D5" strokeWidth="1.5"/>
              <rect x="30" y="220" width="22" height="32" rx="6" fill="#1B4332"/>
              <rect x="47" y="228" width="8" height="16" rx="1" fill="#52B788"/>
              <rect x="43" y="232" width="16" height="8" rx="1" fill="#52B788"/>
              <circle cx="44" cy="254" r="7" fill="#1A1A1A"/><circle cx="44" cy="254" r="4" fill="#C6F6D5"/>
              <circle cx="82" cy="254" r="7" fill="#1A1A1A"/><circle cx="82" cy="254" r="4" fill="#C6F6D5"/>
              <rect x="171" y="250" width="38" height="70" fill="#FFFFFF" opacity="0.6"/>
            </svg>
          </div>
        </div>
      </section>

      {/* ── STATS ── */}
      <section style={{ background: "#D8F3DC", padding: "40px 0" }}>
        <div style={{ maxWidth: 1280, margin: "0 auto", padding: "0 24px", display: "grid", gridTemplateColumns: "repeat(4,1fr)", gap: 20 }}>
          {STATS.map((s) => (
            <div key={s.label} className="card" style={{ padding: "28px 24px", textAlign: "center" }}>
              <div style={{ fontFamily: "'Playfair Display',serif", fontSize: 36, fontWeight: 700, color: "#1B4332" }}>{s.value}</div>
              <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#4A5568", marginTop: 6 }}>{s.label}</div>
            </div>
          ))}
        </div>
      </section>

      {/* ── HOW IT WORKS ── */}
      <section style={{ background: "#F0FFF4", padding: "80px 0" }}>
        <div style={{ maxWidth: 1280, margin: "0 auto", padding: "0 24px" }}>
          <div style={{ textAlign: "center", marginBottom: 56 }}>
            <h2 style={{ fontFamily: "'Playfair Display',serif", fontSize: 36, fontWeight: 700, color: "#1B4332", marginBottom: 12 }}>How BeKind Works</h2>
            <p style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 17, color: "#4A5568" }}>Get the care you need in 4 simple steps.</p>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(4,1fr)", gap: 24, position: "relative" }}>
            <div style={{ position: "absolute", top: 36, left: "12.5%", right: "12.5%", height: 2, borderTop: "2px dashed #C6F6D5", zIndex: 0 }} />
            {HOW.map((step) => (
              <div key={step.n} className="animate-fade-in-up" style={{ textAlign: "center", position: "relative", zIndex: 1 }}>
                <div style={{ width: 64, height: 64, borderRadius: "50%", background: "#1B4332", color: "#FFFFFF", display: "flex", alignItems: "center", justifyContent: "center", margin: "0 auto 20px", fontFamily: "'Playfair Display',serif", fontSize: 22, fontWeight: 700 }}>
                  {step.n}
                </div>
                <div style={{ width: 48, height: 48, background: "#D8F3DC", borderRadius: 12, display: "flex", alignItems: "center", justifyContent: "center", margin: "0 auto 16px" }}>
                  {step.icon}
                </div>
                <h3 style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 16, fontWeight: 700, color: "#1A1A1A", marginBottom: 8 }}>{step.label}</h3>
                <p style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#718096", lineHeight: 1.55 }}>{step.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── POPULAR SERVICES ── */}
      <section style={{ background: "#FFFFFF", padding: "80px 0" }}>
        <div style={{ maxWidth: 1280, margin: "0 auto", padding: "0 24px" }}>
          <div style={{ textAlign: "center", marginBottom: 48 }}>
            <h2 style={{ fontFamily: "'Playfair Display',serif", fontSize: 36, fontWeight: 700, color: "#1B4332", marginBottom: 12 }}>Popular Services</h2>
            <p style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 16, color: "#4A5568" }}>Transparent pricing across hospitals near you</p>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(3,1fr)", gap: 24 }}>
            {SERVICES.slice(0, 6).map((s) => <ServiceCard key={s.id} s={s} />)}
          </div>
        </div>
      </section>

      {/* ── TOP HOSPITALS ── */}
      <section style={{ background: "#F0FFF4", padding: "80px 0" }}>
        <div style={{ maxWidth: 1280, margin: "0 auto", padding: "0 24px" }}>
          <div style={{ textAlign: "center", marginBottom: 48 }}>
            <h2 style={{ fontFamily: "'Playfair Display',serif", fontSize: 36, fontWeight: 700, color: "#1B4332", marginBottom: 12 }}>Top Hospitals Near You</h2>
            <p style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 16, color: "#4A5568" }}>Government and private hospitals across Delhi NCR</p>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(3,1fr)", gap: 24 }}>
            {topHospitals.map((h) => <HospitalCard key={h.id} h={h} />)}
          </div>
          <div style={{ textAlign: "center", marginTop: 40 }}>
            <Link href="/hospitals" className="btn-outline">Find more hospitals</Link>
          </div>
        </div>
      </section>
    </>
  );
}
