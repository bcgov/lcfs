import {
  fireEvent,
  render,
  screen,
  waitFor,
  within
} from '@testing-library/react'
import { describe, expect, vi, beforeEach } from 'vite-plus/test'
import userEvent from '@testing-library/user-event'
import { SnackbarProvider } from 'notistack'
import { makeProvider, providerWrapper, test } from '@/tests/utils/fixtures'
import GovernmentNotificationsCard from '../GovernmentNotificationsCard'
import type { ProviderValue } from '@/tests/utils/fixtures'
import type { ReactNode } from 'react'

// Mock dependencies
const mockEnqueueSnackbar = vi.fn()
vi.mock('notistack', async () => {
  const actual = await vi.importActual('notistack')
  return {
    ...actual,
    useSnackbar: () => ({
      enqueueSnackbar: mockEnqueueSnackbar
    })
  }
})

const mockHasRoles = vi.fn()
const mockHasAnyRole = vi.fn()
vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: () => ({
    hasRoles: mockHasRoles,
    hasAnyRole: mockHasAnyRole
  })
}))

const mockUseCurrentGovernmentNotification = vi.fn()
const mockMutate = vi.fn()
const mockDeleteMutate = vi.fn()
const mockUseUpdateGovernmentNotification = vi.fn()
const mockUseDeleteGovernmentNotification = vi.fn()

vi.mock('@/hooks/useGovernmentNotification', () => ({
  useCurrentGovernmentNotification: () =>
    mockUseCurrentGovernmentNotification(),
  useUpdateGovernmentNotification: (callbacks: NotificationMutationCallbacks) =>
    mockUseUpdateGovernmentNotification(callbacks),
  useDeleteGovernmentNotification: (callbacks: NotificationMutationCallbacks) =>
    mockUseDeleteGovernmentNotification(callbacks)
}))

type NotificationMutationCallbacks = {
  onSuccess?: (data?: unknown) => void
  onError?: (error: unknown) => void
}

// Mock ReactQuill
vi.mock('react-quill-new', () => ({
  default: ({
    value,
    onChange,
    placeholder
  }: {
    value: string
    onChange: (value: string) => void
    placeholder?: string
  }) => (
    <textarea
      data-test="react-quill-new"
      value={value}
      onChange={(e) => onChange(e.target.value)}
      placeholder={placeholder}
    />
  )
}))

const snackbar = makeProvider('custom', (children: ReactNode) => (
  <SnackbarProvider>{children}</SnackbarProvider>
))
let providers: ProviderValue[] = []
const createWrapper = () => providerWrapper(providers)

