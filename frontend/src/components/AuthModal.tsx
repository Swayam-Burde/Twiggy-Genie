"use client";

import React, { useState } from "react";
import { apiFetch, UserProfile } from "@/lib/api";
import { Button, Card, Input } from "@/components/ui/primitives";

const CITIES = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"];
const DIETS = ["veg", "jain", "eggetarian", "nonveg"] as const;

export function AuthModal({
  open,
  onClose,
  onAuthenticated,
}: {
  open: boolean;
  onClose: () => void;
  onAuthenticated: (token: string, user: UserProfile) => void;
}) {
  const [isSignup, setIsSignup] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [city, setCity] = useState("Bengaluru");
  const [diet, setDiet] = useState<(typeof DIETS)[number]>("veg");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  if (!open) return null;

  function switchMode(signupMode: boolean) {
    setIsSignup(signupMode);
    setEmail("");
    setPassword("");
    setName("");
    setCity("Bengaluru");
    setDiet("veg");
    setError("");
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const path = isSignup ? "/api/auth/signup" : "/api/auth/login";
      const body = isSignup
        ? { email, password, name: name || email.split("@")[0], city, diet }
        : { email, password };
      const res = await apiFetch<{ token: string; user: UserProfile }>(path, "", {
        method: "POST",
        body: JSON.stringify(body),
      });
      onAuthenticated(res.token, res.user);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Auth failed");
    } finally {
      setLoading(false);
    }
  }

  async function handleDemo() {
    setError("");
    setLoading(true);
    try {
      const res = await apiFetch<{ token: string; user: UserProfile }>(
        "/api/eval/token",
        "",
        {
          method: "POST",
          body: JSON.stringify({
            name: "Demo Foodie",
            city: "Bengaluru",
            diet: "veg",
            allergens: ["peanut"],
            budget: 500,
          }),
        }
      );
      onAuthenticated(res.token, res.user);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Demo login failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#190B2E]/70 p-4 backdrop-blur-md">
      <Card className="w-full max-w-md space-y-4 bg-[#190B2E]/85">
        <div>
          <h3 className="text-lg font-semibold text-[#F0E8FF]">Welcome to Twiggy Genie</h3>
          <p className="text-xs text-[#C2A4F4]">
            Sign in, create an account, or launch an instant demo profile.
          </p>
        </div>

        <div className="grid grid-cols-2 gap-2">
          <Button
            type="button"
            variant={!isSignup ? "primary" : "secondary"}
            onClick={() => switchMode(false)}
          >
            Login
          </Button>
          <Button
            type="button"
            variant={isSignup ? "primary" : "secondary"}
            onClick={() => switchMode(true)}
          >
            Sign Up
          </Button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3">
          <div>
            <label className="mb-1 block text-xs font-medium text-[#C2A4F4]">Email</label>
            <Input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-[#C2A4F4]">Password</label>
            <Input
              type="password"
              required
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
            />
          </div>

          {isSignup && (
            <>
              <div>
                <label className="mb-1 block text-xs font-medium text-[#C2A4F4]">Name</label>
                <Input
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Aarav"
                />
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="mb-1 block text-xs font-medium text-[#C2A4F4]">City</label>
                  <select
                    className="w-full rounded-full border border-[#C2A4F4]/30 bg-[#2A114B] px-3 py-2 text-sm text-[#F0E8FF]"
                    value={city}
                    onChange={(e) => setCity(e.target.value)}
                  >
                    {CITIES.map((c) => (
                      <option key={c}>{c}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-[#C2A4F4]">Diet</label>
                  <select
                    className="w-full rounded-full border border-[#C2A4F4]/30 bg-[#2A114B] px-3 py-2 text-sm text-[#F0E8FF]"
                    value={diet}
                    onChange={(e) => setDiet(e.target.value as (typeof DIETS)[number])}
                  >
                    {DIETS.map((d) => (
                      <option key={d} value={d}>
                        {d.toUpperCase()}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            </>
          )}

          {error && <p className="text-xs text-red-300">{error}</p>}

          <div className="flex flex-wrap gap-2 pt-2">
            <Button type="submit" disabled={loading}>
              {loading ? "Please wait..." : isSignup ? "Create Account" : "Sign In"}
            </Button>
            <Button type="button" variant="secondary" onClick={handleDemo} disabled={loading}>
              Instant Demo User
            </Button>
            <Button type="button" variant="ghost" onClick={onClose}>
              Close
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
