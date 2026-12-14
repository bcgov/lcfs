import { useState, useCallback, useEffect, useMemo, useRef } from 'react'
import IconButton from '@mui/material/IconButton'
import ClearIcon from '@mui/icons-material/Clear'
import type { ChangeEvent, MouseEvent } from 'react'

const ITEM_HEIGHT = 48
const ITEM_PADDING_TOP = 8

export interface BCSelectFloatingFilterProps {
  model?: { type?: string; filter?: string } | null
  onModelChange: (model: { type: string; filter: string } | null) => void
  optionsQuery: (params?: Record<string, unknown>) => {
    data?: Array<Record<string, unknown>> | null
    isLoading?: boolean
    isError?: boolean
    error?: { message?: string } | null
  }
  valueKey?: string | null
  labelKey?: string | null
  disabled?: boolean
  params?: Record<string, unknown>
  initialFilterType?: string
  multiple?: boolean
  initialSelectedValues?: string[]
}

type FilterOption = Record<string, unknown>

export const BCSelectFloatingFilter = ({
  model,
  onModelChange,
  optionsQuery,
  valueKey = 'value',
  labelKey = 'label',
  disabled = false,
  params,
  initialFilterType = 'equals',
  multiple = false,
  initialSelectedValues = []
}: BCSelectFloatingFilterProps) => {
  const [selectedValues, setSelectedValues] = useState<string[] | string>(
    multiple ? [] : ''
  )
  const [options, setOptions] = useState<FilterOption[]>([])
  const { data: optionsData, isLoading, isError, error } = optionsQuery(params)
  const optionsDataRef = useRef(optionsData)
  const initialSelectedValuesRef = useRef(initialSelectedValues)
  const combinedPresetOption = useMemo(
    () =>
      !multiple && model?.filter?.includes(',')
        ? {
            [String(valueKey)]: model.filter,
            [String(labelKey)]: model.filter
          }
        : null,
    [multiple, model?.filter, valueKey, labelKey]
  )
  const renderedOptions = useMemo(
    () =>
      combinedPresetOption &&
      !options.some(
        (option) =>
          option[String(valueKey)]?.toString() === model?.filter?.toString()
      )
        ? [...options, combinedPresetOption]
        : options,
    [combinedPresetOption, options, valueKey, model?.filter]
  )

  useEffect(() => {
    optionsDataRef.current = optionsData
  }, [optionsData])

  useEffect(() => {
    initialSelectedValuesRef.current = initialSelectedValues
  }, [initialSelectedValues])

  useEffect(() => {
    if (optionsDataRef.current) {
      setOptions(optionsDataRef.current)
    }
  }, [isLoading])

  useEffect(() => {
    if (!model) {
      setSelectedValues(
        multiple
          ? initialSelectedValuesRef.current
          : (initialSelectedValuesRef.current[0] ?? '')
      )
      return
    }

    const filterValues = model.filter?.split(',') || []
    // Combined options are derived at render time so an async options refresh
    // cannot remove a preset restored before the options request completed.
    // A single-select filter can still be initialized from a preset containing
    // several comma-separated values. Display the combined preset as one
    // temporary option; choosing any regular option replaces the preset.
    setSelectedValues(
      multiple ? filterValues : (model.filter ?? filterValues[0] ?? '')
    )
  }, [model, multiple])

  const handleChange = (event: ChangeEvent<HTMLSelectElement>) => {
    const { options } = event.target
    const newValues = Array.from(options)
      .filter((option) => option.selected)
      .map((option) => option.value)

    if (!multiple) {
      setSelectedValues(newValues[0] || '')
      onModelChange(
        !newValues[0] || newValues[0] === '0'
          ? null
          : {
              type: initialFilterType,
              filter: newValues[0]
            }
      )
    } else {
      setSelectedValues(newValues)
      onModelChange({
        type: initialFilterType,
        filter: newValues.join(',')
      })
    }
  }

  const handleClear = (event: MouseEvent<HTMLButtonElement>) => {
    event.stopPropagation()
    setSelectedValues(multiple ? [] : '')

    setOptions(optionsData || [])
    onModelChange(null)
  }

  const renderSelectContent = useCallback(() => {
    if (isLoading) {
      return (
        <option disabled value="">
          Loading...
        </option>
      )
    }

    if (isError) {
      return (
        <option disabled value="">
          Error loading options: {error?.message}
        </option>
      )
    }

    return renderedOptions.map((option) => (
      <option
        key={option[String(valueKey)] as string}
        value={option[String(valueKey)] as string}
      >
        {option[String(labelKey)] as string}
      </option>
    ))
  }, [isLoading, isError, renderedOptions, error, valueKey, labelKey])

  return (
    <div
      style={{ position: 'relative', width: '100%' }}
      role="group"
      aria-labelledby="select-filter-label"
    >
      <div
        className="select-container"
        style={{
          maxHeight: ITEM_HEIGHT * 4.5 + ITEM_PADDING_TOP
        }}
        role="combobox"
        aria-expanded={selectedValues.length > 0}
        aria-controls="select-filter"
      >
        <select
          id="select-filter"
          multiple={multiple}
          value={selectedValues}
          onChange={handleChange}
          disabled={disabled || isLoading}
          aria-multiselectable={multiple}
          aria-disabled={disabled || isLoading}
          aria-describedby={
            isError ? 'select-filter-error' : 'select-filter-description'
          }
          style={{
            color: selectedValues.length > 0 ? '#999' : '#000'
          }}
        >
          <option
            value=""
            disabled={!multiple}
            style={{ display: multiple ? 'none' : 'block' }}
          >
            Select
          </option>
          {renderSelectContent()}
        </select>
        {selectedValues.length > 0 && (
          <IconButton
            size="small"
            sx={{ mr: 2 }}
            onClick={handleClear}
            onMouseDown={(event) => event.stopPropagation()}
            aria-label="Clear selection"
            tabIndex={-1}
          >
            <ClearIcon fontSize="small" />
          </IconButton>
        )}
      </div>
    </div>
  )
}

BCSelectFloatingFilter.displayName = 'BCSelectFloatingFilter'
