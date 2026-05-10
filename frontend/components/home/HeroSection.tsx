"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Search, ArrowRight, MapPin, TrendingDown, CheckCircle, Clock, Shield } from "lucide-react";

const QUICK = ["MRI Scan", "Blood Test", "CT Scan", "Cardiologist", "X-Ray", "Ultrasound"];

const STATS = [
  { value: "500+",   label: "Hospitals Listed" },
  { value: "2,000+", label: "Verified Doctors" },
  { value: "₹50Cr+", label: "Patient Savings" },
  { value: "4.8/5",  label: "Average Rating" },
];

const HOW = [
  {
    n: "01", title: "Search & Filter",
    body: "Enter your location and service. Filter by price, rating, distance.",
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/>
      </svg>
    ),
  },
  {
    n: "02", title: "Compare Prices",
    body: "See real-time pricing from verified hospitals side by side.",
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/>
        <line x1="6" y1="20" x2="6" y2="14"/><line x1="2" y1="20" x2="22" y2="20"/>
      </svg>
    ),
  },
  {
    n: "03", title: "Book a Slot",
    body: "Choose a doctor, pick an available time slot, and confirm instantly.",
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/>
        <line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>
      </svg>
    ),
  },
  {
    n: "04", title: "Pay & Get Receipt",
    body: "Pay via UPI or card. Receive a GST-itemized digital receipt.",
    icon: (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <polyline points="20 6 9 17 4 12"/>
      </svg>
    ),
  },
];

