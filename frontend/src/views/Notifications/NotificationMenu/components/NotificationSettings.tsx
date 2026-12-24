import { roles } from '@/constants/roles'
import { Role } from '@/components/Role'

// Import user-type-specific components
import BCeIDNotificationSettings from './BCeIDNotificationSettings'
import IDIRAnalystNotificationSettings from './IDIRAnalystNotificationSettings'
import IDIRComplianceManagerNotificationSettings from './IDIRComplianceManagerNotificationSettings'
import IDIRDirectorNotificationSettings from './IDIRDirectorNotificationSettings'
import IDIRIAAnalystNotificationSettings from './IDIRIAAnalystNotificationSettings'
import IDIRIAManagerNotificationSettings from './IDIRIAManagerNotificationSettings'

export const NotificationSettings = () => {
  return (
    <>
      {/* BCeID User */}
      <Role roles={[roles.supplier, roles.ci_applicant]}>
        <BCeIDNotificationSettings />
      </Role>

      {/* IDIR Director */}
      <Role roles={[roles.director]}>
        <IDIRDirectorNotificationSettings />
      </Role>

      {/* IDIR Compliance Manager */}
      <Role roles={[roles.compliance_manager]}>
        <IDIRComplianceManagerNotificationSettings />
      </Role>

      {/* IDIR Analyst */}
      <Role roles={[roles.analyst]}>
        <IDIRAnalystNotificationSettings />
      </Role>

      {/* IDIR IA Manager */}
      <Role roles={[roles.ia_manager]}>
        <IDIRIAManagerNotificationSettings />
      </Role>

      {/* IDIR IA Analyst */}
      <Role roles={[roles.ia_analyst]}>
        <IDIRIAAnalystNotificationSettings />
      </Role>
    </>
  )
}
