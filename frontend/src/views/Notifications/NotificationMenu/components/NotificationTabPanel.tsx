import PropTypes from 'prop-types'
import BCBox from '@/components/BCBox'
import type { BCBoxProps } from '@/components/BCBox'
import type { ReactNode } from 'react'

type NotificationTabPanelProps = Omit<BCBoxProps, 'ref'> & {
  children?: ReactNode
  value: number
  index: number
}

export function NotificationTabPanel(props: NotificationTabPanelProps) {
  const { children, value, index, ...other } = props

  return (
    <BCBox
      component="div"
      role="NotificationTabPanel"
      hidden={value !== index}
      id={`full-width-NotificationTabPanel-${index}`}
      aria-labelledby={`full-width-tab-${index}`}
      {...other}
    >
      {value === index && <BCBox sx={{ p: 3 }}>{children}</BCBox>}
    </BCBox>
  )
}

Object.assign(NotificationTabPanel, {
  propTypes: {
    children: PropTypes.node,
    index: PropTypes.number.isRequired,
    value: PropTypes.number.isRequired
  }
})
