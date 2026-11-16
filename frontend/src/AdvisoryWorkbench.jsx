import { useState } from "react";
import axios from "axios";
import "./AdvisoryWorkbench.css";

const defaults = { starting_balance: 100, income: 10, cost: 8, volatility: 4, turns: 30, trials: 100, seed: 42 };
const labels = { starting_balance: "Starting resources", income: "Income per turn", cost: "Cost per turn", volatility: "Income variation (+/−)", turns: "Turns", trials: "Trials", seed: "Random seed" };

export default function AdvisoryWorkbench({ api, onDiscuss }) {
  const [tab, setTab] = useState("messenger");
  const [recipient, setRecipient] = useState("");
  const [message, setMessage] = useState("");
  const [game, setGame] = useState(defaults);
  const [sequence, setSequence] = useState("ACGTACGT");
  const [tax, setTax] = useState({ country: "United States", region: "", year: new Date().getFullYear(), status: "Not sure", goal: "Understand what information I need to estimate my taxes" });
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const run = async (endpoint, payload) => {
    setBusy(true); setError(""); setResult(null);
    try {
      const { data } = await axios.post(`${api}${endpoint}`, payload);
      setResult(data);
    } catch (e) {
      const detail = e.response?.data?.detail;
      setError(typeof detail === "string" ? detail : "Please check the inputs and connection, then try again.");
    } finally { setBusy(false); }
  };

  return (
    <details className="advisory-workbench" data-testid="advisory-workbench">
      <summary>Selene's advisory workspace</summary>
      <label>Choose a tool
        <select value={tab} disabled={busy} onChange={e => { setTab(e.target.value); setResult(null); setError(""); }}>
          <option value="messenger">Facebook Messenger drafts</option>
          <option value="tax">Tax planning questions</option>
          <option value="games">Game design and simulation</option>
          <option value="biology">DNA learning</option>
          <option value="sales">App sales and general fund</option>
        </select>
      </label>

      {tab === "messenger" && <form onSubmit={e => { e.preventDefault(); run("/messenger/draft", { recipient_psid: recipient, text: message }); }}>
        <h2>Facebook Messenger</h2>
        <p>Prepare a Page-message draft. Delivery is not connected; nothing here sends a message.</p>
        <label>Page-scoped recipient ID<input required maxLength={64} inputMode="numeric" value={recipient} onChange={e => { setRecipient(e.target.value); setResult(null); }} /></label>
        <label>Message<textarea required maxLength={2000} value={message} onChange={e => { setMessage(e.target.value); setResult(null); }} /></label>
        <button disabled={busy}>Review draft</button>
        {result?.status === "draft_only" && <section aria-label="Draft preview">
          <p><strong>Draft — not sent</strong></p>
          <p>Recipient: {result.payload.recipient.id}</p>
          <blockquote>{result.payload.message.text}</blockquote>
          <p>{result.delivery_blocker}</p>
          <button type="button" disabled>Send unavailable — connect Facebook Page</button>
        </section>}
      </form>}

      {tab === "tax" && <form onSubmit={e => {
        e.preventDefault();
        onDiscuss(`Help me plan my taxes. Country: ${tax.country}; state/local jurisdiction: ${tax.region || "ask me"}; tax year: ${tax.year}; filing status: ${tax.status}; goal: ${tax.goal}. First identify missing information and applicable official tax-authority sources. Do not invent rates, treat withholding as total tax, request SSNs, or claim to file a return.`, "selene");
      }}>
        <h2>Tax planning</h2>
        <p>Prepare questions for Selene. This is not a tax-return filing tool or a verified tax calculator.</p>
        {Object.entries({ country: "Country", region: "State / local jurisdiction", year: "Tax year", status: "Filing status", goal: "What do you want to work out?" }).map(([key, label]) => <label key={key}>{label}<input required={key !== "region"} type={key === "year" ? "number" : "text"} min={key === "year" ? 2000 : undefined} max={key === "year" ? 2100 : undefined} maxLength={300} value={tax[key]} onChange={e => setTax({ ...tax, [key]: e.target.value })} /></label>)}
        <p>Leave out SSNs, account numbers, and private tax documents.</p>
        <button>Prepare question in chat</button>
        <p><a href="https://www.irs.gov/individuals/tax-withholding-estimator" target="_blank" rel="noopener noreferrer">IRS withholding estimator</a> · <a href="https://www.irs.gov/individuals/tax-withholding-estimator-faqs" target="_blank" rel="noopener noreferrer">Eligibility and limitations</a></p>
      </form>}

      {tab === "games" && <form onSubmit={e => { e.preventDefault(); run("/games/simulate", game); }}>
        <h2>Game-economy sandbox</h2>
        <p>Compare fictional resource-balance scenarios. Selene advises; you choose what to build.</p>
        <div className="advisory-fields">{Object.entries(game).map(([key, value]) => <label key={key}>{labels[key]}<input required type="number" min={key === "turns" || key === "trials" ? 1 : key === "seed" ? undefined : 0} max={key === "turns" ? 200 : key === "trials" ? 1000 : key === "seed" ? undefined : 1000000} step={["turns", "trials", "seed"].includes(key) ? 1 : "any"} value={value} onChange={e => { setGame({ ...game, [key]: e.target.value === "" ? "" : Number(e.target.value) }); setResult(null); }} /></label>)}</div>
        <button disabled={busy}>Run simulation</button>
        {result?.kind === "toy_game_economy" && <section aria-label="Simulation results">
          <p>Average final resources: <strong>{result.mean_final_resources}</strong></p>
          <p>Final range: {result.min_final_resources}–{result.max_final_resources}; runs reaching zero: {result.depletion_percent}%.</p>
          <p>{result.assumptions}</p>
          <button type="button" onClick={() => onDiscuss(`Advise on a game design using this toy economy. Inputs: ${JSON.stringify(game)}. Simulation: ${JSON.stringify(result)}. Explain limitations and suggest one next experiment; do not start an autonomous build.`, "iris")}>Discuss game design</button>
        </section>}
      </form>}

      {tab === "biology" && <form onSubmit={e => { e.preventDefault(); run("/biology/analyze", { sequence }); }}>
        <h2>DNA learning</h2>
        <p>Explore base counts and GC composition using a short educational sequence. This tool does not synthesize DNA or validate biological function.</p>
        <label>Sequence (A, C, G, T)<textarea required maxLength={4000} value={sequence} onChange={e => { setSequence(e.target.value); setResult(null); }} /></label>
        <button disabled={busy}>Analyze composition</button>
        <button type="button" onClick={() => onDiscuss("Explain conceptually how DNA synthesis differs from copying DNA, and how researchers evaluate quality and safety. Keep this an educational overview rather than a laboratory protocol.", "selene")}>Ask about DNA synthesis</button>
        {result?.kind === "educational_sequence_composition" && <section>
          <p>{result.length} bases; GC content: {result.gc_percent}%.</p>
          <p>{Object.entries(result.base_counts).map(([base, count]) => `${base}: ${count}`).join(" · ")}</p>
          <p>{result.scope}</p>
        </section>}
      </form>}

      {tab === "sales" && <section>
        <h2>Selene by Omni</h2>
        <p>A thoughtful AI companion for financial learning, creative planning, and educational simulations, with optional source-linked research and user-controlled voice.</p>
        <p>Planned proceeds destination: <strong>General fund</strong>.</p>
        <p>Checkout and payouts are disabled until the fund's legal owner and payment account are configured. No nonprofit status or tax deduction is implied.</p>
      </section>}
      {busy && <p role="status">Working…</p>}
      {error && <p role="alert">{error}</p>}
    </details>
  );
}
