// Lint rule: a translation with interpolation values must not be rendered
// through dangerouslySetInnerHTML with a plain `t()` / `i18n.t()` call.
//
// Escaping is off globally in src/i18n.ts because React escapes text nodes.
// HTML sinks skip React's escaping, so their values have to be escaped by
// createHtmlTranslator from src/utils/translateHtml.ts instead.
//
// Reported:
//   <div dangerouslySetInnerHTML={{ __html: t('key', { name }) }} />
//   const text = t('key', { name })
//   <div dangerouslySetInnerHTML={{ __html: text }} />
// Allowed:
//   <div dangerouslySetInnerHTML={{ __html: t('staticKey') }} />
//   <div dangerouslySetInnerHTML={{ __html: tHtml('key', { name }) }} />
import { definePlugin, defineRule } from 'vite-plus/lint/plugins'

// i18next options that are not interpolated into the translation.
// Any other key (including `replace`, `count` and `defaultValue`) is treated
// as a value.
const OPTION_KEYS = new Set([
  'context',
  'fallbackLng',
  'interpolation',
  'joinArrays',
  'keySeparator',
  'lng',
  'lngs',
  'ns',
  'nsSeparator',
  'ordinal',
  'postProcess',
  'returnDetails',
  'returnObjects',
  'skipInterpolation'
])

const WRAPPER_TYPES = new Set([
  'ChainExpression',
  'ParenthesizedExpression',
  'TSAsExpression',
  'TSNonNullExpression',
  'TSSatisfiesExpression',
  'TSTypeAssertion'
])

const unwrap = (node) => {
  let current = node
  while (current && WRAPPER_TYPES.has(current.type)) {
    current = current.expression
  }
  return current
}

const propertyName = (property) => {
  if (property.type !== 'Property' || property.computed) return null
  if (property.key.type === 'Identifier') return property.key.name
  if (property.key.type === 'Literal') return String(property.key.value)
  return null
}

// `t(...)`, `i18n.t(...)`, `props.t(...)`, `i18n?.t(...)`
const isTranslateCall = (node) => {
  if (node.type !== 'CallExpression') return false
  const callee = unwrap(node.callee)
  if (callee.type === 'Identifier') return callee.name === 't'
  return (
    callee.type === 'MemberExpression' &&
    !callee.computed &&
    callee.property.type === 'Identifier' &&
    callee.property.name === 't'
  )
}

const isStaticString = (node) =>
  (node.type === 'Literal' && typeof node.value === 'string') ||
  (node.type === 'TemplateLiteral' && node.expressions.length === 0)

// t(key, options) or t(key, defaultValue, options). An options argument that
// is not an object literal cannot be inspected, so it counts as values.
const hasInterpolationValues = (call) =>
  call.arguments.slice(1).some((argument) => {
    const arg = unwrap(argument)
    if (isStaticString(arg)) return false
    if (arg.type !== 'ObjectExpression') return true
    return arg.properties.some((property) => {
      const name = propertyName(property)
      return name === null || !OPTION_KEYS.has(name)
    })
  })

const findVariable = (scope, name) => {
  for (let current = scope; current; current = current.upper) {
    const variable = current.set.get(name)
    if (variable) return variable
  }
  return null
}

// True when `node` evaluates to a translation with values, following
// conditionals, concatenation, template literals and local variables.
const containsUnescapedTranslation = (node, context, seen) => {
  const expression = unwrap(node)
  if (!expression) return false
  const check = (child) => containsUnescapedTranslation(child, context, seen)

  switch (expression.type) {
    case 'CallExpression':
      return isTranslateCall(expression) && hasInterpolationValues(expression)
    case 'ConditionalExpression':
      return check(expression.consequent) || check(expression.alternate)
    case 'LogicalExpression':
      return check(expression.left) || check(expression.right)
    case 'BinaryExpression':
      return (
        expression.operator === '+' &&
        (check(expression.left) || check(expression.right))
      )
    case 'TemplateLiteral':
      return expression.expressions.some(check)
    case 'SequenceExpression':
      return check(expression.expressions[expression.expressions.length - 1])
    case 'Identifier': {
      const scope = context.sourceCode.getScope(expression)
      const variable = findVariable(scope, expression.name)
      if (!variable || seen.has(variable)) return false
      seen.add(variable)
      return variable.references.some(
        (reference) =>
          reference.isWrite() &&
          reference.writeExpr != null &&
          check(reference.writeExpr)
      )
    }
    default:
      return false
  }
}

const findHtmlValue = (objectNode) => {
  const object = unwrap(objectNode)
  if (!object || object.type !== 'ObjectExpression') return null
  const property = object.properties.find(
    (candidate) => propertyName(candidate) === '__html'
  )
  return property ? property.value : null
}

const noUnescapedHtmlTranslation = defineRule({
  meta: {
    type: 'problem',
    docs: {
      description:
        'Escape interpolated values in translations rendered as HTML (dangerouslySetInnerHTML)'
    },
    messages: {
      useHtmlTranslator:
        'This translation has interpolation values and is rendered as HTML, so the values are not escaped. ' +
        "Build it with createHtmlTranslator(t) from '@/utils/translateHtml' instead of t()."
    },
    schema: []
  },
  create(context) {
    const checkSink = (objectNode) => {
      const htmlValue = findHtmlValue(objectNode)
      if (
        htmlValue &&
        containsUnescapedTranslation(htmlValue, context, new Set())
      ) {
        context.report({ node: htmlValue, messageId: 'useHtmlTranslator' })
      }
    }

    return {
      JSXAttribute(node) {
        if (
          node.name.type === 'JSXIdentifier' &&
          node.name.name === 'dangerouslySetInnerHTML' &&
          node.value?.type === 'JSXExpressionContainer'
        ) {
          checkSink(node.value.expression)
        }
      },
      // createElement('div', { dangerouslySetInnerHTML: { __html: ... } })
      Property(node) {
        if (propertyName(node) === 'dangerouslySetInnerHTML') {
          checkSink(node.value)
        }
      }
    }
  }
})

export default definePlugin({
  meta: { name: 'lcfs' },
  rules: { 'no-unescaped-html-translation': noUnescapedHtmlTranslation }
})
