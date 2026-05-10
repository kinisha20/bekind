"use client";
import { useState } from "react";
import { DOCTORS } from "@/lib/data";
import { Star, Search, ChevronRight } from "lucide-react";
import Link from "next/link";

const SPECIALIZATIONS = ["All", ...Array.from(new Set(DOCTORS.map((d) => d.specialization)))];

function DoctorCard({ d }: { d: typeof DOCTORS[0] }) {
  const initials = d.name.replace("Dr. ", "").split(" ").map((n) => n[0]).join("").slice(0, 2);
  return (
    <div className="card-hover" style={{ padding: 24 }}>
      <div style={{ display: "flex", gap: 16, marginBottom: 14 }}>
        <div style={{ width: 56, height: 56, borderRadius: "50%", background: "#1B4332", display: "flex", alignItems: "center", justifyContent: "center", fontFamily: "'Playfair Display',serif", fontSize: 20, fontWeight: 700, color: "#FFFFFF", flexShrink: 0 }}>
          {initials}
        </div>
        <div style={{ flex: 1 }}>
          <h3 style={{ fontFamily: "'Playfair Display',serif", fontSize: 18, fontWeight: 700, color: "#1B4332", marginBottom: 2 }}>{d.name}</h3>
          <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#52B788", fontWeight: 500, marginBottom: 2 }}>{d.specialization}</div>
          <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#718096" }}>{d.hospital}</div>
        </div>
      </div>
      <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 12 }}>
        {d.qualifications.map((q) => <span key={q} className="badge badge-green" style={{ fontSize: 11 }}>{q}</span>)}
        <span style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 11, color: "#718096", paddingLeft: 4 }}>{d.experience} yrs exp</span>
      </div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 6, fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#4A5568" }}>
          <Star size={13} style={{ color: "#F59E0B", fill: "#F59E0B" }} />
          {d.rating} ({d.reviews} reviews)
        </div>
        <div className="price" style={{ fontSize: 18 }}>₹{d.fee.toLocaleString("en-IN")}</div>
      </div>
      <div style={{ marginBottom: 16 }}>
        <span className={`badge ${d.availableToday ? "badge-green" : "badge-orange"}`} style={{ fontSize: 12 }}>
          {d.availableToday ? "Available Today" : "Next: " + d.nextAvailable}
        </span>
      </div>
      <div style={{ display: "flex", gap: 10 }}>
        <Link href={`/doctors/${d.id}`}
          style={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "center", gap: 6, padding: "10px 0", borderRadius: 8, border: "1.5px solid #1B4332", fontFamily: "'DM Sans',sans-serif", fontSize: 14, fontWeight: 600, color: "#1B4332", textDecoration: "none", transition: "all 0.15s" }}
          onMouseEnter={(e) => { e.currentTarget.style.background = "#F0FFF4"; }}
          onMouseLeave={(e) => { e.currentTarget.style.background = "transparent"; }}
        >
          View Profile <ChevronRight size={13} />
        </Link>
        <Link href={`/bookings?doctorId=${d.id}&hospitalId=${d.hospitalId}`} className="btn-primary" style={{ flex: 1, display: "flex", justifyContent: "center", gap: 6, fontSize: 14, padding: "10px 0" }}>
          Book
        </Link>
      </div>
    </div>
  );
}

export default function DoctorsPage() {
  const [search, setSearch] = useState("");
  const [spec,   setSpec]   = useState("All");

  const filtered = DOCTORS.filter((d) => {
    if (spec !== "All" && d.specialization !== spec) return false;
    if (search && !d.name.toLowerCase().includes(search.toLowerCase()) && !d.specialization.toLowerCase().includes(search.toLowerCase())) return false;
    return true;
  });

  return (
    <div style={{ minHeight: "100vh", background: "#F0FFF4" }}>
      <div style={{ background: "#FFFFFF", borderBottom: "1px solid #C6F6D5", padding: "48px 0" }}>
        <div style={{ maxWidth: 1280, margin: "0 auto", padding: "0 24px" }}>
          <h1 style={{ fontFamily: "'Playfair Display',serif", fontSize: "clamp(1.8rem,3vw,2.5rem)", fontWeight: 700, color: "#1B4332", marginBottom: 8 }}>Find Doctors</h1>
          <p style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 16, color: "#4A5568", marginBottom: 28 }}>
            Click any doctor to view their full profile, education, and career history.
          </p>
          <div style={{ display: "flex", gap: 16, flexWrap: "wrap" }}>
            <div style={{ position: "relative", flex: 1, minWidth: 280 }}>
              <Search size={15} style={{ position: "absolute", left: 14, top: "50%", transform: "translateY(-50%)", color: "#A0AEC0" }} />
              <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search doctor name or specialization..." className="input" style={{ paddingLeft: 40, height: 44 }} />
            </div>
            <select value={spec} onChange={(e) => setSpec(e.target.value)} className="input" style={{ width: 220, height: 44, cursor: "pointer" }}>
              {SPECIALIZATIONS.map((s) => <option key={s}>{s}</option>)}
            </select>
          </div>
        </div>
      </div>
      <div style={{ maxWidth: 1280, margin: "0 auto", padding: "40px 24px" }}>
        <p style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#718096", marginBottom: 24 }}>
          <span style={{ fontWeight: 700, color: "#1B4332" }}>{filtered.length}</span> doctor{filtered.length !== 1 ? "s" : ""} found
        </p>
        {filtered.length === 0 ? (
          <div className="card" style={{ padding: 48, textAlign: "center" }}>
            <div style={{ fontFamily: "'Playfair Display',serif", fontSize: 22, color: "#1B4332", marginBottom: 8 }}>No doctors found</div>
            <p style={{ fontFamily: "'DM Sans',sans-serif", color: "#718096" }}>Try a different name or specialization.</p>
          </div>
        ) : (
          <div style={{ display: "grid", gridTemplateColumns: "repeat(2,1fr)", gap: 20 }}>
            {filtered.map((d) => <DoctorCard key={d.id} d={d} />)}
          </div>
        )}
      </div>
    </div>
  );
}
