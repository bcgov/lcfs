import { apiRoutes } from '@/constants/routes'
import { useApiService } from '@/services/useApiService'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import type { QueryOptions, ExtMutationOptions } from './types'

const QUERY_KEY = 'login-bg-images'

export const useLoginBgImages = <T = unknown>(
  options: QueryOptions<T> = {}
) => {
  const client = useApiService()
  return useQuery<T>({
    queryKey: [QUERY_KEY],
    queryFn: async () => {
      const response = await client.get<T>(apiRoutes.loginBgImages)
      return response.data
    },
    ...options
  })
}

export const useActiveLoginBgImage = (options: QueryOptions<unknown> = {}) => {
  const client = useApiService()
  return useQuery({
    queryKey: [QUERY_KEY, 'active'],
    queryFn: async () => {
      const response = await client.get(apiRoutes.loginBgImageActive)
      return response.data
    },
    ...options
  })
}

/**
 * Loads an image for the System Admin gallery and returns an object URL for
 * it. The public stream endpoint only serves the active image, so inactive
 * images have to be fetched with the signed-in user's credentials.
 */
export const useLoginBgImagePreview = (imageId: number) => {
  const client = useApiService()
  const { data: blob } = useQuery({
    queryKey: [QUERY_KEY, 'preview', imageId],
    queryFn: async () => {
      const response = await client.get<Blob>(
        apiRoutes.loginBgImagePreview.replace(':imageId', String(imageId)),
        { responseType: 'blob' }
      )
      return response.data
    },
    staleTime: Infinity
  })

  const [url, setUrl] = useState<string>()
  useEffect(() => {
    if (!blob) return
    const objectUrl = URL.createObjectURL(blob)
    setUrl(objectUrl)
    return () => URL.revokeObjectURL(objectUrl)
  }, [blob])

  return url
}

export const useUploadLoginBgImage = (
  options: ExtMutationOptions<unknown, unknown> = {}
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  const { onSuccess, onError, ...rest } = options

  return useMutation({
    mutationFn: async ({
      file,
      displayName,
      caption
    }: {
      file: File
      displayName: string
      caption?: string | null
    }) => {
      const formData = new FormData()
      formData.append('file', file)
      formData.append('display_name', displayName)
      if (caption) formData.append('caption', caption)
      const response = await client.post(apiRoutes.loginBgImages, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })
      return response.data
    },
    onSuccess: (data, variables, context) => {
      queryClient.invalidateQueries({ queryKey: [QUERY_KEY] })
      onSuccess?.(data, variables, context)
    },
    onError,
    ...rest
  })
}

export const useUpdateLoginBgImage = (
  options: ExtMutationOptions<unknown, unknown> = {}
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  const { onSuccess, onError, ...rest } = options

  return useMutation({
    mutationFn: async ({
      imageId,
      displayName,
      caption
    }: Record<string, unknown>) => {
      const path = apiRoutes.loginBgImage.replace(
        ':imageId',
        String(imageId ?? '')
      )
      const response = await client.put(path, {
        display_name: displayName,
        caption
      })
      return response.data
    },
    onSuccess: (data, variables, context) => {
      queryClient.invalidateQueries({ queryKey: [QUERY_KEY] })
      onSuccess?.(data, variables, context)
    },
    onError,
    ...rest
  })
}

export const useActivateLoginBgImage = (
  options: ExtMutationOptions<unknown, unknown> = {}
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  const { onSuccess, onError, ...rest } = options

  return useMutation({
    mutationFn: async (imageId: unknown) => {
      const path = apiRoutes.loginBgImageActivate.replace(
        ':imageId',
        String(imageId ?? '')
      )
      const response = await client.put(path)
      return response.data
    },
    onSuccess: (data, variables, context) => {
      queryClient.invalidateQueries({ queryKey: [QUERY_KEY] })
      onSuccess?.(data, variables, context)
    },
    onError,
    ...rest
  })
}

export const useDeleteLoginBgImage = (
  options: ExtMutationOptions<unknown, unknown> = {}
) => {
  const client = useApiService()
  const queryClient = useQueryClient()
  const { onSuccess, onError, ...rest } = options

  return useMutation({
    mutationFn: async (imageId: unknown) => {
      const path = apiRoutes.loginBgImage.replace(
        ':imageId',
        String(imageId ?? '')
      )
      return await client.delete(path)
    },
    onSuccess: (data, variables, context) => {
      queryClient.invalidateQueries({ queryKey: [QUERY_KEY] })
      onSuccess?.(data, variables, context)
    },
    onError,
    ...rest
  })
}
