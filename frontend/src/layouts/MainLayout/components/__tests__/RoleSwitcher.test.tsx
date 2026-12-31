import { screen, fireEvent, act, waitFor } from '@testing-library/react'
import { describe, expect, vi } from 'vite-plus/test'
import { RoleSwitcher } from '../RoleSwitcher'
import { useUpdateUser } from '@/hooks/useUser'
import { idirRoleOptions } from '@/views/Users/AddEditUser/_schema'
import { test } from '@/tests/utils/fixtures'
import { CONFIG } from '@/constants/config'
import type { CSSProperties, ReactNode, ElementType } from 'react'
import { AxiosError, type AxiosResponse } from 'axios'

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => key
  })
}))

vi.mock('@/components/BCBox', () => ({
  default: ({
    children,
    display,
    alignItems,
    justifyContent,
    px,
    py,
    style,
    ...props
  }: {
    children?: ReactNode
    display?: string
    alignItems?: string
    justifyContent?: string
    px?: number
    py?: number
    style?: CSSProperties
    [key: string]: unknown
  }) => (
    <div
      {...props}
      style={{
        display,
        alignItems,
        justifyContent,
        paddingLeft: px ? `${px}rem` : undefined,
        paddingRight: px ? `${px}rem` : undefined,
        paddingTop: py ? `${py}rem` : undefined,
        paddingBottom: py ? `${py}rem` : undefined,
        ...style
      }}
    >
      {children}
    </div>
  )
}))

vi.mock('@/components/BCTypography', () => ({
  default: ({
    children,
    component,
    ...props
  }: {
    children?: ReactNode
    component?: ElementType
    [key: string]: unknown
  }) => {
    const Component = component || 'span'
    return <Component {...props}>{children}</Component>
  }
}))

vi.mock('@/components/BCForm/CustomLabel', () => ({
  CustomLabel: ({ children }: { children?: ReactNode }) => (
    <label>{children}</label>
  )
}))

vi.mock('@/hooks/useUser')
vi.mock('@/views/Users/AddEditUser/_schema')

const mutateMock = vi.fn()
let hookOptions: {
  onSuccess?: (
    data: unknown,
    variables: { meta: { admin: boolean; role: string } }
  ) => void
  onError?: (error: Error) => void
} | null
const originalRoleSwitcherFlag = CONFIG.feature_flags.roleSwitcher

const defaultUser = {
  userProfileId: 'user123',
  firstName: 'John',
  lastName: 'Doe',
  isGovernmentUser: true,
  title: 'Manager',
  keycloakUsername: 'jdoe',
  keycloakEmail: 'john.doe@example.com',
  email: 'john.doe@example.com',
  phone: '1234567890',
  mobilePhone: '0987654321',
  isActive: true,
  organization: { organizationId: 'org123' },
  roles: [
    { name: 'Government' },
    { name: 'Administrator' },
    { name: 'Analyst' }
  ]
}

test.beforeEach(() => {
  vi.clearAllMocks()
  mutateMock.mockReset()
  hookOptions = null
  CONFIG.feature_flags.roleSwitcher = true

  vi.mocked(idirRoleOptions).mockReturnValue([
    { label: 'Analyst', header: '', text: 'Analyst', value: 'analyst' },
    { label: 'Director', header: '', text: 'Director', value: 'director' }
  ])

  vi.mocked(useUpdateUser).mockImplementation((options) => {
    hookOptions = options as unknown as typeof hookOptions
    return { mutate: mutateMock, isPending: false } as unknown as ReturnType<
      typeof useUpdateUser
    >
  })
})

test.afterEach(() => {
  CONFIG.feature_flags.roleSwitcher = originalRoleSwitcherFlag
})

const createAnchor = () => {
  const anchor = document.createElement('div')
  document.body.appendChild(anchor)
  return anchor
}

