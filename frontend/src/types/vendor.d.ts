declare module 'autosuggest-highlight/parse' {
  export interface ParsedMatch {
    text: string
    highlight: boolean
  }

  export default function parse(
    text: string,
    matches: Array<[number, number]>
  ): ParsedMatch[]
}

declare module 'autosuggest-highlight/match' {
  export default function match(
    text: string,
    query: string,
    options?: Record<string, unknown>
  ): Array<[number, number]>
}

declare module 'papaparse' {
  interface ParseResult<T> {
    data: T[]
    errors: { type: string; code: string; message: string; row?: number }[]
    meta: Record<string, unknown>
  }
  const Papa: {
    parse<T = Record<string, unknown>>(
      input: string | File,
      config?: {
        header?: boolean
        skipEmptyLines?: boolean | 'greedy'
        complete?: (results: ParseResult<T>) => void
        error?: (error: Error) => void
        [key: string]: unknown
      }
    ): ParseResult<T> | void
    unparse(data: readonly unknown[], options?: Record<string, unknown>): string
  }
  export default Papa
}

declare module 'lodash/startCase' {
  export default function startCase(value?: string): string
}

declare module 'lodash' {
  export function debounce<TArgs extends unknown[], TResult>(
    func: (...args: TArgs) => TResult,
    wait?: number
  ): (...args: TArgs) => void
}

declare module 'react-input-mask' {
  import type { ComponentType, InputHTMLAttributes, ReactNode } from 'react'

  interface InputMaskProps extends Omit<
    InputHTMLAttributes<HTMLInputElement>,
    'children'
  > {
    mask?: string | Array<string | RegExp>
    maskChar?: string | null
    formatChars?: Record<string, string>
    children?: (props: InputHTMLAttributes<HTMLInputElement>) => ReactNode
  }

  const InputMask: ComponentType<InputMaskProps>
  export default InputMask
}

declare module 'chroma-js' {
  interface ChromaColor {
    rgb(): number[]
  }

  export default function chroma(color: string): ChromaColor
}

declare module 'mammoth/mammoth.browser' {
  interface MammothHtmlResult {
    value: string
  }

  const mammoth: {
    convertToHtml(input: {
      arrayBuffer: ArrayBuffer
    }): Promise<MammothHtmlResult>
  }

  export default mammoth
}

declare module 'swagger-ui-react' {
  import type { ComponentType } from 'react'

  export interface SwaggerUIRequest {
    headers: Record<string, string>
    [key: string]: unknown
  }

  export interface SwaggerUIProps {
    url?: string
    spec?: string
    requestInterceptor?: (request: SwaggerUIRequest) => SwaggerUIRequest
  }

  const SwaggerUI: ComponentType<SwaggerUIProps>
  export default SwaggerUI
}
