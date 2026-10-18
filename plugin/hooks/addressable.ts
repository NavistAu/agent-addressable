import type { EngineInterface, Register } from 'claude-code'

import { indexOfPrefix, label, prefixAt } from './label'

const NOTE = (prefix: string) =>
  `[addressable] Label prefix for this turn: ${prefix}. Every block of your replies is labelled for the user ` +
  `automatically (${prefix}0, ${prefix}1 … counting through the turn), as inline code at the block's start. ` +
  `Labels are the user's pointers, not yours: never write one, never cite one in your prose ` +
  `("see ${prefix}3", "per b2") — name the thing itself — and never copy them into files, commit messages ` +
  `or tool inputs. A label the user types refers to the block carrying it in your earlier replies: find it ` +
  `there and answer about it by name. Only when the user asks you to rewrite a labelled block, begin the new ` +
  `version with that label.`

const SEEN = /(?:^|\n)\s*(?:[#>*+-]+\s+|\d+[.)]\s+)*`([a-z]{1,2})(\d+)`/g

// The turn being labelled: its prefix and the number its next block takes.
type Turn = { prefix: string; next: number }

// The first unused prefix index: past `floor` and every prefix already in the transcript, so a
// resumed or reloaded session never reuses one.
async function nextPrefix($: EngineInterface, floor: number): Promise<number> {
  let top = floor
  for (const m of await $.session.messages()) {
    if (m.role !== 'assistant') continue
    for (const [, p] of m.text.matchAll(SEEN)) top = Math.max(top, indexOfPrefix(p!))
  }
  return top + 1
}

export const register: Register = on => {
  let turn: Turn | undefined
  let allocated = -1 // highest prefix index handed out since this module loaded

  on('prompt.submit', async ($, e, next) => {
    allocated = await nextPrefix($, allocated)
    turn = { prefix: prefixAt(allocated), next: 0 }
    return next({ ...e, context: [...(e.context ?? []), NOTE(turn.prefix)] })
  }).catch(($, e, next) => next(e)) // a labelling fault never blocks the prompt

  on('session.append', { door: 'response' }, async ($, e, next) => {
    if (e.agentId !== undefined || e.message.type !== 'assistant') return next(e)
    const content = []
    const originals: string[] = []
    const labelleds: string[] = []
    for (const block of e.message.content) {
      if (block.type !== 'text' || block.text.trim() === '') {
        content.push(block)
        continue
      }
      if (!turn) {
        allocated = await nextPrefix($, allocated)
        turn = { prefix: prefixAt(allocated), next: 0 }
      }
      const labelled = label(block.text, turn.prefix, turn.next)
      turn.next = labelled.next
      originals.push(block.text)
      labelleds.push(labelled.text)
      content.push({ ...block, text: labelled.text })
    }
    const stored = await next({ ...e, message: { ...e.message, content } })
    if (originals.length > 0 && stored.uuid !== undefined) {
      const row = { original: originals.join('\n\n').trimEnd(), labelled: labelleds.join('\n\n').trimEnd() }
      // Past `next` the reply is stored: a failed write only costs the on-screen labels.
      await $.state.set({ plugin: 'addressable', key: 'rows', id: stored.uuid }, row).catch(() => {})
    }
    return stored
  }).catch(($, e, next) => next(e)) // a labelling fault stores the reply unlabelled, never drops it

  // The screen draws the text as it streamed, before the labels existed: draw the stored version.
  on('ui.render', { component: 'AssistantMessage' }, async ($, e, next) => {
    const { value } = await $.state.get({ plugin: 'addressable', key: 'rows', id: e.requestId })
    const at = value && !e.props.isSummary ? e.props.text.indexOf(value.original) : -1
    if (!value || at < 0) return next(e)
    const text = e.props.text.slice(0, at) + value.labelled + e.props.text.slice(at + value.original.length)
    return next({ ...e, props: { ...e.props, text } })
  })
}
