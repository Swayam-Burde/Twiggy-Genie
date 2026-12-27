"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { Mic, Moon, PlusCircle, Send, Settings, Sparkles, Sun, UserCheck, Volume2, VolumeX, Wrench } from "lucide-react";
import {
  apiFetch,
  CartData,
  OrderData,
  streamChat,
  ToolTraceItem,
  UserProfile,
} from "@/lib/api";
import { AuthModal } from "@/components/AuthModal";
import { ProfileModal } from "@/components/ProfileModal";
import { CartPanel } from "@/components/CartPanel";
import { OrdersPanel } from "@/components/OrdersPanel";
import { LandingPreview } from "@/components/LandingPreview";
import { MenuModal } from "@/components/MenuModal";
import { Badge, Button, Input } from "@/components/ui/primitives";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  toolTrace?: ToolTraceItem[];
  meta?: { provider?: string; model?: string; fallback_reason?: string };
  streaming?: boolean;
}

function getQuickPrompts(user: UserProfile | null, cart: CartData | null): string[] {
  if (cart && cart.items.length > 0) {
    return ["make it two", "see more from this restaurant", "clear cart"];
  }
  if (!user) {
    return ["spicy veg under ₹300 in 30 mins", "something sweet under ₹200"];
  }
  const budget = user.default_budget || 500;
  const avoid = user.allergens.length ? `, no ${user.allergens[0]}` : "";

  if (user.diet === "jain") {
    return [
      `light jain lunch${avoid}`,
      `jain dinner under ₹${budget}${avoid}`,
      `jain dessert under ₹200${avoid}`,
    ];
  }
  if (user.diet === "eggetarian") {
    return [
      `egg dish under ₹${budget}${avoid}`,
      `spicy veg under ₹${Math.min(300, budget)} in 30 mins${avoid}`,
    ];
  }
  if (user.diet === "nonveg") {
    return [
      `chicken biryani under ₹${budget}${avoid}`,
      `spicy butter chicken under ₹${budget}${avoid}`,
      `something sweet under ₹200${avoid}`,
    ];
  }
  return [
    `spicy veg under ₹${Math.min(300, budget)} in 30 mins${avoid}`,
    `paneer dish under ₹${budget}${avoid}`,
    `bhai veg chaat mangwa de${avoid}`,
  ];
}

function FormattedText({ text }: { text: string }) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return (
    <>
      {parts.map((part, i) =>
        part.startsWith("**") && part.endsWith("**") ? (
          <strong key={i} className="font-semibold text-white">
            {part.slice(2, -2)}
          </strong>
        ) : (
          <React.Fragment key={i}>{part}</React.Fragment>
        )
      )}
    </>
  );
}

