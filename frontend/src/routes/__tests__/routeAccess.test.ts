import { describe, expect, test } from 'vite-plus/test'
import { roles } from '@/constants/roles'
import { ROUTES } from '@/routes/routes'
import {
  canAccessApplicationRoute,
  type RouteAccessFeatureFlags,
  type RouteAccessUser
} from '../routeAccess'

const user = (...names: string[]): RouteAccessUser => ({
  roles: names.map((name) => ({ name }))
})
const registered = (...names: string[]): RouteAccessUser => ({
  ...user(...names),
  organization: { orgStatus: { status: 'Registered' } }
})

const users = {
  supplier: user(roles.supplier),
  proponentSigner: user(roles.supplier, roles.ia_proponent, roles.ia_signer),
  proponent: user(roles.supplier, roles.ia_proponent),
  transfer: user(roles.supplier, roles.transfers),
  applicant: user(roles.supplier, roles.ci_applicant),
  signer: user(roles.supplier, roles.signing_authority),
  reporter: user(roles.supplier, roles.compliance_reporting),
  manager: user(roles.supplier, roles.manage_users),
  combined: user(
    roles.supplier,
    roles.ia_proponent,
    roles.lcjfip_applicant,
    roles.lcjfip_administrator
  ),
  government: user(roles.government),
  iaAnalyst: user(roles.government, roles.ia_analyst),
  iaManager: user(roles.government, roles.ia_manager),
  director: user(roles.government, roles.director),
  analyst: user(roles.government, roles.analyst),
  analystSelf: {
    ...user(roles.government, roles.analyst),
    userProfileId: 42
  },
  governmentSelf: { ...user(roles.government), userProfileId: 42 },
  analystWithoutBase: user(roles.analyst),
  admin: user(roles.administrator),
  systemAdmin: user(roles.system_admin),
  governmentAdmin: user(roles.government, roles.administrator),
  governmentSystemAdmin: user(roles.government, roles.system_admin),
  registeredSigner: registered(roles.supplier, roles.signing_authority),
  registeredSupplier: registered(roles.supplier),
  registeredTransfer: registered(roles.supplier, roles.transfers),
  unregisteredTransfer: {
    ...user(roles.supplier, roles.transfers),
    organization: { orgStatus: { status: 'Unregistered' } }
  }
}

type AccessCase = [
  actor: keyof typeof users,
  allowed: string[],
  denied: string[],
  flags?: RouteAccessFeatureFlags
]

