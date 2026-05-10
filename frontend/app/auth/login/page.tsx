"use client";
import { useState, useEffect, Suspense } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Eye, EyeOff, CheckCircle, ArrowRight } from "lucide-react";
import { useSimpleAuth } from "@/store/simpleAuth";

function LeafIcon() {
  return (
    <svg width="9" height="13" viewBox="0 0 9 13" fill="none" xmlns="http://www.w3.org/2000/svg"
      style={{ display: "inline-block", verticalAlign: "text-top", marginLeft: 1, marginRight: 1 }}>
      <path d="M4.5 0.5 C2.2 0.5 0.5 2.5 0.5 4.5 C0.5 6.8 2.5 8.2 4.5 8.2 C6.5 8.2 8.5 6.8 8.5 4.5 C8.5 2.5 6.8 0.5 4.5 0.5Z" fill="#2D6A4F" />
      <line x1="4.5" y1="8" x2="4.5" y2="12.5" stroke="#2D6A4F" strokeWidth="1.2" strokeLinecap="round" />
    </svg>
  );
}

function Logo() {
  return (
    <span style={{ fontFamily: "'Playfair Display',serif", fontWeight: 700, fontSize: 28, color: "#1B4332", letterSpacing: "-0.01em", display: "inline-flex", alignItems: "center" }}>
      <span>beK</span>
      <span style={{ position: "relative", display: "inline-block" }}>
        <span style={{ fontFamily: "'Playfair Display',serif" }}>ı</span>
        <span style={{ position: "absolute", top: -8, left: "50%", transform: "translateX(-50%)" }}><LeafIcon /></span>
      </span>
      <span>nd</span>
    </span>
  );
}

