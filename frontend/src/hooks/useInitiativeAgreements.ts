import { apiRoutes } from '@/constants/routes'
import { useApiService } from '@/services/useApiService'
import type { ApiServiceInstance } from '@/services/useApiService'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { UseQueryOptions } from '@tanstack/react-query'
import type { PaginationParams, QueryOptions } from './types'
import type { Address } from '@/utils/constructAddress'

// Agreement-management hooks for the Initiative Agreements module.
// The legacy singular useInitiativeAgreement.ts serves the outgoing
// credit-award transaction flow and is retired at the transaction-flow
// cutover.

const QUERY_KEYS = {
  list: (pagination: unknown) => ['initiative-agreements', pagination],
  detail: (id: unknown) => ['initiative-agreements', 'detail', String(id)],
  statuses: ['initiative-agreement-statuses'],
  designatedActions: (agreementId: unknown, pagination: unknown) => [
    'designated-actions',
    String(agreementId),
    pagination
  ],
  analysts: ['initiative-agreement-analysts']
}

export interface DesignatedActionGridRow extends Record<string, unknown> {
  designatedActionId: number
  initiativeAgreementId?: number
  actionNumber?: number
  name?: string
  creditAllocation?: number | null
  recommendedCredits?: number | null
  // Null unless a decision on the analyst's position is pending (#5017).
  submissionRecommended?: boolean | null
  assignedAnalyst?: { fullName?: string | null } | null
}

export interface DesignatedActionsQueryResponse extends Record<
  string,
  unknown
> {
  designatedActions: DesignatedActionGridRow[]
  pagination: {
    total: number
    page: number
    size: number
    totalPages?: number
    sortOrders?: Array<Record<string, unknown>>
    filters?: Array<Record<string, unknown>>
    [key: string]: unknown
  }
}

export interface InitiativeAgreementChangeOrder {
  initiativeAgreementChangeOrderId: number
  initiativeAgreementId: number
  changeOrderNumber: number
  status: string
  origin: string
  startedByDisplayName?: string | null
  createDate?: string | null
  acceptedDate?: string | null
  acceptedAt?: string | null
  acceptedByDisplayName?: string | null
  discardedAt?: string | null
  discardedByDisplayName?: string | null
}

export interface InitiativeAgreementProfile {
  changeOrder?: InitiativeAgreementChangeOrder | null
  changeOrderActions?: string[]
  // How this caller can close the package now: complete, cancel (#5758).
  packageActions?: string[]
  initiativeAgreementId: number
  packageEditable?: boolean
  // Whether the caller's role may edit the package in its lifecycle status
  // (#5552); the page also needs packageEditable before offering edits.
  canEditPackage?: boolean
  changeOrderState?: string | null
  iaCode?: string | null
  lifecycleStatus?: { status?: string | null } | null
  organization?: {
    organizationId?: number
    name?: string | null
    phone?: string | null
    email?: string | null
    orgAddress?: Address | null
  } | null
  agreementStartDate?: string | null
  agreementEndDate?: string | null
  projectLocation?: string | null
  title?: string | null
  projectDescription?: string | null
  // The agreement's designated actions; a proponent opens each one's
  // EOC from the agreement page (#5516).
  designatedActions?: Array<{
    designatedActionId: number
    actionNumber: number
    name: string
  }>
}

export interface DesignatedActionProfile {
  changeOrderNumber?: number | null
  agreementLifecycleStatus?: string | null
  designatedActionId: number
  initiativeAgreementId: number
  actionNumber: number
  name: string
  packageEditable?: boolean
  // See InitiativeAgreementProfile.canEditPackage.
  canEditPackage?: boolean
  // Whether review, assessments, credits and assignment are open: only
  // while the package is Underway (#5753). The API enforces it.
  daActivityOpen?: boolean
  changeOrderState?: string | null
  iaCode?: string | null
  creditAllocation?: number | null
  recommendedCredits?: number | null
  specifiedDate?: string | null
  completedDate?: string | null
  determination?: string | null
  transactionId?: number | null
  currentStatus?: {
    status?: string | null
    displayOrder?: number | null
  } | null
  // Whether this caller may ask for the whole action's evidence to be
  // revised (#5516).
  canRequestInformation: boolean
  siblingActionIds?: number[]
  // Review runs on the latest submission (#5755): its status, its internal
  // sub-status for IDIR (#5757), and the review steps this caller may take
  // now, from the same table the API enforces.
  submissionId?: number | null
  submissionStatus?: string | null
  submissionSubStatus?: string | null
  // False when the analyst did not recommend it: it can't be approved.
  submissionRecommended?: boolean | null
  submissionActions?: string[]
}

export interface InitiativeAgreementRestoreTarget {
  designatedActionId: number
  actionNumber: number
}

