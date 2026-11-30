import * as Yup from 'yup'
import { roles } from '@/constants/roles'
import { PHONE_REGEX } from '@/constants/common'

type Translate = (key: string) => string

// Schema for form validation
export const userInfoSchema = (userType: string) =>
  Yup.object({
    firstName: Yup.string().required('First name is required.'),
    lastName: Yup.string().required('Last name is required.'),
    jobTitle:
      userType === 'bceid'
        ? Yup.string().optional()
        : Yup.string().required('Job title is required.'),
    userName: Yup.string().required('User name is required'),
    keycloakEmail: Yup.string()
      .required('Email address is required.')
      .email('Please enter a valid email address.'),
    altEmail: Yup.string()
      .email('Please enter a valid email address.')
      .optional(),
    phone: Yup.string()
      .matches(PHONE_REGEX, 'Phone number is not valid')
      .nullable(),
    mobilePhone: Yup.string()
      .matches(PHONE_REGEX, 'Phone number is not valid')
      .nullable(),
    status: Yup.string(),
    adminRole: Yup.array<Yup.AnyObject, string>(),
    idirRole: Yup.string().test(
      'director-ia-conflict',
      'Director cannot be combined with IA analyst or IA manager roles.',
      function (idirRole) {
        const { iaRole } = this.parent
        if (idirRole === roles.director.toLowerCase() && iaRole) {
          return false
        }
        return true
      }
    ),
    iaRole: Yup.string(),
    bceidRoles: Yup.array<Yup.AnyObject, string>(),
    readOnly: Yup.string()
  })

type UserTextField = {
  name: keyof Pick<
    UserFormValues,
    | 'firstName'
    | 'lastName'
    | 'jobTitle'
    | 'userName'
    | 'keycloakEmail'
    | 'altEmail'
    | 'phone'
    | 'mobilePhone'
  >
  label: string
  optional?: boolean
}

export const idirTextFields = (t: Translate): UserTextField[] => [
  {
    name: 'firstName',
    label: t('admin:userForm.firstName')
  },
  {
    name: 'lastName',
    label: t('admin:userForm.lastName')
  },
  {
    name: 'jobTitle',
    label: t('admin:userForm.jobTitle')
  },
  {
    name: 'userName',
    label: t('admin:userForm.idirUserName')
  },
  {
    name: 'keycloakEmail',
    label: t('admin:userForm.email')
  },
  {
    name: 'phone',
    label: t('admin:userForm.phone'),
    optional: true
  },
  {
    name: 'mobilePhone',
    label: t('admin:userForm.mobilePhone'),
    optional: true
  }
]
export const bceidTextFields = (t: Translate): UserTextField[] => [
  {
    name: 'firstName',
    label: t('admin:userForm.firstName')
  },
  {
    name: 'lastName',
    label: t('admin:userForm.lastName')
  },
  {
    name: 'jobTitle',
    label: t('admin:userForm.jobTitle'),
    optional: true
  },
  {
    name: 'userName',
    label: t('admin:userForm.bceidUserName')
  },
  {
    name: 'keycloakEmail',
    label: t('admin:userForm.bceidEmail')
  },
  {
    name: 'altEmail',
    label: t('admin:userForm.bceidAltEmail'),
    optional: true
  },
  {
    name: 'phone',
    label: t('admin:userForm.phone'),
    optional: true
  },
  {
    name: 'mobilePhone',
    label: t('admin:userForm.mobilePhone'),
    optional: true
  }
]

export type UserFormValues = {
  userProfileID: string
  firstName: string
  lastName: string
  jobTitle: string
  userName: string
  keycloakEmail: string
  altEmail: string
  phone: string
  mobile: string
  mobilePhone?: string | null
  status: 'Active' | 'Inactive'
  adminRole: string[]
  idirRole: string
  iaRole: string
  bceidRoles: string[]
  readOnly: string
}

