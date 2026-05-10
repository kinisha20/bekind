"use client";
import { useState, useEffect } from "react";
import { X, Tag, CheckCircle } from "lucide-react";

interface DiscountPopupProps {
  originalTotal: number;
  onApply: (discountedTotal: number, code: string, saving: number) => void;
  onClose: () => void;
}

const FIRST_CODE = "FIRSTCARE";
const DISCOUNT_PCT = 15;

export function FirstTimeDiscountPopup({ originalTotal, onApply, onClose }: DiscountPopupProps) {
  const [applied, setApplied] = useState(false);

  const saving          = Math.round(originalTotal * DISCOUNT_PCT / 100);
  const discountedTotal = originalTotal - saving;

  const handleApply = () => {
    setApplied(true);
    setTimeout(() => {
      onApply(discountedTotal, FIRST_CODE, saving);
      // Mark used so popup never shows again
      localStorage.setItem("bekind-discount-used", "1");
    }, 1000);
  };

  return (
    <div style={{ position:"fixed", inset:0, background:"rgba(0,0,0,0.5)", zIndex:1000, display:"flex", alignItems:"center", justifyContent:"center", padding:24 }}
      onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}
    >
      <div className="card" style={{ maxWidth:420, width:"100%", overflow:"visible", position:"relative" }}>
        {/* Top banner */}
        <div style={{ background:"#1B4332", borderRadius:"14px 14px 0 0", padding:"28px 28px 20px", textAlign:"center" }}>
          <div style={{ width:56, height:56, borderRadius:"50%", background:"#D8F3DC", display:"flex", alignItems:"center", justifyContent:"center", margin:"0 auto 14px" }}>
            <Tag size={26} style={{ color:"#1B4332" }} />
          </div>
          <h2 style={{ fontFamily:"'Playfair Display',serif", fontSize:22, fontWeight:700, color:"#FFFFFF", marginBottom:8 }}>
            Welcome to BeKind!
          </h2>
          <p style={{ fontFamily:"'DM Sans',sans-serif", fontSize:14, color:"#B7E4C7", lineHeight:1.5 }}>
            As a first-time user, enjoy <strong style={{ color:"#52B788", fontSize:18 }}>{DISCOUNT_PCT}% off</strong> your first booking.
          </p>
        </div>

        {/* Body */}
        <div style={{ padding:"24px 28px 28px" }}>
          {/* Code box */}
          <div style={{ background:"#F0FFF4", border:"2px dashed #52B788", borderRadius:10, padding:"14px 20px", textAlign:"center", marginBottom:20 }}>
            <div style={{ fontFamily:"'DM Sans',sans-serif", fontSize:11, fontWeight:600, textTransform:"uppercase", letterSpacing:"0.08em", color:"#718096", marginBottom:6 }}>Your discount code</div>
            <div style={{ fontFamily:"'JetBrains Mono',monospace", fontSize:24, fontWeight:700, color:"#1B4332", letterSpacing:"0.12em" }}>{FIRST_CODE}</div>
          </div>

          {/* Savings breakdown */}
          <div style={{ display:"flex", justifyContent:"space-between", marginBottom:10, fontFamily:"'DM Sans',sans-serif" }}>
            <span style={{ fontSize:14, color:"#718096" }}>Original total</span>
            <span style={{ fontSize:14, color:"#718096", textDecoration:"line-through" }}>₹{originalTotal.toLocaleString("en-IN")}</span>
          </div>
          <div style={{ display:"flex", justifyContent:"space-between", marginBottom:14, fontFamily:"'DM Sans',sans-serif" }}>
            <span style={{ fontSize:14, color:"#38A169", fontWeight:600 }}>First-time discount ({DISCOUNT_PCT}%)</span>
            <span style={{ fontSize:14, color:"#38A169", fontWeight:600 }}>− ₹{saving.toLocaleString("en-IN")}</span>
          </div>
          <div style={{ display:"flex", justifyContent:"space-between", padding:"12px 0", borderTop:"2px solid #C6F6D5", marginBottom:20 }}>
            <span style={{ fontFamily:"'DM Sans',sans-serif", fontSize:16, fontWeight:700, color:"#1A1A1A" }}>You pay</span>
            <span className="price" style={{ fontSize:24 }}>₹{discountedTotal.toLocaleString("en-IN")}</span>
          </div>

          {!applied ? (
            <button onClick={handleApply} className="btn-primary" style={{ width:"100%", height:48, fontSize:16 }}>
              Apply {DISCOUNT_PCT}% Discount
            </button>
          ) : (
            <div style={{ display:"flex", alignItems:"center", justifyContent:"center", gap:10, height:48, background:"#D8F3DC", borderRadius:8 }}>
              <CheckCircle size={20} style={{ color:"#1B4332" }} />
              <span style={{ fontFamily:"'DM Sans',sans-serif", fontSize:15, fontWeight:700, color:"#1B4332" }}>Discount applied!</span>
            </div>
          )}

          <button onClick={onClose} style={{ width:"100%", marginTop:12, background:"none", border:"none", cursor:"pointer", fontFamily:"'DM Sans',sans-serif", fontSize:14, color:"#718096" }}>
            No thanks, pay full price
          </button>
        </div>

        {/* Close X */}
        <button onClick={onClose} style={{ position:"absolute", top:12, right:12, background:"rgba(255,255,255,0.15)", border:"none", borderRadius:"50%", width:28, height:28, display:"flex", alignItems:"center", justifyContent:"center", cursor:"pointer", color:"#FFFFFF" }}>
          <X size={14} />
        </button>
      </div>
    </div>
  );
}

// Hook to check if user is first-time
export function useIsFirstTimeUser(): boolean {
  const [isFirst, setIsFirst] = useState(false);
  useEffect(() => {
    const used = localStorage.getItem("bekind-discount-used");
    setIsFirst(!used);
  }, []);
  return isFirst;
}
