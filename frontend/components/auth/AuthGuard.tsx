"use client";
import { useEffect } from "react";
import { useRouter, usePathname } from "next/navigation";
import { useSimpleAuth } from "@/store/simpleAuth";

// Pages that do NOT require login
const PUBLIC_PATHS = ["/", "/auth/login", "/emergency"];

export function AuthGuard({ children }: { children: React.ReactNode }) {
  const { isLoggedIn } = useSimpleAuth();
  const router   = useRouter();
  const pathname = usePathname();

  const isPublic = PUBLIC_PATHS.some((p) => pathname === p || pathname?.startsWith(p + "?"));

  useEffect(() => {
    if (!isLoggedIn && !isPublic) {
      router.replace(`/auth/login?redirect=${encodeURIComponent(pathname || "/")}`);
    }
  }, [isLoggedIn, isPublic, pathname, router]);

  // On protected pages while logged out → blank (redirect happening)
  if (!isLoggedIn && !isPublic) {
    return (
      <div style={{ minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center", background: "#F0FFF4" }}>
        <div style={{ textAlign: "center" }}>
          <div style={{ fontFamily: "'Playfair Display',serif", fontSize: 24, fontWeight: 700, color: "#1B4332", marginBottom: 8 }}>
            Please sign in to continue
          </div>
          <div style={{ fontFamily: "'DM Sans',sans-serif", fontSize: 15, color: "#718096" }}>Redirecting to login…</div>
        </div>
      </div>
    );
  }

  return <>{children}</>;
}