export const defaultValues: UserFormValues = {
  userProfileID: '',
  firstName: '',
  lastName: '',
  jobTitle: '',
  userName: '',
  keycloakEmail: '',
  altEmail: '',
  phone: '',
  mobile: '',
  status: 'Active',
  adminRole: [],
  idirRole: '',
  iaRole: '',
  bceidRoles: [],
  readOnly: ''
}

export const statusOptions = (t: Translate) => [
  {
    label: t('admin:userForm.activeLabel'),
    value: 'Active'
  },
  {
    label: t('admin:userForm.inactiveLabel'),
    value: 'Inactive'
  }
]

const toOption = (role: string, t: Translate) => ({
  label: role,
  header: role,
  text: t(`admin:userForm.${role.toLowerCase().replace(/ /g, '_')}`),
  value: role.toLowerCase()
})

export const adminRoleOptions = (t: Translate) => [
  toOption(roles.administrator, t),
  {
    label: 'System admin',
    header: 'System admin',
    text: t('admin:userForm.system_admin'),
    // roles.system_admin is 'System Admin'; lowercase matches RoleEnum.SYSTEM_ADMIN.value.lower()
    value: roles.system_admin.toLowerCase()
  }
]

// Mutually exclusive: Director | Analyst | Compliance Manager
export const idirRoleOptions = (t: Translate) => [
  toOption(roles.director, t),
  toOption(roles.analyst, t),
  toOption(roles.compliance_manager, t)
]

// Mutually exclusive: IA Analyst | IA Manager. Cannot be combined with Director.
export const iaRoleOptions = (t: Translate) => [
  toOption(roles.ia_analyst, t),
  toOption(roles.ia_manager, t)
]

// Org-controllable roles (#4565): assignable only when the organization has
// them enabled. Manage Users and Signing Authority are always available.
export const ORG_CONTROLLABLE_ROLES = [
  roles.transfers,
  roles.compliance_reporting,
  roles.ci_applicant,
  roles.ia_proponent,
  roles.lcjfip_applicant
]

// Government-assigned roles that ride on a parent org-controllable role.
export const DEPENDENT_BCEID_ROLES = {
  [roles.ia_proponent]: roles.ia_signer,
  [roles.lcjfip_applicant]: roles.lcjfip_administrator
}

// Lowercase role values assignable given the org's available roles.
// A null availableRoles (org not loaded) means "no filtering".
export const allowedBceidRoleValues = (
  availableRoles: string[] | null | undefined
) => {
  if (availableRoles == null) {
    return null
  }
  const allowed: string[] = [
    roles.manage_users,
    roles.signing_authority,
    roles.read_only,
    ...ORG_CONTROLLABLE_ROLES.filter((role) => availableRoles.includes(role))
  ]
  Object.entries(DEPENDENT_BCEID_ROLES).forEach(([parent, dependent]) => {
    if (allowed.includes(parent)) {
      allowed.push(dependent)
    }
  })
  return allowed.map((role) => role.toLowerCase())
}

// Dependent roles (IA Signer, LCJFIP Administrator) are excluded here — they
// are rendered separately, indented under their parent role.
export const bceidRoleOptions = (
  t: Translate,
  availableRoles: string[] | null = null
) => {
  const allowed = allowedBceidRoleValues(availableRoles)
  return [
    roles.manage_users,
    roles.transfers,
    roles.compliance_reporting,
    roles.signing_authority,
    roles.ci_applicant,
    roles.ia_proponent,
    roles.lcjfip_applicant
  ]
    .filter((role) => allowed == null || allowed.includes(role.toLowerCase()))
    .map((role) => toOption(role, t))
}

// Only shown when a government user edits a BCeID user
export const iaSignerOption = (t: Translate) => toOption(roles.ia_signer, t)
export const lcjfipAdministratorOption = (t: Translate) =>
  toOption(roles.lcjfip_administrator, t)
