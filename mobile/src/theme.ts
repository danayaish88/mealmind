// Crumbs design tokens. Source of truth: the Crumbs design system (see CLAUDE.md).
// Use only these values; never hard-code another colour, font or radius.
import type { TextStyle } from 'react-native'

export const colors = {
  navy: '#124E78',
  navyMuted: '#4C6F8C',
  red: '#9E1522',
  butter: '#FFF3B0',
  cream: '#FFFBE8',
  white: '#FFFFFF',
  // Not in the design system: the dim behind a dialog, always at partial opacity.
  scrim: '#000000',
} as const

// Each weight is its own font family in React Native (loaded in app/_layout.tsx),
// so pick the family for the weight instead of setting fontWeight.
export const fonts = {
  display500: 'Fredoka_500Medium',
  display600: 'Fredoka_600SemiBold',
  display700: 'Fredoka_700Bold',
  body400: 'DMSans_400Regular',
  body600: 'DMSans_600SemiBold',
  body700: 'DMSans_700Bold',
} as const

export const space = { 1: 8, 2: 12, 3: 16, 5: 24, 7: 28, 8: 32 } as const

export const radius = { lg: 32, xl: 40, pill: 999 } as const

export const lineWidth = 1.5

export const minTouchTarget = 44

// Type styles from the design system. React Native's lineHeight and
// letterSpacing are in points, so the ratios and ems are worked out here.
const style = (fontFamily: string, fontSize: number, lineHeight: number, letterSpacingEm = 0): TextStyle => ({
  fontFamily,
  fontSize,
  lineHeight: Math.round(fontSize * lineHeight),
  letterSpacing: fontSize * letterSpacingEm,
})

export const type = {
  wordmark: style(fonts.display700, 72, 1, -0.02),
  headline: style(fonts.display600, 34, 1.08, -0.01),
  title: style(fonts.display600, 30, 1.1),
  step: style(fonts.display500, 30, 1.2),
  cardTitle: style(fonts.display600, 26, 1.1),
  section: style(fonts.display600, 20, 1.2),
  lead: style(fonts.body400, 18, 1.45),
  body: style(fonts.body400, 16, 1.5),
  bodyStrong: style(fonts.body600, 15, 1.4),
  meta: { ...style(fonts.body400, 14, 1.4), color: colors.navyMuted },
  caption: style(fonts.body600, 13, 1.3),
  eyebrow: { ...style(fonts.body700, 12, 1.3, 0.12), textTransform: 'uppercase' },
} satisfies Record<string, TextStyle>
