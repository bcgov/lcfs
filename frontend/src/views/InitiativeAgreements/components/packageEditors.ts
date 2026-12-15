import { roles } from '@/constants/roles'

// Analysts and managers edit an agreement package's content; in a Draft
// (#5552) and inside a change order (#5555) the Director does too. The API
// enforces the same rule, so this only hides controls that would be
// refused. Most controls read it from the API instead (canEditPackage);
// this remains for the change-order-only ones.
export const PACKAGE_EDITOR_ROLES = [roles.ia_analyst, roles.ia_manager]

export const packageEditorRoles = (inChangeOrder: boolean) =>
  inChangeOrder
    ? [...PACKAGE_EDITOR_ROLES, roles.director]
    : PACKAGE_EDITOR_ROLES
