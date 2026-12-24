import { isDeepStrictEqual } from 'node:util'

const flags = [false, true]

function* notes() {
  for (const exists of flags) for (const valid of flags)
  for (const seen of flags) for (const snapshot of flags) {
    const input = { exists, valid, seen, snapshot }
    const name = [exists ? 'present' : 'absent', valid ? 'valid' : 'invalid',
      seen ? 'seen' : 'unseen', snapshot ? 'backup' : 'no-backup'].join('/')
    const before = {
      file: exists ? (valid ? ['A', 'B'] : 'damaged') : null,
      backup: snapshot ? ['A'] : null
    }
    let action = 'HOLD'
    let state = before
    if (exists && valid) {
      action = 'MERGE'
      state = { file: ['A', 'B', 'C'], backup: ['A', 'B', 'C'] }
    } else if (!exists && !seen && !snapshot) {
      action = 'CREATE'
      state = { file: ['C'], backup: ['C'] }
    }
    function apply(choice) {
      if (choice === 'HOLD') return before
      if (choice === 'MERGE' && !Array.isArray(before.file)) return undefined
      const file = choice === 'MERGE' ? [...before.file, 'C'] : ['C']
      return { file, backup: [...file] }
    }
    yield { name, input, action, state, apply }
  }
}

function* tracker() {
  for (const cutoff of [2, 10]) {
    // Include both orderings of the two dates on either side of the cutoff.
    const days = [cutoff - 2, cutoff - 1, cutoff, cutoff + 1, cutoff + 2]
    for (const published of days) for (const imported of days)
    for (const withdrawn of flags) for (const previous of flags) {
      const input = { published, imported, cutoff, withdrawn, previous }
      const name = `p${published}/i${imported}/c${cutoff}/${withdrawn ? 'withdrawn' : 'live'}/${previous ? 'prior' : 'alone'}`
      const available = !withdrawn && Math.max(published, imported) <= cutoff
      const action = available ? 'LATEST' : previous ? 'PREVIOUS' : 'EMPTY'
      const state = available ? [42] : previous ? [17] : []
      function apply(choice) {
        const rows = previous ? [17, 42] : [42]
        if (choice === 'LATEST') return rows.slice(-1)
        if (choice === 'PREVIOUS') return rows.slice(-2, -1)
        return []
      }
      yield { name, input, action, state, apply }
    }
  }
}

function* delivery() {
  for (const target of [1, 10]) for (const day of [target - 1, target, target + 1])
  for (const build of flags) for (const ran of flags)
  for (const receipt of flags) for (const matched of flags) {
    const input = { build, ran, receipt, matched, day, target }
    const bits = [build, ran, receipt, matched].map(Number).join('')
    const name = `build-run-receipt-match=${bits}/day${day}/target${target}`
    const complete = bits === '1111' && day === target
    const action = complete ? 'VERIFIED' : build ? 'UNVERIFIED' : 'FAILED'
    const state = { credited: complete ? [target] : [], alert: !build }
    function apply(choice) {
      const ledger = { credited: [], alert: false }
      if (choice === 'FAILED') ledger.alert = true
      if (choice === 'VERIFIED') ledger.credited.push(day)
      return ledger
    }
    yield { name, input, action, state, apply }
  }
}

// Only the caller's restricted loader supplies executable decisions.
export function grade(job, decide) {
  const suites = { notes, tracker, delivery }
  if (!Object.hasOwn(suites, job)) throw new RangeError('Unknown job')
  if (typeof decide !== 'function') throw new TypeError('Expected a decision function')
  const failures = []
  let total = 0
  for (const { name, input, action, state, apply } of suites[job]()) {
    total++
    let choice
    try {
      choice = decide(Object.freeze(input))
    } catch {
      failures.push(name)
      continue
    }
    if (!isDeepStrictEqual(apply(choice), state) || choice !== action) failures.push(name)
  }
  return { passed: total - failures.length, total, failures }
}
