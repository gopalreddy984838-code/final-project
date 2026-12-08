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
      while (i < lines.length && /^\s*>/.test(lines[i])) quote.push(lines[i++].replace(/^\s*>\s?/, ''));
      output.push(<blockquote className="md-quote" key={`quote-${i}`}>{quote.map((q, n) => <p key={n}>{renderInline(q)}</p>)}</blockquote>);
      continue;