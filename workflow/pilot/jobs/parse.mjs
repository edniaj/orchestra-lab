// Compile only the pilot's expression grammar. Candidate text never runs as code.
const binary = new Map([
  ["||", [1, (a, b) => row => a(row) || b(row)]],
  ["&&", [2, (a, b) => row => a(row) && b(row)]],
  ["===", [3, (a, b) => row => a(row) === b(row)]],
  ["!==", [3, (a, b) => row => a(row) !== b(row)]],
  ["<", [4, (a, b) => row => a(row) < b(row)]],
  [">", [4, (a, b) => row => a(row) > b(row)]],
  ["<=", [4, (a, b) => row => a(row) <= b(row)]],
  [">=", [4, (a, b) => row => a(row) >= b(row)]],
])

export function parse(expression, fields) {
  if (typeof expression !== "string" || expression.length > 1500) {
    throw new SyntaxError("Expected an expression of at most 1500 characters")
  }
  const allowed = new Set(fields)
  // The final alternative keeps every unsupported character visible to the parser.
  const tokens = expression.match(/[a-zA-Z_$][\w$]*|"[A-Z][A-Z0-9_]*"|'[A-Z][A-Z0-9_]*'|===|!==|<=|>=|&&|\|\||\S/g) ?? []
  let i = 0
  function take(token) {
    if (tokens[i] !== token) return false
    i++
    return true
  }
  function expect(token) {
    if (!take(token)) throw new SyntaxError(`Expected ${token} at token ${i + 1}`)
  }
  function unary() {
    if (take("!")) {
      const operand = unary()
      return row => !operand(row)
    }
    if (take("(")) {
      const inner = conditional()
      expect(")")
      return inner
    }
    const name = tokens[i++]
    if (name === "true" || name === "false") return () => name === "true"
    if (name?.length > 1 && /["']/.test(name)) return () => name.slice(1, -1)
    if (!name || !/^[a-zA-Z_$][\w$]*$/.test(name) || !allowed.has(name)) {
      throw new SyntaxError(`Expected a field or literal at token ${i}`)
    }
    return row => {
      const value = Object.getOwnPropertyDescriptor(row, name)?.value
      if (typeof value !== "boolean" && !Number.isFinite(value)) {
        throw new TypeError(`Expected a boolean or number for ${name}`)
      }
      return value
    }
  }
  function infix(min) {
    let left = unary()
    while (binary.has(tokens[i])) {
      const [priority, combine] = binary.get(tokens[i])
      if (priority < min) break
      i++
      left = combine(left, infix(priority + 1))
    }
    return left
  }
  function conditional() {
    const test = infix(1)
    if (!take("?")) return test
    const yes = conditional()
    expect(":")
    const no = conditional()
    return row => test(row) ? yes(row) : no(row)
  }

  take("return")
  const decide = conditional()
  take(";")
  if (i !== tokens.length) throw new SyntaxError(`Unexpected token ${i + 1}`)
  return decide
}
