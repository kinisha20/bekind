"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState, useEffect } from "react";
import { Menu, X, LogOut, User } from "lucide-react";
import { useSimpleAuth } from "@/store/simpleAuth";

// ── BeKind Logo: pure SVG — no font dot tricks, leaf IS the i-dot ────────────
export function BeKindLogo({ dark = false }: { dark?: boolean }) {
  const textColor = dark ? "#FFFFFF" : "#1B4332";
  const leafColor = dark ? "#52B788" : "#2D6A4F";

  // All measurements are in SVG user units tuned for a 28px-tall logo
  // The SVG coordinate system: x grows right, y grows down
  // Font: we embed text as SVG <text> for beK and nd
  // The "i" stem is drawn as a rounded rect — NO dot
  // The leaf replaces the dot, centred above the stem

  return (
    <svg
      width="108"
      height="34"
      viewBox="0 0 108 34"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-label="beKind"
      style={{ display: "inline-block", verticalAlign: "middle" }}
    >
      {/* "beK" text */}
      <text
        x="0"
        y="27"
        fontFamily="Georgia, 'Times New Roman', serif"
        fontWeight="700"
        fontSize="28"
        fill={textColor}
        letterSpacing="-0.3"
      >
        beK
      </text>

      {/* "i" stem — hand-drawn, NO dot (starts at x≈56, stem base y=27, top y=11) */}
      <rect
        x="56.5"
        y="11"
        width="3.2"
        height="16"
        rx="1.5"
        fill={textColor}
      />

      {/* Leaf replacing the i-dot — centred on x=58.1, leaf bottom at y=9 */}
      {/* Teardrop / leaf shape pointing upward */}
      <path
        d="M58.1 1 C54.5 1 52 4 52 6.8 C52 9.8 55 11.2 58.1 11.2 C61.2 11.2 64.2 9.8 64.2 6.8 C64.2 4 61.7 1 58.1 1 Z"
        fill={leafColor}
      />
      {/* Leaf centre vein */}
      <line
        x1="58.1" y1="3"
        x2="58.1" y2="10"
        stroke="rgba(255,255,255,0.45)"
        strokeWidth="0.8"
        strokeLinecap="round"
      />

      {/* "nd" text — starts after the "i" stem (x≈61) */}
      <text
        x="61.5"
        y="27"
        fontFamily="Georgia, 'Times New Roman', serif"
        fontWeight="700"
        fontSize="28"
        fill={textColor}
        letterSpacing="-0.3"
      >
        nd
      </text>
    </svg>
  );
}

const NAV_LINKS = [
  { href: "/",          label: "Home" },
  { href: "/hospitals", label: "Find Hospitals" },
  { href: "/doctors",   label: "Doctors" },
  { href: "/services",  label: "Services" },
  { href: "/bookings",  label: "Book" },
];

