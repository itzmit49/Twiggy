import { Button } from "./button";
import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { motion } from "framer-motion";
import { Soup, ShoppingBag, ArrowUp, ShieldCheck } from "lucide-react";
import "./style.css";
const base = import.meta.env.VITE_API_URL || "";
const initial = {
  diet: "veg",
  allergens: ["peanuts"],
  budget: 500,
  city: "Bangalore",
  address: "Development pickup",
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
    [logs, L] = useState<string[]>([]),
    [history, H] = useState<any[]>([]),
    [busy, B] = useState(false),
    [panel, D] = useState(""),
    [swap, W] = useState(""),
    [email, E] = useState(""),
    [password, A] = useState(""),
    [query, Q] = useState("");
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
  async function refresh() {
    C(await get("view_cart", {}));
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
        .catch(() => {});
    }
    return () => abort.abort();
  }, [orders.map((o) => o.order_id).join(), token]);
  async function read(r: Response, handle: (k: string, d: any) => void) {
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
  async function send(action = "", args: any = {}, message = "") {
    if (busy) return;
    B(true);
    S("");
    R(null);
    D("");
    X("");
    let reply = "";
    const before = [...logs, message || action.replaceAll("_", " ")];
    L(before);
    try {
      await read(
        await request("chat", { session: sid, text: message, action, args }),
        (k, v) => {
          if (k === "message_start") I(v);
          if (k === "tool_start") S(v.replaceAll("_", " ") + "…");
          if (k === "tool_error") S(v.replaceAll("_", " "));
          if (k === "text_delta") {
            reply += v;
            L([...before, reply]);
          }
          if (k === "confirmation_required") R(v);
          if (k === "tool_result") {
            S("");
            const d = v.data;
            if (d.dishes) {
              F(d.dishes);
              if (!d.dishes.length) S("No matches within your limits.");
            }
            if (d.orders) O(d.orders);
            if (d.order_id) O([d]);
            if (d.cart_id && !d.order_id) C(d);
          }
          if (k === "cart_updated") {
            W("");
            refresh();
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
              P(await get("me", p, "PUT"));
              R(null);
              refresh();
              send("search_restaurants");
            }}
          >
            Save changes
          </button>
        </details>
        <button onClick={() => send("usual")}>My usual</button>
        <button
          onClick={async () => {
            await get("preferences", undefined, "DELETE");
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
              L((await get("sessions/" + h.id)).map((x) => x.body));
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
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              send("search_restaurants", { query });
            }}
          >
            <input
              placeholder="Find a dish or restaurant"
              value={query}
              onChange={(e) => Q(e.target.value)}
            />
            <button>Search</button>
          </form>
          {logs.slice(-5).map((x, i) => (
            <p key={i}>{x}</p>
          ))}
          <p role="status">{status}</p>
          {review && (
            <article>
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
                onClick={() => {
                  R(null);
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
          <section>
            {food.map((x) => (
              <motion.article
                initial={{ opacity: 0, y: 5 }}
                animate={{ opacity: 1, y: 0 }}
                key={x.dish_id}
              >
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
                  onClick={() => edit(x.dish_id, 1, swap ? "swap" : "add")}
                >
                  {swap ? "Replace" : "Add"} · ₹{x.price}
                </button>
              </motion.article>
            ))}
          </section>
        </div>
        <form
          className="composer"
          onSubmit={(e) => {
            e.preventDefault();
            if (text.trim()) send("", {}, text);
          }}
        >
          <input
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
            <button onClick={() => edit(x.dish_id, x.quantity + 1, "set")}>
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
        <progress max={cart.budget} value={cart.total} />
        <p>
          Budget ₹{cart.budget} · ~{cart.eta} min
        </p>
        <p className="safe">
          {cart.safe ? "Catalogue checks passed" : cart.warnings?.join(", ")}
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
