/* oxlint-disable cypress/unsafe-to-chain-command */
import axeCore from 'axe-core'
import type { Result as AxeResult, RunOptions as AxeRunOptions } from 'axe-core'
import { findCompleteCredentialPair } from '../../e2e/credential-pairs.js'

type CucumberRoleTable = { raw: () => string[][] }
type BCeIDRoles = string[] | CucumberRoleTable
type ElementQueryOptions = Partial<Cypress.Loggable & Cypress.Timeoutable>
type A11yOptions = AxeRunOptions & {
  includedImpacts?: NonNullable<AxeResult['impact']>[]
}
type CredentialValues = {
  username: string | undefined
  password: string | undefined
}
const isInputElement = (
  element: HTMLElement
): element is HTMLInputElement | HTMLTextAreaElement =>
  element.tagName === 'INPUT' || element.tagName === 'TEXTAREA'

const isWritableInput = (
  element: HTMLElement
): element is HTMLInputElement | HTMLTextAreaElement =>
  isInputElement(element) && !element.readOnly

// Seeded test organization names, keyed by organization id (see the dev and
// staging organization seeders in backend/lcfs/db/seeders).
const TEST_ORGANIZATION_NAMES: Record<number, string> = {
  1: 'TFS1 Fuel Supplier',
  2: 'TFS2 Fuel Supplier',
  3: 'TFS3 Fuel Supplier',
  4: 'TFS4 Fuel Supplier',
  5: 'TFS5 Fuel Supplier',
  6: 'TFS6 SIU',
  7: 'TFS7 SIU',
  8: 'TFS8 SIU',
  9: 'TFS9 Fuel Producer',
  10: 'TFS10 Fuel Producer'
}

declare global {
  interface Window {
    axe?: typeof axeCore
  }

  namespace Cypress {
    interface Chainable {
      waitAndClick(
        selector: string,
        options?: Partial<Cypress.ClickOptions>
      ): Chainable<JQuery<HTMLElement>>
      waitAndType(
        selector: string,
        text: string,
        options?: Partial<Cypress.TypeOptions>
      ): Chainable<JQuery<HTMLElement>>
      refreshPageAndWait(waitTime?: number): Chainable<Window>
      realPress(key: string): Chainable<JQuery<HTMLElement>>
      getByDataTest(
        selector: string,
        options?: ElementQueryOptions
      ): Chainable<JQuery<HTMLElement>>
      loginWith(
        userType: 'idir' | 'bceid' | 'becid',
        username: string,
        password: string
      ): Chainable<unknown>
      getCredentialsFromEnv(
        userType: string,
        usernameKeys?: string[],
        passwordKeys?: string[]
      ): Chainable<CredentialValues>
      loginWithEnv(
        userType: string,
        usernameKeys?: string[],
        passwordKeys?: string[]
      ): Chainable<unknown>
      injectAxe(): Chainable<unknown>
      checkA11y(
        context?: string | Element | Document | null,
        options?: A11yOptions | null,
        violationCallback?: (
          violations: AxeResult[]
        ) => void | Chainable<unknown>,
        skipFailures?: boolean
      ): Chainable<unknown>
      logout(): Chainable<unknown>
      setBCeIDRoles(
        userType: string,
        roles: BCeIDRoles,
        id?: string
      ): Chainable<unknown>
      setIDIRRoles(role: string): Chainable<unknown>
      selectWithRetry(
        cellSelector: string,
        optionSelector: string,
        index: number,
        attempts?: number
      ): Chainable<unknown>
      inputTextWithRetry(
        cellSelector: string,
        inputValue: string | number,
        index: number,
        attempts?: number
      ): Chainable<unknown>
    }
  }
}

/**
 * Command to select elements using 'data-test' attribute.
 *
 * @param {string} selector - The 'data-test' attribute value to target.
 * @returns A Cypress chainable object
 */
Cypress.Commands.add('getByDataTest', (selector, options) => {
  return cy.get(`[data-test=${selector}]`, options)
})

Cypress.Commands.add('injectAxe', () => {
  cy.window({ log: false }).then((window) => {
    if (!window.axe) window.eval(axeCore.source)
  })
})

