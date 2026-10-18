import { expect, test } from 'claude-code/testing'

import { register } from './addressable'

// The hooks the module registers, called directly with a stand-in `$` and a `next` that stores.
type Hook = (...a: any[]) => Promise<any>
function load(history: { role: string; text: string }[] | (() => never) = []) {
  const hooks: Record<string, Hook> = {}
  register(((name: string, _matcher: unknown, fn?: Hook) => {
    const body = fn ?? (_matcher as Hook)
    hooks[name] = body
    return {
      catch: (onError: Hook) => {
        hooks[name] = async ($: any, e: any, next: any) => body($, e, next).catch(() => onError($, e, next))
      },
    }
  }) as never, {} as never)
  const rows = new Map<string, unknown>()
  const $ = {
    session: { messages: async () => (typeof history === 'function' ? history() : history) },
    state: {
      get: async (ref: { id: string }) => ({ value: rows.get(ref.id), version: 0 }),
      set: async (ref: { id: string }, value: unknown) => void rows.set(ref.id, value),
    },
  }
  const prompt = async () => {
    let seen: any
    await hooks['prompt.submit']!($, { text: 'hi' }, async (e: any) => ((seen = e), e))
    return seen.context?.at(-1) as string
  }
  const append = async (content: unknown[], extra: object = {}, uuid = 'u1') => {
    const e = { message: { type: 'assistant', content }, door: 'response', uuid, ...extra }
    let stored: any
    const out = await hooks['session.append']!($, e, async (x: any) => ((stored = x), { message: x.message, uuid }))
    return { out, stored }
  }
  const render = (requestId: string, text: string, props: object = {}) =>
    hooks['ui.render']!($, { requestId, props: { text, ...props } }, async (e: any) => e)
  return { prompt, append, render }
}

const text = (t: string) => ({ type: 'text', text: t })

test('the prompt hook hands out the next prefix and tells Claude which', async () => {
  const m = load()
  expect(await m.prompt()).toContain('prefix for this turn: a.')
  expect(await m.prompt()).toContain('prefix for this turn: b.')
})

test('the prefix continues after the labels already in the transcript', async () => {
  const m = load([{ role: 'assistant', text: '# `c0` Title\n\n`c1` body' }, { role: 'user', text: '`z9` not mine' }])
  expect(await m.prompt()).toContain('prefix for this turn: d.')
})

test('every text block of a turn is labelled, numbering across tool calls', async () => {
  const m = load()
  await m.prompt()
  const first = await m.append([text('# Plan\n\nDo it.')], {}, 'u1')
  expect(first.stored.message.content[0].text).toBe('# `a0` Plan\n\n`a1` Do it.')
  await m.append([{ type: 'tool_use', id: 't', name: 'Bash', input: {} }], {}, 'u2')
  const last = await m.append([text('Done.')], {}, 'u3')
  expect(last.stored.message.content[0].text).toBe('`a2` Done.')
})

test('thinking and tool blocks pass through; a new turn restarts the numbering', async () => {
  const m = load()
  await m.prompt()
  const think = { type: 'thinking', thinking: 'hm' }
  const r = await m.append([think, text('x')])
  expect(r.stored.message.content).toEqual([think, text('`a0` x')])
  await m.prompt()
  expect((await m.append([text('y')])).stored.message.content[0].text).toBe('`b0` y')
})

test('subagent rows and non-assistant rows are left untouched', async () => {
  const m = load()
  await m.prompt()
  const sub = await m.append([text('x')], { agentId: 'ag1' })
  expect(sub.stored.message.content[0].text).toBe('x')
  const user = await m.append([text('x')], { message: { type: 'user', content: [text('x')] } })
  expect(user.stored.message.content[0].text).toBe('x')
})

test('a block Claude labelled itself is kept and the count moves past it', async () => {
  const m = load()
  await m.prompt()
  const r = await m.append([text('`a0` mine\n\nrest')])
  expect(r.stored.message.content[0].text).toBe('`a0` mine\n\n`a1` rest')
})

test('the screen draws the stored labels, keeping what the display added around them', async () => {
  const m = load()
  await m.prompt()
  await m.append([text('# Plan\n\nDo it.')], {}, 'u1')
  const drawn = await m.render('u1', '\x1b[90m[12:00:00]\x1b[0m # Plan\n\nDo it.')
  expect(drawn.props.text).toBe('\x1b[90m[12:00:00]\x1b[0m # `a0` Plan\n\n`a1` Do it.')
  expect((await m.render('u1', '# Pla')).props.text).toBe('# Pla') // still streaming
  expect((await m.render('other', 'x')).props.text).toBe('x')
})

test('a labelling fault passes the prompt and the reply through untouched', async () => {
  const m = load(() => {
    throw new Error('transcript unreadable')
  })
  expect(await m.prompt()).toBeUndefined() // reached `next` with no note added
  const { stored } = await m.append([text('hello')])
  expect(stored.message.content).toEqual([text('hello')])
})
