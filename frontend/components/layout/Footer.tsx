"use client";
import Link from "next/link";

function Logo() {
  return (
    <span style={{ fontFamily: "'Playfair Display', Georgia, serif", fontWeight: 700, fontSize: 22, color: "#FFFFFF", letterSpacing: "-0.01em" }}>
      beK
      <svg width="10" height="12" viewBox="0 0 11 14" fill="none" style={{ display: "inline-block", marginBottom: 2 }}>
        <path d="M5.5 0.5 C3 0.5 1 3.5 2.5 6.5 C4 7 5.5 5.5 5.5 5.5" fill="#52B788" />
        <path d="M5.5 0.5 C8 0.5 10 3.5 8.5 6.5 C7 7 5.5 5.5 5.5 5.5" fill="#B7E4C7" />
        <line x1="5.5" y1="5.5" x2="5.5" y2="13.5" stroke="#B7E4C7" strokeWidth="1.1" strokeLinecap="round" />
      </svg>
      nd
    </span>
  );
}

const COL_LINKS = {
  "Quick Links": [
    { label: "Home",           href: "/" },
    { label: "Find Hospitals", href: "/hospitals" },
    { label: "Doctors",        href: "/doctors" },
    { label: "Services",       href: "/services" },
    { label: "Book",           href: "/bookings" },
  ],
  "Services": [
    { label: "MRI Scan",     href: "/services" },
    { label: "CT Scan",      href: "/services" },
    { label: "X-Ray",        href: "/services" },
    { label: "Consultation", href: "/services" },
    { label: "Lab Tests",    href: "/services" },
  ],
};

export function Footer() {
  return (
    <footer style={{ background: "#1B4332", color: "#FFFFFF" }}>
      <div style={{ maxWidth: 1280, margin: "0 auto", padding: "72px 24px 0" }}>
        <div style={{ display: "grid", gridTemplateColumns: "2fr 1fr 1fr 1.5fr", gap: 48 }}>

          {/* Brand col */}
          <div>
            <Link href="/" style={{ textDecoration: "none" }}><Logo /></Link>
            <p style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#B7E4C7", lineHeight: 1.7, marginTop: 16, maxWidth: 260 }}>
              Connecting patients with quality care across India. Transparent pricing, verified hospitals, hassle-free booking.
            </p>
            <div style={{ display: "flex", gap: 12, marginTop: 24 }}>
              {["facebook", "twitter", "instagram", "linkedin"].map((s) => (
                <a key={s} href="#" aria-label={s} style={{ width: 36, height: 36, borderRadius: "50%", border: "1px solid rgba(255,255,255,0.2)", display: "flex", alignItems: "center", justifyContent: "center", color: "#B7E4C7", transition: "all 0.2s" }}
                  onMouseEnter={(e) => e.currentTarget.style.background = "rgba(255,255,255,0.1)"}
                  onMouseLeave={(e) => e.currentTarget.style.background = "transparent"}
                >
                  <svg width="14" height="14" fill="currentColor" viewBox="0 0 24 24">
                    <circle cx="12" cy="12" r="10" fill="none" stroke="currentColor" strokeWidth="1.5" />
                  </svg>
                </a>
              ))}
            </div>
          </div>

          {/* Link columns */}
          {Object.entries(COL_LINKS).map(([title, links]) => (
            <div key={title}>
              <h3 style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.08em", color: "#52B788", marginBottom: 20 }}>
                {title}
              </h3>
              <ul style={{ listStyle: "none", padding: 0, margin: 0, display: "flex", flexDirection: "column", gap: 12 }}>
                {links.map((link) => (
                  <li key={link.label}>
                    <Link href={link.href} style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#B7E4C7", textDecoration: "none", opacity: 0.8, transition: "opacity 0.2s" }}
                      onMouseEnter={(e) => e.currentTarget.style.opacity = "1"}
                      onMouseLeave={(e) => e.currentTarget.style.opacity = "0.8"}
                    >
                      {link.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}

          {/* Contact col */}
          <div>
            <h3 style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.08em", color: "#52B788", marginBottom: 20 }}>
              Send us a suggestion
            </h3>
            <input type="email" placeholder="Your email address" style={{ width: "100%", padding: "10px 14px", background: "transparent", border: "1px solid rgba(255,255,255,0.25)", borderRadius: 8, color: "#FFFFFF", fontFamily: "'DM Sans',sans-serif", fontSize: 14, outline: "none", marginBottom: 10 }} />
            <textarea placeholder="Your suggestion..." rows={3} style={{ width: "100%", padding: "10px 14px", background: "transparent", border: "1px solid rgba(255,255,255,0.25)", borderRadius: 8, color: "#FFFFFF", fontFamily: "'DM Sans',sans-serif", fontSize: 14, outline: "none", resize: "none", marginBottom: 12 }} />
            <button className="btn-outline" style={{ color: "#FFFFFF", borderColor: "#FFFFFF", fontSize: 13, padding: "8px 18px", width: "100%" }}>
              Send suggestion
            </button>
            <div style={{ marginTop: 24, display: "flex", flexDirection: "column", gap: 8, fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#B7E4C7", opacity: 0.7 }}>
              <span>Greater Noida, Uttar Pradesh, India</span>
              <span>+91 1800-BEKIND</span>
              <span>support@bekind.health</span>
            </div>
          </div>
        </div>

        <div style={{ marginTop: 56, borderTop: "1px solid rgba(255,255,255,0.1)", padding: "24px 0", textAlign: "center", fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#B7E4C7", opacity: 0.5 }}>
          © BeKind 2026. All Rights Reserved. — Built for transparent healthcare in India.
        </div>
      </div>
    </footer>
  );
}
