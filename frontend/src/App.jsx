import { useState } from 'react';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1';

// A small Markdown renderer built with React only (no Markdown packages).
// Supports headings, paragraphs, emphasis, links, lists, task lists, tables,
// blockquotes, horizontal rules, inline code and fenced code blocks.
function renderInline(source) {
  const pattern = /(\[[^\]]+\]\(https?:\/\/[^\s)]+\)|`[^`]+`|\*\*[^*]+\*\*|__[^_]+__|~~[^~]+~~|(?<!\*)\*[^*\n]+\*(?!\*)|(?<!_)_[^_\n]+_(?!_))/g;
  return source.split(pattern).filter(Boolean).map((part, index) => {
    const link = part.match(/^\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)$/);
    if (link) return <a key={index} href={link[2]} target="_blank" rel="noreferrer">{link[1]}</a>;
    if (part.startsWith('**') && part.endsWith('**')) return <strong key={index}>{part.slice(2, -2)}</strong>;
    if (part.startsWith('__') && part.endsWith('__')) return <strong key={index}>{part.slice(2, -2)}</strong>;
    if (part.startsWith('~~') && part.endsWith('~~')) return <del key={index}>{part.slice(2, -2)}</del>;
    if (part.startsWith('`') && part.endsWith('`')) return <code key={index}>{part.slice(1, -1)}</code>;
    if ((part.startsWith('*') && part.endsWith('*')) || (part.startsWith('_') && part.endsWith('_'))) {
      return <em key={index}>{part.slice(1, -1)}</em>;
    }
    return part;
  });
}

function splitTableRow(line) {
  return line.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map(cell => cell.trim());
}

function isTableDivider(line) {
  return /^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$/.test(line);
}

function MarkdownContent({ content }) {
  const [checked, setChecked] = useState({});
  const markdown = typeof content === 'string' ? content : JSON.stringify(content ?? '', null, 2);
  const lines = markdown.replace(/\r\n?/g, '\n').split('\n');
  const output = [];
  let i = 0;
  let taskIndex = 0;

  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) { i += 1; continue; }

    // Fenced code blocks
    if (line.trim().startsWith('```')) {
      const codeLines = [];
      i += 1;
      while (i < lines.length && !lines[i].trim().startsWith('```')) codeLines.push(lines[i++]);
      i += 1;
      output.push(<pre className="md-code-block" key={`code-${i}`}><code>{codeLines.join('\n')}</code></pre>);
      continue;
    }

    // Markdown table: header + divider + body rows
    if (line.includes('|') && i + 1 < lines.length && isTableDivider(lines[i + 1])) {
      const headers = splitTableRow(line);
      i += 2;
      const rows = [];
      while (i < lines.length && lines[i].includes('|') && lines[i].trim()) rows.push(splitTableRow(lines[i++]));
      output.push(
        <div className="md-table-wrap" key={`table-${i}`}>
          <table className="md-table">
            <thead><tr>{headers.map((cell, n) => <th key={n}>{renderInline(cell)}</th>)}</tr></thead>
            <tbody>{rows.map((row, r) => <tr key={r}>{headers.map((_, c) => {
              const cell = row[c] || '';
              if (/^(✓|✔️|☐|\[ \])$/.test(cell.trim())) {
                const id = `table-${i}-${r}-${c}`;
                return <td key={c} className="md-check-cell"><input aria-label="Mark item complete" type="checkbox" checked={checked[id] ?? false} onChange={e => setChecked(old => ({ ...old, [id]: e.target.checked }))} /></td>;
              }
              return <td key={c}>{renderInline(cell)}</td>;
            })}</tr>)}</tbody>
          </table>
        </div>
      );
      continue;
    }

    const heading = line.match(/^(#{1,6})\s+(.+)$/);
    if (heading) {
      const level = heading[1].length;
      const HeadingTag = `h${level}`;
      output.push(<HeadingTag key={`heading-${i}`} className="md-heading">{renderInline(heading[2])}</HeadingTag>);
      i += 1;
      continue;
    }

    if (/^\s*(---+|\*\s*\*\s*\*|___+)\s*$/.test(line)) {
      output.push(<hr className="md-divider" key={`hr-${i++}`} />);
      continue;
    }

    if (/^\s*>/.test(line)) {
      const quote = [];
      while (i < lines.length && /^\s*>/.test(lines[i])) {
        quote.push(lines[i].replace(/^\s*>\s?/, ''));
        i += 1;
      }
      output.push(
        <blockquote className="md-quote" key={`quote-${i}`}>
          {quote.map((quoteLine, quoteIndex) => (
            <p key={quoteIndex}>{renderInline(quoteLine)}</p>
          ))}
        </blockquote>
      );
      continue;
    }

    if (/^\s*([-*+]\s+|\d+\.\s+)/.test(line)) {
      const ordered = /^\s*\d+\.\s+/.test(line);
      const items = [];
      while (i < lines.length && /^\s*([-*+]\s+|\d+\.\s+)/.test(lines[i])) {
        const raw = lines[i++].replace(/^\s*(?:[-*+]\s+|\d+\.\s+)/, '');
        const task = raw.match(/^\[([ xX])\]\s*(.*)$/);
        const id = taskIndex++;
        items.push(task
          ? <li className="md-task" key={id}><label><input type="checkbox" checked={checked[id] ?? (task[1].toLowerCase() === 'x')} onChange={e => setChecked(old => ({ ...old, [id]: e.target.checked }))} /><span className={(checked[id] ?? (task[1].toLowerCase() === 'x')) ? 'is-checked' : ''}>{renderInline(task[2])}</span></label></li>
          : <li key={id}>{renderInline(raw)}</li>);
      }
      const ListTag = ordered ? 'ol' : 'ul';
      output.push(<ListTag className="md-list" key={`list-${i}`}>{items}</ListTag>);
      continue;
    }

    // Join consecutive ordinary lines into one paragraph.
    const paragraph = [line.trim()];
    i += 1;
    while (i < lines.length && lines[i].trim() &&
      !/^(#{1,6}\s|\s*>|\s*([-*+]\s+|\d+\.\s+)|```)/.test(lines[i]) &&
      !(lines[i].includes('|') && i + 1 < lines.length && isTableDivider(lines[i + 1])) &&
      !/^\s*(---+|\*\s*\*\s*\*|___+)\s*$/.test(lines[i])) {
      paragraph.push(lines[i].trim());
      i += 1;
    }
    output.push(<p className="md-paragraph" key={`p-${i}`}>{renderInline(paragraph.join(' '))}</p>);
  }

  return <div className="markdown-body">{output}</div>;
}

function ResultSection({ title, content, defaultOpen = false }) {
  if (!content) return null;
  return <details className="result-section" open={defaultOpen}>
    <summary>{title}</summary>
    <MarkdownContent content={content} />
  </details>;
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
      if (!response.ok) throw new Error(data.detail || `Request failed (${response.status})`);
      setResult(data);
      setThreadId(data.thread_id || data.result?.thread_id || '');
    } catch (e) {
      setError(e.message || 'Request failed');
    } finally {
      setLoading(false);
    }
  }

  const payload = result?.result || {};
  const approval = payload.approval;
  const finalResponse = payload.final_response;

  return <main className="page">
    <header>
      <div className="eyebrow">WAYPOINT AI</div>
      <h1>Your next trip, planned intelligently.</h1>
      <p>Multi-agent travel planning powered by FastAPI and LangGraph.</p>
    </header>

    <section className="panel">
      <label htmlFor="query">Where would you like to go?</label>
      <textarea id="query" rows="4" value={query} onChange={e => setQuery(e.target.value)} />
      <button disabled={loading || query.trim().length < 8} onClick={() => request('/travel/plan', { user_id: 'guest', query })}>
        {loading ? 'Planning…' : 'Create travel plan'}
      </button>
      {error && <p className="error">{error}</p>}
    </section>

    {result && <section className="panel output">
      <div className="status">Status: {result.status || 'Response received'}</div>

      {approval && <div className="approval">
        <h2>Approval required</h2>
        <p>{approval.question || 'Review the proposed plan before continuing.'}</p>
        <MarkdownContent content={approval.draft_itinerary || ''} />
        <label htmlFor="feedback">Optional feedback</label>
        <textarea id="feedback" rows="2" placeholder="Tell the planner what you would like to change" value={feedback} onChange={e => setFeedback(e.target.value)} />
        <div className="actions">
          <button onClick={() => request('/travel/approve', { thread_id: threadId, approved: true, feedback })} disabled={loading}>Approve plan</button>
          <button className="secondary" onClick={() => request('/travel/approve', { thread_id: threadId, approved: false, feedback })} disabled={loading}>Request changes</button>
        </div>
      </div>}

      {finalResponse && <ResultSection title="Final travel plan" content={finalResponse} defaultOpen={!approval} />}
      {payload.itinerary && <ResultSection title="Detailed itinerary" content={payload.itinerary} />}
      {payload.flight_results && <ResultSection title="Flight planning" content={payload.flight_results} />}
      {payload.hotel_results && <ResultSection title="Accommodation" content={payload.hotel_results} />}
      {payload.budget_results && <ResultSection title="Budget analysis" content={payload.budget_results} />}
      {!approval && !finalResponse && !payload.itinerary && !payload.flight_results && !payload.hotel_results && !payload.budget_results &&
        <pre className="json-fallback">{JSON.stringify(payload, null, 2)}</pre>}
    </section>}

    <footer><a href={`${API_BASE.replace(/\/api\/v1$/, '')}/docs`} target="_blank" rel="noreferrer">Backend API documentation</a></footer>
  </main>;
}
