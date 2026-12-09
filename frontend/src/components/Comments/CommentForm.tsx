import { useCallback, useEffect, useId, useMemo, useRef, useState } from 'react'
import type { ChangeEvent } from 'react'
import ReactQuill from 'react-quill'
import { GlobalStyles } from '@mui/system'
import Chip from '@mui/material/Chip'
import Alert from '@mui/material/Alert'
import UndoIcon from '@mui/icons-material/Undo'
import ToggleButton from '@mui/material/ToggleButton'
import ToggleButtonGroup from '@mui/material/ToggleButtonGroup'
import LanguageIcon from '@mui/icons-material/Language'
import LockOutlinedIcon from '@mui/icons-material/LockOutlined'
import 'react-quill/dist/quill.snow.css'
import { useTranslation } from 'react-i18next'
import BCBox from '@/components/BCBox'
import BCButton from '@/components/BCButton'
import BCTypography from '@/components/BCTypography'
import BCAlert from '@/components/BCAlert'
import {
  MAX_FILE_SIZE_BYTES,
  COMPLIANCE_REPORT_FILE_TYPES
} from '@/constants/common'
import { validateFile } from '@/utils/fileValidation'
import {
  containsMentionMarkup,
  MENTION_CHIP_STYLE,
  MENTION_COLORS,
  removeMentionMarkup
} from './mentionUtils'
import MentionDropdown from './MentionDropdown'
import CommentUploadDropzone from './CommentUploadDropzone'
import { useMentionEditor } from './useMentionEditor'
import DeletedItems from '@/components/Documents/DeletedItems'
import './quillExtensions'
import { quillAttachIcon } from '@/utils/quillAttachIcon'
import type { MentionableUser } from '@/hooks/useMentionableUsers'

type Visibility = 'Internal' | 'Public'
interface CommentDocument {
  documentId: number
  fileName: string
}
interface CommentFormProps {
  title: string
  placeholder?: string
  commentText?: string
  onSubmit: (comment: string, visibility?: string) => void
  onCancel?: () => void
  isEditing?: boolean
  showAddCommentBtn?: boolean
  onCommentChange?: (value: string) => void
  isSubmitting?: boolean
  showVisibilityToggle?: boolean
  visibility?: string
  onVisibilityChange?: (visibility: string) => void
  visibilityAlign?: 'left' | 'right'
  showTitle?: boolean
  enableAttachments?: boolean
  showUploadDropzone?: boolean
  attachments?: File[]
  onAttachmentsChange?: (files: File[]) => void
  existingAttachments?: CommentDocument[]
  attachmentParentID?: number | string
  onRemoveExistingAttachment?: (documentId: number) => void
  onDownloadAttachment?: (documentId: number, fileName: string) => void
  enableMentions?: boolean
  mentionResults?: { data?: MentionableUser[]; isFetching?: boolean }
  onMentionQueryChange?: (query: string | null) => void
}

// Register a paperclip icon for the custom Quill "attach" toolbar button.
// `react-quill` exposes Quill as a static property of its default export
// (not a separate named export), so access it that way to stay safe across
// bundler CJS/ESM interop. Quill's icon registry is global — register once.
const Quill = ReactQuill.Quill
const quillIcons = Quill.import('ui/icons') as Record<string, string>
quillIcons.attach = quillAttachIcon

