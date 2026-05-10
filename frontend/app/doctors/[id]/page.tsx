"use client";
import { use } from "react";
import { notFound } from "next/navigation";
import Link from "next/link";
import { DOCTORS, HOSPITALS } from "@/lib/data";
import { Star, MapPin, Clock, Award, BookOpen, Briefcase, ChevronLeft, Calendar } from "lucide-react";

function StarRow({ rating, reviews }: { rating: number; reviews: number }) {
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
      {[1,2,3,4,5].map((i) => (
        <svg key={i} width="16" height="16" viewBox="0 0 24 24" fill={i <= Math.round(rating) ? "#F59E0B" : "#E2E8F0"}>
          <polygon points="12,2 15.09,8.26 22,9.27 17,14.14 18.18,21.02 12,17.77 5.82,21.02 7,14.14 2,9.27 8.91,8.26"/>
        </svg>
      ))}
      <span style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 14, fontWeight: 600, color: "#1A1A1A" }}>{rating}</span>
      <span style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#718096" }}>({reviews} reviews)</span>
    </div>
  );
}

function SectionTitle({ icon, title }: { icon: React.ReactNode; title: string }) {
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 20, paddingBottom: 12, borderBottom: "1px solid #C6F6D5" }}>
      <div style={{ color: "#1B4332" }}>{icon}</div>
      <h2 style={{ fontFamily: "'Playfair Display',serif", fontSize: 22, fontWeight: 700, color: "#1B4332", margin: 0 }}>{title}</h2>
    </div>
  );
}

