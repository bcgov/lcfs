import { useMemo, useState } from 'react'
import { GlobalStyles } from '@mui/system'
import Avatar from '@mui/material/Avatar'
import Tooltip from '@mui/material/Tooltip'
import Chip from '@mui/material/Chip'
import AppBar from '@mui/material/AppBar'
import Tabs from '@mui/material/Tabs'
import Tab from '@mui/material/Tab'
import InfoOutlinedIcon from '@mui/icons-material/InfoOutlined'
import LanguageIcon from '@mui/icons-material/Language'
import LockOutlinedIcon from '@mui/icons-material/LockOutlined'
import { useTranslation } from 'react-i18next'
import CommentForm from './CommentForm'
import { roles } from '@/constants/roles'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import BCBox from '@/components/BCBox'
import BCTypography from '@/components/BCTypography'
import BCModal from '@/components/BCModal'
import CommentActionButton from './CommentActionButton'
import CommentAttachments from './CommentAttachments'
import { sanitizeCommentHtml } from '@/utils/sanitizeCommentHtml'
import { MENTION_CHIP_STYLE } from './mentionUtils'
import type { MentionableUser } from '@/hooks/useMentionableUsers'

type Visibility = string
type AddCommentArgs = [commentText: string, visibility?: string]
interface CommentRecord {
  internalCommentId: number | string
  comment: string
  fullName?: string | null
  createDate?: string | null
  createUser?: string | null
  updateDate?: string | null
  updateUser?: string | null
  updateFullName?: string | null
  visibility?: Visibility | null
  documents?: Array<{
    documentId: number
    fileName: string
    displayName?: string | null
    createUser?: string | null
    createDate?: string | null
  }>
  isOptimistic?: boolean
  [key: string]: unknown
}
interface CommentListProps {
  comments: CommentRecord[]
  onAddComment: (...args: AddCommentArgs) => Promise<void> | void
  onEditComment: (
    id: number | string,
    text: string,
    visibility: Visibility,
    changes: { newFiles: File[]; removedDocumentIds: Array<number | string> }
  ) => Promise<void> | void
  onCancelEdit?: (id: number | string) => void
  onDeleteComment?: (id: number | string) => Promise<unknown> | void
  isDeletingComment?: boolean
  showTitle?: boolean
  placeholder?: string
  canCreateComment?: boolean
  readOnly?: boolean
  showAddCommentBtn?: boolean
  isAddingComment?: boolean
  isEditingComment?: boolean
  commentInput?: string
  onCommentInputChange?: (value: string) => void
  commentMode?: 'internal-only' | 'dual'
  visibility?: string
  onVisibilityChange?: (value: string) => void
  allowInternalVisibility?: boolean
  enableAttachments?: boolean
  showUploadDropzone?: boolean
  attachments?: File[]
  onAttachmentsChange?: (files: File[]) => void
  onDownloadAttachment?: (
    commentId: number | string,
    documentId: number,
    fileName: string
  ) => Promise<void> | void
  sortOrder?: 'asc' | 'desc'
  enableSorting?: boolean
  onSortOrderChange?: (order: 'asc' | 'desc') => void
  mentionResults?: { data?: MentionableUser[]; isFetching?: boolean }
  onMentionQueryChange?: (query: string | null) => void
}

