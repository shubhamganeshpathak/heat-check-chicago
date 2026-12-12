"use strict";
// Everything from the API is inserted as text, never as HTML.
const $ = (id) => document.getElementById(id);
function el(tag, props = {}, ...kids) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) k in node ? (node[k] = v) : node.setAttribute(k, v);
  node.append(...kids.flat().filter((k) => k !== null && k !== undefined && k !== false));
  return node;
}
function link(url, text) {
  return /^https?:\/\//i.test(url || "") ? el("a", { href: url, target: "_blank", rel: "noopener" }, text) : el("span", {}, text);
}
const money = (n) => n.toLocaleString("en-US", { style: "currency", currency: "USD", minimumFractionDigits: n % 1 ? 2 : 0 });
const when = (d) => d.toLocaleString("en-US", { weekday: "long", month: "short", day: "numeric", hour: "numeric", minute: "2-digit", timeZone: "America/Chicago" });
const host = (url) => { try { return new URL(url).hostname.replace(/^www\./, ""); } catch { return url; } };

// ---------- windows in the illustration ----------
{
  const ns = "http://www.w3.org/2000/svg";
  const panes = [[140, 146, 76, 92, 1], [278, 146, 100, 84, 1], [140, 300, 76, 92, 1], [278, 300, 100, 84, 0], [140, 452, 76, 84, 1]];
  for (const [x, y, w, h, warm] of panes) {
    for (const [tag, at] of [
      ["rect", { x: x - 5, y: y - 5, width: w + 10, height: h + 10, fill: "#e8ddd0" }],
      ["rect", { x, y, width: w, height: h, fill: warm ? "url(#warm)" : "url(#cold)" }],
      ["path", { d: `M${x + w / 2} ${y}v${h}M${x} ${y + h / 2}h${w}`, stroke: "#e8ddd0", "stroke-width": 5 }],
      ...(warm ? [] : [["path", { d: `M${x} ${y + h}v-34q4 24 26 25t30 9zM${x + w / 2 + 2} ${y + h}q22-4 30-12t18-20v32z`, fill: "#d8eefa" }]]),
    ]) {
      const node = document.createElementNS(ns, tag);
      for (const [k, v] of Object.entries(at)) node.setAttribute(k, v);
      $("panes").append(node);
    }
  }
}

// ---------- chat ----------
const EXAMPLES = [
  ["62° at 9pm, cold radiators", "It's 62 degrees in my apartment at 9pm and the radiators are cold. Is my landlord breaking the law?"],
  ["Bed bugs in my bedroom", "I found bed bugs in my bedroom. What does my landlord have to do?"],
];
const state = { problem: "", answers: [], queue: [], busy: false, started: 0, trace: null, waiting: {} };

function say(text, me) {
  const node = el("div", { className: me ? "msg me" : "msg" }, text);
  $("log").append(node);
  $("log").scrollTop = $("log").scrollHeight;
  return node;
}
function chips(list) {
  $("quick").replaceChildren(...list.map(([label, fn]) => el("button", { type: "button", onclick: fn }, label)));
}
function setBusy(busy) {
  state.busy = busy;
  $("send").disabled = busy;
  $("problem").disabled = busy;
}
function examples() {
  chips(EXAMPLES.map(([label, text]) => [label, () => submit(text)]));
}
function reset() {
  Object.assign(state, { problem: "", answers: [], queue: [], trace: null, waiting: {} });
  $("log").replaceChildren();
  $("report").hidden = true;
  $("report").replaceChildren();
  $("problem").placeholder = "It's freezing in here and the radiators are cold";
  $("send").textContent = "Check";
  setBusy(false);
  examples();
  window.scrollTo({ top: 0 });
}
function askNext() {
  const q = state.queue[0];
  if (!q) return check();
  setBusy(false);
  say(q.text);
  $("problem").placeholder = "Type your answer";
  $("send").textContent = "Reply";
  chips([...q.options.map((o) => [o, () => submit(o)]), ["Skip", () => submit("")]]);
}
function submit(raw) {
  if (state.busy) return;
  const text = raw.trim();
  const q = state.queue[0];
  if (!q && text.length < 3) return $("problem").focus();
  $("problem").value = "";
  say(text || "Skip", true);
  chips([]);
  if (q) {
    state.queue.shift();
    state.answers.push({ key: q.key, question: q.text, answer: text });
    return askNext();
  }
  state.problem = text;
  state.answers = [];
  state.started = 0;
  check();
}
$("composer").addEventListener("submit", (e) => { e.preventDefault(); submit($("problem").value); });
$("problem").addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); submit($("problem").value); } });

