import { forwardRef, useRef } from 'react'
import ReactQuill from 'react-quill-new'
import { normalizeQuillHtml } from '@/utils/normalizeQuillHtml'

type BCQuillProps = Omit<ReactQuill['props'], 'value'> & { value: string }

const BCQuill = forwardRef<ReactQuill, BCQuillProps>(function BCQuill(
  { value, onChange, ...props },
  ref
) {
  const lastChange = useRef<{ raw: string; normalized: string } | null>(null)
  const handleChange: NonNullable<ReactQuill['props']['onChange']> = (
    html,
    ...args
  ) => {
    const normalized = normalizeQuillHtml(html)
    lastChange.current = { raw: html, normalized }
    onChange?.(normalized, ...args)
  }

  // Echo Quill's own HTML back when the parent accepts the normalized value.
  // Otherwise ReactQuill re-imports equivalent HTML and disrupts the selection.
  const editorValue =
    value === lastChange.current?.normalized ? lastChange.current.raw : value

  return (
    <ReactQuill
      {...props}
      ref={ref}
      value={editorValue}
      onChange={handleChange}
    />
  )
})

export default BCQuill
