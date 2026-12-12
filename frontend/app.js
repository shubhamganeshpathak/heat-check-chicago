// Streams newline-delimited JSON from /api/check. Keep runCheck(); replace the rendering.
async function runCheck(body, { onStep, onReport, onError }) {
  const res = await fetch("/api/check", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) return onError(`Request failed (${res.status})`);
  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += value;
    const lines = buffer.split("\n");
    buffer = lines.pop();
    for (const line of lines.filter(Boolean)) {
      const event = JSON.parse(line);
      if (event.type === "step") onStep(event);
      else if (event.type === "report") onReport(event.report);
      else if (event.type === "error") onError(event.message);
    }
  }
}

document.getElementById("f").addEventListener("submit", (e) => {
  e.preventDefault();
  const steps = document.getElementById("steps");
  const out = document.getElementById("out");
  steps.replaceChildren();
  out.textContent = "";
  runCheck({ problem: document.getElementById("problem").value }, {
    onStep: (s) => {
      const li = document.createElement("li");
      li.textContent = `${s.agent}: ${s.message}`;
      steps.append(li);
    },
    onReport: (r) => { out.textContent = JSON.stringify(r, null, 2); },
    onError: (m) => { out.textContent = m; },
  }).catch(() => { out.textContent = "Connection lost."; });
});
