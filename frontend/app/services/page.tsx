"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { SERVICES, LAB_TESTS } from "@/lib/data";
import { Star, FlaskConical, CheckSquare, Square, ShoppingCart, X } from "lucide-react";
import Link from "next/link";

// Service details: what tests / procedures are included
const SERVICE_DETAILS: Record<string, { includes: string[]; preparation: string; reportTime: string }> = {
  "MRI Scan": {
    includes: ["Brain MRI","Spine MRI","Knee / Shoulder MRI","Whole-body MRI","Contrast MRI","Musculoskeletal MRI","Neuro-imaging MRI"],
    preparation: "Remove metallic objects. Inform technician of implants. Contrast MRI requires 4–6 hr fasting.",
    reportTime: "30–60 min scan · report in 2–6 hrs",
  },
  "CT Scan": {
    includes: ["CT Head / Brain","CT Chest / HRCT","CT Abdomen & Pelvis","CT Angiography","CT Spine","Contrast CT"],
    preparation: "Contrast CT requires 4–6 hr fasting. Remove jewellery. Allergy to contrast dye must be disclosed.",
    reportTime: "10–25 min scan · report in 1–4 hrs",
  },
  "X-Ray": {
    includes: ["Chest X-Ray","Limb X-Ray (Hand, Foot, Knee)","Spine X-Ray","Dental X-Ray","Trauma X-Ray","Skull X-Ray"],
    preparation: "No special preparation needed. Remove metallic objects from the area to be scanned.",
    reportTime: "5–15 min · report same day",
  },
  "Ultrasound": {
    includes: ["Abdominal Ultrasound","Pelvic Ultrasound","Pregnancy / Obstetric Scan","KUB (Kidney Ureter Bladder)","Thyroid Ultrasound","Doppler Study","Breast Ultrasound"],
    preparation: "Full bladder required for pelvic/pregnancy scans. 4–6 hr fasting for abdominal ultrasound.",
    reportTime: "15–30 min · report same day",
  },
  "Doctor Service": {
    includes: ["General OPD Consultation","Specialist Consultation (Cardiology, Neurology, Ortho, etc.)","Follow-up Visit","Second Opinion","Emergency Consultation"],
    preparation: "Carry previous prescriptions, reports, and ID proof.",
    reportTime: "10–20 min consultation · prescription on same day",
  },
  "ECG": {
    includes: ["Resting 12-Lead ECG","Stress ECG / Treadmill Test (TMT)","Holter Monitor (24-hr)","Cardiologist-reviewed report","Emergency ECG"],
    preparation: "Wear comfortable, loose clothing. Avoid caffeine 2 hrs before stress ECG.",
    reportTime: "10 min test · report in 1–2 hrs",
  },
  "Lab Test": {
    includes: ["Complete Blood Count (CBC)","Thyroid Profile (T3/T4/TSH)","Lipid Profile","Liver Function Test (LFT)","Kidney Function Test (KFT)","HbA1c","Blood Sugar (Fasting / PP)","Vitamin D / B12","Hormone tests","Urine Analysis","Culture & Sensitivity"],
    preparation: "Most tests require 8–12 hr fasting. Avoid exercise before blood draw. Hydrate well.",
    reportTime: "Sample collected · reports in 4–24 hrs",
  },
  "Blood Test": {
    includes: ["CBC — Complete Blood Count","Blood Glucose Fasting & PP","HbA1c (3-month average)","Lipid / Cholesterol Panel","Liver Enzymes (SGOT/SGPT)","Kidney Panel (Creatinine, BUN)","Uric Acid","CRP (C-Reactive Protein)","ESR","Iron Studies / Ferritin","Vitamin B12 & D3","Dengue / Malaria / Typhoid Rapid Test","PSA (Prostate Specific Antigen)","Thyroid Panel"],
    preparation: "8–12 hr fasting required. Drink water. Avoid alcohol 24 hrs before. Wear sleeve you can roll up.",
    reportTime: "5–10 min sample · report in 4–12 hrs",
  },
};

