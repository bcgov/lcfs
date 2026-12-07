// Pure logic for the folder tree's drag and drop (#4925, phase 3).
// Kept free of React so the interesting decisions — what a drop means,
// which targets are legal, how the tree transforms optimistically — are
// unit-testable without simulating pointer gestures.

export const DOC_PREFIX = 'doc-'
export const FOLDER_PREFIX = 'folder-'
export const ROOT_DROP_ID = 'root'

export interface DocumentTreeDocument {
  documentId: number
  fileName: string
  fileSize: number
  createDate: string | null
  createUser?: string | null
  displayName?: string | null
  uploadingOrganizationCode?: string | null
  // False when the caller may only download the item (#5516): a BCeID
  // user sees government folders and files without their controls.
  canManage?: boolean
}

export interface DocumentTreeFolder {
  folderId: number
  name: string
  parentFolderId: number | null
  sortOrder: number
  isSystem: boolean
  canDelete: boolean
  documentCount: number
  documents: DocumentTreeDocument[]
  children: DocumentTreeFolder[]
  canManage?: boolean
}

export interface DocumentTree {
  folders: DocumentTreeFolder[]
  rootDocuments: DocumentTreeDocument[]
}

type ParsedId =
  | { kind: 'root' }
  | { kind: 'doc'; id: number }
  | { kind: 'folder'; id: number }
  | { kind: 'unknown' }

export type DropDescriptor =
  | { type: 'moveDocuments'; documentIds: number[]; folderId: number | null }
  | { type: 'moveFolder'; folderId: number; parentFolderId: number | null }

export const docDragId = (documentId: number | string): string =>
  `${DOC_PREFIX}${documentId}`
export const folderDragId = (folderId: number): string =>
  `${FOLDER_PREFIX}${folderId}`

const parseId = (id: string | number): ParsedId => {
  if (id === ROOT_DROP_ID) return { kind: 'root' }
  if (String(id).startsWith(DOC_PREFIX)) {
    return { kind: 'doc', id: Number(String(id).slice(DOC_PREFIX.length)) }
  }
  if (String(id).startsWith(FOLDER_PREFIX)) {
    return {
      kind: 'folder',
      id: Number(String(id).slice(FOLDER_PREFIX.length))
    }
  }
  return { kind: 'unknown' }
}

export const flattenFolders = (
  folders: DocumentTreeFolder[] | null | undefined,
  acc: DocumentTreeFolder[] = []
): DocumentTreeFolder[] => {
  for (const folder of folders ?? []) {
    acc.push(folder)
    flattenFolders(folder.children, acc)
  }
  return acc
}

export const collectDescendantFolderIds = (
  folders: DocumentTreeFolder[] | null | undefined,
  folderId: number
): Set<number> => {
  const byParent = new Map<number | null, number[]>()
  for (const folder of flattenFolders(folders)) {
    const key = folder.parentFolderId ?? null
    const siblings = byParent.get(key) ?? []
    siblings.push(folder.folderId)
    byParent.set(key, siblings)
  }
  const result = new Set<number>()
  const frontier = [folderId]
  while (frontier.length) {
    const current = frontier.pop()
    if (current === undefined) continue
    for (const child of byParent.get(current) ?? []) {
      result.add(child)
      frontier.push(child)
    }
  }
  return result
}

export const findFolderOfDocument = (
  tree: DocumentTree | null | undefined,
  documentId: number
): number | null => {
  for (const folder of flattenFolders(tree?.folders)) {
    if (folder.documents?.some((d) => d.documentId === documentId)) {
      return folder.folderId
    }
  }
  return null
}

/**
 * Translate a finished drag into a mutation descriptor, or null when the
 * drop changes nothing or is illegal (a folder into itself or its own
 * subtree). selectedDocumentIds lets a multi-selection travel as one unit
 * when the dragged file is part of it.
 */
