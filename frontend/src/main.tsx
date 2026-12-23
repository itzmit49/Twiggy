import { Voice } from "./Voice";
import { Button } from "./button";
import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { motion } from "framer-motion";
import { Soup, ShoppingBag, ArrowUp, ShieldCheck } from "lucide-react";
import "./style.css";
import "./phase2.css";
import { DishArt } from "./DishArt";
const base = import.meta.env.VITE_API_URL || "";
const initial = {
  diet: "veg",
  allergens: ["peanuts"],
  budget: 500,
  city: "Bangalore",
  address: "Bangalore pickup",
  name: "Guest",
};
function App() {
  const [token, T] = useState(sessionStorage.token || ""),
    [p, P] = useState(initial),
    [cart, C] = useState<any>({ items: [] }),
    [review, R] = useState<any>(),
    [food, F] = useState<any[]>([]),
    [orders, O] = useState<any[]>([]),
    [text, X] = useState(""),
    [status, S] = useState(""),
    [sid, I] = useState(""),
    [dictated, dictate] = useState(false),
    [logs, L] = useState<{ role: string; body: string }[]>([]),
    [history, H] = useState<any[]>([]),
    [busy, B] = useState(false),
    [panel, D] = useState(""),
    [swap, W] = useState(""),
    [email, E] = useState(""),
    [password, A] = useState(""),
    [query, Q] = useState("");
  const [memory, M] = useState<any>(),
    [activity, J] = useState<string[]>([]),
    [plan, V] = useState<any>();
  useEffect(() => {
    if (!panel) return;
    const trigger = document.activeElement as HTMLElement;
    const drawer = document.querySelector("aside.open") as HTMLElement;
    drawer?.querySelector<HTMLButtonElement>("button.mobile")?.focus();
    function keys(e: KeyboardEvent) {
      if (e.key === "Escape") D("");
      if (e.key === "Tab" && drawer) {
        const nodes = Array.from(
          drawer.querySelectorAll<HTMLElement>(
            "button:not(:disabled),input,summary,select",
          ),
        ).filter((n) => n.offsetWidth);
        if (document.activeElement === nodes.at(-1) && !e.shiftKey) {
          e.preventDefault();
          nodes[0]?.focus();
        } else if (e.shiftKey && document.activeElement === nodes[0]) {
          e.preventDefault();
          nodes.at(-1)?.focus();
        }
      }
    }
    window.addEventListener("keydown", keys);
    return () => {
      window.removeEventListener("keydown", keys);
      trigger?.focus();
    };
  }, [panel]);
  useEffect(() => {
    if (review) document.querySelector<HTMLElement>(".review")?.focus();
  }, [review]);
  const [invite, setInvite] = useState("");
  const [guestCode, setGuestCode] = useState(
    () => new URLSearchParams(location.hash.slice(1)).get("join") || "",
  );
  async function contribute(id: string) {
    const result = await get("groups/contribute", {
      invitation: guestCode,
      dish_id: id,
      quantity: 1,
    });
    S(
      result.error
        ? "Contribution declined. " + result.error.replaceAll("_", " ")
        : "Added to shared cart. Your subtotal is INR " + result.subtotal,
    );
  }
  async function request(
    path: string,
    data?: any,
    method = data ? "POST" : "GET",
  ) {
    const r = await fetch(base + "/api/" + path, {
      method,
      headers: {
        Authorization: "Bearer " + token,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(data),
    });
    if (!r.ok) {
      if (r.status === 401) {
        sessionStorage.clear();
        T("");
      }
      throw Error("Request failed (" + r.status + "). Check your details.");
    }
    return r;
  }
  async function get(path: string, data?: any, method?: string) {
    return (await request(path, data, method)).json();
  }
  async function auth(path: string) {
    try {
      let profile = {
        ...p,
        allergens: p.allergens.map((x) => x.trim()).filter(Boolean),
      };
      const data =
        path === "eval/token"
          ? profile
          : path === "signup"
            ? { email, password, profile }
            : { email, password };
      const res = await get(path, data);
      sessionStorage.token = res.token;
      T(res.token);
      S("");
      A("");
    } catch (e) {
      S(String(e));
    }
  }
  useEffect(() => {
    if (!token) return;
    function sync() {
      refresh().catch(() => S("Refresh failed. Please sign in again."));
    }
    window.addEventListener("focus", sync);
    return () => window.removeEventListener("focus", sync);
  }, [token]);
  async function refresh() {
    const next = await get("view_cart", {});
    C((current) => (current.version > next.version ? current : next));
    R((current) =>
      current && current.version < next.version ? null : current,
    );
    H(await get("sessions"));
  }
  useEffect(() => {
    if (token) {
      get("me").then(P);
      refresh();
      get("search_restaurants", {}).then((x) => F(x.dishes));
    }
  }, [token]);
  useEffect(() => {
    if (!orders.some((o) => !["DELIVERED", "CANCELLED"].includes(o.status)))
      return;
    const abort = new AbortController();
    for (const o of orders.filter(
      (x) => !["DELIVERED", "CANCELLED"].includes(x.status),
    )) {
      fetch(base + "/api/track/" + o.order_id, {
        headers: { Authorization: "Bearer " + token },
        signal: abort.signal,
      })
        .then((r) =>
          read(r, (_, v) =>
            O((old) => old.map((x) => (x.order_id === v.order_id ? v : x))),
          ),
        )
        .catch(() => {
          if (!abort.signal.aborted)
            S("Tracking paused. Open My orders to refresh.");
        });
    }
    return () => abort.abort();
  }, [orders.map((o) => o.order_id).join(), token]);
  async function read(r: Response, handle: (k: string, d: any) => void) {
    if (!r.ok || !r.body) throw Error("Could not open the live stream.");
    const reader = r.body!.pipeThrough(new TextDecoderStream()).getReader();
    let buf = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += value;
      const parts = buf.split("\n\n");
      buf = parts.pop()!;
      for (const part of parts) {
        const [k, d] = part.split("\n");
        handle(k.slice(7), JSON.parse(d.slice(6)));
      }
    }
  }
  async function send(
    action = "",
    args: any = {},
    message = "",
    fromVoice = false,
  ) {
    if (busy) return;
    B(true);
    J([]);
    V(null);
    S("");
    R(null);
    D("");
    X("");
    let reply = "";
    const before = message ? [...logs, { role: "user", body: message }] : logs;
    dictate(false);
    L(before);
    try {
      await read(
        await request("chat", {
          session: sid,
          text: message,
          action,
          args,
          dictated: fromVoice,
        }),
        (k, v) => {
          if (k === "message_start") I(v);
          if (k === "tool_start") J((old) => [...old, v.replaceAll("_", " ")]);
          if (k === "tool_start") S(v.replaceAll("_", " ") + "…");
          if (k === "tool_error") {
            S(
              (
                {
                  ALLERGEN_CONFLICT:
                    "The allergen label conflicts with your profile or is unknown.",
                  DIET_VIOLATION: "That dish does not fit your diet.",
                  BUDGET_EXCEEDED:
                    "That would exceed your limit including delivery.",
                  SINGLE_RESTAURANT: "Choose dishes from one kitchen per cart.",
                  CART_CHANGED: "The cart changed. Review it again.",
                  NO_FEASIBLE_COMBINATION:
                    "No kitchen can serve that many within your limits. Try fewer portions.",
                } as Record<string, string>
              )[v] || v.replaceAll("_", " "),
            );
            if (v === "NO_FEASIBLE_COMBINATION") F([]);
          }
          if (k === "text_delta") {
            reply += v;
            L([...before, { role: "assistant", body: reply }]);
          }
          if (k === "confirmation_required") R(v);
          if (k === "tool_result") {
            S("");
            const d = v.data;
            if (v.name === "optimize_cart") V(d);
            if (v.name === "history" && !d.orders.length) S("No orders yet.");
            if (d.meal) S(d.meal + " ideas for Bangalore");
            if (d.dishes) {
              F(d.dishes);
              if (!d.dishes.length) S("No matches within your limits.");
            }
            if (d.orders) O(d.orders);
            if (d.order_id) {
              O([d]);
              setInvite("");
            }
            if (d.cart_id && !d.order_id)
              C((old) => (old.version > d.version ? old : d));
          }
          if (k === "cart_updated") {
            W("");
            if (v.cart_id && !v.order_id)
              C((old) => (old.version > v.version ? old : v));
            else if (v.order_id)
              C({
                items: [],
                total: 0,
                fees: 0,
                subtotal: 0,
                eta: 0,
                budget: p.budget,
                version: v.version + 1,
                safe: true,
                within_budget: true,
              });
          }
        },
      );
      await refresh();
    } catch (e) {
      S(String(e));
    } finally {
      B(false);
    }
  }
  const edit = (dish_id: string, quantity = 1, action = "add") =>
    send("add_to_cart", {
      dish_id,
      quantity,
      action,
      replace_id: swap || null,
    });
  const profile = (
    <div className="grid gap-2">
      {(["name", "city", "address"] as const).map((k) => (
        <label key={k}>
          {k}
          <input
            value={p[k]}
            onChange={(e) => P({ ...p, [k]: e.target.value })}
          />
        </label>
      ))}
      <label>
        Diet
        <select
          value={p.diet}
          onChange={(e) => P({ ...p, diet: e.target.value })}
        >
          {["veg", "jain", "eggetarian", "nonveg"].map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
      </label>
      <label>
        Allergies, comma separated
        <input
          value={p.allergens.join(",")}
          onChange={(e) => P({ ...p, allergens: e.target.value.split(",") })}
        />
      </label>
      <label>
        Budget ₹
        <input
          type="number"
          value={p.budget}
          onChange={(e) => P({ ...p, budget: +e.target.value })}
        />
      </label>
    </div>
  );
  const logo = (
    <strong className="flex items-center gap-2 text-xl">
      <Soup color="#bd4319" />
      Twiggy Genie
    </strong>
  );
  if (!token)
    return (
      <main className="welcome">
        {logo}
        <h1>
          Your food.
          <br />
          Your rules.
        </h1>
        <p>Explore a synthetic Bangalore menu.</p>
        {profile}
        <Button onClick={() => auth("eval/token")}>Explore as guest</Button>
        <details>
          <summary>Sign in or register</summary>
          <input
            aria-label="Email"
            placeholder="Email"
            onChange={(e) => E(e.target.value)}
          />
          <input
            aria-label="Password"
            autoComplete="current-password"
            type="password"
            placeholder="Password"
            onChange={(e) => A(e.target.value)}
          />
          <button onClick={() => auth("login")}>Sign in</button>
          <button onClick={() => auth("signup")}>Register</button>
        </details>
        {status}
      </main>
    );
  return (
    <div className="shell">
      <aside className={panel === "menu" ? "open" : ""}>
        {logo}
        <button
          onClick={() => {
            I("");
            L([]);
            R(null);
            D("");
            O([]);
          }}
        >
          ＋ New conversation
        </button>
        <button onClick={() => send("history")}>My orders</button>
        <details>
          <summary>Profile & preferences</summary>
          {profile}
          <button
            onClick={async () => {
              P(
                await get(
                  "me",
                  {
                    ...p,
                    allergens: p.allergens.map((x) => x.trim()).filter(Boolean),
                  },
                  "PUT",
                ),
              );
              R(null);
              refresh();
              send("search_restaurants");
            }}
          >
            Save changes
          </button>
        </details>
        <details
          onToggle={async (e) => {
            if (e.currentTarget.open) M(await get("preferences"));
          }}
        >
          <summary>Taste preferences</summary>
          {memory && (
            <>
              <p>
                Typical spend{" "}
                {memory.typical_budget
                  ? "INR " + memory.typical_budget
                  : "pending delivery"}
              </p>
              <p>
                {Object.keys(memory.cuisines).join(", ") ||
                  "No favorite cuisines yet"}
              </p>
              <p>Favorite heat {memory.spice ?? "unknown"}</p>
              <form
                className="grid"
                onSubmit={async (e) => {
                  e.preventDefault();
                  const fd = new FormData(e.currentTarget);
                  M(
                    await get(
                      "preferences",
                      {
                        cuisine: fd.get("cuisine"),
                        spice:
                          fd.get("heat") === "" ? null : Number(fd.get("heat")),
                      },
                      "PUT",
                    ),
                  );
                  S("Preferences saved");
                }}
              >
                <input
                  name="cuisine"
                  aria-label="Preferred cuisine"
                  placeholder="Preferred cuisine"
                  defaultValue={memory.explicit.cuisine}
                />
                <input
                  name="heat"
                  type="number"
                  min="0"
                  max="3"
                  aria-label="Preferred heat"
                  placeholder="Heat 0 to 3"
                  defaultValue={memory.explicit.spice}
                />
                <button>Save preferences</button>
              </form>
            </>
          )}
        </details>
        <button onClick={() => send("similar")}>Like my last order</button>
        <button onClick={() => send("usual")}>My usual</button>
        <button
          onClick={async () => {
            await get("preferences", undefined, "DELETE");
            M(undefined);
            F([]);
            S("Preferences cleared");
          }}
        >
          Forget favorites
        </button>
        <details>
          <summary>MCP connection</summary>
          <small>{base || "http://127.0.0.1:8000"}/mcp · Bearer</small>
        </details>
        <button
          onClick={async () => {
            await get("logout", {});
            sessionStorage.clear();
            location.reload();
          }}
        >
          Sign out
        </button>
        <h3>Conversations</h3>
        {history.map((h) => (
          <button
            key={h.id}
            onClick={async () => {
              I(h.id);
              L(await get("sessions/" + h.id));
              D("");
              R(null);
            }}
          >
            {new Date(h.created).toLocaleString()}
          </button>
        ))}
        <button className="mobile" onClick={() => D("")}>
          Close
        </button>
      </aside>
      <main>
        <header className="mobile">
          <button onClick={() => D("menu")}>☰ Genie</button>
          <button onClick={() => D("cart")}>
            <ShoppingBag size={16} /> ₹{cart.total}
          </button>
        </header>
        <div className="content">
          <small>{p.city} · Development menu</small>
          <h1>Hungry, {p.name}?</h1>
          <p className="safe">
            <ShieldCheck size={17} /> {p.diet} · Excluding{" "}
            {p.allergens.join(", ") || "no allergens"}
          </p>
          <div className="flex flex-wrap gap-2">
            <button onClick={() => send("search_restaurants")}>
              Browse all
            </button>
            <button
              onClick={() =>
                send("search_restaurants", {
                  spice: 3,
                  max_eta: 30,
                  budget: 299,
                })
              }
            >
              Spicy under ₹300
            </button>
            <button
              onClick={() => send("search_restaurants", { diet: "jain" })}
            >
              Jain friendly
            </button>
            <button onClick={() => send("optimize_cart", { quantity: 2 })}>
              Plan for two
            </button>
            <button onClick={() => send("meal")}>Ideas for now</button>
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              send("search_restaurants", { query });
            }}
          >
            <input
              aria-label="Search menu"
              placeholder="Find a dish or restaurant"
              value={query}
              onChange={(e) => Q(e.target.value)}
            />
            <button>Search</button>
          </form>
          {logs.slice(-5).map((x, i) => (
            <p
              className={"bubble" + (x.role === "assistant" ? "" : " mine")}
              key={i}
            >
              {x.body}
            </p>
          ))}
          {activity.length > 0 && (
            <small>
              {busy ? "Working" : "Tools used"} · {activity.join(" → ")}
            </small>
          )}
          <p role="status" aria-live="polite" aria-atomic="true">
            {status}
          </p>
          {plan && (
            <p>
              {plan.restaurant} ?{" "}
              {plan.dishes.map((x) => x.quantity + " ? " + x.name).join(", ")} ?
              INR {plan.total} with delivery. Suggested meal only.
            </p>
          )}
          {review && (
            <article className="review" tabIndex={-1}>
              <h2>Review order</h2>
              {review.items.map((x) => (
                <p key={x.dish_id}>
                  {x.quantity} × {x.name}
                </p>
              ))}
              <p>
                {review.address} · ~{review.eta} min · ₹{review.total}
              </p>
              <button
                className="primary"
                onClick={() =>
                  send(
                    "",
                    {},
                    review.high_value_required
                      ? "Approve high value"
                      : "Confirm order",
                  )
                }
              >
                {review.high_value_required
                  ? "Approve high value"
                  : "Confirm order"}
              </button>
              <button
                onClick={async () => {
                  R(null);
                  if (sid) await get("sessions/" + sid + "/dismiss", {});
                  D("cart");
                }}
              >
                Edit cart
              </button>
            </article>
          )}
          {orders.map((o) => (
            <article key={o.order_id}>
              <small>Simulated delivery · ₹{o.total}</small>
              <h2>
                {o.restaurant} · {o.status}
              </h2>
              <p>{o.items.map((x) => x.name).join(", ")}</p>
              <div className="timeline">
                {(o.status === "CANCELLED"
                  ? ["CANCELLED"]
                  : [
                      "PLACED",
                      "ACCEPTED",
                      "PREPARING",
                      "OUT_FOR_DELIVERY",
                      "DELIVERED",
                    ]
                ).map((k) => (
                  <small
                    key={k}
                    className={
                      o.timeline.some((x) => x.status === k)
                        ? "safe"
                        : "opacity-40"
                    }
                  >
                    {k}{" "}
                  </small>
                ))}
              </div>
              {["PLACED", "ACCEPTED"].includes(o.status) && (
                <button
                  onClick={() => send("cancel_order", { order_id: o.order_id })}
                >
                  Cancel order
                </button>
              )}
            </article>
          ))}
          {swap && (
            <button onClick={() => W("")}>
              Choose replacement · Cancel swap
            </button>
          )}
          {guestCode && (
            <article>
              Shared order. Each contribution adds one portion. Your host checks
              out. Cross-contact is possible.
              <button
                onClick={() => {
                  setGuestCode("");
                  window.history.replaceState(null, "", location.pathname);
                }}
              >
                Leave invite
              </button>
            </article>
          )}
          <section>
            {food.map((x) => (
              <motion.article
                initial={{ opacity: 0, y: 5 }}
                animate={{ opacity: 1, y: 0 }}
                key={x.dish_id}
              >
                <DishArt name={x.name} />
                <small>
                  ★ {x.rating} · ~{x.eta} min
                </small>
                <h2>{x.name}</h2>
                <p>{x.restaurant}</p>
                <p>
                  {x.diet} · Heat {x.spice}/3
                </p>
                <p>
                  Allergens · {x.allergens?.join(", ") ?? "Unknown"}
                  {x.allergens?.length === 0 ? "None listed" : ""}
                </p>
                <button
                  disabled={busy}
                  onClick={() =>
                    edit(
                      x.dish_id,
                      swap
                        ? cart.items.find((item) => item.dish_id === swap)
                            ?.quantity || 1
                        : 1,
                      swap ? "swap" : "add",
                    )
                  }
                >
                  {swap ? "Replace" : "Add"} · ₹{x.price}
                </button>
                {guestCode && (
                  <button disabled={busy} onClick={() => contribute(x.dish_id)}>
                    Share {x.name}
                  </button>
                )}
              </motion.article>
            ))}
          </section>
        </div>
        <form
          className="composer"
          onSubmit={(e) => {
            e.preventDefault();
            if (
              dictated &&
              /^(yes|haan|confirm|place|approve|ऑर्डर|हाँ)/i.test(text.trim())
            ) {
              S("Use the review controls to confirm a purchase.");
              return;
            }
            if (text.trim()) send("", {}, text, dictated);
          }}
        >
          <Voice
            answer={
              logs.filter((x) => x.role === "assistant").at(-1)?.body || ""
            }
            onTranscript={(s) => {
              dictate(true);
              X(s);
            }}
          />
          <input
            aria-label="Message Genie"
            value={text}
            onChange={(e) => X(e.target.value)}
            placeholder="Ask Genie about food…"
          />
          <button aria-label="Send" disabled={busy} className="primary">
            <ArrowUp />
          </button>
        </form>
      </main>
      <aside className={panel === "cart" ? "open" : ""}>
        <button className="mobile" onClick={() => D("")}>
          Close
        </button>
        <h2>Your cart</h2>
        <details>
          <summary>Group order</summary>
          <p>
            One link per guest, valid for 15 minutes. Only you can check out.
            Shared food can involve cross-contact.
          </p>
          <button
            onClick={async () => {
              const x = await get("groups/invite", {});
              setInvite(location.origin + "/#join=" + x.invitation);
            }}
          >
            Invite guest
          </button>
          {invite && (
            <input
              aria-label="Guest link"
              readOnly
              value={invite}
              onFocus={(e) => e.target.select()}
            />
          )}
          <button onClick={() => refresh()}>Refresh group cart</button>
          <button
            onClick={async () => {
              await get("groups", undefined, "DELETE");
              setInvite("");
              R(null);
              refresh();
            }}
          >
            End group and remove contributions
          </button>
        </details>
        {!cart.items.length && (
          <p>Choose a dish to start. Delivery is INR 20 per order.</p>
        )}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            send("set_budget", {
              budget: Number(new FormData(e.currentTarget).get("budget")),
            });
          }}
        >
          <input
            type="number"
            name="budget"
            min="1"
            required
            placeholder="Order limit"
            aria-label="Order limit"
          />
          <button disabled={busy}>Set limit</button>
        </form>
        {cart.items.map((x) => (
          <div key={x.dish_id}>
            <b>{x.name}</b>
            <p>₹{x.price * x.quantity}</p>
            <button
              aria-label={"Decrease " + x.name}
              onClick={() =>
                edit(
                  x.dish_id,
                  Math.max(1, x.quantity - 1),
                  x.quantity === 1 ? "remove" : "set",
                )
              }
            >
              −
            </button>{" "}
            {x.quantity}{" "}
            <button
              aria-label={"Increase " + x.name}
              onClick={() => edit(x.dish_id, x.quantity + 1, "set")}
            >
              +
            </button>
            <button
              onClick={() => {
                W(x.dish_id);
                D("");
              }}
            >
              Swap
            </button>
          </div>
        ))}
        <p>
          Subtotal ₹{cart.subtotal} · Delivery ₹{cart.fees}
        </p>
        <h2>Total ₹{cart.total}</h2>
        <progress
          aria-label="Budget used"
          data-warning={!cart.within_budget}
          max={cart.budget}
          value={cart.total}
        />
        <p>
          Budget ₹{cart.budget} · ~{cart.eta} min
        </p>
        <p className="safe">
          {!cart.items.length
            ? ""
            : cart.safe
              ? "Catalogue checks passed"
              : cart.warnings?.join(", ")}
        </p>
        <small>Catalogue labels cannot rule out cross-contact.</small>
        <button
          className="primary"
          disabled={busy || !cart.items.length || !cart.safe}
          onClick={() => send("preview_order")}
        >
          Review order
        </button>
        <button onClick={() => edit("", 1, "clear")}>Clear cart</button>
      </aside>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