// ---------- live trace ----------
function step(s) {
  if (!state.trace) { state.trace = el("ol", { className: "trace" }); $("log").append(state.trace); }
  const detail = s.detail?.length ? el("ul", {}, s.detail.map((d) => el("li", {}, /^https?:/.test(d) ? link(d, host(d) + decodeURI(new URL(d).pathname).slice(0, 60)) : d))) : null;
  const row = el("li", { className: s.status === "start" ? "wait" : s.status }, el("div", {}, s.message, detail));
  const prior = state.waiting[s.agent];
  if (prior) prior.replaceWith(row); else state.trace.append(row);
  state.waiting[s.agent] = s.status === "start" ? row : null;
  $("log").scrollTop = $("log").scrollHeight;
}

// ---------- API ----------
async function runCheck(body, on) {
  const res = await fetch("/api/check", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!res.ok) return on.error("That didn't go through. Check the details you entered.");
  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "", finished = false;
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += value;
    const lines = buffer.split("\n");
    buffer = lines.pop();
    for (const line of lines.filter(Boolean)) {
      const event = JSON.parse(line);
      if (event.type === "step") on.step(event);
      else { finished = true; event.type === "questions" ? on.questions(event.questions) : event.type === "report" ? on.report(event.report) : on.error(event.message); }
    }
  }
  if (!finished) on.error("The connection dropped.");
}
function failed(message) {
  document.querySelectorAll(".trace .wait").forEach((n) => (n.className = "error"));
  say(message + " You can try again, or look at a saved run.");
  chips([["Try again", () => check()], ["Show a saved run", showSaved], ["Start over", reset]]);
  setBusy(false);
}
async function showSaved() {
  const res = await fetch("/api/saved").catch(() => null);
  if (!res?.ok) return say("There's no saved run yet.");
  show(await res.json(), null);
}
function check() {
  setBusy(true);
  chips([]);
  state.trace = null;
  state.waiting = {};
  state.started = performance.now();
  const rent = parseFloat($("rent").value.replace(/[$,\s]/g, ""));
  runCheck({
    problem: state.problem, answers: state.answers, language: $("language").value,
    address: $("address").value.trim() || null, zip: $("zip").value.trim() || null, monthly_rent: rent > 0 ? rent : null,
  }, {
    step,
    questions: (qs) => { state.queue = qs; askNext(); },
    report: (r) => { show(r, (performance.now() - state.started) / 1000); },
    error: failed,
  }).catch(() => failed("The connection dropped."));
}

// ---------- report ----------
const band = (cls, ...kids) => el("section", { className: "band " + cls }, el("div", { className: "in" }, ...kids));
async function copy(button, text) {
  const label = button.textContent;
  try { await navigator.clipboard.writeText(text); button.textContent = "Copied"; } catch { button.textContent = "Select the text and copy it"; }
  setTimeout(() => (button.textContent = label), 1800);
}

function verdictBand(r) {
  const temps = r.issue === "heat" && r.rule && [r.rule.actual, r.rule.required].map((t) => t.match(/^([\d.]+)°F\s*(.*)$/));
  let gap = null;
  if (temps && temps.every(Boolean)) {
    gap = el("div", { className: "gap" },
      el("div", { className: "now" }, el("b", {}, temps[0][1] + "°"), el("span", {}, "Your home " + temps[0][2])),
      el("div", { className: "must" }, el("b", {}, temps[1][1] + "°"), el("span", {}, "Required " + temps[1][2].replace(/[()]/g, ""))));
    $("tagtemp").textContent = Math.round(temps[0][1]) + "°";
  } else if (r.rule) {
    gap = el("div", { className: "gap words" }, el("div", { className: "now" }, el("b", {}, r.rule.actual), el("span", {}, "Where you are")),
      el("div", { className: "must" }, el("b", {}, r.rule.required), el("span", {}, "What's required")));
  }
  return band("verdict " + r.verdict, el("div", {}, el("h2", { tabIndex: -1, id: "headline" }, r.headline), el("p", {}, r.summary),
    r.rule?.caveats.length ? el("ul", { className: "caveats" }, r.rule.caveats.map((c) => el("li", {}, c))) : null), gap);
}

