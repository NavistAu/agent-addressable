import { expect, test } from 'claude-code/testing'

import { indexOfPrefix, label, prefixAt } from './label'

const run = (text: string, start = 0) => label(text, 'k', start)

test('prefixes run a-z without i, l, o, then two characters, and invert', () => {
  expect([0, 7, 8, 22].map(prefixAt)).toEqual(['a', 'h', 'j', 'y'])
  expect([23, 24, 46, 23 + 23 * 23].map(prefixAt)).toEqual(['aa', 'ab', 'ba', 'aa'])
  for (let n = 0; n < 23 + 529; n++) expect(indexOfPrefix(prefixAt(n))).toBe(n)
  expect(indexOfPrefix('i')).toBe(-1)
})

test('headers, paragraphs and list items take the label inline', () => {
  const r = run('# Cause\n\nThe hook reads it.\n\n- first\n- [ ] second\n1. third\n  more of third\n')
  expect(r.text).toBe(
    '# `k0` Cause\n\n`k1` The hook reads it.\n\n- `k2` first\n- [ ] `k3` second\n1. `k4` third\n  more of third\n',
  )
  expect(r.next).toBe(5)
})

test('code blocks and tables take the label alone on the line above', () => {
  const r = run('```py\n# not a header\n- not an item\n```\n\n| a | b |\n|---|---|\n| 1 | 2 |\n')
  expect(r.text).toBe('`k0`\n```py\n# not a header\n- not an item\n```\n\n`k1`\n| a | b |\n|---|---|\n| 1 | 2 |\n')
})

test('a blockquote is one block, labelled after the first marker', () => {
  expect(run('> one\n> two\n\nafter').text).toBe('> `k0` one\n> two\n\n`k1` after')
})

test('a multi-line paragraph is one block; rules are none', () => {
  expect(run('line one\nline two\n\n---\n\nnext').text).toBe('`k0` line one\nline two\n\n---\n\n`k1` next')
})

test('a paragraph indented under a list item belongs to the item', () => {
  expect(run('- item\n\n  more of item\n\nplain').text).toBe('- `k0` item\n\n  more of item\n\n`k1` plain')
})

test('numbering continues from where the turn left off', () => {
  const r = run('text', 5)
  expect(r.text).toBe('`k5` text')
  expect(r.next).toBe(6)
})

test('blocks already labelled are left alone and the count skips past them', () => {
  const text = '# `k3` Cause\n\n`k4` Done\n\n`k5`\n```\ncode\n```\n\nfresh'
  const r = run(text, 0)
  expect(r.text).toBe(text.replace('fresh', '`k6` fresh'))
  expect(r.next).toBe(7)
})

const TABLE = '| a | b |\n|---|---|\n' + Array.from({ length: 17 }, (_, n) => `| ${n} | x |`).join('\n')

test('a table gets exactly one label, alone on the line above', () => {
  expect(run(`Intro\n\n${TABLE}\n\nAfter`).text).toBe(`\`k0\` Intro\n\n\`k1\`\n${TABLE}\n\n\`k2\` After`)
})

test('a model-written label above a table is kept, not duplicated', () => {
  const r = run(`\`k0\`\n${TABLE}\n\n\`k0\` After`)
  expect(r.text).toBe(`\`k0\`\n${TABLE}\n\n\`k0\` After`)
  expect(r.next).toBe(1)
})

test('an unclosed fence runs to the end', () => {
  expect(run('```\nopen\n- x').text).toBe('`k0`\n```\nopen\n- x')
})

test('labelling twice changes nothing', () => {
  const once = run('# H\n\npara\n\n- a\n\n```\nc\n```\n').text
  expect(label(once, 'k', 0).text).toBe(once)
})
