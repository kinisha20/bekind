"use client";
import { useState, useEffect, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { HOSPITALS, DOCTORS, SERVICES } from "@/lib/data";
import { CheckCircle, FileText } from "lucide-react";
import Link from "next/link";
import { useSimpleAuth } from "@/store/simpleAuth";
import { FirstTimeDiscountPopup } from "@/components/booking/DiscountPopup";

const SLOTS = ["09:00 AM","09:30 AM","10:00 AM","10:30 AM","11:00 AM","11:30 AM","02:00 PM","02:30 PM","03:00 PM","04:00 PM","04:30 PM"];

function StepBar({ step }: { step: number }) {
  return (
    <div style={{ display:"flex", alignItems:"center", justifyContent:"center", gap:0, marginBottom:40 }}>
      {["Select Service","Patient Details","Payment"].map((label, i) => {
        const n = i+1; const done = step > n; const active = step === n;
        return (
          <div key={label} style={{ display:"flex", alignItems:"center" }}>
            <div style={{ display:"flex", flexDirection:"column", alignItems:"center", gap:6 }}>
              <div style={{ width:36, height:36, borderRadius:"50%", display:"flex", alignItems:"center", justifyContent:"center", fontFamily:"'DM Sans',sans-serif", fontWeight:700, fontSize:14, background: done||active?"#1B4332":"#FFFFFF", color: done||active?"#FFFFFF":"#A0AEC0", border:`2px solid ${done||active?"#1B4332":"#C6F6D5"}` }}>
                {done ? <CheckCircle size={16}/> : n}
              </div>
              <span style={{ fontFamily:"'DM Sans',sans-serif", fontSize:12, fontWeight:active?700:400, color:active?"#1B4332":"#A0AEC0" }}>{label}</span>
            </div>
            {i<2 && <div style={{ width:80, height:2, background:done?"#1B4332":"#C6F6D5", marginBottom:24 }}/>}
          </div>
        );
      })}
    </div>
  );
}

function BookingContent() {
  const sp = useSearchParams();
  const { userName, userEmail } = useSimpleAuth();

  const [step, setStep] = useState<1|2|3|"success">(1);
  const [service,    setService]    = useState(sp?.get("service")     || "");
  const [hospitalId, setHospitalId] = useState(sp?.get("hospitalId") || "");
  const [doctorId,   setDoctorId]   = useState(sp?.get("doctorId")   || "");
  const [slot,       setSlot]       = useState("");
  const [name,       setName]       = useState(userName || "");
  const [age,        setAge]        = useState("");
  const [gender,     setGender]     = useState("");
  const [phone,      setPhone]      = useState("");
  const [email,      setEmail]      = useState(userEmail || "");
  const [address,    setAddress]    = useState("");
  const [symptoms,   setSymptoms]   = useState("");
  const [payMethod,  setPayMethod]  = useState<"UPI"|"Card"|"NetBanking">("UPI");
  const [upiId,      setUpiId]      = useState("");
  const [bookingRef] = useState(`BK-2026-${Math.floor(100000+Math.random()*900000)}`);
  const [txnRef]     = useState(`TXN${Math.floor(1000000000+Math.random()*9000000000)}`);
  const [showDiscount, setShowDiscount] = useState(false);
  const [discountApplied, setDiscountApplied] = useState(false);
  const [discountSaving, setDiscountSaving]   = useState(0);
  const [discountCode,   setDiscountCode]     = useState("");

  const hospital = HOSPITALS.find(h=>h.id===hospitalId);
  const doctor   = DOCTORS.find(d=>d.id===doctorId);
  const mriPrice = hospital?.mriPrice || 0;
  const docFee   = doctor?.fee || 0;
  const conv     = 150;
  const gst      = Math.round((mriPrice+docFee+conv)*0.18);
  const baseTotal = mriPrice+docFee+conv+gst;
  const total     = discountApplied ? baseTotal - discountSaving : baseTotal;

  // Show discount popup when entering step 3 for first-time users
  useEffect(() => {
    if (step === 3) {
      const used = localStorage.getItem("bekind-discount-used");
      if (!used && baseTotal > 0) setShowDiscount(true);
    }
  }, [step]);

  // Filter doctors for selected hospital
  const availDoctors = hospitalId ? DOCTORS.filter(d=>d.hospitalId===hospitalId) : DOCTORS;

  function PriceCard() {
    if (!service && !hospitalId) return null;
    return (
      <div className="card" style={{ padding:24, position:"sticky", top:96 }}>
        <h3 style={{ fontFamily:"'Playfair Display',serif", fontSize:18, fontWeight:700, color:"#1B4332", marginBottom:16 }}>Booking Summary</h3>
        {[
          ["Service",  service  || "—"],
          ["Hospital", hospital?.name || "—"],
          ["Doctor",   doctor?.name   || "—"],
          ["Slot",     slot || "—"],
        ].map(([k,v])=>(
          <div key={k} style={{ display:"flex", justifyContent:"space-between", marginBottom:10, fontFamily:"'DM Sans',sans-serif" }}>
            <span style={{ fontSize:13, color:"#718096" }}>{k}</span>
            <span style={{ fontSize:13, fontWeight:600, color:"#1A1A1A", maxWidth:160, textAlign:"right" }}>{v}</span>
          </div>
        ))}
        {baseTotal>0 && <>
          <div style={{ borderTop:"1px solid #C6F6D5", margin:"14px 0" }}/>
          {[["Scan / Service", mriPrice],["Doctor fee", docFee],["Convenience fee", conv],[`GST @18%`, gst]].map(([k,v])=>(
            <div key={String(k)} style={{ display:"flex", justifyContent:"space-between", marginBottom:8, fontFamily:"'DM Sans',sans-serif" }}>
              <span style={{ fontSize:13, color:"#4A5568" }}>{k}</span>
              <span className="price" style={{ fontSize:13 }}>₹{Number(v).toLocaleString("en-IN")}</span>
            </div>
          ))}
          {discountApplied && (
            <div style={{ display:"flex", justifyContent:"space-between", marginBottom:8, fontFamily:"'DM Sans',sans-serif" }}>
              <span style={{ fontSize:13, color:"#38A169", fontWeight:600 }}>Discount ({discountCode})</span>
              <span style={{ fontSize:13, color:"#38A169", fontWeight:600 }}>− ₹{discountSaving.toLocaleString("en-IN")}</span>
            </div>
          )}
          <div style={{ borderTop:"2px solid #C6F6D5", marginTop:8, paddingTop:12, display:"flex", justifyContent:"space-between" }}>
            <span style={{ fontFamily:"'DM Sans',sans-serif", fontSize:15, fontWeight:700 }}>Total</span>
            <span className="price" style={{ fontSize:20 }}>₹{total.toLocaleString("en-IN")}</span>
          </div>
        </>}
      </div>
    );
  }

  const downloadPDF = async (type: "appointment"|"receipt") => {
    const { jsPDF } = await import("jspdf");
    const doc = new jsPDF({ orientation:"portrait", unit:"mm", format:"a4" });
    const W = 210;
    const sec = (t: string, y: number) => {
      doc.setFillColor(27,67,50); doc.rect(15,y,W-30,9,"F");
      doc.setTextColor(255,255,255); doc.setFontSize(10); doc.setFont("helvetica","bold");
      doc.text(t,18,y+6.5); return y+14;
    };
    const rw = (k: string, v: string, y: number, shade: boolean) => {
      if(shade){doc.setFillColor(240,255,244);doc.rect(15,y,W-30,9,"F");}
      doc.setTextColor(113,128,150);doc.setFontSize(8);doc.setFont("helvetica","normal");doc.text(k,18,y+6);
      doc.setTextColor(26,26,26);doc.setFont("helvetica","bold");doc.text(v||"______________________________",85,y+6);
      return y+10;
    };
    const foot = () => {
      doc.setFillColor(27,67,50);doc.rect(0,277,W,20,"F");
      doc.setTextColor(183,228,199);doc.setFontSize(7.5);doc.setFont("helvetica","normal");
      doc.text("BeKind Hospital Services | Providing Care, Support, and Better Healthcare Assistance.",W/2,284,{align:"center"});
      doc.text("support@bekind.health | +91 1800-BEKIND | © BeKind 2026",W/2,290,{align:"center"});
    };

    if (type === "appointment") {
      doc.setFillColor(27,67,50);doc.rect(0,0,W,22,"F");
      doc.setTextColor(255,255,255);doc.setFontSize(16);doc.setFont("helvetica","bold");
      doc.text("BeKind Hospital Services",W/2,10,{align:"center"});
      doc.setFontSize(8);doc.setFont("helvetica","normal");
      doc.text("Providing Care, Support, and Better Healthcare Assistance.",W/2,16,{align:"center"});
      doc.setTextColor(27,67,50);doc.setFontSize(13);doc.setFont("helvetica","bold");
      doc.text("PATIENT APPOINTMENT & DOCTOR ADVICE FORM",W/2,32,{align:"center"});
      doc.setDrawColor(82,183,136);doc.setLineWidth(0.5);doc.line(15,36,W-15,36);
      let y = 42;
      y = sec("Patient Appointment Details",y);
      [[" Appointment ID",bookingRef],["Date of Appointment",new Date().toLocaleDateString("en-IN",{day:"2-digit",month:"long",year:"numeric"})],
       ["Time of Appointment",slot],["Department",service],["Doctor Assigned",doctor?.name||"______________________________"],
       ["Consultation Type","OPD / Specialist"],["Hospital Name",hospital?.name||"______________________________"],
       ["Hospital Address",hospital?.address||"______________________________"],
      ].forEach(([k,v],i)=>{y=rw(k,v,y,i%2===0);});
      y = sec("Patient Information",y);
      [["Patient Full Name",name],["Age",age],["Gender",gender],["Blood Group","______________________________"],
       ["Contact Number",phone],["Alternate Contact Number","______________________________"],
       ["Email Address",email],["Residential Address","______________________________"],
       ["Emergency Contact Person","______________________________"],["Emergency Contact Number","______________________________"],
       ["Aadhaar / ID Number","______________________________"],
      ].forEach(([k,v],i)=>{y=rw(k,v,y,i%2===0);});
      y = sec("Medical Details",y);
      [["Symptoms",symptoms||"______________________________"],["Existing Medical Conditions","______________________________"],
       ["Allergies","______________________________"],["Current Medications","______________________________"],
       ["Previous Surgeries / Treatments","______________________________"],["Insurance Provider","______________________________"],
       ["Policy Number","______________________________"],
      ].forEach(([k,v],i)=>{y=rw(k,v,y,i%2===0);});
      foot();
      // Page 2
      doc.addPage();
      doc.setFillColor(27,67,50);doc.rect(0,0,W,22,"F");
      doc.setTextColor(255,255,255);doc.setFontSize(14);doc.setFont("helvetica","bold");
      doc.text("DOCTOR EXAMINATION SECTION",W/2,13,{align:"center"});
      y=30;
      const ws = (t: string, n: number) => {
        doc.setTextColor(27,67,50);doc.setFontSize(11);doc.setFont("helvetica","bold");
        doc.text(t,15,y);y+=6;doc.setDrawColor(200,246,213);doc.setLineWidth(0.4);
        for(let i=0;i<n;i++){doc.line(15,y,W-15,y);y+=9;}return y+4;
      };
      y=ws("Initial Observation",4);y=ws("Diagnosis / Findings",4);y=ws("Recommended Tests",4);
      doc.setTextColor(27,67,50);doc.setFontSize(11);doc.setFont("helvetica","bold");
      doc.text("Medicines Prescribed",15,y);y+=6;
      doc.setFillColor(27,67,50);doc.rect(15,y,W-30,8,"F");
      doc.setTextColor(255,255,255);doc.setFontSize(8);
      ["Medicine Name","Dosage","Timing","Duration"].forEach((h,i)=>doc.text(h,18+i*48,y+5.5));
      y+=9;
      for(let i=0;i<4;i++){
        if(i%2===0){doc.setFillColor(240,255,244);doc.rect(15,y,W-30,8,"F");}
        doc.setTextColor(26,26,26);doc.setFontSize(8);doc.setFont("helvetica","normal");
        for(let j=0;j<4;j++)doc.text("______________________________",18+j*48,y+5.5);
        y+=9;
      }
      y+=4;y=ws("Doctor Advice to Patient",6);
      y=sec("Follow-Up Details",y);
      [["Next Visit Date","______________________________"],["Follow-Up Instructions","______________________________"],
       ["Diet Restrictions","______________________________"],["Activity Restrictions","______________________________"],
      ].forEach(([k,v],i)=>{y=rw(k,v,y,i%2===0);});
      y+=4;
      doc.setTextColor(26,26,26);doc.setFontSize(8.5);doc.setFont("helvetica","normal");
      doc.text("I hereby confirm that all the information provided above is correct to the best of my knowledge. I agree to follow the treatment and instructions advised by the doctor.",15,y,{maxWidth:W-30});y+=12;
      doc.text("Patient Signature: ______________________________",15,y);doc.text("Date: ______________________________",130,y);y+=14;
      doc.setDrawColor(200,246,213);doc.line(15,y,W-15,y);y+=8;
      doc.setFont("helvetica","bold");doc.text("Doctor Verification",15,y);y+=8;doc.setFont("helvetica","normal");
      doc.text("Doctor Name: _______________________________  Signature: ___________________________",15,y);y+=8;
      doc.text("Department: ________________________________  Date: ______________________________",15,y);y+=8;
      doc.text("Hospital Seal / Stamp:",15,y);y+=20;
      doc.setFillColor(240,255,244);doc.rect(15,y,W-30,42,"F");
      doc.setTextColor(27,67,50);doc.setFontSize(9);doc.setFont("helvetica","bold");
      doc.text("Important Instructions",18,y+7);doc.setFont("helvetica","normal");doc.setTextColor(26,26,26);
      ["1. Please carry this document during every hospital visit.",
       "2. Bring all previous medical reports and prescriptions.",
       "3. Inform the hospital immediately in case of emergency.",
       "4. Follow all medication timings strictly.",
       "5. Attend follow-up appointments on the scheduled date."].forEach((t,i)=>doc.text(t,18,y+14+i*6));
      foot();
    } else {
      doc.setFillColor(27,67,50);doc.rect(0,0,W,22,"F");
      doc.setTextColor(255,255,255);doc.setFontSize(13);doc.setFont("helvetica","bold");
      doc.text("BeKind Hospital Services — PAYMENT RECEIPT / PAYMENT SLIP",W/2,13,{align:"center"});
      let y=30;
      y=sec("Payment Information",y);
      [["Payment Receipt Number",txnRef],["Date of Payment",new Date().toLocaleDateString("en-IN")],
       ["Time of Payment",new Date().toLocaleTimeString("en-IN")],["Payment Status","PAID"],["Payment Mode",payMethod],
      ].forEach(([k,v],i)=>{y=rw(k,v,y,i%2===0);});
      y=sec("Patient Details",y);
      [["Patient Name",name],["Patient ID",bookingRef],["Contact Number",phone],["Department",service],["Consulting Doctor",doctor?.name||"—"],
      ].forEach(([k,v],i)=>{y=rw(k,v,y,i%2===0);});
      y=sec("Billing Details",y);
      [["Consultation Charges",`Rs. ${mriPrice.toLocaleString("en-IN")}`],
       ["Doctor Consultation",`Rs. ${docFee.toLocaleString("en-IN")}`],
       ["Lab Test Charges","Nil"],["Procedure / Operation Charges","Nil"],["Room Charges","Nil"],
       ["Emergency Charges","Nil"],["Convenience Fee",`Rs. ${conv.toLocaleString("en-IN")}`],
      ].forEach(([k,v],i)=>{y=rw(k,v,y,i%2===0);});
      y=sec("Total Payment Summary",y);
      [["Subtotal",`Rs. ${(mriPrice+docFee+conv).toLocaleString("en-IN")}`],
       ["Discount",discountApplied?`Rs. ${discountSaving.toLocaleString("en-IN")}`:"Nil"],
       ["Insurance Coverage","Nil"],["GST / Taxes",`Rs. ${gst.toLocaleString("en-IN")}`],
       ["Final Amount Paid",`Rs. ${total.toLocaleString("en-IN")}`],["Pending Amount","Nil"],
      ].forEach(([k,v],i)=>{y=rw(k,v,y,i%2===0);});
      y+=4;
      ["Received By: _______________________________________","Designation: ______________________________________",
       "Signature: _________________________________________","Date: ______________________________________________","Hospital Seal / Stamp:",
      ].forEach(t=>{doc.text(t,15,y);y+=8;});
      y+=4;
      doc.setFillColor(240,255,244);doc.rect(15,y,W-30,40,"F");
      doc.setTextColor(27,67,50);doc.setFontSize(9);doc.setFont("helvetica","bold");
      doc.text("Terms & Conditions",18,y+7);doc.setFont("helvetica","normal");doc.setTextColor(26,26,26);
      ["1. Please keep this payment slip safely for future reference.",
       "2. Payment once completed may not be refundable as per hospital policy.",
       "3. Insurance claims are subject to approval from the insurance provider.",
       "4. Any additional charges during treatment will be informed separately.",
       "5. This receipt should be presented during billing-related queries.",
      ].forEach((t,i)=>doc.text(t,18,y+14+i*6));
      foot();
    }

    doc.save(type==="appointment" ? `BeKind_Appointment_${bookingRef}.pdf` : `BeKind_Receipt_${txnRef}.pdf`);
  };


  if (step === "success") {
    return (
      <div style={{ minHeight:"100vh", background:"#F0FFF4", display:"flex", alignItems:"center", justifyContent:"center", padding:24 }}>
        <div className="card" style={{ maxWidth:580, width:"100%", padding:"48px 40px", textAlign:"center" }}>
          <div style={{ width:72, height:72, borderRadius:"50%", background:"#D8F3DC", border:"3px solid #1B4332", display:"flex", alignItems:"center", justifyContent:"center", margin:"0 auto 24px" }}>
            <svg width="36" height="36" viewBox="0 0 36 36" fill="none">
              <path className="check-path" d="M8 18 L15 25 L28 11" stroke="#1B4332" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
          </div>
          <h1 style={{ fontFamily:"'Playfair Display',serif", fontSize:30, fontWeight:700, color:"#1B4332", marginBottom:10 }}>Payment Successful!</h1>
          <p style={{ fontFamily:"'DM Sans',sans-serif", fontSize:15, color:"#4A5568", marginBottom:32 }}>
            Your appointment is confirmed. Download your documents below.
          </p>
          <div style={{ display:"grid", gridTemplateColumns:"1fr 1fr", gap:12, marginBottom:32, textAlign:"left" }}>
            {[
              ["BOOKING ID",bookingRef],["TRANSACTION ID",txnRef],
              ["PATIENT",name],["PHONE",phone],
              ["SERVICE",service],["HOSPITAL",hospital?.name||"—"],
              ["DOCTOR",doctor?.name||"—"],["SLOT",slot],
              ["TOTAL PAID",`₹${total.toLocaleString("en-IN")}${discountApplied?" (15% off)":""}`],["METHOD",payMethod],
            ].map(([k,v])=>(
              <div key={k} style={{ background:"#F0FFF4", borderRadius:8, padding:"10px 14px" }}>
                <div style={{ fontFamily:"'DM Sans',sans-serif", fontSize:10, fontWeight:600, textTransform:"uppercase", letterSpacing:"0.06em", color:"#718096", marginBottom:4 }}>{k}</div>
                <div style={{ fontFamily: k==="BOOKING ID"||k==="TRANSACTION ID"||k==="TOTAL PAID" ? "'JetBrains Mono',monospace" : "'DM Sans',sans-serif", fontSize:13, fontWeight:600, color:"#1B4332" }}>{v}</div>
              </div>
            ))}
          </div>
          <div style={{ display:"flex", gap:12, marginBottom:20 }}>
            <button onClick={()=>downloadPDF("appointment")} className="btn-primary" style={{ flex:1, gap:8, display:"flex", alignItems:"center", justifyContent:"center" }}>
              <FileText size={14}/> Appointment Letter
            </button>
            <button onClick={()=>downloadPDF("receipt")} className="btn-outline" style={{ flex:1, gap:8, display:"flex", alignItems:"center", justifyContent:"center" }}>
              <FileText size={14}/> Payment Receipt
            </button>
          </div>
          <Link href="/" style={{ fontFamily:"'DM Sans',sans-serif", fontSize:14, color:"#718096", textDecoration:"none" }}>Return to Home</Link>
        </div>
      </div>
    );
  }

  return (
    <div style={{ minHeight:"100vh", background:"#F0FFF4", padding:"48px 0" }}>
      <div style={{ maxWidth:1000, margin:"0 auto", padding:"0 24px" }}>
        <h1 style={{ fontFamily:"'Playfair Display',serif", fontSize:32, fontWeight:700, color:"#1B4332", textAlign:"center", marginBottom:8 }}>Book Appointment</h1>
        <p style={{ fontFamily:"'DM Sans',sans-serif", fontSize:15, color:"#4A5568", textAlign:"center", marginBottom:36 }}>Complete your booking in 3 simple steps</p>
        <StepBar step={typeof step==="number"?step:3}/>

        {/* STEP 1 */}
        {step===1 && (
          <div style={{ display:"grid", gridTemplateColumns:"1fr 280px", gap:28 }}>
            <div className="card" style={{ padding:32 }}>
              <h2 style={{ fontFamily:"'Playfair Display',serif", fontSize:22, fontWeight:700, color:"#1B4332", marginBottom:24 }}>Select Service &amp; Hospital</h2>
              {[
                { label:"Service", val:service, set:setService, opts:["",...SERVICES.map(s=>s.name)], placeholder:"Choose a service..." },
                { label:"Hospital", val:hospitalId, set:setHospitalId, opts:[""], placeholder:"Choose a hospital...", isHospital:true },
              ].map(({label,val,set:setter,opts,placeholder,isHospital})=>(
                <div key={label} style={{ marginBottom:18 }}>
                  <label style={{ display:"block", fontFamily:"'DM Sans',sans-serif", fontSize:13, fontWeight:600, color:"#4A5568", marginBottom:8 }}>{label}</label>
                  <select value={val} onChange={e=>{ setter(e.target.value); if(isHospital && doctorId){ const d=DOCTORS.find(dd=>dd.id===doctorId); if(d&&d.hospitalId!==e.target.value) setDoctorId(""); } }} className="input" style={{ height:44 }}>
                    <option value="">{placeholder}</option>
                    {isHospital ? HOSPITALS.map(h=><option key={h.id} value={h.id}>{h.name} ({h.city}) — MRI ₹{h.mriPrice.toLocaleString("en-IN")}</option>)
                      : opts.filter(Boolean).map(o=><option key={o}>{o}</option>)}
                  </select>
                </div>
              ))}
              <div style={{ marginBottom:18 }}>
                <label style={{ display:"block", fontFamily:"'DM Sans',sans-serif", fontSize:13, fontWeight:600, color:"#4A5568", marginBottom:8 }}>Doctor (Optional)</label>
                <select value={doctorId} onChange={e=>setDoctorId(e.target.value)} className="input" style={{ height:44 }}>
                  <option value="">Any available doctor</option>
                  {availDoctors.map(d=><option key={d.id} value={d.id}>{d.name} — {d.specialization} (₹{d.fee})</option>)}
                </select>
              </div>
              <div style={{ marginBottom:28 }}>
                <label style={{ display:"block", fontFamily:"'DM Sans',sans-serif", fontSize:13, fontWeight:600, color:"#4A5568", marginBottom:12 }}>Available Slots</label>
                <div style={{ display:"grid", gridTemplateColumns:"repeat(4,1fr)", gap:8 }}>
                  {SLOTS.map(s=>(
                    <button key={s} onClick={()=>setSlot(s)} style={{ padding:"8px 2px", borderRadius:8, border:"1.5px solid", cursor:"pointer", fontFamily:"'DM Sans',sans-serif", fontSize:12, fontWeight:500, transition:"all 0.15s",
                      borderColor:slot===s?"#1B4332":"#C6F6D5", background:slot===s?"#1B4332":"#FFFFFF", color:slot===s?"#FFFFFF":"#4A5568" }}>
                      {s}
                    </button>
                  ))}
                </div>
              </div>
              <button onClick={()=>{ if(service&&hospitalId&&slot) setStep(2); }} className="btn-primary" style={{ width:"100%" }} disabled={!service||!hospitalId||!slot}>
                Continue to Patient Details
              </button>
            </div>
            <PriceCard/>
          </div>
        )}

        {/* STEP 2 */}
        {step===2 && (
          <div style={{ display:"grid", gridTemplateColumns:"1fr 280px", gap:28 }}>
            <div className="card" style={{ padding:32 }}>
              <h2 style={{ fontFamily:"'Playfair Display',serif", fontSize:22, fontWeight:700, color:"#1B4332", marginBottom:24 }}>Patient Details</h2>
              <div style={{ display:"grid", gridTemplateColumns:"1fr 1fr", gap:16, marginBottom:16 }}>
                {[{k:"name",l:"Full Name",p:"Your full name",t:"text",v:name,s:setName},{k:"age",l:"Age",p:"Age",t:"number",v:age,s:setAge},{k:"phone",l:"Phone",p:"+91 98765 43210",t:"tel",v:phone,s:setPhone},{k:"email",l:"Email",p:"you@example.com",t:"email",v:email,s:setEmail}].map(f=>(
                  <div key={f.k}>
                    <label style={{ display:"block", fontFamily:"'DM Sans',sans-serif", fontSize:13, fontWeight:600, color:"#4A5568", marginBottom:8 }}>{f.l}</label>
                    <input type={f.t} value={f.v} onChange={e=>f.s(e.target.value)} placeholder={f.p} className="input" style={{ height:44 }}/>
                  </div>
                ))}
              </div>
              <div style={{ marginBottom:16 }}>
                <label style={{ display:"block", fontFamily:"'DM Sans',sans-serif", fontSize:13, fontWeight:600, color:"#4A5568", marginBottom:8 }}>Gender</label>
                <select value={gender} onChange={e=>setGender(e.target.value)} className="input" style={{ height:44 }}>
                  <option value="">Select</option><option>Male</option><option>Female</option><option>Other</option>
                </select>
              </div>
              <div style={{ marginBottom:16 }}>
                <label style={{ display:"block", fontFamily:"'DM Sans',sans-serif", fontSize:13, fontWeight:600, color:"#4A5568", marginBottom:8 }}>Address</label>
                <input value={address} onChange={e=>setAddress(e.target.value)} placeholder="Full address" className="input" style={{ height:44 }}/>
              </div>
              <div style={{ marginBottom:28 }}>
                <label style={{ display:"block", fontFamily:"'DM Sans',sans-serif", fontSize:13, fontWeight:600, color:"#4A5568", marginBottom:8 }}>Reason / Symptoms</label>
                <textarea value={symptoms} onChange={e=>setSymptoms(e.target.value)} rows={3} className="input" style={{ resize:"none" }} placeholder="Describe your symptoms..."/>
              </div>
              <div style={{ display:"flex", gap:12 }}>
                <button onClick={()=>setStep(1)} className="btn-ghost">Back</button>
                <button onClick={()=>{ if(name&&phone) setStep(3); }} className="btn-primary" style={{ flex:1 }} disabled={!name||!phone}>Continue to Payment</button>
              </div>
            </div>
            <PriceCard/>
          </div>
        )}

        {/* DISCOUNT POPUP */}
        {showDiscount && (
          <FirstTimeDiscountPopup
            originalTotal={baseTotal}
            onApply={(discounted, code, saving) => {
              setDiscountApplied(true);
              setDiscountSaving(saving);
              setDiscountCode(code);
              setShowDiscount(false);
            }}
            onClose={() => {
              localStorage.setItem("bekind-discount-used", "skipped");
              setShowDiscount(false);
            }}
          />
        )}

        {/* STEP 3 */}
        {step===3 && (
          <div style={{ display:"grid", gridTemplateColumns:"1fr 280px", gap:28 }}>
            <div className="card" style={{ padding:32 }}>
              <h2 style={{ fontFamily:"'Playfair Display',serif", fontSize:22, fontWeight:700, color:"#1B4332", marginBottom:24 }}>Payment</h2>
              <div style={{ display:"flex", gap:4, background:"#F0FFF4", borderRadius:10, padding:4, marginBottom:24 }}>
                {(["UPI","Card","NetBanking"] as const).map(m=>(
                  <button key={m} onClick={()=>setPayMethod(m)} style={{ flex:1, padding:"8px 0", borderRadius:8, border:"none", cursor:"pointer", fontFamily:"'DM Sans',sans-serif", fontSize:14, fontWeight:600, transition:"all 0.15s",
                    background:payMethod===m?"#1B4332":"transparent", color:payMethod===m?"#FFFFFF":"#4A5568" }}>{m}</button>
                ))}
              </div>
              {payMethod==="UPI" && (
                <div style={{ marginBottom:20 }}>
                  <label style={{ display:"block", fontFamily:"'DM Sans',sans-serif", fontSize:13, fontWeight:600, color:"#4A5568", marginBottom:8 }}>UPI ID</label>
                  <input value={upiId} onChange={e=>setUpiId(e.target.value)} placeholder="yourname@upi" className="input" style={{ height:44, marginBottom:12 }}/>
                  <div style={{ display:"flex", gap:8, flexWrap:"wrap" }}>
                    {["@okhdfcbank","@okicici","@paytm","@upi"].map(h=>(
                      <button key={h} onClick={()=>setUpiId(`yourname${h}`)} className="btn-ghost" style={{ fontSize:12, padding:"5px 12px", border:"1.5px solid #C6F6D5", borderRadius:8 }}>{h}</button>
                    ))}
                  </div>
                </div>
              )}
              {payMethod==="Card" && (
                <div style={{ display:"grid", gridTemplateColumns:"1fr 1fr", gap:14, marginBottom:20 }}>
                  <div style={{ gridColumn:"1/-1" }}>
                    <label style={{ display:"block", fontFamily:"'DM Sans',sans-serif", fontSize:13, fontWeight:600, color:"#4A5568", marginBottom:8 }}>Card Number</label>
                    <input placeholder="1234 5678 9012 3456" className="input" style={{ height:44 }}/>
                  </div>
                  <div>
                    <label style={{ display:"block", fontFamily:"'DM Sans',sans-serif", fontSize:13, fontWeight:600, color:"#4A5568", marginBottom:8 }}>Expiry (MM/YY)</label>
                    <input placeholder="MM / YY" className="input" style={{ height:44 }}/>
                  </div>
                  <div>
                    <label style={{ display:"block", fontFamily:"'DM Sans',sans-serif", fontSize:13, fontWeight:600, color:"#4A5568", marginBottom:8 }}>CVV</label>
                    <input placeholder="***" className="input" style={{ height:44 }}/>
                  </div>
                </div>
              )}
              {payMethod==="NetBanking" && (
                <div style={{ marginBottom:20 }}>
                  <label style={{ display:"block", fontFamily:"'DM Sans',sans-serif", fontSize:13, fontWeight:600, color:"#4A5568", marginBottom:8 }}>Select Bank</label>
                  <select className="input" style={{ height:44 }}>
                    <option>HDFC Bank</option><option>ICICI Bank</option><option>SBI</option><option>Axis Bank</option><option>Kotak Mahindra</option>
                  </select>
                </div>
              )}
              {/* Discount reminder if not applied */}
              {!discountApplied && (
                <div style={{ display:"flex", alignItems:"center", justifyContent:"space-between", background:"#FFFBEB", border:"1px solid #FCD34D", borderRadius:8, padding:"10px 14px", marginBottom:16 }}>
                  <span style={{ fontFamily:"'DM Sans',sans-serif", fontSize:13, color:"#92400E" }}>First-time user? Get 15% off!</span>
                  <button onClick={()=>setShowDiscount(true)} style={{ fontFamily:"'DM Sans',sans-serif", fontSize:13, fontWeight:700, color:"#1B4332", background:"none", border:"none", cursor:"pointer", textDecoration:"underline" }}>Apply now</button>
                </div>
              )}
              <div style={{ display:"flex", gap:12 }}>
                <button onClick={()=>setStep(2)} className="btn-ghost">Back</button>
                <button onClick={()=>setStep("success")} className="btn-primary" style={{ flex:1, fontSize:16 }}>
                  Pay ₹{total.toLocaleString("en-IN")} now
                </button>
              </div>
            </div>
            <PriceCard/>
          </div>
        )}
      </div>
    </div>
  );
}

export default function BookingsPage() {
  return <Suspense fallback={<div/>}><BookingContent/></Suspense>;
}