Cypress.Commands.add(
  'checkA11y',
  (context, options, violationCallback, skipFailures = false) => {
    cy.window({ log: false })
      .then((window) => {
        if (!window.axe) {
          throw new Error('axe-core has not been injected into the page')
        }
        const { includedImpacts, ...axeOptions } = options || {}
        return window.axe
          .run(context || window.document, axeOptions)
          .then(({ violations }) => {
            const filteredViolations = includedImpacts?.length
              ? violations.filter(
                  (violation) =>
                    violation.impact &&
                    includedImpacts.includes(violation.impact)
                )
              : violations

            return filteredViolations
          })
      })
      .then((violations) => {
        if (violations.length && violationCallback) {
          violationCallback(violations)
        }

        violations.forEach((violation) => {
          const selectors = violation.nodes
            .flatMap((node) => node.target)
            .join(', ')

          Cypress.log({
            $el: Cypress.$(selectors),
            name: 'a11y error!',
            consoleProps: () => violation,
            message: `${violation.id} on ${violation.nodes.length} Node${violation.nodes.length === 1 ? '' : 's'}`
          })
        })

        if (!skipFailures) {
          expect(
            violations,
            `${violations.length} accessibility violation${violations.length === 1 ? '' : 's'} detected`
          ).to.be.empty
        }
      })
  }
)

type CredentialPair = {
  usernameKey: string
  passwordKey: string
}

type CredentialKeys = {
  authType: 'idir' | 'bceid'
  credentialPairs: CredentialPair[]
}

const credentialKeysFor = (userType: string): CredentialKeys => {
  const normalizedUserType = userType.toLowerCase()

  if (normalizedUserType === 'idir') {
    return {
      authType: 'idir',
      credentialPairs: [
        {
          usernameKey: 'ADMIN_IDIR_USERNAME',
          passwordKey: 'ADMIN_IDIR_PASSWORD'
        },
        { usernameKey: 'IDIR_TEST_USER', passwordKey: 'IDIR_TEST_PASS' }
      ]
    }
  }

  if (normalizedUserType === 'bceid') {
    return {
      authType: 'bceid',
      credentialPairs: [
        {
          usernameKey: 'ORG1_BCEID_USERNAME',
          passwordKey: 'ORG1_BCEID_PASSWORD'
        },
        { usernameKey: 'BCEID_TEST_USER', passwordKey: 'BCEID_TEST_PASS' },
        {
          usernameKey: 'ORG2_BCEID_USERNAME',
          passwordKey: 'ORG2_BCEID_PASSWORD'
        }
      ]
    }
  }

  const envPrefix = normalizedUserType.toUpperCase()
  return {
    authType: normalizedUserType.includes('bceid') ? 'bceid' : 'idir',
    credentialPairs: [
      {
        usernameKey: `${envPrefix}_USERNAME`,
        passwordKey: `${envPrefix}_PASSWORD`
      }
    ]
  }
}

Cypress.Commands.add(
  'getCredentialsFromEnv',
  (userType, usernameKeys, passwordKeys) => {
    const defaults = credentialKeysFor(userType)
    if (Boolean(usernameKeys) !== Boolean(passwordKeys)) {
      throw new Error(
        'Pass usernameKeys and passwordKeys together to preserve credential pairs.'
      )
    }

    let credentialPairs = defaults.credentialPairs
    if (usernameKeys && passwordKeys) {
      if (usernameKeys.length !== passwordKeys.length) {
        throw new Error(
          'usernameKeys and passwordKeys must contain the same number of entries.'
        )
      }
      credentialPairs = usernameKeys.map((usernameKey, index) => ({
        usernameKey,
        passwordKey: passwordKeys[index]
      }))
    }

    const envKeys = [
      ...new Set(
        credentialPairs.flatMap(({ usernameKey, passwordKey }) => [
          usernameKey,
          passwordKey
        ])
      )
    ]

    return cy.env(envKeys, { log: false }).then((env) =>
      findCompleteCredentialPair(credentialPairs, (key) => {
        const value = env[key]
        return typeof value === 'string' ? value : undefined
      })
    )
  }
)

