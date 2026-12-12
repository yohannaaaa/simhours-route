// pi-route: a model-routing extension for the Pi coding agent.
//
// Two models: A (strong, expensive) and B (cheap). The policy in policy.json decides
// which one serves each turn. Every decision is written to a JSONL trace, and a
// receipt (requests, tokens, reference cost, switches) is written when the run settles.
//
// Modes (policy.mode, or the PI_ROUTE_MODE environment variable):
//   "off"   - the extension does nothing at all (true off switch).
//   "pin-a" - always A, with pacing and tracing only (Config A).
//   "pin-b" - always B, with pacing and tracing only (Config B).
//   "route" - the routing policy below (Config Best).

import * as fs from "node:fs";
import * as path from "node:path";

type ModelRef = { provider: string; id: string; label: string };
type Price = { input: number; output: number; cacheRead: number; checked: string; source: string };
type Policy = {
  mode: "off" | "pin-a" | "pin-b" | "route";
  models: { A: ModelRef; B: ModelRef };
  prices: { A: Price; B: Price };
  pacing: { A: { rpm: number; tpm?: number }; B: { rpm: number; tpm?: number } };
  budgets: { maxRequestsB: number; maxRequestsA: number };
  stepUp: { consecutiveToolErrors: number; onStatus: number[]; noProgressTurns: number };
  stepDown: { minTurnsOnA: number; requireColdCache: boolean; cacheTtlSeconds: number };
  expectedOutputTokens: number;
  traceDir: string;
};

const HERE = path.dirname(new URL(import.meta.url).pathname);

function loadPolicy(): Policy {
  const p = process.env.PI_ROUTE_POLICY || path.join(HERE, "policy.json");
  const policy = JSON.parse(fs.readFileSync(p, "utf8")) as Policy;
  const envMode = process.env.PI_ROUTE_MODE as Policy["mode"] | undefined;
  if (envMode) policy.mode = envMode;
  if (process.env.PI_ROUTE_TRACE_DIR) policy.traceDir = process.env.PI_ROUTE_TRACE_DIR;
  return policy;
}

