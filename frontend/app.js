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
const when = (d) => d.toLocaleString("en-US", { weekday: "long", month: "short", day: "numeric", hour: "numeric", minute: "2-digit", timeZone: "America/Chicago" });
const host = (url) => { try { return new URL(url).hostname.replace(/^www\./, ""); } catch { return url; } };

// ---------- tabs ----------
const TABS = ["check", "progress"];
function tab(name, focus) {
  for (const t of TABS) {
    const on = t === name;
    $("tab-" + t).hidden = !on;
    $("t-" + t).setAttribute("aria-selected", String(on));
    $("t-" + t).tabIndex = on ? 0 : -1;
  }
  if (focus) $("t-" + name).focus();
  window.scrollTo({ top: 0 });
}
for (const t of TABS) $("t-" + t).addEventListener("click", () => tab(t));
document.querySelector("[role=tablist]").addEventListener("keydown", (e) => {
  if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
  const i = TABS.findIndex((t) => $("t-" + t).getAttribute("aria-selected") === "true");
  tab(TABS[(i + (e.key === "ArrowRight" ? 1 : TABS.length - 1)) % TABS.length], true);
});

// ---------- chat ----------
const EXAMPLES = [
  ["62° at 9pm, cold radiators", "It's 62 degrees in my apartment at 9pm and the radiators are cold. Is my landlord breaking the law?"],
  ["Bed bugs in my bedroom", "I found bed bugs in my bedroom. What does my landlord have to do?"],
];
const state = { problem: "", answers: [], queue: [], busy: false, trace: null, waiting: {} };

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
const PLACEHOLDER = "e.g. The heat has been out since Monday and my landlord isn't answering.";
// The send button is an icon, so its name lives in aria-label and title.
function sendLabel(text) {
  $("send").setAttribute("aria-label", text);
  $("send").title = text;
}
function examples() {
  chips(EXAMPLES.map(([label, text]) => [label, () => submit(text)]));
}
function reset() {
  Object.assign(state, { problem: "", answers: [], queue: [], trace: null, waiting: {} });
  $("log").replaceChildren();
  $("answer").hidden = true;
  $("answer").replaceChildren();
  $("flag").hidden = true;
  $("pcount").textContent = "";
  $("progress").replaceChildren(el("h1", {}, "Progress"), el("p", { className: "sub" }, "Check a problem first. The steps to take will show up here."));
  $("problem").placeholder = PLACEHOLDER;
  sendLabel("Check");
  $("main").classList.remove("started");
  setBusy(false);
  composer(true);
  examples();
  tab("check");
  $("problem").focus();
}
function askNext() {
  const q = state.queue[0];
  if (!q) return check();
  setBusy(false);
  say(q.text);
  $("problem").placeholder = "Type your answer";
  sendLabel("Reply");
  chips([...q.options.map((o) => [o, () => submit(o)]), ["Skip", () => submit("")]]);
}
function submit(raw) {
  if (state.busy) return;
  const text = raw.trim();
  const q = state.queue[0];
  if (!q && text.length < 3) return $("problem").focus();
  $("problem").value = "";
  $("main").classList.add("started");
  say(text || "Skip", true);
  chips([]);
  if (q) {
    state.queue.shift();
    state.answers.push({ key: q.key, question: q.text, answer: text });
    return askNext();
  }
  state.problem = text;
  state.answers = [];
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
  show(await res.json());
}
function check() {
  setBusy(true);
  chips([]);
  state.trace = null;
  state.waiting = {};
  const rent = parseFloat($("rent").value.replace(/[$,\s]/g, ""));
  runCheck({
    problem: state.problem, answers: state.answers, language: $("language").value,
    address: $("address").value.trim() || null, zip: $("zip").value.trim() || null, monthly_rent: rent > 0 ? rent : null,
  }, {
    step,
    questions: (qs) => { state.queue = qs; askNext(); },
    report: show,
    error: failed,
  }).catch(() => failed("The connection dropped."));
}

