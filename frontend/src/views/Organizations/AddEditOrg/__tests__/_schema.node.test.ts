import { describe, it, expect } from 'vite-plus/test'
import { schemaValidation, createValidationSchema } from '../_schema'

describe('Organization Form Schema Validation', () => {
  // Mock organization types data
  const mockOrgTypes: Array<{
    organizationTypeId: number
    orgType: string
    description: string
    isBceidUser: boolean
  }> = [
    {
      organizationTypeId: 1,
      orgType: 'fuel_supplier',
      description: 'Fuel supplier',
      isBceidUser: true
    },
    {
      organizationTypeId: 2,
      orgType: 'aggregator',
      description: 'Aggregator',
      isBceidUser: true
    },
    {
      organizationTypeId: 3,
      orgType: 'fuel_producer',
      description: 'Fuel producer, fuel code applicant',
      isBceidUser: false
    },
    {
      organizationTypeId: 4,
      orgType: 'exempted_supplier',
      description: 'Exempted supplier',
      isBceidUser: false
    },
    {
      organizationTypeId: 5,
      orgType: 'initiative_agreement_holder',
      description: 'Initiative agreement holder',
      isBceidUser: false
    },
    {
      organizationTypeId: 7,
      orgType: 'lcjfip',
      description: 'Low Carbon Jet fuel Incentive Program',
      isBceidUser: true
    }
  ]

  // Test legacy static schema
  describe('Legacy Static Schema', () => {
    it('validates correct form data without errors', async () => {
      const validData = {
        orgLegalName: 'Test Company Inc.',
        orgOperatingName: 'Test Co',
        orgEmailAddress: 'test@example.com',
        orgPhoneNumber: '(604) 123-4567',
        orgTypeIds: ['1'],
        orgRegForTransfers: '1',
        orgStreetAddress: '123 Test St',
        orgCity: 'Vancouver',
        orgPostalCodeZipCode: 'V6B3K9',
        hasEarlyIssuance: 'true',
        orgCreditTradingEnabled: 'true'
      }

      await expect(schemaValidation.validate(validData)).resolves.not.toThrow()
    })
  })

  // Test dynamic schema for BCeID organization types
  describe('Dynamic Schema - BCeID Organizations', () => {
    const bceidSchema = createValidationSchema(mockOrgTypes, ['1']) // Fuel supplier

    it('validates BCeID org with all required fields', async () => {
      const validData = {
        orgLegalName: 'Test Company Inc.',
        orgOperatingName: 'Test Co',
        orgEmailAddress: 'test@example.com',
        orgPhoneNumber: '(604) 123-4567',
        orgTypeIds: ['1'],
        orgRegForTransfers: '1',
        orgStreetAddress: '123 Test St',
        orgCity: 'Vancouver',
        orgPostalCodeZipCode: 'V6B3K9',
        hasEarlyIssuance: 'yes'
      }

      await expect(bceidSchema.validate(validData)).resolves.not.toThrow()
    })

    it('requires phone number for BCeID org types', async () => {
      const invalidData = {
        orgLegalName: 'Test Company Inc.',
        orgOperatingName: 'Test Co',
        orgEmailAddress: 'test@example.com',
        // orgPhoneNumber: '(604) 123-4567', // Missing phone
        orgTypeIds: ['1'],
        orgRegForTransfers: '1',
        orgStreetAddress: '123 Test St',
        orgCity: 'Vancouver',
        orgPostalCodeZipCode: 'V6B3K9',
        hasEarlyIssuance: 'yes'
      }

      await expect(bceidSchema.validate(invalidData)).rejects.toThrow(
        'Phone number is required.'
      )
    })

    it('requires address fields for BCeID org types', async () => {
      const invalidData = {
        orgLegalName: 'Test Company Inc.',
        orgOperatingName: 'Test Co',
        orgEmailAddress: 'test@example.com',
        orgPhoneNumber: '(604) 123-4567',
        orgTypeIds: ['1'],
        orgRegForTransfers: '1',
        // orgStreetAddress: '123 Test St', // Missing address
        orgCity: 'Vancouver',
        orgPostalCodeZipCode: 'V6B3K9',
        hasEarlyIssuance: 'yes'
      }

      await expect(bceidSchema.validate(invalidData)).rejects.toThrow(
        'Street address / PO box is required.'
      )
    })
  })

  // Test dynamic schema for non-BCeID organization types
  describe('Dynamic Schema - Non-BCeID Organizations', () => {
    const nonBceidSchema = createValidationSchema(mockOrgTypes, ['4']) // Exempted supplier

    it('validates non-BCeID org with minimal required fields', async () => {
      const validData = {
        orgLegalName: 'Test Producer Inc.',
        orgOperatingName: 'Test Producer',
        orgEmailAddress: 'producer@example.com',
        orgTypeIds: ['4'],
        orgRegForTransfers: '1',
        hasEarlyIssuance: 'no'
      }

      await expect(nonBceidSchema.validate(validData)).resolves.not.toThrow()
    })

    it('does not require phone number for non-BCeID org types', async () => {
      const validData = {
        orgLegalName: 'Test Producer Inc.',
        orgOperatingName: 'Test Producer',
        orgEmailAddress: 'producer@example.com',
        orgTypeIds: ['4'],
        orgRegForTransfers: '1',
        hasEarlyIssuance: 'no'
        // No phone number provided
      }

      await expect(nonBceidSchema.validate(validData)).resolves.not.toThrow()
    })

    it('does not require address fields for non-BCeID org types', async () => {
      const validData = {
        orgLegalName: 'Test Producer Inc.',
        orgOperatingName: 'Test Producer',
        orgEmailAddress: 'producer@example.com',
        orgTypeIds: ['4'],
        orgRegForTransfers: '1',
        hasEarlyIssuance: 'no'
        // No address fields provided
      }

      await expect(nonBceidSchema.validate(validData)).resolves.not.toThrow()
    })

    it('still requires email for non-BCeID org types', async () => {
      const invalidData = {
        orgLegalName: 'Test Producer Inc.',
        orgOperatingName: 'Test Producer',
        // orgEmailAddress: 'producer@example.com', // Missing email
        orgTypeIds: ['4'],
        orgRegForTransfers: '1',
        hasEarlyIssuance: 'no'
      }

      await expect(nonBceidSchema.validate(invalidData)).rejects.toThrow(
        'Email address is required.'
      )
    })

    it('validates optional phone number format when provided', async () => {
      const invalidData = {
        orgLegalName: 'Test Producer Inc.',
        orgOperatingName: 'Test Producer',
        orgEmailAddress: 'producer@example.com',
        orgPhoneNumber: 'invalid-phone-format!',
        orgTypeIds: ['4'],
        orgRegForTransfers: '1',
        hasEarlyIssuance: 'no'
      }

      await expect(nonBceidSchema.validate(invalidData)).rejects.toThrow(
        'Invalid phone number format.'
      )
    })

    it('validates optional postal code format when provided', async () => {
      const invalidData = {
        orgLegalName: 'Test Producer Inc.',
        orgOperatingName: 'Test Producer',
        orgEmailAddress: 'producer@example.com',
        orgTypeIds: ['4'],
        orgRegForTransfers: '1',
        orgCity: 'Vancouver',
        orgPostalCodeZipCode: 'INVALID-FORMAT',
        hasEarlyIssuance: 'no'
      }

      await expect(nonBceidSchema.validate(invalidData)).rejects.toThrow(
        'Please enter a valid postal / ZIP code.'
      )
    })
  })

  // Test cross-org-type validation scenarios
  describe('Validation Scenarios', () => {
    it('allows unchanged legacy values on edit but rejects changed invalid values', async () => {
      const original = {
        orgPhoneNumber: 'legacy / phone',
        orgPostalCodeZipCode: 'old/postal',
        orgHeadOfficePostalCodeZipCode: 'legacy/postal'
      }
      const values = {
        orgLegalName: 'Test Org',
        orgOperatingName: 'Test Org',
        orgEmailAddress: 'test@example.com',
        orgTypeIds: ['3'],
        orgRegForTransfers: '1',
        orgHeadOfficeStreetAddress: '1 Test Street',
        orgHeadOfficeCity: 'Test City',
        hasEarlyIssuance: 'no',
        ...original
      }
      const schema = createValidationSchema(mockOrgTypes, ['3'], original)
      await expect(schema.validate(values)).resolves.not.toThrow()
      for (const field of Object.keys(original)) {
        await expect(
          schema.validate({ ...values, [field]: 'changed/invalid' })
        ).rejects.toThrow()
      }
      await expect(
        createValidationSchema(mockOrgTypes, ['3']).validate(values)
      ).rejects.toThrow()
    })

    it('requires head office and makes service address optional for fuel producers', async () => {
      const schema = createValidationSchema(mockOrgTypes, ['3'])
      const validData = {
        orgLegalName: 'Test Producer Inc.',
        orgOperatingName: 'Test Producer',
        orgEmailAddress: 'producer@example.com',
        orgTypeIds: ['3'],
        orgRegForTransfers: '1',
        orgHeadOfficeStreetAddress: '1 International Way',
        orgHeadOfficeCity: 'Seattle',
        orgHeadOfficePostalCodeZipCode: '98101',
        orgHeadOfficeCountry: 'United States',
        hasEarlyIssuance: 'no'
      }

      await expect(schema.validate(validData)).resolves.not.toThrow()
      await expect(
        schema.validate({ ...validData, orgHeadOfficeStreetAddress: '' })
      ).rejects.toThrow('Head office street address is required.')
    })

    it('requires head office and makes service address optional for LCJFIP', async () => {
      const schema = createValidationSchema(mockOrgTypes, ['7'])
      const validData = {
        orgLegalName: 'Test LCJFIP Inc.',
        orgOperatingName: 'Test LCJFIP',
        orgEmailAddress: 'lcjfip@example.com',
        orgPhoneNumber: '+33 1 23 45 67 89',
        orgTypeIds: ['7'],
        orgRegForTransfers: '1',
        orgHeadOfficeStreetAddress: '10 Rue Internationale',
        orgHeadOfficeCity: 'Paris',
        orgHeadOfficePostalCodeZipCode: '75001',
        orgHeadOfficeCountry: 'France',
        hasEarlyIssuance: 'no'
      }

      await expect(schema.validate(validData)).resolves.not.toThrow()
    })

    it('accepts international phone and postal formats and retains Canadian formats', async () => {
      const schema = createValidationSchema(mockOrgTypes, ['3'])
      const internationalData = {
        orgLegalName: 'Test Producer Inc.',
        orgOperatingName: 'Test Producer',
        orgEmailAddress: 'producer@example.com',
        orgPhoneNumber: '+44 20 7946 0958',
        orgTypeIds: ['3'],
        orgRegForTransfers: '1',
        orgHeadOfficeStreetAddress: '10 Downing Street',
        orgHeadOfficeCity: 'London',
        orgHeadOfficePostalCodeZipCode: 'SW1A 2AA',
        hasEarlyIssuance: 'no'
      }
      await expect(schema.validate(internationalData)).resolves.not.toThrow()

      await expect(
        schema.validate({
          ...internationalData,
          orgPhoneNumber: '(604) 555-1234',
          orgHeadOfficePostalCodeZipCode: 'V6B 3K9'
        })
      ).resolves.not.toThrow()
    })

    it('accepts head office postal codes up to 30 characters but keeps service postal codes Canadian or US', async () => {
      const schema = createValidationSchema(mockOrgTypes, ['3'])
      const validData = {
        orgLegalName: 'Test Org',
        orgOperatingName: 'Test Org',
        orgEmailAddress: 'test@example.com',
        orgTypeIds: ['3'],
        orgRegForTransfers: '1',
        orgHeadOfficeStreetAddress: '1 Test Street',
        orgHeadOfficeCity: 'Test City',
        orgHeadOfficePostalCodeZipCode: 'A'.repeat(30),
        hasEarlyIssuance: 'no'
      }

      await expect(schema.validate(validData)).resolves.not.toThrow()
      await expect(
        schema.validate({
          ...validData,
          orgHeadOfficePostalCodeZipCode: 'A'.repeat(31)
        })
      ).rejects.toThrow('Please enter a valid postal / ZIP code.')
      await expect(
        schema.validate({ ...validData, orgPostalCodeZipCode: 'SW1A 2AA' })
      ).rejects.toThrow('Please enter a valid postal / ZIP code.')
    })

    it('validates switching from BCeID to non-BCeID type', async () => {
      const bceidSchema = createValidationSchema(mockOrgTypes, ['1'])
      const nonBceidSchema = createValidationSchema(mockOrgTypes, ['4'])

      // Start with BCeID data (all required fields filled)
      const bceidData = {
        orgLegalName: 'Test Company Inc.',
        orgOperatingName: 'Test Co',
        orgEmailAddress: 'test@example.com',
        orgPhoneNumber: '(604) 123-4567',
        orgTypeIds: ['1'],
        orgRegForTransfers: '1',
        orgStreetAddress: '123 Test St',
        orgCity: 'Vancouver',
        orgPostalCodeZipCode: 'V6B3K9',
        hasEarlyIssuance: 'yes'
      }

      await expect(bceidSchema.validate(bceidData)).resolves.not.toThrow()

      // Switch to non-BCeID type - should still pass even with address/phone
      const nonBceidData = { ...bceidData, orgTypeIds: ['4'] }
      await expect(nonBceidSchema.validate(nonBceidData)).resolves.not.toThrow()
    })

    it('validates switching from non-BCeID to BCeID type', async () => {
      const nonBceidSchema = createValidationSchema(mockOrgTypes, ['4'])
      const bceidSchema = createValidationSchema(mockOrgTypes, ['1'])

      // Start with minimal non-BCeID data
      const nonBceidData = {
        orgLegalName: 'Test Producer Inc.',
        orgOperatingName: 'Test Producer',
        orgEmailAddress: 'producer@example.com',
        orgTypeIds: ['4'],
        orgRegForTransfers: '1',
        hasEarlyIssuance: 'no'
      }

      await expect(nonBceidSchema.validate(nonBceidData)).resolves.not.toThrow()

      // Switch to BCeID type - should fail due to missing required fields
      const bceidData = { ...nonBceidData, orgTypeIds: ['1'] }
      await expect(bceidSchema.validate(bceidData)).rejects.toThrow()
    })

    it('applies BCeID rules when any selected type is a BCeID type', async () => {
      // fuel producer (non-BCeID) + fuel supplier (BCeID) => BCeID rules
      const mixedSchema = createValidationSchema(mockOrgTypes, ['3', '1'])
      const missingPhone = {
        orgLegalName: 'Test Company Inc.',
        orgOperatingName: 'Test Co',
        orgEmailAddress: 'test@example.com',
        orgTypeIds: ['3', '1'],
        orgRegForTransfers: '1',
        orgStreetAddress: '123 Test St',
        orgCity: 'Vancouver',
        orgPostalCodeZipCode: 'V6B3K9',
        hasEarlyIssuance: 'yes'
      }
      await expect(mixedSchema.validate(missingPhone)).rejects.toThrow(
        'Phone number is required.'
      )
    })

    it('requires at least one organization type', async () => {
      const schema = createValidationSchema(mockOrgTypes, [])
      const noTypes = {
        orgLegalName: 'Test Company Inc.',
        orgOperatingName: 'Test Co',
        orgEmailAddress: 'test@example.com',
        orgPhoneNumber: '(604) 123-4567',
        orgTypeIds: [],
        orgRegForTransfers: '1',
        orgStreetAddress: '123 Test St',
        orgCity: 'Vancouver',
        orgPostalCodeZipCode: 'V6B3K9',
        hasEarlyIssuance: 'yes'
      }
      await expect(schema.validate(noTypes)).rejects.toThrow(
        'At least one organization type is required.'
      )
    })
  })
})