export interface EvidenceRequirementSummary {
  evidenceRequirementId: number
  reviewOutcome?: string | null
  missingInformation?: string | null
}

export interface InitiativeAgreementGridRow extends Record<string, unknown> {
  initiativeAgreementId: number
}

export interface InitiativeAgreementsQueryResponse extends Record<
  string,
  unknown
> {
  initiativeAgreements: InitiativeAgreementGridRow[]
  pagination?: Record<string, unknown>
}

export const useGetInitiativeAgreements = (
  { page = 1, size = 10, sortOrders = [], filters = [] }: PaginationParams = {},
  options: QueryOptions<InitiativeAgreementsQueryResponse> = {}
) => {
  const client = useApiService()
  return useQuery<InitiativeAgreementsQueryResponse>({
    queryKey: QUERY_KEYS.list({ page, size, sortOrders, filters }),
    queryFn: async () =>
      (
        await client.post(apiRoutes.getInitiativeAgreementsList, {
          page,
          size,
          sortOrders,
          filters
        })
      ).data,
    staleTime: 60 * 1000,
    ...options
  })
}

export const useGetInitiativeAgreement = (
  initiativeAgreementId: number | string | undefined,
  options: QueryOptions<InitiativeAgreementProfile> = {}
) => {
  const client = useApiService()
  return useQuery<InitiativeAgreementProfile>({
    enabled: !!initiativeAgreementId,
    queryKey: QUERY_KEYS.detail(initiativeAgreementId),
    queryFn: async () =>
      (
        await client.get(
          apiRoutes.getInitiativeAgreement.replace(
            ':initiativeAgreementId',
            String(initiativeAgreementId)
          )
        )
      ).data,
    staleTime: 60 * 1000,
    ...options
  })
}

export const useInitiativeAgreementDocumentRestoreTargets = (
  initiativeAgreementId: number | string | undefined,
  options: QueryOptions<InitiativeAgreementRestoreTarget[]> = {}
) => {
  const client = useApiService()
  return useQuery<InitiativeAgreementRestoreTarget[]>({
    enabled: !!initiativeAgreementId,
    queryKey: [
      'initiative-agreements',
      'document-restore-targets',
      String(initiativeAgreementId)
    ],
    queryFn: async () =>
      (
        await client.get(
          apiRoutes.getInitiativeAgreementDocumentRestoreTargets.replace(
            ':initiativeAgreementId',
            String(initiativeAgreementId)
          )
        )
      ).data,
    ...options
  })
}

/** Lifecycle statuses for the index grid's status filter. */
export const useInitiativeAgreementStatuses = (
  options: QueryOptions<unknown> = {}
) => {
  const client = useApiService()
  return useQuery({
    queryKey: QUERY_KEYS.statuses,
    queryFn: async () =>
      (await client.get(apiRoutes.getInitiativeAgreementStatuses)).data,
    staleTime: 60 * 60 * 1000,
    gcTime: 60 * 60 * 1000,
    ...options
  })
}

/** Paginated designated actions for one agreement's grid (#4896). */
/** Every agreement's designated actions, for the module's tab (#5078). */
export const useAllDesignatedActions = (
  { page = 1, size = 10, sortOrders = [], filters = [] }: PaginationParams = {},
  options: QueryOptions<DesignatedActionsQueryResponse> = {}
) => {
  const client = useApiService()
  return useQuery<DesignatedActionsQueryResponse>({
    queryKey: [
      'designated-actions',
      'all',
      { page, size, sortOrders, filters }
    ],
    queryFn: async () =>
      (
        await client.post(apiRoutes.getAllDesignatedActionsList, {
          page,
          size,
          sortOrders,
          filters
        })
      ).data,
    ...options
  })
}

export const useDesignatedActions = <
  TSelected = DesignatedActionsQueryResponse
>(
  initiativeAgreementId: number | string,
  { page = 1, size = 10, sortOrders = [], filters = [] }: PaginationParams = {},
  options: Omit<
    UseQueryOptions<DesignatedActionsQueryResponse, Error, TSelected>,
    'queryKey' | 'queryFn'
  > = {}
) => {
  const client = useApiService()
  return useQuery<DesignatedActionsQueryResponse, Error, TSelected>({
    enabled: !!initiativeAgreementId,
    queryKey: QUERY_KEYS.designatedActions(initiativeAgreementId, {
      page,
      size,
      sortOrders,
      filters
    }),
    queryFn: async () =>
      (
        await client.post(
          apiRoutes.getDesignatedActionsList.replace(
            ':initiativeAgreementId',
            String(initiativeAgreementId)
          ),
          { page, size, sortOrders, filters }
        )
      ).data,
    ...options
  })
}

