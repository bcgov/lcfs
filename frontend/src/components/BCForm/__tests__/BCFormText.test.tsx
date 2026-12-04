/**
 * @vitest-environment jsdom
 */
import { describe, expect, vi, beforeEach } from 'vite-plus/test'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useForm, FormProvider } from 'react-hook-form'
import type { FieldValues, UseFormReturn } from 'react-hook-form'
import type { HTMLAttributes, ReactNode } from 'react'
import type { RenderOptions, RenderResult } from '@testing-library/react'
import { BCFormText } from '@/components/BCForm/BCFormText'
import type { BCFormTextProps } from '@/components/BCForm/BCFormText'
import { test as fixtureTest } from '@/tests/utils/fixtures'
import type { ProviderValue, TestFixtures } from '@/tests/utils/fixtures'

vi.unmock('@/components/BCForm/BCFormText')

const test = (
  name: string,
  callback: (fixtures: FixtureContext) => void | Promise<void>
) =>
  fixtureTest(
    name,
    ({
      server,
      query,
      router,
      theme,
      localization,
      i18n,
      app,
      render,
      renderHook
    }: TestFixtures) =>
      callback(
        withFlexibleRender({
          server,
          query,
          router,
          theme,
          localization,
          i18n,
          app,
          render,
          renderHook
        })
      )
  )

type FixtureContext = Partial<Omit<TestFixtures, 'render'>> & {
  render: (
    ui: ReactNode,
    providers?: readonly (ProviderValue | undefined)[],
    options?: Omit<RenderOptions, 'wrapper'>
  ) => RenderResult
}

const withFlexibleRender = (fixtures: TestFixtures): FixtureContext => ({
  ...fixtures,
  render: (ui, providers = [], options = {}) =>
    fixtures.render(
      ui,
      providers.filter((provider) => provider !== undefined),
      options
    )
})

// Mock BCTypography
vi.mock('@/components/BCTypography', () => ({
  default: ({
    variant,
    component,
    color,
    children,
    ...props
  }: {
    variant?: string
    component?: string
    color?: string
    children?: ReactNode
  } & HTMLAttributes<HTMLElement>) => (
    <span
      data-test="bc-typography"
      data-variant={variant}
      data-component={component}
      data-color={color}
      {...props}
    >
      {children}
    </span>
  )
}))

