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

// Search, for the search field.
export function SearchIcon(props: IconProps) {
  return (
    <LineIcon size={20} {...props} strokeWidth={2}>
      <Circle cx={11} cy={11} r={7} />
      <Path d="m20 20-3.5-3.5" />
    </LineIcon>
  )
}

// Add, for the add button in the bottom bar.
export function PlusIcon(props: IconProps) {
  return (
    <LineIcon size={28} {...props} strokeWidth={2.6}>
      <Path d="M12 5v14M5 12h14" />
    </LineIcon>
  )
}

// Bottom bar tabs: Home, Saved, Shopping list, Profile.
export function HomeIcon(props: IconProps) {
  return (
    <LineIcon {...props} strokeWidth={2}>
      <Path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z" />
    </LineIcon>
  )
}

// Saved tab, and the save button (filled once the recipe is saved).
export function HeartIcon({ filled = false, ...props }: IconProps & { filled?: boolean }) {
  return (
    <LineIcon {...props} strokeWidth={2}>
      <Path d="M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.5-7 10-7 10z" fill={filled ? props.color : 'none'} />
    </LineIcon>
  )
}

export function BagIcon(props: IconProps) {
  return (
    <LineIcon {...props} strokeWidth={2}>
      <Path d="M4 9h16l-1.5 10a2 2 0 0 1-2 1.7h-9a2 2 0 0 1-2-1.7z" />
      <Path d="M8 9l4-5 4 5" />
    </LineIcon>
  )
}

export function UserIcon(props: IconProps) {
  return (
    <LineIcon {...props} strokeWidth={2}>
      <Circle cx={12} cy={8} r={4} />
      <Path d="M4 21a8 8 0 0 1 16 0" />
    </LineIcon>
  )
}

// Time, before a recipe's meta line.
export function ClockIcon(props: IconProps) {
  return (
    <LineIcon size={18} {...props} strokeWidth={2}>
      <Circle cx={12} cy={12} r={9} />
      <Path d="M12 7v5l3 2" />
    </LineIcon>
  )
}

// Tick, in checked ingredient boxes and finished steps.
export function CheckIcon(props: IconProps) {
  return (
    <LineIcon size={15} {...props} strokeWidth={3}>
      <Path d="M5 12.5l4.5 4.5L19 7.5" />
    </LineIcon>
  )
}
