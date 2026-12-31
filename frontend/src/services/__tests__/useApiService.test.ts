import { vi, describe, it, expect, beforeEach, afterEach } from 'vite-plus/test'
import axios from 'axios'
type MockResponse = {
  data: unknown
  status?: number
  headers?: Record<string, string>
}

interface RequestConfigMock {
  headers: Record<string, string | undefined>
}

type RequestFulfilled = (
  config: RequestConfigMock
) => RequestConfigMock | Promise<never>
type RequestRejected = (error: unknown) => Promise<never>
type ResponseFulfilled = (response: MockResponse) => MockResponse
type ResponseRejected = (error: unknown) => Promise<never>
type UseApiService = typeof import('../useApiService').useApiService

// Mock React to override useMemo
vi.mock('react', async () => {
  const actual = await vi.importActual('react')
  return {
    ...actual,
    useMemo: vi.fn((fn) => fn()) // Always execute the function immediately
  }
})

// Mock dependencies
const mockKeycloak: {
  authenticated: boolean
  token: string | null | undefined
} = {
  authenticated: false,
  token: null
}
const mockEnqueueSnackbar = vi.fn()
const mockSetForbidden = vi.fn()
const mockAddErrorRef = vi.fn()
const mockSetErrorStatus = vi.fn()
const mockServerErrorBlockedRef: { current: boolean } = { current: false }
const mockUseAuthorization = vi.fn(() => ({
  setForbidden: mockSetForbidden,
  addErrorRef: mockAddErrorRef,
  setErrorStatus: mockSetErrorStatus,
  serverErrorBlockedRef: mockServerErrorBlockedRef
}))

vi.mock('axios')
vi.mock('@react-keycloak/web', () => ({
  useKeycloak: () => ({ keycloak: mockKeycloak })
}))
vi.mock('notistack', () => ({
  useSnackbar: () => ({ enqueueSnackbar: mockEnqueueSnackbar })
}))
vi.mock('@/contexts/AuthorizationContext', () => ({
  useAuthorization: mockUseAuthorization
}))
vi.mock('@/constants/config', () => ({
  CONFIG: {
    API_BASE: 'http://localhost:8000/api',
    ENVIRONMENT: 'development'
  }
}))

// Mock console methods to avoid noise in tests
const mockConsoleError = vi.spyOn(console, 'error').mockImplementation(() => {})

// Mock DOM APIs for download functionality
const mockCreateElement = vi.fn()
const mockAppendChild = vi.fn()
const mockRemoveChild = vi.fn()
const mockClick = vi.fn()
const mockCreateObjectURL = vi.fn()
const mockRevokeObjectURL = vi.fn()

Object.defineProperty(document, 'createElement', {
  value: mockCreateElement,
  writable: true
})
Object.defineProperty(document.body, 'appendChild', {
  value: mockAppendChild,
  writable: true
})
Object.defineProperty(document.body, 'removeChild', {
  value: mockRemoveChild,
  writable: true
})
Object.defineProperty(window.URL, 'createObjectURL', {
  value: mockCreateObjectURL,
  writable: true
})
Object.defineProperty(window.URL, 'revokeObjectURL', {
  value: mockRevokeObjectURL,
  writable: true
})

