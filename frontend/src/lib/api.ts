export interface UserProfile {
  id: string;
  email: string | null;
  is_eval: boolean;
  name: string;
  city: string;
  address: string;
  lat: number;
  lng: number;
  diet: "veg" | "jain" | "eggetarian" | "nonveg";
  allergens: string[];
  default_budget: number;
}

export interface CartItem {
  dish_id: string;
  name: string;
  quantity: number;
  unit_price: number;
  line_total: number;
  veg_type: string;
  jain_friendly: boolean;
  spice_level: number;
  allergens: string[];
}

export interface CartData {
  items: CartItem[];
  restaurant_id: string | null;
  restaurant_name: string | null;
  restaurant_is_open: boolean;
  subtotal: number;
  delivery_fee: number;
  total_amount: number;
  eta_minutes: number;
  requires_high_value_confirm: boolean;
  high_value_threshold: number;
  item_count: number;
}

export interface OrderData {
  order_id: string;
  restaurant_name: string;
  items: CartItem[];
  total_amount: number;
  delivery_address: string;
  eta_minutes: number;
  status: string;
  placed_at: string;
}

export interface ToolTraceItem {
  tool: string;
  args: Record<string, unknown>;
  ok: boolean;
  duration_ms: number;
  result?: unknown;
  error?: { error_code?: string; message?: string };
}

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ||
  "https://swayam25-twiggy-genie.hf.space";

export async function apiFetch<T>(
  path: string,
  token: string,
  opts: RequestInit = {}
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...((opts.headers as Record<string, string>) || {}),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  const res = await fetch(`${API_BASE}${path}`, { ...opts, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = data.detail?.message || data.detail || data.error || `HTTP ${res.status}`;
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return data as T;
}

export async function streamChat(
  token: string,
  message: string,
  sessionId: string,
  onEvent: (evt: {
    type: "tool_start" | "tool_result" | "token" | "done" | "error";
    tool?: string;
    args?: Record<string, unknown>;
    ok?: boolean;
    duration_ms?: number;
    result?: unknown;
    error?: { error_code?: string; message?: string } | string;
    text?: string;
    reply?: string;
    cart?: CartData;
    tool_trace?: ToolTraceItem[];
  }) => void
): Promise<void> {
  const res = await fetch(`${API_BASE}/api/chat/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ message, session_id: sessionId }),
  });
  if (!res.ok || !res.body) {
    throw new Error(`Stream failed (HTTP ${res.status})`);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split("\n\n");
    buffer = parts.pop() || "";
    for (const part of parts) {
      const line = part.trim();
      if (!line.startsWith("data:")) continue;
      const raw = line.slice(5).trim();
      if (!raw) continue;
      onEvent(JSON.parse(raw));
    }
  }
}
