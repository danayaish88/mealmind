import { useState, type Ref } from 'react'
import { Pressable, StyleSheet, Text, TextInput, View, type TextInputInstance, type TextInputProps } from 'react-native'
import { colors, fonts, lineWidth, minTouchTarget, radius, space, type } from '@/theme'
import { EyeIcon, EyeOffIcon } from './icons'

interface TextFieldProps extends Omit<TextInputProps, 'style' | 'secureTextEntry' | 'placeholderTextColor'> {
  label: string
  /** A password field: hides the text, with a show/hide toggle. */
  password?: boolean
  /** A short note under the field, e.g. "At least 8 characters". Also read out as the input's hint. */
  hint?: string
  ref?: Ref<TextInputInstance>
}

// A labelled text input in the style of the Search field: a 54pt white pill
// with a 1.5pt navy outline and body text, with a body-strong label above.
export function TextField({ label, password = false, hint, ref, ...inputProps }: TextFieldProps) {
  const [showPassword, setShowPassword] = useState(false)
  return (
    <View style={styles.field}>
      {/* Screen readers get the label from the input's accessibilityLabel. */}
      <Text style={styles.label} importantForAccessibility="no" accessibilityElementsHidden>
        {label}
      </Text>
      <View>
        <TextInput
          ref={ref}
          accessibilityLabel={label}
          accessibilityHint={hint}
          placeholderTextColor={colors.navyMuted}
          selectionColor={colors.red}
          cursorColor={colors.navy}
          secureTextEntry={password && !showPassword}
          autoCapitalize="none"
          autoCorrect={false}
          {...inputProps}
          style={[styles.input, password && styles.inputWithToggle]}
        />
        {password && (
          <Pressable
            accessibilityRole="button"
            accessibilityLabel={showPassword ? 'Hide password' : 'Show password'}
            accessibilityState={{ selected: showPassword }}
            onPress={() => setShowPassword((s) => !s)}
            style={({ pressed }) => [styles.toggle, pressed && styles.pressed]}
          >
            {showPassword ? <EyeOffIcon color={colors.navy} /> : <EyeIcon color={colors.navy} />}
          </Pressable>
        )}
      </View>
      {hint && (
        <Text style={styles.hint} importantForAccessibility="no" accessibilityElementsHidden>
          {hint}
        </Text>
      )}
    </View>
  )
}

const TOGGLE_INSET = 5

const styles = StyleSheet.create({
  field: { gap: space[1] },
  label: { ...type.bodyStrong, color: colors.navy },
  // 13pt like caption, at regular weight as in the Sign up artboard.
  hint: { ...type.caption, fontFamily: fonts.body400, color: colors.navyMuted },
  input: {
    // At least 54pt; grows with the phone's text size.
    minHeight: 54,
    paddingHorizontal: 20,
    paddingVertical: space[2],
    borderWidth: lineWidth,
    borderColor: colors.navy,
    borderRadius: radius.pill,
    backgroundColor: colors.white,
    color: colors.navy,
    // The body style without its line height, which misaligns single-line inputs.
    fontFamily: fonts.body400,
    fontSize: type.body.fontSize,
  },
  // Room for the 44pt eye toggle.
  inputWithToggle: { paddingRight: 60 },
  toggle: {
    position: 'absolute',
    top: TOGGLE_INSET,
    bottom: TOGGLE_INSET,
    right: TOGGLE_INSET,
    width: minTouchTarget,
    minHeight: minTouchTarget,
    borderRadius: radius.pill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  pressed: { opacity: 0.6 },
})
