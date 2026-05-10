"use client";
import { useState, useMemo, useEffect, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { HOSPITALS, getHospitalStatus, type HospitalType } from "@/lib/data";
import { MapPin, Star, Clock, Phone, Calendar, SlidersHorizontal, Search, Loader2 } from "lucide-react";
import Link from "next/link";

const ALL_SERVICES = ["All Services","MRI Scan","CT Scan","X-Ray","Ultrasound","Doctor Service","ECG","Lab Test","Blood Test"];

// Service name → price field on Hospital
const SERVICE_PRICE_MAP: Record<string, keyof typeof HOSPITALS[0]> = {
  "MRI Scan":      "mriPrice",
  "CT Scan":       "ctPrice",
  "X-Ray":         "xrayPrice",
};

// Price label to show in card header
function getServicePrice(h: typeof HOSPITALS[0], service: string): { label: string; price: string } | null {
  if (service === "All Services" || service === "Doctor Service" || service === "ECG" || service === "Lab Test" || service === "Blood Test" || service === "Ultrasound") return null;
  const field = SERVICE_PRICE_MAP[service];
  if (!field) return null;
  const val = h[field] as number | undefined;
  if (!val) return null;
  return { label: service, price: `₹${val.toLocaleString("en-IN")}` };
}

// Smart location → area keyword matcher
// E.g. "Noida Sector 16" or "noida sector-16" → "Noida"
function extractAreaKeyword(query: string): string {
  const q = query.toLowerCase().replace(/[-_]/g, " ").trim();
  if (q.includes("greater noida")) return "Greater Noida";
  if (q.includes("gurgaon") || q.includes("gurugram")) return "Gurugram";
  if (q.includes("ghaziabad")) return "Ghaziabad";
  if (q.includes("noida")) return "Noida";
  if (q.includes("delhi") || q.includes("new delhi")) return "Delhi";
  return query;
}

// Known Delhi NCR areas for autocomplete
const KNOWN_AREAS = [
  "Greater Noida","Noida Sector 62","Noida Sector 128","Noida Sector 137","Noida Sector 16",
  "Noida Sector 27","Noida Sector 110","Noida Sector 50","Noida Sector 51","Noida Sector 41",
  "Kasna Greater Noida","Knowledge Park III","Omega I","Alpha 1 Greater Noida",
  "Kaushambi Ghaziabad","Vaishali Ghaziabad","Sarita Vihar Delhi","Saket Delhi",
  "Ring Road Delhi","Ansari Nagar Delhi","Sector 38 Gurugram","Dwarka Delhi","Rohini Delhi",
];

function HospitalCard({ h, service }: { h: typeof HOSPITALS[0]; service: string }) {
  const status = getHospitalStatus(h);
  const priceInfo = getServicePrice(h, service);
  const bookHref = `/bookings?hospitalId=${h.id}${service !== "All Services" ? `&service=${encodeURIComponent(service)}` : ""}`;

  return (
    <div className="card-hover" style={{ padding: "20px 24px", marginBottom: 16 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 14 }}>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <span className={`badge ${h.type === "Government" ? "badge-gov" : "badge-private"}`}>{h.type} Hospital</span>
          {h.emergency && <span className="badge badge-red">24/7 Emergency</span>}
          <span className={`badge ${status.color === "green" ? "badge-green" : "badge-orange"}`} style={{ fontSize: 11 }}>{status.label}</span>
        </div>
        {priceInfo ? (
          <div style={{ textAlign: "right", flexShrink: 0 }}>
            <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 11, color: "#718096" }}>{priceInfo.label}</div>
            <div className="price" style={{ fontSize: 24 }}>{priceInfo.price}</div>
            <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, color: "#718096" }}>{h.priceRange} price range</div>
          </div>
        ) : service !== "All Services" ? (
          <div style={{ textAlign: "right", flexShrink: 0 }}>
            <span className="badge badge-green" style={{ fontSize: 11 }}>✓ {service} available</span>
          </div>
        ) : (
          <div style={{ textAlign: "right", flexShrink: 0 }}>
            <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 11, color: "#718096" }}>MRI Scan</div>
            <div className="price" style={{ fontSize: 24 }}>₹{h.mriPrice.toLocaleString("en-IN")}</div>
            <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, color: "#718096" }}>{h.priceRange} price range</div>
          </div>
        )}
      </div>
      <h3 style={{ fontFamily: "'Playfair Display',serif", fontSize: 22, fontWeight: 700, color: "#1B4332", marginBottom: 8 }}>{h.name}</h3>
      <div style={{ display: "flex", alignItems: "center", gap: 20, marginBottom: 12, flexWrap: "wrap" }}>
        <span style={{ display: "flex", alignItems: "center", gap: 5, fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#718096" }}>
          <MapPin size={12} /> {h.area} · {h.distanceKm} km
        </span>
        <span style={{ display: "flex", alignItems: "center", gap: 5, fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#4A5568" }}>
          <Star size={12} style={{ color: "#F59E0B", fill: "#F59E0B" }} /> {h.rating} ({h.reviewCount.toLocaleString("en-IN")})
        </span>
        <span style={{ display: "flex", alignItems: "center", gap: 5, fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#718096" }}>
          <Clock size={12} /> {h.is24h ? "Open 24/7" : `${h.openTime}–${h.closeTime}`}
        </span>
        <a href={`tel:${h.phone}`} style={{ display: "flex", alignItems: "center", gap: 5, fontSize: 13, color: "#1B4332", textDecoration: "none" }}>
          <Phone size={12} /> {h.phone}
        </a>
      </div>
      <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 16 }}>
        {h.services.map((s) => <span key={s} className="badge badge-green" style={{ fontSize: 11 }}>{s}</span>)}
      </div>
      <Link href={bookHref} className="btn-primary" style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 8 }}>
        <Calendar size={14} /> Book Appointment
      </Link>
    </div>
  );
}

