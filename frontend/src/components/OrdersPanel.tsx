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
          <Bike className="h-4 w-4 text-brand" />
          <h2 className="text-sm font-semibold text-slate-900">Live Order Tracker</h2>
        </div>
        <Button variant="ghost" size="sm" onClick={onRefresh}>
          <RefreshCw className="h-3.5 w-3.5" /> Refresh
        </Button>
      </div>

      {orders.length === 0 ? (
        <p className="text-xs text-slate-500">No orders placed yet.</p>
      ) : (
        <div className="space-y-3">
          {orders.slice(0, 5).map((order) => {
            const stepIdx = STEPS.indexOf(order.status);
            const isCancellable = ["PLACED", "ACCEPTED", "PREPARING"].includes(order.status);
            return (
              <div
                key={order.order_id}
                className="space-y-2 rounded-xl border border-orange-100 bg-white/80 p-3 text-xs shadow-sm"
              >
                <div className="flex items-center justify-between">
                  <span className="font-bold text-slate-900">{order.order_id}</span>
                  <Badge
                    className={
                      order.status === "DELIVERED"
                        ? "bg-emerald-100 text-emerald-700"
                        : order.status === "CANCELLED"
                        ? "bg-red-100 text-red-700"
                        : "bg-orange-100 text-orange-700"
                    }
                  >
                    {order.status}
                  </Badge>
                </div>
                <div className="text-slate-500">
                  {order.restaurant_name} • ₹{order.total_amount} • ETA ~{order.eta_minutes}m
                </div>
                {order.status !== "CANCELLED" && (
                  <div className="grid grid-cols-5 gap-1 pt-1">
                    {STEPS.map((s, idx) => (
                      <div
                        key={s}
                        title={s}
                        className={`h-1.5 rounded-full ${
                          idx <= stepIdx ? "bg-brand" : "bg-orange-100"
                        }`}
                      />
                    ))}
                  </div>
                )}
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
