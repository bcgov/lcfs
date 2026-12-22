// Keeps one comment per pull request on each ticket it belongs to, holding
// the link testers need: the PR's preview site while it is open, and what
// happened to it once it closes. Run by pr-open.yml and pr-close.yml through
// actions/github-script.
//
// A PR's tickets are the issues it closes, including those linked in the
// Development panel, and issues named on a "Refs #123" or "Part of #123" line.
// Issues it only mentions are left alone.

const PREVIEW_DOMAIN = 'apps.silver.devops.gov.bc.ca'
const TEST_SITE = `https://lcfs-test.${PREVIEW_DOMAIN}`
const MAX_TICKETS = 10

const marker = (pr) => `<!-- pr-preview:${pr} -->`

// Ticket numbers from the PR description. It is free text, so only digits
// ever leave this function. HTML comments and code blocks are matched first,
// which consumes them, so a line inside one is never read as a reference.
const ticketsInBody = (body) => {
  const comment = /<!--[\s\S]*?(?:-->|$(?![\s\S]))/
  const codeBlock = /^ {0,3}(```|~~~)[\s\S]*?^ {0,3}\1/
  const reference =
    /^[ \t]*(?:[-*][ \t]+)?(?:refs?|part of):?[ \t]+(#\d+(?:(?:[ \t]*,[ \t]*(?:and[ \t]+)?|[ \t]+and[ \t]+)#\d+)*)/
  const tokens = new RegExp(
    [comment, codeBlock, reference].map((token) => token.source).join('|'),
    'gim'
  )
  return [...(body || '').matchAll(tokens)].flatMap((match) =>
    [...(match[2] || '').matchAll(/#(\d+)/g)].map((number) => Number(number[1]))
  )
}

const commentBody = (pr, state) => {
  const text = {
    live: `**Test this change (PR #${pr}):** https://lcfs-pr-${pr}.${PREVIEW_DOMAIN}\n\nThis site updates when the PR does and is removed when the PR closes.`,
    merged: `**PR #${pr} is merged,** so its preview site has been removed. Merged changes are deployed to the Test site: ${TEST_SITE}`,
    closed: `**PR #${pr} was closed without merging,** so its preview site has been removed.`
  }[state]
  if (!text) throw new Error(`Unknown state: ${state}`)
  return `${marker(pr)}\n${text}`
}

// Anyone can comment on a public issue, so a marker counts only in a comment
// written by this workflow or by the team.
const isOurs = (comment, pr) =>
  (comment.body || '').startsWith(marker(pr)) &&
  (comment.user?.login === 'github-actions[bot]' ||
    ['OWNER', 'MEMBER', 'COLLABORATOR'].includes(comment.author_association))

const findTickets = async ({ github, owner, repo, pr }) => {
  const { repository } = await github.graphql(
    `query($owner: String!, $repo: String!, $pr: Int!) {
      repository(owner: $owner, name: $repo) {
        pullRequest(number: $pr) {
          body
          closingIssuesReferences(first: 50) {
            nodes { number repository { nameWithOwner } }
          }
        }
      }
    }`,
    { owner, repo, pr }
  )
  const { body, closingIssuesReferences } = repository.pullRequest
  const here = `${owner}/${repo}`.toLowerCase()
  const closing = closingIssuesReferences.nodes
    .filter((issue) => issue.repository.nameWithOwner.toLowerCase() === here)
    .map((issue) => issue.number)
  return [...new Set([...closing, ...ticketsInBody(body)])]
}

const updateTicket = async ({ github, core, owner, repo, pr, state, ticket }) => {
  const { data: issue } = await github.rest.issues.get({
    owner,
    repo,
    issue_number: ticket
  })
  if (issue.pull_request) {
    core.info(`#${ticket} is a pull request, not a ticket.`)
    return
  }
  const comments = await github.paginate(github.rest.issues.listComments, {
    owner,
    repo,
    issue_number: ticket,
    per_page: 100
  })
  const existing = comments.find((comment) => isOurs(comment, pr))
  const body = commentBody(pr, state)

  if (existing) {
    if (existing.body.trim() === body) {
      core.info(`#${ticket} is up to date.`)
      return
    }
    await github.rest.issues.updateComment({
      owner,
      repo,
      comment_id: existing.id,
      body
    })
    core.info(`Updated the comment on #${ticket}.`)
  } else if (state === 'live' && issue.state === 'open') {
    await github.rest.issues.createComment({
      owner,
      repo,
      issue_number: ticket,
      body
    })
    core.info(`Commented on #${ticket}.`)
  } else {
    core.info(`Nothing to update on #${ticket}.`)
  }
}

const run = async ({ github, context, core, state }) => {
  const { owner, repo } = context.repo
  const pr = context.payload.pull_request.number
  const tickets = await findTickets({ github, owner, repo, pr })
  if (!tickets.length) core.info(`PR #${pr} has no linked ticket.`)
  if (tickets.length > MAX_TICKETS) {
    core.warning(`PR #${pr} links ${tickets.length} tickets; using the first ${MAX_TICKETS}.`)
  }
  for (const ticket of tickets.slice(0, MAX_TICKETS)) {
    try {
      await updateTicket({ github, core, owner, repo, pr, state, ticket })
    } catch (error) {
      // One bad reference must not stop the others.
      core.warning(`Could not update #${ticket}: ${error.message}`)
    }
  }
}

module.exports = { run, ticketsInBody, commentBody }