const VisibilityToggle = ({
  visibility,
  onVisibilityChange,
  align = 'right',
  marginTop = 0.5
}: {
  visibility: string
  onVisibilityChange?: (value: string) => void
  align?: 'left' | 'right'
  marginTop?: number
}) => {
  const { t } = useTranslation(['internalComment'])
  const isLeft = align === 'left'

  return (
    <BCBox
      sx={{
        display: 'flex',
        alignItems: isLeft ? 'flex-start' : 'flex-end',
        mt: marginTop
      }}
    >
      <ToggleButtonGroup
        exclusive
        size="small"
        value={visibility}
        onChange={(_, value) =>
          value && onVisibilityChange?.(value as Visibility)
        }
        aria-label={t('internalComment:commentVisibility')}
        sx={{
          '& .MuiToggleButton-root': {
            minWidth: 150,
            gap: 0.75,
            py: 1,
            px: 2,
            color: '#003366',
            borderColor: '#b8c5d1',
            fontSize: '1rem',
            fontWeight: 500,
            textTransform: 'none',
            '& .MuiSvgIcon-root': { fontSize: '1.35rem !important' }
          },
          '& .MuiToggleButtonGroup-firstButton': {
            borderTopLeftRadius: '10px !important',
            borderBottomLeftRadius: '10px !important'
          },
          '& .MuiToggleButtonGroup-lastButton': {
            borderTopRightRadius: '10px !important',
            borderBottomRightRadius: '10px !important'
          }
        }}
      >
        <ToggleButton
          value="Internal"
          aria-label={t('internalComment:internalOnly')}
          sx={{
            '&.Mui-selected, &.Mui-selected:hover': {
              color: '#fff !important',
              bgcolor: '#003366',
              '& .MuiSvgIcon-root': { color: '#fff !important' }
            }
          }}
        >
          <LockOutlinedIcon fontSize="small" aria-hidden="true" />
          {t('internalComment:internalOnly')}
        </ToggleButton>
        <ToggleButton
          value="Public"
          aria-label={t('internalComment:public')}
          sx={{
            '&.Mui-selected, &.Mui-selected:hover': {
              color: '#fff !important',
              bgcolor: '#2e7d32',
              '& .MuiSvgIcon-root': { color: '#fff !important' }
            }
          }}
        >
          <LanguageIcon fontSize="small" aria-hidden="true" />
          {t('internalComment:public')}
        </ToggleButton>
      </ToggleButtonGroup>
    </BCBox>
  )
}

