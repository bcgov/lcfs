import 'react'
import { fireEvent, screen } from '@testing-library/react'
import { describe, expect, vi } from 'vite-plus/test'

import { NoteRichTextEditor } from '../NoteRichTextEditor'
import { test } from '@/tests/utils/fixtures'

const setAttribute = vi.fn()
vi.mock('react-quill-new', async () => {
  const React = await import('react')
  const MockQuill = React.forwardRef(function MockQuill(
    {
      value,
      onChange,
      readOnly,
      modules,
      formats
    }: {
      value: string
      onChange: (value: string) => void
      readOnly?: boolean
      modules: { toolbar: unknown }
      formats: string[]
    },
    ref
  ) {
    React.useImperativeHandle(ref, () => ({
      getEditor: () => ({ root: { setAttribute } })
    }))
    return (
      <textarea
        data-test="quill"
        value={value}
        readOnly={readOnly}
        data-toolbar={JSON.stringify(modules.toolbar)}
        data-formats={JSON.stringify(formats)}
        onChange={(event) => onChange(event.target.value)}
      />
    )
  })
  return { default: MockQuill }
})

describe('NoteRichTextEditor', () => {
  test('offers the mockup toolbar and nothing that could not be stored', ({
    render
  }) => {
    render(<NoteRichTextEditor value="" onChange={vi.fn()} label="Note" />)

    expect(
      JSON.parse(screen.getByTestId('quill').dataset.toolbar ?? '[]')
    ).toEqual([
      ['bold', 'italic'],
      [{ list: 'bullet' }, { list: 'ordered' }],
      [{ indent: '-1' }, { indent: '+1' }],
      ['link']
    ])
    expect(
      JSON.parse(screen.getByTestId('quill').dataset.formats ?? '[]')
    ).toEqual(['bold', 'italic', 'list', 'indent', 'link'])
  })

  test('labels the editable area and reports changes unchanged', ({
    render
  }) => {
    const onChange = vi.fn()
    render(<NoteRichTextEditor value="" onChange={onChange} label="Note" />)

    expect(setAttribute).toHaveBeenCalledWith('aria-label', 'Note')
    fireEvent.change(screen.getByTestId('quill'), {
      target: { value: '<p>Hi</p>' }
    })
    expect(onChange).toHaveBeenCalledWith('<p>Hi</p>')
  })

  test('is read-only while disabled', ({ render }) => {
    render(
      <NoteRichTextEditor value="" onChange={vi.fn()} label="Note" disabled />
    )

    expect(screen.getByTestId('quill')).toHaveAttribute('readonly')
  })

  test('normalizes exported spaces without changing rich text markup', ({
    render
  }) => {
    const onChange = vi.fn()
    render(<NoteRichTextEditor value="" onChange={onChange} />)

    fireEvent.change(screen.getByTestId('quill'), {
      target: {
        value:
          '<p>A&nbsp;<strong>formatted\u00a0note</strong>&nbsp;&nbsp;&amp; text</p>'
      }
    })

    expect(onChange).toHaveBeenCalledWith(
      '<p>A <strong>formatted note</strong>  &amp; text</p>'
    )
  })
})