// ---------- the answer (Check tab) ----------
const VERDICT = { violation: "Violation", no_violation: "No violation found", unclear: "Unclear" };
function answer(r) {
  const ok = r.citations.filter((c) => c.verified).length;
  const sources = r.citations.length ? el("details", { className: "sources" },
    el("summary", {}, `Sources: ${ok} of ${r.citations.length} quotes matched`),
    el("p", { className: "note" }, r.sources_read_at ? `Tavily didn't answer, so these are the pages it read ${when(new Date(r.sources_read_at))}. Each quote was checked word for word against that copy.` : "Each quote was checked word for word against the page."),
    el("ul", { className: "quotes" }, r.citations.map((c) => el("li", {}, el("p", { className: "claim" }, c.claim), el("blockquote", {}, `“${c.quote}”`),
      el("small", { className: c.verified ? "ok" : "bad" }, c.verified ? "✓ Quote found in source" : "✗ Quote not matched, check the source"),
      el("small", {}, link(c.url, c.title), { official: ", official source", nonprofit: ", tenant nonprofit", other: "" }[c.tier]))))) : null;
  $("answer").replaceChildren(
    el("div", { className: "card verdict" },
      el("div", { className: "head" }, el("h2", { tabIndex: -1, id: "headline" }, r.headline), el("span", { className: "pill " + r.verdict }, VERDICT[r.verdict] || r.verdict)),
      el("p", { className: "summary" }, r.summary),
      r.rule ? el("dl", { className: "temps" }, el("div", {}, el("dt", {}, "Your home"), el("dd", {}, r.rule.actual)), el("div", {}, el("dt", {}, "Required"), el("dd", {}, r.rule.required))) : null,
      r.rule?.caveats.length ? el("ul", { className: "caveats" }, r.rule.caveats.map((c) => el("li", {}, c))) : null),
    ...[sources, payoff(r)].filter(Boolean),
    el("div", { className: "row" },
      el("button", { type: "button", onclick: () => tab("progress") }, "See your steps"),
      el("button", { type: "button", className: "ghost", onclick: reset }, "Check something else")));
  $("answer").hidden = false;
}

// ---------- the payoff (end of the Check tab) ----------
// Every amount and right here comes from backend/rules.py (rule.money, rule.clock, rule.required).
// Nothing is computed in the browser. City fines go to the city, so they sit apart from the tenant's money.
const money = (n) => n.toLocaleString("en-US", { style: "currency", currency: "USD", minimumFractionDigits: n % 1 ? 2 : 0 });
const ownDeadline = (c) => /^this is your deadline/i.test(c.right);   // rules.py's wording for a deadline the tenant must meet
function payoff(r) {
  const rule = r.rule;
  if (!rule || r.verdict === "no_violation") return null;
  const mine = rule.money.filter((m) => m.paid_to === "tenant");
  const city = rule.money.filter((m) => m.paid_to === "city");
  const rights = rule.clock.filter((c) => !ownDeadline(c));
  if (!mine.length && !rights.length && !city.length) return null;

  const wins = [];
  for (const m of mine) wins.push(el("li", { className: "win cash" }, el("b", {}, money(m.amount)),
    el("div", {}, el("strong", {}, m.label), el("p", { className: "note" }, `${m.basis}. ${m.law}`))));
  if (r.issue === "heat" && rights.length) wins.push(el("li", { className: "win" }, el("b", { "aria-hidden": "true" }, "✓"),
    el("div", {}, el("strong", {}, `Heat at ${rule.required}`), el("p", { className: "note" }, "What your landlord has to keep your home at."))));
  for (const c of rights) wins.push(el("li", { className: "win" }, el("b", { "aria-hidden": "true" }, "✓"),
    el("div", {}, el("strong", {}, `${c.label}: ${c.after.charAt(0).toLowerCase()}${c.after.slice(1)}`), el("p", { className: "note" }, `${c.right} ${c.law}`))));

  // No rent given, so Python had nothing to price. Offer to run the check again with it.
  let ask = null;
  if (!mine.length && r.issue === "heat" && rule.clock.length && r.mode === "live") {
    const rent = el("input", { inputMode: "decimal", placeholder: "1644", "aria-label": "Monthly rent in dollars", value: $("rent").value });
    const go = el("button", { type: "button", className: "ghost", onclick: () => {
      const n = parseFloat(rent.value.replace(/[$,\s]/g, ""));
      if (!(n > 0)) return rent.focus();
      $("rent").value = String(n);
      say(`My rent is ${money(n)} a month.`, true);
      $("answer").hidden = true;
      check();
    } }, "Show it in dollars");
    ask = el("div", { className: "ask" }, el("p", {}, "Add your monthly rent to see what this is worth in dollars."), el("div", { className: "row" }, rent, go));
  }

  return el("section", { className: "card payoff", "aria-labelledby": "payoff-h" },
    el("p", { className: "kicker" }, "When you finish your steps"),
    el("h2", { id: "payoff-h" }, mine.length ? "What it's worth to you" : "What you get"),
    el("ul", { className: "wins" }, wins),
    ask,
    city.map((m) => el("div", { className: "city" }, el("b", {}, money(m.amount)), el("div", {}, el("strong", {}, m.label), el("p", { className: "note" }, `${m.basis}. Paid to the city, not to you. ${m.law}`)))),
    el("p", { className: "note fine" }, "What the law allows, not a promise. Your rights and any money start only after your landlord gets written notice."));
}

// ---------- the steps (Progress tab) ----------
async function copy(button, text) {
  const label = button.textContent;
  try { await navigator.clipboard.writeText(text); button.textContent = "Copied"; } catch { button.textContent = "Select the text and copy it"; }
  setTimeout(() => (button.textContent = label), 1800);
}

