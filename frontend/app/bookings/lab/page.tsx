"use client";
import { useState, Suspense } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { HOSPITALS } from "@/lib/data";
import { MapPin, Star, Clock, Phone, CheckCircle, FileText } from "lucide-react";
import { useSimpleAuth } from "@/store/simpleAuth";

const SLOTS = ["09:00 AM","09:30 AM","10:00 AM","10:30 AM","11:00 AM","11:30 AM","02:00 PM","02:30 PM","03:00 PM","04:00 PM","04:30 PM"];

function LabBookingContent() {
  const sp = useSearchParams();
  const router = useRouter();
  const { userName, userEmail } = useSimpleAuth();

  const testNames = sp?.get("names") || "";
  const testTotal = Number(sp?.get("total") || 0);
  const testList = testNames.split(",").filter(Boolean);

  const [step, setStep] = useState<1|2|3|"done">(1);
  const [hospitalId, setHospitalId] = useState("");
  const [slot, setSlot] = useState("");
  const [name, setName] = useState(userName || "");
  const [age, setAge] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState(userEmail || "");
  const [gender, setGender] = useState("");
  const [payMethod, setPayMethod] = useState<"UPI"|"Card"|"NetBanking">("UPI");
  const [upiId, setUpiId] = useState("");
  const [discountApplied, setDiscountApplied] = useState(false);
  const [couponInput, setCouponInput] = useState("");
  const [couponMsg, setCouponMsg] = useState("");

  const hospital = HOSPITALS.find(h => h.id === hospitalId);
  const conv = 50;
  const gst = Math.round((testTotal + conv) * 0.05);
  const baseTotal = testTotal + conv + gst;
  const finalTotal = discountApplied ? Math.round(baseTotal * 0.85) : baseTotal;
  const bookingRef = `BK-LAB-${Math.floor(100000 + Math.random() * 900000)}`;

  const applyCoupon = () => {
    const code = couponInput.trim().toUpperCase();
    const used = localStorage.getItem("bekind-discount-used");
    if (code === "FIRSTCARE" && !used) {
      setDiscountApplied(true);
      setCouponMsg("✓ 15% first-time discount applied! Valid for 3 months.");
      localStorage.setItem("bekind-discount-used", JSON.stringify({ date: new Date().toISOString(), expires: new Date(Date.now() + 90*24*60*60*1000).toISOString() }));
    } else if (used) {
      setCouponMsg("Code already used. One-time offer only.");
    } else {
      setCouponMsg("Invalid code. Try FIRSTCARE for first-time discount.");
    }
  };

  const downloadPDF = async () => {
    const { jsPDF } = await import("jspdf");
    const doc = new jsPDF({ orientation: "portrait", unit: "mm", format: "a4" });
    const W = 210;

    // Header
    doc.setFillColor(27, 67, 50);
    doc.rect(0, 0, W, 40, "F");
    doc.setTextColor(255, 255, 255);
    doc.setFontSize(20); doc.setFont("helvetica", "bold");
    doc.text("BeKind Hospital Services", W / 2, 16, { align: "center" });
    doc.setFontSize(10); doc.setFont("helvetica", "normal");
    doc.text("Providing Care, Support, and Better Healthcare Assistance.", W / 2, 24, { align: "center" });
    doc.setFontSize(9);
    doc.text(`Ref: ${bookingRef}`, W - 15, 32, { align: "right" });

    // Title
    doc.setTextColor(27, 67, 50);
    doc.setFontSize(14); doc.setFont("helvetica", "bold");
    doc.text("PATIENT APPOINTMENT & DOCTOR ADVICE FORM", W / 2, 52, { align: "center" });
    doc.setDrawColor(82, 183, 136); doc.setLineWidth(0.6);
    doc.line(15, 56, W - 15, 56);

    let y = 64;
    const row = (label: string, val: string) => {
      doc.setFillColor(240, 255, 244);
      doc.rect(15, y - 4, W - 30, 9, "F");
      doc.setTextColor(113, 128, 150); doc.setFontSize(8); doc.setFont("helvetica", "normal");
      doc.text(label, 18, y);
      doc.setTextColor(26, 26, 26); doc.setFont("helvetica", "bold");
      doc.text(val || "______________________________", 85, y);
      y += 10;
    };
    const section = (title: string) => {
      y += 4;
      doc.setFillColor(27, 67, 50);
      doc.rect(15, y - 4, W - 30, 10, "F");
      doc.setTextColor(255, 255, 255); doc.setFontSize(10); doc.setFont("helvetica", "bold");
      doc.text(title, 18, y + 2);
      y += 10;
    };

    section("Patient Appointment Details");
    row("Appointment ID", bookingRef);
    row("Date of Appointment", new Date().toLocaleDateString("en-IN", { day: "2-digit", month: "long", year: "numeric" }));
    row("Time of Appointment", slot);
    row("Department", "Pathology / Lab");
    row("Doctor Assigned", "Lab Technician");
    row("Consultation Type", "Lab Test (No Doctor Required)");
    row("Hospital Name", hospital?.name || "______________________________");
    row("Hospital Address", hospital?.address || "______________________________");

    section("Patient Information");
    row("Patient Full Name", name);
    row("Age", age);
    row("Gender", gender);
    row("Blood Group", "______________________________");
    row("Contact Number", phone);
    row("Alternate Contact Number", "______________________________");
    row("Email Address", email);
    row("Residential Address", "______________________________");
    row("Emergency Contact Person", "______________________________");
    row("Emergency Contact Number", "______________________________");
    row("Aadhaar / ID Number", "______________________________");

    section("Tests Booked");
    testList.forEach(t => { row("Test", t); });

    // New page for billing
    doc.addPage();
    y = 20;
    doc.setFillColor(27, 67, 50);
    doc.rect(0, 0, W, 18, "F");
    doc.setTextColor(255, 255, 255); doc.setFontSize(12); doc.setFont("helvetica", "bold");
    doc.text("BeKind Hospital Services — PAYMENT RECEIPT", W / 2, 12, { align: "center" });
    y = 28;

    section("Payment Information");
    row("Payment Receipt Number", bookingRef);
    row("Date of Payment", new Date().toLocaleDateString("en-IN"));
    row("Payment Status", "PAID");
    row("Payment Mode", payMethod);

    section("Patient Details");
    row("Patient Name", name);
    row("Contact Number", phone);
    row("Department", "Pathology / Lab");

    section("Billing Details");
    testList.forEach(t => { row(t, "______________________________"); });
    row("Convenience Fee", `Rs. ${conv}`);
    row("GST @5%", `Rs. ${gst}`);
    if (discountApplied) row("FIRSTCARE Discount (15%)", `- Rs. ${Math.round(baseTotal * 0.15)}`);

    section("Total Payment Summary");
    row("Subtotal", `Rs. ${testTotal}`);
    row("Discount", discountApplied ? `Rs. ${Math.round(baseTotal * 0.15)}` : "Nil");
    row("GST / Taxes", `Rs. ${gst}`);
    row("Final Amount Paid", `Rs. ${finalTotal.toLocaleString("en-IN")}`);
    row("Pending Amount", "Nil");

    // Footer
    doc.setFillColor(27, 67, 50);
    doc.rect(0, 277, W, 20, "F");
    doc.setTextColor(183, 228, 199); doc.setFontSize(8); doc.setFont("helvetica", "normal");
    doc.text("BeKind Hospital Services | support@bekind.health | +91 1800-BEKIND", W / 2, 285, { align: "center" });
    doc.text("Please carry this document during every hospital visit. © BeKind 2026", W / 2, 291, { align: "center" });

    doc.save(`BeKind_Lab_${bookingRef}.pdf`);
  };

  if (step === "done") return (
    <div style={{ minHeight: "100vh", background: "#F0FFF4", display: "flex", alignItems: "center", justifyContent: "center", padding: 24 }}>
      <div className="card" style={{ maxWidth: 520, width: "100%", padding: "48px 40px", textAlign: "center" }}>
        <div style={{ width: 72, height: 72, borderRadius: "50%", background: "#D8F3DC", border: "3px solid #1B4332", display: "flex", alignItems: "center", justifyContent: "center", margin: "0 auto 24px" }}>
          <CheckCircle size={36} style={{ color: "#1B4332" }} />
        </div>
        <h1 style={{ fontFamily: "'Playfair Display',serif", fontSize: 28, fontWeight: 700, color: "#1B4332", marginBottom: 8 }}>Booking Confirmed!</h1>
        <p style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#4A5568", marginBottom: 24 }}>
          Your lab tests are booked at <strong>{hospital?.name}</strong> for <strong>{slot}</strong>.
        </p>
        <div style={{ background: "#F0FFF4", borderRadius: 10, padding: 16, marginBottom: 24, textAlign: "left" }}>
          <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, color: "#718096", marginBottom: 8 }}>BOOKING ID: <strong style={{ color: "#1B4332", fontFamily: "monospace" }}>{bookingRef}</strong></div>
          <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, color: "#718096" }}>TOTAL PAID: <strong style={{ color: "#1B4332" }}>₹{finalTotal.toLocaleString("en-IN")}{discountApplied ? " (15% off applied)" : ""}</strong></div>
        </div>
        <button onClick={downloadPDF} className="btn-primary" style={{ width: "100%", display: "flex", alignItems: "center", justifyContent: "center", gap: 8, marginBottom: 12 }}>
          <FileText size={14} /> Download Appointment + Receipt
        </button>
        <button onClick={() => router.push("/")} className="btn-ghost" style={{ width: "100%" }}>Return to Home</button>
      </div>
    </div>
  );

  return (
    <div style={{ minHeight: "100vh", background: "#F0FFF4", padding: "48px 0" }}>
      <div style={{ maxWidth: 900, margin: "0 auto", padding: "0 24px" }}>
        <h1 style={{ fontFamily: "'Playfair Display',serif", fontSize: 30, fontWeight: 700, color: "#1B4332", textAlign: "center", marginBottom: 4 }}>Book Your Lab Tests</h1>
        <p style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#718096", textAlign: "center", marginBottom: 32 }}>
          {testList.length} test{testList.length !== 1 ? "s" : ""} selected · Total ₹{testTotal}
        </p>

        {/* Selected tests chips */}
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8, justifyContent: "center", marginBottom: 32 }}>
          {testList.map(t => (
            <span key={t} style={{ background: "#D8F3DC", borderRadius: 20, padding: "4px 12px", fontFamily: "'DM Sans',sans-serif", fontSize: 12, fontWeight: 600, color: "#1B4332" }}>{t}</span>
          ))}
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 300px", gap: 24 }}>
          <div>
            {/* STEP 1: Choose hospital */}
            {step === 1 && (
              <div className="card" style={{ padding: 28 }}>
                <h2 style={{ fontFamily: "'Playfair Display',serif", fontSize: 20, fontWeight: 700, color: "#1B4332", marginBottom: 20 }}>Choose Hospital</h2>
                {HOSPITALS.filter(h => h.services.includes("Lab Test") || h.services.includes("Blood Test")).map(h => (
                  <div key={h.id} onClick={() => setHospitalId(h.id)}
                    style={{ border: `2px solid ${hospitalId === h.id ? "#1B4332" : "#C6F6D5"}`, borderRadius: 10, padding: 16, marginBottom: 12, cursor: "pointer", background: hospitalId === h.id ? "#F0FFF4" : "#FFFFFF", transition: "all 0.15s" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 6 }}>
                      <div>
                        <div style={{ fontFamily: "'DM Sans',sans-serif", fontWeight: 700, fontSize: 15, color: "#1B4332", marginBottom: 2 }}>{h.name}</div>
                        <div style={{ display: "flex", alignItems: "center", gap: 12, fontFamily: "'DM Sans',sans-serif", fontSize: 12, color: "#718096" }}>
                          <span style={{ display: "flex", alignItems: "center", gap: 4 }}><MapPin size={11} /> {h.area}</span>
                          <span style={{ display: "flex", alignItems: "center", gap: 4 }}><Star size={11} style={{ fill: "#F59E0B", color: "#F59E0B" }} /> {h.rating}</span>
                          <span style={{ display: "flex", alignItems: "center", gap: 4 }}><Clock size={11} /> {h.is24h ? "24/7" : `${h.openTime}–${h.closeTime}`}</span>
                          <span style={{ display: "flex", alignItems: "center", gap: 4 }}><Phone size={11} /> {h.phone}</span>
                        </div>
                      </div>
                      <div style={{ textAlign: "right", flexShrink: 0 }}>
                        <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 10, color: "#718096" }}>Lab Price</div>
                        <div className="price" style={{ fontSize: 16 }}>₹{testTotal.toLocaleString("en-IN")}</div>
                        <span className={`badge ${h.type === "Government" ? "badge-gov" : "badge-private"}`} style={{ fontSize: 10 }}>{h.type}</span>
                      </div>
                    </div>
                    {hospitalId === h.id && (
                      <div style={{ marginTop: 12 }}>
                        <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, fontWeight: 600, color: "#4A5568", marginBottom: 8 }}>Select Time Slot:</div>
                        <div style={{ display: "grid", gridTemplateColumns: "repeat(4,1fr)", gap: 6 }}>
                          {SLOTS.map(s => (
                            <button key={s} onClick={e => { e.stopPropagation(); setSlot(s); }}
                              style={{ padding: "6px 2px", borderRadius: 6, border: "1.5px solid", cursor: "pointer", fontFamily: "'DM Sans',sans-serif", fontSize: 11, fontWeight: 500,
                                borderColor: slot === s ? "#1B4332" : "#C6F6D5", background: slot === s ? "#1B4332" : "#FFFFFF", color: slot === s ? "#FFFFFF" : "#4A5568" }}>
                              {s}
                            </button>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                ))}
                <button onClick={() => { if (hospitalId && slot) setStep(2); }} className="btn-primary" style={{ width: "100%", marginTop: 8 }} disabled={!hospitalId || !slot}>
                  Continue to Patient Details →
                </button>
              </div>
            )}

            {/* STEP 2: Patient details */}
            {step === 2 && (
              <div className="card" style={{ padding: 28 }}>
                <h2 style={{ fontFamily: "'Playfair Display',serif", fontSize: 20, fontWeight: 700, color: "#1B4332", marginBottom: 20 }}>Patient Details</h2>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14, marginBottom: 14 }}>
                  {[{ l: "Full Name", v: name, s: setName, t: "text" }, { l: "Age", v: age, s: setAge, t: "number" }, { l: "Phone", v: phone, s: setPhone, t: "tel" }, { l: "Email", v: email, s: setEmail, t: "email" }].map(f => (
                    <div key={f.l}>
                      <label style={{ display: "block", fontFamily: "'DM Sans',sans-serif", fontSize: 12, fontWeight: 600, color: "#4A5568", marginBottom: 6 }}>{f.l}</label>
                      <input type={f.t} value={f.v} onChange={e => f.s(e.target.value)} className="input" style={{ height: 40 }} />
                    </div>
                  ))}
                </div>
                <div style={{ marginBottom: 20 }}>
                  <label style={{ display: "block", fontFamily: "'DM Sans',sans-serif", fontSize: 12, fontWeight: 600, color: "#4A5568", marginBottom: 6 }}>Gender</label>
                  <select value={gender} onChange={e => setGender(e.target.value)} className="input" style={{ height: 40 }}>
                    <option value="">Select</option><option>Male</option><option>Female</option><option>Other</option>
                  </select>
                </div>
                <div style={{ display: "flex", gap: 10 }}>
                  <button onClick={() => setStep(1)} className="btn-ghost">Back</button>
                  <button onClick={() => { if (name && phone) setStep(3); }} className="btn-primary" style={{ flex: 1 }} disabled={!name || !phone}>Continue to Payment →</button>
                </div>
              </div>
            )}

            {/* STEP 3: Payment */}
            {step === 3 && (
              <div className="card" style={{ padding: 28 }}>
                <h2 style={{ fontFamily: "'Playfair Display',serif", fontSize: 20, fontWeight: 700, color: "#1B4332", marginBottom: 20 }}>Payment</h2>
                {/* Coupon */}
                <div style={{ background: "#FFFBEB", border: "1px solid #FCD34D", borderRadius: 8, padding: "12px 16px", marginBottom: 16 }}>
                  <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 13, fontWeight: 700, color: "#92400E", marginBottom: 8 }}>
                    🎁 First-time user? Get 15% off! Use code <strong>FIRSTCARE</strong>
                  </div>
                  <div style={{ display: "flex", gap: 8 }}>
                    <input value={couponInput} onChange={e => setCouponInput(e.target.value)} placeholder="Enter coupon code" className="input" style={{ height: 36, flex: 1, textTransform: "uppercase" }} />
                    <button onClick={applyCoupon} className="btn-primary" style={{ padding: "8px 16px", fontSize: 13 }}>Apply</button>
                  </div>
                  {couponMsg && <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, marginTop: 6, color: discountApplied ? "#1B4332" : "#E53E3E" }}>{couponMsg}</div>}
                </div>
                <div style={{ display: "flex", gap: 4, background: "#F0FFF4", borderRadius: 10, padding: 4, marginBottom: 20 }}>
                  {(["UPI","Card","NetBanking"] as const).map(m => (
                    <button key={m} onClick={() => setPayMethod(m)} style={{ flex: 1, padding: "8px 0", borderRadius: 8, border: "none", cursor: "pointer", fontFamily: "'DM Sans',sans-serif", fontSize: 13, fontWeight: 600, background: payMethod === m ? "#1B4332" : "transparent", color: payMethod === m ? "#FFFFFF" : "#4A5568" }}>{m}</button>
                  ))}
                </div>
                {payMethod === "UPI" && (
                  <input value={upiId} onChange={e => setUpiId(e.target.value)} placeholder="yourname@upi" className="input" style={{ height: 40, marginBottom: 16 }} />
                )}
                <div style={{ display: "flex", gap: 10 }}>
                  <button onClick={() => setStep(2)} className="btn-ghost">Back</button>
                  <button onClick={() => setStep("done")} className="btn-primary" style={{ flex: 1, fontSize: 16 }}>
                    Pay ₹{finalTotal.toLocaleString("en-IN")} now
                  </button>
                </div>
              </div>
            )}
          </div>

          {/* Summary */}
          <div className="card" style={{ padding: 20, position: "sticky", top: 88, alignSelf: "start" }}>
            <h3 style={{ fontFamily: "'Playfair Display',serif", fontSize: 16, fontWeight: 700, color: "#1B4332", marginBottom: 14 }}>Booking Summary</h3>
            <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, color: "#718096", marginBottom: 6 }}>Hospital</div>
            <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 13, fontWeight: 600, color: "#1A1A1A", marginBottom: 12 }}>{hospital?.name || "—"}</div>
            <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, color: "#718096", marginBottom: 6 }}>Slot</div>
            <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 13, fontWeight: 600, color: "#1A1A1A", marginBottom: 12 }}>{slot || "—"}</div>
            <div style={{ borderTop: "1px solid #C6F6D5", paddingTop: 12, marginBottom: 8 }}>
              {[["Lab Tests", testTotal], ["Convenience", conv], ["GST @5%", gst]].map(([k, v]) => (
                <div key={String(k)} style={{ display: "flex", justifyContent: "space-between", fontFamily: "'DM Sans',sans-serif", fontSize: 12, marginBottom: 6, color: "#4A5568" }}>
                  <span>{k}</span><span>₹{Number(v).toLocaleString("en-IN")}</span>
                </div>
              ))}
              {discountApplied && (
                <div style={{ display: "flex", justifyContent: "space-between", fontFamily: "'DM Sans',sans-serif", fontSize: 12, marginBottom: 6, color: "#38A169", fontWeight: 700 }}>
                  <span>FIRSTCARE (15%)</span><span>−₹{Math.round(baseTotal * 0.15).toLocaleString("en-IN")}</span>
                </div>
              )}
            </div>
            <div style={{ borderTop: "2px solid #C6F6D5", paddingTop: 10, display: "flex", justifyContent: "space-between" }}>
              <span style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 14, fontWeight: 700 }}>Total</span>
              <span className="price" style={{ fontSize: 18 }}>₹{finalTotal.toLocaleString("en-IN")}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function LabBookingPage() {
  return <Suspense fallback={<div />}><LabBookingContent /></Suspense>;
}
