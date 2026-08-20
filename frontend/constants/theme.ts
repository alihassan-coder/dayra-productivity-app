/**
 * Dayra design system — "Warm Ink".
 *
 * Three rules hold this system together. Break one and the app stops feeling
 * considered:
 *
 * 1. Depth comes from a surface ladder, never from drop shadows. Surfaces step
 *    canvas -> surface -> surfaceRaised -> surfaceHigh, each separated by a
 *    hairline. In dark themes the canvas itself is the whitespace.
 * 2. Exactly one chromatic accent per theme. It marks the primary action, the
 *    brand, and progress — nothing else. Everything else is a warm neutral.
 * 3. Every size, gap, and radius comes from the scales below. No arbitrary
 *    values in screen code.
 */

export type ThemeName = 'light' | 'dark' | 'paper' | 'midnight' | 'clay';

export interface Palette {
  /** Page background — the lowest step of the ladder. */
  canvas: string;
  /** Resting panels and rows. */
  surface: string;
  /** Cards that should read as lifted off the canvas. */
  surfaceRaised: string;
  /** The highest step: the focus card, pressed states. */
  surfaceHigh: string;
  /** Hairline separators — 1px or StyleSheet.hairlineWidth, never thicker. */
  line: string;
  /** Hairline for elements that must hold their own edge (focus card, inputs). */
  lineStrong: string;
  /**
   * Border for controls whose *only* visual identifier is their outline — the
   * unchecked checkbox rim above all. Verified at >= 3:1 against both canvas
   * and surface, per WCAG 1.4.11. Containers identified by a surface step use
   * `line` instead; a hairline there is reinforcement, not the signal.
   */
  controlBorder: string;

  /** Primary reading colour. */
  ink: string;
  /** Secondary copy: metadata, captions, supporting sentences. */
  inkMuted: string;
  /** Tertiary copy. Still passes 4.5:1 — safe for small text. */
  inkSubtle: string;

  /** The single chromatic accent. */
  accent: string;
  accentPressed: string;
  /** Tinted fill for accent chips and progress tracks. */
  accentSoft: string;
  /** Reading colour on top of `accent`. */
  onAccent: string;

  success: string;
  successSoft: string;
  danger: string;
  dangerSoft: string;

  /* Compatibility aliases for screens not yet migrated. `moss` and `amber`
   * both resolve to the single accent, which collapses the old two-accent
   * palette onto rule 2 above. */
  moss: string;
  mossSoft: string;
  amber: string;
  amberSoft: string;
  white: string;
  black: string;
}

type PaletteCore = Omit<Palette, 'moss' | 'mossSoft' | 'amber' | 'amberSoft' | 'white' | 'black'>;

const withAliases = (core: PaletteCore): Palette => ({
  ...core,
  moss: core.accent,
  mossSoft: core.accentSoft,
  amber: core.accent,
  amberSoft: core.accentSoft,
  white: '#FFFFFF',
  black: '#000000',
});

/** Default dark theme: warm near-black, candlelit amber. Never pure black. */
export const darkPalette = withAliases({
  canvas: '#100E0C',
  surface: '#181513',
  surfaceRaised: '#201C19',
  surfaceHigh: '#292420',
  line: '#2E2823',
  lineStrong: '#3D3630',
  controlBorder: '#6D6156',
  ink: '#F4F0EA',
  inkMuted: '#ABA49B',
  inkSubtle: '#928A81',
  accent: '#E3A863',
  accentPressed: '#C78F4E',
  accentSoft: '#2A2117',
  onAccent: '#1A1206',
  success: '#93C08C',
  successSoft: '#1E2A1E',
  danger: '#E5907E',
  dangerSoft: '#30201C',
});

/** Default light theme: warm paper, ink-brown text, deepened amber for contrast. */
export const palette = withAliases({
  canvas: '#EFE9DE',
  surface: '#F7F2EA',
  surfaceRaised: '#FCF8F2',
  surfaceHigh: '#FFFDF9',
  line: '#E0D8CA',
  lineStrong: '#CFC5B4',
  controlBorder: '#988362',
  ink: '#1B1815',
  inkMuted: '#6B635A',
  inkSubtle: '#716861',
  accent: '#95591A',
  accentPressed: '#7B4915',
  accentSoft: '#F5EADB',
  onAccent: '#FFFFFF',
  success: '#376E3D',
  successSoft: '#E3EEE1',
  danger: '#A8443B',
  dangerSoft: '#F6DFDC',
});

/** Cooler, cleaner paper for long reading sessions. */
export const paperPalette = withAliases({
  canvas: '#EDE9E0',
  surface: '#F6F3EC',
  surfaceRaised: '#FBF9F4',
  surfaceHigh: '#FFFFFF',
  line: '#E0DBD0',
  lineStrong: '#CEC8BA',
  controlBorder: '#928465',
  ink: '#191817',
  inkMuted: '#67625B',
  inkSubtle: '#6D6861',
  accent: '#8F5A22',
  accentPressed: '#74491B',
  accentSoft: '#F2E7D8',
  onAccent: '#FFFFFF',
  success: '#3B6F41',
  successSoft: '#E2ECE1',
  danger: '#A04039',
  dangerSoft: '#F4DEDB',
});