function AuthContent() {
  const [tab,      setTab]      = useState<"login" | "signup">("login");
  const [showPass, setShowPass] = useState(false);
  const [name,     setName]     = useState("");
  const [email,    setEmail]    = useState("");
  const [password, setPassword] = useState("");
  const [confirm,  setConfirm]  = useState("");
  const [dob,      setDob]      = useState("");
  const [gender,   setGender]   = useState("");
  const [agree,    setAgree]    = useState(false);
  const [error,    setError]    = useState("");

  const { login, isLoggedIn }  = useSimpleAuth();
  const router                 = useRouter();
  const searchParams           = useSearchParams();
  const redirect               = searchParams?.get("redirect") || "/hospitals";

  // Already logged in → go to redirect target
  useEffect(() => {
    if (isLoggedIn) router.replace(redirect);
  }, [isLoggedIn, redirect, router]);

  const passStrength = password.length === 0 ? 0 : password.length < 6 ? 1 : password.length < 10 ? 2 : 3;
  const strengthColor = ["transparent","#E53E3E","#F59E0B","#38A169"][passStrength];
  const strengthLabel = ["","Weak","Fair","Strong"][passStrength];

  const handleLogin = (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (!email || !password) { setError("Please fill in all fields."); return; }
    if (!/\S+@\S+\.\S+/.test(email)) { setError("Please enter a valid email address."); return; }
    if (password.length < 6) { setError("Password must be at least 6 characters."); return; }
    login(email.split("@")[0], email);
    router.replace(redirect);
  };

  const handleSignup = (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (!name || !email || !password || !confirm) { setError("Please fill in all required fields."); return; }
    if (!/\S+@\S+\.\S+/.test(email)) { setError("Please enter a valid email address."); return; }
    if (password.length < 6) { setError("Password must be at least 6 characters."); return; }
    if (password !== confirm) { setError("Passwords do not match."); return; }
    if (!agree) { setError("Please accept the Terms and Privacy Policy."); return; }
    login(name, email);
    router.replace(redirect);
  };

  return (
    <div style={{ minHeight: "100vh", background: "#F0FFF4", display: "flex", alignItems: "center", justifyContent: "center", padding: 24 }}>
      <div style={{ width: "100%", maxWidth: 440 }}>
        {/* Protected page notice */}
        {redirect !== "/hospitals" && redirect !== "/" && (
          <div style={{ background: "#FFFBEB", border: "1px solid #FCD34D", borderRadius: 10, padding: "12px 16px", marginBottom: 20, fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#92400E" }}>
            Please sign in to access that page.
          </div>
        )}

        <div className="card" style={{ padding: "40px 36px" }}>
          {/* Logo */}
          <div style={{ display: "flex", justifyContent: "center", marginBottom: 32 }}>
            <Link href="/" style={{ textDecoration: "none" }}><Logo /></Link>
          </div>

          {/* Tab switcher */}
          <div style={{ display: "flex", background: "#F0FFF4", borderRadius: 10, padding: 4, marginBottom: 32 }}>
            {(["login","signup"] as const).map((t) => (
              <button key={t} onClick={() => { setTab(t); setError(""); }}
                style={{ flex: 1, padding: "9px 0", borderRadius: 8, border: "none", cursor: "pointer", fontFamily: "'DM Sans',sans-serif", fontSize: 15, fontWeight: 600, transition: "all 0.15s",
                  background: tab === t ? "#1B4332" : "transparent",
                  color: tab === t ? "#FFFFFF" : "#4A5568",
                }}
              >{t === "login" ? "Login" : "Sign Up"}</button>
            ))}
          </div>

          {error && (
            <div style={{ background: "#FFF5F5", border: "1px solid #FEB2B2", borderRadius: 8, padding: "10px 14px", marginBottom: 20, fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#C53030" }}>
              {error}
            </div>
          )}

          {/* ── LOGIN ── */}
          {tab === "login" && (
            <form onSubmit={handleLogin}>
              <h2 style={{ fontFamily: "'Playfair Display',serif", fontSize: 26, fontWeight: 700, color: "#1B4332", marginBottom: 6 }}>Welcome back</h2>
              <p style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#718096", marginBottom: 28 }}>Sign in to manage your appointments.</p>

              <div style={{ marginBottom: 16 }}>
                <label style={{ display: "block", fontFamily: "'DM Sans',sans-serif", fontSize: 13, fontWeight: 600, color: "#4A5568", marginBottom: 8 }}>Email Address</label>
                <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" className="input" style={{ height: 44 }} autoFocus />
              </div>

              <div style={{ marginBottom: 24, position: "relative" }}>
                <label style={{ display: "block", fontFamily: "'DM Sans',sans-serif", fontSize: 13, fontWeight: 600, color: "#4A5568", marginBottom: 8 }}>Password</label>
                <input type={showPass ? "text" : "password"} value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Your password" className="input" style={{ height: 44, paddingRight: 44 }} />
                <button type="button" onClick={() => setShowPass(!showPass)} style={{ position: "absolute", right: 14, top: 38, background: "none", border: "none", cursor: "pointer", color: "#A0AEC0" }}>
                  {showPass ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>

              <button type="submit" className="btn-primary" style={{ width: "100%", height: 48, fontSize: 16 }}>
                Login <ArrowRight size={16} />
              </button>

              <p style={{ textAlign: "center", marginTop: 20, fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#718096" }}>
                Don&apos;t have an account?{" "}
                <button type="button" onClick={() => { setTab("signup"); setError(""); }} style={{ background: "none", border: "none", cursor: "pointer", color: "#1B4332", fontWeight: 600 }}>Sign up free</button>
              </p>
            </form>
          )}

          {/* ── SIGN UP ── */}
          {tab === "signup" && (
            <form onSubmit={handleSignup}>
              <h2 style={{ fontFamily: "'Playfair Display',serif", fontSize: 26, fontWeight: 700, color: "#1B4332", marginBottom: 6 }}>Create account</h2>
              <p style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#718096", marginBottom: 28 }}>Start comparing hospital prices for free.</p>

              <div style={{ marginBottom: 14 }}>
                <label style={{ display: "block", fontFamily: "'DM Sans',sans-serif", fontSize: 13, fontWeight: 600, color: "#4A5568", marginBottom: 8 }}>Full Name <span style={{ color: "#E53E3E" }}>*</span></label>
                <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Your full name" className="input" style={{ height: 44 }} autoFocus />
              </div>
              <div style={{ marginBottom: 14 }}>
                <label style={{ display: "block", fontFamily: "'DM Sans',sans-serif", fontSize: 13, fontWeight: 600, color: "#4A5568", marginBottom: 8 }}>Email Address <span style={{ color: "#E53E3E" }}>*</span></label>
                <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" className="input" style={{ height: 44 }} />
              </div>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14, marginBottom: 14 }}>
                <div>
                  <label style={{ display: "block", fontFamily: "'DM Sans',sans-serif", fontSize: 13, fontWeight: 600, color: "#4A5568", marginBottom: 8 }}>Date of Birth</label>
                  <input type="date" value={dob} onChange={(e) => setDob(e.target.value)} className="input" style={{ height: 44 }} />
                </div>
                <div>
                  <label style={{ display: "block", fontFamily: "'DM Sans',sans-serif", fontSize: 13, fontWeight: 600, color: "#4A5568", marginBottom: 8 }}>Gender</label>
                  <select value={gender} onChange={(e) => setGender(e.target.value)} className="input" style={{ height: 44 }}>
                    <option value="">Select</option><option>Male</option><option>Female</option><option>Other</option>
                  </select>
                </div>
              </div>
              <div style={{ marginBottom: 6, position: "relative" }}>
                <label style={{ display: "block", fontFamily: "'DM Sans',sans-serif", fontSize: 13, fontWeight: 600, color: "#4A5568", marginBottom: 8 }}>Password <span style={{ color: "#E53E3E" }}>*</span></label>
                <input type={showPass ? "text" : "password"} value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Min. 6 characters" className="input" style={{ height: 44, paddingRight: 44 }} />
                <button type="button" onClick={() => setShowPass(!showPass)} style={{ position: "absolute", right: 14, top: 38, background: "none", border: "none", cursor: "pointer", color: "#A0AEC0" }}>
                  {showPass ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
              {password.length > 0 && (
                <div style={{ display: "flex", gap: 6, marginBottom: 14, alignItems: "center" }}>
                  {[1,2,3].map((i) => <div key={i} style={{ flex: 1, height: 4, borderRadius: 2, background: passStrength >= i ? strengthColor : "#E2E8F0", transition: "background 0.2s" }} />)}
                  <span style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 12, color: strengthColor, fontWeight: 600, minWidth: 40 }}>{strengthLabel}</span>
                </div>
              )}
              <div style={{ marginBottom: 20 }}>
                <label style={{ display: "block", fontFamily: "'DM Sans',sans-serif", fontSize: 13, fontWeight: 600, color: "#4A5568", marginBottom: 8 }}>Confirm Password <span style={{ color: "#E53E3E" }}>*</span></label>
                <input type="password" value={confirm} onChange={(e) => setConfirm(e.target.value)} placeholder="Repeat your password" className="input" style={{ height: 44, borderColor: confirm && confirm !== password ? "#E53E3E" : undefined }} />
              </div>
              <label style={{ display: "flex", gap: 10, alignItems: "flex-start", marginBottom: 24, cursor: "pointer" }}>
                <input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} style={{ marginTop: 2, accentColor: "#1B4332", width: 16, height: 16, flexShrink: 0 }} />
                <span style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#4A5568", lineHeight: 1.5 }}>
                  I agree to the <Link href="/terms" style={{ color: "#1B4332", fontWeight: 600 }}>Terms</Link> and <Link href="/privacy" style={{ color: "#1B4332", fontWeight: 600 }}>Privacy Policy</Link>
                </span>
              </label>
              <button type="submit" className="btn-primary" style={{ width: "100%", height: 48, fontSize: 16 }}>
                <CheckCircle size={16} /> Create Account
              </button>
              <p style={{ textAlign: "center", marginTop: 20, fontFamily: "'DM Sans',sans-serif", fontSize: 14, color: "#718096" }}>
                Already have an account?{" "}
                <button type="button" onClick={() => { setTab("login"); setError(""); }} style={{ background: "none", border: "none", cursor: "pointer", color: "#1B4332", fontWeight: 600 }}>Login</button>
              </p>
            </form>
          )}
        </div>

        <p style={{ textAlign: "center", marginTop: 16, fontFamily: "'DM Sans',sans-serif", fontSize: 13, color: "#A0AEC0" }}>
          Transparent healthcare. No hidden charges.
        </p>
      </div>
    </div>
  );
}

export default function AuthPage() {
  return (
    <Suspense fallback={<div style={{ minHeight: "100vh", background: "#F0FFF4" }} />}>
      <AuthContent />
    </Suspense>
  );
}