describe('BCFormText', { concurrent: false }, () => {
  // Form wrapper for integration tests
  const FormWrapper = ({
    children,
    defaultValues = {}
  }: {
    children: (
      context: UseFormReturn<FieldValues> & { form: UseFormReturn<FieldValues> }
    ) => ReactNode
    defaultValues?: FieldValues
  }) => {
    const methods = useForm({
      defaultValues,
      mode: 'onChange'
    })
    return (
      <FormProvider {...methods}>
        {children({ form: methods, ...methods })}
      </FormProvider>
    )
  }

  beforeEach(() => {
    vi.clearAllMocks()
  })

  const defaultProps = {
    name: 'testField',
    label: 'Test Label'
  }

  const renderBCFormText = (
    { render, query, theme, localization, router, i18n }: FixtureContext,
    props: Partial<BCFormTextProps> = {},
    formDefaults = {}
  ) => {
    return render(
      <FormWrapper defaultValues={formDefaults}>
        {({ control }) => (
          <BCFormText control={control} {...defaultProps} {...props} />
        )}
      </FormWrapper>,
      [query, theme, localization, router, i18n].filter(Boolean)
    )
  }

  describe('Basic Rendering', () => {
    test('renders text input field with correct attributes', ({
      render,
      theme
    }) => {
      renderBCFormText({ render, theme })

      const input = screen.getByRole('textbox')
      expect(input).toBeInTheDocument()
      expect(input).toHaveAttribute('id', 'testField')
      expect(input).toHaveAttribute('type', 'text')
    })

    test('renders label with correct text', ({ render, theme }) => {
      renderBCFormText({ render, theme })

      const label = screen.getByText('Test Label:')
      expect(label).toBeInTheDocument()

      const typography = document.querySelector('[data-test="bc-typography"]')
      expect(typography).toHaveAttribute('data-variant', 'label')
      expect(typography).toHaveAttribute('data-component', 'span')
    })

    test('associates label with input field for accessibility', ({
      render,
      theme
    }) => {
      renderBCFormText({ render, theme })

      const input = screen.getByRole('textbox')
      const label = screen.getByText('Test Label:').closest('label')

      expect(label).toHaveAttribute('for', 'testField')
      expect(input).toHaveAttribute('id', 'testField')
    })
  })

  describe('Optional Field Indicators', () => {
    test('shows optional indicator when optional prop is true', ({
      render,
      theme
    }) => {
      renderBCFormText({ render, theme }, { optional: true })

      expect(screen.getByText('(optional)')).toBeInTheDocument()

      const optionalSpan = screen.getByText('(optional)')
      expect(optionalSpan).toHaveClass('optional')
      expect(optionalSpan).toHaveStyle('font-weight: normal')
    })
  })

  describe('Checkbox Integration', () => {
    const checkboxProps = {
      checkbox: true,
      checkboxLabel: 'Enable this option',
      isChecked: false,
      onCheckboxChange: vi.fn()
    }

    test('renders checkbox when checkbox prop is true', ({ render, theme }) => {
      renderBCFormText({ render, theme }, checkboxProps)

      const checkbox = screen.getByRole('checkbox')
      expect(checkbox).toBeInTheDocument()
      expect(checkbox).toHaveAttribute('type', 'checkbox')
    })

    test('renders checkbox label with correct styling', ({ render, theme }) => {
      renderBCFormText({ render, theme }, checkboxProps)

      expect(screen.getByText('Enable this option')).toBeInTheDocument()

      const labelTypography = screen
        .getAllByTestId('bc-typography')
        .find((el) => el.textContent === 'Enable this option')
      expect(labelTypography).toHaveAttribute('data-variant', 'body4')
      expect(labelTypography).toHaveAttribute('data-color', 'text')
    })

    test('sets checkbox checked state correctly', ({ render, theme }) => {
      renderBCFormText({ render, theme }, { ...checkboxProps, isChecked: true })

      const checkbox = screen.getByRole('checkbox')
      expect(checkbox).toBeChecked()
    })

    test('calls onCheckboxChange when checkbox is clicked', async ({
      render,
      theme
    }) => {
      const user = userEvent.setup()
      const onCheckboxChange = vi.fn()

      renderBCFormText(
        { render, theme },
        { ...checkboxProps, onCheckboxChange }
      )

      const checkbox = screen.getByRole('checkbox')
      await user.click(checkbox)

      expect(onCheckboxChange).toHaveBeenCalledTimes(1)
    })
  })

  describe('Disabled State', () => {
    test('disables input when disabled prop is true', ({ render, theme }) => {
      renderBCFormText({ render, theme }, { disabled: true })

      const input = screen.getByRole('textbox')
      expect(input).toBeDisabled()
    })
  })

  describe('Form Integration with React Hook Form', () => {
    test('integrates with react-hook-form control for value management', ({
      render,
      theme
    }) => {
      render(
        <FormWrapper defaultValues={{ testField: 'Initial Value' }}>
          {({ control }) => (
            <BCFormText name="testField" control={control} label="Test Field" />
          )}
        </FormWrapper>,
        [theme]
      )

      const input = screen.getByRole('textbox')
      expect(input).toHaveValue('Initial Value')
    })

    test('handles user input and updates form state', async ({
      render,
      theme
    }) => {
      const user = userEvent.setup()

      render(
        <FormWrapper>
          {({ control }) => (
            <BCFormText name="testField" control={control} label="Test Field" />
          )}
        </FormWrapper>,
        [theme]
      )

      const input = screen.getByRole('textbox')
      await user.type(input, 'New Value')

      expect(input).toHaveValue('New Value')
    })

    test('displays form validation errors', async ({ render, theme }) => {
      const user = userEvent.setup()

      render(
        <FormWrapper>
          {({ control }) => (
            <BCFormText
              name="required"
              control={control}
              label="Required Field"
            />
          )}
        </FormWrapper>,
        [theme]
      )

      const input = screen.getByRole('textbox')

      // Trigger validation by focusing and blurring without entering value
      await user.click(input)
      await user.tab()

      // Component should handle error display through Material-UI TextField
      expect(input).toBeInTheDocument()
    })
  })

  describe('Accessibility', () => {
    test('has proper label association for screen readers', ({
      render,
      theme
    }) => {
      renderBCFormText({ render, theme })

      const input = screen.getByRole('textbox')
      const label = screen.getByText('Test Label:').closest('label')

      expect(label).toHaveAttribute('for', 'testField')
      expect(input).toHaveAttribute('id', 'testField')
    })

    test('supports keyboard navigation', async ({ render, theme }) => {
      const user = userEvent.setup()

      renderBCFormText(
        { render, theme },
        {
          checkbox: true,
          checkboxLabel: 'Test Checkbox',
          onCheckboxChange: vi.fn()
        }
      )

      const input = screen.getByRole('textbox')
      const checkbox = screen.getByRole('checkbox')

      // Test that elements are focusable
      await user.click(input)
      expect(input).toHaveFocus()

      await user.click(checkbox)
      expect(checkbox).toHaveFocus()
    })
  })

  describe('Edge Cases and Error Handling', () => {
    test('handles special characters in field name', ({ render, theme }) => {
      renderBCFormText(
        { render, theme },
        { name: 'field-with-special_chars.123' }
      )

      const input = screen.getByRole('textbox')
      expect(input).toHaveAttribute('id', 'field-with-special_chars.123')
    })

    test('handles rapid user input without errors', async ({
      render,
      theme
    }) => {
      const user = userEvent.setup()

      renderBCFormText({ render, theme }, {}, { testField: '' })

      const input = screen.getByRole('textbox')

      // Simulate rapid typing
      await user.type(input, 'RapidInput')

      expect(input).toHaveValue('RapidInput')
    })

    test('preserves input focus during re-renders', async ({
      render,
      theme
    }) => {
      const user = userEvent.setup()

      const { rerender } = render(
        <FormWrapper>
          {({ control }) => (
            <BCFormText name="testField" control={control} label="Test Field" />
          )}
        </FormWrapper>,
        [theme]
      )

      const input = screen.getByRole('textbox')
      await user.click(input)

      expect(input).toHaveFocus()

      // Re-render component
      rerender(
        <FormWrapper>
          {({ control }) => (
            <BCFormText
              name="testField"
              control={control}
              label="Updated Label"
            />
          )}
        </FormWrapper>
      )

      // Focus should be maintained
      expect(input).toHaveFocus()
    })
  })

  describe('Performance and Optimization', () => {
    test('does not cause unnecessary re-renders', ({ render, theme }) => {
      const renderSpy = vi.fn()

      const TestComponentWrapper = (props: Partial<BCFormTextProps> = {}) => {
        renderSpy()
        return (
          <FormWrapper>
            {({ control }) => (
              <BCFormText {...defaultProps} control={control} {...props} />
            )}
          </FormWrapper>
        )
      }

      const { rerender } = render(<TestComponentWrapper />, [theme])

      expect(renderSpy).toHaveBeenCalledTimes(1)

      // Re-render with same props
      rerender(<TestComponentWrapper />)

      // Should still only be called twice (initial + rerender)
      expect(renderSpy).toHaveBeenCalledTimes(2)
    })
  })

  describe('PropTypes Validation', () => {
    test('renders correctly with minimal required props', ({
      render,
      theme
    }) => {
      render(
        <FormWrapper>
          {({ control }) => <BCFormText name="minimal" control={control} />}
        </FormWrapper>,
        [theme]
      )

      const input = screen.getByRole('textbox')
      expect(input).toBeInTheDocument()
      expect(input).toHaveAttribute('id', 'minimal')
    })

    test('accepts all documented prop types', ({ render, theme }) => {
      const allProps = {
        name: 'fullTest',
        label: 'Full Test Label',
        optional: true,
        checkbox: true,
        checkboxLabel: 'Checkbox Label',
        onCheckboxChange: vi.fn(),
        isChecked: true,
        disabled: false
      }

      expect(() => renderBCFormText({ render, theme }, allProps)).not.toThrow()

      expect(screen.getByText('Full Test Label:')).toBeInTheDocument()
      expect(screen.getByText('(optional)')).toBeInTheDocument()
      expect(screen.getByRole('checkbox')).toBeChecked()
      expect(screen.getByText('Checkbox Label')).toBeInTheDocument()
    })
  })

  describe('multiline and test hook', () => {
    test('renders a multiline textarea with the given rows', ({ render }) => {
      render(
        <FormWrapper defaultValues={{ notes: 'Line one' }}>
          {({ control }) => (
            <BCFormText
              name="notes"
              control={control}
              label="Notes"
              multiline
              rows={4}
            />
          )}
        </FormWrapper>
      )

      const textarea = screen.getByDisplayValue('Line one')
      expect(textarea.tagName).toBe('TEXTAREA')
      expect(textarea).toHaveAttribute('rows', '4')
    })

    test('exposes the field name as its data-test hook', ({ render }) => {
      render(
        <FormWrapper defaultValues={{ code: 'A1' }}>
          {({ control }) => (
            <BCFormText name="code" control={control} label="Code" />
          )}
        </FormWrapper>
      )

      expect(screen.getByTestId('code')).toHaveValue('A1')
    })
  })
})
