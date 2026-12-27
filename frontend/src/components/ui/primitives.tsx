import React from "react";
import { cn } from "@/lib/utils";

export function Button({
  className,
  variant = "primary",
  size = "md",
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "ghost" | "danger";
  size?: "sm" | "md";
}) {
  const variants = {
    primary:
      "bg-[#F0E8FF] text-[#190B2E] font-semibold shadow-[0_8px_24px_rgba(139,74,227,0.35)] hover:bg-white",
    secondary:
      "bg-white/[0.08] backdrop-blur-xl text-[#F0E8FF] border border-[#C2A4F4]/30 hover:bg-white/[0.14] hover:border-[#C2A4F4]/50",
    ghost:
      "bg-transparent text-[#C2A4F4] hover:bg-white/[0.08] hover:text-[#F0E8FF]",
    danger:
      "bg-red-500/15 text-red-200 border border-red-400/30 hover:bg-red-500/25",
  };
  const sizes = {
    sm: "px-3 py-1.5 text-xs",
    md: "px-4 py-2 text-sm",
  };
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center gap-1.5 rounded-full font-medium transition disabled:opacity-50",
        variants[variant],
        sizes[size],
        className
      )}
      {...props}
    />
  );
}

export function Card({
  className,
  ...props
}: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        "rounded-3xl border border-[#C2A4F4]/25 bg-[#190B2E]/55 p-5 shadow-[0_12px_40px_rgba(25,11,46,0.45)] backdrop-blur-2xl",
        className
      )}
      {...props}
    />
  );
}

export function Badge({
  className,
  ...props
}: React.HTMLAttributes<HTMLSpanElement>) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border border-[#C2A4F4]/25 bg-white/[0.08] px-2.5 py-0.5 text-xs font-medium text-[#F0E8FF]",
        className
      )}
      {...props}
    />
  );
}

export function Input({
  className,
  ...props
}: React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={cn(
        "w-full rounded-full border border-[#C2A4F4]/30 bg-white/[0.08] px-4 py-2 text-sm text-[#F0E8FF] placeholder-[#C2A4F4]/60 backdrop-blur-md focus:border-[#C2A4F4] focus:outline-none focus:ring-2 focus:ring-[#8B4AE3]/40",
        className
      )}
      {...props}
    />
  );
}