function HospitalsContent() {
  const sp = useSearchParams();
  const [service,    setService]    = useState("All Services");
  const [typeFilter, setType]       = useState<"All" | HospitalType>("All");
  const [distance,   setDistance]   = useState(50);
  const [maxPrice,   setMaxPrice]   = useState(20000);
  const [location,   setLocation]   = useState("Greater Noida, Uttar Pradesh");
  const [locQuery,   setLocQuery]   = useState("");
  const [locFocused, setLocFocused] = useState(false);
  const [gpsLoading, setGpsLoading] = useState(false);
  const [gpsError,   setGpsError]   = useState("");
  const [areaFilter, setAreaFilter] = useState(""); // extracted keyword for filtering

  // Pre-fill from home search query param
  useEffect(() => {
    const q = sp?.get("q");
    if (q) {
      setLocation(q);
      setAreaFilter(extractAreaKeyword(q));
    }
  }, [sp]);

  const suggestions = locQuery.length > 1
    ? KNOWN_AREAS.filter((a) => a.toLowerCase().includes(locQuery.toLowerCase())).slice(0, 6)
    : [];

  const handleSelectLoc = (area: string) => {
    setLocation(area);
    setAreaFilter(extractAreaKeyword(area));
    setLocQuery("");
    setLocFocused(false);
  };

  // GPS handler
  const handleGPS = () => {
    if (!navigator.geolocation) { setGpsError("GPS not supported."); return; }
    setGpsLoading(true); setGpsError("");
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        try {
          const { latitude, longitude } = pos.coords;
          const res = await fetch(
            `https://nominatim.openstreetmap.org/reverse?lat=${latitude}&lon=${longitude}&format=json`,
            { headers: { "Accept-Language": "en" } }
          );
          const data = await res.json();
          const addr = data.address || {};
          const parts = [
            addr.suburb || addr.neighbourhood || addr.village || addr.town,
            addr.city || addr.county || addr.state_district,
          ].filter(Boolean);
          const place = parts.join(", ") || `${latitude.toFixed(4)}, ${longitude.toFixed(4)}`;
          setLocation(place);
          setAreaFilter(extractAreaKeyword(place));
        } catch { setLocation("Location detected"); }
        finally { setGpsLoading(false); }
      },
      (err) => {
        setGpsLoading(false);
        setGpsError(err.code === 1 ? "Permission denied." : "Could not get location.");
      },
      { timeout: 10000 }
    );
  };

  const results = useMemo(() => {
    return HOSPITALS.filter((h) => {
      if (service !== "All Services" && !h.services.includes(service)) return false;
      if (typeFilter !== "All" && h.type !== typeFilter) return false;
      if (h.distanceKm > distance) return false;
      if (h.mriPrice > maxPrice) return false;
      // Area keyword filter: if user searched "Noida", show only Noida hospitals
      if (areaFilter) {
        const kw = areaFilter.toLowerCase();
        const matchArea = h.area.toLowerCase().includes(kw) || h.city.toLowerCase().includes(kw);
        if (!matchArea) return false;
      }
      return true;
    }).sort((a, b) => {
      // Sort by: area match first, then rating
      if (areaFilter) {
        const kw = areaFilter.toLowerCase();
        const aMatch = a.area.toLowerCase().includes(kw) ? 0 : 1;
        const bMatch = b.area.toLowerCase().includes(kw) ? 0 : 1;
        if (aMatch !== bMatch) return aMatch - bMatch;
      }
      return b.rating - a.rating;
    });
  }, [service, typeFilter, distance, maxPrice, areaFilter]);

  return (
    <div style={{ minHeight: "100vh", background: "#F0FFF4" }}>
      {/* Hero */}
      <div style={{ background: "linear-gradient(135deg,#1B4332 0%,#2D6A4F 100%)", padding: "60px 0" }}>
        <div style={{ maxWidth: 1280, margin: "0 auto", padding: "0 24px", display: "flex", justifyContent: "space-between", alignItems: "center", gap: 40, flexWrap: "wrap" }}>
          <div>
            <span className="badge badge-green" style={{ marginBottom: 16, display: "inline-flex" }}>
              <MapPin size={10} /> {areaFilter || "Delhi NCR"} area
            </span>
            <h1 style={{ fontFamily: "'Playfair Display',serif", fontSize: "clamp(1.8rem,3.5vw,2.8rem)", fontWeight: 700, color: "#FFFFFF", lineHeight: 1.15, marginBottom: 16 }}>
              Care that comes to your neighbourhood.
            </h1>
            <p style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 16, color: "#B7E4C7", lineHeight: 1.65, maxWidth: 560 }}>
              Trusted hospitals across Delhi, Noida, Greater Noida, Ghaziabad and Gurugram — sorted by what&apos;s nearest to you.
            </p>
          </div>

          {/* Editable location card */}
          <div className="card" style={{ padding: "20px 24px", flexShrink: 0, minWidth: 280 }}>
            <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 11, fontWeight: 600, letterSpacing: "0.08em", textTransform: "uppercase", color: "#718096", marginBottom: 8 }}>MY LOCATION</div>
            <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 12 }}>
              <MapPin size={14} style={{ color: "#1B4332", flexShrink: 0 }} />
              <span style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#1B4332", fontWeight: 600 }}>{location}</span>
            </div>
            {/* GPS button */}
            <button onClick={handleGPS} disabled={gpsLoading}
              style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 10, padding: "6px 12px", borderRadius: 8, border: "1.5px solid #C6F6D5", background: "#F0FFF4", cursor: gpsLoading ? "wait" : "pointer", fontFamily: "'DM Sans',sans-serif", fontSize: 12, fontWeight: 600, color: "#1B4332" }}>
              {gpsLoading ? <Loader2 size={12} style={{ animation: "spin 1s linear infinite" }} /> : <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#1B4332" strokeWidth="2.5"><circle cx="12" cy="12" r="3"/><path d="M12 1v4M12 19v4M1 12h4M19 12h4"/></svg>}
              {gpsLoading ? "Detecting…" : "Use my GPS"}
            </button>
            {gpsError && <div style={{ fontSize: 11, color: "#E53E3E", marginBottom: 8 }}>⚠ {gpsError}</div>}
            {/* Manual location input */}
            <div style={{ position: "relative" }}>
              <div style={{ position: "relative" }}>
                <Search size={13} style={{ position: "absolute", left: 10, top: "50%", transform: "translateY(-50%)", color: "#A0AEC0" }} />
                <input
                  value={locQuery}
                  onChange={(e) => setLocQuery(e.target.value)}
                  onFocus={() => setLocFocused(true)}
                  onBlur={() => setTimeout(() => setLocFocused(false), 150)}
                  onKeyDown={(e) => { if (e.key === "Enter" && locQuery) handleSelectLoc(locQuery); }}
                  placeholder="Search Noida Sector-16, Dwarka…"
                  style={{ width: "100%", padding: "8px 10px 8px 30px", border: "1.5px solid #C6F6D5", borderRadius: 8, fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#1A1A1A", outline: "none", background: "#F0FFF4" }}
                />
              </div>
              {locFocused && (locQuery.length > 1 || suggestions.length > 0) && (
                <div style={{ position: "absolute", top: "calc(100% + 4px)", left: 0, right: 0, background: "#FFFFFF", borderRadius: 10, border: "1px solid #C6F6D5", boxShadow: "0 8px 24px rgba(0,0,0,0.1)", zIndex: 20, overflow: "hidden" }}>
                  {suggestions.length > 0 ? suggestions.map((area) => (
                    <button key={area} onMouseDown={() => handleSelectLoc(area)}
                      style={{ display: "flex", alignItems: "center", gap: 8, width: "100%", padding: "10px 12px", background: "none", border: "none", cursor: "pointer", fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#1A1A1A", textAlign: "left" }}
                      onMouseEnter={(e) => e.currentTarget.style.background = "#F0FFF4"}
                      onMouseLeave={(e) => e.currentTarget.style.background = "none"}
                    >
                      <MapPin size={11} style={{ color: "#52B788" }} /> {area}
                    </button>
                  )) : locQuery.length > 1 ? (
                    <button onMouseDown={() => handleSelectLoc(locQuery)}
                      style={{ display: "flex", alignItems: "center", gap: 8, width: "100%", padding: "10px 12px", background: "none", border: "none", cursor: "pointer", fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#1B4332", textAlign: "left" }}>
                      <MapPin size={11} /> Use &quot;{locQuery}&quot;
                    </button>
                  ) : null}
                </div>
              )}
            </div>
            {areaFilter && (
              <div style={{ marginTop: 8, fontFamily: "'DM Sans',sans-serif", fontSize: 11, color: "#2D6A4F" }}>
                ✓ Showing <strong>{areaFilter}</strong> hospitals
                <button onClick={() => { setAreaFilter(""); setLocation("Delhi NCR"); }} style={{ marginLeft: 8, fontSize: 11, color: "#E53E3E", background: "none", border: "none", cursor: "pointer", textDecoration: "underline" }}>Clear</button>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Content */}
      <div style={{ maxWidth: 1280, margin: "0 auto", padding: "40px 24px", display: "grid", gridTemplateColumns: "240px 1fr", gap: 32 }}>
        {/* Filter Panel */}
        <aside>
          <div className="card" style={{ padding: 24, position: "sticky", top: 80 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 24, fontFamily: "'DM Sans',sans-serif", fontSize: 15, fontWeight: 700, color: "#1B4332" }}>
              <SlidersHorizontal size={16} /> Filters
            </div>
            <div style={{ marginBottom: 24 }}>
              <label style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, fontWeight: 600, color: "#718096", textTransform: "uppercase", letterSpacing: "0.06em", display: "block", marginBottom: 10 }}>Service</label>
              <select value={service} onChange={(e) => setService(e.target.value)} className="input" style={{ height: 40, fontSize: 14 }}>
                {ALL_SERVICES.map((s) => <option key={s}>{s}</option>)}
              </select>
            </div>
            <div style={{ marginBottom: 24 }}>
              <label style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, fontWeight: 600, color: "#718096", textTransform: "uppercase", letterSpacing: "0.06em", display: "block", marginBottom: 10 }}>Hospital Type</label>
              <div style={{ display: "flex", gap: 6 }}>
                {(["All","Government","Private"] as const).map((t) => (
                  <button key={t} onClick={() => setType(t === "All" ? "All" : t as HospitalType)}
                    style={{ flex: 1, padding: "7px 0", borderRadius: 8, border: "1.5px solid", cursor: "pointer", fontFamily: "'DM Sans',sans-serif", fontSize: 12, fontWeight: 600, transition: "all 0.15s",
                      borderColor: typeFilter === t ? "#1B4332" : "#C6F6D5",
                      background: typeFilter === t ? "#1B4332" : "#FFFFFF",
                      color: typeFilter === t ? "#FFFFFF" : "#4A5568",
                    }}>{t === "Government" ? "Gov" : t}</button>
                ))}
              </div>
            </div>
            <div style={{ marginBottom: 24 }}>
              <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 10 }}>
                <label style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, fontWeight: 600, color: "#718096", textTransform: "uppercase", letterSpacing: "0.06em" }}>Distance</label>
                <span style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 13, fontWeight: 600, color: "#1B4332" }}>{distance} km</span>
              </div>
              <input type="range" min={1} max={50} value={distance} onChange={(e) => setDistance(+e.target.value)} style={{ width: "100%" }} />
            </div>
            <div>
              <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 10 }}>
                <label style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, fontWeight: 600, color: "#718096", textTransform: "uppercase", letterSpacing: "0.06em" }}>
                  Max Price {service !== "All Services" && service !== "Doctor Service" && service !== "ECG" && service !== "Lab Test" && service !== "Blood Test" && service !== "Ultrasound" ? `(${service})` : "(MRI)"}
                </label>
                <span className="price" style={{ fontSize: 13 }}>₹{maxPrice.toLocaleString("en-IN")}</span>
              </div>
              <input type="range" min={500} max={20000} step={500} value={maxPrice} onChange={(e) => setMaxPrice(+e.target.value)} style={{ width: "100%" }} />
            </div>
          </div>
        </aside>

        {/* Results */}
        <main>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
            <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 15, color: "#4A5568" }}>
              <span style={{ fontWeight: 700, color: "#1B4332", fontSize: 18 }}>{results.length}</span> hospitals found
              <span style={{ fontSize: 14, marginLeft: 6 }}>
                {areaFilter ? `in ${areaFilter}` : `/ Showing hospitals near ${location.split(",")[0]}`}
                {service !== "All Services" && <span style={{ color: "#2D6A4F", fontWeight: 600 }}> · {service}</span>}
              </span>
            </div>
            <span className={`badge ${typeFilter === "All" ? "badge-green" : typeFilter === "Government" ? "badge-gov" : "badge-private"}`}>
              {typeFilter} · {areaFilter || location.split(",")[0]}
            </span>
          </div>
          {results.length === 0 ? (
            <div className="card" style={{ padding: 48, textAlign: "center" }}>
              <div style={{ fontFamily: "'Playfair Display',serif", fontSize: 22, color: "#1B4332", marginBottom: 12 }}>No hospitals match your filters</div>
              <p style={{ fontFamily: "'DM Sans',sans-serif", color: "#718096" }}>Try increasing distance, price range, or clearing the location filter.</p>
              {areaFilter && (
                <button onClick={() => setAreaFilter("")} className="btn-primary" style={{ marginTop: 16 }}>Show all areas</button>
              )}
            </div>
          ) : results.map((h) => <HospitalCard key={h.id} h={h} service={service} />)}
        </main>
      </div>
    </div>
  );
}

export default function HospitalsPage() {
  return <Suspense fallback={<div />}><HospitalsContent /></Suspense>;
}
