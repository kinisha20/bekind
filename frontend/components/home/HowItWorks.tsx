import Link from "next/link";
import { ArrowRight, CheckCircle } from "lucide-react";

const STEPS = [
  { num: "01", title: "Search & Filter", desc: "Enter your location and the service you need. Filter by price, rating, distance, and hospital type.", icon: "🔍" },
  { num: "02", title: "Compare Prices", desc: "See real-time pricing from verified hospitals side by side. No hidden costs — full transparency.", icon: "📊" },
  { num: "03", title: "Book a Slot", desc: "Choose a doctor, pick an available time slot, and confirm your appointment in seconds.", icon: "📅" },
  { num: "04", title: "Pay & Get Receipt", desc: "Pay securely via UPI/card and receive an itemized digital receipt with GST breakdown.", icon: "✅" },
];

export function HowItWorks() {
  return (
    <section className="py-20 bg-surface-soft">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center mb-14">
          <h2 className="section-title mb-4">How BeKind Works</h2>
          <p className="section-subtitle max-w-2xl mx-auto">
            From discovery to booking in under 2 minutes — healthcare made effortless.
          </p>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-6">
          {STEPS.map((step, i) => (
            <div key={step.num} className="relative group">
              {i < STEPS.length - 1 && (
                <div className="hidden lg:block absolute top-10 left-full w-full h-0.5 bg-gradient-to-r from-primary-pale to-transparent z-0 -translate-y-1/2" style={{ width: "calc(100% - 2rem)", left: "calc(50% + 2rem)" }} />
              )}
              <div className="card p-6 text-center hover:shadow-float transition-all duration-300 hover:-translate-y-1 relative z-10">
                <div className="text-4xl mb-4">{step.icon}</div>
                <div className="text-xs font-bold text-primary/40 uppercase tracking-widest mb-2">{step.num}</div>
                <h3 className="text-lg font-semibold text-gray-900 mb-2">{step.title}</h3>
                <p className="text-sm text-gray-500 leading-relaxed">{step.desc}</p>
              </div>
            </div>
          ))}
        </div>

        <div className="mt-12 text-center">
          <Link href="/hospitals" className="btn-primary">
            Find Hospitals Near You <ArrowRight size={16} />
          </Link>
        </div>
      </div>
    </section>
  );
}

const FEATURES = [
  "Real-time price comparison across all hospitals",
  "Only verified, NABL-accredited facilities listed",
  "Append-only price history — see trends over time",
  "Atomic slot reservation — zero double-bookings",
  "GST-itemized digital receipts for every booking",
  "DPDP Act 2023 compliant — your data is protected",
];

export function TrustFeatures() {
  return (
    <section className="py-20 bg-primary-dark text-white">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid lg:grid-cols-2 gap-12 items-center">
        <div>
          <h2 className="text-3xl md:text-4xl font-serif font-bold mb-6 leading-tight">
            Why patients and hospitals<br />
            <span className="text-primary-light">trust BeKind</span>
          </h2>
          <p className="text-primary-light/70 text-base leading-relaxed mb-8">
            Built for the Indian healthcare market with compliance, transparency, and patient safety at the core.
          </p>
          <Link href="/about" className="btn-outline border-primary-light text-primary-light hover:bg-primary-light hover:text-primary-dark">
            Learn More About Us
          </Link>
        </div>
        <div className="grid sm:grid-cols-2 gap-4">
          {FEATURES.map((f) => (
            <div key={f} className="flex items-start gap-3 p-4 rounded-xl bg-white/5 hover:bg-white/10 transition-colors">
              <CheckCircle size={18} className="text-primary-light shrink-0 mt-0.5" />
              <span className="text-sm text-primary-light/80 leading-snug">{f}</span>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