/** The designated action detail page's record (#4840). */
export const useDesignatedActionProfile = (
  designatedActionId: number | string | undefined,
  options: QueryOptions<DesignatedActionProfile> = {}
) => {
  const client = useApiService()
  return useQuery<DesignatedActionProfile>({
    enabled: !!designatedActionId,
    queryKey: ['designated-actions', 'detail', String(designatedActionId)],
    queryFn: async () =>
      (
        await client.get(
          apiRoutes.getDesignatedActionProfile.replace(
            ':designatedActionId',
            String(designatedActionId)
          )
        )
      ).data,
    ...options
  })
}

/** Active IA analysts for the assignment dropdown and its filter. */
export const useInitiativeAgreementAnalysts = (
  options: QueryOptions<unknown> = {}
) => {
  const client = useApiService()
  return useQuery({
    queryKey: QUERY_KEYS.analysts,
    queryFn: async () =>
      (await client.get(apiRoutes.getInitiativeAgreementAnalysts)).data,
    staleTime: 5 * 60 * 1000,
    ...options
  })
}

/** Assign, reassign or unassign the analyst on a designated action. */
export const useAssignDesignatedActionAnalyst = (
  designatedActionId: number | string
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (assignedAnalystId: number | null) =>
      (
        await client.put(
          apiRoutes.assignDesignatedActionAnalyst.replace(
            ':designatedActionId',
            String(designatedActionId)
          ),
          { assignedAnalystId }
        )
      ).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['designated-actions'] })
    }
  })
}

/** Evidence of completion requirements for a designated action (#4899). */
const evidenceKey = (designatedActionId: number | string | undefined) => [
  'evidence-requirements',
  String(designatedActionId)
]

export const useEvidenceRequirements = (
  designatedActionId: number | string | undefined,
  options: QueryOptions<EvidenceRequirementSummary[]> = {}
) => {
  const client = useApiService()
  return useQuery<EvidenceRequirementSummary[]>({
    enabled: !!designatedActionId,
    queryKey: evidenceKey(designatedActionId),
    queryFn: async () =>
      (
        await client.get(
          apiRoutes.evidenceRequirements.replace(
            ':designatedActionId',
            String(designatedActionId)
          )
        )
      ).data,
    ...options
  })
}

const useEvidenceMutation = <TVariables>(
  designatedActionId: number | string,
  mutationFn: (
    client: ApiServiceInstance
  ) => (variables: TVariables) => Promise<unknown>
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: mutationFn(client),
    onSuccess: () =>
      queryClient.invalidateQueries({
        queryKey: evidenceKey(designatedActionId)
      })
  })
}

export const useCreateEvidenceRequirement = (
  designatedActionId: number | string
) =>
  useEvidenceMutation(
    designatedActionId,
    (client) => async (payload: { title: string; description: string }) =>
      (
        await client.post(
          apiRoutes.evidenceRequirements.replace(
            ':designatedActionId',
            String(designatedActionId)
          ),
          payload
        )
      ).data
  )

export const useUpdateEvidenceRequirement = (
  designatedActionId: number | string
) =>
  useEvidenceMutation(
    designatedActionId,
    (client) =>
      async ({
        evidenceRequirementId,
        ...payload
      }: {
        evidenceRequirementId: number
        [key: string]: unknown
      }) =>
        (
          await client.put(
            apiRoutes.evidenceRequirement.replace(
              ':evidenceRequirementId',
              String(evidenceRequirementId)
            ),
            payload
          )
        ).data
  )

export const useDeleteEvidenceRequirement = (
  designatedActionId: number | string
) =>
  useEvidenceMutation(
    designatedActionId,
    (client) => async (evidenceRequirementId: number) =>
      client.delete(
        apiRoutes.evidenceRequirement.replace(
          ':evidenceRequirementId',
          String(evidenceRequirementId)
        )
      )
  )

/** Designated action workflow transitions and audit trail (#4898). */
const actionPath = (template: string, designatedActionId: number | string) =>
  template.replace(':designatedActionId', String(designatedActionId))

// Asks for the whole action's evidence to be revised (#5516). The API builds
// the request from the EOCs' Missing information.
export const useRequestDesignatedActionInformation = (
  designatedActionId: number | string
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async () =>
      (
        await client.put(
          actionPath(
            apiRoutes.designatedActionInformationRequest,
            designatedActionId
          )
        )
      ).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['designated-actions'] })
      queryClient.invalidateQueries({
        queryKey: ['designated-action-history', String(designatedActionId)]
      })
    }
  })
}

// The queries an approval changes, beyond the action itself: credits are
// issued in the same transaction.
const APPROVAL_QUERY_KEYS = [
  'initiative-agreements',
  'transactions-list',
  'credit-ledger',
  'period-credit-ledger',
  'credit-ledger-years',
  'organization',
  'organization-balance',
  'current-org-balance',
  'transaction-counts',
  'org-transaction-counts'
]

