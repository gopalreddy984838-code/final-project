import { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1';

function MarkdownContent({ content }) {
  const markdown = typeof content === 'string'
    ? content
    : JSON.stringify(content ?? '', null, 2);

  return (
    <div className="markdown-body">
      <ReactMarkdown remarkPlugins={[remarkGfm]}>
        {markdown}
      </ReactMarkdown>
    </div>
  );
}

export default function App() {
  const [query, setQuery] = useState('Plan a 3-day trip to Goa for two people with a moderate budget.');
  const [result, setResult] = useState(null);
  const [threadId, setThreadId] = useState('');
  const [feedback, setFeedback] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  async function request(path, body) {
    setLoading(true);
    setError('');

    try {
      const response = await fetch(`${API_BASE}${path}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || `Request failed (${response.status})`);
      }

      setResult(data);
      setThreadId(data.thread_id || '');
    } catch (e) {
      setError(e.message || 'Request failed');
    } finally {
      setLoading(false);
    }
  }

  const payload = result?.result || {};

  return (
    <main className="page">
      <header>
        <div className="eyebrow">WAYPOINT AI</div>
        <h1>Your next trip, planned intelligently.</h1>
        <p>Multi-agent travel planning powered by FastAPI and LangGraph.</p>
      </header>

      <section className="panel">
        <label htmlFor="query">Where would you like to go?</label>
        <textarea
          id="query"
          rows="4"
          value={query}
          onChange={e => setQuery(e.target.value)}
        />
        <button
          disabled={loading || query.trim().length < 8}
          onClick={() => request('/travel/plan', { user_id: 'guest', query })}
        >
          {loading ? 'Planning…' : 'Create travel plan'}
        </button>
        {error && <p className="error">{error}</p>}
      </section>

      {result && (
        <section className="panel output">
          <div className="status">Status: {result.status}</div>

          {payload.approval && (
            <div className="approval">
              <h2>Approval required</h2>
              <p>
                {payload.approval.question ||
                  'Review the proposed plan before continuing.'}
              </p>

              {payload.approval.draft_itinerary && (
                <MarkdownContent content={payload.approval.draft_itinerary} />
              )}

              <textarea
                rows="2"
                placeholder="Optional feedback"
                value={feedback}
                onChange={e => setFeedback(e.target.value)}
              />

              <div className="actions">
                <button
                  onClick={() => request('/travel/approve', {
                    thread_id: threadId,
                    approved: true,
                    feedback
                  })}
                  disabled={loading}
                >
                  Approve plan
                </button>
                <button
                  className="secondary"
                  onClick={() => request('/travel/approve', {
                    thread_id: threadId,
                    approved: false,
                    feedback
                  })}
                  disabled={loading}
                >
                  Request changes
                </button>
              </div>
            </div>
          )}

          <h2>Travel plan response</h2>
          <MarkdownContent
            content={payload.final_response ?? JSON.stringify(payload, null, 2)}
          />
        </section>
      )}

      <footer>
        <a
          href={`${API_BASE.replace(/\/api\/v1$/, '')}/docs`}
          target="_blank"
          rel="noreferrer"
        >
          Backend API documentation
        </a>
      </footer>
    </main>
  );
}
