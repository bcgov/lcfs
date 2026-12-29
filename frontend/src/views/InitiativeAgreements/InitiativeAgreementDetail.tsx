import { useEffect, useRef, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { useNavigate, useParams } from 'react-router-dom'
import type { AlertColor } from '@mui/material/Alert'
import type { ReactNode } from 'react'
import Divider from '@mui/material/Divider'
import Paper from '@mui/material/Paper'
import Stack from '@mui/material/Stack'
import Grid2 from '@mui/material/Grid2'

import BCAlert, { FloatingAlert } from '@/components/BCAlert'
import type { FloatingAlertHandle } from '@/components/BCAlert/FloatingAlert'
import BCBox from '@/components/BCBox'
import InitiativeAgreementTabs from './components/InitiativeAgreementTabs'
import BCTypography from '@/components/BCTypography'
import BCWidgetCard from '@/components/BCWidgetCard/BCWidgetCard'
import { WidgetEditButton } from '@/components/BCWidgetCard/WidgetEditButton'
import Loading from '@/components/Loading'
import { Role } from '@/components/Role'
import DocumentUploadDialog from '@/components/Documents/DocumentUploadDialog'
import Comments from '@/components/Comments'
import { SupportingDocumentSummary } from '@/views/SupportingDocuments/SupportingDocumentSummary'
import { roles } from '@/constants/roles'
import { useDocuments } from '@/hooks/useDocuments'
import BCButton from '@/components/BCButton'
import { ROUTES, buildPath } from '@/routes/routes'
import { constructAddress } from '@/utils/constructAddress'
import { dateFormatter } from '@/utils/formatters'
import withRole from '@/utils/withRole'

import { useCurrentUser } from '@/hooks/useCurrentUser'
import {
  useGetInitiativeAgreement,
  useInitiativeAgreementDocumentRestoreTargets
} from '@/hooks/useInitiativeAgreements'
import { useInitiativeAgreementPageStore } from '@/stores/useInitiativeAgreementPageStore'
import { DesignatedActionsGrid } from './components/DesignatedActionsGrid'
import { DirectorReviewList } from './components/DirectorReviewList'
import { AddDesignatedAction } from './components/AddDesignatedAction'
import { AgreementEditForm } from './components/AgreementEditForm'
import { DeletedItems } from '@/components/Documents/DeletedItems'
import { NotesAccordion } from './components/NotesAccordion'
import { DocumentTree } from './components/DocumentTree'
import { PackageLockNotice } from './components/PackageLockNotice'
import { ClosePackageActions } from './components/ClosePackageActions'
import { SetUnderwayButton } from './components/SetUnderwayButton'
import { isPackageClosed } from './submissionStatus'
import {
  ChangeOrderPanel,
  StartChangeOrderButton
} from './components/ChangeOrderPanel'
import { ChangeOrderHistory } from './components/ChangeOrderHistory'
import { PackageHistory } from './components/PackageHistory'
import { ChangeOrderStateChip } from './components/ChangeOrderStateChip'
import { VersionHistoryButton } from './components/RecordVersions'
import type {
  InitiativeAgreementProfile,
  InitiativeAgreementRestoreTarget
} from '@/hooks/useInitiativeAgreements'

// The shared document machinery keys on this string for initiative agreements.
const PARENT_TYPE = 'initiativeAgreement'

// The roles that organize folders; everyone else on this page is a proponent.
const DOCUMENT_MANAGER_ROLES = [
  roles.ia_analyst,
  roles.ia_manager,
  roles.director
]

const LabelValue = ({ label, value }: { label: string; value?: ReactNode }) => (
  <BCTypography variant="body4">
    <strong>{label}</strong> {value || '—'}
  </BCTypography>
)

const DeletedActionRestoreBins = ({
  initiativeAgreementId
}: {
  initiativeAgreementId: string
}) => {
  const { t } = useTranslation(['initiativeAgreement'])
  const { data: targets = [], isError } =
    useInitiativeAgreementDocumentRestoreTargets(initiativeAgreementId)

  if (isError) {
    return (
      <BCAlert severity="error" data-test="document-restore-targets-error">
        {t('initiativeAgreement:detail.documentRestoreTargetsError')}
      </BCAlert>
    )
  }

  return targets.map((target: InitiativeAgreementRestoreTarget) => (
    <DeletedItems
      key={target.designatedActionId}
      parentType="designatedAction"
      parentID={target.designatedActionId}
      heading={t('initiativeAgreement:detail.actionDeletedItems', {
        actionNumber: target.actionNumber
      })}
    />
  ))
}

const InitiativeAgreementDetailBase = () => {
  const { t } = useTranslation(['common', 'initiativeAgreement'])
  const { initiativeAgreementId = '' } = useParams()
  const navigate = useNavigate()
  const [uploadOpen, setUploadOpen] = useState(false)
  const [isEditing, setIsEditing] = useState(false)
  const alertRef = useRef<FloatingAlertHandle | null>(null)

  const {
    data: agreement,
    isLoading,
    isError,
    error
  } = useGetInitiativeAgreement(initiativeAgreementId)

  // IDIR staff get the same folder tree and bin as a designated action
  // (#5337). Folder organization is IDIR-only, so a proponent keeps the
  // flat list until the BCeID story; it already leaves out binned files.
  const { hasAnyRole } = useCurrentUser()
  const managesDocuments = hasAnyRole?.(...DOCUMENT_MANAGER_ROLES) ?? false
  const { data: documents } = useDocuments(PARENT_TYPE, initiativeAgreementId, {
    enabled: !managesDocuments
  })
  // Only the tree offers upload, so only the tree needs refreshing after.
  const queryClient = useQueryClient()
  const refreshTree = () =>
    queryClient.invalidateQueries({
      queryKey: ['document-tree', PARENT_TYPE, String(initiativeAgreementId)]
    })

  // Surface the agreement code in the breadcrumb while this page is open.
  const setAgreementCrumb = useInitiativeAgreementPageStore(
    (state) => state.setAgreementCrumb
  )
  useEffect(() => {
    setAgreementCrumb(
      agreement
        ? agreement.iaCode || `IA${agreement.initiativeAgreementId}`
        : null
    )
    return () => setAgreementCrumb(null)
  }, [agreement, setAgreementCrumb])

  if (isLoading) {
    return <Loading message={t('initiativeAgreement:loadingText')} />
  }

  if (isError || !agreement) {
    return (
      <BCBox>
        <BCAlert data-test="alert-box" severity="error">
          {error?.message || t('initiativeAgreement:detail.loadFailMsg')}
        </BCAlert>
      </BCBox>
    )
  }

  // An agreement can be saved before its organization is known (#5186).
  const organization: NonNullable<InitiativeAgreementProfile['organization']> =
    agreement.organization ?? {
      name: t('initiativeAgreement:detail.noOrganization')
    }
  const address = organization.orgAddress
    ? constructAddress(organization.orgAddress)
    : null
  // The wireframe's reference number is the agreement's own identifier.
  const referenceNumber = `IA${agreement.initiativeAgreementId}`
  // Once Underway the package is read-only (#5554): every control that
  // would change it goes. The API says so, and enforces it too. A change
  // order draft opens it again (#5555), and the Director may edit too.
  const packageEditable = agreement.packageEditable === true
  // Edits are offered when the package is open and the API says the
  // caller's role may make them (#5552): analysts and managers, and the
  // Director in a Draft or a change order draft.
  const canEditPackage = packageEditable && agreement.canEditPackage === true
  // IDIR only: the API leaves an organization the accepted package (#5555).
  const inChangeOrder = Boolean(agreement.changeOrder)
  const notify = (severity: AlertColor, message: string) =>
    alertRef.current?.triggerAlert({ severity, message })

  return (
    <BCBox>
      <InitiativeAgreementTabs />
      <FloatingAlert ref={alertRef} data-test="agreement-alert" />
      <BCTypography
        variant="h5"
        color="primary"
        data-test="initiative-agreement-detail-title"
      >
        {t('initiativeAgreement:detail.title')}
        {agreement.iaCode ? ` - ${agreement.iaCode}` : ''}
      </BCTypography>
      <Divider sx={{ mt: 2, mb: 3 }} />

      {!packageEditable && (
        <Role roles={DOCUMENT_MANAGER_ROLES}>
          <PackageLockNotice
            status={agreement.lifecycleStatus?.status}
            // The IDIR roles that may start a change order get its button
            // here (#5555). A BCeID-initiated change order can add its own
            // action here later.
            action={
              agreement.changeOrderActions?.includes('start') ? (
                <StartChangeOrderButton
                  agreement={agreement}
                  onNotify={notify}
                />
              ) : null
            }
          />
        </Role>
      )}
      <ChangeOrderPanel agreement={agreement} onNotify={notify} />

      <BCWidgetCard
        title={t('initiativeAgreement:detail.agreementHeader')}
        color="nav"
        data-test="initiative-agreement-header-section"
        headerAction={
          !isEditing &&
          canEditPackage && (
            <WidgetEditButton
              type="button"
              data-test="edit-agreement"
              onClick={() => setIsEditing(true)}
            >
              {t('initiativeAgreement:edit.button')}
            </WidgetEditButton>
          )
        }
        content={
          <BCBox p={1}>
            {isEditing ? (
              <AgreementEditForm
                agreement={agreement}
                onCancel={() => setIsEditing(false)}
                onSaved={(code) => {
                  setIsEditing(false)
                  alertRef.current?.triggerAlert({
                    severity: 'success',
                    message: t('initiativeAgreement:edit.success', { code })
                  })
                }}
              />
            ) : (
              <>
                <Grid2 container spacing={3}>
                  <Grid2 size={{ xs: 12, md: 6 }}>
                    <Stack spacing={0.5}>
                      <BCBox
                        sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}
                      >
                        <BCTypography variant="h6" color="primary">
                          {organization.name}
                        </BCTypography>
                        {agreement.lifecycleStatus?.status && (
                          <BCBox
                            component="span"
                            data-test="agreement-status-chip"
                            sx={{
                              px: 1.5,
                              py: 0.25,
                              borderRadius: 4,
                              // success.contrastText is computed against
                              // success.main, so pairing it with the lighter
                              // shade gives 3.27:1 and fails AA.
                              bgcolor: inChangeOrder
                                ? 'warning.main'
                                : 'success.main',
                              color: inChangeOrder
                                ? 'warning.contrastText'
                                : 'success.contrastText',
                              fontSize: '0.8rem'
                            }}
                          >
                            {agreement.lifecycleStatus.status}
                          </BCBox>
                        )}
                        <ChangeOrderStateChip
                          state={agreement.changeOrderState}
                        />
                      </BCBox>
                      {address && (
                        <BCTypography variant="body4">{address}</BCTypography>
                      )}
                      {organization.phone && (
                        <BCTypography variant="body4">
                          {organization.phone}
                        </BCTypography>
                      )}
                      {organization.email && (
                        <BCTypography variant="body4">
                          {organization.email}
                        </BCTypography>
                      )}
                    </Stack>
                  </Grid2>

                  <Grid2 size={{ xs: 12, md: 6 }}>
                    <Stack spacing={0.5}>
                      <LabelValue
                        label={t('initiativeAgreement:detail.referenceNumber')}
                        value={referenceNumber}
                      />
                      <LabelValue
                        label={t(
                          'initiativeAgreement:detail.initiativeAgreementCode'
                        )}
                        value={agreement.iaCode}
                      />
                      <LabelValue
                        label={t('initiativeAgreement:detail.startDate')}
                        value={dateFormatter({
                          value: agreement.agreementStartDate
                        })}
                      />
                      <LabelValue
                        label={t('initiativeAgreement:detail.endDate')}
                        value={dateFormatter({
                          value: agreement.agreementEndDate
                        })}
                      />
                      <LabelValue
                        label={t('initiativeAgreement:detail.projectLocation')}
                        value={agreement.projectLocation}
                      />
                      <Role
                        roles={[
                          roles.ia_analyst,
                          roles.ia_manager,
                          roles.director
                        ]}
                      >
                        <BCBox>
                          <VersionHistoryButton
                            recordType="agreement"
                            recordId={agreement.initiativeAgreementId}
                          />
                        </BCBox>
                      </Role>
                    </Stack>
                  </Grid2>
                </Grid2>

                <BCBox mt={3} data-test="initiative-agreement-brief-section">
                  <BCTypography variant="h6" color="primary" mb={1}>
                    {t('initiativeAgreement:detail.agreementBrief')}
                  </BCTypography>
                  {agreement.title && (
                    <BCTypography variant="body4" component="p">
                      <strong>{agreement.title}</strong>
                    </BCTypography>
                  )}
                  {agreement.projectDescription && (
                    <BCTypography variant="body4" component="p" mt={1}>
                      {agreement.projectDescription}
                    </BCTypography>
                  )}
                </BCBox>
              </>
            )}

            {managesDocuments ? (
              // The tree draws its own card, title and actions, as on the
              // designated action page.
              <BCBox
                sx={{ mt: 3 }}
                data-test="initiative-agreement-documents-section"
              >
                <DocumentTree
                  parentType={PARENT_TYPE}
                  parentID={initiativeAgreementId}
                  enablePreview
                  allowSubfolders
                  readOnly={!packageEditable}
                  title={t('initiativeAgreement:detail.documents')}
                  headerAction={
                    // Upload stays IDIR-side; the shared upload endpoint's
                    // role list is broader than this module.
                    packageEditable && (
                      <BCTypography
                        component="button"
                        variant="body4"
                        color="link"
                        data-test="upload-documents-button"
                        onClick={() => setUploadOpen(true)}
                        sx={{
                          background: 'none',
                          border: 'none',
                          cursor: 'pointer',
                          textDecoration: 'underline'
                        }}
                      >
                        {t('initiativeAgreement:detail.manageDocuments')}
                      </BCTypography>
                    )
                  }
                />
              </BCBox>
            ) : (
              <Paper
                variant="outlined"
                sx={{ p: 2, mt: 3 }}
                data-test="initiative-agreement-documents-section"
              >
                <BCTypography variant="h6" color="primary" mb={1}>
                  {t('initiativeAgreement:detail.documents')}
                </BCTypography>
                {documents?.length ? (
                  <SupportingDocumentSummary
                    parentID={initiativeAgreementId}
                    parentType={PARENT_TYPE}
                    data={documents}
                    detailed
                  />
                ) : (
                  <BCTypography variant="body4" color="text.secondary">
                    {t('initiativeAgreement:detail.noDocuments')}
                  </BCTypography>
                )}
              </Paper>
            )}
          </BCBox>
        }
      />

      {managesDocuments && packageEditable && (
        <DocumentUploadDialog
          open={uploadOpen}
          close={() => {
            setUploadOpen(false)
            refreshTree()
          }}
          parentType={PARENT_TYPE}
          parentID={initiativeAgreementId}
          deleteToBin
          showDeletedItems={false}
        />
      )}

      <Role roles={[roles.ia_proponent]}>
        <DeletedActionRestoreBins
          initiativeAgreementId={initiativeAgreementId}
        />
      </Role>

      <Role roles={[roles.ia_proponent, roles.ia_signer]}>
        <BCBox mt={3}>
          <BCTypography variant="h6">Designated actions</BCTypography>
          {agreement?.designatedActions?.map((action) => (
            <BCButton
              key={action.designatedActionId}
              onClick={() =>
                navigate(
                  buildPath(ROUTES.INITIATIVE_AGREEMENTS.ACTION_VIEW, {
                    initiativeAgreementId,
                    designatedActionId: action.designatedActionId
                  })
                )
              }
            >
              {action.actionNumber}. {action.name} — Evidence of completion
            </BCButton>
          ))}
        </BCBox>
      </Role>

      {/* Notes are IDIR-only. Directors can change them only in a Draft or
          a change order draft. */}
      <Role roles={[roles.ia_analyst, roles.ia_manager, roles.director]}>
        <NotesAccordion
          initiativeAgreementId={initiativeAgreementId}
          canEdit={canEditPackage}
        />
      </Role>

      <Role roles={[roles.director]}>
        <DirectorReviewList initiativeAgreementId={initiativeAgreementId} />
      </Role>

      {/* The designated-action grid is the IDIR story (#4896); the
          proponent's view arrives with the BCeID story. */}
      <Role roles={[roles.ia_analyst, roles.ia_manager, roles.director]}>
        <Paper
          variant="outlined"
          sx={{ p: 3, mt: 3 }}
          data-test="initiative-agreement-actions-section"
        >
          <BCBox
            sx={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              gap: 2,
              mb: 1,
              flexWrap: 'wrap'
            }}
          >
            <BCTypography variant="h6" color="primary">
              {t('initiativeAgreement:detail.designatedActions')}
            </BCTypography>
            <AddDesignatedAction
              initiativeAgreementId={initiativeAgreementId}
              canAdd={packageEditable}
              canEditPackage={agreement.canEditPackage === true}
            />
          </BCBox>
          <DesignatedActionsGrid
            initiativeAgreementId={initiativeAgreementId}
          />
        </Paper>
      </Role>

      <Role roles={[roles.ia_analyst, roles.ia_manager, roles.director]}>
        <ChangeOrderHistory initiativeAgreementId={initiativeAgreementId} />
        <PackageHistory initiativeAgreementId={initiativeAgreementId} />
      </Role>

      {/* The thread is IDIR-only until the BCeID story opens Public
          comments to proponents; the API 403s them today. */}
      <Role roles={[roles.ia_analyst, roles.ia_manager, roles.director]}>
        <BCBox mt={3} data-test="initiative-agreement-comments-section">
          <Comments
            entityType={PARENT_TYPE}
            entityId={Number(initiativeAgreementId)}
            commentMode="dual"
            readOnly={isPackageClosed(agreement.lifecycleStatus?.status)}
          />
        </BCBox>
      </Role>

      {/* Completes or cancels an Underway package (#5758). */}
      <ClosePackageActions
        agreement={agreement}
        onSuccess={(action) =>
          alertRef.current?.triggerAlert({
            severity: 'success',
            message: t(`initiativeAgreement:closePackage.${action}.success`, {
              code: agreement.iaCode || referenceNumber
            })
          })
        }
      />

      {/* Releases a completed draft package to its organization (#5553). */}
      <SetUnderwayButton
        agreement={agreement}
        onSuccess={() =>
          alertRef.current?.triggerAlert({
            severity: 'success',
            message: t('initiativeAgreement:setUnderway.success', {
              code: agreement.iaCode || referenceNumber
            })
          })
        }
        onError={(err) => {
          const response =
            err && typeof err === 'object' && 'response' in err
              ? (err as { response?: { data?: { detail?: unknown } } }).response
              : undefined
          const detail = response?.data?.detail
          alertRef.current?.triggerAlert({
            severity: 'error',
            message:
              (typeof detail === 'string' && detail) ||
              t('initiativeAgreement:setUnderway.failed')
          })
        }}
      />
    </BCBox>
  )
}

export const InitiativeAgreementDetail = withRole(
  InitiativeAgreementDetailBase,
  [
    roles.ia_proponent,
    roles.ia_signer,
    roles.ia_analyst,
    roles.ia_manager,
    roles.director
  ],
  ROUTES.DASHBOARD
)
InitiativeAgreementDetail.displayName = 'InitiativeAgreementDetail'