export function HeroSection() {
  const [query, setQuery] = useState("");
  const router = useRouter();

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim()) router.push(`/search?q=${encodeURIComponent(query.trim())}`);
  };

  return (
    <>
      {/* ── HERO ── */}
      <section className="relative overflow-hidden bg-white">
        {/* Subtle background */}
        <div
          style={{
            position: "absolute", inset: 0,
            background: "radial-gradient(ellipse 80% 60% at 70% 30%, #D8F3DC22 0%, transparent 70%)",
            pointerEvents: "none",
          }}
        />
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-20 pb-24 grid lg:grid-cols-2 gap-14 items-center">

          {/* Left */}
          <div className="animate-fade-in-up">
            <div
              className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full border text-[13px] font-medium mb-8"
              style={{ borderColor: "#52B788", color: "#2D6A4F", background: "#F0FFF4" }}
            >
              <span
                className="w-1.5 h-1.5 rounded-full animate-pulse-soft"
                style={{ background: "#2D6A4F" }}
              />
              Delhi NCR&apos;s most transparent healthcare platform
            </div>

            <h1
              className="font-serif font-bold leading-[1.1] mb-6"
              style={{ fontSize: "clamp(2.4rem, 5vw, 3.5rem)", color: "#111827" }}
            >
              Compare{" "}
              <span className="gradient-text">Hospital Prices</span>
              <br />in Delhi NCR
            </h1>

            <p className="text-[17px] text-gray-500 leading-relaxed mb-8 max-w-lg">
              Find verified hospitals, compare MRI&nbsp;/ CT scan&nbsp;/ blood test pricing, and book doctor appointments — all in one place.
            </p>

            {/* Search bar */}
            <form onSubmit={handleSearch} className="flex gap-3 mb-5 max-w-xl">
              <div className="relative flex-1">
                <Search size={16} className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none" />
                <input
                  type="text"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="Search hospitals, doctors, services..."
                  className="input pl-11 h-13"
                  style={{ height: 52 }}
                />
              </div>
              <button type="submit" className="btn-primary px-6 whitespace-nowrap" style={{ height: 52 }}>
                Search
              </button>
            </form>

            {/* Quick links */}
            <div className="flex flex-wrap gap-2">
              {QUICK.map((q) => (
                <button
                  key={q}
                  onClick={() => router.push(`/search?q=${encodeURIComponent(q)}`)}
                  className="text-[13px] px-3.5 py-1.5 rounded-full border border-gray-200 text-gray-500 hover:border-[#2D6A4F] hover:text-[#2D6A4F] hover:bg-[#F0FFF4] transition-all duration-150"
                >
                  {q}
                </button>
              ))}
            </div>

            {/* Trust signals */}
            <div className="flex items-center gap-5 mt-8 text-[13px] text-gray-400">
              <div className="flex items-center gap-1.5">
                <Shield size={13} className="text-[#40916C]" />
                Verified hospitals only
              </div>
              <div className="flex items-center gap-1.5">
                <CheckCircle size={13} className="text-[#40916C]" />
                DPDP Act compliant
              </div>
              <div className="flex items-center gap-1.5">
                <Clock size={13} className="text-[#40916C]" />
                Real-time pricing
              </div>
            </div>
          </div>

          {/* Right — Stats + Map placeholder */}
          <div className="animate-fade-in-up delay-200 space-y-5">
            {/* Stats grid */}
            <div className="grid grid-cols-2 gap-4">
              {STATS.map((s) => (
                <div key={s.label} className="card p-6 text-center hover:shadow-float transition-all duration-300 hover:-translate-y-1">
                  <div
                    className="text-3xl font-bold mb-1 font-serif"
                    style={{ color: "#1B4332" }}
                  >
                    {s.value}
                  </div>
                  <div className="text-[13px] text-gray-500">{s.label}</div>
                </div>
              ))}
            </div>

            {/* Category quick nav */}
            <div className="card p-5">
              <p className="text-[11px] font-semibold text-gray-400 uppercase tracking-widest mb-4">Browse by Category</p>
              <div className="grid grid-cols-2 gap-2">
                {[
                  { slug: "imaging",      label: "Imaging",      sub: "MRI, CT, X-Ray",         color: "#EFF6FF", text: "#1D4ED8" },
                  { slug: "lab",          label: "Lab Tests",    sub: "Blood, Pathology",        color: "#FFFBEB", text: "#B45309" },
                  { slug: "consultation", label: "Consultation", sub: "Specialists, GP",         color: "#FAF5FF", text: "#7C3AED" },
                  { slug: "procedure",    label: "Procedures",   sub: "ECG, Endoscopy",          color: "#F0FFF4", text: "#15803D" },
                ].map((cat) => (
                  <Link
                    key={cat.slug}
                    href={`/services?category=${cat.slug}`}
                    style={{ background: cat.color, color: cat.text }}
                    className="flex flex-col gap-0.5 p-3.5 rounded-xl hover:brightness-95 transition-all duration-150"
                  >
                    <span className="text-sm font-semibold">{cat.label}</span>
                    <span className="text-[12px] opacity-70">{cat.sub}</span>
                  </Link>
                ))}
              </div>
            </div>

            <div
              className="flex items-center gap-2 px-4 py-3 rounded-xl text-[13px] text-gray-500"
              style={{ background: "#F8FBF9" }}
            >
              <MapPin size={13} className="text-[#2D6A4F] shrink-0" />
              Serving{" "}
              <span className="font-semibold text-[#2D6A4F] ml-1">
                Delhi, Gurugram, Noida, Faridabad
              </span>{" "}
              &amp; more
            </div>
          </div>
        </div>
      </section>

      {/* ── HOW IT WORKS ── */}
      <section style={{ background: "#F8FBF9", padding: "80px 0" }}>
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-14">
            <h2 className="section-title mb-3">How BeKind Works</h2>
            <p className="section-subtitle max-w-xl mx-auto">
              From discovery to confirmed booking in under two minutes.
            </p>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {HOW.map((step) => (
              <div key={step.n} className="card p-7 hover:shadow-float transition-all duration-300 hover:-translate-y-1">
                <div
                  className="w-11 h-11 rounded-xl flex items-center justify-center mb-5"
                  style={{ background: "#D8F3DC", color: "#2D6A4F" }}
                >
                  {step.icon}
                </div>
                <div className="text-[11px] font-bold text-gray-300 uppercase tracking-widest mb-2">{step.n}</div>
                <h3 className="text-base font-semibold text-gray-900 mb-2">{step.title}</h3>
                <p className="text-sm text-gray-500 leading-relaxed">{step.body}</p>
              </div>
            ))}
          </div>

          <div className="mt-12 text-center">
            <Link href="/hospitals" className="btn-primary">
              Find Hospitals Near You
              <ArrowRight size={15} />
            </Link>
          </div>
        </div>
      </section>

      {/* ── TRUST STRIP ── */}
      <section style={{ background: "#1B4332", padding: "72px 0" }}>
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid lg:grid-cols-2 gap-14 items-center">
          <div>
            <h2
              className="font-serif font-bold text-white leading-tight mb-5"
              style={{ fontSize: "clamp(1.8rem, 3vw, 2.5rem)" }}
            >
              Built on{" "}
              <span style={{ color: "#52B788" }}>transparency</span>
              <br />and patient trust
            </h2>
            <p style={{ color: "#B7E4C7", fontSize: 16, lineHeight: 1.75 }} className="mb-8 max-w-sm">
              BeKind is designed for the Indian healthcare market with price fairness, compliance, and patient safety at its core.
            </p>
            <Link
              href="/about"
              className="inline-flex items-center gap-2 border-2 px-6 py-3 rounded-xl text-sm font-semibold transition-all hover:bg-white/10"
              style={{ borderColor: "#52B788", color: "#52B788" }}
            >
              About BeKind <ArrowRight size={14} />
            </Link>
          </div>
          <div className="grid sm:grid-cols-2 gap-4">
            {[
              "Real-time price comparison across all hospitals",
              "Only verified, NABL-accredited facilities",
              "Append-only price history — track trends over time",
              "Atomic slot reservation — zero double-bookings",
              "GST-itemized digital receipts for every booking",
              "DPDP Act 2023 compliant — your data is protected",
            ].map((f) => (
              <div
                key={f}
                className="flex items-start gap-3 p-4 rounded-xl transition-colors"
                style={{ background: "rgba(255,255,255,0.05)" }}
              >
                <CheckCircle size={16} style={{ color: "#52B788", marginTop: 1, flexShrink: 0 }} />
                <span className="text-sm leading-snug" style={{ color: "#B7E4C7" }}>{f}</span>
              </div>
            ))}
          </div>
        </div>
      </section>
    </>
  );
}