function clockBand(r) {
  if (!r.rule?.clock.length) return null;
  const rows = r.rule.clock.map((c) => {
    const due = el("p", { className: "due" });
    const span = c.after.match(/(\d+)\s*(hour|day)/i);
    const fromNotice = /notice/i.test(c.after);
    return { c, due, span, fromNotice, at: c.due_at ? new Date(c.due_at) : null,
      node: el("div", {}, el("div", { className: "t" }, span ? `${span[1]} ${span[2]}s` : ""), el("h3", {}, c.label), due, el("p", {}, c.right), el("p", { className: "note" }, `${c.after}. ${c.law}`)) };
  });
  const cal = el("button", { type: "button", className: "ghost", onclick: () => calendar(rows) }, "Add deadlines to calendar");
  const sent = el("button", { type: "button", onclick: () => {
    const now = new Date();
    for (const x of rows) if (x.fromNotice && x.span) x.at = new Date(now.getTime() + x.span[1] * (x.span[2].toLowerCase() === "hour" ? 36e5 : 864e5));
    sent.remove(); paint();
  } }, "I sent my letter just now");
  function paint() {
    for (const x of rows) x.due.textContent = x.at ? when(x.at) : x.fromNotice ? "Starts when you send the letter" : "";
    cal.hidden = !rows.some((x) => x.at);
  }
  if (rows.filter((x) => x.fromNotice).every((x) => x.at)) sent.hidden = true;
  paint();
  return band("clock", el("h2", {}, "Your clock"), el("div", { className: "rows" }, rows.map((x) => x.node)), el("div", { className: "row" }, sent, cal));
}
function calendar(rows) {
  const stamp = (d) => d.toISOString().replace(/[-:]|\.\d+/g, "");
  const text = (s) => s.replace(/([\;,])/g, "\\$1");
  const events = rows.filter((x) => x.at).map((x, i) => ["BEGIN:VEVENT", `UID:${Date.now()}-${i}@heatcheck`, `DTSTAMP:${stamp(new Date())}`, `DTSTART:${stamp(x.at)}`, `DTEND:${stamp(new Date(+x.at + 18e5))}`, `SUMMARY:${text(x.c.label)}`, `DESCRIPTION:${text(x.c.right)}`, "END:VEVENT"].join("\r\n"));
  const url = URL.createObjectURL(new Blob([["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Heat Check Chicago//EN", ...events, "END:VCALENDAR"].join("\r\n")], { type: "text/calendar" }));
  el("a", { href: url, download: "heat-check-deadlines.ics" }).click();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}

function fileBand(r) {
  if (!r.letter) return null;
  const letter = el("textarea", { id: "letter", value: r.letter, spellcheck: false });
  const copyLetter = el("button", { type: "button", onclick: () => copy(copyLetter, letter.value) }, "Copy letter");
  const print = el("button", { type: "button", className: "ghost", onclick: () => { $("printable").textContent = letter.value; window.print(); } }, "Print");
  const mail = el("button", { type: "button", className: "ghost", onclick: () => { location.href = `mailto:?subject=${encodeURIComponent("Written notice about my apartment")}&body=${encodeURIComponent(letter.value)}`; } }, "Open in email");
  const f = r.filing;
  const answers = f && f.form_311.map((x) => `${x.label}: ${x.value}`).join("\n") + `\n\n${r.script_311}`;
  const copy311 = el("button", { type: "button", onclick: () => copy(copy311, answers) }, "Copy 311 answers");
  return band("file", el("h2", {}, "Ready to file"), el("p", { className: "lead" }, "Nothing is sent for you. Check it, fill in the [brackets], and send it yourself."),
    el("div", { className: "two" },
      el("div", {}, el("h3", {}, el("label", { htmlFor: "letter" }, "1. Letter to your landlord")), letter, el("div", { className: "row" }, copyLetter, print, mail), f ? el("p", { className: "note", style: "margin-top:12px" }, f.deliver_notice) : null),
      f ? el("div", { className: "stack" },
        el("div", {}, el("h3", {}, "2. City complaint"), el("dl", {}, f.form_311.map((x) => el("div", {}, el("dt", {}, x.label), el("dd", {}, x.value))), el("div", {}, el("dt", {}, "If you call 311, say"), el("dd", {}, r.script_311))),
          el("div", { className: "row" }, copy311, Object.assign(link(f.url_311, "Open 311"), { className: "btn ghost" }))),
        el("div", {}, el("h3", {}, "3. Evidence to keep"), el("ul", { className: "check" }, f.evidence.map((x) => el("li", {}, el("label", {}, el("input", { type: "checkbox" }), el("span", {}, x))))))) : null));
}

