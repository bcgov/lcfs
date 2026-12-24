import type { BCPaginationOptions } from '@/components/BCDataGrid/types'
import {
  getSessionPagination,
  gridCacheKey,
  writeGridCache
} from '@/utils/grid/sessionGridCache'
import { defaultActionsSortModel } from './designatedActionsConfig'

export const ALL_ACTIONS_GRID_KEY = 'all-designated-actions-grid'

// The status a designated action shows while it waits for the Director's
// decision (#5017).
export const AWAITING_DIRECTOR_STATUS = 'Recommended by manager'

const statusFilter = {
  filterType: 'text',
  type: 'equals',
  filter: AWAITING_DIRECTOR_STATUS
}

export const AWAITING_DIRECTOR_FILTERS = [
  { field: 'currentStatus', ...statusFilter }
]

/** Presets the Designated actions tab to what awaits the Director. The tab
 * restores its filter and its paging separately, so both are set. */
export const presetAwaitingDirector = () => {
  const paging = getSessionPagination(ALL_ACTIONS_GRID_KEY, {
    page: 1,
    size: 10,
    sortOrders: defaultActionsSortModel,
    filters: []
  } as BCPaginationOptions)
  writeGridCache(gridCacheKey(ALL_ACTIONS_GRID_KEY, 'filter'), {
    currentStatus: statusFilter
  })
  writeGridCache(gridCacheKey(ALL_ACTIONS_GRID_KEY, 'pagination'), {
    ...paging,
    page: 1,
    filters: AWAITING_DIRECTOR_FILTERS
  })
}
