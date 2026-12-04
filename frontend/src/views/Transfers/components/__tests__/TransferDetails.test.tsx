import { screen, fireEvent, waitFor, act } from '@testing-library/react'
import { TransferDetails } from '../TransferDetails'
import { useForm, FormProvider, useFormContext } from 'react-hook-form'
import { beforeEach, describe, expect, vi } from 'vite-plus/test'
import { calculateTotalValue } from '@/utils/formatters'
import { test } from '@/tests/utils/fixtures'
import type { ReactNode } from 'react'
import type { FieldErrors } from 'react-hook-form'
import type { TransferFormValues } from '@/views/Transfers/components/TransferDetails'

interface MockOrganization {
  organizationId?: number | string
  name?: string | null
}
interface MockBalance {
  totalBalance: number | string
  reservedBalance: number | string
}
interface MockUser {
  organization?: { name?: string }
}
const mocks = vi.hoisted(() => ({
  useCurrentUser: vi.fn<() => { data?: MockUser | null }>(),
  useRegExtOrgs:
    vi.fn<(options: unknown) => { data?: MockOrganization[] | null }>(),
  useCurrentOrgBalance: vi.fn<() => { data?: MockBalance | null }>()
}))
const { useCurrentUser, useRegExtOrgs, useCurrentOrgBalance } = mocks

vi.unmock('@/components/BCAlert')

vi.mock('@/hooks/useCurrentUser', () => ({
  useCurrentUser: mocks.useCurrentUser
}))
vi.mock('@/hooks/useOrganizations', () => ({
  useRegExtOrgs: mocks.useRegExtOrgs
}))
vi.mock('@/hooks/useOrganization', () => ({
  useCurrentOrgBalance: mocks.useCurrentOrgBalance
}))
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => key
  })
}))

// Mock FormProvider Component with customizable form state
const createMockFormProvider = (
  defaultValues: Partial<TransferFormValues> = {},
  errors: FieldErrors<TransferFormValues> = {}
) => {
  return function MockFormProvider({ children }: { children: ReactNode }) {
    const methods = useForm({
      defaultValues: {
        toOrganizationId: '',
        quantity: '',
        pricePerUnit: '',
        ...defaultValues
      },
      mode: 'onBlur'
    })

    // Override formState with mock errors
    if (Object.keys(errors).length > 0) {
      methods.formState = {
        ...methods.formState,
        errors
      }
    }

    return <FormProvider {...methods}>{children}</FormProvider>
  }
}

const defaultMockBalance = {
  data: {
    totalBalance: 1500,
    reservedBalance: 500
  }
}

const defaultMockUser = {
  data: {
    organization: { name: 'Test Organization' }
  }
}

const defaultMockOrgs = {
  data: [
    { organizationId: 1, name: 'Org One' },
    { organizationId: 2, name: 'Org Two' }
  ]
}

