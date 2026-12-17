import type { ReactNode } from 'react'
import type { ButtonProps } from '@mui/material/Button'
import BCButton from '@/components/BCButton'

type CommentActionButtonProps = Omit<ButtonProps, 'color' | 'children'> & {
  children: ReactNode
  color?: 'primary' | 'error'
}

const CommentActionButton = ({
  children,
  color = 'primary',
  ...props
}: CommentActionButtonProps) => (
  <BCButton
    {...props}
    type="button"
    variant="outlined"
    size="small"
    color={color}
    sx={{
      height: 'auto',
      minHeight: 26,
      minWidth: 'auto',
      py: 0.25,
      px: 1.5,
      fontSize: '0.8125rem',
      lineHeight: 1.4
    }}
  >
    {children}
  </BCButton>
)

export default CommentActionButton
