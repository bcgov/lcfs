import { useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { Controller, useForm } from 'react-hook-form'
import type { Control } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import { yupResolver } from '@hookform/resolvers/yup'
import * as Yup from 'yup'
import { format, isValid, parseISO } from 'date-fns'
import Autocomplete from '@mui/material/Autocomplete'
import Grid2 from '@mui/material/Grid2'
import InputLabel from '@mui/material/InputLabel'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import { DatePicker } from '@mui/x-date-pickers/DatePicker'
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome'
import { faFloppyDisk } from '@fortawesome/free-solid-svg-icons'
import BCAlert from '@/components/BCAlert'
import BCButton from '@/components/BCButton'
import { BCFormText } from '@/components/BCForm/BCFormText'
import BCTypography from '@/components/BCTypography'
import {
  useCreateAgreement,
  useUpdateAgreement
} from '@/hooks/useInitiativeAgreements'
import type { InitiativeAgreementProfile } from '@/hooks/useInitiativeAgreements'
import { useOrganizationNames } from '@/hooks/useOrganizations'

const IA_HOLDER_ORG_FILTER = 'initiative_agreement_holder'

const DATE_FORMAT = 'yyyy-MM-dd'

interface EditableAgreement {
  initiativeAgreementId: number | string
  organization?: { organizationId?: number; name?: string | null } | null
  iaCode?: string | null
  title?: string | null
  projectLocation?: string | null
  projectDescription?: string | null
  agreementStartDate?: string | null
  agreementEndDate?: string | null
}

interface AgreementFormValues {
  organizationId?: number | null
  iaCode: string
  title?: string
  projectLocation?: string
  projectDescription?: string
  agreementStartDate?: string
  agreementEndDate?: string
}

interface OrganizationSummary {
  organizationId: number
  name?: string | null
  operatingName?: string | null
}

interface ErrorWithDisplayMessage {
  response?: { data?: { detail?: ReactNode } }
  message?: ReactNode
}

const getErrorDetail = (error: unknown): ReactNode | undefined => {
  const typedError = error as ErrorWithDisplayMessage
  return typedError?.response?.data?.detail || typedError?.message
}

interface AgreementEditFormProps {
  // Without an agreement this is the new-agreement form.
  agreement?: EditableAgreement | null
  onCancel: () => void
  // Called with the code saved and, when creating, the new agreement.
  onSaved: (code: string, saved: InitiativeAgreementProfile) => void
}

const toDate = (value: string | null | undefined) => {
  const parsed = value ? parseISO(value) : null
  return parsed && isValid(parsed) ? parsed : null
}

const toIsoString = (date: Date | null) =>
  date && isValid(date) ? format(date, DATE_FORMAT) : ''

const FieldLabel = ({
  htmlFor,
  children,
  optional
}: {
  htmlFor?: string
  children: ReactNode
  optional?: boolean
}) => (
  <InputLabel htmlFor={htmlFor} component="label" className="form-label">
    <BCTypography variant="label" component="span">
      {children}:&nbsp;
      {optional && (
        <span className="optional" style={{ fontWeight: 'normal' }}>
          (optional)
        </span>
      )}
    </BCTypography>
  </InputLabel>
)

const toFormValues = (
  agreement: EditableAgreement | null | undefined
): AgreementFormValues => ({
  organizationId: null,
  iaCode: agreement?.iaCode ?? '',
  title: agreement?.title ?? '',
  projectLocation: agreement?.projectLocation ?? '',
  projectDescription: agreement?.projectDescription ?? '',
  agreementStartDate: agreement?.agreementStartDate ?? '',
  agreementEndDate: agreement?.agreementEndDate ?? ''
})

const blankToNull = (value: string) => value.trim() || null

// Only shown when the organization is unset, so the list is fetched then.
const OrganizationPicker = ({
  control,
  required
}: {
  control: Control<AgreementFormValues, undefined, AgreementFormValues>
  required: boolean
}) => {
  const { t } = useTranslation(['initiativeAgreement'])
  const { data: orgNames = [], isLoading } =
    useOrganizationNames<OrganizationSummary>(null, {
      orgFilter: IA_HOLDER_ORG_FILTER
    })
  const options = useMemo(
    () =>
      [...orgNames]
        .map((org) => ({
          id: org.organizationId,
          label: org.name || org.operatingName || `#${org.organizationId}`
        }))
        .sort((a, b) => a.label.localeCompare(b.label)),
    [orgNames]
  )

  return (
    <Controller
      name="organizationId"
      control={control}
      render={({ field, fieldState }) => (
        <>
          <FieldLabel htmlFor="organizationId" optional={!required}>
            {t('initiativeAgreement:create.organizationLabel')}
          </FieldLabel>
          <Autocomplete
            id="organizationId"
            options={options}
            loading={isLoading}
            value={options.find((option) => option.id === field.value) ?? null}
            isOptionEqualToValue={(option, val) => option.id === val?.id}
            onChange={(_event, value) => field.onChange(value?.id ?? null)}
            onBlur={field.onBlur}
            noOptionsText={t('initiativeAgreement:create.noOrganizations')}
            renderInput={(params) => (
              <TextField
                {...params}
                error={!!fieldState.error}
                helperText={fieldState.error?.message}
                inputProps={{
                  ...params.inputProps,
                  'data-test': 'agreement-organization-picker'
                }}
              />
            )}
          />
        </>
      )}
    />
  )
}

// Without an agreement this is the new-agreement form; with one, it edits it.
export const AgreementEditForm = ({
  agreement = null,
  onCancel,
  onSaved
}: AgreementEditFormProps) => {
  const { t } = useTranslation(['common', 'initiativeAgreement'])
  const [error, setError] = useState<ReactNode>('')
  const isCreate = !agreement

  // Not called while creating, when there is no agreement to update.
  const { mutate: updateAgreement, isPending: isUpdating } = useUpdateAgreement(
    agreement?.initiativeAgreementId ?? ''
  )
  const { mutate: createAgreement, isPending: isCreating } =
    useCreateAgreement()
  const isPending = isCreating || isUpdating

  // Older agreements may have been saved without an organization (#5186);
  // once set it is read-only, because issued credits go to it.
  const needsOrganization = !agreement?.organization

  const schema = Yup.object({
    organizationId: Yup.number()
      .nullable()
      .test(
        'required-when-creating',
        t('initiativeAgreement:create.organizationRequired'),
        (value) => !isCreate || value != null
      ),
    iaCode: Yup.string()
      .trim()
      .max(50, t('initiativeAgreement:edit.tooLong', { max: 50 }))
      .required(t('initiativeAgreement:edit.codeRequired')),
    title: Yup.string().max(
      500,
      t('initiativeAgreement:edit.tooLong', { max: 500 })
    ),
    projectLocation: Yup.string(),
    projectDescription: Yup.string(),
    agreementStartDate: Yup.string(),
    agreementEndDate: Yup.string().test(
      'not-before-start',
      t('initiativeAgreement:edit.endBeforeStart'),
      function (end) {
        const start = this.parent.agreementStartDate
        return !end || !start || end >= start
      }
    )
  })

  const { control, handleSubmit } = useForm<
    AgreementFormValues,
    undefined,
    AgreementFormValues
  >({
    resolver: yupResolver(schema),
    mode: 'onChange',
    defaultValues: toFormValues(agreement)
  })

  const onSubmit = (values: AgreementFormValues) => {
    setError('')
    const code = values.iaCode.trim()
    const details = {
      iaCode: code,
      title: blankToNull(values.title!),
      projectLocation: blankToNull(values.projectLocation!),
      projectDescription: blankToNull(values.projectDescription!),
      agreementStartDate: values.agreementStartDate || null,
      agreementEndDate: values.agreementEndDate || null
    }
    const callbacks = {
      onSuccess: (saved: InitiativeAgreementProfile) => onSaved(code, saved),
      onError: (err: unknown) =>
        setError(
          getErrorDetail(err) ||
            t(
              isCreate
                ? 'initiativeAgreement:create.failed'
                : 'initiativeAgreement:edit.failed'
            )
        )
    }

    if (isCreate) {
      // The schema requires the organization when creating.
      createAgreement(
        { organizationId: values.organizationId!, ...details },
        callbacks
      )
      return
    }
    updateAgreement(
      {
        ...(values.organizationId != null && {
          organizationId: values.organizationId
        }),
        ...details
      },
      callbacks
    )
  }

  const dateField = (
    name: 'agreementStartDate' | 'agreementEndDate',
    label: string
  ) => (
    <Controller
      name={name}
      control={control}
      render={({ field, fieldState }) => (
        <>
          <FieldLabel htmlFor={name} optional>
            {label}
          </FieldLabel>
          <DatePicker
            value={toDate(field.value)}
            onChange={(date) => field.onChange(toIsoString(date))}
            onClose={field.onBlur}
            format={DATE_FORMAT}
            slotProps={{
              textField: {
                id: name,
                name: field.name,
                inputRef: field.ref,
                onBlur: field.onBlur,
                fullWidth: true,
                variant: 'outlined',
                error: !!fieldState.error,
                helperText: fieldState.error?.message,
                inputProps: { 'data-test': name, placeholder: 'yyyy-mm-dd' }
              }
            }}
          />
        </>
      )}
    />
  )

  return (
    <form
      onSubmit={handleSubmit(onSubmit)}
      noValidate
      data-test={isCreate ? 'agreement-create-form' : 'agreement-edit-form'}
    >
      {error && (
        <BCAlert
          data-test={
            isCreate ? 'create-agreement-error' : 'edit-agreement-error'
          }
          severity="error"
        >
          {error}
        </BCAlert>
      )}

      <Grid2 container spacing={3}>
        <Grid2 size={12}>
          {needsOrganization ? (
            <OrganizationPicker control={control} required={isCreate} />
          ) : (
            <>
              <FieldLabel>
                {t('initiativeAgreement:create.organizationLabel')}
              </FieldLabel>
              <BCTypography variant="body4" data-test="agreement-organization">
                {agreement?.organization?.name}
              </BCTypography>
            </>
          )}
        </Grid2>

        <Grid2 size={{ xs: 12, md: 6 }}>
          <BCFormText<AgreementFormValues>
            name="iaCode"
            control={control}
            label={t('initiativeAgreement:create.codeLabel')}
          />
        </Grid2>

        <Grid2 size={12}>
          <BCFormText<AgreementFormValues>
            name="title"
            control={control}
            label={t('initiativeAgreement:create.titleLabel')}
            optional
          />
        </Grid2>

        <Grid2 size={{ xs: 12, md: 6 }}>
          {dateField(
            'agreementStartDate',
            t('initiativeAgreement:create.startLabel')
          )}
        </Grid2>
        <Grid2 size={{ xs: 12, md: 6 }}>
          {dateField(
            'agreementEndDate',
            t('initiativeAgreement:create.endLabel')
          )}
        </Grid2>

        <Grid2 size={12}>
          <BCFormText<AgreementFormValues>
            name="projectLocation"
            control={control}
            label={t('initiativeAgreement:create.locationLabel')}
            optional
          />
        </Grid2>

        <Grid2 size={12}>
          <BCFormText<AgreementFormValues>
            name="projectDescription"
            control={control}
            label={t('initiativeAgreement:edit.descriptionLabel')}
            optional
            multiline
            rows={4}
          />
        </Grid2>
      </Grid2>

      <Stack direction="row" spacing={2} mt={3}>
        <BCButton
          type="submit"
          variant="contained"
          size="medium"
          color="primary"
          data-test="save-agreement"
          isLoading={isPending}
          startIcon={
            <FontAwesomeIcon icon={faFloppyDisk} className="small-icon" />
          }
        >
          <BCTypography variant="button">{t('common:saveBtn')}</BCTypography>
        </BCButton>
        <BCButton
          type="button"
          variant="outlined"
          color="primary"
          data-test="cancel-agreement-edit"
          disabled={isPending}
          onClick={onCancel}
        >
          <BCTypography variant="subtitle2" textTransform="none">
            {t('common:cancelBtn')}
          </BCTypography>
        </BCButton>
      </Stack>
    </form>
  )
}

export default AgreementEditForm