export const useSubmissionReview = (designatedActionId: number | string) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: {
      action: string
      comment?: string
      recommendedCredits?: number | null
    }) =>
      (
        await client.put(
          actionPath(
            apiRoutes.designatedActionSubmissionReview,
            designatedActionId
          ),
          payload
        )
      ).data as DesignatedActionProfile,
    onSuccess: (_data, payload) => {
      queryClient.invalidateQueries({ queryKey: ['designated-actions'] })
      queryClient.invalidateQueries({
        queryKey: ['designated-action-history', String(designatedActionId)]
      })
      queryClient.invalidateQueries({
        queryKey: ['designated-action-eoc', String(designatedActionId)]
      })
      if (payload.action === 'approve') {
        for (const key of APPROVAL_QUERY_KEYS) {
          queryClient.invalidateQueries({ queryKey: [key] })
        }
      }
    }
  })
}

export const useSetRecommendedCredits = (
  designatedActionId: number | string
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (recommendedCredits: number | null) =>
      (
        await client.put(
          actionPath(
            apiRoutes.designatedActionRecommendedCredits,
            designatedActionId
          ),
          { recommendedCredits }
        )
      ).data,
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ['designated-actions'] })
  })
}

export const useDesignatedActionHistory = (
  designatedActionId: number | string,
  options: QueryOptions<unknown> = {}
) => {
  const client = useApiService()
  return useQuery({
    enabled: !!designatedActionId,
    queryKey: ['designated-action-history', String(designatedActionId)],
    queryFn: async () =>
      (
        await client.get(
          actionPath(apiRoutes.designatedActionHistory, designatedActionId)
        )
      ).data,
    ...options
  })
}

export const useMarkDesignatedActionUnderReview = (
  designatedActionId: number | string
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async () =>
      (
        await client.put(
          actionPath(apiRoutes.designatedActionUnderReview, designatedActionId)
        )
      ).data,
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ['designated-action-history', String(designatedActionId)]
      })
    }
  })
}

/** Add a designated action to a draft or underway agreement (analysts and
 * managers). */
export const useCreateDesignatedAction = (
  initiativeAgreementId: number | string
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: {
      name: string
      creditAllocation?: number | null
      specifiedDate?: string | null
    }) =>
      (
        await client.post(
          apiRoutes.createDesignatedAction.replace(
            ':initiativeAgreementId',
            String(initiativeAgreementId)
          ),
          payload
        )
      ).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['designated-actions'] })
      queryClient.invalidateQueries({ queryKey: ['initiative-agreements'] })
    }
  })
}

/** Correct a designated action's details (analysts and managers). */
export const useUpdateDesignatedAction = (
  designatedActionId: number | string
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: {
      name?: string
      creditAllocation?: number | null
      specifiedDate?: string | null
      clearSpecifiedDate?: boolean
    }) =>
      (
        await client.put(
          apiRoutes.updateDesignatedAction.replace(
            ':designatedActionId',
            String(designatedActionId)
          ),
          payload
        )
      ).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['designated-actions'] })
      queryClient.invalidateQueries({
        queryKey: ['designated-action-history', String(designatedActionId)]
      })
    }
  })
}

export const useUpdateAgreement = (initiativeAgreementId: number | string) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: {
      organizationId?: number | null
      iaCode?: string
      title?: string | null
      projectDescription?: string | null
      projectLocation?: string | null
      contactName?: string | null
      contactEmail?: string | null
      contactPhone?: string | null
      agreementStartDate?: string | null
      agreementEndDate?: string | null
    }) =>
      (
        await client.put(
          apiRoutes.updateAgreement.replace(
            ':initiativeAgreementId',
            String(initiativeAgreementId)
          ),
          payload
        )
      ).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['initiative-agreements'] })
    }
  })
}

/** One status change of an agreement package (#5759). */
export interface LifecycleHistoryEntry {
  initiativeAgreementLifecycleHistoryId: number
  // Null on the first entry: nothing earlier was recorded.
  fromStatus?: string | null
  toStatus: string
  // Null when the system made the change.
  displayName?: string | null
  createDate?: string | null
  changeOrderNumber?: number | null
  reason?: string | null
}

const lifecycleHistoryKey = (initiativeAgreementId: number | string) => [
  'agreement-lifecycle-history',
  String(initiativeAgreementId)
]

/** Every status the package has moved through, newest first (IDIR). */
export const useLifecycleHistory = (
  initiativeAgreementId: number | string,
  options: QueryOptions<LifecycleHistoryEntry[]> = {}
) => {
  const client = useApiService()
  return useQuery<LifecycleHistoryEntry[]>({
    enabled: !!initiativeAgreementId,
    queryKey: lifecycleHistoryKey(initiativeAgreementId),
    queryFn: async () =>
      (
        await client.get(
          agreementPath(apiRoutes.lifecycleHistory, initiativeAgreementId)
        )
      ).data,
    ...options
  })
}