export const resolveDrop = ({
  activeId,
  overId,
  tree,
  selectedDocumentIds = []
}: {
  activeId: string | number
  overId: string | number | null | undefined
  tree: DocumentTree | null | undefined
  selectedDocumentIds?: number[]
}): DropDescriptor | null => {
  if (!overId) return null
  const active = parseId(activeId)
  const over = parseId(overId)
  const targetFolderId =
    over.kind === 'root' ? null : over.kind === 'folder' ? over.id : null
  if (over.kind === 'doc' || over.kind === 'unknown') return null

  if (active.kind === 'doc') {
    const documentIds = selectedDocumentIds.includes(active.id)
      ? selectedDocumentIds
      : [active.id]
    const unmoved = documentIds.every(
      (id) => findFolderOfDocument(tree, id) === targetFolderId
    )
    if (unmoved) return null
    return { type: 'moveDocuments', documentIds, folderId: targetFolderId }
  }

  if (active.kind === 'folder') {
    if (targetFolderId === active.id) return null
    if (
      targetFolderId !== null &&
      collectDescendantFolderIds(tree?.folders, active.id).has(targetFolderId)
    ) {
      return null
    }
    const current = flattenFolders(tree?.folders).find(
      (f) => f.folderId === active.id
    )
    if ((current?.parentFolderId ?? null) === targetFolderId) return null
    return {
      type: 'moveFolder',
      folderId: active.id,
      parentFolderId: targetFolderId
    }
  }

  return null
}

const rebuild = (
  flat: DocumentTreeFolder[],
  rootDocuments: DocumentTreeDocument[]
): DocumentTree => {
  const nodes = new Map<number, DocumentTreeFolder>()
  for (const folder of flat) {
    nodes.set(folder.folderId, { ...folder, children: [], documentCount: 0 })
  }
  const roots: DocumentTreeFolder[] = []
  for (const folder of flat) {
    const node = nodes.get(folder.folderId)!
    const parent =
      folder.parentFolderId != null ? nodes.get(folder.parentFolderId) : null
    if (parent) {
      parent.children.push(node)
    } else {
      roots.push(node)
    }
  }
  const rollup = (node: DocumentTreeFolder): number => {
    node.documentCount =
      (node.documents?.length ?? 0) +
      node.children.reduce((sum, child) => sum + rollup(child), 0)
    return node.documentCount
  }
  roots.forEach(rollup)
  return { folders: roots, rootDocuments }
}

/** Optimistic transform: move documents into a folder (or root: null). */
export const applyDocumentMove = (
  tree: DocumentTree,
  documentIds: number[],
  folderId: number | null
): DocumentTree => {
  const moving = new Set<number | string>(documentIds)
  const moved: DocumentTreeDocument[] = []
  const flat = flattenFolders(tree?.folders).map((folder) => {
    const kept: DocumentTreeDocument[] = []
    for (const doc of folder.documents ?? []) {
      if (moving.has(doc.documentId)) {
        moved.push(doc)
      } else {
        kept.push(doc)
      }
    }
    return { ...folder, documents: kept }
  })
  const rootKept: DocumentTreeDocument[] = []
  for (const doc of tree?.rootDocuments ?? []) {
    if (moving.has(doc.documentId)) {
      moved.push(doc)
    } else {
      rootKept.push(doc)
    }
  }
  if (folderId === null) {
    return rebuild(flat, [...rootKept, ...moved])
  }
  const withTarget = flat.map((folder) =>
    folder.folderId === folderId
      ? { ...folder, documents: [...folder.documents, ...moved] }
      : folder
  )
  return rebuild(withTarget, rootKept)
}

/** Optimistic transform: reparent a folder (parentFolderId null = root). */
export const applyFolderMove = (
  tree: DocumentTree,
  folderId: number,
  parentFolderId: number | null
): DocumentTree => {
  const flat = flattenFolders(tree?.folders).map((folder) =>
    folder.folderId === folderId ? { ...folder, parentFolderId } : folder
  )
  return rebuild(flat, tree?.rootDocuments ?? [])
}

/** The inverse moves needed to undo a document move, grouped by the
 * folder each document previously sat in. */
export const invertDocumentMove = (
  treeBefore: DocumentTree,
  documentIds: number[]
): Array<{ folderId: number | null; documentIds: number[] }> => {
  const groups = new Map<
    number | 'root',
    { folderId: number | null; documentIds: number[] }
  >()
  for (const documentId of documentIds) {
    const from = findFolderOfDocument(treeBefore, documentId)
    const key = from ?? 'root'
    const group = groups.get(key)
    if (group) {
      group.documentIds.push(documentId)
    } else {
      groups.set(key, { folderId: from, documentIds: [documentId] })
    }
  }
  return [...groups.values()]
}