Cypress.Commands.add('loginWithEnv', (userType, usernameKeys, passwordKeys) => {
  const { authType } = credentialKeysFor(userType)

  return cy
    .getCredentialsFromEnv(userType, usernameKeys, passwordKeys)
    .then(({ username, password }) => {
      expect(username, `${userType} username is set`).to.be.a('string').and.not
        .be.empty
      expect(password, `${userType} password is set`).to.be.a('string').and.not
        .be.empty
      return cy.loginWith(authType, username as string, password as string)
    })
})

/**
 * Logs in a user (IDIR or BCeID) with provided credentials.
 *
 * @param {string} userType - 'idir' or 'bceid'.
 * @param {string} username - Username
 * @param {string} password - Password
 */
Cypress.Commands.add('loginWith', (userType, username, password) => {
  if (!Cypress.config('testIsolation')) {
    cy.clearAllCookies()
    cy.clearAllLocalStorage()
    cy.clearAllSessionStorage()
  }
  cy.visit('/', { timeout: 60000 })
  const externalLoginProcess = (args: [username: string, password: string]) => {
    const [externalUsername, externalPassword] = args

    cy.on('uncaught:exception', () => false)

    cy.get('input[name=user]', { timeout: 60000 }).type(externalUsername, {
      log: false,
      delay: 0
    })
    cy.get('input[name=password]').type(externalPassword, {
      log: false,
      delay: 0
    })
    cy.get('form').submit()
    cy.wait('@loginRequest', { timeout: 30000 }).then(({ response }) => {
      expect(response?.statusCode).to.equal(200)
      const token = response?.body?.access_token
      if (typeof token !== 'string') {
        throw new Error('Login response did not include an access token')
      }
      cy.wrap(token).as('authToken')
    })
  }

  cy.env(['LOCAL_KEYCLOAK'], { log: false }).then(({ LOCAL_KEYCLOAK }) => {
    const isLocalKeycloak = LOCAL_KEYCLOAK === true || LOCAL_KEYCLOAK === 'true'

    if (isLocalKeycloak) {
      cy.intercept(
        'POST',
        '**/realms/lcfs-local/protocol/openid-connect/token'
      ).as('loginRequest')
      cy.get('[data-test=link-local-keycloak]').click()
      cy.origin(
        'http://keycloak:8080',
        { args: [username, password] },
        ([localUsername, localPassword]: [string, string]) => {
          cy.get('input[name=username]').type(localUsername, { log: false })
          cy.get('input[name=password]').type(localPassword, { log: false })
          cy.get('form').submit()
          cy.wait('@loginRequest', { timeout: 30000 }).then(({ response }) => {
            const token = response?.body?.access_token
            if (typeof token !== 'string') {
              throw new Error('Login response did not include an access token')
            }
            cy.wrap(token).as('authToken')
          })
        }
      )
    } else {
      cy.intercept(
        'POST',
        'https://dev.loginproxy.gov.bc.ca/auth/realms/standard/protocol/openid-connect/token'
      ).as('loginRequest')
      const loginSelector =
        userType === 'idir'
          ? '[data-test=public-login-idir], [data-test=link-idir]'
          : '[data-test=public-login-bceid], [data-test=link-bceid]'
      cy.get(loginSelector, { timeout: 30000 }).first().click()
      cy.origin(
        'https://logontest7.gov.bc.ca',
        { args: [username, password] },
        externalLoginProcess
      )
    }

    cy.get('.main-layout-navbar', { timeout: 60000 }).should('be.visible')
  })
})

/**
 * Logs out the user
 */
Cypress.Commands.add('logout', () => {
  // Click the visible or hidden logout button
  cy.getByDataTest('logout-button').click({ force: true })

  cy.clearAllCookies()
  cy.clearAllLocalStorage()
  cy.clearAllSessionStorage()

  // Verify successful logout
  cy.get('[data-test=login-container], [data-test=public-login-bceid]', {
    timeout: 30000
  }).should('exist')
})

