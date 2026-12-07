type ActionSortItem = { field: string; direction: 'asc' | 'desc' }

export const defaultActionsSortModel: ActionSortItem[] = [
  { field: 'updateDate', direction: 'desc' }
]
