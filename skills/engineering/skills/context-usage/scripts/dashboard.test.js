'use strict';

const assert = require('node:assert/strict');
const {Readable} = require('node:stream');
const test = require('node:test');
const {analyze, render} = require('./dashboard');

const event = (type, timestamp, data) => ({type, timestamp, data});
const source = events => Readable.from(events.map(value => JSON.stringify(value) + '\n'));

test('reports delivered skills, successful reference reads and tool calls only', async () => {
  const events = [
    event('skill.invoked', '2026-01-01T10:00:00Z',
      {name: 'demo', path: '/skills/demo/SKILL.md', content: 'abc'}),
    event('skill.invoked_ref', '2026-01-01T10:00:01Z', {name: 'reference-only'}),
    event('tool.execution_start', '2026-01-01T10:00:02Z',
      {toolCallId: '1', toolName: 'view', arguments: {path: '/skills/demo/ref.md', view_range: [1, 5]}}),
    event('tool.execution_complete', '2026-01-01T10:00:03Z',
      {toolCallId: '1', success: true, result: {content: 'text'}}),
    event('tool.execution_start', '2026-01-01T10:00:04Z',
      {toolCallId: '2', toolName: 'view', arguments: {path: '/skills/demo/failed.md'}}),
    event('tool.execution_complete', '2026-01-01T10:00:05Z',
      {toolCallId: '2', success: false}),
    event('tool.execution_start', '2026-01-01T10:00:06Z',
      {toolCallId: '3', toolName: 'mcp__my_server__fetch'}),
  ];
  const output = render(await analyze(source(events)));
  assert.match(output, /demo \| Delivered content: 3 characters/);
  assert.match(output, /reference-only \| Invocation reference only/);
  assert.match(output, /ref\.md \| Requested lines 1–5/);
  assert.doesNotMatch(output, /failed\.md/);
  assert.match(output, /my_server \| fetch \| 1/);
  assert.match(output, /view \| 2/);
});

test('reports snapshot limit, remaining allowance and comparable growth', async () => {
  const usage = (time, input, model = 'model') =>
    event('session.usage_record', time, {usage: {inputTokens: input, maxPromptTokens: 1000, model}});
  const output = render(await analyze(source([
    usage('2026-01-01T10:00:00Z', 100),
    usage('2026-01-01T10:05:00Z', 250),
  ])));
  assert.match(output, /Remaining prompt allowance \| 750 tokens/);
  assert.match(output, /five-minute change \| \+150 tokens/);
});

test('does not compare incompatible models or guess missing capacity', async () => {
  const usage = (time, input, model) =>
    event('session.usage_record', time, {usage: {inputTokens: input, model}});
  const output = render(await analyze(source([
    usage('2026-01-01T10:00:00Z', 100, 'a'),
    usage('2026-01-01T10:02:00Z', 200, 'b'),
    usage('2026-01-01T10:05:00Z', 150, 'a'),
  ])));
  assert.match(output, /Remaining prompt allowance \| Unavailable/);
  assert.match(output, /five-minute change \| Unavailable/);
});

test('fails explicitly on malformed session data', async () => {
  await assert.rejects(analyze(Readable.from(['not json\n'])), /Invalid JSON at line 1/);
});