Cypress.Commands.add('setBCeIDRoles', (userType, roles, id = 'idirLogin') => {
  cy.session(id, () => {
    cy.visit('/')
    cy.getByDataTest('login-container').should('exist')
    // Login as an IDIR user with Admin privileges.
    cy.loginWithEnv('idir')
    // If BCeID user then update the roles using the IDIR user
    cy.get('a.NavLink[href="/organizations"]').should('be.visible').click()
    cy.getCredentialsFromEnv(userType).then(({ username }) => {
      const orgIdMatch = username && username.match(/\d+/)
      expect(
        orgIdMatch,
        `${userType} username includes an organization id`
      ).to.be.an('array')
      const orgID = Number.parseInt(orgIdMatch?.[0] ?? '', 10)
      const organizationName = TEST_ORGANIZATION_NAMES[orgID]
      expect(organizationName, `Organization ${orgID} is seeded`).to.be.a(
        'string'
      )
      cy.contains('a', organizationName).should('be.visible').click()
    })
    cy.contains('a', 'tfrs@gov.bc.ca').should('be.visible').click()
    cy.get('#edit-user-button').click()
    cy.url().should('include', '/edit-user')

    // Process the roles array
    const userRoles = Array.isArray(roles) ? roles : (roles.raw()[0] ?? [])

    const rolesToCheck = userRoles.map((role) =>
      role.toLowerCase().replace(/\s/g, '-')
    )

    // First make sure the form is fully loaded
    cy.get('#user-form', { timeout: 30000 }).should('be.visible')

    // Handle each checkbox
    cy.get('input[type="checkbox"]').each(($checkbox) => {
      const checkboxId = $checkbox.attr('id')

      if (checkboxId && rolesToCheck.includes(checkboxId)) {
        // If the checkbox ID is in the array, check the checkbox
        cy.wrap($checkbox).check({ force: true })
      } else {
        // If the checkbox ID is not in the array, uncheck the checkbox
        cy.wrap($checkbox).uncheck({ force: true })
      }
    })

    // Submit the form
    cy.get('#user-form').submit()
    cy.logout()
  })
})

Cypress.Commands.add('setIDIRRoles', (role) => {
  // Roles ['analyst', 'compliance manager', 'director']
  cy.visit('/admin/users', { timeout: 30000 })

  // Find the row with the specified name and click it
  cy.env(['ADMIN_IDIR_EMAIL'], { log: false }).then(({ ADMIN_IDIR_EMAIL }) => {
    cy.contains('a', ADMIN_IDIR_EMAIL).should('be.visible').click()
  })

  cy.url().should('match', /\/admin\/users\/\d+/)

  // click edit button
  cy.get('#edit-user-button').click()

  // Ensure the URL has changed to the user edit page
  cy.url().should('include', '/edit-user')

  const roleToSelect = role.toLowerCase()
  cy.get(`input[type="radio"][value="${roleToSelect}"]`).check()

  // Save the changes by clicking the button with data-test=saveUser
  cy.get('button[data-test="saveUser"]').click()

  cy.get("[data-test='alert-box'] .MuiBox-root").should(
    'contain',
    'User has been successfully saved.'
  )
})

Cypress.Commands.add(
  'selectWithRetry',
  (cellSelector, optionSelector, index, attempts = 3) => {
    function attemptSelection(attemptsLeft: number) {
      cy.get(cellSelector, { timeout: 20000 })
        .eq(index)
        .scrollIntoView()
        .click({ force: true })
        .then(() => {
          cy.get('body').then(($body) => {
            const hasOption = $body.find(optionSelector).length > 0
            if (hasOption) {
              cy.get(optionSelector, { timeout: 10000 })
                .first()
                .scrollIntoView()
                .click({ force: true })
              cy.wait(300)
              return
            }

            // If optionSelector not found, start process from cellSelector again
            cy.log(
              `Option selector not found. Starting from cell selector again. Attempts left: ${attemptsLeft}`
            )
            if (attemptsLeft > 0) {
              cy.wait(500)
              attemptSelection(attemptsLeft - 1) // Retry from cellSelector
            } else {
              throw new Error(
                `Failed to find selector after all attempts ${cellSelector}`
              )
            }
          })
        })
    }

    attemptSelection(attempts)
  }
)