describe('RoleSwitcher', () => {
  test('returns null when anchor element is not provided', ({
    render,
    query,
    theme,
    router
  }) => {
    const { container } = render(
      <RoleSwitcher
        currentUser={defaultUser}
        hasRoles={() => true}
        open
        anchorEl={null}
        onClose={vi.fn()}
      />,
      [query, theme, router]
    )

    expect(container).toBeEmptyDOMElement()
  })

  test('does not render when role switcher feature flag is disabled', ({
    render,
    query,
    theme,
    router
  }) => {
    const anchor = createAnchor()
    const onClose = vi.fn()

    CONFIG.feature_flags.roleSwitcher = false

    const { container } = render(
      <RoleSwitcher
        currentUser={defaultUser}
        hasRoles={(role: string) => role === 'Administrator'}
        open
        anchorEl={anchor}
        onClose={onClose}
      />,
      [query, theme, router]
    )

    expect(container).toBeEmptyDOMElement()
    expect(onClose).not.toHaveBeenCalled()

    anchor.remove()
  })

  test('renders available roles for government administrators', ({
    render,
    query,
    theme,
    router
  }) => {
    const anchor = createAnchor()
    const onClose = vi.fn()

    render(
      <RoleSwitcher
        currentUser={defaultUser}
        hasRoles={(role: string) => role === 'Administrator'}
        open
        anchorEl={anchor}
        onClose={onClose}
      />,
      [query, theme, router]
    )

    const titleButton = screen.getByText('roleSwitcher.title')
    expect(titleButton).toBeInTheDocument()
    expect(
      screen.queryByRole('radio', { name: 'Analyst' })
    ).not.toBeInTheDocument()

    fireEvent.click(titleButton)

    expect(screen.getByRole('radio', { name: 'Analyst' })).toBeInTheDocument()
    expect(screen.getByRole('radio', { name: 'Director' })).toBeInTheDocument()

    anchor.remove()
  })

  test('updates user roles when a new role is selected', ({
    render,
    query,
    theme,
    router
  }) => {
    const anchor = createAnchor()
    const onClose = vi.fn()

    render(
      <RoleSwitcher
        currentUser={defaultUser}
        hasRoles={(role: string) => role === 'Administrator'}
        open
        anchorEl={anchor}
        onClose={onClose}
      />,
      [query, theme, router]
    )

    fireEvent.click(screen.getByText('roleSwitcher.title'))

    const directorRadio = screen.getByRole('radio', { name: 'Director' })
    fireEvent.click(directorRadio)

    expect(mutateMock).toHaveBeenCalledWith({
      userID: 'user123',
      payload: expect.objectContaining({
        userProfileId: 'user123',
        roles: ['administrator', 'director', 'government']
      }),
      meta: {
        admin: true,
        role: 'director'
      }
    })

    anchor.remove()
  })

  test('keeps roles the switcher does not manage', ({
    render,
    query,
    theme,
    router
  }) => {
    const anchor = createAnchor()

    render(
      <RoleSwitcher
        currentUser={{
          ...defaultUser,
          roles: [
            { name: 'Government' },
            { name: 'Administrator' },
            { name: 'System Admin' },
            { name: 'Director' }
          ]
        }}
        hasRoles={(role: string) => role === 'Administrator'}
        open
        anchorEl={anchor}
        onClose={vi.fn()}
      />,
      [query, theme, router]
    )

    fireEvent.click(screen.getByText('roleSwitcher.title'))
    fireEvent.click(screen.getByRole('radio', { name: 'Analyst' }))

    expect(mutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        payload: expect.objectContaining({
          roles: ['administrator', 'system admin', 'analyst', 'government']
        })
      })
    )

    anchor.remove()
  })

  test('drops an IA role when switching to Director', ({
    render,
    query,
    theme,
    router
  }) => {
    const anchor = createAnchor()

    render(
      <RoleSwitcher
        currentUser={{
          ...defaultUser,
          roles: [...defaultUser.roles, { name: 'IA Analyst' }]
        }}
        hasRoles={(role: string) => role === 'Administrator'}
        open
        anchorEl={anchor}
        onClose={vi.fn()}
      />,
      [query, theme, router]
    )

    fireEvent.click(screen.getByText('roleSwitcher.title'))
    fireEvent.click(screen.getByRole('radio', { name: 'Director' }))

    expect(mutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        payload: expect.objectContaining({
          roles: ['administrator', 'director', 'government']
        })
      })
    )

    anchor.remove()
  })

  for (const [statusCode, message] of [
    [403, 'admin:ownRoleChangeBlocked'],
    [500, 'common:submitError']
  ] as const) {
    test(`shows ${message} when the save fails with ${statusCode}`, async ({
      render,
      query,
      theme,
      router
    }) => {
      const anchor = createAnchor()

      render(
        <RoleSwitcher
          currentUser={defaultUser}
          hasRoles={(role: string) => role === 'Administrator'}
          open
          anchorEl={anchor}
          onClose={vi.fn()}
        />,
        [query, theme, router]
      )

      fireEvent.click(screen.getByText('roleSwitcher.title'))
      fireEvent.click(screen.getByRole('radio', { name: 'Director' }))

      const onError = hookOptions?.onError
      if (!onError) throw new Error('useUpdateUser onError option was missing')
      act(() => {
        onError(
          new AxiosError(
            'Request failed',
            String(statusCode),
            undefined,
            null,
            {
              status: statusCode
            } as AxiosResponse
          )
        )
      })

      expect(await screen.findByText(message)).toBeInTheDocument()

      anchor.remove()
    })
  }

  // UserProfileActions passes open={false} and a new onClose on every render.
  test('keeps the menu open with the saved role when the save is refused', async ({
    render,
    query,
    theme,
    router
  }) => {
    const anchor = createAnchor()
    const switcher = () => (
      <RoleSwitcher
        currentUser={defaultUser}
        hasRoles={(role: string) => role === 'Administrator'}
        open={false}
        anchorEl={anchor}
        onClose={() => {}}
      />
    )

    const { rerender } = render(switcher(), [query, theme, router])

    fireEvent.click(screen.getByText('roleSwitcher.title'))
    fireEvent.click(screen.getByRole('radio', { name: 'Director' }))
    expect(screen.getByRole('radio', { name: 'Director' })).toBeChecked()

    act(() => {
      hookOptions?.onError?.(
        new AxiosError('Request failed', '403', undefined, null, {
          status: 403
        } as AxiosResponse)
      )
    })
    rerender(switcher())

    expect(
      await screen.findByText('admin:ownRoleChangeBlocked')
    ).toBeInTheDocument()
    expect(screen.getByRole('radio', { name: 'Analyst' })).toBeChecked()

    // The refused role can be tried again.
    fireEvent.click(screen.getByRole('radio', { name: 'Director' }))
    expect(mutateMock).toHaveBeenCalledTimes(2)

    anchor.remove()
  })

  test('collapses the menu after a successful role update', ({
    render,
    query,
    theme,
    router
  }) => {
    const anchor = createAnchor()

    render(
      <RoleSwitcher
        currentUser={defaultUser}
        hasRoles={(role: string) => role === 'Administrator'}
        open={false}
        anchorEl={anchor}
        onClose={vi.fn()}
      />,
      [query, theme, router]
    )

    fireEvent.click(screen.getByText('roleSwitcher.title'))
    fireEvent.click(screen.getByRole('radio', { name: 'Director' }))
    act(() => {
      hookOptions?.onSuccess?.({}, { meta: { admin: true, role: 'director' } })
    })

    expect(screen.queryByRole('radio')).not.toBeInTheDocument()

    anchor.remove()
  })

  test('invokes onClose after a successful role update', ({
    render,
    query,
    theme,
    router
  }) => {
    const anchor = createAnchor()
    const onClose = vi.fn()

    render(
      <RoleSwitcher
        currentUser={defaultUser}
        hasRoles={(role: string) => role === 'Administrator'}
        open
        anchorEl={anchor}
        onClose={onClose}
      />,
      [query, theme, router]
    )

    fireEvent.click(screen.getByText('roleSwitcher.title'))
    const directorRadio = screen.getByRole('radio', { name: 'Director' })
    fireEvent.click(directorRadio)

    const onSuccess = hookOptions?.onSuccess
    expect(onSuccess).toBeDefined()
    if (!onSuccess)
      throw new Error('useUpdateUser onSuccess option was missing')
    act(() => {
      onSuccess(
        {},
        {
          meta: {
            admin: true,
            role: 'director'
          }
        }
      )
    })

    expect(onClose).toHaveBeenCalled()

    anchor.remove()
  })

  test('displays an error when the user profile id is missing', async ({
    render,
    query,
    theme,
    router
  }) => {
    const anchor = createAnchor()
    const onClose = vi.fn()
    const userWithoutId = {
      ...defaultUser,
      userProfileId: null
    }

    render(
      <RoleSwitcher
        currentUser={userWithoutId}
        hasRoles={(role: string) => role === 'Administrator'}
        open
        anchorEl={anchor}
        onClose={onClose}
      />,
      [query, theme, router]
    )

    fireEvent.click(screen.getByText('roleSwitcher.title'))
    const directorRadio = screen.getByRole('radio', { name: 'Director' })

    act(() => {
      fireEvent.click(directorRadio)
    })

    expect(mutateMock).not.toHaveBeenCalled()

    await waitFor(
      () => {
        expect(screen.getByText('common:submitError')).toBeInTheDocument()
      },
      { timeout: 3000 }
    )

    anchor.remove()
  })

  test('calls onClose when the user is not a government administrator', ({
    render,
    query,
    theme,
    router
  }) => {
    const anchor = createAnchor()
    const onClose = vi.fn()

    render(
      <RoleSwitcher
        currentUser={defaultUser}
        hasRoles={() => false}
        open
        anchorEl={anchor}
        onClose={onClose}
      />,
      [query, theme, router]
    )

    expect(onClose).toHaveBeenCalled()
    expect(screen.queryByText('roleSwitcher.title')).not.toBeInTheDocument()

    anchor.remove()
  })
})
