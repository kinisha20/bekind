"use client";
import React from "react";
import Link from "next/link";

interface BeKindLogoProps {
  size?: "sm" | "md" | "lg";
  linkTo?: string;
  dark?: boolean;
}

export function BeKindLogo({ size = "md", linkTo = "/", dark = false }: BeKindLogoProps) {
  const textSize = size === "sm" ? 20 : size === "lg" ? 32 : 24;
  const leafW   = size === "sm" ? 9  : size === "lg" ? 15 : 12;
  const leafH   = size === "sm" ? 11 : size === "lg" ? 17 : 13;
  const color   = dark ? "#B7E4C7" : "#2D6A4F";
  const leafColor = "#52B788";

  const content = (
    <span
      style={{
        fontFamily: "'Playfair Display', Georgia, serif",
        fontWeight: 700,
        fontSize: textSize,
        color,
        display: "inline-flex",
        alignItems: "flex-end",
        gap: 0,
        letterSpacing: "-0.01em",
        lineHeight: 1,
      }}
    >
      <span>beK</span>
      {/* "i" with leaf SVG replacing the tittle */}
      <span style={{ position: "relative", display: "inline-block" }}>
        {/* Stem of i, no dot */}
        <span style={{ display: "inline-block", lineHeight: 1 }}>ı</span>
        {/* Leaf replacing dot */}
        <svg
          width={leafW}
          height={leafH}
          viewBox="0 0 12 14"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          style={{
            position: "absolute",
            bottom: "100%",
            left: "50%",
            transform: "translateX(-50%) translateY(3px)",
            display: "block",
          }}
        >
          {/* Left petal */}
          <path d="M6 1 C3 1 1 4 2.5 7 C4 7.5 6 6 6 6" fill={leafColor} />
          {/* Right petal */}
          <path d="M6 1 C9 1 11 4 9.5 7 C8 7.5 6 6 6 6" fill={color} />
          {/* Stem */}
          <path d="M6 6 L6 13" stroke={color} strokeWidth="1.2" strokeLinecap="round" />
        </svg>
      </span>
      <span>nd</span>
    </span>
  );

  if (!linkTo)
    return content;
  return (
    <Link href={linkTo} style={{ textDecoration: "none" }}>
      {content}
    </Link>
  );
}