const cases: AccessCase[] = [
  [
    'supplier',
    [
      ROUTES.DASHBOARD,
      ROUTES.ORGANIZATION.ORG,
      '/forms/fuel-supplier-declaration',
      ROUTES.ORGANIZATION.USERS,
      '/organization/users/42'
    ],
    [
      ROUTES.TRANSACTIONS.LIST,
      ROUTES.FUEL_CODES.BULLETINS,
      ROUTES.ORGANIZATION.ADD_USER,
      '/organization/add-user/',
      '/charging-sites/12/equipment-processing',
      '/organization/users/42/edit',
      '/organizations/42'
    ]
  ],
  [
    'proponentSigner',
    [
      ROUTES.TRANSACTIONS.LIST,
      ROUTES.FUEL_CODES.BULLETINS,
      ROUTES.INITIATIVE_AGREEMENTS.LIST,
      '/transfers/42'
    ],
    [
      ROUTES.FUEL_CODES.LIST,
      ROUTES.REPORTS.LIST,
      ROUTES.TRANSACTIONS.ADD,
      ROUTES.INITIATIVE_AGREEMENTS.NEW,
      ROUTES.TRANSFERS.ADD
    ]
  ],
  [
    'proponent',
    [
      '/initiative-agreements/123',
      '/initiative-agreements/123/designated-actions/456'
    ],
    [
      ROUTES.INITIATIVE_AGREEMENTS.ACTIONS_LIST,
      ROUTES.INITIATIVE_AGREEMENTS.NEW
    ]
  ],
  [
    'transfer',
    [
      ROUTES.TRANSFERS.ADD,
      '/org-admin-adjustment/123',
      '/org-initiative-agreement/123'
    ],
    [ROUTES.FUEL_CODES.BULLETINS, '/admin-adjustment/edit/123']
  ],
  [
    'applicant',
    [
      ROUTES.CI_APPLICATIONS.LIST,
      ROUTES.CI_APPLICATIONS.ADD,
      ROUTES.FUEL_CODES.BULLETINS,
      '/fuel-codes/12/view'
    ],
    ['/fuel-codes/12', ROUTES.FUEL_CODES.ADD, ROUTES.FUEL_CODES.LIST]
  ],
  [
    'signer',
    [
      ROUTES.TRANSFERS.LIST,
      ROUTES.TRANSACTIONS.LIST,
      '/transfers/42',
      ROUTES.REPORTS.LIST,
      '/compliance-reporting/2024/123',
      '/compliance-reporting/2024/123/supply-of-fuel',
      '/ci-applications/123'
    ],
    [
      ROUTES.CI_APPLICATIONS.LIST,
      ROUTES.CI_APPLICATIONS.ADD,
      ROUTES.TRANSACTIONS.CREDIT_TRADING_MARKET,
      '/org-admin-adjustment/123',
      '/org-initiative-agreement/123',
      '/compliance-reporting/2024/123/fse-reporting',
      ROUTES.REPORTS.CHARGING_SITE.INDEX,
      '/compliance-reporting/charging-sites/add',
      '/compliance-reporting/charging-sites/123',
      '/compliance-reporting/fse/add',
      ROUTES.REPORTS.ALLOCATION_AGREEMENTS_INDEX,
      ROUTES.REPORTS.REPORT_OPENINGS
    ]
  ],
  [
    'reporter',
    [ROUTES.REPORTS.LIST, ROUTES.FUEL_CODES.BULLETINS],
    [
      ROUTES.REPORTS.REPORT_OPENINGS,
      ROUTES.REPORTS.ALLOCATION_AGREEMENTS_INDEX,
      ROUTES.REPORTS.ORGANIZATIONS_MISSING_REPORTS,
      '/fuel-codes/12/view'
    ]
  ],
  [
    'combined',
    [
      ROUTES.INITIATIVE_AGREEMENTS.LIST,
      ROUTES.LCJFIP.MAIN,
      ROUTES.FUEL_CODES.BULLETINS
    ],
    [ROUTES.REPORTS.LIST]
  ],
  [
    'manager',
    [
      ROUTES.ADMIN.MAIN,
      ROUTES.ORGANIZATION.ADD_USER,
      ROUTES.ORGANIZATION.USERS,
      '/organization/users/42'
    ],
    [
      ROUTES.ADMIN.USERS.LIST,
      '/organizations/42',
      '/organizations/42/add-user',
      '/organizations/42/users/8/edit'
    ]
  ],
  [
    'iaAnalyst',
    [
      ROUTES.INITIATIVE_AGREEMENTS.ACTIONS_LIST,
      ROUTES.INITIATIVE_AGREEMENTS.LIST,
      ROUTES.INITIATIVE_AGREEMENTS.NEW,
      ROUTES.LCJFIP.MAIN
    ],
    [
      ROUTES.FUEL_CODES.LIST,
      ROUTES.CI_APPLICATIONS.LIST,
      ROUTES.DASHBOARD,
      ROUTES.TRANSACTIONS.LIST,
      ROUTES.REPORTS.ORGANIZATIONS_MISSING_REPORTS
    ]
  ],
  [
    'director',
    [
      ROUTES.DASHBOARD,
      ROUTES.TRANSACTIONS.LIST,
      ROUTES.INITIATIVE_AGREEMENTS.LIST,
      ROUTES.INITIATIVE_AGREEMENTS.NEW,
      '/charging-sites/12/equipment-processing'
    ],
    [
      ROUTES.TRANSACTIONS.ADD,
      ROUTES.TRANSFERS.ADD,
      '/organizations/12/add-user',
      '/organizations/12/users/42/edit'
    ]
  ],
  ['iaManager', [ROUTES.INITIATIVE_AGREEMENTS.NEW], [ROUTES.TRANSACTIONS.LIST]],
  [
    'analyst',
    [
      ROUTES.TRANSACTIONS.ADD,
      ROUTES.REPORTS.ORGANIZATIONS_MISSING_REPORTS,
      '/fuel-codes/12/view',
      '/charging-sites/12/equipment-processing'
    ],
    []
  ],
  [
    'analystWithoutBase',
    [ROUTES.REPORTS.ALLOCATION_AGREEMENTS_INDEX, '/organizations/42/users/8'],
    [ROUTES.REPORTS.REPORT_OPENINGS, '/admin/users/8']
  ],
  [
    'admin',
    [
      ROUTES.DASHBOARD,
      ROUTES.ORGANIZATIONS.LIST,
      ROUTES.TRANSACTIONS.LIST,
      ROUTES.ADMIN.MAIN,
      '/admin/users/8',
      '/organizations/12/add-user',
      '/organizations/12/users/42/edit'
    ],
    []
  ],
  [
    'systemAdmin',
    [
      ROUTES.REPORTS.REPORT_OPENINGS,
      ROUTES.DASHBOARD,
      ROUTES.ORGANIZATIONS.LIST,
      ROUTES.TRANSACTIONS.LIST,
      ROUTES.ADMIN.MAIN
    ],
    []
  ],
  ['registeredSigner', [ROUTES.TRANSACTIONS.CREDIT_TRADING_MARKET], []],
  ['registeredTransfer', [ROUTES.TRANSACTIONS.CREDIT_TRADING_MARKET], []],
  ['registeredSupplier', [], [ROUTES.TRANSACTIONS.CREDIT_TRADING_MARKET]],
  ['unregisteredTransfer', [], [ROUTES.TRANSACTIONS.CREDIT_TRADING_MARKET]],
  [
    'reporter',
    [ROUTES.REPORTS.CHARGING_SITE.ADD],
    ['/charging-sites/12/equipment-processing'],
    { manageChargingSites: true }
  ],
  [
    'reporter',
    [],
    [
      '/charging-sites/12/equipment-processing',
      ROUTES.REPORTS.CHARGING_SITE.INDEX
    ],
    { manageChargingSites: false }
  ],
  ['reporter', [], [ROUTES.REPORTS.MANAGE_FSE], { manageFse: false }],
  ['reporter', [ROUTES.REPORTS.FSE_MAP], [], { manageFse: true }],
  ['iaAnalyst', [], [ROUTES.REPORTS.MANAGE_FSE], { manageFse: false }],
  ['analyst', [ROUTES.REPORTS.MANAGE_FSE], [], { manageFse: false }],
  ['reporter', [ROUTES.PUBLIC_MARKET_DATA], [], { publicMarketData: true }],
  ['government', [], [ROUTES.PUBLIC_MARKET_DATA], { publicMarketData: false }],
  [
    'governmentAdmin',
    [ROUTES.PUBLIC_MARKET_DATA],
    [],
    { publicMarketData: false }
  ],
  [
    'governmentSystemAdmin',
    [],
    [ROUTES.PUBLIC_MARKET_DATA],
    { publicMarketData: false }
  ]
]

describe('application route access', () => {
  test.each(cases)('%s (case %#)', (actor, allowed, denied, flags) => {
    for (const [paths, expected] of [
      [allowed, true],
      [denied, false]
    ] as const) {
      for (const pathname of paths) {
        expect(
          canAccessApplicationRoute(pathname, users[actor], flags),
          `${actor}: ${pathname}`
        ).toBe(expected)
      }
    }
  })

  test('IDIR users may open only their own profile from the header', () => {
    expect(canAccessApplicationRoute('/admin/users/42', users.analystSelf)).toBe(
      true
    )
    expect(
      canAccessApplicationRoute('/admin/users/42', users.governmentSelf)
    ).toBe(true)
    expect(canAccessApplicationRoute('/admin/users/43', users.analystSelf)).toBe(
      false
    )
    expect(canAccessApplicationRoute('/admin/users', users.analystSelf)).toBe(
      false
    )
  })
})
