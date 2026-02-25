import { useState } from "react";
import Card from "./Card";
import { aiAPI } from "../api/client";

function BulletList({ title, items }) {
  return (
    <div>
      <p className="text-xs font-semibold text-gray-700 uppercase tracking-wide mb-1">{title}</p>
      {Array.isArray(items) && items.length > 0 ? (
        <ul className="list-disc ml-5 space-y-1 text-sm text-gray-700">
          {items.map((item, idx) => (
            <li key={`${title}-${idx}`}>{item}</li>
          ))}
        </ul>
      ) : (
        <p className="text-sm text-gray-500">No items.</p>
      )}
    </div>
  );
}

export default function AIInsightsPanel({ moduleName, moduleTitle, context = {} }) {
  const [prompt, setPrompt] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const generate = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await aiAPI.insights({
        module_name: moduleName,
        module_title: moduleTitle,
        user_prompt: prompt,
        context,
      });
      setResult(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || "Failed to generate AI insights");
      setResult(null);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Card
      title="AI Insights, Recommendations & Next Best Actions"
      actions={
        <button
          type="button"
          onClick={generate}
          disabled={loading}
          className="px-3 py-1.5 rounded-lg bg-violet-600 text-white text-xs font-medium hover:bg-violet-700 disabled:opacity-50"
        >
          {loading ? "Generating..." : "Generate AI Insights"}
        </button>
      }
    >
      <div className="space-y-3">
        <p className="text-xs text-gray-500">
          Trigger-based only. AI output is generated only when you click the button.
        </p>
        <textarea
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="Optional: Ask a focused question for this module (for example, high-risk cases to prioritize)."
          className="w-full min-h-[76px] rounded-lg border border-gray-300 px-3 py-2 text-sm"
        />

        {error && <div className="rounded-lg bg-red-50 border border-red-200 px-3 py-2 text-sm text-red-700">{error}</div>}

        {result && (
          <div className="rounded-lg border border-violet-100 bg-violet-50/40 p-3 space-y-3">
            <div className="text-xs text-gray-600">
              Source: {result.source || "unknown"} | Model: {result.model || "unknown"} | Generated: {result.generated_at ? new Date(result.generated_at).toLocaleString() : "—"}
            </div>
            <BulletList title="Insights" items={result.insights} />
            <BulletList title="Recommendations" items={result.recommendations} />
            <BulletList title="Next Best Actions" items={result.next_best_actions} />
          </div>
        )}
      </div>
    </Card>
  );
}
