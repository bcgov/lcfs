export const roles = {
  government: 'Government',
  supplier: 'Supplier',
  administrator: 'Administrator',
  system_admin: 'System Admin',
  analyst: 'Analyst',
  compliance_manager: 'Compliance Manager',
  director: 'Director',
  manage_users: 'Manage Users',
  transfers: 'Transfer',
  compliance_reporting: 'Compliance Reporting',
  signing_authority: 'Signing Authority',
  read_only: 'Read Only',
  ci_applicant: 'CI Applicant',
  ia_proponent: 'IA Proponent',
  ia_analyst: 'IA Analyst',
  ia_manager: 'IA Manager',
  ia_signer: 'IA Signer',
  lcjfip_applicant: 'LCJFIP Applicant',
  lcjfip_administrator: 'LCJFIP Administrator'
} as const

export type RoleName = (typeof roles)[keyof typeof roles]

export const idirGeneralRoles: RoleName[] = [
  roles.director,
  roles.analyst,
  roles.compliance_manager,
  roles.administrator,
  roles.system_admin
]

export const bceidTransactionRoles: RoleName[] = [
  roles.compliance_reporting,
  roles.ia_proponent,
  roles.ia_signer,
  roles.transfers
]

export const bceidComplianceReportRoles: RoleName[] = [
  roles.compliance_reporting,
  roles.signing_authority
]

export const govRoles: RoleName[] = [
  roles.government,
  roles.administrator,
  roles.system_admin,
  roles.analyst,
  roles.compliance_manager,
  roles.director,
  roles.ia_analyst,
  roles.ia_manager
]

export const nonGovRoles: RoleName[] = [
  roles.supplier,
  roles.manage_users,
  roles.transfers,
  roles.compliance_reporting,
  roles.signing_authority,
  roles.read_only,
  roles.ci_applicant,
  roles.ia_proponent,
  roles.ia_signer,
  roles.lcjfip_applicant,
  roles.lcjfip_administrator
]

// Roles that can see the LCJFIP tab and page (#5488): BCeID applicants and
// administrators, and the IDIR staff who run incentive programs.
export const lcjfipBceidRoles: RoleName[] = [
  roles.lcjfip_applicant,
  roles.lcjfip_administrator
]

export const lcjfipIdirRoles: RoleName[] = [
  roles.ia_analyst,
  roles.ia_manager,
  roles.director
]

export const formatDelegatedRoleLabel = (role: string): string => {
  const roleLabels: Record<string, string> = {
    Analyst: 'Analyst',
    Manager: 'Compliance Manager'
  }
  return roleLabels[role] || role
}
