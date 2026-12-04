import * as Yup from 'yup'

type OrganizationType = {
  organizationTypeId: number
  orgType?: string | null
  isBceidUser?: boolean | null
}
type OrganizationTypeId = string | number
type OriginalValues = Record<string, unknown>

const SPECIAL_ADDRESS_TYPE_KEYS = new Set(['fuel_producer', 'lcjfip'])

export const isSpecialAddressOrganization = (
  selectedOrgTypes: Array<Pick<OrganizationType, 'orgType'>>
) =>
  selectedOrgTypes.length > 0 &&
  selectedOrgTypes.every((type) =>
    SPECIAL_ADDRESS_TYPE_KEYS.has(type.orgType ?? '')
  )

const phoneFormat = /^[0-9()+.\-\s]+(?:\s*(?:x|ext\.?|#)\s*[0-9]+)?$/i
const servicePostalCodeFormat =
  /^(\d{5}-\d{4}|\d{5}|[A-Z]\d[A-Z]\s?\d[A-Z]\d)$/i
const headOfficePostalCodeFormat = /^[A-Za-z0-9][A-Za-z0-9\s-]{0,29}$/

// Dynamic schema function based on the selected organization types
export const createValidationSchema = (
  orgTypes: OrganizationType[] = [],
  selectedOrgTypeIds: OrganizationTypeId[] = [],
  originalValues: OriginalValues = {}
) => {
  // Find the selected organization types
  const selectedIds = selectedOrgTypeIds.map((id) => parseInt(String(id), 10))
  const selectedOrgTypes = orgTypes.filter((type) =>
    selectedIds.includes(type.organizationTypeId)
  )

  // BCeID rules apply when any selected org type is a BCeID type
  const requiresBCeID =
    selectedOrgTypes.length === 0 ||
    selectedOrgTypes.some((type) => type.isBceidUser) // Default to true for safety
  const requiresSpecialAddress = isSpecialAddressOrganization(selectedOrgTypes)
  const matchesOrUnchanged = (
    value: string | null | undefined,
    field: string,
    pattern: RegExp
  ) => !value || value === originalValues[field] || pattern.test(value)

  return Yup.object({
    orgLegalName: Yup.string().required(
      'Legal name of organization is required.'
    ),
    orgOperatingName: Yup.string().required(
      'Operating name of organization is required.'
    ),
    orgContactName: Yup.string().nullable(),
    orgEmailAddress: Yup.string()
      .required('Email address is required.')
      .email('Please enter a valid email address.'),
    orgPhoneNumber: requiresBCeID
      ? Yup.string()
          .required('Phone number is required.')
          .test('phone-format', 'Invalid phone number format.', (value) =>
            matchesOrUnchanged(value, 'orgPhoneNumber', phoneFormat)
          )
          .max(50, 'Phone number is too long.')
      : Yup.string()
          .test('phone-format', 'Invalid phone number format.', (value) =>
            matchesOrUnchanged(value, 'orgPhoneNumber', phoneFormat)
          )
          .max(50, 'Phone number is too long.')
          .nullable(),
    orgTypeIds: Yup.array()
      .of(Yup.string())
      .min(1, 'At least one organization type is required.'),
    availableRoles: Yup.array().of(Yup.string()),
    orgRegForTransfers: Yup.string().required(
      'Registered for transfers is required.'
    ),
    orgStreetAddress:
      requiresBCeID && !requiresSpecialAddress
        ? Yup.string().required('Street address / PO box is required.')
        : Yup.string().nullable(),
    orgCity:
      requiresBCeID && !requiresSpecialAddress
        ? Yup.string().required('City is required.')
        : Yup.string().nullable(),
    orgPostalCodeZipCode:
      requiresBCeID && !requiresSpecialAddress
        ? Yup.string()
            .required('Postal / ZIP code is required.')
            .test(
              'postal-code-format',
              'Please enter a valid postal / ZIP code.',
              (value) =>
                matchesOrUnchanged(
                  value,
                  'orgPostalCodeZipCode',
                  servicePostalCodeFormat
                )
            )
        : Yup.string()
            .test(
              'postal-code-format',
              'Please enter a valid postal / ZIP code.',
              (value) =>
                matchesOrUnchanged(
                  value,
                  'orgPostalCodeZipCode',
                  servicePostalCodeFormat
                )
            )
            .nullable(),
    orgHeadOfficeStreetAddress: requiresSpecialAddress
      ? Yup.string().required('Head office street address is required.')
      : Yup.string().nullable(),
    orgHeadOfficeCity: requiresSpecialAddress
      ? Yup.string().required('Head office city is required.')
      : Yup.string().nullable(),
    orgHeadOfficeProvince: Yup.string().nullable(),
    orgHeadOfficeCountry: Yup.string().nullable(),
    orgHeadOfficePostalCodeZipCode: requiresSpecialAddress
      ? Yup.string()
          .required('Head office postal / ZIP code is required.')
          .test(
            'postal-code-format',
            'Please enter a valid postal / ZIP code.',
            (value) =>
              matchesOrUnchanged(
                value,
                'orgHeadOfficePostalCodeZipCode',
                headOfficePostalCodeFormat
              )
          )
          .max(30, 'Postal / ZIP code is too long.')
      : Yup.string()
          .test(
            'postal-code-format',
            'Please enter a valid postal / ZIP code.',
            (value) =>
              matchesOrUnchanged(
                value,
                'orgHeadOfficePostalCodeZipCode',
                headOfficePostalCodeFormat
              )
          )
          .max(30, 'Postal / ZIP code is too long.')
          .nullable()
  })
}

export const schemaValidation = createValidationSchema([], [])