function ServiceCard({ s }: { s: typeof SERVICES[0] }) {
  const [showDetails, setShowDetails] = useState(false);
  const details = SERVICE_DETAILS[s.name];
  return (
    <div className="card-hover" style={{ padding: 24, minWidth: 280 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 6 }}>
        <h3 style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 18, fontWeight: 700, color: "#1A1A1A" }}>{s.name}</h3>
        <span style={{ display: "flex", alignItems: "center", gap: 4, fontSize: 13, fontWeight: 600, color: "#F59E0B", flexShrink: 0 }}>
          <Star size={12} style={{ fill: "#F59E0B" }} /> {s.rating}
        </span>
      </div>
      <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#718096", marginBottom: 10 }}>{s.duration}</div>
      <p style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#4A5568", lineHeight: 1.5, marginBottom: 14 }}>{s.description}</p>

      {/* What's included */}
      {details && (
        <div style={{ marginBottom: 14 }}>
          <button onClick={() => setShowDetails(!showDetails)}
            style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, fontWeight: 600, color: "#1B4332", background: "none", border: "none", cursor: "pointer", padding: 0, textDecoration: "underline dotted" }}>
            {showDetails ? "▲ Hide details" : "▼ What's included"}
          </button>
          {showDetails && (
            <div style={{ marginTop: 10, background: "#F0FFF4", borderRadius: 8, padding: "10px 14px" }}>
              <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 11, fontWeight: 700, color: "#718096", textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 6 }}>Tests / Procedures included:</div>
              <ul style={{ margin: 0, paddingLeft: 16 }}>
                {details.includes.map((item) => (
                  <li key={item} style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, color: "#1B4332", marginBottom: 3 }}>{item}</li>
                ))}
              </ul>
              <div style={{ marginTop: 8, fontFamily: "'DM Sans',sans-serif", fontSize: 11, color: "#718096" }}>
                <strong>Preparation:</strong> {details.preparation}
              </div>
              <div style={{ marginTop: 4, fontFamily: "'DM Sans',sans-serif", fontSize: 11, color: "#718096" }}>
                <strong>Report:</strong> {details.reportTime}
              </div>
            </div>
          )}
        </div>
      )}

      <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 20 }}>
        {s.tags.map((t) => <span key={t} className="badge badge-green" style={{ fontSize: 11 }}>{t}</span>)}
      </div>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
        <div>
          <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, color: "#718096" }}>Starting from</div>
          <div className="price" style={{ fontSize: 22 }}>₹{s.startingPrice.toLocaleString("en-IN")}</div>
        </div>
        <Link href={`/hospitals?service=${encodeURIComponent(s.name)}`} className="btn-primary" style={{ padding: "8px 20px", fontSize: 14 }}>Book →</Link>
      </div>
    </div>
  );
}

