import type { ReactNode } from 'react'
import Svg, { Circle, Path } from 'react-native-svg'

// UI line icons: 24pt grid, round caps, drawn in the colour of the text around them.
interface IconProps {
  color: string
  size?: number
}

function LineIcon({ color, size = 22, strokeWidth, children }: IconProps & { strokeWidth: number; children: ReactNode }) {
  return (
    <Svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke={color}
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
      accessible={false}
    >
      {children}
    </Svg>
  )
}

// Back, for the navy icon button.
export function ChevronLeftIcon(props: IconProps) {
  return (
    <LineIcon {...props} strokeWidth={2.4}>
      <Path d="M15 18l-6-6 6-6" />
    </LineIcon>
  )
}

// Show password.
export function EyeIcon(props: IconProps) {
  return (
    <LineIcon {...props} strokeWidth={2}>
      <Path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z" />
      <Circle cx={12} cy={12} r={3} />
    </LineIcon>
  )
}

// Hide password.
export function EyeOffIcon(props: IconProps) {
  return (
    <LineIcon {...props} strokeWidth={2}>
      <Path d="M3 3l18 18" />
      <Path d="M10.6 5.1A10 10 0 0 1 12 5c6.5 0 10 7 10 7a17 17 0 0 1-3.2 4.2M6.6 6.6A17 17 0 0 0 2 12s3.5 7 10 7a9.7 9.7 0 0 0 5.4-1.6" />
      <Path d="M9.9 9.9a3 3 0 0 0 4.2 4.2" />
    </LineIcon>
  )
}
