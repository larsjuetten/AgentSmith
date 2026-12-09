#!/usr/bin/env node
'use strict';

const fs = require('node:fs');
const path = require('node:path');
const readline = require('node:readline');

const cell = value => String(value ?? 'unknown')
  .replace(/[\r\n|]/g, ' ')
  .replace(/[\u0000-\u001f\u007f]/g, '');
const num = value => Number.isFinite(value) ? value.toLocaleString('en-US') : 'unavailable';
const table = (headers, rows) => [
  `| ${headers.join(' | ')} |`,
  `| ${headers.map(() => '---').join(' | ')} |`,
  ...rows.map(row => `| ${row.map(cell).join(' | ')} |`),
].join('\n');

function mcpIdentity(data) {
  const tool = data.toolName || '';
  if (typeof data.serverName === 'string' && data.serverName) {
    return [data.serverName, tool];
  }
  const match = /^mcp__(.+?)__(.+)$/.exec(tool);
  return match ? [match[1], match[2]] : null;
}

async function analyze(input) {
  const skills = new Map();
  const starts = new Map();
  const tools = new Map();
  const reads = [];
  const snapshots = [];
  const mcp = new Map();
  let lineNumber = 0;
  const lines = readline.createInterface({input, crlfDelay: Infinity});

  for await (const line of lines) {
    lineNumber++;
    if (!line.trim()) continue;
    let event;
    try {
      event = JSON.parse(line);
    } catch (error) {
      throw new Error(`Invalid JSON at line ${lineNumber}: ${error.message}`);
    }
    const data = event.data || {};
    if (event.type === 'skill.invoked' && typeof data.name === 'string') {
      const current = skills.get(data.name) || {count: 0};
      current.count++;
      current.path = data.path || current.path;
      if (typeof data.content === 'string') current.chars = data.content.length;
      skills.set(data.name, current);
    } else if (event.type === 'skill.invoked_ref' && typeof data.name === 'string') {
      const current = skills.get(data.name) || {count: 0};
      current.referenceObserved = true;
      current.path = data.path || current.path;
      skills.set(data.name, current);
    } else if (event.type === 'session.usage_record') {
      const usage = data.usage || {};
      if (Number.isFinite(usage.inputTokens) && Number.isFinite(Date.parse(event.timestamp))) {
        snapshots.push({time: event.timestamp, ms: Date.parse(event.timestamp),
          input: usage.inputTokens, max: usage.maxPromptTokens, model: usage.model});
      }
    } else if (event.type === 'tool.execution_start') {
      const name = data.toolName || 'unknown';
      starts.set(data.toolCallId, data);
      tools.set(name, (tools.get(name) || 0) + 1);
      const identity = mcpIdentity(data);
      if (identity) {
        const key = JSON.stringify(identity);
        mcp.set(key, (mcp.get(key) || 0) + 1);
      }
    } else if (event.type === 'tool.execution_complete') {
      const start = starts.get(data.toolCallId);
      if (start && start.toolName === 'view' && data.success === true) {
        const args = start.arguments || {};
        if (typeof args.path === 'string') {
          reads.push({path: args.path, range: args.view_range});
        }
      }
      starts.delete(data.toolCallId);
    }
  }
  return {skills, tools, reads, snapshots, mcp};
}

