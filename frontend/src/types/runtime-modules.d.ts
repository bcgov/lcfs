declare module '*public/config/config' {
  import type { LcfsWindowConfig } from '@/constants/config'

  export const config: LcfsWindowConfig

  const windowConfig: LcfsWindowConfig
  export default windowConfig
}