export default function ServicesPage() {
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const router = useRouter();

  const toggleAll = () => {
    if (selected.size === LAB_TESTS.length) setSelected(new Set());
    else setSelected(new Set(LAB_TESTS.map((t) => t.id)));
  };
  const toggle = (id: string) => {
    const s = new Set(selected);
    s.has(id) ? s.delete(id) : s.add(id);
    setSelected(s);
  };

  const selectedTests = LAB_TESTS.filter((t) => selected.has(t.id));
  const total = selectedTests.reduce((sum, t) => sum + t.price, 0);

  // On "Book tests" → go to hospital selection with tests pre-filled
  const handleBookTests = () => {
    const testNames = selectedTests.map((t) => t.name).join(",");
    const testIds = [...selected].join(",");
    router.push(`/bookings/lab?tests=${encodeURIComponent(testIds)}&names=${encodeURIComponent(testNames)}&total=${total}`);
  };

  return (
    <div style={{ minHeight: "100vh", background: "#F0FFF4" }}>
      {/* Hero */}
      <section style={{ background: "#FFFFFF", padding: "64px 0", borderBottom: "1px solid #C6F6D5" }}>
        <div style={{ maxWidth: 1280, margin: "0 auto", padding: "0 24px", display: "grid", gridTemplateColumns: "1fr 340px", gap: 64, alignItems: "center" }}>
          <div>
            <h1 style={{ fontFamily: "'Playfair Display',serif", fontSize: "clamp(1.8rem,3.5vw,2.8rem)", fontWeight: 700, color: "#1B4332", lineHeight: 1.2, marginBottom: 20 }}>
              MRI, CT, X-Ray, Ultrasound, Doctors, ECG and every lab test in one place.
            </h1>
            <p style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 16, color: "#4A5568", lineHeight: 1.65, marginBottom: 32 }}>
              Tap any service to see what&apos;s included. Select lab tests below and go straight to hospital selection.
            </p>
            <Link href="/hospitals" className="btn-primary">Compare hospitals →</Link>
          </div>
          <div className="card" style={{ padding: 24 }}>
            <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, fontWeight: 600, letterSpacing: "0.06em", textTransform: "uppercase", color: "#718096", marginBottom: 16 }}>
              Covered service categories: <span style={{ color: "#1B4332", fontSize: 18, fontFamily: "'Playfair Display',serif", fontWeight: 700 }}>8+</span>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
              {SERVICES.map((s) => (
                <span key={s.id} className="badge badge-green" style={{ fontSize: 12, padding: "6px 10px" }}>{s.name}</span>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Service cards */}
      <section style={{ background: "#F0FFF4", padding: "72px 0" }}>
        <div style={{ maxWidth: 1280, margin: "0 auto", padding: "0 24px" }}>
          <h2 style={{ fontFamily: "'Playfair Display',serif", fontSize: 32, fontWeight: 700, color: "#1B4332", textAlign: "center", marginBottom: 12 }}>Service Catalogue</h2>
          <p style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 15, color: "#4A5568", textAlign: "center", marginBottom: 8 }}>Transparent pricing · Click &ldquo;What&apos;s included&rdquo; on any card to see all tests</p>
          <p style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#718096", textAlign: "center", marginBottom: 48 }}>Clicking Book takes you directly to hospital selection with ratings and prices</p>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(4,1fr)", gap: 20 }}>
            {SERVICES.map((s) => <ServiceCard key={s.id} s={s} />)}
          </div>
        </div>
      </section>

      {/* Lab test table */}
      <section style={{ background: "#FFFFFF", padding: "72px 0" }}>
        <div style={{ maxWidth: 1280, margin: "0 auto", padding: "0 24px" }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 32, flexWrap: "wrap", gap: 16 }}>
            <div>
              <h2 style={{ fontFamily: "'Playfair Display',serif", fontSize: 32, fontWeight: 700, color: "#1B4332", display: "flex", alignItems: "center", gap: 12 }}>
                <FlaskConical size={28} style={{ color: "#52B788" }} />
                Lab test list with prices
              </h2>
              <p style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 15, color: "#4A5568", marginTop: 8 }}>
                Select tests → choose your hospital → book directly. No doctor appointment needed for lab tests.
              </p>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
              <button onClick={toggleAll} className="btn-ghost" style={{ fontSize: 14 }}>
                {selected.size === LAB_TESTS.length ? "Clear" : "Select all"}
              </button>
              {selected.size > 0 && (
                <button onClick={handleBookTests} className="btn-primary" style={{ fontSize: 14, display: "flex", alignItems: "center", gap: 8 }}>
                  <ShoppingCart size={14} />
                  Book {selected.size} test{selected.size !== 1 ? "s" : ""} — <span className="price" style={{ color: "#FFFFFF" }}>₹{total.toLocaleString("en-IN")}</span>
                </button>
              )}
            </div>
          </div>

          {/* Selected tests summary bar */}
          {selected.size > 0 && (
            <div style={{ background: "#D8F3DC", borderRadius: 10, padding: "12px 16px", marginBottom: 20, display: "flex", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
              <span style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 13, fontWeight: 700, color: "#1B4332" }}>Selected:</span>
              {selectedTests.map((t) => (
                <span key={t.id} style={{ display: "inline-flex", alignItems: "center", gap: 4, background: "#FFFFFF", borderRadius: 20, padding: "3px 10px", fontFamily: "'DM Sans',sans-serif", fontSize: 12, color: "#1B4332", border: "1px solid #C6F6D5" }}>
                  {t.name}
                  <button onClick={() => toggle(t.id)} style={{ background: "none", border: "none", cursor: "pointer", color: "#718096", display: "flex", padding: 0 }}><X size={10} /></button>
                </span>
              ))}
            </div>
          )}

          <div style={{ border: "1px solid #C6F6D5", borderRadius: 12, overflow: "hidden" }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th style={{ width: 48 }}></th>
                  <th>Test Name</th>
                  <th>Category</th>
                  <th>Price</th>
                  <th>Rating</th>
                  <th>Report Time</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {LAB_TESTS.map((t) => {
                  const isSelected = selected.has(t.id);
                  return (
                    <tr key={t.id} className={isSelected ? "selected" : ""} style={{ cursor: "pointer" }} onClick={() => toggle(t.id)}>
                      <td onClick={(e) => e.stopPropagation()}>
                        <button onClick={() => toggle(t.id)} style={{ background: "none", border: "none", cursor: "pointer", color: isSelected ? "#1B4332" : "#C6F6D5", display: "flex" }}>
                          {isSelected ? <CheckSquare size={18} /> : <Square size={18} />}
                        </button>
                      </td>
                      <td style={{ fontWeight: 600, fontFamily: "'DM Sans',sans-serif" }}>{t.name}</td>
                      <td><span className="badge badge-green" style={{ fontSize: 11 }}>{t.category}</span></td>
                      <td className="price" style={{ fontSize: 15 }}>₹{t.price}</td>
                      <td style={{ display: "flex", alignItems: "center", gap: 4, color: "#F59E0B", fontFamily: "'DM Sans',sans-serif", fontSize: 13 }}>
                        <Star size={11} style={{ fill: "#F59E0B" }} /> {t.rating}
                      </td>
                      <td style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#718096" }}>{t.reportTime}</td>
                      <td onClick={(e) => e.stopPropagation()}>
                        <button onClick={() => { toggle(t.id); }} className={isSelected ? "btn-ghost" : "btn-primary"} style={{ padding: "6px 14px", fontSize: 12 }}>
                          {isSelected ? "Remove" : "Add"}
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      </section>
    </div>
  );
}