describe('GovernmentNotificationsCard', () => {
  test.beforeEach(({ query, theme, router, i18n }) => {
    providers = [query, theme, router, i18n, snackbar]
  })

  beforeEach(() => {
    vi.clearAllMocks()
    mockHasRoles.mockReturnValue(false)
    mockUseCurrentGovernmentNotification.mockReturnValue({
      data: null,
      isLoading: false
    })
    mockUseUpdateGovernmentNotification.mockReturnValue({
      mutate: mockMutate,
      isPending: false
    })
    mockUseDeleteGovernmentNotification.mockReturnValue({
      mutate: mockDeleteMutate,
      isPending: false
    })
  })

  describe('Loading State', () => {
    test('should display loading state when fetching notification', () => {
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: null,
        isLoading: true
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      expect(screen.getByText('Loading notification...')).toBeInTheDocument()
    })
  })

  describe('Access Control', () => {
    test('should not render card when no notification exists and user cannot edit', () => {
      mockHasRoles.mockReturnValue(false)
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: null,
        isLoading: false
      })

      const { container } = render(<GovernmentNotificationsCard />, {
        wrapper: createWrapper()
      })

      expect(container.firstChild).toBeNull()
    })

    test('should render empty state when no notification exists but user can edit', () => {
      mockHasRoles.mockReturnValue(true)
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: null,
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      expect(
        screen.getByText('No government notification has been created yet.')
      ).toBeInTheDocument()
    })

    test('should show edit button for system admins', () => {
      mockHasRoles.mockReturnValue(true)
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: {
          notificationTitle: 'Test Notification',
          notificationText: '<p>Test content</p>',
          notificationType: 'General'
        },
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      expect(screen.getByRole('button', { name: /edit/i })).toBeInTheDocument()
    })

    test('should not show edit button for regular users', () => {
      mockHasRoles.mockReturnValue(false)
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: {
          notificationTitle: 'Test Notification',
          notificationText: '<p>Test content</p>',
          notificationType: 'General'
        },
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      expect(
        screen.queryByRole('button', { name: /edit/i })
      ).not.toBeInTheDocument()
    })
  })

  describe('Notification Display', () => {
    test('should display notification with title and text', () => {
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: {
          notificationTitle: 'Important Update',
          notificationText: '<p>Please review the new guidelines.</p>',
          notificationType: 'General'
        },
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      expect(screen.getByText('Important Update')).toBeInTheDocument()
      expect(
        screen.getByText('Please review the new guidelines.')
      ).toBeInTheDocument()
    })

    test('should display notification with link when linkUrl is provided', () => {
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: {
          notificationTitle: 'Read More',
          notificationText: '<p>Click the title to learn more.</p>',
          linkUrl: 'https://example.com',
          notificationType: 'Alert'
        },
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const link = screen.getByRole('link', { name: 'Read More' })
      expect(link).toBeInTheDocument()
      expect(link).toHaveAttribute('href', 'https://example.com')
      expect(link).toHaveAttribute('target', '_blank')
      expect(link).toHaveAttribute('rel', 'noopener noreferrer')
    })

    test('should display notification without link when linkUrl is not provided', () => {
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: {
          notificationTitle: 'System Maintenance',
          notificationText: '<p>Scheduled maintenance tonight.</p>',
          notificationType: 'Outage'
        },
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      expect(screen.getByText('System Maintenance')).toBeInTheDocument()
      expect(screen.queryByRole('link')).not.toBeInTheDocument()
    })

    test('should display correct card title based on notification type', () => {
      const types = [
        { type: 'Alert', title: 'Alert notification' },
        { type: 'Outage', title: 'Outage notification' },
        { type: 'Deadline', title: 'Deadline notification' },
        { type: 'General', title: 'General notification' }
      ]

      types.forEach(({ type, title }) => {
        mockUseCurrentGovernmentNotification.mockReturnValue({
          data: {
            notificationTitle: 'Test',
            notificationText: '<p>Test</p>',
            notificationType: type
          },
          isLoading: false
        })

        const { unmount } = render(<GovernmentNotificationsCard />, {
          wrapper: createWrapper()
        })
        expect(screen.getByText(title)).toBeInTheDocument()
        unmount()
      })
    })
  })

  describe('Text Truncation', () => {
    test('should show More button when text exceeds 1000 characters', () => {
      const longText = '<p>' + 'a'.repeat(1100) + '</p>'

      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: {
          notificationTitle: 'Long Notification',
          notificationText: longText,
          notificationType: 'General'
        },
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      expect(screen.getByRole('button', { name: 'More' })).toBeInTheDocument()
    })

    test('should not show More button when text is under 1000 characters', () => {
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: {
          notificationTitle: 'Short Notification',
          notificationText: '<p>Short text</p>',
          notificationType: 'General'
        },
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      expect(
        screen.queryByRole('button', { name: 'More' })
      ).not.toBeInTheDocument()
    })

    test('should expand and collapse text when More/Less button is clicked', async () => {
      const user = userEvent.setup()
      const longText = '<p>' + 'a'.repeat(1100) + '</p>'

      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: {
          notificationTitle: 'Long Notification',
          notificationText: longText,
          notificationType: 'General'
        },
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const moreButton = screen.getByRole('button', { name: 'More' })
      await user.click(moreButton)

      expect(screen.getByRole('button', { name: 'Less' })).toBeInTheDocument()

      const lessButton = screen.getByRole('button', { name: 'Less' })
      await user.click(lessButton)

      expect(screen.getByRole('button', { name: 'More' })).toBeInTheDocument()
    })
  })

  describe('Edit Mode', () => {
    beforeEach(() => {
      mockHasRoles.mockReturnValue(true)
    })

    test('should enter edit mode when edit button is clicked', async () => {
      const user = userEvent.setup()
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: {
          notificationTitle: 'Existing Notification',
          notificationText: '<p>Existing content</p>',
          linkUrl: 'https://example.com',
          notificationType: 'Alert'
        },
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const editButton = screen.getByRole('button', { name: /edit/i })
      await user.click(editButton)

      // Should show form fields
      expect(
        screen.getByPlaceholderText('Enter notification title')
      ).toBeInTheDocument()
      expect(
        screen.getByPlaceholderText('Enter notification message')
      ).toBeInTheDocument()

      // Should populate with existing data
      expect(
        screen.getByDisplayValue('Existing Notification')
      ).toBeInTheDocument()
    })

    test('should show all notification type pills in edit mode', async () => {
      const user = userEvent.setup()
      mockHasRoles.mockReturnValue(true)
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: null,
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const editButton = screen.getByRole('button', { name: /edit/i })
      await user.click(editButton)

      expect(screen.getByRole('button', { name: 'Alert' })).toBeInTheDocument()
      expect(screen.getByRole('button', { name: 'Outage' })).toBeInTheDocument()
      expect(
        screen.getByRole('button', { name: 'Deadline' })
      ).toBeInTheDocument()
      expect(
        screen.getByRole('button', { name: 'General' })
      ).toBeInTheDocument()
    })

    test('should select notification type when pill is clicked', async () => {
      const user = userEvent.setup()
      mockHasRoles.mockReturnValue(true)
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: {
          notificationTitle: 'Test',
          notificationText: '<p>Test</p>',
          notificationType: 'General'
        },
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const editButton = screen.getByRole('button', { name: /edit/i })
      await user.click(editButton)

      const alertPill = screen.getByRole('button', { name: 'Alert' })
      await user.click(alertPill)

      // Card title should update to reflect selected type
      expect(screen.getByText('Alert notification')).toBeInTheDocument()
    })

    test('should update form fields when user types', async () => {
      const user = userEvent.setup()
      mockHasRoles.mockReturnValue(true)
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: null,
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const editButton = screen.getByRole('button', { name: /edit/i })
      await user.click(editButton)

      const titleInput = screen.getByPlaceholderText('Enter notification title')
      const messageInput = screen.getByPlaceholderText(
        'Enter notification message'
      )

      await user.type(titleInput, 'New Title')
      await user.type(messageInput, 'New message content')

      expect(titleInput).toHaveValue('New Title')
      expect(messageInput).toHaveValue('New message content')
    })

    test('should disable save button when title is empty', async () => {
      const user = userEvent.setup()
      mockHasRoles.mockReturnValue(true)
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: null,
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const editButton = screen.getByRole('button', { name: /edit/i })
      await user.click(editButton)

      const saveButton = screen.getByRole('button', { name: 'Post' })
      expect(saveButton).toBeDisabled()
    })

    test('should disable save button when message is empty', async () => {
      const user = userEvent.setup()
      mockHasRoles.mockReturnValue(true)
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: null,
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const editButton = screen.getByRole('button', { name: /edit/i })
      await user.click(editButton)

      const titleInput = screen.getByPlaceholderText('Enter notification title')
      await user.type(titleInput, 'Test Title')

      const saveButton = screen.getByRole('button', { name: 'Post' })
      expect(saveButton).toBeDisabled()
    })

    test('should enable save button when both title and message are filled', async () => {
      const user = userEvent.setup()
      mockHasRoles.mockReturnValue(true)
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: null,
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const editButton = screen.getByRole('button', { name: /edit/i })
      await user.click(editButton)

      const titleInput = screen.getByPlaceholderText('Enter notification title')
      const messageInput = screen.getByPlaceholderText(
        'Enter notification message'
      )

      await user.type(titleInput, 'Test Title')
      await user.type(messageInput, 'Test message')

      const saveButton = screen.getByRole('button', { name: 'Post' })
      expect(saveButton).not.toBeDisabled()
    })

    test('should exit edit mode when cancel button is clicked', async () => {
      const user = userEvent.setup()
      mockHasRoles.mockReturnValue(true)
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: {
          notificationTitle: 'Test',
          notificationText: '<p>Test</p>',
          notificationType: 'General'
        },
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const editButton = screen.getByRole('button', { name: /edit/i })
      await user.click(editButton)

      expect(
        screen.getByPlaceholderText('Enter notification title')
      ).toBeInTheDocument()

      const cancelButton = screen.getByRole('button', { name: 'Cancel' })
      await user.click(cancelButton)

      // Should be back in view mode
      expect(
        screen.queryByPlaceholderText('Enter notification title')
      ).not.toBeInTheDocument()
      expect(
        screen.getByRole('heading', { level: 6, name: 'Test' })
      ).toBeInTheDocument()
    })
  })

  describe('Post Confirmation Dialog', () => {
    beforeEach(() => {
      mockHasRoles.mockReturnValue(true)
    })

    test('should show confirmation dialog when save button is clicked', async () => {
      const user = userEvent.setup()
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: null,
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const editButton = screen.getByRole('button', { name: /edit/i })
      await user.click(editButton)

      const titleInput = screen.getByPlaceholderText('Enter notification title')
      const messageInput = screen.getByPlaceholderText(
        'Enter notification message'
      )

      await user.type(titleInput, 'Test Title')
      await user.type(messageInput, 'Test message')

      const saveButton = screen.getByRole('button', { name: 'Post' })
      await user.click(saveButton)

      // Confirmation dialog should be visible
      expect(screen.getByRole('dialog')).toBeInTheDocument()
      expect(screen.getByText('Government notification')).toBeInTheDocument()
      expect(
        screen.getByText(
          /Notification emails go out to all BCeID and IDIR users!/
        )
      ).toBeInTheDocument()
      expect(
        screen.getByRole('button', { name: 'Post and send email' })
      ).toBeInTheDocument()
      expect(
        screen.getByRole('button', { name: 'Post without email sent' })
      ).toBeInTheDocument()
    })

    test('should save normalized editor HTML when "Post and send email" is clicked', async () => {
      const user = userEvent.setup()
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: null,
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const editButton = screen.getByRole('button', { name: /edit/i })
      await user.click(editButton)

      await user.type(
        screen.getByPlaceholderText('Enter notification title'),
        'Test Title'
      )
      fireEvent.change(
        screen.getByPlaceholderText('Enter notification message'),
        { target: { value: '<p>Test&nbsp;<strong>message</strong></p>' } }
      )

      const saveButton = screen.getByRole('button', { name: 'Post' })
      await user.click(saveButton)

      const saveWithEmailButton = screen.getByRole('button', {
        name: 'Post and send email'
      })
      await user.click(saveWithEmailButton)

      expect(mockMutate).toHaveBeenCalledWith({
        notification_title: 'Test Title',
        notification_text: '<p>Test <strong>message</strong></p>',
        link_url: '',
        notification_type: 'General',
        send_email: true
      })
    })

    test('should call mutate with form data when "Post without email sent" is clicked', async () => {
      const user = userEvent.setup()
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: null,
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const editButton = screen.getByRole('button', { name: /edit/i })
      await user.click(editButton)

      await user.type(
        screen.getByPlaceholderText('Enter notification title'),
        'Test Title'
      )
      await user.type(
        screen.getByPlaceholderText('Enter notification message'),
        'Test message'
      )

      const saveButton = screen.getByRole('button', { name: 'Post' })
      await user.click(saveButton)

      const saveWithoutEmailButton = screen.getByRole('button', {
        name: 'Post without email sent'
      })
      await user.click(saveWithoutEmailButton)

      expect(mockMutate).toHaveBeenCalledWith({
        notification_title: 'Test Title',
        notification_text: 'Test message',
        link_url: '',
        notification_type: 'General',
        send_email: false
      })
    })

    test('should close confirmation dialog when cancel button is clicked', async () => {
      const user = userEvent.setup()
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: null,
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const editButton = screen.getByRole('button', { name: /edit/i })
      await user.click(editButton)

      await user.type(
        screen.getByPlaceholderText('Enter notification title'),
        'Test Title'
      )
      await user.type(
        screen.getByPlaceholderText('Enter notification message'),
        'Test message'
      )

      const saveButton = screen.getByRole('button', { name: 'Post' })
      await user.click(saveButton)

      expect(screen.getByRole('dialog')).toBeInTheDocument()

      // There are multiple Cancel buttons - one in the dialog
      const dialogCancelButtons = screen.getAllByRole('button', {
        name: 'Cancel'
      })
      const dialogCancelButton = dialogCancelButtons.find((btn) => {
        const dialog = btn.closest('[role="dialog"]')
        return dialog !== null
      })

      expect(dialogCancelButton).toBeDefined()
      if (dialogCancelButton) await user.click(dialogCancelButton)

      await waitFor(() => {
        expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
      })
    })
  })

  describe('Success and Error Handling', () => {
    beforeEach(() => {
      mockHasRoles.mockReturnValue(true)
    })

    test('should show success snackbar on successful save', async () => {
      const user = userEvent.setup()
      let onSuccessCallback: ((data?: unknown) => void) | undefined

      mockUseUpdateGovernmentNotification.mockImplementation((callbacks) => {
        onSuccessCallback = callbacks?.onSuccess
        return {
          mutate: mockMutate,
          isPending: false
        }
      })

      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: null,
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const editButton = screen.getByRole('button', { name: /edit/i })
      await user.click(editButton)

      await user.type(
        screen.getByPlaceholderText('Enter notification title'),
        'Test'
      )
      await user.type(
        screen.getByPlaceholderText('Enter notification message'),
        'Test'
      )

      const saveButton = screen.getByRole('button', { name: 'Post' })
      await user.click(saveButton)

      const saveWithoutEmailButton = screen.getByRole('button', {
        name: 'Post without email sent'
      })
      await user.click(saveWithoutEmailButton)

      // Simulate successful save
      if (onSuccessCallback) {
        onSuccessCallback({ notificationTitle: 'Test' })
      }

      await waitFor(() => {
        expect(mockEnqueueSnackbar).toHaveBeenCalledWith(
          'Government notification updated successfully',
          { variant: 'success' }
        )
      })
    })

    test('should show error snackbar on failed save', async () => {
      const user = userEvent.setup()
      let onErrorCallback: ((error: unknown) => void) | undefined

      mockUseUpdateGovernmentNotification.mockImplementation((callbacks) => {
        onErrorCallback = callbacks?.onError
        return {
          mutate: mockMutate,
          isPending: false
        }
      })

      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: null,
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const editButton = screen.getByRole('button', { name: /edit/i })
      await user.click(editButton)

      await user.type(
        screen.getByPlaceholderText('Enter notification title'),
        'Test'
      )
      await user.type(
        screen.getByPlaceholderText('Enter notification message'),
        'Test'
      )

      const saveButton = screen.getByRole('button', { name: 'Post' })
      await user.click(saveButton)

      const saveWithoutEmailButton = screen.getByRole('button', {
        name: 'Post without email sent'
      })
      await user.click(saveWithoutEmailButton)

      // Simulate failed save
      if (onErrorCallback) {
        onErrorCallback({
          response: {
            data: {
              message: 'Database error'
            }
          }
        })
      }

      await waitFor(() => {
        expect(mockEnqueueSnackbar).toHaveBeenCalledWith('Database error', {
          variant: 'error'
        })
      })
    })

    test('should show default error message when error has no message', async () => {
      const user = userEvent.setup()
      let onErrorCallback: ((error: unknown) => void) | undefined

      mockUseUpdateGovernmentNotification.mockImplementation((callbacks) => {
        onErrorCallback = callbacks?.onError
        return {
          mutate: mockMutate,
          isPending: false
        }
      })

      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: null,
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const editButton = screen.getByRole('button', { name: /edit/i })
      await user.click(editButton)

      await user.type(
        screen.getByPlaceholderText('Enter notification title'),
        'Test'
      )
      await user.type(
        screen.getByPlaceholderText('Enter notification message'),
        'Test'
      )

      const saveButton = screen.getByRole('button', { name: 'Post' })
      await user.click(saveButton)

      const saveWithoutEmailButton = screen.getByRole('button', {
        name: 'Post without email sent'
      })
      await user.click(saveWithoutEmailButton)

      // Simulate failed save with no error message
      if (onErrorCallback) {
        onErrorCallback({})
      }

      await waitFor(() => {
        expect(mockEnqueueSnackbar).toHaveBeenCalledWith(
          'Failed to update government notification',
          { variant: 'error' }
        )
      })
    })

    test('should exit edit mode after successful save', async () => {
      const user = userEvent.setup()
      let onSuccessCallback: ((data?: unknown) => void) | undefined

      mockUseUpdateGovernmentNotification.mockImplementation((callbacks) => {
        onSuccessCallback = callbacks?.onSuccess
        return {
          mutate: mockMutate,
          isPending: false
        }
      })

      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: null,
        isLoading: false
      })

      const { rerender } = render(<GovernmentNotificationsCard />, {
        wrapper: createWrapper()
      })

      const editButton = screen.getByRole('button', { name: /edit/i })
      await user.click(editButton)

      await user.type(
        screen.getByPlaceholderText('Enter notification title'),
        'Test'
      )
      await user.type(
        screen.getByPlaceholderText('Enter notification message'),
        'Test'
      )

      const saveButton = screen.getByRole('button', { name: 'Post' })
      await user.click(saveButton)

      const saveWithoutEmailButton = screen.getByRole('button', {
        name: 'Post without email sent'
      })
      await user.click(saveWithoutEmailButton)

      // Simulate successful save
      if (onSuccessCallback) {
        onSuccessCallback({
          notificationTitle: 'Test',
          notificationText: '<p>Test</p>',
          notificationType: 'General'
        })
      }

      // Update mock to return the saved notification
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: {
          notificationTitle: 'Test',
          notificationText: '<p>Test</p>',
          notificationType: 'General'
        },
        isLoading: false
      })

      rerender(<GovernmentNotificationsCard />)

      await waitFor(() => {
        expect(
          screen.queryByPlaceholderText('Enter notification title')
        ).not.toBeInTheDocument()
      })
    })
  })

  describe('Delete Functionality', () => {
    beforeEach(() => {
      mockHasRoles.mockReturnValue(true)
    })

    test('should show delete button when user can edit and notification exists', () => {
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: {
          notificationTitle: 'Test Notification',
          notificationText: '<p>Test content</p>',
          notificationType: 'General'
        },
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      expect(
        screen.getByRole('button', { name: /delete notification/i })
      ).toBeInTheDocument()
    })

    test('should not show delete button when user cannot edit', () => {
      mockHasRoles.mockReturnValue(false)
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: {
          notificationTitle: 'Test Notification',
          notificationText: '<p>Test content</p>',
          notificationType: 'General'
        },
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      expect(
        screen.queryByRole('button', { name: /delete notification/i })
      ).not.toBeInTheDocument()
    })

    test('should not show delete button when no notification exists', () => {
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: null,
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      expect(
        screen.queryByRole('button', { name: /delete notification/i })
      ).not.toBeInTheDocument()
    })

    test('should show delete confirmation dialog when delete button is clicked', async () => {
      const user = userEvent.setup()
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: {
          notificationTitle: 'Test Notification',
          notificationText: '<p>Test content</p>',
          notificationType: 'General'
        },
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const deleteButton = screen.getByRole('button', {
        name: /delete notification/i
      })
      await user.click(deleteButton)

      expect(screen.getByRole('dialog')).toBeInTheDocument()
      expect(screen.getByText('Delete notification')).toBeInTheDocument()
      expect(
        screen.getByText(
          /Are you sure you want to delete this government notification/i
        )
      ).toBeInTheDocument()
      expect(screen.getByRole('button', { name: 'Delete' })).toBeInTheDocument()
    })

    test('should call delete mutation when delete is confirmed', async () => {
      const user = userEvent.setup()
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: {
          notificationTitle: 'Test Notification',
          notificationText: '<p>Test content</p>',
          notificationType: 'General'
        },
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const deleteButton = screen.getByRole('button', {
        name: /delete notification/i
      })
      await user.click(deleteButton)

      const confirmDeleteButton = screen.getByRole('button', { name: 'Delete' })
      await user.click(confirmDeleteButton)

      expect(mockDeleteMutate).toHaveBeenCalled()
    })

    test('should close delete dialog when cancel is clicked', async () => {
      const user = userEvent.setup()
      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: {
          notificationTitle: 'Test Notification',
          notificationText: '<p>Test content</p>',
          notificationType: 'General'
        },
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const deleteButton = screen.getByRole('button', {
        name: /delete notification/i
      })
      await user.click(deleteButton)

      expect(screen.getByRole('dialog')).toBeInTheDocument()

      // Find the Cancel button inside the dialog
      const dialog = screen.getByRole('dialog')
      const cancelButton = within(dialog).getByRole('button', {
        name: 'Cancel'
      })
      await user.click(cancelButton)

      await waitFor(() => {
        expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
      })
    })

    test('should show success snackbar on successful delete', async () => {
      const user = userEvent.setup()
      let onSuccessCallback: ((data?: unknown) => void) | undefined

      mockUseDeleteGovernmentNotification.mockImplementation((callbacks) => {
        onSuccessCallback = callbacks?.onSuccess
        return {
          mutate: mockDeleteMutate,
          isPending: false
        }
      })

      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: {
          notificationTitle: 'Test Notification',
          notificationText: '<p>Test content</p>',
          notificationType: 'General'
        },
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const deleteButton = screen.getByRole('button', {
        name: /delete notification/i
      })
      await user.click(deleteButton)

      const confirmDeleteButton = screen.getByRole('button', { name: 'Delete' })
      await user.click(confirmDeleteButton)

      // Simulate successful delete
      if (onSuccessCallback) {
        onSuccessCallback()
      }

      await waitFor(() => {
        expect(mockEnqueueSnackbar).toHaveBeenCalledWith(
          'Government notification deleted successfully',
          { variant: 'success' }
        )
      })
    })

    test('should show error snackbar on failed delete', async () => {
      const user = userEvent.setup()
      let onErrorCallback: ((error: unknown) => void) | undefined

      mockUseDeleteGovernmentNotification.mockImplementation((callbacks) => {
        onErrorCallback = callbacks?.onError
        return {
          mutate: mockDeleteMutate,
          isPending: false
        }
      })

      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: {
          notificationTitle: 'Test Notification',
          notificationText: '<p>Test content</p>',
          notificationType: 'General'
        },
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const deleteButton = screen.getByRole('button', {
        name: /delete notification/i
      })
      await user.click(deleteButton)

      const confirmDeleteButton = screen.getByRole('button', { name: 'Delete' })
      await user.click(confirmDeleteButton)

      // Simulate failed delete
      if (onErrorCallback) {
        onErrorCallback({
          response: {
            data: {
              message: 'Delete failed'
            }
          }
        })
      }

      await waitFor(() => {
        expect(mockEnqueueSnackbar).toHaveBeenCalledWith('Delete failed', {
          variant: 'error'
        })
      })
    })

    test('should show default error message when delete error has no message', async () => {
      const user = userEvent.setup()
      let onErrorCallback: ((error: unknown) => void) | undefined

      mockUseDeleteGovernmentNotification.mockImplementation((callbacks) => {
        onErrorCallback = callbacks?.onError
        return {
          mutate: mockDeleteMutate,
          isPending: false
        }
      })

      mockUseCurrentGovernmentNotification.mockReturnValue({
        data: {
          notificationTitle: 'Test Notification',
          notificationText: '<p>Test content</p>',
          notificationType: 'General'
        },
        isLoading: false
      })

      render(<GovernmentNotificationsCard />, { wrapper: createWrapper() })

      const deleteButton = screen.getByRole('button', {
        name: /delete notification/i
      })
      await user.click(deleteButton)

      const confirmDeleteButton = screen.getByRole('button', { name: 'Delete' })
      await user.click(confirmDeleteButton)

      // Simulate failed delete with no error message
      if (onErrorCallback) {
        onErrorCallback({})
      }

      await waitFor(() => {
        expect(mockEnqueueSnackbar).toHaveBeenCalledWith(
          'Failed to delete government notification',
          { variant: 'error' }
        )
      })
    })
  })
})
