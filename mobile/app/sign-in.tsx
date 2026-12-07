import { router } from 'expo-router'
import { useRef, useState } from 'react'
import { StyleSheet, View, type TextInputInstance } from 'react-native'
import { AuthScreen, FormMessage, type PlacedDoodle } from '@/components/AuthScreen'
import { Button } from '@/components/Button'
import { TextField } from '@/components/TextField'
import { TextLink } from '@/components/TextLink'
import { supabase } from '@/lib/supabase'
import { space } from '@/theme'

// Doodle positions from the "Sign in" artboard.
const doodles: PlacedDoodle[] = [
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
  const passwordRef = useRef<TextInputInstance>(null)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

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

  return (
    <AuthScreen
      title="Welcome back"
      intro="Good to see you again. Hungry?"
      doodles={doodles}
      hero={hero}
      footerPrompt="New here?"
      footerLinkLabel="Create an account"
      onFooterLink={() => router.replace('/sign-up')}
    >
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

      {error && <FormMessage>{error}</FormMessage>}

      <View style={styles.action}>
        <Button label={busy ? 'Signing in…' : 'Sign in'} arrow={!busy} disabled={busy} onPress={signIn} />
      </View>
    </AuthScreen>
  )
}

const styles = StyleSheet.create({
  form: { marginTop: space[8], gap: 18 },
  // The link's 44pt touch target supplies the artboard's 12pt gap above the
  // text; the negative margin lines its text up with the field's right edge.
  forgot: { alignSelf: 'flex-end', marginRight: -space[1] },
  // 28pt from the link text to the button: the touch target adds ~12pt.
  action: { marginTop: space[3] },
})