/** Set a draft agreement Underway, releasing the whole package to its
 * organization (#5553). Directors only. */
export const useSetAgreementUnderway = (
  initiativeAgreementId: number | string
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async () =>
      (
        await client.put(
          apiRoutes.setAgreementUnderway.replace(
            ':initiativeAgreementId',
            String(initiativeAgreementId)
          )
        )
      ).data,
    onSuccess: (agreement) => {
      // The response is the refreshed profile, so the page shows the new
      // status at once; the grids and counts refetch.
      queryClient.setQueryData(
        QUERY_KEYS.detail(initiativeAgreementId),
        agreement
      )
      queryClient.invalidateQueries({ queryKey: ['initiative-agreements'] })
      queryClient.invalidateQueries({
        queryKey: ['initiative-agreement-counts']
      })
      queryClient.invalidateQueries({
        queryKey: lifecycleHistoryKey(initiativeAgreementId)
      })
    }
  })
}

/** Complete an Underway agreement, or cancel it with a reason, closing the
 * whole package (#5758). Directors only. */
export const useCloseAgreement = (initiativeAgreementId: number | string) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({
      action,
      reason
    }: {
      action: 'complete' | 'cancel'
      reason?: string
    }) => {
      const route =
        action === 'complete'
          ? apiRoutes.completeAgreement
          : apiRoutes.cancelAgreement
      return (
        await client.put(
          route.replace(
            ':initiativeAgreementId',
            String(initiativeAgreementId)
          ),
          action === 'cancel' ? { reason } : undefined
        )
      ).data
    },
    onSuccess: (agreement) => {
      queryClient.setQueryData(
        QUERY_KEYS.detail(initiativeAgreementId),
        agreement
      )
      // Its designated actions changed status with it.
      queryClient.invalidateQueries({ queryKey: ['initiative-agreements'] })
      queryClient.invalidateQueries({
        queryKey: ['initiative-agreement-counts']
      })
      queryClient.invalidateQueries({
        queryKey: lifecycleHistoryKey(initiativeAgreementId)
      })
    }
  })
}

/** Start a new initiative agreement, as a Draft, with an IA holder. */
export const useCreateAgreement = () => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: {
      organizationId: number
      iaCode: string
      title?: string | null
      projectDescription?: string | null
      projectLocation?: string | null
      contactName?: string | null
      contactEmail?: string | null
      contactPhone?: string | null
      agreementStartDate?: string | null
      agreementEndDate?: string | null
    }) => (await client.post(apiRoutes.createAgreement, payload)).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['initiative-agreements'] })
    }
  })
}

/** Notes recorded against an initiative agreement (#5486). */
export interface InitiativeAgreementNote {
  initiativeAgreementNoteId: number
  initiativeAgreementId: number
  noteNumber: number
  changeOrderState?: ChangeOrderState
  noteText: string
  lastEditedBy?: {
    userProfileId: number
    firstName?: string | null
    lastName?: string | null
  } | null
  lastEditedDate: string | null
}

const notesKey = (initiativeAgreementId: number | string) => [
  'initiative-agreement-notes',
  String(initiativeAgreementId)
]

const notesPath = (template: string, initiativeAgreementId: number | string) =>
  template.replace(':initiativeAgreementId', String(initiativeAgreementId))

export const useInitiativeAgreementNotes = (
  initiativeAgreementId: number | string,
  options: QueryOptions<InitiativeAgreementNote[]> = {}
) => {
  const client = useApiService()
  return useQuery<InitiativeAgreementNote[]>({
    enabled: !!initiativeAgreementId,
    queryKey: notesKey(initiativeAgreementId),
    queryFn: async () =>
      (
        await client.get(
          notesPath(apiRoutes.initiativeAgreementNotes, initiativeAgreementId)
        )
      ).data,
    ...options
  })
}

/** The number the add-note form starts from; refreshed with every save. */
export const useNextNoteNumber = (
  initiativeAgreementId: number | string,
  options: QueryOptions<number> = {}
) => {
  const client = useApiService()
  return useQuery<number>({
    queryKey: [...notesKey(initiativeAgreementId), 'next-number'],
    queryFn: async () =>
      (
        await client.get(
          notesPath(
            apiRoutes.initiativeAgreementNextNoteNumber,
            initiativeAgreementId
          )
        )
      ).data,
    ...options
  })
}

const useNoteMutation = <TVariables>(
  initiativeAgreementId: number | string,
  mutationFn: (
    client: ApiServiceInstance
  ) => (variables: TVariables) => Promise<unknown>
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: mutationFn(client),
    onSuccess: () =>
      queryClient.invalidateQueries({
        queryKey: notesKey(initiativeAgreementId)
      })
  })
}

