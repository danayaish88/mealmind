import { router } from 'expo-router'
import { useRef, useState } from 'react'
import {
  Animated,
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  StyleSheet,
  Text,
  type TextInputInstance,
  useWindowDimensions,
  View,
} from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { Button } from '@/components/Button'
import { Doodle } from '@/components/Doodle'
import type { DoodleName } from '@/components/doodles'
import { IconButton } from '@/components/IconButton'
import { ChevronLeftIcon } from '@/components/icons'
import { TextField } from '@/components/TextField'
import { TextLink } from '@/components/TextLink'
import { supabase } from '@/lib/supabase'
import { useBob } from '@/lib/useBob'
import { colors, space, type } from '@/theme'

// The "Sign in" artboard is a 390 x 844 phone screen. Doodle positions are in
// its points and scale down on narrower phones.
const DESIGN_WIDTH = 390

interface PlacedDoodle {
  name: DoodleName
  top: number
  left: number
  width: number
  height: number
  rotate: number
}

// Two still doodles and one that bobs (the lemon), top right, clear of the text.
const scattered: PlacedDoodle[] = [
  { name: 'tomato', top: 78, left: 214, width: 52, height: 38, rotate: -8 },
  { name: 'herbs', top: 150, left: 268, width: 82, height: 56, rotate: -16 },
]
const hero: PlacedDoodle = { name: 'lemon', top: 50, left: 294, width: 58, height: 71, rotate: 12 }

// Supabase's wording is for developers; say it the Crumbs way.
function friendlyError(message: string): string {
  if (/invalid login credentials/i.test(message)) {
    return "That email and password don't match. Try again?"
  }
  if (/email not confirmed/i.test(message)) {
    return 'Check your inbox first: tap the link we sent to confirm your email.'
  }
  return "We couldn't sign you in. Check your connection and try again."
}

export default function SignIn() {
  const { width } = useWindowDimensions()
  const insets = useSafeAreaInsets()
  const bob = useBob()
  const scale = Math.min(1, width / DESIGN_WIDTH)

  const passwordRef = useRef<TextInputInstance>(null)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const goBack = () => (router.canGoBack() ? router.back() : router.replace('/'))

  async function signIn() {
    if (busy) return
    if (!email.trim() || !password) {
      setError('Pop in your email and password.')
      return
    }
    if (!supabase) {
      setError("Sign-in isn't set up on this build yet.")
      return
    }
    setBusy(true)
    setError(null)
    const { error: authError } = await supabase.auth.signInWithPassword({
      email: email.trim(),
      password,
    })
    setBusy(false)
    if (authError) {
      setError(friendlyError(authError.message))
      return
    }
    // TODO: go to Home once it exists. Until then, back to the start.
    router.replace('/')
  }

  const placed = (d: PlacedDoodle) => ({
    position: 'absolute' as const,
    top: d.top * scale,
    left: d.left * scale,
    transform: [{ rotate: `${d.rotate}deg` }],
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
        {scattered.map((d) => (
          <Doodle key={d.name} name={d.name} width={d.width * scale} height={d.height * scale} style={placed(d)} />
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
          Welcome back
        </Text>
        <Text style={styles.intro}>Good to see you again. Hungry?</Text>

        <View style={styles.form}>
          <TextField
            label="Email"
            value={email}
            onChangeText={setEmail}
            placeholder="you@example.com"
            keyboardType="email-address"
            autoComplete="email"
            textContentType="emailAddress"
            returnKeyType="next"
            submitBehavior="submit"
            onSubmitEditing={() => passwordRef.current?.focus()}
          />
          <TextField
            ref={passwordRef}
            label="Password"
            password
            value={password}
            onChangeText={setPassword}
            placeholder="Your password"
            autoComplete="current-password"
            textContentType="password"
            returnKeyType="go"
            onSubmitEditing={signIn}
          />
        </View>

        <View style={styles.forgot}>
          {/* TODO: no reset-password screen in the designs yet. */}
          <TextLink label="Forgot password?" />
        </View>

        {error && (
          <Text style={styles.error} accessibilityRole="alert" accessibilityLiveRegion="polite">
            {error}
          </Text>
        )}

        <View style={styles.action}>
          <Button label={busy ? 'Signing in…' : 'Sign in'} arrow={!busy} disabled={busy} onPress={signIn} />
        </View>

        {/* Pushes the footer to the bottom on tall phones; scrolls on short ones. */}
        <View style={styles.spacer} />

        <View style={styles.footer}>
          <Text style={styles.footerText}>New here?</Text>
          {/* TODO: link to the Sign up screen once it's built. */}
          <TextLink label="Create an account" />
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  )
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.cream },
  content: { flexGrow: 1, paddingHorizontal: space[7] },
  back: { alignSelf: 'flex-start' },
  // 72pt below the back button, as in the artboard.
  headline: { ...type.headline, color: colors.navy, marginTop: 72 },
  intro: { ...type.body, color: colors.navyMuted, marginTop: 10, maxWidth: 280 },
  form: { marginTop: space[8], gap: 18 },
  // The link's 44pt touch target supplies the artboard's 12pt gap above the
  // text; the negative margin lines its text up with the field's right edge.
  forgot: { alignSelf: 'flex-end', marginRight: -space[1] },
  error: { ...type.bodyStrong, color: colors.navy, marginTop: space[2] },
  // 28pt from the link text to the button: the touch target adds ~12pt.
  action: { marginTop: space[3] },
  spacer: { flexGrow: 1, minHeight: space[8] },
  footer: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    justifyContent: 'center',
  },
  footerText: { ...type.bodyStrong, fontFamily: type.body.fontFamily, color: colors.navy },
})