Cypress.Commands.add(
  'inputTextWithRetry',
  (cellSelector, inputValue, index, attempts = 3) => {
    let attemptsLeft = attempts

    function tryInput() {
      // Single click is enough because singleClickEdit: true is set on the grid
      cy.get(cellSelector, { timeout: 20000 })
        .eq(index)
        .scrollIntoView()
        .click({ force: true })

      // Give React time to mount the cell editor
      cy.wait(500)

      cy.get('body').then(($body) => {
        // AsyncSuggestionEditor can be rendered in slightly different DOM shapes
        // depending on browser/headed mode.
        const $asyncInput = $body.find(
          [
            '[data-testid="ag-grid-editor-select-options"] input',
            '#async-search-editor input',
            'input[placeholder*="search a name"]',
            'input[aria-autocomplete="list"]'
          ].join(', ')
        )
        // Inline editors (NumberEditor, agTextCellEditor) live inside the cell
        const $inlineInput = $body
          .find(cellSelector)
          .eq(index)
          .find('input, textarea')
          .filter((_, el) => isWritableInput(el))
        const $activeInput = $body
          .find(':focus')
          .filter('input, textarea')
          .filter((_, el) => isWritableInput(el))

        if ($asyncInput.length > 0) {
          // AsyncSuggestionEditor has no getValue(); commit via Tab which
          // calls api.tabToNextCell() and persists the typed value.
          cy.wrap($asyncInput.first())
            .click({ force: true })
            .clear({ force: true })
            .type(String(inputValue), { force: true })
            .trigger('keydown', {
              key: 'Tab',
              code: 'Tab',
              which: 9,
              keyCode: 9,
              bubbles: true
            })
        } else if ($inlineInput.length > 0) {
          // Standard inline editors (NumberEditor, agTextCellEditor) commit on Enter.
          cy.wrap($inlineInput.first())
            .clear({ force: true })
            .type(`${inputValue}{enter}`, { force: true })
        } else if ($activeInput.length > 0) {
          // In headed/open mode AG Grid sometimes focuses an editor outside the cell subtree.
          cy.wrap($activeInput.first())
            .clear({ force: true })
            .type(`${inputValue}{enter}`, { force: true })
        } else if (attemptsLeft > 0) {
          // Second activation strategy: some AG-Grid editors only mount after dblclick
          // in interactive/headed runs.
          cy.get(cellSelector, { timeout: 20000 })
            .eq(index)
            .scrollIntoView()
            .dblclick({ force: true })

          cy.wait(400)

          cy.get('body').then(($retryBody) => {
            const $retryAsyncInput = $retryBody.find(
              [
                '[data-testid="ag-grid-editor-select-options"] input',
                '#async-search-editor input',
                'input[placeholder*="search a name"]',
                'input[aria-autocomplete="list"]'
              ].join(', ')
            )

            const $retryInlineInput = $retryBody
              .find(cellSelector)
              .eq(index)
              .find('input, textarea')
              .filter((_, el) => isWritableInput(el) && !el.disabled)

            if ($retryAsyncInput.length > 0) {
              cy.wrap($retryAsyncInput.first())
                .click({ force: true })
                .clear({ force: true })
                .type(String(inputValue), { force: true })
                .trigger('keydown', {
                  key: 'Tab',
                  code: 'Tab',
                  which: 9,
                  keyCode: 9,
                  bubbles: true
                })
            } else if ($retryInlineInput.length > 0) {
              cy.wrap($retryInlineInput.first())
                .clear({ force: true })
                .type(`${inputValue}{enter}`, { force: true })
            } else {
              attemptsLeft--
              cy.wait(500).then(() => {
                tryInput()
              })
            }
          })
        } else {
          throw new Error(
            `❌ Failed to find input in selector ${cellSelector} after all attempts`
          )
        }
      })
    }

    cy.on('uncaught:exception', () => false)

    tryInput()
  }
)