export const useCreateNote = (initiativeAgreementId: number | string) =>
  useNoteMutation(
    initiativeAgreementId,
    (client) => async (payload: { noteNumber?: number; noteText: string }) =>
      (
        await client.post(
          notesPath(apiRoutes.initiativeAgreementNotes, initiativeAgreementId),
          payload
        )
      ).data
  )

export const useUpdateNote = (initiativeAgreementId: number | string) =>
  useNoteMutation(
    initiativeAgreementId,
    (client) =>
      async ({
        noteId,
        ...payload
      }: {
        noteId: number
        noteNumber: number
        changeOrderState?: ChangeOrderState
        noteText: string
      }) =>
        (
          await client.put(
            notesPath(
              apiRoutes.initiativeAgreementNote,
              initiativeAgreementId
            ).replace(':noteId', String(noteId)),
            payload
          )
        ).data
  )

export const useDeleteNote = (initiativeAgreementId: number | string) =>
  useNoteMutation(
    initiativeAgreementId,
    (client) => async (noteId: number) =>
      client.delete(
        notesPath(
          apiRoutes.initiativeAgreementNote,
          initiativeAgreementId
        ).replace(':noteId', String(noteId))
      )
  )

// --- Change orders (#5555) ---------------------------------------------------

/** How a record stands in an open change order, for IDIR readers. */
export type ChangeOrderState = 'added' | 'edited' | 'removed' | null

export interface ChangeOrder {
  initiativeAgreementChangeOrderId: number
  initiativeAgreementId: number
  changeOrderNumber: number
  status: 'Draft' | 'Accepted' | 'Discarded'
  origin: string
  startedByDisplayName?: string | null
  createDate?: string | null
  acceptedDate?: string | null
  acceptedAt?: string | null
  acceptedByDisplayName?: string | null
  discardedAt?: string | null
  discardedByDisplayName?: string | null
}

export interface RecordVersion {
  version: number
  actionType: 'CREATE' | 'UPDATE' | 'DELETE'
  changeOrderNumber?: number | null
  changeOrderStatus?: string | null
  acceptedDate?: string | null
  acceptedAt?: string | null
  acceptedByDisplayName?: string | null
  createDate?: string | null
  values: Record<string, unknown>
  isCurrent: boolean
  isPending: boolean
}

/** The record types the version history covers. */
export type VersionedRecordType =
  | 'agreement'
  | 'note'
  | 'designated-action'
  | 'evidence-requirement'

const agreementPath = (
  template: string,
  initiativeAgreementId: number | string
) => template.replace(':initiativeAgreementId', String(initiativeAgreementId))

/** Everything a change order touches is re-read once it changes state. */
const invalidatePackage = (
  queryClient: ReturnType<typeof useQueryClient>,
  initiativeAgreementId: number | string
) => {
  queryClient.invalidateQueries({ queryKey: ['initiative-agreements'] })
  queryClient.invalidateQueries({ queryKey: ['designated-actions'] })
  queryClient.invalidateQueries({ queryKey: ['evidence-requirements'] })
  queryClient.invalidateQueries({ queryKey: ['designated-action-history'] })
  queryClient.invalidateQueries({ queryKey: ['record-versions'] })
  queryClient.invalidateQueries({
    queryKey: notesKey(initiativeAgreementId)
  })
  queryClient.invalidateQueries({
    queryKey: ['change-orders', String(initiativeAgreementId)]
  })
  queryClient.invalidateQueries({
    queryKey: lifecycleHistoryKey(initiativeAgreementId)
  })
}

const useChangeOrderMutation = <TVariables = void>(
  initiativeAgreementId: number | string,
  request: (
    client: ApiServiceInstance,
    variables: TVariables
  ) => Promise<unknown>
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (variables: TVariables) => request(client, variables),
    onSuccess: () => invalidatePackage(queryClient, initiativeAgreementId)
  })
}

/** Put an underway agreement into a change order draft. */
export const useStartChangeOrder = (initiativeAgreementId: number | string) =>
  useChangeOrderMutation(
    initiativeAgreementId,
    async (client) =>
      (
        await client.post(
          agreementPath(apiRoutes.startChangeOrder, initiativeAgreementId)
        )
      ).data
  )

/** The Director accepts the open change order with its effective date. */
export const useAcceptChangeOrder = (initiativeAgreementId: number | string) =>
  useChangeOrderMutation(
    initiativeAgreementId,
    async (client, payload: { acceptedDate: string }) =>
      (
        await client.put(
          agreementPath(apiRoutes.acceptChangeOrder, initiativeAgreementId),
          payload
        )
      ).data
  )

/** Discard the open change order; the agreement returns to Underway. */
export const useDiscardChangeOrder = (initiativeAgreementId: number | string) =>
  useChangeOrderMutation(
    initiativeAgreementId,
    async (client) =>
      (
        await client.put(
          agreementPath(apiRoutes.discardChangeOrder, initiativeAgreementId)
        )
      ).data
  )

