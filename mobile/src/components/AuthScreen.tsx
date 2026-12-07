import { router } from 'expo-router'
import type { ReactNode } from 'react'
import {
  Animated,
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  StyleSheet,
  Text,
  useWindowDimensions,
  View,
} from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { useBob } from '@/lib/useBob'
import { colors, space, type } from '@/theme'
import { Doodle } from './Doodle'
import type { DoodleName } from './doodles'
import { IconButton } from './IconButton'
import { ChevronLeftIcon } from './icons'
import { TextLink } from './TextLink'

// The Sign in and Sign up artboards share one layout: a cream 390 x 844 screen
// with a back button, a headline and intro, a form, the main button and a
// footer link at the bottom. Doodle positions are in artboard points and scale
// down on narrower phones.
const DESIGN_WIDTH = 390

export interface PlacedDoodle {
  name: DoodleName
  top: number
  left: number
  width: number
  height: number
  rotate: number
}

interface AuthScreenProps {
  title: string
  intro: string
  /** Still doodles, top right, clear of the text. */
  doodles: PlacedDoodle[]
  /** The one doodle that bobs. */
  hero: PlacedDoodle
  /** The form, messages and main button. */
  children: ReactNode
  /** e.g. "New here?" */
  footerPrompt: string
  footerLinkLabel: string
  onFooterLink: () => void
}

export function AuthScreen({
  title,
  intro,
  doodles,
  hero,
  children,
  footerPrompt,
  footerLinkLabel,
  onFooterLink,
}: AuthScreenProps) {
  const { width } = useWindowDimensions()
  const insets = useSafeAreaInsets()
  const bob = useBob()
  const scale = Math.min(1, width / DESIGN_WIDTH)

  const goBack = () => (router.canGoBack() ? router.back() : router.replace('/'))

  const placed = (d: PlacedDoodle) => ({
    position: 'absolute' as const,
    top: d.top * scale,
    left: d.left * scale,
  })

  return (
    <KeyboardAvoidingView style={styles.screen} behavior={Platform.OS === 'ios' ? 'padding' : 'height'}>
      <ScrollView
        style={styles.screen}
        contentContainerStyle={[
          styles.content,
          { paddingTop: Math.max(56, insets.top + space[1]), paddingBottom: Math.max(40, insets.bottom + space[3]) },
        ]}
        keyboardShouldPersistTaps="handled"
        bounces={false}
        showsVerticalScrollIndicator={false}
      >
        {doodles.map((d) => (
          <Doodle
            key={d.name}
            name={d.name}
            width={d.width * scale}
            height={d.height * scale}
            style={[placed(d), { transform: [{ rotate: `${d.rotate}deg` }] }]}
          />
        ))}
        <Animated.View style={[placed(hero), { transform: [{ translateY: bob }, { rotate: `${hero.rotate}deg` }] }]}>
          <Doodle name={hero.name} width={hero.width * scale} height={hero.height * scale} />
        </Animated.View>

        <View style={styles.back}>
          <IconButton accessibilityLabel="Back" onPress={goBack}>
            <ChevronLeftIcon color={colors.butter} />
          </IconButton>
        </View>

        <Text style={styles.headline} accessibilityRole="header">
          {title}
        </Text>
        <Text style={styles.intro}>{intro}</Text>

        {children}

        {/* Pushes the footer to the bottom on tall phones; scrolls on short ones. */}
        <View style={styles.spacer} />

        <View style={styles.footer}>
          <Text style={styles.footerText}>{footerPrompt}</Text>
          <TextLink label={footerLinkLabel} onPress={onFooterLink} />
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  )
}

// A short line above the main button: an error, or news such as "check your inbox".
// Screen readers announce it when it appears.
export function FormMessage({ children }: { children: string }) {
  return (
    <Text style={styles.message} accessibilityRole="alert" accessibilityLiveRegion="polite">
      {children}
    </Text>
  )
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.cream },
  content: { flexGrow: 1, paddingHorizontal: space[7] },
  back: { alignSelf: 'flex-start' },
  // 72pt below the back button, as in the artboards.
  headline: { ...type.headline, color: colors.navy, marginTop: 72 },
  intro: { ...type.body, color: colors.navyMuted, marginTop: 10, maxWidth: 280 },
  message: { ...type.bodyStrong, color: colors.navy, marginTop: space[2] },
  spacer: { flexGrow: 1, minHeight: space[8] },
  footer: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    justifyContent: 'center',
  },
  footerText: { ...type.bodyStrong, fontFamily: type.body.fontFamily, color: colors.navy },
})
