// Run with: node --test .github/scripts/ticket-preview-links.test.js
const assert = require('node:assert/strict')
const { test } = require('node:test')
const { run, ticketsInBody, commentBody } = require('./ticket-preview-links.js')

const LIVE = commentBody(7, 'live')
const bot = { user: { login: 'github-actions[bot]' }, author_association: 'NONE' }

// A stand-in for GitHub: issues maps a number to { state, comments, ... }.
const execute = async ({ state = 'live', body = '', closing = [], issues = {} }) => {
  const calls = []
  const log = []
  const listComments = () => {}
  const github = {
    graphql: async () => ({
      repository: {
        pullRequest: {
          body,
          closingIssuesReferences: {
            nodes: closing.map((issue) =>
              typeof issue === 'number'
                ? { number: issue, repository: { nameWithOwner: 'bcgov/lcfs' } }
                : issue
            )
          }
        }
      }
    }),
    paginate: async (_method, { issue_number }) => issues[issue_number].comments ?? [],
    rest: {
      issues: {
        listComments,
        get: async ({ issue_number }) => {
          if (!issues[issue_number]) throw new Error('Not Found')
          return { data: { state: 'open', ...issues[issue_number] } }
        },
        createComment: async (args) => calls.push(['create', args.issue_number, args.body]),
        updateComment: async (args) => calls.push(['update', args.comment_id, args.body])
      }
    }
  }
  await run({
    github,
    state,
    context: {
      repo: { owner: 'bcgov', repo: 'lcfs' },
      payload: { pull_request: { number: 7 } }
    },
    core: { info: (m) => log.push(m), warning: (m) => log.push(`warning: ${m}`) }
  })
  return { calls, log }
}

test('reads Refs and Part of lines, and nothing else', () => {
  const cases = [
    ['Refs #5435', [5435]],
    ['Part of #4810. **Draft until approved.**', [4810]],
    ['- refs: #1, #2 and #3', [1, 2, 3]],
    ['Refs #1, and #2', [1, 2]],
    ['Intro\r\n\r\nRefs #12\r\n', [12]],
    ['Builds on #5618, and see refs #9.', []],
    ['#5643 and #5670 add settings', []],
    ['<!-- Refs #1 -->', []],
    ['<!--\nRefs #1\n-->\nRefs #2', [2]],
    ['Refs #2\n<!-- never closed\nRefs #1', [2]],
    ['```\nRefs #1\n```\nRefs #2', [2]],
    ['Refs bcgov/other#5', []],
    ['Refs #1; rm -rf / ${{ secrets.X }}', [1]],
    ['', []],
    [null, []]
  ]
  for (const [text, expected] of cases) {
    assert.deepEqual(ticketsInBody(text), expected, String(text))
  }
})

test('comments once on each ticket, and skips other repositories', async () => {
  const { calls } = await execute({
    closing: [1, 2, { number: 3, repository: { nameWithOwner: 'bcgov/other' } }],
    body: 'Refs #2',
    issues: { 1: {}, 2: {}, 3: {} }
  })
  assert.deepEqual(calls, [
    ['create', 1, LIVE],
    ['create', 2, LIVE]
  ])
  assert.match(LIVE, /https:\/\/lcfs-pr-7\.apps\.silver\.devops\.gov\.bc\.ca\n/)
})

test('a later push leaves the comment alone, whoever on the team posted it', async () => {
  for (const author of [bot, { user: { login: 'dev' }, author_association: 'MEMBER' }]) {
    const { calls } = await execute({
      closing: [1],
      issues: { 1: { comments: [{ id: 50, body: `${LIVE}\n`, ...author }] } }
    })
    assert.deepEqual(calls, [])
  }
})

test('closing updates the comment, and reopening restores the link', async () => {
  for (const [state, before] of [
    ['merged', LIVE],
    ['closed', LIVE],
    ['live', commentBody(7, 'closed')]
  ]) {
    const { calls } = await execute({
      state,
      closing: [1],
      issues: { 1: { state: 'closed', comments: [{ id: 50, body: before, ...bot }] } }
    })
    assert.deepEqual(calls, [['update', 50, commentBody(7, state)]])
  }
  assert.doesNotMatch(commentBody(7, 'merged'), /lcfs-pr-7/)
  assert.doesNotMatch(commentBody(7, 'closed'), /lcfs-pr-7/)
})

test('closing never adds a comment, nor does a live PR on a closed ticket', async () => {
  assert.deepEqual(
    (await execute({ state: 'merged', closing: [1], issues: { 1: {} } })).calls,
    []
  )
  assert.deepEqual(
    (await execute({ closing: [1], issues: { 1: { state: 'closed' } } })).calls,
    []
  )
})

test("ignores another PR's comment and a marker planted by an outsider", async () => {
  const { calls } = await execute({
    closing: [1],
    issues: {
      1: {
        comments: [
          { id: 50, body: commentBody(77, 'live'), ...bot },
          { id: 51, body: LIVE, user: { login: 'x' }, author_association: 'NONE' }
        ]
      }
    }
  })
  assert.deepEqual(calls, [['create', 1, LIVE]])
})

test('skips pull requests and carries on past a bad reference', async () => {
  const { calls, log } = await execute({
    body: 'Refs #1, #2, #3',
    issues: { 1: { pull_request: {} }, 3: {} }
  })
  assert.deepEqual(calls, [['create', 3, LIVE]])
  assert.ok(log.some((line) => line.startsWith('warning: Could not update #2')))
})

test('a long list of tickets is capped', async () => {
  const numbers = Array.from({ length: 12 }, (_, i) => i + 1)
  const { calls } = await execute({
    closing: numbers,
    issues: Object.fromEntries(numbers.map((n) => [n, {}]))
  })
  assert.equal(calls.length, 10)
})
