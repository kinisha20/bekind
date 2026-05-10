import type { Metadata } from "next";
import "./globals.css";
import { Navbar } from "@/components/layout/Navbar";
import { Footer } from "@/components/layout/Footer";
import { Toaster } from "react-hot-toast";
import { AuthGuard } from "@/components/auth/AuthGuard";

export const metadata: Metadata = {
  title: "BeKind — Compare Hospital Prices in Delhi NCR",
  description:
    "Find nearby hospitals, compare MRI/CT/X-ray pricing, book appointments, and access emergency services across Delhi NCR.",
  keywords: "hospital, healthcare, MRI, CT scan, doctor, appointment, Delhi NCR, price comparison",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body style={{ minHeight: "100vh", display: "flex", flexDirection: "column", fontFamily: "'DM Sans', system-ui, sans-serif", background: "#F0FFF4" }}>
        <Navbar />
        <AuthGuard>
          <main style={{ flex: 1 }}>{children}</main>
        </AuthGuard>
        <Footer />
        <Toaster
          position="top-right"
          toastOptions={{
            duration: 4000,
            style: { fontFamily: "'DM Sans', sans-serif", borderRadius: "12px", border: "1px solid #C6F6D5" },
            success: { iconTheme: { primary: "#1B4332", secondary: "#D8F3DC" } },
          }}
        />
      </body>
    </html>
  );
}