/** The agreement's change orders, newest first (IDIR). */
export const useChangeOrders = (
  initiativeAgreementId: number | string,
  options: QueryOptions<ChangeOrder[]> = {}
) => {
  const client = useApiService()
  return useQuery<ChangeOrder[]>({
    enabled: !!initiativeAgreementId,
    queryKey: ['change-orders', String(initiativeAgreementId)],
    queryFn: async () =>
      (
        await client.get(
          agreementPath(apiRoutes.changeOrders, initiativeAgreementId)
        )
      ).data,
    ...options
  })
}

/** Every version of one record, oldest first (IDIR). */
export const useRecordVersions = (
  recordType: VersionedRecordType,
  recordId: number | string,
  options: QueryOptions<RecordVersion[]> = {}
) => {
  const client = useApiService()
  return useQuery<RecordVersion[]>({
    enabled: !!recordId,
    queryKey: ['record-versions', recordType, String(recordId)],
    queryFn: async () =>
      (
        await client.get(
          apiRoutes.recordVersions
            .replace(':recordType', recordType)
            .replace(':recordId', String(recordId))
        )
      ).data,
    ...options
  })
}

/** Remove a designated action in a change order. */
export const useRemoveDesignatedAction = (
  initiativeAgreementId: number | string,
  designatedActionId: number | string
) =>
  useChangeOrderMutation(initiativeAgreementId, async (client) =>
    client.delete(
      apiRoutes.updateDesignatedAction.replace(
        ':designatedActionId',
        String(designatedActionId)
      )
    )
  )

/**
 * The DA/EOC submission page's data, shared by the BCeID page, the IDIR
 * read-only view and the IDIR EOC cards (#5516, #5545).
 */
export const eocKey = (designatedActionId: number | string) => [
  'designated-action-eoc',
  String(designatedActionId)
]

export interface EocInformationRequestDocument {
  documentId: number
  fileName: string
  displayName?: string | null
  fileSize?: number | null
  mimeType?: string | null
  canChange: boolean
}

/** One request for additional information on one EOC (#5545). */
export interface EocInformationRequest {
  id: number
  submissionId: number
  evidenceRequirementId: number
  requirementNumber?: number | null
  requirementTitle?: string | null
  status: string
  missingInformation: string
  requestedAt?: string | null
  requestedBy?: string | null
  response?: EocResponse | null
  submittedAt?: string | null
  submittedBy?: string | null
  documents: EocInformationRequestDocument[]
  canEdit: boolean
  canSubmit: boolean
}

export interface DesignatedActionEoc {
  designatedActionId: number
  initiativeAgreementId: number
  iaCode?: string | null
  actionNumber: number
  name: string
  status: string
  daStatus: string
  canEdit: boolean
  submissions: Array<Record<string, unknown>>
  revisionRequest?: {
    eventType: string
    requestedAt?: string | null
    message: string
  } | null
  applicant?: {
    name?: string | null
    title?: string | null
    email?: string | null
    phone?: string | null
  } | null
  organizationDetails?: {
    address?: Address | null
    email?: string | null
    phone?: string | null
  } | null
  organizationName?: string | null
  siblingActionIds: number[]
  content: Record<string, string>
  submittedAt?: string | null
  submittedByUserId?: number | null
  requirements: Array<{
    id: number | string
    requirementNumber?: number | null
    title?: string | null
    description?: string | null
  }>
  evidenceResponses: Record<string, EocResponse>
  // Per-EOC requests for additional information (#5545): every cycle on
  // the latest submission, and the cycles of each submission by its ID.
  informationRequestAvailable: boolean
  informationRequests: EocInformationRequest[]
  submissionInformationRequests: Record<string, EocInformationRequest[]>
}

export const useDesignatedActionEoc = (
  designatedActionId: number | string,
  options: QueryOptions<DesignatedActionEoc> = {}
) => {
  const client = useApiService()
  return useQuery<DesignatedActionEoc>({
    enabled: !!designatedActionId,
    queryKey: eocKey(designatedActionId),
    queryFn: async () =>
      (
        await client.get(
          actionPath(apiRoutes.designatedActionEoc, designatedActionId)
        )
      ).data,
    ...options
  })
}

const requestPath = (
  template: string,
  designatedActionId: number | string,
  ids: Record<string, number | string>
) =>
  Object.entries(ids).reduce(
    (path, [key, value]) => path.replace(`:${key}`, String(value)),
    actionPath(template, designatedActionId)
  )

/**
 * Requests for additional information on one EOC (#5545). Each mutation that
 * returns the EOC page's data puts it straight into the shared cache; the
 * evidence cards and the document tree refetch.
 */
