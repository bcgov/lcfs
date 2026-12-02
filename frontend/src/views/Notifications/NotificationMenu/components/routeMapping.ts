import { ROUTES } from '@/routes/routes'

type NotificationUser = {
  isGovernmentUser?: boolean
  [key: string]: unknown
}

export const routesMapping = (
  currentUser?: NotificationUser
): Record<string, string> => ({
  Transfer: ROUTES.TRANSFERS.VIEW,
  AdminAdjustment: currentUser?.isGovernmentUser
    ? ROUTES.TRANSACTIONS.ADMIN_ADJUSTMENT.VIEW
    : ROUTES.TRANSACTIONS.ADMIN_ADJUSTMENT.ORG_VIEW,
  InitiativeAgreement: currentUser?.isGovernmentUser
    ? ROUTES.TRANSACTIONS.INITIATIVE_AGREEMENT.VIEW
    : ROUTES.TRANSACTIONS.INITIATIVE_AGREEMENT.ORG_VIEW,
  ComplianceReport: ROUTES.REPORTS.VIEW,
  ciApplication: ROUTES.CI_APPLICATIONS.EDIT,
  'CI Application': ROUTES.CI_APPLICATIONS.EDIT,
  'CI Application Recommended': ROUTES.CI_APPLICATIONS.EDIT,
  'CI Application Director Approved': ROUTES.CI_APPLICATIONS.EDIT,
  'CI Application Director Returned': ROUTES.CI_APPLICATIONS.EDIT,
  'CI Application Submitted': ROUTES.CI_APPLICATIONS.EDIT,
  'Fuel Code': ROUTES.FUEL_CODES.EDIT,
  'Fuel Code Status Update': ROUTES.FUEL_CODES.EDIT,
  'Fuel Code Recommended': ROUTES.FUEL_CODES.EDIT,
  'Fuel Code Approved': ROUTES.FUEL_CODES.EDIT,
  'Fuel Code Draft': ROUTES.FUEL_CODES.EDIT,
  'Fuel Code Returned': ROUTES.FUEL_CODES.EDIT
})
