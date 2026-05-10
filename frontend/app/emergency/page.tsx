"use client";
import { useState } from "react";
import { MapPin, Phone, Navigation, Clock, AlertTriangle } from "lucide-react";
import { HOSPITALS, getHospitalStatus } from "@/lib/data";

const EMERGENCY_NUMBERS = [
  { name: "Ambulance",    num: "108" },
  { name: "Police",       num: "100" },
  { name: "Fire Brigade", num: "101" },
];

export default function EmergencyPage() {
  const [radius,  setRadius]  = useState(10);
  const [located, setLocated] = useState(false);

  const emergencyHospitals = HOSPITALS
    .filter((h) => h.emergency && h.distanceKm <= radius)
    .sort((a, b) => a.distanceKm - b.distanceKm);

  return (
    <div style={{ minHeight: "100vh", background: "#FFF5F5" }}>
      <div style={{ background: "#DC2626", padding: "12px 0", textAlign: "center", color: "#FFFFFF", fontFamily: "'DM Sans',sans-serif", fontSize: 14, fontWeight: 500 }}>
        Emergency Finder — No login required. Available 24/7.
      </div>

      <div style={{ maxWidth: 760, margin: "0 auto", padding: "48px 24px" }}>
        {/* Header */}
        <div style={{ textAlign: "center", marginBottom: 40 }}>
          <div style={{ width: 64, height: 64, borderRadius: 16, background: "#FEE2E2", display: "flex", alignItems: "center", justifyContent: "center", margin: "0 auto 20px" }}>
            <AlertTriangle size={32} style={{ color: "#DC2626" }} />
          </div>
          <h1 style={{ fontFamily: "'Playfair Display',serif", fontSize: "clamp(1.8rem,4vw,2.5rem)", fontWeight: 700, color: "#1A1A1A", marginBottom: 12 }}>
            Emergency Hospital Finder
          </h1>
          <p style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 16, color: "#4A5568", maxWidth: 440, margin: "0 auto" }}>
            Find the nearest emergency-capable hospitals instantly, ranked by distance.
          </p>
        </div>

        {/* Radius + locate */}
        <div className="card" style={{ padding: 28, marginBottom: 32 }}>
          <div style={{ display: "flex", gap: 12, alignItems: "center", flexWrap: "wrap", marginBottom: 20 }}>
            <span style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#4A5568" }}>Search radius:</span>
            {[3, 5, 10, 20, 50].map((r) => (
              <button key={r} onClick={() => setRadius(r)}
                style={{ padding: "7px 16px", borderRadius: 8, border: "1.5px solid", cursor: "pointer", fontFamily: "'DM Sans',sans-serif", fontSize: 13, fontWeight: 600, transition: "all 0.15s",
                  borderColor: radius === r ? "#1B4332" : "#C6F6D5",
                  background: radius === r ? "#1B4332" : "#FFFFFF",
                  color: radius === r ? "#FFFFFF" : "#4A5568",
                }}
              >{r} km</button>
            ))}
          </div>
          <button onClick={() => setLocated(true)}
            style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 10, width: "100%", padding: "16px 32px", borderRadius: 12, border: "none", cursor: "pointer", fontFamily: "'DM Sans',sans-serif", fontSize: 16, fontWeight: 700, color: "#FFFFFF", background: "#DC2626", boxShadow: "0 4px 20px rgba(220,38,38,0.3)", transition: "all 0.2s" }}
            onMouseEnter={(e) => e.currentTarget.style.background = "#B91C1C"}
            onMouseLeave={(e) => e.currentTarget.style.background = "#DC2626"}
          >
            <MapPin size={18} /> Find Emergency Hospitals Near Me
          </button>
          <p style={{ textAlign: "center", fontFamily: "'DM Sans',sans-serif", fontSize: 12, color: "#A0AEC0", marginTop: 10 }}>
            Your location is only used to find nearby hospitals and is never stored.
          </p>
        </div>

        {/* Results */}
        {(located || true) && (
          <>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
              <h2 style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 16, fontWeight: 700, color: "#1A1A1A" }}>
                {emergencyHospitals.length} emergency hospitals within {radius} km
              </h2>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 16, marginBottom: 40 }}>
              {emergencyHospitals.map((h, i) => {
                const status = getHospitalStatus(h);
                return (
                  <div key={h.id} className="card" style={{ padding: 20, borderLeft: "4px solid #DC2626" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 10 }}>
                      <div>
                        <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
                          <span style={{ background: "#FEF2F2", color: "#DC2626", borderRadius: 20, padding: "2px 10px", fontSize: 11, fontWeight: 700 }}>#{i+1} Nearest</span>
                          <span className={`badge ${h.type === "Government" ? "badge-gov" : "badge-private"}`}>{h.type}</span>
                        </div>
                        <h3 style={{ fontFamily: "'Playfair Display',serif", fontSize: 18, fontWeight: 700, color: "#1B4332", marginBottom: 4 }}>{h.name}</h3>
                        <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#718096", display: "flex", alignItems: "center", gap: 5 }}>
                          <MapPin size={11} /> {h.area}
                        </div>
                      </div>
                      <div style={{ textAlign: "right", flexShrink: 0 }}>
                        <div style={{ fontFamily: "'Playfair Display',serif", fontSize: 24, fontWeight: 700, color: "#DC2626" }}>{h.distanceKm} km</div>
                        <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, color: "#718096", display: "flex", alignItems: "center", gap: 4, justifyContent: "flex-end" }}>
                          <Clock size={10} /> {status.label}
                        </div>
                      </div>
                    </div>
                    <div style={{ display: "flex", gap: 10 }}>
                      <a href={`tel:${h.phone}`} style={{ display: "flex", alignItems: "center", gap: 6, padding: "9px 20px", borderRadius: 8, background: "#DC2626", color: "#FFFFFF", fontFamily: "'DM Sans',sans-serif", fontSize: 14, fontWeight: 600, textDecoration: "none" }}>
                        <Phone size={13} /> Call Emergency
                      </a>
                      <a href={`https://maps.google.com/?q=${encodeURIComponent(h.address)}`} target="_blank" rel="noopener noreferrer"
                        style={{ display: "flex", alignItems: "center", gap: 6, padding: "9px 20px", borderRadius: 8, background: "#1D4ED8", color: "#FFFFFF", fontFamily: "'DM Sans',sans-serif", fontSize: 14, fontWeight: 600, textDecoration: "none" }}>
                        <Navigation size={13} /> Get Directions
                      </a>
                    </div>
                  </div>
                );
              })}
            </div>
          </>
        )}

        {/* National numbers */}
        <div style={{ background: "#DC2626", borderRadius: 16, padding: 28, color: "#FFFFFF" }}>
          <h3 style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 16, fontWeight: 700, marginBottom: 16 }}>National Emergency Numbers</h3>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(3,1fr)", gap: 12 }}>
            {EMERGENCY_NUMBERS.map((e) => (
              <a key={e.name} href={`tel:${e.num}`}
                style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "12px 16px", borderRadius: 10, background: "rgba(255,255,255,0.12)", textDecoration: "none", transition: "background 0.2s" }}
                onMouseEnter={(ev) => ev.currentTarget.style.background = "rgba(255,255,255,0.2)"}
                onMouseLeave={(ev) => ev.currentTarget.style.background = "rgba(255,255,255,0.12)"}
              >
                <span style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 14, fontWeight: 500, color: "#FFFFFF" }}>{e.name}</span>
                <span style={{ fontFamily: "'Playfair Display',serif", fontSize: 22, fontWeight: 700, color: "#FFFFFF" }}>{e.num}</span>
              </a>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