describe('useApiService', () => {
  const mockAxiosInstance = {
    request: vi.fn<(config: unknown) => Promise<MockResponse>>(),
    interceptors: {
      request: {
        use: vi.fn<
          (fulfilled: RequestFulfilled, rejected: RequestRejected) => number
        >()
      },
      response: {
        use: vi.fn<
          (fulfilled: ResponseFulfilled, rejected: ResponseRejected) => number
        >()
      }
    }
  }

  let useApiService: UseApiService

  beforeEach(async () => {
    vi.clearAllMocks()

    // Setup axios mock
    const mockedAxios = vi.mocked(axios)
    mockedAxios.create.mockReturnValue(
      mockAxiosInstance as unknown as ReturnType<typeof axios.create>
    )

    // Reset mock state
    mockKeycloak.authenticated = false
    mockKeycloak.token = null
    mockServerErrorBlockedRef.current = false

    // Reset useAuthorization mock to default
    mockUseAuthorization.mockReturnValue({
      setForbidden: mockSetForbidden,
      addErrorRef: mockAddErrorRef,
      setErrorStatus: mockSetErrorStatus,
      serverErrorBlockedRef: mockServerErrorBlockedRef
    })

    // Setup DOM element mock
    const mockElement = {
      href: '',
      setAttribute: vi.fn(),
      click: mockClick,
      parentNode: {
        removeChild: mockRemoveChild
      }
    }
    mockCreateElement.mockReturnValue(mockElement)
    mockCreateObjectURL.mockReturnValue('blob:mock-url')

    // Import the hook after mocks are set up
    const module = await import('../useApiService')
    useApiService = module.useApiService
  })

  afterEach(() => {
    vi.resetAllMocks()
    mockConsoleError.mockClear()
  })

  describe('Basic Setup', () => {
    it('should create axios instance with correct baseURL', () => {
      const result = useApiService()

      expect(axios.create).toHaveBeenCalledWith({
        baseURL: 'http://localhost:8000/api',
        timeout: 90000
      })
      expect(result).toBe(mockAxiosInstance)
    })

    it('should create axios instance with custom options', () => {
      // Caller-supplied opts override defaults — e.g. a longer timeout
      // for an export endpoint.
      const customOpts = { timeout: 5000 }
      const result = useApiService(customOpts)

      expect(axios.create).toHaveBeenCalledWith({
        baseURL: 'http://localhost:8000/api',
        timeout: 5000
      })
      expect(result).toBe(mockAxiosInstance)
    })

    it('should setup request and response interceptors', () => {
      useApiService()

      expect(mockAxiosInstance.interceptors.request.use).toHaveBeenCalled()
      expect(mockAxiosInstance.interceptors.response.use).toHaveBeenCalled()
    })
  })

  describe('Request Interceptor', () => {
    it('should add Authorization header when authenticated', () => {
      // useMemo is mocked globally

      mockKeycloak.authenticated = true
      mockKeycloak.token = 'mock-token'

      useApiService()

      const requestInterceptor =
        mockAxiosInstance.interceptors.request.use.mock.calls[0][0]
      const config: RequestConfigMock = { headers: {} }

      const result = requestInterceptor(config)

      if (result instanceof Promise) throw new Error('Request was rejected')
      expect(result.headers.Authorization).toBe('Bearer mock-token')
    })

    it('should not add Authorization header when not authenticated', () => {
      // useMemo is mocked globally

      mockKeycloak.authenticated = false

      useApiService()

      const requestInterceptor =
        mockAxiosInstance.interceptors.request.use.mock.calls[0][0]
      const config: RequestConfigMock = { headers: {} }

      const result = requestInterceptor(config)

      if (result instanceof Promise) throw new Error('Request was rejected')
      expect(result.headers.Authorization).toBeUndefined()
    })

    it('should handle request interceptor errors', async () => {
      // useMemo is mocked globally

      useApiService()

      const requestErrorHandler =
        mockAxiosInstance.interceptors.request.use.mock.calls[0][1]
      const error = new Error('Request error')

      await expect(() => requestErrorHandler(error)).rejects.toThrow(
        'Request error'
      )
    })

    it('should block requests when server is in error state', async () => {
      // useMemo is mocked globally

      mockServerErrorBlockedRef.current = true
      mockUseAuthorization.mockReturnValue({
        setForbidden: mockSetForbidden,
        addErrorRef: mockAddErrorRef,
        setErrorStatus: mockSetErrorStatus,
        serverErrorBlockedRef: mockServerErrorBlockedRef
      })

      useApiService()

      const requestInterceptor =
        mockAxiosInstance.interceptors.request.use.mock.calls[0][0]
      const config: RequestConfigMock = { headers: {} }

      await expect(() => requestInterceptor(config)).rejects.toThrow(
        'Blocked: server is in error state'
      )
    })

    it('should allow requests when server is not in error state', () => {
      // useMemo is mocked globally

      mockServerErrorBlockedRef.current = false
      mockUseAuthorization.mockReturnValue({
        setForbidden: mockSetForbidden,
        addErrorRef: mockAddErrorRef,
        setErrorStatus: mockSetErrorStatus,
        serverErrorBlockedRef: mockServerErrorBlockedRef
      })

      mockKeycloak.authenticated = true
      mockKeycloak.token = 'test-token'

      useApiService()

      const requestInterceptor =
        mockAxiosInstance.interceptors.request.use.mock.calls[0][0]
      const config = { headers: {} }

      const result = requestInterceptor(config)

      if (result instanceof Promise) throw new Error('Request was rejected')
      expect(result.headers.Authorization).toBe('Bearer test-token')
    })
  })

  describe('Response Interceptor', () => {
    it('should pass through successful responses', () => {
      // useMemo is mocked globally

      useApiService()

      const responseInterceptor =
        mockAxiosInstance.interceptors.response.use.mock.calls[0][0]
      const response = { data: { success: true }, status: 200 }

      const result = responseInterceptor(response)

      expect(result).toBe(response)
    })

    describe('Error Handling', () => {
      it('should log console error for 4xx errors (except 403)', async () => {
        // useMemo is mocked globally

        useApiService()

        const responseErrorHandler =
          mockAxiosInstance.interceptors.response.use.mock.calls[0][1]
        const error = {
          response: {
            status: 400,
            data: { message: 'Bad Request' }
          }
        }

        await expect(() => responseErrorHandler(error)).rejects.toThrow()
        expect(mockConsoleError).toHaveBeenCalledWith('API Error:', 400, {
          message: 'Bad Request'
        })
      })

      it('should show snackbar error in development environment', async () => {
        // useMemo is mocked globally

        useApiService()

        const responseErrorHandler =
          mockAxiosInstance.interceptors.response.use.mock.calls[0][1]
        const error = {
          response: {
            status: 404,
            data: { message: 'Not Found' }
          }
        }

        await expect(() => responseErrorHandler(error)).rejects.toThrow()
        expect(mockEnqueueSnackbar).toHaveBeenCalledWith('404 error', {
          autoHideDuration: 5000,
          variant: 'error'
        })
      })

      it('should show the API detail in the snackbar when present', async () => {
        useApiService()

        const responseErrorHandler =
          mockAxiosInstance.interceptors.response.use.mock.calls[0][1]
        const error = {
          response: {
            status: 400,
            data: { detail: 'Quantity must be positive' }
          }
        }

        await expect(() => responseErrorHandler(error)).rejects.toThrow()
        expect(mockEnqueueSnackbar).toHaveBeenCalledWith(
          'Quantity must be positive',
          {
            autoHideDuration: 5000,
            variant: 'error'
          }
        )
      })

      it('should handle 403 forbidden errors by setting forbidden state', async () => {
        // useMemo is mocked globally

        useApiService()

        const responseErrorHandler =
          mockAxiosInstance.interceptors.response.use.mock.calls[0][1]
        const error = {
          response: {
            status: 403,
            data: { message: 'Forbidden' }
          }
        }

        await expect(() => responseErrorHandler(error)).rejects.toThrow()
        expect(mockSetForbidden).toHaveBeenCalledWith(true)
        expect(mockConsoleError).toHaveBeenCalledWith('API Error:', 403, {
          message: 'Forbidden'
        })
        expect(mockEnqueueSnackbar).not.toHaveBeenCalled()
      })

      it('should not set forbidden state when the request handles its own 403', async () => {
        useApiService()

        const responseErrorHandler =
          mockAxiosInstance.interceptors.response.use.mock.calls[0][1]
        const error = {
          config: { skipForbiddenRedirect: true },
          response: { status: 403, data: { message: 'Forbidden' } }
        }

        await expect(responseErrorHandler(error)).rejects.toBe(error)
        expect(mockSetForbidden).not.toHaveBeenCalled()
      })

      it('should handle 500 errors by setting error status', async () => {
        // useMemo is mocked globally

        useApiService()

        const responseErrorHandler =
          mockAxiosInstance.interceptors.response.use.mock.calls[0][1]
        const error = {
          response: {
            status: 500,
            data: { detail: 'Internal Server Error' }
          }
        }

        await expect(() => responseErrorHandler(error)).rejects.toThrow()
        expect(mockSetErrorStatus).toHaveBeenCalledWith(500)
        expect(mockConsoleError).toHaveBeenCalledWith('API Error:', 500, {
          detail: 'Internal Server Error'
        })
        expect(mockEnqueueSnackbar).not.toHaveBeenCalled()
      })

      it('should handle network errors without response', async () => {
        // useMemo is mocked globally

        useApiService()

        const responseErrorHandler =
          mockAxiosInstance.interceptors.response.use.mock.calls[0][1]
        const error = {
          message: 'Network Error'
        }

        await expect(() => responseErrorHandler(error)).rejects.toThrow()
        expect(mockConsoleError).not.toHaveBeenCalled()
        expect(mockEnqueueSnackbar).not.toHaveBeenCalled()
        expect(mockSetForbidden).not.toHaveBeenCalled()
      })
    })

    describe('Reference Number Extraction', () => {
      it('should extract reference number from response body', async () => {
        // useMemo is mocked globally

        useApiService()

        const responseErrorHandler =
          mockAxiosInstance.interceptors.response.use.mock.calls[0][1]
        const error = {
          response: {
            status: 500,
            data: {
              detail: 'Internal Server Error',
              reference_number: 'ref-abc-123'
            }
          }
        }

        await expect(() => responseErrorHandler(error)).rejects.toThrow()
        expect(mockAddErrorRef).toHaveBeenCalledWith('ref-abc-123')
      })

      it('should extract reference number from response header', async () => {
        // useMemo is mocked globally

        useApiService()

        const responseErrorHandler =
          mockAxiosInstance.interceptors.response.use.mock.calls[0][1]
        const error = {
          response: {
            status: 500,
            data: { detail: 'Internal Server Error' },
            headers: {
              'x-correlation-id': 'correlation-xyz-789'
            }
          }
        }

        await expect(() => responseErrorHandler(error)).rejects.toThrow()
        expect(mockAddErrorRef).toHaveBeenCalledWith('correlation-xyz-789')
      })

      it('should prefer reference_number from body over header', async () => {
        // useMemo is mocked globally

        useApiService()

        const responseErrorHandler =
          mockAxiosInstance.interceptors.response.use.mock.calls[0][1]
        const error = {
          response: {
            status: 500,
            data: {
              detail: 'Internal Server Error',
              reference_number: 'body-ref-123'
            },
            headers: {
              'x-correlation-id': 'header-ref-456'
            }
          }
        }

        await expect(() => responseErrorHandler(error)).rejects.toThrow()
        expect(mockAddErrorRef).toHaveBeenCalledWith('body-ref-123')
      })

      it('should handle missing reference number gracefully', async () => {
        // useMemo is mocked globally

        useApiService()

        const responseErrorHandler =
          mockAxiosInstance.interceptors.response.use.mock.calls[0][1]
        const error = {
          response: {
            status: 500,
            data: { detail: 'Internal Server Error' }
          }
        }

        await expect(() => responseErrorHandler(error)).rejects.toThrow()
        expect(mockAddErrorRef).not.toHaveBeenCalled()
      })

      it('should extract reference number for 422 validation errors', async () => {
        // useMemo is mocked globally

        useApiService()

        const responseErrorHandler =
          mockAxiosInstance.interceptors.response.use.mock.calls[0][1]
        const error = {
          response: {
            status: 422,
            data: {
              message: 'Validation failed',
              reference_number: 'validation-ref-999'
            }
          }
        }

        await expect(() => responseErrorHandler(error)).rejects.toThrow()
        expect(mockAddErrorRef).toHaveBeenCalledWith('validation-ref-999')
      })

      it('should extract reference number for 403 errors', async () => {
        // useMemo is mocked globally

        useApiService()

        const responseErrorHandler =
          mockAxiosInstance.interceptors.response.use.mock.calls[0][1]
        const error = {
          response: {
            status: 403,
            data: {
              message: 'Forbidden',
              reference_number: 'forbidden-ref-111'
            }
          }
        }

        await expect(() => responseErrorHandler(error)).rejects.toThrow()
        expect(mockAddErrorRef).toHaveBeenCalledWith('forbidden-ref-111')
        expect(mockSetForbidden).toHaveBeenCalledWith(true)
      })

      it('should handle non-string reference numbers', async () => {
        // useMemo is mocked globally

        useApiService()

        const responseErrorHandler =
          mockAxiosInstance.interceptors.response.use.mock.calls[0][1]
        const error = {
          response: {
            status: 500,
            data: {
              detail: 'Internal Server Error',
              reference_number: 12345
            }
          }
        }

        await expect(() => responseErrorHandler(error)).rejects.toThrow()
        expect(mockAddErrorRef).not.toHaveBeenCalled()
      })

      it('should handle non-object response data', async () => {
        // useMemo is mocked globally

        useApiService()

        const responseErrorHandler =
          mockAxiosInstance.interceptors.response.use.mock.calls[0][1]
        const error = {
          response: {
            status: 500,
            data: 'Internal Server Error'
          }
        }

        await expect(() => responseErrorHandler(error)).rejects.toThrow()
        expect(mockAddErrorRef).not.toHaveBeenCalled()
      })
    })
  })

  describe('Download Functionality', () => {
    it('should handle successful download with filename from content-disposition', async () => {
      // useMemo is mocked globally

      const mockBlobData = new Blob(['test file content'])
      const mockResponse = {
        data: mockBlobData,
        headers: {
          'content-disposition': 'attachment; filename="test-file.pdf"'
        }
      }

      mockAxiosInstance.request.mockResolvedValue(mockResponse)
      const apiService = useApiService()

      await apiService.download({
        url: '/test-download',
        method: 'get',
        params: { id: 1 },
        data: {}
      })

      expect(mockAxiosInstance.request).toHaveBeenCalledWith({
        url: '/test-download',
        method: 'get',
        params: { id: 1 },
        data: {},
        responseType: 'blob'
      })

      expect(mockCreateObjectURL).toHaveBeenCalledWith(expect.any(Blob))
      expect(mockCreateElement).toHaveBeenCalledWith('a')
      expect(mockAppendChild).toHaveBeenCalled()
      expect(mockClick).toHaveBeenCalled()
      expect(mockRemoveChild).toHaveBeenCalled()
      expect(mockRevokeObjectURL).toHaveBeenCalledWith('blob:mock-url')
    })

    it('should use default filename when content-disposition is missing', async () => {
      // useMemo is mocked globally

      const mockBlobData = new Blob(['test file content'])
      const mockResponse = {
        data: mockBlobData,
        headers: {}
      }

      mockAxiosInstance.request.mockResolvedValue(mockResponse)
      const apiService = useApiService()

      await apiService.download({
        url: '/reports/compliance'
      })

      expect(mockAxiosInstance.request).toHaveBeenCalledWith({
        url: '/reports/compliance',
        method: 'get',
        params: {},
        data: {},
        responseType: 'blob'
      })

      // Should use generated default filename
      const mockElement = mockCreateElement.mock.results[0].value
      const expectedDate = new Date().toISOString().substring(0, 10)
      expect(mockElement.setAttribute).toHaveBeenCalledWith(
        'download',
        `BC-LCFS-${expectedDate}.compliance`
      )
    })

    it('should pass through a non-get download method', async () => {
      mockAxiosInstance.request.mockResolvedValue({
        data: new Blob(['export']),
        headers: {}
      })
      const apiService = useApiService()

      await apiService.download({
        url: '/reports/export',
        method: 'post',
        data: { year: 2024 }
      })

      expect(mockAxiosInstance.request).toHaveBeenCalledWith({
        url: '/reports/export',
        method: 'post',
        params: {},
        data: { year: 2024 },
        responseType: 'blob'
      })
    })

    it('should fall back to a default filename when content-disposition has no quoted filename', async () => {
      mockAxiosInstance.request.mockResolvedValue({
        data: new Blob(['content']),
        headers: {
          'content-disposition': 'attachment; filename=unquoted.csv'
        }
      })
      const apiService = useApiService()

      await apiService.download({ url: '/reports/export.csv' })

      const mockElement = mockCreateElement.mock.results[0].value
      const expectedDate = new Date().toISOString().substring(0, 10)
      expect(mockElement.setAttribute).toHaveBeenCalledWith(
        'download',
        `BC-LCFS-${expectedDate}.export.csv`
      )
    })

    it('should handle download errors', async () => {
      // useMemo is mocked globally

      const error = new Error('Download failed')
      mockAxiosInstance.request.mockRejectedValue(error)
      const apiService = useApiService()

      await expect(
        apiService.download({
          url: '/test-download'
        })
      ).rejects.toThrow('Download failed')

      expect(mockConsoleError).not.toHaveBeenCalled()
      expect(mockCreateObjectURL).not.toHaveBeenCalled()
      expect(mockCreateElement).not.toHaveBeenCalled()
    })
  })

  describe('Edge Cases', () => {
    it('should handle empty options object', () => {
      // useMemo is mocked globally

      useApiService({})

      expect(axios.create).toHaveBeenCalledWith({
        baseURL: 'http://localhost:8000/api',
        timeout: 90000
      })
    })

    it('should handle null options', () => {
      // useMemo is mocked globally

      Reflect.apply(useApiService, undefined, [null])

      expect(axios.create).toHaveBeenCalledWith({
        baseURL: 'http://localhost:8000/api',
        timeout: 90000
      })
    })

    it('should handle undefined token', () => {
      // useMemo is mocked globally

      mockKeycloak.authenticated = true
      mockKeycloak.token = undefined

      useApiService()

      const requestInterceptor =
        mockAxiosInstance.interceptors.request.use.mock.calls[0][0]
      const config: RequestConfigMock = { headers: {} }

      const result = requestInterceptor(config)

      if (result instanceof Promise) throw new Error('Request was rejected')
      expect(result.headers.Authorization).toBe('Bearer undefined')
    })
  })
})
