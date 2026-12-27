"use client";

import React from "react";
import { ShoppingCart, Trash2 } from "lucide-react";
import { CartData } from "@/lib/api";
import { Badge, Button, Card } from "@/components/ui/primitives";

export function CartPanel({
  cart,
  onClear,
  onUpdateQty,
  onConfirmOrder,
  onViewMenu,
}: {
  cart: CartData | null;
  onClear: () => void;
  onUpdateQty: (dishId: string, quantity: number) => void;
  onConfirmOrder: () => void;
  onViewMenu?: () => void;
}) {
  return (
    <Card className="space-y-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <ShoppingCart className="h-4 w-4 text-[#C2A4F4]" />
          <h2 className="text-sm font-semibold text-[#F0E8FF]">Live Cart</h2>
        </div>
        {cart && cart.items.length > 0 && (
          <Button variant="ghost" size="sm" onClick={onClear}>
            <Trash2 className="h-3.5 w-3.5" /> Clear
          </Button>
        )}
      </div>

      {!cart || cart.items.length === 0 ? (
        <p className="text-xs text-[#C2A4F4]/80">Your cart is empty.</p>
      ) : (
        <div className="space-y-2.5">
          <div className="flex items-center justify-between text-xs text-[#C2A4F4]">
            <div className="flex items-center gap-2">
              <span className="font-semibold text-[#F0E8FF]">{cart.restaurant_name}</span>
              {onViewMenu && cart.restaurant_id && (
                <button
                  onClick={onViewMenu}
                  className="rounded-full border border-[#C2A4F4]/30 bg-white/[0.06] px-2 py-0.5 text-[10px] text-[#C2A4F4] hover:border-[#C2A4F4] hover:text-[#F0E8FF]"
                >
                  See Menu
                </button>
              )}
            </div>
            <Badge className="bg-[#8B4AE3]/30 text-[#F0E8FF]">ETA ~{cart.eta_minutes}m</Badge>
          </div>

          <div className="divide-y divide-[#C2A4F4]/15">
            {cart.items.map((item) => (
              <div key={item.dish_id} className="flex items-center justify-between py-2 text-xs">
                <div>
                  <div className="font-medium text-[#F0E8FF]">{item.name}</div>
                  <div className="text-[#C2A4F4]/80">₹{item.unit_price} each</div>
                </div>
                <div className="flex items-center gap-2">
                  <div className="flex items-center rounded-full border border-[#C2A4F4]/30 bg-white/[0.08]">
                    <button
                      className="px-2 py-0.5 text-[#C2A4F4] hover:text-white"
                      onClick={() => onUpdateQty(item.dish_id, item.quantity - 1)}
                    >
                      -
                    </button>
                    <span className="px-1.5 font-semibold text-[#F0E8FF]">{item.quantity}</span>
                    <button
                      className="px-2 py-0.5 text-[#C2A4F4] hover:text-white"
                      onClick={() => onUpdateQty(item.dish_id, item.quantity + 1)}
                    >
                      +
                    </button>
                  </div>
                  <span className="w-12 text-right font-semibold text-[#F0E8FF]">₹{item.line_total}</span>
                </div>
              </div>
            ))}
          </div>

          <div className="space-y-1 border-t border-[#C2A4F4]/20 pt-2 text-xs">
            <div className="flex justify-between text-[#C2A4F4]">
              <span>Subtotal</span>
              <span>₹{cart.subtotal}</span>
            </div>
            <div className="flex justify-between text-[#C2A4F4]">
              <span>Delivery fee</span>
              <span>{cart.delivery_fee === 0 ? "FREE" : `₹${cart.delivery_fee}`}</span>
            </div>
            <div className="flex justify-between text-sm font-bold text-[#F0E8FF]">
              <span>Total</span>
              <span>₹{cart.total_amount}</span>
            </div>
          </div>

          {cart.requires_high_value_confirm && (
            <p className="rounded-2xl border border-amber-300/30 bg-amber-400/10 px-3 py-1.5 text-xs text-amber-200">
              ⚠️ Above ₹{cart.high_value_threshold}: Genie requires explicit second confirmation.
            </p>
          )}

          <Button className="w-full" onClick={onConfirmOrder}>
            Confirm &amp; Place Order
          </Button>
        </div>
      )}
    </Card>
  );
}
