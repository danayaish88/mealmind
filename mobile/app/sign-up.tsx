import { router } from 'expo-router'
import { useRef, useState } from 'react'
import { StyleSheet, Text, View, type TextInputInstance } from 'react-native'
import { AuthScreen, FormMessage, type PlacedDoodle } from '@/components/AuthScreen'
import { Button } from '@/components/Button'
import { TextField } from '@/components/TextField'
import { supabase } from '@/lib/supabase'
import { colors, fonts, space, type } from '@/theme'

// Doodle positions from the "Sign up" artboard.
const doodles: PlacedDoodle[] = [
  { name: 'lemonSlice', top: 120, left: 214, width: 40, height: 39, rotate: 8 },
  { name: 'basil', top: 150, left: 304, width: 58, height: 42, rotate: -14 },
]
const hero: PlacedDoodle = { name: 'pizza', top: 44, left: 266, width: 96, height: 94, rotate: 10 }

const MIN_PASSWORD_LENGTH = 8

// Supabase's wording is for developers; say it the Crumbs way.
function friendlyError(message: string): string {
  if (/already registered|already exists/i.test(message)) {
    return "There's already an account with that email. Try signing in?"
  }
  if (/password/i.test(message)) {
    return `Pick a password with at least ${MIN_PASSWORD_LENGTH} characters.`
  }
  if (/email/i.test(message)) {
    return "That email doesn't look quite right."
  }
  return "We couldn't make your account. Check your connection and try again."
}

export default function SignUp() {
  const emailRef = useRef<TextInputInstance>(null)
  const passwordRef = useRef<TextInputInstance>(null)
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [message, setMessage] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function signUp() {
    if (busy) return
    if (!name.trim() || !email.trim() || !password) {
      setMessage('Pop in your name, email and a password.')
      return
    }
    if (password.length < MIN_PASSWORD_LENGTH) {
      setMessage(`Pick a password with at least ${MIN_PASSWORD_LENGTH} characters.`)
      return
    }
    if (!supabase) {
      setMessage("Sign-up isn't set up on this build yet.")
      return
    }
    setBusy(true)
    setMessage(null)
    const { data, error } = await supabase.auth.signUp({
      email: email.trim(),
      password,
      // Saved on the Supabase user as user_metadata.name.
      options: { data: { name: name.trim() } },
    })
    
    if (__DEV__) console.log('[sign-up]', { data, error })
    setBusy(false)
    if (error) {
      setMessage(friendlyError(error.message))
      return
    }
    // With email confirmation on, Supabase doesn't report an existing email as an
    // error: it returns a placeholder user with no identities and sends no email.
    if (data.user && data.user.identities?.length === 0) {
      setMessage(friendlyError('already registered'))
      return
    }
    if (!data.session) {
      // The Supabase project asks new users to confirm their email first.
      setMessage('Nearly there: tap the link we sent to your inbox, then sign in.')
      return
    }
    // TODO: go to Home once it exists. Until then, back to the start.
    router.replace('/')
  }

  return (
    <AuthScreen
      title="Let's get cooking"
      intro="Make an account to save recipes and your shopping list."
      doodles={doodles}
      hero={hero}
      footerPrompt="Already have an account?"
      footerLinkLabel="Sign in"
      onFooterLink={() => router.replace('/sign-in')}
    >
      <View style={styles.form}>
        <TextField
          label="Name"
          value={name}
          onChangeText={setName}
          placeholder="What should we call you?"
          autoCapitalize="words"
          autoComplete="name"
          textContentType="name"
          returnKeyType="next"
          submitBehavior="submit"
          onSubmitEditing={() => emailRef.current?.focus()}
        />
        <TextField
          ref={emailRef}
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
          hint={`At least ${MIN_PASSWORD_LENGTH} characters`}
          value={password}
          onChangeText={setPassword}
          placeholder="Your password"
          autoComplete="new-password"
          textContentType="newPassword"
          returnKeyType="go"
          onSubmitEditing={signUp}
        />
      </View>

      {message && <FormMessage>{message}</FormMessage>}

      <View style={styles.action}>
        <Button
          label={busy ? 'Making your account…' : 'Create account'}
          arrow={!busy}
          disabled={busy}
          onPress={signUp}
        />
      </View>

      {/* TODO: link Terms and Privacy Policy once those pages exist. */}
      <Text style={styles.legal}>
        By signing up you agree to our <Text style={styles.legalLink}>Terms</Text> and{' '}
        <Text style={styles.legalLink}>Privacy Policy</Text>.
      </Text>
    </AuthScreen>
  )
}

const styles = StyleSheet.create({
  form: { marginTop: 26, gap: 18 },
  action: { marginTop: space[7] },
  legal: {
    ...type.caption,
    fontFamily: fonts.body400,
    lineHeight: Math.round(13 * 1.4),
    color: colors.navyMuted,
    textAlign: 'center',
    marginTop: 14,
  },
  legalLink: { color: colors.navy, textDecorationLine: 'underline' },
})
