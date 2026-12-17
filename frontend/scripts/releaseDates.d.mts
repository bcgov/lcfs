export type ReleaseDateMap = Record<string, string>

export interface ReleaseNoteEntry {
  version?: string
  tag?: string
  date: string
}

export function parseReleaseDates(logLines: string[]): ReleaseDateMap
export function serializeReleaseDates(dates: ReleaseDateMap): string
export function parseReleaseDatesArg(value: string | undefined): ReleaseDateMap
export function applyReleaseDates<T extends ReleaseNoteEntry>(
  entries: T[],
  dates: ReleaseDateMap
): {
  entries: T[]
  changes: Array<{ tag: string | undefined; from: string; to: string }>
}