function quotesBand(r) {
  if (!r.citations.length) return null;
  return band("", el("h2", {}, "Where this comes from"), el("p", { className: "lead" }, r.sources_read_at ? `Tavily didn't answer, so these are the pages it read ${when(new Date(r.sources_read_at))}. Each quote was checked word for word against that copy.` : r.mode === "live" ? "Tavily read these pages just now. Each quote was checked word for word against the page." : "Each quote was checked word for word against the page."),
    el("div", { className: "quotes" }, r.citations.map((c) => el("div", {}, el("p", { className: "claim" }, c.claim), el("blockquote", {}, `“${c.quote}”`),
      el("small", { className: c.verified ? "ok" : "bad" }, c.verified ? "✓ Quote found in source" : "✗ Quote not matched, check the source"),
      el("small", {}, link(c.url, c.title), { official: ", official source", nonprofit: ", tenant nonprofit", other: "" }[c.tier])))));
}

function impactBand(r, seconds) {
  if (!r.rule || r.verdict === "no_violation") return null;
  const ok = r.citations.filter((c) => c.verified).length;
  const heat = r.issue === "heat";
  return band("", el("h2", {}, "Before and after"), el("div", { className: "compare" },
    el("div", { className: "was" }, el("h3", {}, "Before"), el("ul", {}, (heat ? ["Cold, and not sure it's illegal", "Maybe a 311 call", "No written notice, so no clock", "Full rent paid"] : ["Not sure who pays", "A phone call, nothing in writing", "The landlord's 10 days never start", "It spreads to the units next door"]).map((t) => el("li", {}, t)))),
    el("div", { className: "now" }, el("h3", {}, seconds ? `After ${Math.round(seconds)} seconds` : "After"), el("ul", {}, [
      heat ? `The rule: ${r.rule.required}` : r.rule.required, `${ok} quotes checked against the source`, "A dated letter, ready to send", heat ? "24 and 72 hour rights, ready to start" : "Both deadlines, on the calendar"].map((t) => el("li", {}, t))))),
    heat && r.verdict === "violation" && r.rule.clock.length ? calculator(r) : null);
}

// If the heat stays out and the tenant has to stay elsewhere, RLTO 5-12-110(f)(3):
// no rent is owed for those days, and the cost of the other place can be recovered up to the same amount.
function calculator(r) {
  const given = parseFloat($("rent").value.replace(/[$,\s]/g, ""));
  const rent = el("input", { id: "calcrent", inputMode: "decimal", value: given > 0 ? String(given) : "1644" });
  const days = el("input", { id: "calcdays", type: "range", min: 1, max: 30, value: 10 });
  const dayText = el("span"), total = el("div", { className: "total" }), owed = el("b"), recover = el("b");
  function paint() {
    const monthly = Math.max(0, parseFloat(rent.value.replace(/[$,\s]/g, "")) || 0);
    const one = Math.round((monthly / 30) * days.value);
    dayText.textContent = days.value === "1" ? "1 day" : `${days.value} days`;
    total.textContent = "Up to " + money(one * 2);
    owed.textContent = money(one);
    recover.textContent = money(one);
  }
  rent.oninput = days.oninput = paint;
  paint();
  const city = r.rule.money.find((m) => m.paid_to === "city");
  return el("div", {}, el("h3", { style: "margin-top:44px" }, "If you have to stay somewhere else"),
    el("div", { className: "calc" }, el("label", {}, "Monthly rent", rent), el("label", {}, "Nights without heat, after written notice: ", dayText, days)),
    total, el("div", { className: "money", style: "margin-top:12px" },
      el("div", {}, owed, el("strong", {}, "Rent you don't owe"), el("p", { className: "note" }, "For the days you're out. RLTO 5-12-110(f)(3).")),
      el("div", {}, recover, el("strong", {}, "Cost of the other place, at most"), el("p", { className: "note" }, "What you really paid, up to your rent for those days. Keep receipts.")),
      city ? el("div", { className: "city" }, el("b", {}, money(city.amount) + "+"), el("strong", {}, "City fine, per day"), el("p", { className: "note" }, "Paid to the city, not to you.")) : null),
    el("p", { className: "note", style: "margin-top:16px" }, (given > 0 ? "" : "$1,644 is Chicago's median rent. Enter yours. ") + "An example of what you could claim, not a promise. Without written notice, none of it starts."));
}