export default function DoctorDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const doctor = DOCTORS.find((d) => d.id === id);
  if (!doctor) notFound();

  const hospital = HOSPITALS.find((h) => h.id === doctor.hospitalId);
  const initials = doctor.name.replace("Dr. ", "").split(" ").map((n) => n[0]).join("").slice(0, 2);
  const bookHref = `/bookings?doctorId=${doctor.id}&hospitalId=${doctor.hospitalId}`;

  return (
    <div style={{ minHeight: "100vh", background: "#F0FFF4" }}>
      {/* Header stripe */}
      <div style={{ background: "linear-gradient(135deg,#1B4332 0%,#2D6A4F 100%)", padding: "48px 0 80px" }}>
        <div style={{ maxWidth: 1100, margin: "0 auto", padding: "0 24px" }}>
          <Link href="/doctors" style={{ display: "inline-flex", alignItems: "center", gap: 6, fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#B7E4C7", textDecoration: "none", marginBottom: 28 }}>
            <ChevronLeft size={16} /> Back to Doctors
          </Link>
          <div style={{ display: "flex", gap: 28, alignItems: "flex-start", flexWrap: "wrap" }}>
            {/* Avatar */}
            <div style={{ width: 96, height: 96, borderRadius: "50%", background: "#FFFFFF", border: "4px solid #52B788", display: "flex", alignItems: "center", justifyContent: "center", fontFamily: "'Playfair Display',serif", fontSize: 32, fontWeight: 700, color: "#1B4332", flexShrink: 0 }}>
              {initials}
            </div>
            <div style={{ flex: 1 }}>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 10 }}>
                {doctor.qualifications.map((q) => <span key={q} className="badge badge-green">{q}</span>)}
                <span className={`badge ${doctor.availableToday ? "badge-green" : "badge-orange"}`}>{doctor.availableToday ? "Available Today" : doctor.nextAvailable}</span>
              </div>
              <h1 style={{ fontFamily: "'Playfair Display',serif", fontSize: "clamp(1.6rem,3vw,2.2rem)", fontWeight: 700, color: "#FFFFFF", marginBottom: 6 }}>{doctor.name}</h1>
              <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 17, color: "#52B788", fontWeight: 500, marginBottom: 10 }}>{doctor.specialization}</div>
              <div style={{ display: "flex", gap: 20, flexWrap: "wrap" }}>
                <span style={{ display: "flex", alignItems: "center", gap: 5, fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#B7E4C7" }}>
                  <MapPin size={12} /> {hospital?.name || doctor.hospital}
                </span>
                <span style={{ display: "flex", alignItems: "center", gap: 5, fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#B7E4C7" }}>
                  <Briefcase size={12} /> {doctor.experience} years experience
                </span>
                <span style={{ display: "flex", alignItems: "center", gap: 5, fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#B7E4C7" }}>
                  <Clock size={12} /> Next: {doctor.nextAvailable}
                </span>
              </div>
            </div>
            {/* Quick book card */}
            <div className="card" style={{ padding: "20px 24px", minWidth: 200, textAlign: "center", flexShrink: 0 }}>
              <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, color: "#718096", marginBottom: 4 }}>Consultation Fee</div>
              <div className="price" style={{ fontSize: 28, marginBottom: 4 }}>₹{doctor.fee.toLocaleString("en-IN")}</div>
              <StarRow rating={doctor.rating} reviews={doctor.reviews} />
              <Link href={bookHref} className="btn-primary" style={{ display: "flex", justifyContent: "center", gap: 8, marginTop: 16, width: "100%" }}>
                <Calendar size={14} /> Book Appointment
              </Link>
            </div>
          </div>
        </div>
      </div>

      {/* Body */}
      <div style={{ maxWidth: 1100, margin: "-40px auto 0", padding: "0 24px 64px", position: "relative", zIndex: 1 }}>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 320px", gap: 28 }}>

          {/* Left */}
          <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
            {/* About */}
            <div className="card" style={{ padding: 32 }}>
              <SectionTitle icon={<BookOpen size={20} />} title="About" />
              <p style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 15, color: "#4A5568", lineHeight: 1.75 }}>{doctor.bio}</p>
            </div>

            {/* Education */}
            <div className="card" style={{ padding: 32 }}>
              <SectionTitle icon={<BookOpen size={20} />} title="Education & Qualifications" />
              <div style={{ position: "relative", paddingLeft: 24 }}>
                <div style={{ position: "absolute", left: 7, top: 8, bottom: 8, width: 2, background: "#C6F6D5" }} />
                {doctor.education.map((e, i) => (
                  <div key={i} style={{ position: "relative", marginBottom: 20 }}>
                    <div style={{ position: "absolute", left: -24, top: 6, width: 12, height: 12, borderRadius: "50%", background: "#1B4332", border: "2px solid #F0FFF4" }} />
                    <div style={{ fontFamily: "'JetBrains Mono',monospace", fontSize: 12, color: "#52B788", fontWeight: 600, marginBottom: 4 }}>{e.year}</div>
                    <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 15, fontWeight: 700, color: "#1A1A1A" }}>{e.degree}</div>
                    <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#718096" }}>{e.institution}</div>
                  </div>
                ))}
              </div>
            </div>

            {/* Experience History */}
            <div className="card" style={{ padding: 32 }}>
              <SectionTitle icon={<Briefcase size={20} />} title="Professional Experience" />
              <div style={{ position: "relative", paddingLeft: 24 }}>
                <div style={{ position: "absolute", left: 7, top: 8, bottom: 8, width: 2, background: "#C6F6D5" }} />
                {doctor.experience_history.map((ex, i) => (
                  <div key={i} style={{ position: "relative", marginBottom: 20 }}>
                    <div style={{ position: "absolute", left: -24, top: 6, width: 12, height: 12, borderRadius: "50%", background: "#52B788", border: "2px solid #F0FFF4" }} />
                    <div style={{ fontFamily: "'JetBrains Mono',monospace", fontSize: 12, color: "#52B788", fontWeight: 600, marginBottom: 4 }}>{ex.period}</div>
                    <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 15, fontWeight: 700, color: "#1A1A1A" }}>{ex.role}</div>
                    <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#718096" }}>{ex.place}</div>
                  </div>
                ))}
              </div>
            </div>

            {/* Awards */}
            <div className="card" style={{ padding: 32 }}>
              <SectionTitle icon={<Award size={20} />} title="Awards & Achievements" />
              <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                {doctor.awards.map((a, i) => (
                  <div key={i} style={{ display: "flex", gap: 12, alignItems: "flex-start" }}>
                    <div style={{ width: 28, height: 28, borderRadius: 8, background: "#D8F3DC", display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0, marginTop: 2 }}>
                      <Award size={13} style={{ color: "#1B4332" }} />
                    </div>
                    <span style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#1A1A1A", lineHeight: 1.55 }}>{a}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Right sidebar */}
          <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            {/* Hospital info */}
            {hospital && (
              <div className="card" style={{ padding: 24 }}>
                <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.06em", color: "#718096", marginBottom: 12 }}>Works at</div>
                <div style={{ fontFamily: "'Playfair Display',serif", fontSize: 16, fontWeight: 700, color: "#1B4332", marginBottom: 6 }}>{hospital.name}</div>
                <div style={{ display: "flex", alignItems: "center", gap: 5, fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#718096", marginBottom: 10 }}>
                  <MapPin size={11} /> {hospital.area}
                </div>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  <span className={`badge ${hospital.type === "Government" ? "badge-gov" : "badge-private"}`}>{hospital.type}</span>
                  {hospital.emergency && <span className="badge badge-red">24/7 Emergency</span>}
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: 5, marginTop: 12, fontFamily: "'JetBrains Mono',monospace", fontSize: 13, color: "#1B4332" }}>
                  <Star size={12} style={{ fill: "#F59E0B", color: "#F59E0B" }} /> {hospital.rating} · {hospital.reviewCount.toLocaleString("en-IN")} reviews
                </div>
              </div>
            )}

            {/* Services offered */}
            <div className="card" style={{ padding: 24 }}>
              <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.06em", color: "#718096", marginBottom: 12 }}>Services Offered</div>
              <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                {doctor.services.map((s) => <span key={s} className="badge badge-green" style={{ fontSize: 12 }}>{s}</span>)}
              </div>
            </div>

            {/* Languages */}
            <div className="card" style={{ padding: 24 }}>
              <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.06em", color: "#718096", marginBottom: 12 }}>Languages</div>
              <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                {doctor.languages.map((l) => <span key={l} className="badge badge-green" style={{ fontSize: 12 }}>{l}</span>)}
              </div>
            </div>

            {/* Sticky book */}
            <div className="card" style={{ padding: 24, background: "#1B4332" }}>
              <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#B7E4C7", marginBottom: 8 }}>Book a consultation</div>
              <div style={{ fontFamily: "'Playfair Display',serif", fontSize: 26, fontWeight: 700, color: "#FFFFFF", marginBottom: 4 }}>₹{doctor.fee.toLocaleString("en-IN")}</div>
              <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, color: "#B7E4C7", marginBottom: 16 }}>Next available: {doctor.nextAvailable}</div>
              <Link href={bookHref} style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 8, padding: "12px 0", borderRadius: 8, background: "#52B788", color: "#FFFFFF", fontFamily: "'DM Sans',sans-serif", fontSize: 15, fontWeight: 700, textDecoration: "none" }}>
                <Calendar size={15} /> Confirm Appointment
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
