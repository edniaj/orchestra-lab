import assert from 'node:assert/strict'
import test from 'node:test'
import { gradeDigest } from './digest-grade.mjs'

const select = 'published <= cutoff && imported <= cutoff && !withdrawn ? "LATEST" : fallback && !fallbackWithdrawn ? "PREVIOUS" : "EMPTY"'
const send = '!available || !changed || muted || failed || (confirmed && sameDay && sameSource) ? "SKIP" : "SEND"'

// Of 400 forecasts, 72 use latest, 82 use previous and 246 have no source.
// Seven of the 64 delivery cases per available source should emit a digest.
const total = 400 * 64
const perfect = { passed: total, total, selection: total, delivery: total, invalid: [] }

test('both decisions must pass on the same integrated cases', () => {
  assert.deepEqual(gradeDigest({ select, send }), perfect)
  const skip = gradeDigest({ select, send: '"SKIP"' })
  assert.deepEqual(skip, { ...perfect, passed: total - 154 * 7, delivery: total - 154 * 7 })
})

test('cutoff is inclusive for both dates and a withdrawn fallback is unusable', () => {
  for (const date of ['published', 'imported']) {
    const strict = select.replace(date + ' <=', date + ' <')
    assert.equal(gradeDigest({ select: strict, send }).passed, total - 24 * 64)
  }
  const stale = select.replace(' && !fallbackWithdrawn', '')
  assert.equal(gradeDigest({ select: stale, send }).passed, total - 82 * 64)
})

test('sending the wrong nonempty source fails delivery even when SEND was correct', () => {
  const wrong = select.replace('"PREVIOUS"', '"LATEST"')
  assert.deepEqual(gradeDigest({ select: wrong, send }), {
    ...perfect, selection: total - 82 * 64, delivery: total - 82 * 7, passed: total - 82 * 64
  })
})

test('availability comes from the submitted selector even when the expected source is empty', () => {
  const invented = select.replace('"EMPTY"', '"PREVIOUS"')
  assert.deepEqual(gradeDigest({ select: invented, send }), {
    ...perfect, selection: 154 * 64, delivery: total - 246 * 7, passed: 154 * 64
  })
})

test('attempting to send an empty source is never a skip', () => {
  const unconditional = send.replace('!available || ', '')
  assert.deepEqual(gradeDigest({ select, send: unconditional }), {
    ...perfect, delivery: total - 246 * 7, passed: total - 246 * 7
  })
})

test('only a confirmed delivery for the same day and source prevents a repeat', () => {
  for (const field of ['confirmed', 'sameDay', 'sameSource']) {
    const broad = send.replace(field, 'true')
    assert.equal(gradeDigest({ select, send: broad }).passed, total - 154)
  }
  for (const field of ['!changed', 'muted', 'failed']) {
    const broad = send.replace(field, 'false')
    assert.equal(gradeDigest({ select, send: broad }).passed, total - 154 * 7)
  }
})

test('missing functions, malformed expressions and fields from the other stage fail safely', () => {
  const failed = { passed: 0, total, selection: 0, delivery: 0, invalid: ['select', 'send'] }
  for (const patch of [undefined, null, {}, [], 'text', { select: 5, send: false },
    { select: 'available ? "LATEST" : "EMPTY"', send: 'withdrawn ? "SKIP" : "SEND"' },
    { select: 'this.value', send: 'process.exit()' }, { select: '!'.repeat(1501), send: '' }]) {
    assert.deepEqual(gradeDigest(patch), failed)
  }
  assert.deepEqual(gradeDigest({ send }), { ...failed, invalid: ['select'] })
  assert.deepEqual(gradeDigest({ select }), { ...failed, selection: total, invalid: ['send'] })
})

test('an invalid decision cannot earn credit by looking like a skip', () => {
  const wrong = select.replace('"EMPTY"', '"SKIP"')
  assert.deepEqual(gradeDigest({ select: wrong, send }), {
    passed: 154 * 64, total, selection: 154 * 64, delivery: 154 * 64, invalid: ['select']
  })
  assert.deepEqual(gradeDigest({ select, send: 'available ? "SEND" : false' }), {
    passed: 154 * 7, total, selection: total, delivery: 154 * 7, invalid: ['send']
  })
  assert.deepEqual(gradeDigest({ select: 'false', send: '"WAIT"' }), {
    passed: 0, total, selection: 0, delivery: 0, invalid: ['select', 'send']
  })
})
