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
      "bg-gradient-to-r from-[#fc8019] to-[#ff9538] text-white shadow-sm shadow-orange-500/25 hover:from-[#e8700d] hover:to-[#fc8019]",
    secondary:
      "bg-white/80 backdrop-blur-md text-slate-800 border border-orange-200/80 hover:bg-white hover:border-orange-300 shadow-sm",
    ghost:
      "bg-transparent text-slate-600 hover:bg-orange-50/80 hover:text-slate-900",
    danger:
      "bg-red-50 text-red-600 border border-red-200 hover:bg-red-100",
  };
  const sizes = {
    sm: "px-2.5 py-1.5 text-xs",
    md: "px-4 py-2 text-sm",
  };
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center gap-1.5 rounded-xl font-medium transition disabled:opacity-50",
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
        "rounded-2xl border border-white/80 bg-white/75 p-4 shadow-[0_8px_30px_rgba(252,128,25,0.08)] backdrop-blur-xl",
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
        "inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold",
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
        "w-full rounded-xl border border-orange-200/80 bg-white/85 px-3.5 py-2 text-sm text-slate-900 placeholder-slate-400 backdrop-blur-sm focus:border-brand focus:outline-none focus:ring-2 focus:ring-orange-500/20",
        className
      )}
      {...props}
    />
  );
}
