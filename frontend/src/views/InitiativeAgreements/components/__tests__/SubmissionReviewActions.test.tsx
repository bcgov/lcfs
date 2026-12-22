import { fireEvent, screen, waitFor } from '@testing-library/react'
import { beforeEach, expect, vi } from 'vite-plus/test'
import { test } from '@/tests/utils/fixtures'
import { SubmissionReviewActions } from '../SubmissionReviewActions'

const mutate = vi.fn()
vi.mock('@/hooks/useInitiativeAgreements', () => ({
  useSubmissionReview: () => ({ mutate, isPending: false })
}))

beforeEach(() => vi.clearAllMocks())

test('shows only the steps the API offers', async ({ render, app }) => {
  render(
    <SubmissionReviewActions
      designatedActionId={3}
      submissionActions={['approve', 'reject', 'return_to_manager']}
    />,
    app
  )
  expect(screen.getByTestId('submission-review-approve')).toBeInTheDocument()
  expect(screen.getByTestId('submission-review-reject')).toBeInTheDocument()
  expect(
    screen.getByTestId('submission-review-return_to_manager')
  ).toBeInTheDocument()
  expect(screen.queryByTestId('submission-review-recommend')).toBeNull()
})

test('renders nothing when there is no step to take', async ({
  render,
  app
}) => {
  render(
    <SubmissionReviewActions designatedActionId={3} submissionActions={[]} />,
    app
  )
  expect(screen.queryByTestId('submission-review-actions')).toBeNull()
})

test('recommend waits for satisfactory evidence, credits and answers', async ({
  render,
  app
}) => {
  const { rerender } = render(
    <SubmissionReviewActions
      designatedActionId={3}
      submissionActions={['recommend', 'not_recommend']}
      recommendedCredits={400}
    />,
    app
  )
  expect(screen.getByTestId('submission-review-recommend')).toBeDisabled()
  rerender(
    <SubmissionReviewActions
      designatedActionId={3}
      submissionActions={['recommend', 'not_recommend']}
      recommendedCredits={400}
      allEvidenceSatisfactory
      hasOpenInformationRequest
    />
  )
  expect(screen.getByTestId('submission-review-recommend')).toBeDisabled()
  expect(screen.getByTestId('submission-review-not_recommend')).toBeDisabled()
  rerender(
    <SubmissionReviewActions
      designatedActionId={3}
      submissionActions={['recommend', 'not_recommend']}
      recommendedCredits={400}
      allEvidenceSatisfactory
    />
  )
  fireEvent.click(screen.getByTestId('submission-review-recommend'))
  expect(mutate).toHaveBeenCalledWith(
    { action: 'recommend', recommendedCredits: 400 },
    expect.any(Object)
  )
})

test('a return requires a reason, then sends it', async ({ render, app }) => {
  render(
    <SubmissionReviewActions
      designatedActionId={3}
      submissionActions={['return_to_analyst']}
    />,
    app
  )
  fireEvent.click(screen.getByTestId('submission-review-return_to_analyst'))
  await screen.findByRole('dialog')
  fireEvent.click(screen.getByTestId('submission-review-confirm'))
  expect(mutate).not.toHaveBeenCalled()
  expect(await screen.findByRole('alert')).toHaveTextContent(
    'Enter a reason before you continue.'
  )
  expect(screen.getByTestId('submission-review-comment')).toHaveFocus()

  fireEvent.change(screen.getByTestId('submission-review-comment'), {
    target: { value: '  Check EOC 2  ' }
  })
  fireEvent.click(screen.getByTestId('submission-review-confirm'))
  expect(mutate).toHaveBeenCalledWith(
    { action: 'return_to_analyst', comment: 'Check EOC 2' },
    expect.any(Object)
  )
})

test('shows the API refusal in the dialog', async ({ render, app }) => {
  mutate.mockImplementation((_payload, { onError }) =>
    onError({ response: { data: { detail: 'Refused by the server' } } })
  )
  render(
    <SubmissionReviewActions
      designatedActionId={3}
      submissionActions={['reject']}
    />,
    app
  )
  fireEvent.click(screen.getByTestId('submission-review-reject'))
  fireEvent.change(await screen.findByTestId('submission-review-comment'), {
    target: { value: 'No' }
  })
  fireEvent.click(screen.getByTestId('submission-review-confirm'))
  await waitFor(() =>
    expect(
      screen.getByTestId('submission-review-dialog-error')
    ).toHaveTextContent('Refused by the server')
  )
})

test('approval is confirmed with the amount and who receives it', async ({
  render,
  app
}) => {
  render(
    <SubmissionReviewActions
      designatedActionId={3}
      submissionActions={['approve', 'reject', 'return_to_manager']}
      recommendedCredits={1400}
      recommended
      organizationName="Example company"
    />,
    app
  )
  fireEvent.click(screen.getByTestId('submission-review-approve'))
  const dialog = await screen.findByRole('dialog')
  expect(mutate).not.toHaveBeenCalled()
  expect(dialog).toHaveAccessibleName('Approve and issue credits')
  expect(dialog).toHaveAccessibleDescription(
    /issues 1,400 compliance units to Example company/
  )
  expect(screen.queryByTestId('submission-review-comment')).toBeNull()

  fireEvent.click(screen.getByTestId('submission-review-cancel'))
  await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  expect(mutate).not.toHaveBeenCalled()

  fireEvent.click(screen.getByTestId('submission-review-approve'))
  await screen.findByRole('dialog')
  fireEvent.click(screen.getByTestId('submission-review-confirm'))
  expect(mutate).toHaveBeenCalledExactlyOnceWith(
    { action: 'approve' },
    expect.any(Object)
  )
})

test('a submission that was not recommended cannot be approved', async ({
  render,
  app
}) => {
  render(
    <SubmissionReviewActions
      designatedActionId={3}
      submissionActions={['approve', 'reject', 'return_to_manager']}
      recommendedCredits={400}
      recommended={false}
    />,
    app
  )
  expect(screen.getByTestId('submission-review-approve')).toBeDisabled()
  expect(screen.getByTestId('submission-review-reject')).toBeEnabled()
  expect(
    screen.getByTestId('submission-review-return_to_manager')
  ).toBeEnabled()
})