export function Navbar() {
  const pathname    = usePathname();
  const router      = useRouter();
  const [menuOpen,  setMenuOpen]  = useState(false);
  const [scrolled,  setScrolled]  = useState(false);
  const [userMenu,  setUserMenu]  = useState(false);
  const { isLoggedIn, userName, userEmail, logout } = useSimpleAuth();

  useEffect(() => {
    const fn = () => setScrolled(window.scrollY > 4);
    window.addEventListener("scroll", fn, { passive: true });
    return () => window.removeEventListener("scroll", fn);
  }, []);

  const handleLogout = () => {
    logout();
    setUserMenu(false);
    router.push("/auth/login");
  };

  const initials = userName
    ? userName.split(" ").map((n) => n[0]).join("").toUpperCase().slice(0, 2)
    : userEmail?.charAt(0)?.toUpperCase() || "U";

  return (
    <header style={{
      position: "sticky", top: 0, zIndex: 50,
      background: "#FFFFFF",
      boxShadow: scrolled ? "0 1px 8px rgba(0,0,0,0.08)" : "0 1px 0 #C6F6D5",
      transition: "box-shadow 0.2s",
    }}>
      <div style={{ maxWidth: 1280, margin: "0 auto", padding: "0 24px", height: 64, display: "flex", alignItems: "center", justifyContent: "space-between", gap: 24 }}>

        {/* Logo */}
        <Link href="/" style={{ textDecoration: "none" }}>
          <BeKindLogo />
        </Link>

        {/* Desktop nav */}
        <nav style={{ display: "flex", alignItems: "center", gap: 4, flex: 1, justifyContent: "center" }}>
          {NAV_LINKS.map((link) => {
            const active = pathname === link.href || (link.href !== "/" && pathname?.startsWith(link.href));
            return (
              <Link key={link.href} href={link.href} style={{
                fontFamily: "'DM Sans', sans-serif", fontSize: 15, fontWeight: 500,
                color: active ? "#1B4332" : "#1A1A1A",
                textDecoration: "none", padding: "6px 14px", borderRadius: 20,
                background: active ? "#D8F3DC" : "transparent",
                transition: "all 0.18s",
              }}>
                {link.label}
              </Link>
            );
          })}
        </nav>

        {/* Right — auth buttons */}
        <div style={{ display: "flex", alignItems: "center", gap: 10, flexShrink: 0 }}>
          {isLoggedIn ? (
            <div style={{ position: "relative" }}>
              <button onClick={() => setUserMenu(!userMenu)}
                style={{ display: "flex", alignItems: "center", gap: 8, padding: "6px 14px 6px 8px", borderRadius: 24, border: "1.5px solid #C6F6D5", background: "#FFFFFF", cursor: "pointer", transition: "all 0.18s" }}
                onMouseEnter={(e) => e.currentTarget.style.borderColor = "#1B4332"}
                onMouseLeave={(e) => e.currentTarget.style.borderColor = "#C6F6D5"}
              >
                <div style={{ width: 30, height: 30, borderRadius: "50%", background: "#1B4332", display: "flex", alignItems: "center", justifyContent: "center", fontFamily: "'DM Sans',sans-serif", fontSize: 12, fontWeight: 700, color: "#FFFFFF" }}>
                  {initials}
                </div>
                <span style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 14, fontWeight: 500, color: "#1A1A1A", maxWidth: 100, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                  {userName || userEmail || "Account"}
                </span>
              </button>

              {userMenu && (
                <div style={{ position: "absolute", right: 0, top: "calc(100% + 8px)", background: "#FFFFFF", borderRadius: 12, border: "1px solid #C6F6D5", boxShadow: "0 8px 32px rgba(0,0,0,0.1)", minWidth: 200, overflow: "hidden", zIndex: 100 }}>
                  <div style={{ padding: "14px 16px", borderBottom: "1px solid #F0FFF4" }}>
                    <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 11, fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.06em", color: "#718096", marginBottom: 4 }}>Signed in as</div>
                    <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 14, fontWeight: 600, color: "#1A1A1A" }}>{userName}</div>
                    <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, color: "#718096" }}>{userEmail}</div>
                  </div>
                  {[
                    { href: "/bookings", icon: <User size={13}/>, label: "My Bookings" },
                  ].map((item) => (
                    <Link key={item.href} href={item.href}
                      style={{ display: "flex", alignItems: "center", gap: 10, padding: "12px 16px", fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#1A1A1A", textDecoration: "none", transition: "background 0.15s" }}
                      onClick={() => setUserMenu(false)}
                      onMouseEnter={(e) => e.currentTarget.style.background = "#F0FFF4"}
                      onMouseLeave={(e) => e.currentTarget.style.background = "transparent"}
                    >
                      <span style={{ color: "#718096" }}>{item.icon}</span> {item.label}
                    </Link>
                  ))}
                  <div style={{ borderTop: "1px solid #F0FFF4" }}>
                    <button onClick={handleLogout}
                      style={{ display: "flex", alignItems: "center", gap: 10, padding: "12px 16px", width: "100%", fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#E53E3E", background: "none", border: "none", cursor: "pointer", transition: "background 0.15s", textAlign: "left" }}
                      onMouseEnter={(e) => e.currentTarget.style.background = "#FFF5F5"}
                      onMouseLeave={(e) => e.currentTarget.style.background = "transparent"}
                    >
                      <LogOut size={13} /> Sign Out
                    </button>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <>
              <Link href="/auth/login" className="btn-outline" style={{ padding: "8px 20px", fontSize: 14 }}>Login</Link>
              <Link href="/auth/login" className="btn-primary" style={{ padding: "8px 20px", fontSize: 14 }}>Sign Up</Link>
            </>
          )}

          <button onClick={() => setMenuOpen(!menuOpen)}
            style={{ display: "none", padding: 8, borderRadius: 8, border: "none", background: "transparent", cursor: "pointer" }}
            className="lg:hidden block"
          >
            {menuOpen ? <X size={22} /> : <Menu size={22} />}
          </button>
        </div>
      </div>

      {/* Mobile menu */}
      {menuOpen && (
        <div style={{ background: "#FFFFFF", borderTop: "1px solid #C6F6D5", padding: "16px 24px 24px" }}>
          {NAV_LINKS.map((link) => (
            <Link key={link.href} href={link.href}
              style={{ display: "block", padding: "12px 16px", fontFamily: "'DM Sans',sans-serif", fontSize: 16, color: "#1A1A1A", textDecoration: "none", borderRadius: 8, marginBottom: 2 }}
              onClick={() => setMenuOpen(false)}
            >
              {link.label}
            </Link>
          ))}
        </div>
      )}
    </header>
  );
}
