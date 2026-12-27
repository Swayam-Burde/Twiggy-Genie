"use client";

import React, { useEffect, useState } from "react";
import { Plus, UtensilsCrossed } from "lucide-react";
import { apiFetch, CartData } from "@/lib/api";
import { Badge, Button, Card } from "@/components/ui/primitives";

interface MenuDish {
  id: string;
  name: string;
  veg_type: string;
  jain_friendly: boolean;
  spice_level: number;
  price: number;
  delivery_eta_minutes: number;
  rating: number;
}

export function MenuModal({
  open,
  token,
  restaurantId,
  restaurantName,
  onClose,
  onCartUpdated,
}: {
  open: boolean;
  token: string;
  restaurantId: string | null;
  restaurantName: string | null;
  onClose: () => void;
  onCartUpdated: (cart: CartData) => void;
}) {
  const [dishes, setDishes] = useState<MenuDish[]>([]);
  const [loading, setLoading] = useState(false);
  const [addingId, setAddingId] = useState<string | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!open || !restaurantId || !token) return;
    setLoading(true);
    setError("");
    apiFetch<{ dishes: MenuDish[] }>(`/api/restaurants/${restaurantId}/menu`, token)
      .then((res) => setDishes(res.dishes || []))
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load menu"))
      .finally(() => setLoading(false));
  }, [open, restaurantId, token]);

  if (!open || !restaurantId) return null;

  async function handleAdd(dishId: string) {
    setAddingId(dishId);
    setError("");
    try {
      const updated = await apiFetch<CartData>("/api/cart/items", token, {
        method: "POST",
        body: JSON.stringify({ dish_id: dishId, quantity: 1 }),
      });
      onCartUpdated(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add dish");
    } finally {
      setAddingId(null);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#190B2E]/70 p-4 backdrop-blur-md">
      <Card className="flex max-h-[80vh] w-full max-w-lg flex-col space-y-4 bg-[#190B2E]/90">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <UtensilsCrossed className="h-4 w-4 text-[#C2A4F4]" />
            <h3 className="text-base font-semibold text-[#F0E8FF]">
              {restaurantName || restaurantId} — Safe Menu
            </h3>
          </div>
          <Button variant="ghost" size="sm" onClick={onClose}>
            Close
          </Button>
        </div>

        {error && <p className="text-xs text-red-300">{error}</p>}

        <div className="flex-1 space-y-2 overflow-y-auto pr-1">
          {loading ? (
            <p className="text-xs text-[#C2A4F4]">Loading safe dishes...</p>
          ) : dishes.length === 0 ? (
            <p className="text-xs text-[#C2A4F4]">
              No dishes match your dietary &amp; allergen profile here.
            </p>
          ) : (
            dishes.map((d) => (
              <div
                key={d.id}
                className="flex items-center justify-between rounded-2xl border border-[#C2A4F4]/20 bg-white/[0.06] px-3.5 py-2.5 text-xs"
              >
                <div>
                  <div className="font-semibold text-[#F0E8FF]">{d.name}</div>
                  <div className="mt-0.5 flex flex-wrap items-center gap-1.5 text-[#C2A4F4]">
                    <span>₹{d.price}</span>
                    <span>•</span>
                    <span>Spice {d.spice_level}/5</span>
                    <span>•</span>
                    <span>~{d.delivery_eta_minutes}m</span>
                    <Badge className="text-[10px]">{d.veg_type.toUpperCase()}</Badge>
                  </div>
                </div>
                <Button
                  size="sm"
                  variant="secondary"
                  disabled={addingId === d.id}
                  onClick={() => handleAdd(d.id)}
                >
                  <Plus className="h-3.5 w-3.5" /> {addingId === d.id ? "..." : "Add"}
                </Button>
              </div>
            ))
          )}
        </div>
      </Card>
    </div>
  );
}
