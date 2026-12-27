"use client";

import React from "react";
import { Bike, RefreshCw } from "lucide-react";
import { OrderData } from "@/lib/api";
import { Badge, Button, Card } from "@/components/ui/primitives";

const STEPS = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"];

export function OrdersPanel({
  orders,
  onRefresh,
  onCancel,
}: {
  orders: OrderData[];
  onRefresh: () => void;
  onCancel: (orderId: string) => void;
}) {
  return (
    <Card className="space-y-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Bike className="h-4 w-4 text-[#C2A4F4]" />
          <h2 className="text-sm font-semibold text-[#F0E8FF]">Live Order Tracker</h2>
        </div>
        <Button variant="ghost" size="sm" onClick={onRefresh}>
          <RefreshCw className="h-3.5 w-3.5" /> Refresh
        </Button>
      </div>

      {orders.length === 0 ? (
        <p className="text-xs text-[#C2A4F4]/80">No orders placed yet.</p>
      ) : (
        <div className="space-y-3">
          {orders.slice(0, 5).map((order) => {
            const stepIdx = STEPS.indexOf(order.status);
            const isCancellable = ["PLACED", "ACCEPTED", "PREPARING"].includes(order.status);
            return (
              <div
                key={order.order_id}
                className="space-y-2 rounded-2xl border border-[#C2A4F4]/25 bg-white/[0.06] p-3 text-xs backdrop-blur-md"
              >
                <div className="flex items-center justify-between">
                  <span className="font-bold text-[#F0E8FF]">{order.order_id}</span>
                  <Badge
                    className={
                      order.status === "DELIVERED"
                        ? "bg-emerald-500/20 text-emerald-200 border-emerald-400/30"
                        : order.status === "CANCELLED"
                        ? "bg-red-500/20 text-red-200 border-red-400/30"
                        : "bg-[#8B4AE3]/35 text-[#F0E8FF]"
                    }
                  >
                    {order.status}
                  </Badge>
                </div>
                <div className="text-[#C2A4F4]">
                  {order.restaurant_name} • ₹{order.total_amount} • ETA ~{order.eta_minutes}m
                </div>
                {order.status !== "CANCELLED" && (() => {
                  const pct = Math.max(10, Math.round(((stepIdx + 1) / STEPS.length) * 100));
                  return (
                    <div className="space-y-1.5 pt-1">
                      <div className="flex justify-between text-[10px] text-[#C2A4F4]">
                        <span>{order.status.replace(/_/g, " ")}</span>
                        <span>{pct}%</span>
                      </div>
                      <div className="h-2 w-full overflow-hidden rounded-full bg-white/10">
                        <div
                          className="h-full rounded-full bg-gradient-to-r from-[#8B4AE3] via-[#C2A4F4] to-[#F0E8FF] shadow-[0_0_12px_rgba(194,164,244,0.65)] transition-all duration-700 ease-out"
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </div>
                  );
                })()}
                {isCancellable && (
                  <Button variant="danger" size="sm" onClick={() => onCancel(order.order_id)}>
                    Cancel Order
                  </Button>
                )}
              </div>
            );
          })}
        </div>
      )}
    </Card>
  );
}
