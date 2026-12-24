import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, vi } from 'vite-plus/test'

import { test } from '@/tests/utils/fixtures'
import { roles } from '@/constants/roles'
import {
  NOTIF_TYPE_CONFIG,
  ROLE_NOTIF_TYPES
} from '@/constants/notificationCategories'
import { notificationTypes } from '@/constants/notificationTypes'
import IDIRDirectorNotificationSettings from '../IDIRDirectorNotificationSettings'
import IDIRIAAnalystNotificationSettings from '../IDIRIAAnalystNotificationSettings'
import IDIRIAManagerNotificationSettings from '../IDIRIAManagerNotificationSettings'

/** The DA/EOC submission notices, on the real settings form (#5782). */

const mockSubscribe = vi.fn()
const mockUnsubscribe = vi.fn()
let subscriptions: Array<Record<string, unknown>> = []
vi.mock('@/hooks/useNotifications', () => ({
  useNotificationSubscriptions: () => ({
    data: subscriptions,
    isLoading: false,
    isError: false
  }),
  useCreateSubscription: () => ({ mutateAsync: mockSubscribe }),
  useDeleteSubscription: () => ({ mutateAsync: mockUnsubscribe }),
  useUpdateNotificationsEmail: () => ({ mutateAsync: vi.fn() })
}))
vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: () => ({ data: { roles: [], email: 'person@example.com' } })
}))

const PAGES = [
  [
    roles.ia_analyst,
    IDIRIAAnalystNotificationSettings,
    [
      'Evidence of completion submitted or resubmitted',
      'Additional information submitted by the organization',
      'Submission returned by the manager or director'
    ]
  ],
  [
    roles.ia_manager,
    IDIRIAManagerNotificationSettings,
    [
      'Submission recommended or not recommended by the analyst',
      'Submission returned by the director',
      'Additional information submitted in answer to your request'
    ]
  ],
  [
    roles.director,
    IDIRDirectorNotificationSettings,
    ['Designated action submission recommended by the IA manager']
  ]
] as const

describe('DA/EOC submission notification settings', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    subscriptions = []
  })

  test.for(PAGES)(
    'the %s page offers each notice by name',
    async ([, Page, labels], { render, app }) => {
      render(<Page />, app)
      for (const label of labels) {
        expect(await screen.findByText(label)).toBeInTheDocument()
      }
    }
  )

  test('an IA manager turns a notice off and another on', async ({
    render,
    app
  }) => {
    const user = userEvent.setup()
    const type = 'IDIR_IA_MANAGER__INITIATIVE_AGREEMENT__ANALYST_RECOMMENDATION'
    subscriptions = [
      {
        notificationChannelSubscriptionId: 41,
        notificationTypeName: type,
        notificationChannelName: 'IN_APP',
        isEnabled: true
      }
    ]
    render(<IDIRIAManagerNotificationSettings />, app)
    const row = (await screen.findByText(PAGES[1][2][0])).closest('tr')!
    const [on, off] = [
      ...row.querySelectorAll<HTMLInputElement>('input[type="checkbox"]')
    ].sort((a, b) => Number(b.checked) - Number(a.checked))
    expect([on.checked, off.checked]).toEqual([true, false])

    await user.click(on)
    expect(mockUnsubscribe).toHaveBeenCalledWith(41)
    await user.click(off)
    expect(mockSubscribe).toHaveBeenCalledWith(
      expect.objectContaining({ notificationTypeName: type })
    )
  })

  test('the notice lists for each role are complete and described', () => {
    for (const role of [roles.ia_analyst, roles.ia_manager, roles.director]) {
      const types = [...ROLE_NOTIF_TYPES[role.toLowerCase()]]
      expect(types.length).toBeGreaterThan(0)
      for (const type of types) {
        expect(notificationTypes).toHaveProperty(type)
        expect(NOTIF_TYPE_CONFIG).toHaveProperty(type)
      }
    }
  })
})
