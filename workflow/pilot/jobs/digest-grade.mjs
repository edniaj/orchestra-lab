import { parse } from './parse.mjs'

const flags = [false, true]

function* forecasts() {
  for (const cutoff of [2, 10]) {
    // Exercise both orderings of publication and import on either side of cutoff.
    const days = [cutoff - 2, cutoff - 1, cutoff, cutoff + 1, cutoff + 2]
    for (const published of days) for (const imported of days)
    for (const withdrawn of flags) for (const fallback of flags)
    for (const fallbackWithdrawn of flags) {
      const input = { published, imported, cutoff, withdrawn, fallback, fallbackWithdrawn }
      const latest = !withdrawn && Math.max(published, imported) <= cutoff
      const source = latest ? 'LATEST' : fallback && !fallbackWithdrawn ? 'PREVIOUS' : 'EMPTY'
      yield { input, source }
    }
  }
}

function* deliveries(send) {
  for (const changed of flags) for (const muted of flags) for (const failed of flags)
  for (const confirmed of flags) for (const sameDay of flags) for (const sameSource of flags) {
    const input = { changed, muted, failed, confirmed, sameDay, sameSource }
    const duplicate = confirmed && sameDay && sameSource
    yield {
      eligible: changed && !muted && !failed && !duplicate,
      available: send({ available: true, ...input }),
      empty: send({ available: false, ...input })
    }
  }
}

function compile(patch, name, fields, labels, invalid) {
  try {
    const decide = parse(patch?.[name], fields)
    return input => {
      const label = decide(input)
      if (labels.includes(label)) return label
      invalid.add(name)
    }
  } catch {
    invalid.add(name)
    return () => undefined
  }
}

export function gradeDigest(patch) {
  const invalid = new Set()
  const select = compile(patch, 'select',
    ['published', 'imported', 'cutoff', 'withdrawn', 'fallback', 'fallbackWithdrawn'],
    ['LATEST', 'PREVIOUS', 'EMPTY'], invalid)
  const send = compile(patch, 'send',
    ['available', 'changed', 'muted', 'failed', 'confirmed', 'sameDay', 'sameSource'],
    ['SEND', 'SKIP'], invalid)
  let passed = 0, total = 0, selection = 0, delivery = 0
  // Check all 128 send inputs even if the submitted selector never returns EMPTY.
  const scenarios = [...deliveries(send)]
  for (const { input, source } of forecasts()) {
    const actual = select(input)
    for (const scenario of scenarios) {
      total++
      if (actual === undefined) continue
      const action = actual === 'EMPTY' ? scenario.empty : scenario.available
      const emitted = action === 'SEND' ? actual : action
      const expected = source !== 'EMPTY' && scenario.eligible ? source : 'SKIP'
      if (actual === source) selection++
      if (emitted === expected) delivery++
      if (actual === source && emitted === expected) passed++
    }
  }
  return { passed, total, selection, delivery, invalid: [...invalid].sort() }
}
