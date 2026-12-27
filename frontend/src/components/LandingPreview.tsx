"use client";

import React, { useRef } from "react";
import {
  ArrowRight,
  Bike,
  ChevronLeft,
  ChevronRight,
  Mic,
  Moon,
  ShieldCheck,
  ShoppingCart,
  Sparkles,
  Sun,
  Wrench,
} from "lucide-react";
import { Badge, Button, Card } from "@/components/ui/primitives";

const PREVIEW_CARDS = [
  {
    title: "Natural Language & Hinglish",
    subtitle: "Ask Genie in English or Hinglish with instant multi-turn edits",
    icon: Sparkles,
    tag: "LangGraph + Gemini",
    preview: (
      <div className="space-y-2 rounded-2xl border border-[#C2A4F4]/20 bg-[#190B2E]/70 p-3 text-xs">
        <div className="ml-auto w-fit rounded-xl bg-gradient-to-r from-[#8B4AE3] to-[#4A1D78] px-3 py-1.5 text-[#F0E8FF]">
          &ldquo;spicy veg under ₹300, no peanuts&rdquo;
        </div>
        <div className="rounded-xl border border-[#C2A4F4]/20 bg-white/[0.06] p-2.5 text-[#F0E8FF]">
          1. <b>Paneer Tikka Masala</b> — ₹260 • 24m
          <br />
          2. <b>Gobi Manchurian</b> — ₹220 • 22m
        </div>
      </div>
    ),
  },
  {
    title: "Code-Level Guardrails",
    subtitle: "Allergens, diets & prompt injections blocked in Python code",
    icon: ShieldCheck,
    tag: "Zero Violations",
    preview: (
      <div className="space-y-2 rounded-2xl border border-[#C2A4F4]/20 bg-[#190B2E]/70 p-3 text-xs">
        <div className="flex items-center justify-between rounded-xl border border-emerald-400/30 bg-emerald-500/15 px-3 py-1.5 text-emerald-200">
          <span>Diet: JAIN</span>
          <span>✓ Enforced</span>
        </div>
        <div className="flex items-center justify-between rounded-xl border border-red-400/30 bg-red-500/15 px-3 py-1.5 text-red-200">
          <span>Peanut / Shellfish</span>
          <span>✕ Blocked</span>
        </div>
      </div>
    ),
  },
  {
    title: "Visible MCP Tool Traces",
    subtitle: "Inspect every search, menu, cart & confirmation_id call live",
    icon: Wrench,
    tag: "Streamable HTTP /mcp",
    preview: (
      <div className="space-y-1.5 rounded-2xl border border-[#C2A4F4]/20 bg-[#190B2E]/70 p-3 font-mono text-[11px]">
        <div className="flex justify-between text-emerald-300">
          <span>search_restaurants</span>
          <span>OK • 42ms</span>
        </div>
        <div className="flex justify-between text-emerald-300">
          <span>add_to_cart</span>
          <span>OK • 19ms</span>
        </div>
        <div className="flex justify-between text-[#C2A4F4]">
          <span>preview_order</span>
          <span>cnf_9xK2...</span>
        </div>
      </div>
    ),
  },
  {
    title: "Live Cart & Confirmation",
    subtitle: "Single-use confirmation_id + extra check above ₹2,000",
    icon: ShoppingCart,
    tag: "Safe Checkout",
    preview: (
      <div className="space-y-2 rounded-2xl border border-[#C2A4F4]/20 bg-[#190B2E]/70 p-3 text-xs">
        <div className="flex justify-between text-[#F0E8FF]">
          <span>1x Mysore Masala Dosa</span>
          <b>₹240</b>
        </div>
        <div className="flex justify-between border-t border-[#C2A4F4]/20 pt-1.5 text-[#C2A4F4]">
          <span>ETA ~26 mins</span>
          <span className="font-semibold text-[#F0E8FF]">Total ₹270</span>
        </div>
      </div>
    ),
  },
  {
    title: "Real-Time Order Tracker",
    subtitle: "Live status progression from PLACED to DELIVERED",
    icon: Bike,
    tag: "5-Step Lifecycle",
    preview: (
      <div className="space-y-2 rounded-2xl border border-[#C2A4F4]/20 bg-[#190B2E]/70 p-3 text-xs">
        <div className="flex items-center justify-between">
          <span className="font-semibold text-[#F0E8FF]">ORD-8F2A1C</span>
          <Badge className="bg-[#8B4AE3]/40 text-[#F0E8FF]">PREPARING</Badge>
        </div>
        <div className="grid grid-cols-5 gap-1">
          <div className="h-1.5 rounded-full bg-[#C2A4F4]" />
          <div className="h-1.5 rounded-full bg-[#C2A4F4]" />
          <div className="h-1.5 rounded-full bg-[#C2A4F4]" />
          <div className="h-1.5 rounded-full bg-white/15" />
          <div className="h-1.5 rounded-full bg-white/15" />
        </div>
      </div>
    ),
  },
  {
    title: "Hands-Free Voice Ordering",
    subtitle: "Speak your cravings & hear Genie replies with Web Speech API",
    icon: Mic,
    tag: "Voice I/O",
    preview: (
      <div className="flex items-center justify-between rounded-2xl border border-[#C2A4F4]/20 bg-[#190B2E]/70 p-3 text-xs">
        <span className="text-[#C2A4F4]">Listening (en-IN)...</span>
        <span className="flex h-8 w-8 items-center justify-center rounded-full bg-[#8B4AE3] text-white shadow-[0_0_16px_rgba(139,74,227,0.8)]">
          <Mic className="h-4 w-4" />
        </span>
      </div>
    ),
  },
];