const CommentForm = ({
  title,
  placeholder: customPlaceholder,
  commentText = '',
  onSubmit,
  onCancel,
  isEditing = false,
  showAddCommentBtn = true,
  onCommentChange,
  isSubmitting,
  showVisibilityToggle = false,
  visibility = 'Internal',
  onVisibilityChange,
  visibilityAlign = 'right',
  showTitle = true,
  enableAttachments = false,
  showUploadDropzone = false,
  attachments = [],
  onAttachmentsChange,
  existingAttachments = [],
  attachmentParentID,
  onRemoveExistingAttachment,
  onDownloadAttachment,
  enableMentions = false,
  mentionResults = { data: [], isFetching: false },
  onMentionQueryChange = () => {}
}: CommentFormProps) => {
  const { t } = useTranslation(['internalComment'])
  const fileInputRef = useRef<HTMLInputElement>(null)
  const mentionConflictId = `comment-mention-conflict-${useId()}`
  const quillRef = useRef<ReactQuill | null>(null)
  const [attachmentError, setAttachmentError] = useState<string | null>(null)
  // Pre-removal HTML after "Remove mentions", so that choice can be undone.
  const [removedMentionsSnapshot, setRemovedMentionsSnapshot] = useState<
    string | null
  >(null)
  const mentionEditor = useMentionEditor({
    quillRef,
    enabled: enableMentions,
    results: mentionResults,
    onQueryChange: onMentionQueryChange
  })

  const attachmentsEnabled = enableAttachments && !!onAttachmentsChange
  const canAttachFiles =
    attachmentsEnabled && !(showUploadDropzone && isSubmitting)
  const canAttachFilesRef = useRef(canAttachFiles)
  canAttachFilesRef.current = canAttachFiles

  // Public comments can't carry mentions of internal staff. Switching to
  // Public leaves the text untouched and asks the user to resolve it (the
  // backend also strips mentions from Public comments).
  const hasMentionConflict =
    showVisibilityToggle &&
    visibility === 'Public' &&
    containsMentionMarkup(commentText)
  // While Public the toolbar button stays visible but disabled.
  const mentionsPausedByVisibility =
    showVisibilityToggle && visibility === 'Public'

  const handleSubmit = () => {
    if (hasMentionConflict) return
    onSubmit(commentText, visibility)
  }

  const handleAttachClick = useCallback(() => {
    if (!canAttachFilesRef.current) return
    fileInputRef.current?.click()
  }, [])

  const appendAttachments = (selected: File[]) => {
    if (!canAttachFiles || selected.length === 0) {
      return
    }

    const valid: File[] = []
    const errors: string[] = []
    selected.forEach((file) => {
      const result = validateFile(
        file,
        MAX_FILE_SIZE_BYTES,
        COMPLIANCE_REPORT_FILE_TYPES
      )
      if (result.isValid) {
        valid.push(file)
      } else {
        errors.push(`"${file.name}": ${result.errorMessage}`)
      }
    })

    setAttachmentError(errors.length ? errors.join(' ') : null)
    if (valid.length) {
      onAttachmentsChange?.([...attachments, ...valid])
    }
  }

  const handleFilesSelected = (event: ChangeEvent<HTMLInputElement>) => {
    const selected = Array.from(event.target.files || [])
    // Reset the input so selecting the same file again still fires onChange.
    event.target.value = ''
    appendAttachments(selected)
  }

  const handleRemoveStaged = (index: number) => {
    onAttachmentsChange?.(attachments.filter((_, i) => i !== index))
  }

  const handleVisibilityChange = useCallback(
    (newVisibility: string) => {
      if (newVisibility === 'Internal') setRemovedMentionsSnapshot(null)
      onVisibilityChange?.(newVisibility)
    },
    [onVisibilityChange]
  )

  const handleRemoveMentions = useCallback(() => {
    setRemovedMentionsSnapshot(commentText)
    onCommentChange?.(removeMentionMarkup(commentText))
  }, [commentText, onCommentChange])

  const handleKeepInternal = useCallback(() => {
    handleVisibilityChange('Internal')
  }, [handleVisibilityChange])

  const handleUndoRemoveMentions = useCallback(() => {
    if (removedMentionsSnapshot === null) return
    onCommentChange?.(removedMentionsSnapshot)
    setRemovedMentionsSnapshot(null)
    onVisibilityChange?.('Internal')
  }, [removedMentionsSnapshot, onCommentChange, onVisibilityChange])

  const handleEditorChange = (
    content: string,
    _delta: unknown,
    source: string,
    editor: Parameters<typeof mentionEditor.handleEditorChange>[0] & {
      getHTML: () => string
    }
  ) => {
    // A manual edit makes the "Undo" snapshot stale.
    if (source === 'user' && removedMentionsSnapshot !== null) {
      setRemovedMentionsSnapshot(null)
    }
    onCommentChange?.(content)
    mentionEditor.handleEditorChange(editor)
  }

  // ReactQuill treats a modules change as an editor regeneration. Keep this
  // configuration stable and toggle the attachment and mention controls in
  // place instead.
  const quillModules = useMemo(() => {
    return {
      toolbar: {
        container: [
          ['bold', 'italic'],
          [{ list: 'bullet' }, { list: 'ordered' }],
          ['attach'],
          ['mention']
        ],
        handlers: {
          attach: handleAttachClick,
          mention: mentionEditor.handleButtonClick
        }
      },
      keyboard: {
        bindings: { tab: false }
      }
    }
  }, [handleAttachClick, mentionEditor.handleButtonClick])

  const isCommentEmpty = !commentText || commentText.trim() === ''

  const placeholder =
    customPlaceholder ??
    (showVisibilityToggle
      ? visibility === 'Public'
        ? t('internalComment:publicCommentPlaceholder')
        : t('internalComment:internalCommentPlaceholder')
      : undefined)

  // ReactQuill only applies the placeholder when mounting. Update it in place
  // so typing and visibility changes preserve focus, selection and whitespace.
  useEffect(() => {
    const root = quillRef.current?.getEditor?.()?.root
    if (!root) return
    if (placeholder) root.setAttribute('data-placeholder', placeholder)
    else root.removeAttribute('data-placeholder')
  }, [placeholder])

  // Quill renders the toolbar buttons' innerHTML itself, so labels, tooltips
  // and visibility have to be set imperatively once the toolbar DOM exists.
  useEffect(() => {
    const quill = quillRef.current?.getEditor?.()
    const toolbarModule = quill?.getModule?.('toolbar') as
      | { container?: HTMLElement }
      | undefined
    const toolbar = toolbarModule?.container
    if (!toolbar) return

    toolbar.setAttribute('role', 'toolbar')
    toolbar.setAttribute(
      'aria-label',
      t('internalComment:commentFormattingToolbar', {
        defaultValue: 'Comment formatting'
      })
    )

    const controls: Array<[string, string]> = [
      ['.ql-bold', t('internalComment:formatBold', { defaultValue: 'Bold' })],
      [
        '.ql-italic',
        t('internalComment:formatItalic', { defaultValue: 'Italic' })
      ],
      [
        '.ql-list[value="bullet"]',
        t('internalComment:formatBulletedList', {
          defaultValue: 'Bulleted list'
        })
      ],
      [
        '.ql-list[value="ordered"]',
        t('internalComment:formatNumberedList', {
          defaultValue: 'Numbered list'
        })
      ]
    ]
    controls.forEach(([selector, label]) => {
      toolbar
        .querySelectorAll<HTMLButtonElement>(selector)
        .forEach((button) => {
          button.setAttribute('aria-label', label)
          button.setAttribute('title', label)
        })
    })
    toolbar
      .querySelectorAll<HTMLButtonElement>('.ql-attach')
      .forEach((button) => {
        const label = t('internalComment:attachFile', {
          defaultValue: 'Attach file'
        })
        button.setAttribute('aria-label', label)
        button.setAttribute('title', label)
        button.removeAttribute('aria-pressed')
        button.disabled = !canAttachFiles
        button.hidden = !attachmentsEnabled
        // Quill's author stylesheet can override the browser's default [hidden]
        // styling, so set inline display as well to keep it out of view and the
        // accessibility tree while attachments are unavailable.
        button.style.display = attachmentsEnabled ? '' : 'none'
        const group = button.closest<HTMLElement>('.ql-formats')
        if (group) {
          group.hidden = !attachmentsEnabled
          group.style.display = attachmentsEnabled ? '' : 'none'
        }
      })

    // Only the presentation of the mention button changes: hidden when
    // mentions aren't allowed, disabled while the comment is Public.
    const mentionButton =
      toolbar.querySelector<HTMLButtonElement>('.ql-mention')
    if (mentionButton) {
      mentionButton.style.display =
        enableMentions || mentionsPausedByVisibility ? '' : 'none'
      mentionButton.setAttribute('type', 'button')
      if (enableMentions) {
        mentionButton.removeAttribute('aria-disabled')
      } else if (mentionsPausedByVisibility) {
        mentionButton.setAttribute('aria-disabled', 'true')
      }
      if (enableMentions || mentionsPausedByVisibility) {
        const label = enableMentions
          ? t('internalComment:mentionButtonLabel')
          : t('internalComment:mentionButtonDisabledPublic')
        mentionButton.setAttribute('title', label)
        mentionButton.setAttribute('aria-label', label)
      }
    }

    const updatePressedStates = () => {
      toolbar
        .querySelectorAll(
          '.ql-bold, .ql-italic, .ql-list[value="bullet"], .ql-list[value="ordered"]'
        )
        .forEach((button) => {
          button.setAttribute(
            'aria-pressed',
            String(button.classList.contains('ql-active'))
          )
        })
    }

    updatePressedStates()
    // Quill changes ql-active after its editor-change callback has run. Watch
    // the generated controls so aria-pressed always matches the actual state.
    const observer = new MutationObserver(updatePressedStates)
    observer.observe(toolbar, {
      subtree: true,
      attributes: true,
      attributeFilter: ['class']
    })

    return () => observer.disconnect()
  }, [
    t,
    attachmentsEnabled,
    canAttachFiles,
    enableMentions,
    mentionsPausedByVisibility
  ])

  const showVisibilityUnderTitle =
    showVisibilityToggle && visibilityAlign === 'left'

  const editor = (
    <div
      className="comment-editor"
      data-mention-conflict={hasMentionConflict ? 'true' : 'false'}
      style={showUploadDropzone ? { minWidth: 0 } : undefined}
    >
      <ReactQuill
        ref={quillRef}
        value={commentText}
        readOnly={isSubmitting}
        onChange={handleEditorChange}
        onChangeSelection={mentionEditor.handleSelectionChange}
        placeholder={placeholder}
        theme="snow"
        modules={quillModules}
        formats={['bold', 'italic', 'list', 'bullet', 'mention']}
      />
    </div>
  )

  return (
    <>
      <GlobalStyles
        styles={{
          '.ql-editor': {
            minHeight: '75px',
            backgroundColor: '#fff',
            fontSize: '1rem',
            lineHeight: 1.5
          },
          '.ql-toolbar.ql-snow': {
            border: 'none !important',
            borderBottom: '1px solid #ccc !important'
          },
          '.ql-toolbar.ql-snow .ql-mention:not([aria-disabled="true"]).ql-active, .ql-toolbar.ql-snow .ql-mention:not([aria-disabled="true"]):hover':
            {
              color: `${MENTION_COLORS.activeBlue} !important`
            },
          '.ql-toolbar.ql-snow .ql-mention:not([aria-disabled="true"]).ql-active .ql-stroke, .ql-toolbar.ql-snow .ql-mention:not([aria-disabled="true"]):hover .ql-stroke':
            {
              stroke: `${MENTION_COLORS.activeBlue} !important`
            },
          '.ql-toolbar.ql-snow .ql-mention[aria-disabled="true"]': {
            opacity: 0.4,
            cursor: 'not-allowed'
          },
          // Mentions that are blocked by a Public visibility choice: amber +
          // dashed (not colour alone) so they read as "needs attention".
          '[data-mention-conflict="true"] .ql-editor .mention': {
            backgroundColor: '#fff4e5',
            color: '#7a4100',
            outline: '1px dashed #ed6c02'
          },
          '.ql-editor .mention': MENTION_CHIP_STYLE
        }}
      />
      <BCBox sx={{ mb: 1 }}>
        {showTitle && showVisibilityUnderTitle && (
          <BCTypography variant="subtitle2" gutterBottom sx={{ mb: 0.5 }}>
            {title}
          </BCTypography>
        )}
        {showVisibilityUnderTitle && (
          <VisibilityToggle
            visibility={visibility}
            onVisibilityChange={handleVisibilityChange}
            align="left"
            marginTop={0.25}
          />
        )}
      </BCBox>
      {!showVisibilityUnderTitle && (
        <BCBox
          sx={{
            mb: 1,
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'flex-start',
            gap: 2
          }}
        >
          {showTitle && (
            <BCTypography variant="subtitle2" gutterBottom sx={{ mb: 0 }}>
              {title}
            </BCTypography>
          )}
          {showVisibilityToggle && (
            <VisibilityToggle
              visibility={visibility}
              onVisibilityChange={handleVisibilityChange}
              align={visibilityAlign}
            />
          )}
        </BCBox>
      )}
      {showVisibilityToggle && (
        <BCBox
          role="status"
          data-test="comment-visibility-message"
          sx={{
            display: 'flex',
            alignItems: 'center',
            gap: 0.75,
            mb: 1,
            px: 1,
            py: 0.5,
            color: visibility === 'Public' ? '#256428' : '#003366',
            border: '1px solid',
            borderColor: visibility === 'Public' ? '#2e7d32' : '#1769aa',
            bgcolor: visibility === 'Public' ? '#f4fbf4' : '#f4f8fc',
            fontSize: '0.875rem'
          }}
        >
          {visibility === 'Public' ? (
            <LanguageIcon fontSize="small" aria-hidden="true" />
          ) : (
            <LockOutlinedIcon fontSize="small" aria-hidden="true" />
          )}
          <span>
            {visibility === 'Public'
              ? t('internalComment:publicVisibilityMessage')
              : t('internalComment:internalVisibilityMessage')}
          </span>
        </BCBox>
      )}
      {hasMentionConflict && (
        <Alert
          id={mentionConflictId}
          severity="warning"
          sx={{ mb: 1 }}
          data-test="comment-mention-conflict"
        >
          {t('internalComment:mentionsBlocked')}
          <BCBox sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', mt: 1 }}>
            <BCButton
              size="small"
              variant="outlined"
              color="primary"
              onClick={handleKeepInternal}
              data-test="comment-mention-keep-internal"
            >
              {t('internalComment:keepInternal')}
            </BCButton>
            <BCButton
              size="small"
              variant="contained"
              color="primary"
              onClick={handleRemoveMentions}
              data-test="comment-mention-remove"
            >
              {t('internalComment:removeMentions')}
            </BCButton>
          </BCBox>
        </Alert>
      )}
      {!hasMentionConflict && removedMentionsSnapshot !== null && (
        <Alert
          severity="info"
          role="status"
          sx={{ mb: 1 }}
          data-test="comment-mentions-removed-notice"
        >
          {t('internalComment:mentionsConverted')}
          <BCBox sx={{ mt: 1 }}>
            <BCButton
              size="small"
              variant="outlined"
              color="primary"
              startIcon={<UndoIcon />}
              onClick={handleUndoRemoveMentions}
              data-test="comment-mentions-undo"
            >
              {t('internalComment:undo')}
            </BCButton>
          </BCBox>
        </Alert>
      )}
      {showUploadDropzone ? (
        <BCBox
          sx={{
            display: 'grid',
            gridTemplateColumns: {
              xs: 'minmax(0, 1fr)',
              md: attachmentsEnabled ? 'minmax(0, 1fr) 220px' : 'minmax(0, 1fr)'
            },
            gridTemplateAreas: {
              xs: attachmentsEnabled
                ? '"toolbar" "editor" "upload"'
                : '"toolbar" "editor"',
              md: attachmentsEnabled
                ? '"toolbar ." "editor upload"'
                : '"toolbar" "editor"'
            },
            alignItems: 'start',
            columnGap: 2,
            '& > .comment-editor, & > .comment-editor > .quill': {
              display: 'contents'
            },
            '& .ql-toolbar': { gridArea: 'toolbar', minWidth: 0 },
            '& .ql-container': { gridArea: 'editor', minWidth: 0 },
            '& > .comment-upload-dropzone': {
              gridArea: 'upload',
              mt: { xs: 2, md: 0 }
            },
            '& .ql-editor': { minHeight: 120 }
          }}
        >
          {editor}
          {attachmentsEnabled && (
            <CommentUploadDropzone
              onClick={handleAttachClick}
              onFilesSelected={appendAttachments}
              disabled={isSubmitting}
            />
          )}
        </BCBox>
      ) : (
        editor
      )}
      {enableMentions && mentionEditor.mention && (
        <MentionDropdown
          getAnchorRect={mentionEditor.getAnchorRect}
          results={mentionEditor.users}
          isLoading={mentionResults.isFetching}
          activeIndex={mentionEditor.mention.activeIndex}
          onHoverIndex={mentionEditor.setActiveIndex}
          onSelect={mentionEditor.selectMention}
          t={t}
        />
      )}
      {attachmentsEnabled && (
        <BCBox sx={{ mt: 1 }}>
          <input
            type="file"
            disabled={!canAttachFiles}
            aria-label={t('internalComment:attachFile')}
            multiple
            ref={fileInputRef}
            style={{ display: 'none' }}
            accept={COMPLIANCE_REPORT_FILE_TYPES.ACCEPT_STRING}
            onChange={handleFilesSelected}
            data-test="comment-attachment-input"
          />
          {attachmentError && (
            <BCAlert
              role="alert"
              severity="error"
              dismissible
              sx={{ mb: 1 }}
              data-test="comment-attachment-error"
            >
              {attachmentError}
            </BCAlert>
          )}
          {(existingAttachments.length > 0 || attachments.length > 0) && (
            <BCBox
              sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, mb: 0.5 }}
              data-test="comment-attachment-chips"
            >
              {existingAttachments.map((doc) => (
                <Chip
                  key={`existing-${doc.documentId}`}
                  label={doc.fileName}
                  size="small"
                  variant="outlined"
                  onClick={
                    onDownloadAttachment
                      ? () => onDownloadAttachment(doc.documentId, doc.fileName)
                      : undefined
                  }
                  onDelete={
                    onRemoveExistingAttachment
                      ? () => onRemoveExistingAttachment(doc.documentId)
                      : undefined
                  }
                  sx={{ maxWidth: 260 }}
                />
              ))}
              {attachments.map((file, index) => (
                <Chip
                  key={`staged-${index}-${file.name}`}
                  label={file.name}
                  size="small"
                  onDelete={() => handleRemoveStaged(index)}
                  sx={{ maxWidth: 260 }}
                />
              ))}
            </BCBox>
          )}
          {isEditing && attachmentParentID !== undefined && (
            <DeletedItems
              parentType="internal_comment"
              parentID={attachmentParentID}
            />
          )}
        </BCBox>
      )}
      <BCBox sx={{ marginTop: 1 }}>
        {(showAddCommentBtn || isEditing) && (
          <BCButton
            size="small"
            variant="contained"
            color="primary"
            onClick={handleSubmit}
            disabled={isCommentEmpty || isSubmitting || hasMentionConflict}
            aria-describedby={
              hasMentionConflict ? mentionConflictId : undefined
            }
            startIcon={
              !isEditing && showVisibilityToggle ? (
                visibility === 'Public' ? (
                  <LanguageIcon />
                ) : (
                  <LockOutlinedIcon />
                )
              ) : undefined
            }
            sx={{
              marginRight: 1,
              // theme's `.MuiButton-containedSizeSmall svg { fontSize: ... !important }`
              // otherwise beats the icon's own size, hence the extra specificity here
              '&.MuiButton-containedSizeSmall .MuiButton-startIcon svg': {
                fontSize: '1.15rem !important'
              },
              ...(!isEditing &&
                showVisibilityToggle && {
                  bgcolor: visibility === 'Public' ? '#2e7d32' : '#003366',
                  '&:hover': {
                    bgcolor: visibility === 'Public' ? '#256428' : '#00264d'
                  }
                })
            }}
          >
            {isEditing
              ? t('internalComment:saveChanges')
              : showVisibilityToggle
                ? visibility === 'Public'
                  ? t('internalComment:addPublicComment')
                  : t('internalComment:addInternalComment')
                : t('internalComment:addComment')}
          </BCButton>
        )}
        {isEditing && (
          <BCButton
            size="small"
            variant="outlined"
            color="primary"
            onClick={onCancel}
            disabled={isSubmitting}
          >
            {t('internalComment:cancel')}
          </BCButton>
        )}
      </BCBox>
    </>
  )
}

export default CommentForm
