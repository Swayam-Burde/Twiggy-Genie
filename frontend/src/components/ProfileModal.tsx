"use client";

import React, { useEffect, useState } from "react";
import { apiFetch, UserProfile } from "@/lib/api";
import { Button, Card, Input } from "@/components/ui/primitives";

const CITIES = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"];
const DIETS = ["veg", "jain", "eggetarian", "nonveg"] as const;
const ALLERGENS = ["peanut", "dairy", "gluten", "soy", "egg", "shellfish", "tree_nut"];

export function ProfileModal({
  open,
  token,
  user,
  onClose,
  onUpdated,
}: {
  open: boolean;
  token: string;
  user: UserProfile | null;
  onClose: () => void;
  onUpdated: (user: UserProfile) => void;
}) {
  const [name, setName] = useState("");
  const [city, setCity] = useState("Bengaluru");
  const [address, setAddress] = useState("");
  const [diet, setDiet] = useState<UserProfile["diet"]>("veg");
  const [budget, setBudget] = useState(500);
  const [allergens, setAllergens] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (user) {
      setName(user.name);
      setCity(user.city);
      setAddress(user.address);
      setDiet(user.diet);
      setBudget(user.default_budget);
      setAllergens(user.allergens || []);
    }
  }, [user, open]);

  if (!open || !user) return null;

  function toggleAllergen(item: string) {
    setAllergens((prev) =>
      prev.includes(item) ? prev.filter((x) => x !== item) : [...prev, item]
    );
  }

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    try {
      const res = await apiFetch<{ user: UserProfile }>("/api/me", token, {
        method: "PUT",
        body: JSON.stringify({
          name,
          city,
          address,
          diet,
          default_budget: Number(budget),
          allergens,
        }),
      });
      onUpdated(res.user);
      onClose();
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#190B2E]/70 p-4 backdrop-blur-md">
      <Card className="w-full max-w-md space-y-4 bg-[#190B2E]/85">
        <h3 className="text-lg font-semibold text-[#F0E8FF]">Dietary &amp; Delivery Profile</h3>
        <form onSubmit={handleSave} className="space-y-3">
          <div>
            <label className="mb-1 block text-xs font-medium text-[#C2A4F4]">Name</label>
            <Input value={name} onChange={(e) => setName(e.target.value)} required />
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
                onChange={(e) => setDiet(e.target.value as UserProfile["diet"])}
              >
                {DIETS.map((d) => (
                  <option key={d} value={d}>
                    {d.toUpperCase()}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-[#C2A4F4]">Delivery Address</label>
            <Input value={address} onChange={(e) => setAddress(e.target.value)} required />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-[#C2A4F4]">Default Budget (₹)</label>
            <Input
              type="number"
              min={50}
              step={50}
              value={budget}
              onChange={(e) => setBudget(Number(e.target.value))}
            />
          </div>
          <div>
            <span className="mb-1 block text-xs font-medium text-[#C2A4F4]">
              Allergens (enforced in code)
            </span>
            <div className="grid grid-cols-2 gap-2 text-xs text-[#F0E8FF]">
              {ALLERGENS.map((a) => (
                <label key={a} className="flex items-center gap-2 rounded-full border border-[#C2A4F4]/25 bg-white/[0.06] px-3 py-1.5">
                  <input
                    type="checkbox"
                    checked={allergens.includes(a)}
                    onChange={() => toggleAllergen(a)}
                  />
                  <span className="capitalize">{a.replace("_", " ")}</span>
                </label>
              ))}
            </div>
          </div>
          <div className="flex gap-2 pt-2">
            <Button type="submit" disabled={saving}>
              {saving ? "Saving..." : "Save Profile"}
            </Button>
            <Button type="button" variant="ghost" onClick={onClose}>
              Cancel
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
