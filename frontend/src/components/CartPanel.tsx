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
}: {
  cart: CartData | null;
  onClear: () => void;
  onUpdateQty: (dishId: string, quantity: number) => void;
  onConfirmOrder: () => void;
}) {
  return (
    <Card className="space-y-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <ShoppingCart className="h-4 w-4 text-brand" />
          <h2 className="text-sm font-semibold">Live Cart</h2>
        </div>
        {cart && cart.items.length > 0 && (
          <Button variant="ghost" size="sm" onClick={onClear}>
            <Trash2 className="h-3.5 w-3.5" /> Clear
          </Button>
        )}
      </div>

      {!cart || cart.items.length === 0 ? (
        <p className="text-xs text-slate-400">Your cart is empty.</p>
      ) : (
        <div className="space-y-2.5">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span className="font-medium text-slate-200">{cart.restaurant_name}</span>
            <Badge className="bg-slate-800 text-slate-300">ETA ~{cart.eta_minutes}m</Badge>
          </div>

          <div className="divide-y divide-slate-800">
            {cart.items.map((item) => (
              <div key={item.dish_id} className="flex items-center justify-between py-2 text-xs">
                <div>
                  <div className="font-medium text-slate-100">{item.name}</div>
                  <div className="text-slate-400">₹{item.unit_price} each</div>
                </div>
                <div className="flex items-center gap-2">
                  <div className="flex items-center rounded-md border border-slate-700 bg-slate-950">
                    <button
                      className="px-2 py-0.5 text-slate-300 hover:text-white"
                      onClick={() => onUpdateQty(item.dish_id, item.quantity - 1)}
                    >
                      -
                    </button>
                    <span className="px-1.5 font-medium">{item.quantity}</span>
                    <button
                      className="px-2 py-0.5 text-slate-300 hover:text-white"
                      onClick={() => onUpdateQty(item.dish_id, item.quantity + 1)}
                    >
                      +
                    </button>
                  </div>
                  <span className="w-12 text-right font-semibold">₹{item.line_total}</span>
                </div>
              </div>
            ))}
          </div>

          <div className="space-y-1 border-t border-slate-800 pt-2 text-xs">
            <div className="flex justify-between text-slate-400">
              <span>Subtotal</span>
              <span>₹{cart.subtotal}</span>
            </div>
            <div className="flex justify-between text-slate-400">
              <span>Delivery fee</span>
              <span>{cart.delivery_fee === 0 ? "FREE" : `₹${cart.delivery_fee}`}</span>
            </div>
            <div className="flex justify-between text-sm font-bold text-white">
              <span>Total</span>
              <span>₹{cart.total_amount}</span>
            </div>
          </div>

          {cart.requires_high_value_confirm && (
            <p className="rounded-md bg-amber-500/10 px-2.5 py-1.5 text-xs text-amber-300">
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
