import { useEffect, useRef } from 'react'
import type ReactQuill from 'react-quill-new'
import 'quill-next/dist/quill.snow.css'

import BCBox from '@/components/BCBox'
import BCQuill from '@/components/BCQuill'

interface NoteRichTextEditorProps {
  value: string
  onChange: (value: string) => void
  disabled?: boolean
  label?: string
  testId?: string
}

const NOTE_MODULES: Record<string, unknown> = {
  toolbar: [
    ['bold', 'italic'],
    [{ list: 'bullet' }, { list: 'ordered' }],
    [{ indent: '-1' }, { indent: '+1' }],
    ['link']
  ],
  keyboard: { bindings: { tab: false } }
}

const NOTE_FORMATS = ['bold', 'italic', 'list', 'indent', 'link']

export const NoteRichTextEditor = ({
  value,
  onChange,
  disabled = false,
  label,
  testId = 'note-editor'
}: NoteRichTextEditorProps) => {
  const quillRef = useRef<ReactQuill>(null)

  // Quill builds its own contenteditable, so the accessible name is set on it.
  useEffect(() => {
    if (label) {
      quillRef.current?.getEditor?.().root.setAttribute('aria-label', label)
    }
  }, [label])

  return (
    <BCBox
      data-test={testId}
      sx={{
        '& .ql-editor': {
          minHeight: '8rem',
          maxHeight: '28rem',
          fontFamily: (theme) => theme.typography.body4.fontFamily,
          fontSize: (theme) => theme.typography.body4.fontSize,
          lineHeight: (theme) => theme.typography.body4.lineHeight
        }
      }}
    >
      <BCQuill
        ref={quillRef}
        theme="snow"
        value={value}
        onChange={onChange}
        modules={NOTE_MODULES}
        formats={NOTE_FORMATS}
        readOnly={disabled}
      />
    </BCBox>
  )
}
