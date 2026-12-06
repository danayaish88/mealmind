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
