import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useApiService } from '@/services/useApiService'
import type { BCGridRow } from '@/components/BCDataGrid/types'

export interface FSEProcessingEquipment extends BCGridRow {
  charging_equipment_id: number
  status: string
  registration_number?: string
  version?: number
  allocating_organization_name?: string
  serial_number?: string
  manufacturer?: string
  model?: string
  level_of_equipment_name?: string
}

export interface FSEProcessingSite {
  site_name?: string
  status?: string
  version?: number
  site_code?: string
  organization?: string
  site_address?: string
  city?: string
  postal_code?: string
  intended_uses?: { type: string }[]
  site_notes?: string
}

export interface FSEProcessingData {
  site?: FSEProcessingSite
  equipment?: { items?: FSEProcessingEquipment[]; total_count?: number }
}

interface FSEProcessingResponse {
  message: string
}

export const useFSEProcessing = (siteId?: number | string | null) => {
  const queryClient = useQueryClient()
  const apiService = useApiService()

  const queryKey = siteId ? ['fse-processing', siteId] : ['fse-processing']

  // Query for getting site and equipment data
  const fseProcessingQuery = useQuery({
    queryKey,
    queryFn: async (): Promise<FSEProcessingData | null> => {
      if (!siteId) return null
      const response = await apiService.get(
        `/charging-equipment/charging-sites/${siteId}/equipment-processing`
      )
      return response.data
    },
    enabled: !!siteId,
    staleTime: 30000 // 30 seconds
  })

  // Mutation for bulk validating equipment
  const validateMutation = useMutation({
    mutationFn: async (
      equipmentIds: number[]
    ): Promise<FSEProcessingResponse> => {
      const response = await apiService.post(
        '/charging-equipment/bulk/validate',
        { charging_equipment_ids: equipmentIds }
      )
      return response.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['fse-processing'] })
      queryClient.invalidateQueries({ queryKey: ['charging-equipment'] })
    }
  })

  // Mutation for bulk returning to draft
  const returnToDraftMutation = useMutation({
    mutationFn: async (
      equipmentIds: number[]
    ): Promise<FSEProcessingResponse> => {
      const response = await apiService.post(
        '/charging-equipment/bulk/return-to-draft',
        { charging_equipment_ids: equipmentIds }
      )
      return response.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['fse-processing'] })
      queryClient.invalidateQueries({ queryKey: ['charging-equipment'] })
      // Invalidate charging site list queries so the site disappears if all FSE are now draft
      queryClient.invalidateQueries({ queryKey: ['chargingSitesAll'] })
      queryClient.invalidateQueries({ queryKey: ['chargingSitesByOrg'] })
      queryClient.invalidateQueries({ queryKey: ['chargingSite'] })
    }
  })

  return {
    // Query data
    data: fseProcessingQuery.data,
    isPending: fseProcessingQuery.isPending,
    isLoading: fseProcessingQuery.isLoading,
    isError: fseProcessingQuery.isError,
    error: fseProcessingQuery.error,
    refetch: fseProcessingQuery.refetch,

    // Mutation functions
    validateEquipment: validateMutation.mutateAsync,
    returnToDraft: returnToDraftMutation.mutateAsync,
    isValidating: validateMutation.isPending,
    isReturningToDraft: returnToDraftMutation.isPending
  }
}