export default function (pi: any) {
  let policy: Policy;
  try {
    policy = loadPolicy();
  } catch (e) {
    console.error(`[pi-route] could not load policy, staying off: ${e}`);
    return;
  }
  if (policy.mode === "off") return; // off switch: register nothing

  fs.mkdirSync(policy.traceDir, { recursive: true });
  const traceFile = path.join(policy.traceDir, "route-trace.jsonl");
  const receiptFile = path.join(policy.traceDir, "route-receipt.json");
  const trace = (kind: string, data: Record<string, unknown> = {}) => {
    try {
      fs.appendFileSync(traceFile, JSON.stringify({ t: new Date().toISOString(), kind, ...data }) + "\n");
    } catch { /* tracing must never break the run */ }
  };

  // ---- state ---------------------------------------------------------------
  const st = {
    active: (policy.mode === "pin-a" ? "A" : "B") as "A" | "B",
    turn: 0,
    turnsOnActive: 0,
    requests: { A: 0, B: 0 },
    status: { A: {} as Record<string, number>, B: {} as Record<string, number> },
    tokens: {
      A: { input: 0, output: 0, cacheRead: 0 },
      B: { input: 0, output: 0, cacheRead: 0 },
    },
    lastRequestAt: { A: 0, B: 0 },
    sent: { A: [] as Array<[number, number]>, B: [] as Array<[number, number]> }, // [time, input tokens]
    lastServedAt: { A: 0, B: 0 },
    coolUntil: { A: 0, B: 0 },
    consecutiveToolErrors: 0,
    turnsWithoutEdit: 0,
    lastContextTokens: 0,
    switches: [] as Array<Record<string, unknown>>,
    pendingSwitch: null as null | { to: "A" | "B"; reason: string },
    manual: false,
  };

  const other = (m: "A" | "B") => (m === "A" ? "B" : "A");
  const refOf = (m: "A" | "B") => policy.models[m];
  const which = (model: any): "A" | "B" | null => {
    if (!model) return null;
    for (const k of ["A", "B"] as const) {
      const r = refOf(k);
      if (model.provider === r.provider && model.id === r.id) return k;
    }
    return null;
  };

  // Stay-vs-switch estimate for the next request, in dollars at published prices.
  // Staying on a warm cache pays cacheRead for the prefix; switching pays full input
  // on the other model because its cache is cold.
  function estimate(from: "A" | "B", to: "A" | "B") {
    const ctx = st.lastContextTokens;
    const out = policy.expectedOutputTokens;
    const pf = policy.prices[from];
    const pt = policy.prices[to];
    const warm = (Date.now() - st.lastServedAt[from]) / 1000 < policy.stepDown.cacheTtlSeconds;
    const stay = ((warm ? ctx * pf.cacheRead : ctx * pf.input) + out * pf.output) / 1e6;
    const toWarm = (Date.now() - st.lastServedAt[to]) / 1000 < policy.stepDown.cacheTtlSeconds;
    const sw = ((toWarm ? ctx * pt.cacheRead : ctx * pt.input) + out * pt.output) / 1e6;
    return { contextTokens: ctx, stayUsd: stay, switchUsd: sw, fromCacheWarm: warm, toCacheWarm: toWarm };
  }

  async function switchTo(to: "A" | "B", reason: string, ctx: any) {
    if (to === st.active) return true;
    const ref = refOf(to);
    const model = ctx?.modelRegistry?.find?.(ref.provider, ref.id);
    if (!model) {
      trace("switch_failed", { to, reason, why: "model not in registry", ref });
      return false;
    }
    const est = estimate(st.active, to);
    const ok = await pi.setModel(model);
    const rec = { turn: st.turn, from: st.active, to, reason, ok, ...est };
    trace("switch", rec);
    if (ok) {
      st.switches.push(rec);
      st.active = to;
      st.turnsOnActive = 0;
    }
    return ok;
  }

  function budgetLeft(m: "A" | "B") {
    const max = m === "A" ? policy.budgets.maxRequestsA : policy.budgets.maxRequestsB;
    return max - st.requests[m];
  }

  // ---- the routing decision, made between turns ------------------------------
  function decide(): { to: "A" | "B"; reason: string } | null {
    if (st.manual) return null;
    if (policy.mode === "pin-a" || policy.mode === "pin-b") return null;
    const now = Date.now();
    const cur = st.active;

    // Step up (B -> A)
    if (cur === "B") {
      if (budgetLeft("B") <= 0) return { to: "A", reason: "B request budget spent" };
      if (st.coolUntil.B > now) return { to: "A", reason: "B rate-limited or unavailable" };
      if (st.consecutiveToolErrors >= policy.stepUp.consecutiveToolErrors)
        return { to: "A", reason: `${st.consecutiveToolErrors} tool errors in a row on B` };
      if (st.turnsWithoutEdit >= policy.stepUp.noProgressTurns)
        return { to: "A", reason: `${st.turnsWithoutEdit} turns on B without an edit` };
      return null;
    }

    // Step down (A -> B): only when A is unavailable, or when B has budget, A has had
    // its minimum turns, and the cost estimate says switching is cheaper than staying.
    if (st.coolUntil.A > now && budgetLeft("B") > 0 && st.coolUntil.B <= now)
      return { to: "B", reason: "A rate-limited or unavailable" };
    if (budgetLeft("B") <= 0 || st.coolUntil.B > now) return null;
    if (st.turnsOnActive < policy.stepDown.minTurnsOnA) return null;
    if (st.consecutiveToolErrors > 0) return null;
    const est = estimate("A", "B");
    if (policy.stepDown.requireColdCache && est.fromCacheWarm) return null;
    if (est.switchUsd < est.stayUsd) return { to: "B", reason: "A made progress; switching is cheaper than staying" };
    return null;
  }

  // ---- hooks -----------------------------------------------------------------
  pi.on("session_start", async (_e: any, ctx: any) => {
    const m = which(ctx?.model);
    trace("session_start", { mode: policy.mode, startModel: ctx?.model?.id, startProvider: ctx?.model?.provider });
    if (policy.mode === "pin-a") await switchTo("A", "pinned to A", ctx);
    else if (policy.mode === "pin-b" || policy.mode === "route") {
      if (m !== "B") {
        st.active = m ?? "A";
        await switchTo("B", policy.mode === "route" ? "route: start on the cheap model" : "pinned to B", ctx);
      }
    }
  });

  // Pace requests so a free tier's requests-per-minute limit is not hit.
  // Gemini 3+ rejects history whose functionCall parts have no thought signature
  // (400 INVALID_ARGUMENT). Calls written by the other model never have one, so after
  // a switch onto Gemini we mark those foreign calls with Google's documented bypass
  // value. Gemini's own calls keep their real signatures untouched.
  const BYPASS = "skip_thought_signature_validator";
  function patchForeignSignatures(payload: any): number {
    const contents = payload?.contents;
    if (!Array.isArray(contents)) return 0;
    let n = 0;
    for (const c of contents) {
      if (c?.role !== "model" || !Array.isArray(c.parts)) continue;
      for (const p of c.parts) {
        if (p?.functionCall && !p.thoughtSignature && !p.thought_signature) {
          p.thoughtSignature = BYPASS;
          n += 1;
        }
      }
    }
    return n;
  }

  pi.on("before_provider_request", async (e: any, ctx: any) => {
    const m = which(ctx?.model) ?? st.active;
    let payload: any = undefined;
    if (policy.mode !== "pin-a" && ctx?.model?.provider === "google") {
      const n = patchForeignSignatures(e?.payload);
      if (n > 0) {
        trace("signature_patch", { model: m, functionCallsPatched: n });
        payload = e.payload;
      }
    }
    const gap = 60000 / Math.max(1, policy.pacing[m].rpm);
    const wait = st.lastRequestAt[m] + gap - Date.now();
    const cool = st.coolUntil[m] - Date.now();
    // Tokens-per-minute pacing: free tiers also cap input tokens per minute
    // (Gemini free tier: 250k/min for gemini-3.5-flash-lite, seen as a 429 on 2026-12-12).
    let tpmWait = 0;
    const tpm = policy.pacing[m].tpm;
    const nextTokens = Math.max(st.lastContextTokens, 2000);
    if (tpm) {
      const now = Date.now();
      st.sent[m] = st.sent[m].filter(([t]) => now - t < 60000);
      let used = st.sent[m].reduce((a, [, n]) => a + n, 0);
      if (used + nextTokens > tpm && st.sent[m].length > 0) {
        // wait until enough of the window has expired
        for (const [t, n] of st.sent[m]) {
          used -= n;
          tpmWait = t + 60000 - now;
          if (used + nextTokens <= tpm) break;
        }
      }
    }
    const delay = Math.max(wait, cool, tpmWait, 0);
    if (delay > 0) {
      trace("pace", { model: m, waitMs: Math.round(delay), why: delay === tpmWait ? "tokens per minute" : delay === cool ? "cool-down" : "requests per minute" });
      await new Promise((r) => setTimeout(r, delay));
    }
    st.lastRequestAt[m] = Date.now();
    st.sent[m].push([Date.now(), nextTokens]);
    st.requests[m] += 1;
    trace("request", { model: m, n: st.requests[m], turn: st.turn });
    return payload; // undefined unless foreign signatures were patched
  });

  pi.on("after_provider_response", (e: any, ctx: any) => {
    const m = which(ctx?.model) ?? st.active;
    const s = String(e?.status ?? "?");
    st.status[m][s] = (st.status[m][s] ?? 0) + 1;
    if (e?.status === 429 || e?.status === 503 || e?.status === 413) {
      const ra = Number(e?.headers?.["retry-after"]);
      const secs = Number.isFinite(ra) && ra > 0 ? ra : e?.status === 429 ? 30 : 10;
      st.coolUntil[m] = Date.now() + secs * 1000;
      trace("provider_error", { model: m, status: e.status, coolSeconds: secs });
      if (policy.mode === "route" && policy.stepUp.onStatus.includes(e.status)) {
        st.pendingSwitch = { to: other(m), reason: `HTTP ${e.status} from ${m}` };
      }
    }
  });

  pi.on("turn_start", () => {
    st.turn += 1;
  });

  pi.on("turn_end", async (e: any, ctx: any) => {
    const msg = e?.message;
    const m = which(ctx?.model) ?? st.active;
    const u = msg?.usage;
    if (u) {
      st.tokens[m].input += u.input ?? 0;
      st.tokens[m].output += u.output ?? 0;
      st.tokens[m].cacheRead += u.cacheRead ?? 0;
      st.lastContextTokens = (u.input ?? 0) + (u.cacheRead ?? 0) + (u.output ?? 0);
      st.lastServedAt[m] = Date.now();
    }
    st.turnsOnActive += 1;
    const results: any[] = e?.toolResults ?? [];
    const errs = results.filter((r) => r?.isError).length;
    st.consecutiveToolErrors = errs > 0 ? st.consecutiveToolErrors + errs : 0;
    const edited = (msg?.content ?? []).some(
      (c: any) => c?.type === "toolCall" && ["edit", "write"].includes(c?.name),
    );
    st.turnsWithoutEdit = edited ? 0 : st.turnsWithoutEdit + 1;
    trace("turn", {
      turn: st.turn, model: m, stopReason: msg?.stopReason, toolErrors: errs,
      edited, usage: u ? { input: u.input, output: u.output, cacheRead: u.cacheRead } : null,
    });

    let next = st.pendingSwitch ?? decide();
    st.pendingSwitch = null;
    // Never fall back onto a model that is out of budget or still cooling down;
    // staying put means the pacer waits out the cool-down instead.
    if (next && (budgetLeft(next.to) <= 0 || st.coolUntil[next.to] > Date.now())) {
      trace("switch_skipped", { to: next.to, reason: next.reason, why: "target out of budget or cooling" });
      next = null;
    }
    if (next && policy.mode === "route") await switchTo(next.to, next.reason, ctx);
  });

  // Manual control: /route [status|off|on|a|b]
  pi.registerCommand("route", {
    description: "Show routing status, or force a model: /route a | b | on | off",
    handler: async (args: string, ctx: any) => {
      const a = (args || "").trim().toLowerCase();
      if (a === "a" || a === "b") {
        st.manual = true;
        await switchTo(a.toUpperCase() as "A" | "B", "manual /route", ctx);
      } else if (a === "off") {
        st.manual = true;
        trace("manual", { routing: "off" });
      } else if (a === "on") {
        st.manual = false;
        trace("manual", { routing: "on" });
      }
      const text = `pi-route ${policy.mode}${st.manual ? " (manual)" : ""}: active ${st.active} ` +
        `(${refOf(st.active).label}), requests A=${st.requests.A} B=${st.requests.B}, switches=${st.switches.length}`;
      if (ctx?.hasUI) ctx.ui.notify(text, "info");
      else console.log(text);
    },
  });

  function writeReceipt(reason: string) {
    const cost = (k: "A" | "B") => {
      const t = st.tokens[k];
      const p = policy.prices[k];
      return (t.input * p.input + t.cacheRead * p.cacheRead + t.output * p.output) / 1e6;
    };
    const allA = (() => {
      const p = policy.prices.A;
      const t = { input: st.tokens.A.input + st.tokens.B.input, cacheRead: st.tokens.A.cacheRead + st.tokens.B.cacheRead, output: st.tokens.A.output + st.tokens.B.output };
      return (t.input * p.input + t.cacheRead * p.cacheRead + t.output * p.output) / 1e6;
    })();
    const receipt = {
      reason, mode: policy.mode, turns: st.turn, requests: st.requests, httpStatus: st.status,
      tokens: st.tokens,
      referenceCostUsd: { A: cost("A"), B: cost("B"), total: cost("A") + cost("B") },
      sameTokensAllOnAUsd: allA,
      actualSpendUsd: 0,
      prices: policy.prices,
      switches: st.switches,
    };
    try { fs.writeFileSync(receiptFile, JSON.stringify(receipt, null, 2)); } catch { /* ignore */ }
    trace("receipt", { referenceCostUsd: receipt.referenceCostUsd.total, switches: st.switches.length });
  }

  pi.on("agent_settled", () => writeReceipt("settled"));
  pi.on("session_shutdown", () => writeReceipt("shutdown"));
  process.on("exit", () => writeReceipt("exit"));
}