/** Cool dark alternative — steel blue accent, same ladder discipline. */
export const midnightPalette = withAliases({
  canvas: '#0C0F14',
  surface: '#13171E',
  surfaceRaised: '#191E27',
  surfaceHigh: '#212734',
  line: '#252C37',
  lineStrong: '#333B49',
  controlBorder: '#56647C',
  ink: '#EDF1F7',
  inkMuted: '#A3ACBA',
  inkSubtle: '#858E9B',
  accent: '#8FB3E0',
  accentPressed: '#7599C4',
  accentSoft: '#1A2433',
  onAccent: '#0B1119',
  success: '#87BE98',
  successSoft: '#16261F',
  danger: '#E28F86',
  dangerSoft: '#2C1C1B',
});

/** Warm light alternative with a terracotta accent. */
export const clayPalette = withAliases({
  canvas: '#F1E8E1',
  surface: '#F8F2ED',
  surfaceRaised: '#FCF8F5',
  surfaceHigh: '#FFFCFA',
  line: '#E6D8CC',
  lineStrong: '#D6C2B2',
  controlBorder: '#A87B57',
  ink: '#201915',
  inkMuted: '#6E6058',
  inkSubtle: '#73655D',
  accent: '#9D4E35',
  accentPressed: '#813F29',
  accentSoft: '#F5E3D9',
  onAccent: '#FFFFFF',
  success: '#3F7346',
  successSoft: '#E5EDE2',
  danger: '#A34038',
  dangerSoft: '#F6DDD9',
});

export const palettes: Record<ThemeName, Palette> = {
  light: palette,
  dark: darkPalette,
  paper: paperPalette,
  midnight: midnightPalette,
  clay: clayPalette,
};

/** Themes that need light status-bar content and no shadows. */
export const darkThemes: ReadonlySet<ThemeName> = new Set<ThemeName>(['dark', 'midnight']);

/**
 * Font families. React Native cannot synthesise weights from a single custom
 * family, so every weight is its own family name — set `fontFamily`, never
 * `fontWeight`, when styling text.
 */
export const fontFamily = {
  sans: 'Inter_400Regular',
  sansMedium: 'Inter_500Medium',
  sansSemibold: 'Inter_600SemiBold',
  /** Reserved for the greeting and the focus title. Two places, deliberately. */
  serif: 'InstrumentSerif_400Regular',
} as const;

/**
 * Type scale. Negative tracking tightens display sizes; the eyebrow gets
 * positive tracking so uppercase micro-copy stays readable.
 */
export const type = {
  displaySerif: { fontFamily: fontFamily.serif, fontSize: 36, lineHeight: 40, letterSpacing: -0.8 },
  titleSerif: { fontFamily: fontFamily.serif, fontSize: 27, lineHeight: 32, letterSpacing: -0.5 },
  display: { fontFamily: fontFamily.sansSemibold, fontSize: 30, lineHeight: 36, letterSpacing: -0.7 },
  title: { fontFamily: fontFamily.sansSemibold, fontSize: 22, lineHeight: 28, letterSpacing: -0.4 },
  heading: { fontFamily: fontFamily.sansSemibold, fontSize: 17, lineHeight: 23, letterSpacing: -0.2 },
  body: { fontFamily: fontFamily.sans, fontSize: 16, lineHeight: 24, letterSpacing: -0.05 },
  bodyMedium: { fontFamily: fontFamily.sansMedium, fontSize: 16, lineHeight: 24, letterSpacing: -0.05 },
  callout: { fontFamily: fontFamily.sans, fontSize: 15, lineHeight: 22, letterSpacing: 0 },
  label: { fontFamily: fontFamily.sansMedium, fontSize: 13, lineHeight: 17, letterSpacing: 0.1 },
  caption: { fontFamily: fontFamily.sans, fontSize: 12, lineHeight: 16, letterSpacing: 0 },
  eyebrow: { fontFamily: fontFamily.sansSemibold, fontSize: 11, lineHeight: 14, letterSpacing: 0.9 },
  numeric: {
    fontFamily: fontFamily.sansSemibold,
    fontSize: 20,
    lineHeight: 24,
    letterSpacing: -0.2,
    fontVariant: ['tabular-nums' as const],
  },
} as const;

export type TypeVariant = keyof typeof type;

/** One spacing scale. Every gap and pad in the app resolves to a value here. */
export const spacing = { xs: 4, sm: 8, md: 12, lg: 16, xl: 24, xxl: 32, xxxl: 48 } as const;

/** Horizontal page margin. Wide enough to let the type breathe on a 375pt screen. */
export const gutter = 20;

/** Minimum interactive size, per accessibility guidance. */
export const touchTarget = 44;

export const radius = { xs: 6, sm: 10, md: 14, lg: 20, xl: 26, pill: 999 } as const;

export const motion = { fast: 140, base: 220, slow: 380 } as const;

/**
 * Light themes get one very soft shadow, used only on the focus card. Dark
 * themes get none — a shadow on a near-black canvas reads as smudge, so depth
 * there comes from the surface ladder alone.
 */
export const focusShadow = (isDark: boolean) =>
  isDark
    ? {}
    : {
        shadowColor: '#2A1E12',
        shadowOpacity: 0.07,
        shadowRadius: 20,
        shadowOffset: { width: 0, height: 10 },
        elevation: 3,
      };