// Only things the tenant does: document, send, file, call. Built from the structured report
// (the Python-made evidence list, the letter, the 311 packet, the help list), not from next_steps,
// which can include checks and advice that aren't actions.
function deadlines(r) {
  const rows = (r.rule?.clock || []).map((c) => {
    const span = c.after.match(/(\d+)\s*(hour|day)/i);
    return { c, span, fromNotice: /notice/i.test(c.after), at: c.due_at ? new Date(c.due_at) : null };
  });
  return {
    rows,
    start() {
      const now = Date.now();
      for (const x of rows) if (x.fromNotice && x.span && !x.at) x.at = new Date(now + x.span[1] * (x.span[2].toLowerCase() === "hour" ? 36e5 : 864e5));
    },
    clear() { for (const x of rows) if (!x.c.due_at) x.at = null; },
  };
}
function calendar(rows) {
  const stamp = (d) => d.toISOString().replace(/[-:]|\.\d+/g, "");
  const text = (s) => s.replace(/([\;,])/g, "\\$1");
  const events = rows.filter((x) => x.at).map((x, i) => ["BEGIN:VEVENT", `UID:${Date.now()}-${i}@heatcheck`, `DTSTAMP:${stamp(new Date())}`, `DTSTART:${stamp(x.at)}`, `DTEND:${stamp(new Date(+x.at + 18e5))}`, `SUMMARY:${text(x.c.label)}`, `DESCRIPTION:${text(x.c.right)}`, "END:VEVENT"].join("\r\n"));
  const url = URL.createObjectURL(new Blob([["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Heat Check Chicago//EN", ...events, "END:VCALENDAR"].join("\r\n")], { type: "text/calendar" }));
  el("a", { href: url, download: "heat-check-deadlines.ics" }).click();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}

// Each step: a short label for the bar, a title, what the "done" button says, and its content (built once, so edits to the letter survive switching steps).
function stepsFor(r, clock) {
  const steps = [];
  const f = r.filing;

  const record = (f?.evidence || []).filter((x) => !/letter|311|receipt/i.test(x));
  if (record.length) steps.push({ label: "Document it", title: "Document the problem", doneLabel: "Done",
    node: [el("p", {}, "Keep these. They back up your letter and your 311 complaint."), el("ul", { className: "todo" }, record.map((x) => el("li", {}, x)))] });

  if (r.letter) {
    const letter = el("textarea", { id: "letter", value: r.letter, spellcheck: false, "aria-label": "Letter to your landlord" });
    const copyLetter = el("button", { type: "button", onclick: () => copy(copyLetter, letter.value) }, "Copy letter");
    const print = el("button", { type: "button", className: "ghost", onclick: () => { $("printable").textContent = letter.value; window.print(); } }, "Print");
    const mail = el("button", { type: "button", className: "ghost", onclick: () => { location.href = `mailto:?subject=${encodeURIComponent("Written notice about my apartment")}&body=${encodeURIComponent(letter.value)}`; } }, "Open in email");
    const clockList = el("ul", { className: "clock" });
    const cal = el("button", { type: "button", className: "ghost", onclick: () => calendar(clock.rows) }, "Add to calendar");
    steps.push({ label: "Send the letter", title: "Send your landlord the letter", doneLabel: "I sent it",
      onDone: () => clock.start(), onUndo: () => clock.clear(),
      refresh() {
        clockList.replaceChildren(...clock.rows.map((x) => el("li", {}, el("strong", {}, x.c.label), el("p", { className: "due" }, x.at ? `From ${when(x.at)}` : x.c.after), el("p", { className: "note" }, `${x.c.right} ${x.c.law}`))));
        cal.hidden = !clock.rows.some((x) => x.at);
      },
      node: [
        el("p", {}, "Fill in the [brackets], then send it yourself. Nothing is sent for you."),
        letter, el("div", { className: "row" }, copyLetter, print, mail),
        f ? el("p", { className: "note" }, f.deliver_notice) : null,
        clock.rows.length ? el("div", { className: "starts" }, el("h3", {}, "What sending it starts"), clockList, cal) : null,
      ].filter(Boolean) });
  }

  if (f || r.script_311) {
    const answers = (f ? f.form_311.map((x) => `${x.label}: ${x.value}`).join("\n") + "\n\n" : "") + r.script_311;
    const copy311 = el("button", { type: "button", onclick: () => copy(copy311, answers) }, "Copy 311 answers");
    steps.push({ label: "File with 311", title: "Report it to the city", doneLabel: "I filed it",
      node: [
        el("dl", {}, f ? f.form_311.map((x) => el("div", {}, el("dt", {}, x.label), el("dd", {}, x.value))) : null,
          r.script_311 ? el("div", {}, el("dt", {}, "If you call 311, say"), el("dd", {}, r.script_311)) : null),
        el("div", { className: "row" }, copy311, f ? Object.assign(link(f.url_311, "Open 311"), { className: "btn ghost" }) : null),
        el("p", { className: "note" }, "Write down the service request number you get."),
      ] });
  }

  const lines = r.help.filter((h) => h.phone && h.phone.replace(/\D/g, "") !== "311");
  if (lines.length) steps.push({ label: "Call for advice", title: "Talk to a tenant hotline", doneLabel: "I called",
    node: [el("p", {}, "Before you withhold rent or end your lease, talk it through with them."),
      el("ul", { className: "help" }, lines.map((h) => el("li", {}, el("strong", {}, link(h.url, h.name)),
        el("a", { className: "tel", href: "tel:" + h.phone.replace(/[^\d]/g, "") }, h.phone), el("p", {}, h.what), h.hours ? el("p", { className: "note" }, h.hours) : null)))] });

  if (!steps.length) r.next_steps.forEach((s, i) => steps.push({ label: `Step ${i + 1}`, title: s, doneLabel: "Done", node: [] }));
  return steps;
}