const useEocInformationMutation = <TVariables>(
  designatedActionId: number | string,
  mutationFn: (
    client: ApiServiceInstance
  ) => (variables: TVariables) => Promise<unknown>
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: mutationFn(client),
    onSuccess: (data: unknown) => {
      if (
        data &&
        typeof data === 'object' &&
        'designatedActionId' in (data as Record<string, unknown>)
      ) {
        queryClient.setQueryData(eocKey(designatedActionId), data)
      } else {
        queryClient.invalidateQueries({ queryKey: eocKey(designatedActionId) })
      }
      queryClient.invalidateQueries({
        queryKey: evidenceKey(designatedActionId)
      })
      queryClient.invalidateQueries({
        queryKey: [
          'document-tree',
          'designatedAction',
          String(designatedActionId)
        ]
      })
    }
  })
}

export const useRequestEocInformation = (designatedActionId: number | string) =>
  useEocInformationMutation(
    designatedActionId,
    (client) =>
      async ({
        evidenceRequirementId,
        missingInformation
      }: {
        evidenceRequirementId: number
        missingInformation?: string
      }) =>
        (
          await client.post(
            requestPath(apiRoutes.eocInformationRequests, designatedActionId, {
              evidenceRequirementId
            }),
            missingInformation === undefined ? {} : { missingInformation }
          )
        ).data
  )

type EocResponse = {
  summaryOfWorkCompleted: string
  howEvidenceMeetsAgreementRequirements: string
  exceptionsLimitationsAndContext: string
}

export const useSaveEocInformationResponse = (
  designatedActionId: number | string
) =>
  useEocInformationMutation(
    designatedActionId,
    (client) =>
      async ({
        requestId,
        response
      }: {
        requestId: number
        response: EocResponse
      }) =>
        (
          await client.put(
            requestPath(apiRoutes.eocInformationRequest, designatedActionId, {
              requestId
            }),
            response
          )
        ).data
  )

export const useSubmitEocInformationResponse = (
  designatedActionId: number | string
) =>
  useEocInformationMutation(
    designatedActionId,
    (client) =>
      async ({
        requestId,
        response
      }: {
        requestId: number
        response: EocResponse
      }) =>
        (
          await client.post(
            requestPath(
              apiRoutes.eocInformationRequestSubmit,
              designatedActionId,
              {
                requestId
              }
            ),
            response
          )
        ).data
  )

export const useUploadEocInformationDocument = (
  designatedActionId: number | string
) =>
  useEocInformationMutation(
    designatedActionId,
    (client) =>
      async ({ requestId, file }: { requestId: number; file: File }) => {
        const formData = new FormData()
        formData.append('file', file)
        return (
          await client.post(
            requestPath(
              apiRoutes.eocInformationRequestDocuments,
              designatedActionId,
              { requestId }
            ),
            formData,
            { headers: { 'Content-Type': 'multipart/form-data' } }
          )
        ).data
      }
  )

export const useRenameEocInformationDocument = (
  designatedActionId: number | string
) =>
  useEocInformationMutation(
    designatedActionId,
    (client) =>
      async ({
        requestId,
        documentId,
        displayName
      }: {
        requestId: number
        documentId: number
        displayName: string
      }) =>
        (
          await client.put(
            requestPath(
              apiRoutes.eocInformationRequestDocument,
              designatedActionId,
              { requestId, documentId }
            ),
            { displayName }
          )
        ).data
  )

export const useDeleteEocInformationDocument = (
  designatedActionId: number | string
) =>
  useEocInformationMutation(
    designatedActionId,
    (client) =>
      async ({
        requestId,
        documentId
      }: {
        requestId: number
        documentId: number
      }) =>
        (
          await client.delete(
            requestPath(
              apiRoutes.eocInformationRequestDocument,
              designatedActionId,
              { requestId, documentId }
            )
          )
        ).data
  )

/**
 * Download a file a request lists. A submitted request keeps its files even
 * if a later revision bins them, so this uses the request's own route: the
 * DA's document route skips binned files.
 */
export const useDownloadEocInformationDocument = (
  designatedActionId: number | string
) => {
  const client = useApiService()
  return async ({
    requestId,
    documentId,
    fileName
  }: {
    requestId: number
    documentId: number
    fileName: string
  }) => {
    const response = await client.get<Blob>(
      requestPath(apiRoutes.eocInformationRequestDocument, designatedActionId, {
        requestId,
        documentId
      }),
      { responseType: 'blob' }
    )
    const href = URL.createObjectURL(response.data)
    const link = window.document.createElement('a')
    link.href = href
    link.download = fileName
    window.document.body.appendChild(link)
    link.click()
    window.document.body.removeChild(link)
    setTimeout(() => URL.revokeObjectURL(href), 100)
    return response.data
  }
}