export default function HomePage() {
  const [token, setToken] = useState("");
  const [user, setUser] = useState<UserProfile | null>(null);
  const [booting, setBooting] = useState(true);
  const [cart, setCart] = useState<CartData | null>(null);
  const [orders, setOrders] = useState<OrderData[]>([]);
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      content:
        "Hi! I'm Genie, your Twiggy AI food assistant. Tell me what you're craving—I enforce your diet & allergen profile on every MCP tool call.",
    },
  ]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [authOpen, setAuthOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [sessionId, setSessionId] = useState(() => "web-" + Math.random().toString(36).slice(2, 10));
  const [activeTool, setActiveTool] = useState<string | null>(null);
  const [voiceOut, setVoiceOut] = useState(false);
  const [listening, setListening] = useState(false);
  const [theme, setTheme] = useState<"dark" | "light">("dark");
  const chatEndRef = useRef<HTMLDivElement>(null);
  const recRef = useRef<{ stop: () => void } | null>(null);
  const silenceTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    const savedTheme = (localStorage.getItem("twiggy_theme") as "dark" | "light") || "dark";
    setTheme(savedTheme);
    document.documentElement.setAttribute("data-theme", savedTheme);
  }, []);

  function resetChat(greeting?: string) {
    setSessionId("web-" + Math.random().toString(36).slice(2, 10));
    setMessages([
      {
        id: "welcome-" + Date.now(),
        role: "assistant",
        content:
          greeting ||
          "Hi! I'm Genie, your Twiggy AI food assistant. Tell me what you're craving—I enforce your diet & allergen profile on every MCP tool call.",
      },
    ]);
  }

  function toggleTheme() {
    const next = theme === "dark" ? "light" : "dark";
    setTheme(next);
    localStorage.setItem("twiggy_theme", next);
    document.documentElement.setAttribute("data-theme", next);
  }

  const refreshCartAndOrders = useCallback(async (tok: string) => {
    if (!tok) return;
    try {
      const [c, o] = await Promise.all([
        apiFetch<CartData>("/api/cart", tok),
        apiFetch<{ orders: OrderData[] }>("/api/orders", tok),
      ]);
      setCart(c);
      setOrders(o.orders || []);
    } catch {
      // ignore transient errors
    }
  }, []);

  useEffect(() => {
    async function boot() {
      const saved = localStorage.getItem("twiggy_token") || "";
      if (saved) {
        try {
          const me = await apiFetch<{ user: UserProfile }>("/api/me", saved);
          setToken(saved);
          setUser(me.user);
          await refreshCartAndOrders(saved);
          setBooting(false);
          return;
        } catch {
          localStorage.removeItem("twiggy_token");
        }
      }
      setBooting(false);
    }
    boot();
  }, [refreshCartAndOrders]);

  // Poll active orders every 4s so placed_at lifecycle updates live
  useEffect(() => {
    const hasActive = orders.some(
      (o) => !["DELIVERED", "CANCELLED"].includes(o.status)
    );
    if (!hasActive || !token) return;
    const id = setInterval(() => {
      refreshCartAndOrders(token);
    }, 4000);
    return () => clearInterval(id);
  }, [orders, token, refreshCartAndOrders]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function handleSend(textToSend?: string) {
    const msg = (textToSend ?? input).trim();
    if (!msg || !token || sending) return;
    if (!textToSend) setInput("");

    const userMsg: ChatMessage = {
      id: "u-" + Date.now(),
      role: "user",
      content: msg,
    };
    const botId = "a-" + Date.now();
    const botMsg: ChatMessage = {
      id: botId,
      role: "assistant",
      content: "",
      toolTrace: [],
      streaming: true,
    };
    setMessages((prev) => [...prev, userMsg, botMsg]);
    setSending(true);

    try {
      let accText = "";
      const liveTrace: ToolTraceItem[] = [];
      await streamChat(token, msg, sessionId, (evt) => {
        if (evt.type === "tool_start" && evt.tool) {
          setActiveTool(evt.tool);
        } else if (evt.type === "tool_result" && evt.tool) {
          setActiveTool(null);
          liveTrace.push({
            tool: evt.tool,
            args: evt.args || {},
            ok: Boolean(evt.ok),
            duration_ms: evt.duration_ms || 0,
            result: evt.result,
            error: typeof evt.error === "object" ? evt.error : undefined,
          });
          setMessages((prev) =>
            prev.map((m) => (m.id === botId ? { ...m, toolTrace: [...liveTrace] } : m))
          );
        } else if (evt.type === "token" && evt.text) {
          accText += evt.text;
          setMessages((prev) =>
            prev.map((m) => (m.id === botId ? { ...m, content: accText } : m))
          );
        } else if (evt.type === "done") {
          const doneMeta = (evt as { meta?: ChatMessage["meta"] }).meta;
          if (doneMeta) console.debug("[Genie LLM]", doneMeta);
          setMessages((prev) =>
            prev.map((m) =>
              m.id === botId
                ? {
                    ...m,
                    content: evt.reply || accText,
                    toolTrace: evt.tool_trace || liveTrace,
                    streaming: false,
                  }
                : m
            )
          );
          if (evt.cart) setCart(evt.cart);
          if (voiceOut && typeof window !== "undefined" && "speechSynthesis" in window) {
            const plain = (evt.reply || accText).replace(/[*_`#]/g, "");
            window.speechSynthesis.cancel();
            window.speechSynthesis.speak(new SpeechSynthesisUtterance(plain));
          }
        } else if (evt.type === "error") {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === botId
                ? { ...m, content: `Error: ${evt.error}`, streaming: false }
                : m
            )
          );
        }
      });
      await refreshCartAndOrders(token);
    } catch (err) {
      const msgErr = err instanceof Error ? err.message : "Failed to reach Genie";
      setMessages((prev) =>
        prev.map((m) =>
          m.id === botId ? { ...m, content: `Error: ${msgErr}`, streaming: false } : m
        )
      );
    } finally {
      setSending(false);
    }
  }

  if (booting) {
    return (
      <div className="flex min-h-screen items-center justify-center text-sm text-[#C2A4F4]">
        Loading Twiggy Genie...
      </div>
    );
  }

  if (!token || !user) {
    return (
      <>
        <LandingPreview
          onGetStarted={() => setAuthOpen(true)}
          theme={theme}
          onToggleTheme={toggleTheme}
        />
        <AuthModal
          open={authOpen}
          onClose={() => setAuthOpen(false)}
          onAuthenticated={async (newTok, newUser) => {
            localStorage.setItem("twiggy_token", newTok);
            setToken(newTok);
            setUser(newUser);
            resetChat();
            await refreshCartAndOrders(newTok);
          }}
        />
      </>
    );
  }

  return (
    <div className="flex min-h-screen flex-col text-[#F0E8FF]">
      {/* Topbar */}
      <header className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-3 border-b border-[#C2A4F4]/20 bg-[#190B2E]/55 px-5 py-3 backdrop-blur-2xl">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-2xl border border-[#C2A4F4]/40 bg-gradient-to-br from-[#8B4AE3] to-[#4A1D78] text-[#F0E8FF] shadow-[0_6px_20px_rgba(139,74,227,0.45)]">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-base font-semibold tracking-tight text-[#F0E8FF]">Twiggy Genie</h1>
            <p className="text-xs text-[#C2A4F4]">MCP-Powered Safe Food Ordering</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="ghost"
            size="sm"
            onClick={toggleTheme}
            title="Toggle light/dark theme"
          >
            {theme === "dark" ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setVoiceOut((v) => !v)}
            title="Toggle Genie voice read-aloud"
          >
            {voiceOut ? <Volume2 className="h-3.5 w-3.5 text-[#C2A4F4]" /> : <VolumeX className="h-3.5 w-3.5" />}
            {voiceOut ? "Voice On" : "Voice Off"}
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => resetChat("Started a fresh chat! Tell me what you'd like to eat.")}
          >
            <PlusCircle className="h-3.5 w-3.5" /> New Chat
          </Button>
          <Button variant="secondary" size="sm" onClick={() => setProfileOpen(true)}>
            <Settings className="h-3.5 w-3.5" /> Profile
          </Button>
          <Button size="sm" onClick={() => setAuthOpen(true)}>
            <UserCheck className="h-3.5 w-3.5" /> {user?.is_eval ? "Sign In / Up" : "Account"}
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              localStorage.removeItem("twiggy_token");
              setToken("");
              setUser(null);
              setCart(null);
              setOrders([]);
              resetChat();
            }}
          >
            Sign Out
          </Button>
        </div>
      </header>

      {/* Main Grid */}
      <main className="mx-auto grid w-full max-w-7xl flex-1 grid-cols-1 gap-4 p-4 lg:grid-cols-12">
        {/* Chat Column */}
        <section className="flex h-[calc(100vh-110px)] flex-col overflow-hidden rounded-3xl border border-[#C2A4F4]/25 bg-[#190B2E]/55 shadow-[0_12px_40px_rgba(25,11,46,0.45)] backdrop-blur-2xl lg:col-span-8">
          {/* Profile Banner */}
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#C2A4F4]/20 bg-white/[0.04] px-4 py-2.5 text-xs text-[#C2A4F4]">
            {user ? (
              <>
                <span>
                  👤 <b className="text-[#F0E8FF]">{user.name}</b> • 📍 {user.city} ({user.address})
                </span>
                <div className="flex flex-wrap items-center gap-1.5">
                  <Badge className="bg-emerald-500/20 text-emerald-200 border-emerald-400/30">
                    {user.diet.toUpperCase()}
                  </Badge>
                  <Badge className="bg-amber-500/20 text-amber-200 border-amber-400/30">
                    Allergens: {user.allergens.length ? user.allergens.join(", ") : "None"}
                  </Badge>
                  <Badge className="bg-[#8B4AE3]/30 text-[#F0E8FF]">
                    Budget ₹{user.default_budget}
                  </Badge>
                </div>
              </>
            ) : (
              <span>Connecting to Twiggy Genie...</span>
            )}
          </div>

          {/* Messages */}
          <div className="flex-1 space-y-4 overflow-y-auto p-4">
            {messages.map((m) => (
              <div
                key={m.id}
                className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}
              >
                <div
                  className={`max-w-[85%] whitespace-pre-wrap rounded-2xl px-4 py-2.5 text-sm leading-relaxed ${
                    m.role === "user"
                      ? "rounded-br-sm bg-gradient-to-br from-[#8B4AE3] to-[#4A1D78] text-[#F0E8FF] shadow-[0_6px_20px_rgba(139,74,227,0.35)] border border-[#C2A4F4]/30"
                      : "rounded-bl-sm border border-[#C2A4F4]/25 bg-white/[0.08] text-[#F0E8FF] backdrop-blur-xl"
                  }`}
                >
                  {m.content ? (
                    <FormattedText text={m.content} />
                  ) : m.streaming ? (
                    <span className="text-[#C2A4F4]">
                      {activeTool ? `Running ${activeTool}...` : "Thinking..."}
                    </span>
                  ) : (
                    ""
                  )}

                  {m.toolTrace && m.toolTrace.length > 0 && (
                    <details className="mt-3 border-t border-[#C2A4F4]/20 pt-2 text-xs">
                      <summary className="flex cursor-pointer items-center gap-1.5 text-[#C2A4F4] hover:text-[#F0E8FF]">
                        <Wrench className="h-3.5 w-3.5 text-[#C2A4F4]" />
                        <span>{m.toolTrace.length} MCP tool call(s)</span>
                      </summary>
                      <div className="mt-2 space-y-1.5">
                        {m.toolTrace.map((t, idx) => (
                          <div
                            key={idx}
                            className={`rounded-xl border-l-2 bg-[#190B2E]/70 p-2 font-mono text-[11px] ${
                              t.ok ? "border-emerald-400" : "border-red-400"
                            }`}
                          >
                            <div className="flex justify-between">
                              <span className="font-semibold text-[#F0E8FF]">{t.tool}</span>
                              <span className={t.ok ? "text-emerald-300" : "text-red-300"}>
                                {t.ok ? "OK" : "BLOCKED"} • {t.duration_ms}ms
                              </span>
                            </div>
                            <div className="mt-1 truncate text-[#C2A4F4]/80">
                              args: {JSON.stringify(t.args)}
                            </div>
                          </div>
                        ))}
                      </div>
                    </details>
                  )}
                </div>
              </div>
            ))}
            <div ref={chatEndRef} />
          </div>

          {/* Quick Chips */}
          <div className="flex gap-2 overflow-x-auto border-t border-[#C2A4F4]/20 bg-white/[0.03] px-4 py-2">
            {getQuickPrompts(user, cart).map((q) => (
              <button
                key={q}
                onClick={() => handleSend(q)}
                className="whitespace-nowrap rounded-full border border-[#C2A4F4]/30 bg-white/[0.07] px-3.5 py-1 text-xs text-[#F0E8FF] backdrop-blur-md transition hover:border-[#C2A4F4] hover:bg-white/[0.14]"
              >
                {q}
              </button>
            ))}
          </div>

          {/* Input */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
            className="flex gap-2 border-t border-[#C2A4F4]/20 bg-white/[0.04] p-3 backdrop-blur-xl"
          >
            <Button
              type="button"
              variant="secondary"
              size="sm"
              title="Voice input (auto-sends after 2.5s pause)"
              onClick={() => {
                if (listening && recRef.current) {
                  recRef.current.stop();
                  return;
                }
                type SRInstance = {
                  lang: string;
                  continuous: boolean;
                  interimResults: boolean;
                  onresult: (e: {
                    results: ArrayLike<ArrayLike<{ transcript: string }> & { isFinal?: boolean }>;
                  }) => void;
                  onerror: () => void;
                  onend: () => void;
                  start: () => void;
                  stop: () => void;
                };
                const w = window as unknown as {
                  SpeechRecognition?: new () => SRInstance;
                  webkitSpeechRecognition?: new () => SRInstance;
                };
                const SR = w.SpeechRecognition || w.webkitSpeechRecognition;
                if (!SR) {
                  alert("Speech recognition is not supported in this browser.");
                  return;
                }
                const rec = new SR();
                rec.lang = "en-IN";
                rec.continuous = true;
                rec.interimResults = true;
                recRef.current = rec;
                let latestTranscript = "";

                const finalizeAndSend = () => {
                  if (silenceTimerRef.current) {
                    clearTimeout(silenceTimerRef.current);
                    silenceTimerRef.current = null;
                  }
                  try {
                    rec.stop();
                  } catch {
                    // ignore
                  }
                  setListening(false);
                  recRef.current = null;
                  const text = latestTranscript.trim();
                  if (text) {
                    setInput("");
                    handleSend(text);
                  }
                };

                setListening(true);
                rec.onresult = (e) => {
                  let combined = "";
                  for (let i = 0; i < e.results.length; i++) {
                    combined += e.results[i][0].transcript + " ";
                  }
                  latestTranscript = combined.trim();
                  setInput(latestTranscript);
                  if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
                  silenceTimerRef.current = setTimeout(finalizeAndSend, 2500);
                };
                rec.onerror = () => {
                  if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
                  setListening(false);
                  recRef.current = null;
                };
                rec.onend = () => {
                  setListening(false);
                };
                rec.start();
              }}
              className={listening ? "border-red-400 bg-red-500/20 text-red-200 animate-pulse" : ""}
            >
              <Mic className="h-4 w-4" />
            </Button>
            <Input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask Genie in English or Hinglish (e.g. 'spicy paneer under 300')..."
              disabled={sending}
            />
            <Button type="submit" disabled={sending || !input.trim()}>
              <Send className="h-4 w-4" /> Send
            </Button>
          </form>
        </section>

        {/* Sidebar: Live Cart + Order Tracker */}
        <aside className="space-y-4 lg:col-span-4">
          <CartPanel
            cart={cart}
            onViewMenu={() => setMenuOpen(true)}
            onClear={async () => {
              const c = await apiFetch<CartData>("/api/cart/clear", token, { method: "POST" });
              setCart(c);
            }}
            onUpdateQty={async (dishId, qty) => {
              const c = await apiFetch<CartData>(`/api/cart/items/${dishId}`, token, {
                method: "PUT",
                body: JSON.stringify({ quantity: qty }),
              });
              setCart(c);
            }}
            onConfirmOrder={async () => {
              try {
                const prev = await apiFetch<{
                  confirmation_id: string;
                  total_amount: number;
                  requires_high_value_confirm: boolean;
                }>("/api/orders/preview", token, {
                  method: "POST",
                  body: JSON.stringify({}),
                });
                let confirmHighValue = false;
                if (prev.requires_high_value_confirm) {
                  const ok = window.confirm(
                    `Order total is ₹${prev.total_amount} (above ₹2,000). Confirm placing this high-value order?`
                  );
                  if (!ok) return;
                  confirmHighValue = true;
                }
                await apiFetch("/api/orders", token, {
                  method: "POST",
                  body: JSON.stringify({
                    confirmation_id: prev.confirmation_id,
                    confirm_high_value: confirmHighValue,
                  }),
                });
                await refreshCartAndOrders(token);
              } catch (err) {
                alert(err instanceof Error ? err.message : "Could not place order");
              }
            }}
          />
          <OrdersPanel
            orders={orders}
            onRefresh={() => refreshCartAndOrders(token)}
            onCancel={async (oid) => {
              await apiFetch(`/api/orders/${oid}/cancel`, token, { method: "POST" });
              await refreshCartAndOrders(token);
            }}
          />
        </aside>
      </main>

      <AuthModal
        open={authOpen}
        onClose={() => setAuthOpen(false)}
        onAuthenticated={async (newTok, newUser) => {
          localStorage.setItem("twiggy_token", newTok);
          setToken(newTok);
          setUser(newUser);
          resetChat();
          await refreshCartAndOrders(newTok);
        }}
      />

      <ProfileModal
        open={profileOpen}
        token={token}
        user={user}
        onClose={() => setProfileOpen(false)}
        onUpdated={(u) => setUser(u)}
      />

      <MenuModal
        open={menuOpen}
        token={token}
        restaurantId={cart?.restaurant_id || null}
        restaurantName={cart?.restaurant_name || null}
        onClose={() => setMenuOpen(false)}
        onCartUpdated={(updated) => setCart(updated)}
      />
    </div>
  );
}