const CommentList = ({
  comments,
  onAddComment,
  onEditComment,
  onCancelEdit,
  onDeleteComment,
  isDeletingComment = false,
  showTitle = true,
  placeholder,
  canCreateComment,
  readOnly = false,
  showAddCommentBtn = true,
  isAddingComment,
  isEditingComment,
  commentInput,
  onCommentInputChange,
  commentMode = 'internal-only',
  visibility = 'Internal',
  onVisibilityChange,
  allowInternalVisibility = true,
  enableAttachments = false,
  showUploadDropzone = false,
  attachments = [],
  onAttachmentsChange,
  onDownloadAttachment,
  sortOrder = 'desc',
  enableSorting = true,
  onSortOrderChange,
  mentionResults = { data: [], isFetching: false },
  onMentionQueryChange = () => {}
}: CommentListProps) => {
  const { t } = useTranslation(['internalComment'])
  const { data: currentUser, hasAnyRole } = useCurrentUser()
  const [editCommentId, setEditCommentId] = useState<number | string | null>(
    null
  )
  const [editCommentText, setEditCommentText] = useState('')
  const [editVisibility, setEditVisibility] = useState<Visibility>('Internal')
  const [editOriginalVisibility, setEditOriginalVisibility] =
    useState<Visibility>('Internal')
  const [commentFilter, setCommentFilter] = useState('all')
  // Attachment changes staged while editing a comment.
  const [editNewFiles, setEditNewFiles] = useState<File[]>([])
  const [editRemovedDocIds, setEditRemovedDocIds] = useState<
    Array<number | string>
  >([])
  const [deleteCommentId, setDeleteCommentId] = useState<
    number | string | null
  >(null)

  const isGov = hasAnyRole(
    roles.analyst,
    roles.director,
    roles.compliance_manager,
    roles.government
  )
  // Administrators may edit any comment regardless of authorship.
  const isAdmin = hasAnyRole(roles.administrator)
  const isDualMode = commentMode === 'dual'

  const startEditing = (
    id: number | string,
    text: string,
    visibilityValue: Visibility = 'Internal'
  ) => {
    if (editCommentId !== null) onCancelEdit?.(editCommentId)
    setEditCommentId(id)
    setEditCommentText(text)
    setEditVisibility(visibilityValue)
    setEditOriginalVisibility(visibilityValue)
    setEditNewFiles([])
    setEditRemovedDocIds([])
  }

  const stopEditing = () => {
    if (editCommentId !== null) onCancelEdit?.(editCommentId)
    setEditCommentId(null)
    setEditCommentText('')
    setEditVisibility('Internal')
    setEditOriginalVisibility('Internal')
    setEditNewFiles([])
    setEditRemovedDocIds([])
  }

  const submitEdit = async () => {
    if (editCommentId === null) return
    const performEdit = async () => {
      try {
        await onEditComment(editCommentId, editCommentText, editVisibility, {
          newFiles: editNewFiles,
          removedDocumentIds: editRemovedDocIds
        })
        stopEditing()
      } catch {
        // Keep the editor and staged files available for retry.
      }
    }

    if (
      isDualMode &&
      isGov &&
      editVisibility === 'Public' &&
      editOriginalVisibility !== 'Public'
    ) {
      setPendingPublicAction(() => performEdit)
      return
    }
    await performEdit()
  }
  const handleEditCommentChange = (value: string) => {
    setEditCommentText(value)
  }
  // Matches the organization Comment Log format, e.g. "September 24, 2026 at 2:15 PM".
  const formatDate = (dateString: string | null | undefined) => {
    const options: Intl.DateTimeFormatOptions = {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
      hour12: true
    }
    const date = dateString === null ? new Date(0) : new Date(dateString ?? '')
    return date.toLocaleDateString(undefined, options)
  }

  const CommentTimestamp = ({
    createDate,
    updateDate,
    updateFullName,
    updateUser,
    createUser
  }: {
    createDate?: string | null
    updateDate?: string | null
    updateFullName?: string | null
    updateUser?: string | null
    createUser?: string | null
  }) => {
    const isEdited = updateDate && createDate !== updateDate
    const editorName = updateFullName || updateUser
    // Only show editor when different from author (e.g. admin correction).
    const showEditor =
      isEdited && editorName && updateUser && updateUser !== createUser
    const editedLabel = showEditor
      ? t('internalComment:editedBy', { name: editorName })
      : t('internalComment:edited')
    const tooltipLabel = `Edited ${formatDate(updateDate)}`
    return (
      <span>
        {formatDate(createDate)}
        {isEdited && (
          <>
            <span>&nbsp;-&nbsp;</span>
            <span style={{ color: 'red' }} data-test="comment-edited-indicator">
              {editedLabel}
            </span>
            {/* Focusable so keyboard users can open the tooltip; the Tooltip
                names this span with tooltipLabel for screen readers. */}
            <Tooltip title={tooltipLabel} arrow>
              <span role="img" tabIndex={0} style={{ marginLeft: '4px' }}>
                <InfoOutlinedIcon
                  fontSize="medium"
                  sx={{
                    marginLeft: '1px',
                    verticalAlign: 'text-top',
                    transform: 'scale(0.8)'
                  }}
                />
              </span>
            </Tooltip>
          </>
        )}
      </span>
    )
  }

  const getInitials = (name?: string | null) => {
    if (!name) {
      return ''
    }
    const names = name.split(' ')
    const initials = names.map((n) => n[0]).join('')
    return initials.toUpperCase()
  }

  // Determine the form title
  const getFormTitle = () => {
    if (isDualMode) {
      if (!isGov) {
        // Non-gov views already have organization context around this section.
        return t('internalComment:addComment')
      }
      return visibility === 'Public'
        ? t('internalComment:newPublicComment')
        : t('internalComment:newInternalComment')
    }
    // Internal-only mode or internal visibility in dual mode
    if (hasAnyRole(roles.analyst) || hasAnyRole(roles.compliance_manager)) {
      return t('internalComment:commentToDirector')
    }
    if (hasAnyRole(roles.director)) {
      return t('internalComment:commentToAnalyst')
    }
    return t('internalComment:addComment')
  }

  // Determine if the current user can add comments
  const canAddComment =
    canCreateComment ??
    (isDualMode ||
      hasAnyRole(roles.analyst, roles.director, roles.compliance_manager))

  // Show visibility toggle only for gov users in dual mode
  const showVisibilityToggle = isDualMode && isGov && allowInternalVisibility
  const showCommentTabs = isDualMode && isGov
  const showSortTabs = enableSorting && (isDualMode || !!onDeleteComment)

  const filteredComments = useMemo(() => {
    if (!showCommentTabs || commentFilter === 'all') {
      return comments
    }

    return comments.filter((comment) => {
      const commentVisibility =
        comment.visibility === 'Public' ? 'public' : 'internal'
      return commentVisibility === commentFilter
    })
  }, [comments, commentFilter, showCommentTabs])

  const performAddComment = async (...args: AddCommentArgs) => {
    await onAddComment(...args)
    if (showCommentTabs && commentFilter !== 'all') {
      setCommentFilter('all')
    }
    if (sortOrder !== 'desc') {
      onSortOrderChange?.('desc')
    }
  }

  const [pendingPublicAction, setPendingPublicAction] = useState<
    (() => Promise<void>) | null
  >(null)

  const handleAddComment = async (...args: AddCommentArgs) => {
    if (isDualMode && isGov && visibility === 'Public') {
      setPendingPublicAction(() => () => performAddComment(...args))
      return
    }
    try {
      await performAddComment(...args)
    } catch {
      // Mutation errors are displayed by the parent; preserve the draft.
    }
  }

  const confirmPendingPublicAction = async () => {
    const action = pendingPublicAction
    setPendingPublicAction(null)
    try {
      await action?.()
    } catch {
      // Mutation errors are displayed by the parent; preserve the draft.
    }
  }

  const cancelPendingPublicAction = () => setPendingPublicAction(null)

  return (
    <>
      <GlobalStyles
        styles={{
          '.comment-content': {
            fontSize: '1rem'
          },
          '.comment-content ul, .comment-content ol': {
            paddingLeft: '35px',
            marginTop: '0'
          },
          '.comment-content li': {
            lineHeight: '1.6'
          },
          '.comment-content .mention': MENTION_CHIP_STYLE
        }}
      />
      <BCBox variant="bordered" borderRadius="sm" mt={1} mb={1}>
        {(showSortTabs || showCommentTabs) && (
          <BCBox
            sx={{
              backgroundColor: '#fff',
              p: 2,
              pb: 1,
              display: 'grid',
              gridTemplateColumns: {
                xs: '1fr',
                md: showCommentTabs
                  ? 'minmax(0, 700px) minmax(290px, 340px) 1fr'
                  : 'minmax(290px, 340px) 1fr'
              },
              alignItems: 'center',
              gap: 2
            }}
          >
            {showCommentTabs && (
              <AppBar
                position="static"
                sx={{
                  boxShadow: 'none',
                  border: 'none',
                  mb: 0,
                  minWidth: 0,
                  width: '100%'
                }}
              >
                <Tabs
                  value={commentFilter}
                  onChange={(_, value) => setCommentFilter(value)}
                  aria-label={t('internalComment:commentFilterTabs')}
                  data-test="comment-filter-tabs"
                  sx={{
                    background: 'rgb(0, 0, 0, 0.08)',
                    width: '100%',
                    '& .MuiTab-root': {
                      flex: 1,
                      minWidth: 0,
                      px: { xs: 1, md: 1.5 }
                    }
                  }}
                >
                  <Tab
                    value="internal"
                    label={t('internalComment:internalComments')}
                    data-test="comment-filter-internal"
                  />
                  <Tab
                    value="public"
                    label={t('internalComment:publicComments')}
                    data-test="comment-filter-public"
                  />
                  <Tab
                    value="all"
                    label={t('internalComment:allComments')}
                    data-test="comment-filter-all"
                  />
                </Tabs>
              </AppBar>
            )}
            {showSortTabs && (
              <AppBar
                position="static"
                sx={{
                  boxShadow: 'none',
                  border: 'none',
                  mb: 0,
                  minWidth: 0,
                  width: { xs: '100%', md: 'auto' }
                }}
              >
                <Tabs
                  value={sortOrder}
                  onChange={(_, value) => value && onSortOrderChange?.(value)}
                  aria-label={t('internalComment:sortCommentsLabel')}
                  data-test="comment-sort-toggle"
                  sx={{
                    background: 'rgb(0, 0, 0, 0.08)',
                    width: { xs: '100%', md: 'auto' },
                    '& .MuiTab-root': {
                      minWidth: { xs: 0, md: 145 },
                      px: { xs: 1, md: 2 }
                    }
                  }}
                >
                  <Tab
                    value="desc"
                    label={t('internalComment:sortNewestFirst')}
                    data-test="comment-sort-newest"
                  />
                  <Tab
                    value="asc"
                    label={t('internalComment:sortOldestFirst')}
                    data-test="comment-sort-oldest"
                  />
                </Tabs>
              </AppBar>
            )}
          </BCBox>
        )}
        {filteredComments.map((comment, index) => (
          <BCBox
            key={comment.internalCommentId}
            sx={{
              display: 'flex',
              alignItems: 'flex-start',
              px: 2,
              pt: 1,
              pb: 0
            }}
          >
            <BCBox
              sx={{
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                alignSelf: 'stretch',
                marginRight: 2
              }}
            >
              <Tooltip title={comment.fullName} arrow>
                <Avatar
                  sx={{
                    width: 32,
                    height: 32,
                    fontSize: '0.75rem',
                    fontWeight: 'bold',
                    bgcolor:
                      isDualMode && isGov
                        ? comment.visibility === 'Public'
                          ? '#2e7d32'
                          : '#003366'
                        : '#606060'
                  }}
                  aria-label={`Comment by ${comment.fullName}`}
                  role="img"
                >
                  {getInitials(comment.fullName)}
                </Avatar>
              </Tooltip>
              {index < filteredComments.length - 1 && (
                <BCBox
                  data-test="comment-avatar-connector"
                  sx={{
                    flex: 1,
                    width: '2px',
                    minHeight: 8,
                    mt: 1,
                    mb: 0,
                    bgcolor: '#c9c9c9'
                  }}
                />
              )}
            </BCBox>
            <BCBox
              data-test="comment-card"
              component="article"
              aria-label={`Comment by ${comment.fullName || comment.createUser}`}
              data-visibility={comment.visibility || 'Internal'}
              sx={{
                marginRight: 1,
                padding: isDualMode && isGov ? 2 : 1,
                paddingLeft: isDualMode && isGov ? 2 : 0,
                border: isDualMode && isGov ? '2px solid' : 'none',
                borderColor:
                  isDualMode && isGov
                    ? comment.visibility === 'Public'
                      ? '#2e7d32'
                      : '#1769aa'
                    : 'transparent',
                borderBottom:
                  isDualMode && isGov ? undefined : '1px solid #666666',
                borderRadius: isDualMode && isGov ? 2 : 0,
                backgroundColor:
                  isDualMode && isGov
                    ? comment.visibility === 'Public'
                      ? '#fbfefb'
                      : '#fbfdff'
                    : 'transparent',
                width: '100%'
              }}
            >
              {editCommentId === comment.internalCommentId ? (
                <>
                  {isAdmin &&
                    comment.createUser &&
                    comment.createUser !== currentUser?.keycloakUsername && (
                      <BCTypography
                        variant="subtitle2"
                        sx={{ mb: 0.5, color: '#a12622' }}
                        data-test="admin-edit-notice"
                      >
                        {t('internalComment:editingOthersComment', {
                          name: comment.fullName || comment.createUser
                        })}
                      </BCTypography>
                    )}
                  <CommentForm
                    title={t('internalComment:editComment')}
                    commentText={editCommentText}
                    onSubmit={submitEdit}
                    onCancel={stopEditing}
                    onCommentChange={handleEditCommentChange}
                    isEditing={true}
                    isSubmitting={isEditingComment}
                    showAddCommentBtn={true}
                    enableMentions={
                      isGov &&
                      (!showVisibilityToggle || editVisibility === 'Internal')
                    }
                    mentionResults={mentionResults}
                    onMentionQueryChange={onMentionQueryChange}
                    showVisibilityToggle={showVisibilityToggle}
                    visibility={editVisibility}
                    onVisibilityChange={setEditVisibility}
                    visibilityAlign="right"
                    enableAttachments={enableAttachments}
                    showUploadDropzone={showUploadDropzone}
                    attachments={editNewFiles}
                    onAttachmentsChange={setEditNewFiles}
                    existingAttachments={(comment.documents || []).filter(
                      (doc) => !editRemovedDocIds.includes(doc.documentId)
                    )}
                    attachmentParentID={comment.internalCommentId}
                    onRemoveExistingAttachment={(documentId) =>
                      setEditRemovedDocIds((ids) => [...ids, documentId])
                    }
                    onDownloadAttachment={(documentId, fileName) =>
                      onDownloadAttachment?.(
                        comment.internalCommentId,
                        documentId,
                        fileName
                      )
                    }
                  />
                </>
              ) : (
                <BCBox>
                  <BCBox
                    sx={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      flexWrap: 'wrap',
                      gap: 1
                    }}
                  >
                    <BCBox
                      sx={{
                        display: 'flex',
                        alignItems: 'center',
                        flexWrap: 'wrap',
                        gap: 1
                      }}
                    >
                      <BCTypography
                        variant="body2"
                        color="text"
                        component="span"
                      >
                        <strong>
                          {comment.fullName || comment.createUser}
                        </strong>{' '}
                        <CommentTimestamp
                          createDate={comment.createDate}
                          updateDate={comment.updateDate}
                          updateUser={comment.updateUser}
                          updateFullName={comment.updateFullName}
                          createUser={comment.createUser}
                        />
                      </BCTypography>
                      {!readOnly &&
                        (currentUser?.keycloakUsername === comment.createUser ||
                          isAdmin) && (
                          <CommentActionButton
                            disabled={
                              isEditingComment ||
                              isDeletingComment ||
                              comment.isOptimistic
                            }
                            onClick={() =>
                              startEditing(
                                comment.internalCommentId,
                                comment.comment,
                                comment.visibility || 'Internal'
                              )
                            }
                            aria-label={t('internalComment:edit')}
                            data-test="comment-edit-link"
                          >
                            {t('internalComment:edit')}
                          </CommentActionButton>
                        )}
                      {onDeleteComment &&
                        isGov &&
                        (currentUser?.keycloakUsername === comment.createUser ||
                          isAdmin) && (
                          <CommentActionButton
                            color="error"
                            onClick={() =>
                              setDeleteCommentId(comment.internalCommentId)
                            }
                            disabled={
                              isDeletingComment ||
                              isEditingComment ||
                              comment.isOptimistic
                            }
                          >
                            {t('internalComment:deleteComment')}
                          </CommentActionButton>
                        )}
                    </BCBox>
                    <BCBox
                      sx={{ display: 'flex', alignItems: 'center', gap: 1 }}
                    >
                      {isDualMode && isGov && comment.visibility && (
                        <Chip
                          icon={
                            comment.visibility === 'Public' ? (
                              <LanguageIcon />
                            ) : (
                              <LockOutlinedIcon />
                            )
                          }
                          label={
                            comment.visibility === 'Public'
                              ? t('internalComment:public')
                              : t('internalComment:internal')
                          }
                          size="small"
                          sx={{
                            color: '#fff',
                            bgcolor:
                              comment.visibility === 'Public'
                                ? '#187a11'
                                : '#063267',
                            minWidth: 100,
                            height: 30,
                            borderRadius: '6px',
                            '& .MuiChip-label': {
                              fontSize: '0.95rem',
                              fontWeight: 400,
                              px: 1.25
                            },
                            '& .MuiChip-icon': {
                              color: '#fff',
                              fontSize: '1.15rem'
                            }
                          }}
                        />
                      )}
                    </BCBox>
                  </BCBox>

                  <div
                    className="comment-content"
                    dangerouslySetInnerHTML={{
                      __html: sanitizeCommentHtml(comment.comment)
                    }}
                  />
                  {(comment.documents || []).length > 0 && (
                    <CommentAttachments
                      commentId={comment.internalCommentId}
                      documents={comment.documents || []}
                      onDownload={
                        onDownloadAttachment
                          ? (documentId, fileName) =>
                              onDownloadAttachment(
                                comment.internalCommentId,
                                documentId,
                                fileName
                              )
                          : undefined
                      }
                    />
                  )}
                </BCBox>
              )}
            </BCBox>
          </BCBox>
        ))}
        {canAddComment && (
          <BCBox sx={{ backgroundColor: '#fff' }} p={2}>
            <CommentForm
              title={getFormTitle()}
              showTitle={showTitle}
              placeholder={placeholder}
              onSubmit={handleAddComment}
              showAddCommentBtn={showAddCommentBtn}
              commentText={commentInput || ''}
              onCommentChange={onCommentInputChange}
              isSubmitting={isAddingComment}
              isEditing={false}
              enableMentions={
                isGov && (!showVisibilityToggle || visibility === 'Internal')
              }
              mentionResults={mentionResults}
              onMentionQueryChange={onMentionQueryChange}
              showVisibilityToggle={showVisibilityToggle}
              visibility={visibility}
              onVisibilityChange={onVisibilityChange}
              visibilityAlign="right"
              enableAttachments={enableAttachments}
              showUploadDropzone={showUploadDropzone}
              attachments={attachments}
              onAttachmentsChange={onAttachmentsChange}
            />
          </BCBox>
        )}
      </BCBox>
      {deleteCommentId !== null && (
        <BCModal
          open
          onClose={() => !isDeletingComment && setDeleteCommentId(null)}
          data={{
            title: t('internalComment:deleteComment'),
            content: t('internalComment:deleteCommentConfirm'),
            primaryButtonText: t('internalComment:deleteComment'),
            primaryButtonAction: async () => {
              if (isDeletingComment) return
              try {
                await onDeleteComment?.(deleteCommentId)
              } catch {
                // The parent displays the mutation error after the dialog closes.
              } finally {
                setDeleteCommentId(null)
              }
            },
            secondaryButtonText: t('internalComment:cancel'),
            secondaryButtonAction: () =>
              !isDeletingComment && setDeleteCommentId(null)
          }}
        />
      )}
      {pendingPublicAction && (
        <BCModal
          open={!!pendingPublicAction}
          onClose={cancelPendingPublicAction}
          data={{
            title: t('internalComment:publicCommentConfirmTitle'),
            content: (
              <BCTypography variant="body2" color="text">
                {t('internalComment:publicCommentConfirmText')}
              </BCTypography>
            ),
            primaryButtonText: t('internalComment:postComment'),
            primaryButtonAction: confirmPendingPublicAction,
            secondaryButtonText: t('internalComment:cancel'),
            secondaryButtonAction: cancelPendingPublicAction
          }}
        />
      )}
    </>
  )
}

export default CommentList
