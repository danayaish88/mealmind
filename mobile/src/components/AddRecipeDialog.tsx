import { useState } from 'react'
import { KeyboardAvoidingView, Modal, Platform, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native'
import { useSafeAreaInsets } from 'react-native-safe-area-context'
import { colors, lineWidth, radius, space, type } from '@/theme'
import { FormMessage } from './AuthScreen'
import { Button } from './Button'
import { TextField } from './TextField'
import { TextLink } from './TextLink'

// The Recipe model's URLField allows 500 characters (backend/api/models.py).
const MAX_URL_LENGTH = 500

interface AddRecipeDialogProps {
  visible: boolean
  onClose: () => void
  /** Saves the recipe at `url`. Throw to show an error and keep the sheet open. */
  onSubmit: (url: string) => Promise<void>
}

/** The link the cook typed as an http(s) URL, or null if it doesn't look like one. */
export function normalizeRecipeUrl(text: string): string | null {
  const trimmed = text.trim()
  if (!trimmed) return null
  const withScheme = /^[a-z][a-z0-9+.-]*:\/\//i.test(trimmed) ? trimmed : `https://${trimmed}`
  if (withScheme.length > MAX_URL_LENGTH) return null
  // A host with a dot in it and no spaces anywhere.
  if (!/^https?:\/\/[^\s/?#]+\.[^\s/?#]+(?:[/?#]\S*)?$/i.test(withScheme)) return null
  return withScheme
}

// A dialog that asks for a recipe link, opened from the bottom bar's add
// button. It floats in the middle of the screen over a dimmed backdrop. The
// design system has no dialog component, so the card follows the Recipe card:
// cream, 32pt corners, a 1.5pt navy outline and no shadow. The dim is a
// neutral black scrim, the one colour outside the design system. It appears without a fade or
// slide, because the only motion in Crumbs is the doodle bob.
export function AddRecipeDialog({ visible, onClose, onSubmit }: AddRecipeDialogProps) {
  const insets = useSafeAreaInsets()
  // The same room above and below, so the card sits in the true middle.
  const edge = Math.max(insets.top, insets.bottom) + space[3]
  const [url, setUrl] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  // Clear the form on the way out, so the dialog opens fresh next time.
  function finish() {
    setUrl('')
    setError(null)
    setBusy(false)
    onClose()
  }

  function close() {
    if (!busy) finish()
  }

  async function submit() {
    if (busy) return
    const normalized = normalizeRecipeUrl(url)
    if (!normalized) {
      setError("That doesn't look like a link. Try copying it again.")
      return
    }
    setError(null)
    setBusy(true)
    try {
      await onSubmit(normalized)
      finish()
    } catch {
      setBusy(false)
      setError("We couldn't save that recipe. Give it another go.")
    }
  }

  return (
    <Modal
      visible={visible}
      transparent
      animationType="none"
      statusBarTranslucent
      navigationBarTranslucent
      onRequestClose={close}
    >
      <KeyboardAvoidingView
        style={[styles.root, { paddingVertical: edge }]}
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
      >
        {/* Tapping the dimmed screen closes it. Screen readers use "Not now" instead. */}
        <Pressable style={styles.backdrop} onPress={close} accessible={false} importantForAccessibility="no" />

        <View accessibilityViewIsModal style={styles.card}>
          {/* Scrolls when large text or the keyboard leave too little room. */}
          <ScrollView
            contentContainerStyle={styles.content}
            keyboardShouldPersistTaps="handled"
            alwaysBounceVertical={false}
            showsVerticalScrollIndicator={false}
          >
          <View style={styles.header}>
            <Text style={styles.title} accessibilityRole="header">
              Add a recipe
            </Text>
          </View>
          <Text style={styles.lead}>Paste a link from TikTok or Instagram and we'll write it down for you.</Text>

          <View style={styles.field}>
            <TextField
              label="Recipe link"
              placeholder="https://"
              value={url}
              onChangeText={(text) => {
                setUrl(text)
                if (error) setError(null)
              }}
              keyboardType="url"
              textContentType="URL"
              autoComplete="url"
              returnKeyType="done"
              autoFocus
              editable={!busy}
              maxLength={MAX_URL_LENGTH}
              onSubmitEditing={submit}
            />
          </View>

          {error && <FormMessage>{error}</FormMessage>}

          <View style={styles.actions}>
            <Button label={busy ? 'Saving…' : 'Save'} onPress={submit} disabled={busy} />
            <TextLink label="Not now" onPress={close} />
          </View>
          </ScrollView>
        </View>
      </KeyboardAvoidingView>
    </Modal>
  )
}

const styles = StyleSheet.create({
  root: { flex: 1, justifyContent: 'center', paddingHorizontal: space[7] },
  backdrop: { ...StyleSheet.absoluteFill, backgroundColor: colors.scrim, opacity: 0.4 },
  card: {
    backgroundColor: colors.cream,
    borderRadius: radius.lg,
    borderWidth: lineWidth,
    borderColor: colors.navy,
    overflow: 'hidden',
    // Give way to the keyboard and scroll rather than run off the screen.
    flexShrink: 1,
  },
  content: { padding: space[5] },
  header: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: space[2] },
  title: { ...type.title, color: colors.navy, flexShrink: 1 },
  lead: { ...type.body, color: colors.navy, marginTop: space[1] },
  field: { marginTop: space[5] },
  actions: { marginTop: space[5], alignItems: 'center', gap: space[1] },
})