const ISSUE = { heat: "No heat", bed_bugs: "Bed bugs", repairs: "Repairs needed", deposit: "Security deposit", hot_water: "No hot water", rent_increase: "Rent increase", late_fee: "Late fee", foreclosure: "Foreclosure", other: "Your issue" };
function progress(r) {
  const clock = deadlines(r);
  const steps = stepsFor(r, clock);
  const pill = el("span", { className: "pill" });
  const detail = el("div", { className: "step" });
  let at = 0;
  for (const [i, s] of steps.entries()) {
    s.done = false;
    s.dot = el("span", { className: "dot", "aria-hidden": "true" });
    s.btn = el("button", { type: "button", onclick: () => { at = i; paint(); } }, s.dot, el("span", { className: "label" }, s.label));
    s.li = el("li", {}, s.btn);
  }
  function next() { return steps.findIndex((x, i) => i > at && !x.done) + 1 || steps.findIndex((x) => !x.done) + 1; }
  function paint() {
    const n = steps.filter((x) => x.done).length;
    for (const [i, s] of steps.entries()) {
      s.li.className = [s.done && "done", i === at && "current"].filter(Boolean).join(" ");
      s.dot.textContent = s.done ? "✓" : String(i + 1);
      s.btn.setAttribute("aria-current", i === at ? "step" : "false");
      s.btn.setAttribute("aria-label", `Step ${i + 1}, ${s.label}${s.done ? ", done" : ""}`);
    }
    const [label, tone] = n === 0 ? ["Not started", "waiting"] : n < steps.length ? [`${n} of ${steps.length} done`, "progress"] : ["All done", "resolved"];
    pill.textContent = label;
    pill.className = "pill " + tone;
    $("pcount").textContent = `${n}/${steps.length}`;

    const s = steps[at];
    s.refresh?.();
    const go = next();
    const actions = s.done
      ? [go ? el("button", { type: "button", onclick: () => { at = go - 1; paint(); } }, `Next: ${steps[go - 1].label}`) : el("p", { className: "finished" }, "✓ All steps done. Keep copies of everything."),
         el("button", { type: "button", className: "ghost", onclick: () => { s.done = false; s.onUndo?.(); paint(); } }, "Undo")]
      : [el("button", { type: "button", onclick: () => { s.done = true; s.onDone?.(); paint(); } }, s.doneLabel)];
    detail.replaceChildren(el("p", { className: "kicker" }, `Step ${at + 1} of ${steps.length}`), el("h2", {}, s.title), ...s.node, el("div", { className: "row act" }, actions));
  }
  $("progress").replaceChildren(
    el("h1", {}, "Progress"),
    el("div", { className: "card issue" },
      el("div", { className: "head" }, el("span", {}, ISSUE[r.issue] || "Your issue"), steps.length ? pill : null),
      el("p", {}, r.headline),
      ...(steps.length ? [el("ol", { className: "stepper", "aria-label": "Steps to take" }, steps.map((s) => s.li)), detail] : [])));
  if (steps.length) paint();
}

// The answer card carries the next actions, so the composer steps aside until "Check something else".
function composer(open) {
  $("composer").hidden = $("extras").hidden = !open;
}
function show(r) {
  $("flag").textContent = r.mode === "saved" ? `Saved run from ${when(new Date(r.generated_at))}. Not live.` : "Sample data, not a real check.";
  $("flag").hidden = r.mode === "live";
  answer(r);
  progress(r);
  setBusy(false);
  chips([]);
  composer(false);
  tab("check");
  $("answer").scrollIntoView({ behavior: "smooth", block: "start" });
  $("headline").focus({ preventScroll: true });
}

examples();
