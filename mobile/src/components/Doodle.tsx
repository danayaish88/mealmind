import type { StyleProp, ViewStyle } from 'react-native'
import Svg, { Path } from 'react-native-svg'
import { colors } from '@/theme'
import { doodles, type DoodleName } from './doodles'

interface DoodleProps {
  name: DoodleName
  width: number
  height: number
  /** colors.navy on light grounds (default), colors.butter on navy. */
  color?: typeof colors.navy | typeof colors.butter
  style?: StyleProp<ViewStyle>
}

// A decorative food doodle, hidden from screen readers.
export function Doodle({ name, width, height, color = colors.navy, style }: DoodleProps) {
  const art = doodles[name]
  return (
    <Svg
      width={width}
      height={height}
      viewBox={art.viewBox}
      style={style}
      accessible={false}
      aria-hidden
      importantForAccessibility="no-hide-descendants"
    >
      <Path d={art.path} fill={color} fillRule="evenodd" />
    </Svg>
  )
}

// Width over height, from the doodle's viewBox: size a doodle by width alone.
export function doodleAspect(name: DoodleName): number {
  const [, , w = 1, h = 1] = doodles[name].viewBox.split(' ').map(Number)
  return w / h
}