function buildingBand(r) {
  const b = r.building;
  if (!b) return null;
  return band("building", el("h2", {}, b.total ? "Your building's record" : "No violations on record"), el("p", { className: "lead" }, b.total ? b.address : `The city has no violations listed for ${b.address}. That doesn't mean there are no problems.`),
    b.total ? el("div", { className: "figures" }, [[b.total, "violations on record"], [b.open, "listed as open"], [b.heat_related, "about not enough heat"]].map(([n, t]) => el("div", {}, el("b", {}, String(n)), el("p", {}, t)))) : null,
    el("ul", { className: "viol" }, b.recent.map((v) => el("li", { className: v.heat_related ? "heat" : "" }, el("small", {}, `${new Date(v.date + "T12:00").toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })}, ${v.status.toLowerCase()}${v.heat_related ? ", heat" : ""}`), v.description))),
    el("p", {}, link(b.url, "City of Chicago building violations")));
}

function show(r, seconds) {
  if (state.trace) say(r.headline);
  const again = el("button", { type: "button", className: "ghost", onclick: reset }, "Check something else");
  $("report").replaceChildren(...[
    r.mode === "live" ? null : el("p", { className: "flag" }, r.mode === "saved" ? `Saved run from ${when(new Date(r.generated_at))}. Not live.` : "Sample data, not a real check."),
    verdictBand(r),
    r.next_steps.length ? band("", el("h2", {}, "Do this next"), el("ol", { className: "steps" }, r.next_steps.map((s) => el("li", {}, s)))) : null,
    clockBand(r), fileBand(r), quotesBand(r), impactBand(r, seconds), buildingBand(r),
    band("help", el("h2", {}, "People who can help"), el("ul", {}, r.help.map((h) => el("li", {}, h.phone ? el("a", { className: "tel", href: "tel:" + h.phone.replace(/[^\d]/g, "") }, h.phone) : null, el("strong", {}, link(h.url, h.name)), el("p", {}, h.what), h.hours ? el("p", { className: "note" }, h.hours) : null))), el("div", { className: "row" }, again)),
  ].filter(Boolean));
  $("report").hidden = false;
  setBusy(false);
  $("problem").disabled = $("send").disabled = true;
  chips([["See the result", () => $("report").scrollIntoView()], ["Check something else", reset]]);
  $("report").scrollIntoView();
  $("headline")?.focus({ preventScroll: true });
}

// ---------- live city totals ----------
fetch("/api/impact").then((r) => (r.ok ? r.json() : null)).then((d) => {
  if (!d) return;
  $("fines").textContent = money(d.fines_imposed);
  $("season").textContent = d.season_violations.toLocaleString("en-US");
  $("seasonb").textContent = d.season_buildings.toLocaleString("en-US");
  $("seasonstart").textContent = new Date(d.season_start + "T12:00").toLocaleDateString("en-US", { month: "long", day: "numeric" });
  $("impactsrc").replaceChildren("Live from City of Chicago ", link(d.urls[0], "violation"), " and ", link(d.urls[1], "hearing"), ` records, ${when(new Date(d.queried_at))}.`);
}).catch(() => {});
examples();
