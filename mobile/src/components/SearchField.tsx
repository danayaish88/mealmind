import { StyleSheet, TextInput, View, type TextInputProps } from 'react-native'
import { colors, fonts, lineWidth, radius, space, type } from '@/theme'
import { SearchIcon } from './icons'

interface SearchFieldProps extends Omit<TextInputProps, 'style' | 'placeholderTextColor'> {
  /** Read out by screen readers in place of a visible label, e.g. "Search recipes". */
  accessibilityLabel: string
}

// Component: Search field. A 54pt white pill with a 1.5pt navy outline and a
// search icon. The label is for screen readers only (CLAUDE.md > Components).
export function SearchField({ accessibilityLabel, ...inputProps }: SearchFieldProps) {
  return (
    <View style={styles.field}>
      <SearchIcon color={colors.navy} />
      <TextInput
        accessibilityLabel={accessibilityLabel}
        placeholder={accessibilityLabel}
        placeholderTextColor={colors.navyMuted}
        selectionColor={colors.red}
        cursorColor={colors.navy}
        returnKeyType="search"
        autoCorrect={false}
        {...inputProps}
        style={styles.input}
      />
    </View>
  )
}

const styles = StyleSheet.create({
  field: {
    // At least 54pt; grows with the phone's text size.
    minHeight: 54,
    flexDirection: 'row',
    alignItems: 'center',
    gap: space[2],
    paddingHorizontal: 20,
    borderWidth: lineWidth,
    borderColor: colors.navy,
    borderRadius: radius.pill,
    backgroundColor: colors.white,
  },
  input: {
    flex: 1,
    minWidth: 0,
    alignSelf: 'stretch',
    paddingVertical: space[2],
    color: colors.navy,
    // The body style without its line height, which misaligns single-line inputs.
    fontFamily: fonts.body400,
    fontSize: type.body.fontSize,
  },
})