function render(report) {
  const output = [];
  const skillRows = [...report.skills].sort(([a], [b]) => a.localeCompare(b))
    .map(([name, skill]) => [skill.chars === undefined ? '🟡' : '🟢', name,
      skill.chars === undefined ? 'Invocation reference only' :
        `Delivered content: ${num(skill.chars)} characters`,
      num(skill.count)]);
  output.push('### Skills', table(['Status', 'Skill', 'Observed extent', 'Deliveries'],
    skillRows.length ? skillRows : [['⚪', 'None recorded', 'Unavailable', '0']]));

  const roots = [...report.skills]
    .filter(([, skill]) => skill.path)
    .map(([name, skill]) => [name, path.dirname(path.resolve(skill.path))]);
  const referenceRows = [];
  for (const read of report.reads) {
    const file = path.resolve(read.path);
    for (const [name, root] of roots) {
      const relative = path.relative(root, file);
      if (!relative || relative.startsWith('..' + path.sep) || relative === '..' ||
          path.isAbsolute(relative) || relative === 'SKILL.md') continue;
      const extent = Array.isArray(read.range) ?
        `Requested lines ${read.range[0]}–${read.range[1] === -1 ? 'end' : read.range[1]}` :
        'Full read requested; delivery completeness not verified';
      referenceRows.push(['🟡', name, file, extent]);
    }
  }
  output.push('### Observed reference reads', table(['Status', 'Skill', 'File', 'Extent'],
    referenceRows.length ? referenceRows : [['⚪', 'None recorded', 'Not exhaustive', 'Unavailable']]));

  const samples = report.snapshots.sort((a, b) => a.ms - b.ms);
  const latest = samples.at(-1);
  const metrics = [];
  if (latest) {
    const validMax = Number.isFinite(latest.max) && latest.max >= latest.input;
    metrics.push(['🕒', 'Last request', `${latest.time} (${latest.model || 'unknown model'})`],
      ['🔵', 'Prompt input', `${num(latest.input)} tokens`],
      ['🔵', 'Prompt limit', `${num(latest.max)} tokens`],
      ['🔵', 'Remaining prompt allowance', validMax ? `${num(latest.max - latest.input)} tokens` : 'Unavailable']);
    const candidates = samples.filter(sample => sample !== latest &&
      latest.ms - sample.ms >= 240000 && latest.ms - sample.ms <= 360000 &&
      sample.model && sample.model === latest.model &&
      !samples.some(other => other.ms > sample.ms && other.ms < latest.ms &&
        other.model !== latest.model));
    candidates.sort((a, b) => Math.abs(latest.ms - a.ms - 300000) -
      Math.abs(latest.ms - b.ms - 300000));
    const baseline = candidates[0];
    if (baseline) {
      const delta = latest.input - baseline.input;
      metrics.push([delta > 0 ? '🟠' : delta < 0 ? '🟢' : '🔵', 'Approx. five-minute change',
        `${delta > 0 ? '+' : ''}${num(delta)} tokens since ${baseline.time}`]);
    } else {
      metrics.push(['⚪', 'Approx. five-minute change', 'Unavailable: no comparable sample 4–6 minutes earlier']);
    }
  } else {
    metrics.push(['⚪', 'Prompt snapshots', 'Unavailable']);
  }
  output.push('### Prompt snapshot', table(['Status', 'Metric', 'Value'], metrics));

  const toolRows = [...report.tools].sort(([a], [b]) => a.localeCompare(b))
    .map(([name, count]) => [name, num(count)]);
  output.push('### Tool calls', table(['Tool', 'Started calls'],
    toolRows.length ? toolRows : [['None recorded', '0']]));
  const mcpRows = [...report.mcp].map(([key, count]) => [...JSON.parse(key), num(count)])
    .sort((a, b) => a[0].localeCompare(b[0]) || a[1].localeCompare(b[1]));
  output.push('### MCP servers and tools', table(['Server', 'Tool', 'Started calls'],
    mcpRows.length ? mcpRows : [['None identifiable', 'Unavailable', '0 observed']]));
  output.push('Snapshots are historical, not live. Skill retention, reads through other mechanisms, ' +
    'and MCP identities not exposed by the host cannot be verified.');
  return output.join('\n\n');
}

async function main() {
  if (process.argv.length !== 3) throw new Error('Usage: node dashboard.js <session-events-file>');
  const report = await analyze(fs.createReadStream(process.argv[2], {encoding: 'utf8'}));
  console.log(render(report));
}

if (require.main === module) {
  main().catch(error => {
    console.error(`Context dashboard failed: ${error.message}`);
    process.exitCode = 1;
  });
}

module.exports = {analyze, render};
