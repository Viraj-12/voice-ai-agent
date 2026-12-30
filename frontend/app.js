async function loadHealth() {
  const el = document.getElementById("health-badges");
  try {
    const res = await fetch("/api/health");
    const data = await res.json();
    const items = [
      ["Gemini LLM", data.gemini_configured],
      ["LangSmith", data.langsmith_configured],
      ["PostgreSQL", data.postgres_configured],
      ["MongoDB", data.mongo_configured],
    ];
    el.innerHTML = items
      .map(([name, ok]) => `<span class="badge ${ok ? "ok" : "warn"}">${name}: ${ok ? "Connected" : "Fallback/Unset"}</span>`)
      .join("");
  } catch {
    el.innerHTML = `<span class="badge warn">Backend offline</span>`;
  }
}

document.getElementById("btn-sim").addEventListener("click", async (e) => {
  const btn = e.target;
  const out = document.getElementById("sim-output");
  btn.disabled = true;
  out.classList.remove("hidden");
  out.textContent = "Running LangGraph agent...";

  try {
    const res = await fetch("/api/simulate-call", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        customer_name: document.getElementById("sim-name").value,
        appliance: document.getElementById("sim-appliance").value,
        booked_slot: document.getElementById("sim-slot").value,
        dtmf_input: document.getElementById("sim-key").value,
        customer_reply: document.getElementById("sim-reply").value,
      }),
    });
    const data = await res.json();
    out.textContent = JSON.stringify(
      {
        call_outcome: data.call_outcome,
        decision: data.decision,
        assigned_technician: data.assigned_technician,
        assigned_slot: data.assigned_slot,
        needs_human: data.needs_human,
        decision_reason: data.decision_reason,
        extracted_details: data.extracted_details,
        rag_answer: data.rag_answer,
        transcript: data.transcript,
      },
      null,
      2
    );
  } catch (err) {
    out.textContent = "Error: " + err.message;
  } finally {
    btn.disabled = false;
  }
});

document.getElementById("btn-batch").addEventListener("click", async (e) => {
  const btn = e.target;
  const container = document.getElementById("batch-output");
  btn.disabled = true;
  container.innerHTML = "<p>Running 10 visits + 4 waitlist customers...</p>";

  try {
    const res = await fetch("/api/run-batch", { method: "POST" });
    const data = await res.json();
    const rows = data.final_schedule
      .map(
        (s) => `<tr>
          <td>${s.technician_id} (${s.technician_name})</td>
          <td>${s.time_slot}</td>
          <td>${s.visit_id}</td>
          <td>${s.customer_name}</td>
          <td>${s.appliance}</td>
          <td>${s.source}</td>
          <td>${s.decision_reason}</td>
        </tr>`
      )
      .join("");

    const handoffs = data.human_handoffs
      .map((h) => `<li><strong>${h.visit_id} (${h.customer_name}):</strong> ${h.human_handoff_reason}</li>`)
      .join("");

    container.innerHTML = `
      <p><strong>DB Mode:</strong> PostgreSQL = <code>${data.postgres_mode}</code> | MongoDB = <code>${data.mongo_mode}</code></p>
      <h3>Tomorrow's Final Technician Schedule (${data.scheduled_date})</h3>
      <table>
        <thead><tr><th>Technician</th><th>Slot</th><th>Visit</th><th>Customer</th><th>Appliance</th><th>Source</th><th>Reason</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
      <h3>Human Handoffs (${data.human_handoffs.length})</h3>
      <ul>${handoffs || "<li>None</li>"}</ul>
    `;
  } catch (err) {
    container.innerHTML = `<p>Error: ${err.message}</p>`;
  } finally {
    btn.disabled = false;
  }
});

document.getElementById("btn-tests").addEventListener("click", async (e) => {
  const btn = e.target;
  const container = document.getElementById("tests-output");
  btn.disabled = true;
  container.innerHTML = "<p>Running all 8 test cases...</p>";

  try {
    const res = await fetch("/api/run-test-cases", { method: "POST" });
    const data = await res.json();
    const rows = data.results
      .map(
        (r) => `<tr>
          <td>Case ${r.case}</td>
          <td>${r.title}</td>
          <td><code>${r.call_outcome}</code></td>
          <td><span class="pill ${r.decision}">${r.decision}</span></td>
          <td>${r.needs_human ? "Yes" : "No"}</td>
          <td>${r.decision_reason}</td>
        </tr>`
      )
      .join("");

    container.innerHTML = `
      <table>
        <thead><tr><th>#</th><th>Test Case</th><th>Call Outcome</th><th>Decision</th><th>Human?</th><th>Reason</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
    `;
  } catch (err) {
    container.innerHTML = `<p>Error: ${err.message}</p>`;
  } finally {
    btn.disabled = false;
  }
});

loadHealth();
