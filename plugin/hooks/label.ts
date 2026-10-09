// Labels the blocks of a markdown text. Pure: text in, labelled text out.
//
// Blocks: header, paragraph, list item, table, code block, blockquote. A label is
// the turn's prefix plus a number, inline code at the start of the block (after
// "# ", the list marker, "> "), or alone on the line above a code block or table.
// A block that already carries a label is left alone.

const ALPHA = 'abcdefghjkmnpqrstuvwxyz'

export const prefixAt = (n: number): string => {
  if (n < 23) return ALPHA[n]!
  const m = n - 23
  return ALPHA[Math.floor(m / 23) % 23]! + ALPHA[m % 23]!
}

// Inverse of prefixAt; -1 for a string that is no prefix.
export const indexOfPrefix = (p: string): number => {
  const a = ALPHA.indexOf(p[0] ?? '')
  const b = ALPHA.indexOf(p[1] ?? '')
  if (p.length === 1) return a
  return p.length === 2 && a >= 0 && b >= 0 ? 23 + a * 23 + b : -1
}

const LABEL = /^`([a-z]{1,2})(\d+)`/
const LABEL_ALONE = /^\s*`([a-z]{1,2})(\d+)`\s*$/
const FENCE = /^( {0,3}|\s*)(`{3,}|~{3,})/
const HEADING = /^( {0,3}#{1,6} +)/
const ITEM = /^(\s*(?:[-*+]|\d{1,9}[.)])\s+(?:\[[ xX]\]\s+)?)/
const QUOTE = /^(\s{0,3}(?:>\s?)+)/
const TABLE = /^\s*\|/
const HR = /^\s{0,3}([-*_])(\s*\1){2,}\s*$/

export type Labelled = { text: string; next: number }

// Labels `text`, numbering from `start`. `next` is the number the following text takes.
export function label(text: string, prefix: string, start: number): Labelled {
  const lines = text.split('\n')
  const out: string[] = []
  let n = start
  let fence: { ch: string; len: number } | undefined
  let table = false // inside a table
  let quote = false // inside a blockquote
  let para = false // inside a paragraph or list item's text
  let inItem = false // the last block was a list item: indented lines continue it
  let labelled = false // a bare label line was just emitted

  const seen = (m: RegExpMatchArray | null) => {
    if (m?.[1] === prefix) n = Math.max(n, Number(m[2]) + 1)
  }
  const fresh = () => `\`${prefix}${n++}\``
  // Label inline at `at` of `line` unless a label already stands there.
  const inline = (line: string, at: number) => {
    const existing = line.slice(at).match(LABEL)
    if (existing) return seen(existing), line
    return `${line.slice(0, at)}${fresh()} ${line.slice(at)}`
  }
  const above = (line: string) => {
    if (!labelled) out.push(`${line.match(/^\s*/)![0]}${fresh()}`)
    labelled = false
  }

  for (const line of lines) {
    if (fence) {
      out.push(line)
      const close = line.match(/^\s*(`{3,}|~{3,})\s*$/)
      if (close && close[1]![0] === fence.ch && close[1]!.length >= fence.len) fence = undefined
      continue
    }
    const alone = line.match(LABEL_ALONE)
    if (alone) {
      seen(alone)
      labelled = true
      para = table = quote = false
      out.push(line)
      continue
    }
    const open = line.match(FENCE)
    if (open) {
      above(line)
      fence = { ch: open[2]![0]!, len: open[2]!.length }
      para = table = quote = false
      out.push(line)
      continue
    }
    if (TABLE.test(line)) {
      if (!table) above(line)
      table = true
      para = quote = false
      out.push(line)
      continue
    }
    labelled = false
    table = false
    if (line.trim() === '') {
      quote = false
      para = false
      out.push(line)
      continue
    }
    const head = line.match(HEADING)
    const item = line.match(ITEM)
    const q = line.match(QUOTE)
    if (HR.test(line)) {
      para = quote = false
      out.push(line)
    } else if (head) {
      para = quote = inItem = false
      out.push(inline(line, head[1]!.length))
    } else if (item) {
      para = inItem = true
      quote = false
      out.push(inline(line, item[1]!.length))
    } else if (q) {
      inItem = false
      if (!quote) out.push(inline(line, q[1]!.length))
      else out.push(line)
      quote = true
      para = false
    } else if (para || (inItem && /^\s{2,}/.test(line))) {
      out.push(line) // continuation of a paragraph or list item
    } else {
      para = true
      inItem = false
      quote = false
      out.push(inline(line, line.match(/^\s*/)![0].length))
    }
  }
  return { text: out.join('\n'), next: n }
}