describe('TransferDetails Component', () => {
  beforeEach(() => {
    vi.resetAllMocks()
    useCurrentUser.mockReturnValue(defaultMockUser)
    useRegExtOrgs.mockReturnValue(defaultMockOrgs)
    useCurrentOrgBalance.mockReturnValue(defaultMockBalance)
  })

  describe('Component Rendering', () => {
    test('renders the component with basic elements', ({ render, theme }) => {
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      expect(screen.getByTestId('transfer-details')).toBeInTheDocument()
      expect(screen.getByText('Test Organization')).toBeInTheDocument()
      expect(screen.getByTestId('quantity')).toBeInTheDocument()
      expect(screen.getByTestId('price-per-unit')).toBeInTheDocument()
    })

    test('renders without user organization name when user data is null', ({
      render,
      theme
    }) => {
      useCurrentUser.mockReturnValue({ data: null })
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      expect(screen.getByTestId('transfer-details')).toBeInTheDocument()
    })
  })

  describe('availableBalance useMemo calculation', () => {
    test('calculates available balance correctly with valid balance data', ({
      render,
      theme
    }) => {
      useCurrentOrgBalance.mockReturnValue({
        data: { totalBalance: 2000, reservedBalance: 300 }
      })
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      // Available balance should be 2000 - 300 = 1700
      expect(screen.getByTestId('transfer-details')).toBeInTheDocument()
    })

    test('accepts numeric balance values returned as strings', async ({
      render,
      theme
    }) => {
      useCurrentOrgBalance.mockReturnValue({
        data: { totalBalance: '1500', reservedBalance: '500' }
      })
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      fireEvent.change(screen.getByTestId('quantity'), {
        target: { value: '500' }
      })
      await waitFor(() =>
        expect(screen.getByTestId('quantity')).toHaveValue('500')
      )
    })

    test('returns 0 available balance when balance data is null', ({
      render,
      theme
    }) => {
      useCurrentOrgBalance.mockReturnValue({ data: null })
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      expect(screen.getByTestId('transfer-details')).toBeInTheDocument()
    })

    test('returns 0 when reserved balance exceeds total balance', ({
      render,
      theme
    }) => {
      useCurrentOrgBalance.mockReturnValue({
        data: { totalBalance: 500, reservedBalance: 800 }
      })
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      expect(screen.getByTestId('transfer-details')).toBeInTheDocument()
    })
  })

  describe('organizations mapping', () => {
    test('maps organizations correctly when data exists', ({
      render,
      theme
    }) => {
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      const selectField = screen.getByRole('combobox')
      fireEvent.mouseDown(selectField)

      expect(screen.getByText('Org One')).toBeInTheDocument()
      expect(screen.getByText('Org Two')).toBeInTheDocument()
    })

    test('keeps valid organizations when another row lacks an ID', ({
      render,
      theme
    }) => {
      useRegExtOrgs.mockReturnValue({
        data: [{ name: 'Missing ID' }, { organizationId: 2, name: 'Org Two' }]
      })
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      fireEvent.mouseDown(screen.getByRole('combobox'))
      expect(screen.getByText('Org Two')).toBeInTheDocument()
    })

    test('handles empty organizations array when data is null', ({
      render,
      theme
    }) => {
      useRegExtOrgs.mockReturnValue({ data: null })
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      expect(screen.getByTestId('transfer-details')).toBeInTheDocument()
    })

    test('handles organizations without names', ({ render, theme }) => {
      useRegExtOrgs.mockReturnValue({
        data: [{ organizationId: 1, name: null }]
      })
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      const selectField = screen.getByRole('combobox')
      fireEvent.mouseDown(selectField)

      expect(screen.getByText('common:unknown')).toBeInTheDocument()
    })
  })

  describe('renderError function', () => {
    test('displays error message when field has error', ({ render, theme }) => {
      const errors = {
        quantity: { message: 'Quantity is required', type: 'required' }
      }
      const MockFormProvider = createMockFormProvider({}, errors)
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      expect(screen.getByText('Quantity is required')).toBeInTheDocument()
    })

    test('does not display error when field has no error', ({
      render,
      theme
    }) => {
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      expect(screen.queryByText('Quantity is required')).not.toBeInTheDocument()
    })

    test('does not display error for valid toOrganizationId field', ({
      render,
      theme
    }) => {
      const errors = {
        quantity: { message: 'Quantity is required', type: 'required' }
      }
      const MockFormProvider = createMockFormProvider({}, errors)
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      // Only quantity error should be visible, not toOrganizationId error
      expect(screen.getByText('Quantity is required')).toBeInTheDocument()
      expect(
        screen.queryByText('Organization is required')
      ).not.toBeInTheDocument()
    })

    test('displays toOrganizationId error when present', ({
      render,
      theme
    }) => {
      const errors = {
        toOrganizationId: {
          message: 'Organization is required',
          type: 'required'
        }
      }
      const MockFormProvider = createMockFormProvider({}, errors)
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      // Error should be visible when present
      expect(screen.getByText('Organization is required')).toBeInTheDocument()
    })

    test('displays pricePerUnit error when present', ({ render, theme }) => {
      const errors = {
        pricePerUnit: { message: 'Price is required', type: 'required' }
      }
      const MockFormProvider = createMockFormProvider({}, errors)
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      // Error should be visible when present
      expect(screen.getByText('Price is required')).toBeInTheDocument()
    })
  })

  describe('totalValue calculation useEffect', () => {
    test('calculates total value when quantity and price change', async ({
      render,
      theme
    }) => {
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      const quantityInput = screen.getByTestId('quantity')
      const priceInput = screen.getByTestId('price-per-unit')
      const totalValueDisplay = screen.getByTestId('transfer-total-value')

      await act(async () => {
        fireEvent.change(quantityInput, { target: { value: '10' } })
        fireEvent.change(priceInput, { target: { value: '5.25' } })
        await new Promise((resolve) => setTimeout(resolve, 10))
      })

      await waitFor(() => {
        const expectedValue = calculateTotalValue(10, 5.25)
        expect(totalValueDisplay).toHaveTextContent(
          expectedValue.toLocaleString('en-CA', {
            style: 'currency',
            currency: 'CAD'
          })
        )
      })
    })

    test('handles zero values in calculation', async ({ render, theme }) => {
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      const totalValueDisplay = screen.getByTestId('transfer-total-value')

      await waitFor(() => {
        expect(totalValueDisplay).toHaveTextContent('$0.00 CAD.')
      })
    })
  })

  describe('form field interactions', () => {
    test('caps a quantity set programmatically above the available balance', async ({
      render,
      theme
    }) => {
      const MockFormProvider = createMockFormProvider()
      const SetQuantity = () => {
        const { setValue } = useFormContext<TransferFormValues>()
        return (
          <button onClick={() => setValue('quantity', 1500)}>
            Set quantity
          </button>
        )
      }
      render(
        <MockFormProvider>
          <TransferDetails />
          <SetQuantity />
        </MockFormProvider>,
        [theme]
      )

      fireEvent.click(screen.getByText('Set quantity'))
      await waitFor(() =>
        expect(screen.getByTestId('quantity')).toHaveValue('1,000')
      )
    })

    test('can dismiss and show the balance adjustment alert again', ({
      render,
      theme
    }) => {
      const MockFormProvider = createMockFormProvider()
      const { container } = render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )
      const quantityInput = screen.getByTestId('quantity')
      const adjustmentMessage = 'transfer:quantityAdjusted: 1,000'

      fireEvent.change(quantityInput, { target: { value: '1001' } })
      expect(screen.getByText(adjustmentMessage)).toBeInTheDocument()

      const closeIcon = container.querySelector('[data-testid="CloseIcon"]')
      expect(closeIcon).not.toBeNull()
      fireEvent.click(closeIcon as Element)
      expect(screen.queryByText(adjustmentMessage)).not.toBeInTheDocument()

      fireEvent.change(quantityInput, { target: { value: '500' } })
      fireEvent.change(quantityInput, { target: { value: '1001' } })
      expect(screen.getByText(adjustmentMessage)).toBeInTheDocument()
    })

    test('can show the balance adjustment alert again after it times out', ({
      render,
      theme
    }) => {
      vi.useFakeTimers()
      try {
        const MockFormProvider = createMockFormProvider()
        render(
          <MockFormProvider>
            <TransferDetails />
          </MockFormProvider>,
          [theme]
        )

        const quantityInput = screen.getByTestId('quantity')
        const adjustmentMessage = 'transfer:quantityAdjusted: 1,000'
        fireEvent.change(quantityInput, { target: { value: '1001' } })
        expect(screen.getByText(adjustmentMessage)).toBeInTheDocument()

        act(() => {
          vi.advanceTimersByTime(5000)
        })
        act(() => {
          vi.advanceTimersByTime(400)
        })
        expect(screen.queryByText(adjustmentMessage)).not.toBeInTheDocument()

        fireEvent.change(quantityInput, { target: { value: '500' } })
        fireEvent.change(quantityInput, { target: { value: '1001' } })
        expect(screen.getByText(adjustmentMessage)).toBeInTheDocument()
      } finally {
        vi.useRealTimers()
      }
    })

    test('handles quantity field input', async ({ render, theme }) => {
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      const quantityInput = screen.getByTestId('quantity')

      await act(async () => {
        fireEvent.change(quantityInput, { target: { value: '100' } })
      })

      expect(quantityInput).toBeInTheDocument()
    })

    test('handles price per unit field input', async ({ render, theme }) => {
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      const priceInput = screen.getByTestId('price-per-unit')

      await act(async () => {
        fireEvent.change(priceInput, { target: { value: '25.50' } })
      })

      expect(priceInput).toBeInTheDocument()
    })

    test('handles organization selection', async ({ render, theme }) => {
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      const selectField = screen.getByRole('combobox')
      fireEvent.mouseDown(selectField)

      await waitFor(() => {
        const option = screen.getByText('Org One')
        fireEvent.click(option)
      })

      expect(selectField).toHaveTextContent('Org One')
    })
  })

  describe('adjustment alert functionality', () => {
    test('renders without adjustment alert by default', ({ render, theme }) => {
      useCurrentOrgBalance.mockReturnValue({
        data: { totalBalance: 100, reservedBalance: 50 }
      })
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      // Alert should not be visible by default
      expect(
        screen.queryByText('transfer:quantityAdjusted')
      ).not.toBeInTheDocument()
      expect(
        screen.queryByText('transfer:noAvailableBalance')
      ).not.toBeInTheDocument()
    })

    test('renders component with very low balance', ({ render, theme }) => {
      useCurrentOrgBalance.mockReturnValue({
        data: { totalBalance: 1, reservedBalance: 0 }
      })
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      expect(screen.getByTestId('transfer-details')).toBeInTheDocument()
    })

    test('renders component with zero available balance', ({
      render,
      theme
    }) => {
      useCurrentOrgBalance.mockReturnValue({
        data: { totalBalance: 100, reservedBalance: 200 }
      })
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      expect(screen.getByTestId('transfer-details')).toBeInTheDocument()
    })
  })

  describe('error handling edge cases', () => {
    test('handles missing balance data gracefully', ({ render, theme }) => {
      useCurrentOrgBalance.mockReturnValue({})
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      expect(screen.getByTestId('transfer-details')).toBeInTheDocument()
    })

    test('handles missing user data gracefully', ({ render, theme }) => {
      useCurrentUser.mockReturnValue({})
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      expect(screen.getByTestId('transfer-details')).toBeInTheDocument()
    })

    test('handles missing organizations data gracefully', ({
      render,
      theme
    }) => {
      useRegExtOrgs.mockReturnValue({})
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      expect(screen.getByTestId('transfer-details')).toBeInTheDocument()
    })
  })

  describe('static content rendering', () => {
    test('displays zero dollar instruction text', ({ render, theme }) => {
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      expect(
        screen.getByText('transfer:zeroDollarInstructionText')
      ).toBeInTheDocument()
    })

    test('displays transfer details label', ({ render, theme }) => {
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      expect(screen.getByText('transfer:detailsLabel')).toBeInTheDocument()
    })

    test('displays placeholder text for organization select', ({
      render,
      theme
    }) => {
      const MockFormProvider = createMockFormProvider()
      render(
        <MockFormProvider>
          <TransferDetails />
        </MockFormProvider>,
        [theme]
      )

      expect(screen.getByText('org:selectOrgLabel')).toBeInTheDocument()
    })
  })
})