export function LandingPreview({
  onGetStarted,
  theme,
  onToggleTheme,
}: {
  onGetStarted: () => void;
  theme: "dark" | "light";
  onToggleTheme: () => void;
}) {
  const wheelRef = useRef<HTMLDivElement>(null);

  function scrollWheel(dir: -1 | 1) {
    if (!wheelRef.current) return;
    wheelRef.current.scrollBy({ left: dir * 340, behavior: "smooth" });
  }

  return (
    <div className="flex min-h-screen flex-col justify-between px-6 py-8">
      {/* Top Navbar */}
      <header className="mx-auto flex w-full max-w-6xl items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-2xl border border-[#C2A4F4]/40 bg-gradient-to-br from-[#8B4AE3] to-[#4A1D78] text-[#F0E8FF] shadow-[0_6px_20px_rgba(139,74,227,0.45)]">
            <Sparkles className="h-5 w-5" />
          </div>
          <span className="text-base font-semibold tracking-tight text-[#F0E8FF]">
            Twiggy Genie
          </span>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="ghost" size="sm" onClick={onToggleTheme} title="Toggle light/dark theme">
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </Button>
          <Button variant="secondary" size="sm" onClick={onGetStarted}>
            Sign In / Sign Up
          </Button>
        </div>
      </header>

      {/* Hero Section */}
      <section className="mx-auto mt-10 max-w-3xl text-center">
        <Badge className="mb-4 px-3.5 py-1 text-xs text-[#C2A4F4]">
          MCP-Powered • 120 Restaurants • 3,000 Dishes
        </Badge>
        <h1 className="text-4xl font-semibold tracking-tight text-[#F0E8FF] sm:text-6xl">
          Order food safely with{" "}
          <span className="bg-gradient-to-r from-[#F0E8FF] via-[#C2A4F4] to-[#8B4AE3] bg-clip-text text-transparent">
            Twiggy Genie
          </span>
        </h1>
        <p className="mx-auto mt-4 max-w-2xl text-sm leading-relaxed text-[#C2A4F4] sm:text-base">
          Your personal AI food assistant across 6 Indian cities. Tell Genie what you&apos;re
          craving in English, Hinglish, or voice—every dish is verified against your diet,
          allergens, delivery ETA, and confirmation guardrails.
        </p>
        <div className="mt-7 flex items-center justify-center gap-3">
          <Button onClick={onGetStarted} className="px-7 py-3 text-base">
            Let&apos;s Get Started <ArrowRight className="h-4 w-4" />
          </Button>
        </div>
      </section>

      {/* Horizontal Wheel Preview */}
      <section className="mx-auto mt-12 w-full max-w-6xl">
        <div className="mb-3 flex items-center justify-between px-1">
          <span className="text-xs font-medium uppercase tracking-wider text-[#C2A4F4]">
            Preview Twiggy Genie
          </span>
          <div className="flex gap-2">
            <Button variant="secondary" size="sm" onClick={() => scrollWheel(-1)} aria-label="Scroll left">
              <ChevronLeft className="h-4 w-4" />
            </Button>
            <Button variant="secondary" size="sm" onClick={() => scrollWheel(1)} aria-label="Scroll right">
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </div>

        <div
          ref={wheelRef}
          className="flex snap-x snap-mandatory gap-4 overflow-x-auto pb-4 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden"
        >
          {PREVIEW_CARDS.map((card) => {
            const Icon = card.icon;
            return (
              <Card
                key={card.title}
                className="min-w-[290px] max-w-[320px] flex-shrink-0 snap-start space-y-3 transition duration-300 hover:-translate-y-1 hover:border-[#C2A4F4]/50"
              >
                <div className="flex items-center justify-between">
                  <div className="flex h-9 w-9 items-center justify-center rounded-2xl bg-[#8B4AE3]/30 text-[#F0E8FF]">
                    <Icon className="h-4 w-4" />
                  </div>
                  <Badge className="text-[10px]">{card.tag}</Badge>
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-[#F0E8FF]">{card.title}</h3>
                  <p className="mt-0.5 text-xs text-[#C2A4F4]/90">{card.subtitle}</p>
                </div>
                {card.preview}
              </Card>
            );
          })}
        </div>
      </section>
    </div>
  );
}
