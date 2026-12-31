import { act, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import ReactQuill from 'react-quill-new'
import { useState } from 'react'
import { afterEach, beforeEach, describe, expect, vi } from 'vite-plus/test'
import { test } from '@/tests/utils/fixtures'
import CommentForm from '../CommentForm'

const defaultProps = {
  title: 'Add a comment',
  commentText: '',
  onSubmit: vi.fn(),
  showAddCommentBtn: false
}

const getToolbar = (container: HTMLElement) =>
  container.querySelector('.ql-toolbar')
interface TestQuill {
  root: HTMLElement
  setText: (text: string, source: string) => void
  setSelection: (index: number, length: number, source: string) => void
  getFormat: (
    index: number,
    length: number
  ) => { bold?: boolean; list?: string }
  insertText: (index: number, text: string, source: string) => void
  getContents: () => unknown
  getSelection: () => { index: number; length: number } | null
  getText: () => string
  getModule(name: 'history'): {
    clear: () => void
    cutoff: () => void
    undo: () => void
  }
  getModule(name: 'toolbar'): { handlers: { attach: (this: unknown) => void } }
}

const getQuill = (container: HTMLElement): TestQuill => {
  const quill = ReactQuill.Quill.find(
    container.querySelector('.ql-container') as HTMLElement
  ) as TestQuill | null
  if (!quill) throw new Error('Expected the mounted Quill editor')
  return quill
}

describe('CommentForm Quill toolbar accessibility', () => {
  beforeEach(() => {
    // Quill focuses the editor before applying toolbar actions. jsdom does not
    // implement these layout APIs, so return an empty rectangle for that path.
    Range.prototype.getBoundingClientRect ??= () => new DOMRect(0, 0, 0, 0)
    Range.prototype.getClientRects ??= () => {
      const rects: DOMRect[] = []
      return {
        length: rects.length,
        item: (index: number) => rects[index] ?? null,
        [Symbol.iterator]: () => rects[Symbol.iterator]()
      }
    }
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  test('names the generated formatting controls and exposes their pressed state', ({
    render,
    theme
  }) => {
    const { container } = render(<CommentForm {...defaultProps} />, [theme])

    expect(
      screen.getByRole('toolbar', { name: 'Comment formatting' })
    ).toBeInTheDocument()

    const controlNames = ['Bold', 'Italic', 'Bulleted list', 'Numbered list']
    controlNames.forEach((name) => {
      expect(screen.getByRole('button', { name })).toHaveAttribute(
        'aria-pressed',
        'false'
      )
    })
    const attach = getToolbar(container)?.querySelector('.ql-attach')
    expect(attach?.closest('.ql-formats')).toHaveAttribute('hidden')
    expect(attach?.closest('.ql-formats')).toHaveStyle({ display: 'none' })
    expect(attach).toHaveAttribute('hidden')
    expect(attach).toBeDisabled()
    expect(attach).toHaveStyle({ display: 'none' })
    expect(screen.queryByRole('button', { name: 'Attach file' })).toBeNull()
  })

  test('updates pressed state after keyboard formatting and editor selection changes', async ({
    render,
    theme
  }) => {
    const user = userEvent.setup()
    const { container } = render(<CommentForm {...defaultProps} />, [theme])
    const quill = getQuill(container)
    const bold = screen.getByRole('button', { name: 'Bold' })

    act(() => {
      quill.setText('bold plain', 'silent')
      quill.setSelection(0, 4, 'silent')
    })

    bold.focus()
    await user.keyboard('{Enter}')
    await waitFor(() => expect(bold).toHaveAttribute('aria-pressed', 'true'))
    expect(quill.getFormat(0, 4).bold).toBe(true)

    act(() => quill.setSelection(5, 5, 'silent'))
    await waitFor(() => expect(bold).toHaveAttribute('aria-pressed', 'false'))
    expect(quill.getFormat(5, 5).bold).toBeUndefined()

    const bulletList = screen.getByRole('button', { name: 'Bulleted list' })
    bulletList.focus()
    await user.keyboard(' ')
    await waitFor(() =>
      expect(bulletList).toHaveAttribute('aria-pressed', 'true')
    )
    expect(quill.getFormat(5, 5).list).toBe('bullet')

    const numberedList = screen.getByRole('button', { name: 'Numbered list' })
    numberedList.focus()
    await user.keyboard('{Enter}')
    await waitFor(() => {
      expect(numberedList).toHaveAttribute('aria-pressed', 'true')
      expect(bulletList).toHaveAttribute('aria-pressed', 'false')
    })
    expect(quill.getFormat(5, 5).list).toBe('ordered')
  })

  test('preserves toolbar accessibility when visibility and attachment availability change', ({
    render,
    theme
  }) => {
    const disconnect = vi.spyOn(MutationObserver.prototype, 'disconnect')
    const { container, rerender, unmount } = render(
      <CommentForm
        {...defaultProps}
        showVisibilityToggle
        visibility="Internal"
      />,
      [theme]
    )
    const internalToolbar = getToolbar(container)

    rerender(
      <CommentForm {...defaultProps} showVisibilityToggle visibility="Public" />
    )

    const publicToolbar = getToolbar(container)
    expect(publicToolbar).toBe(internalToolbar)
    expect(
      screen.getByRole('toolbar', { name: 'Comment formatting' })
    ).toBeInTheDocument()
    expect(disconnect).toHaveBeenCalledTimes(1)

    rerender(
      <CommentForm
        {...defaultProps}
        showVisibilityToggle
        visibility="Public"
        enableAttachments
        onAttachmentsChange={vi.fn()}
      />
    )

    const attach = screen.getByRole('button', { name: 'Attach file' })
    expect(attach).toBeInTheDocument()
    expect(attach).not.toHaveAttribute('aria-pressed')
    expect(getToolbar(container)).toBe(publicToolbar)
    expect(disconnect).toHaveBeenCalledTimes(2)

    rerender(
      <CommentForm {...defaultProps} showVisibilityToggle visibility="Public" />
    )
    expect(screen.queryByRole('button', { name: 'Attach file' })).toBeNull()
    expect(getToolbar(container)).toBe(publicToolbar)
    expect(disconnect).toHaveBeenCalledTimes(3)

    unmount()
    expect(disconnect).toHaveBeenCalledTimes(4)
  })

  test('preserves the real Quill editor, selection, content, and undo when attachments toggle', async ({
    render,
    theme
  }) => {
    const user = userEvent.setup()
    const onAttachmentsChange = vi.fn()
    const StatefulCommentForm = ({
      enableAttachments
    }: {
      enableAttachments: boolean
    }) => {
      const [commentText, setCommentText] = useState('')
      return (
        <CommentForm
          {...defaultProps}
          commentText={commentText}
          onCommentChange={setCommentText}
          enableAttachments={enableAttachments}
          onAttachmentsChange={onAttachmentsChange}
        />
      )
    }

    const { container, rerender } = render(
      <StatefulCommentForm enableAttachments={false} />,
      [theme]
    )
    const quill = getQuill(container)
    const toolbar = getToolbar(container)
    const root = quill.root
    const history = quill.getModule('history')
    const fileInputClick = vi.spyOn(HTMLInputElement.prototype, 'click')

    act(() => {
      history.clear()
      quill.insertText(0, 'before', 'user')
      history.cutoff()
      quill.insertText(6, ' after', 'user')
      history.cutoff()
      quill.setSelection(3, 2, 'silent')
    })

    const contentsAfterEdit = quill.getContents()
    const selectionAfterEdit = quill.getSelection()
    expect(quill.getText()).toBe('before after\n')
    expect(selectionAfterEdit).toEqual({ index: 3, length: 2 })

    rerender(<StatefulCommentForm enableAttachments />)

    expect(getQuill(container)).toBe(quill)
    expect(quill.root).toBe(root)
    expect(root.isConnected).toBe(true)
    expect(getToolbar(container)).toBe(toolbar)
    expect(quill.getContents()).toEqual(contentsAfterEdit)
    expect(quill.getSelection()).toEqual(selectionAfterEdit)
    expect(
      screen.getByRole('button', { name: 'Attach file' })
    ).toBeInTheDocument()
    expect(
      toolbar?.querySelector('.ql-attach')?.closest('.ql-formats')
    ).not.toHaveAttribute('hidden')

    await user.click(screen.getByRole('button', { name: 'Attach file' }))
    expect(fileInputClick).toHaveBeenCalledTimes(1)
    act(() => quill.setSelection(3, 2, 'silent'))
    const contentsBeforeDisable = quill.getContents()
    const selectionBeforeDisable = quill.getSelection()

    rerender(<StatefulCommentForm enableAttachments={false} />)

    expect(getQuill(container)).toBe(quill)
    expect(quill.root.isConnected).toBe(true)
    expect(getToolbar(container)).toBe(toolbar)
    expect(quill.getContents()).toEqual(contentsBeforeDisable)
    expect(quill.getSelection()).toEqual(selectionBeforeDisable)
    expect(screen.queryByRole('button', { name: 'Attach file' })).toBeNull()
    const toolbarModule = quill.getModule('toolbar')
    act(() => toolbarModule.handlers.attach.call(toolbarModule))
    expect(fileInputClick).toHaveBeenCalledTimes(1)

    act(() => history.undo())
    expect(quill.getText()).toBe('before\n')
  })
})
