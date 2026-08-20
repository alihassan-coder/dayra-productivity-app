// Guards the design system's accessibility floor: every text/background pair
// in every theme must clear WCAG AA, and any control identified only by its
// outline must clear 1.4.11 non-text contrast.
//
// Read straight from the token source so a palette edit cannot silently
// regress contrast.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const tokenSource = readFileSync(
  join(dirname(fileURLToPath(import.meta.url)), '..', 'constants', 'theme.ts'),
  'utf8',
);

function parsePalettes(source) {
  const palettes = {};
  for (const block of source.matchAll(/export const (\w+) = withAliases\(\{([\s\S]*?)\}\)/g)) {
    const colors = {};
    for (const entry of block[2].matchAll(/(\w+):\s*'(#[0-9A-Fa-f]{6})'/g)) colors[entry[1]] = entry[2];
    palettes[block[1]] = colors;
  }
  return palettes;
}

const toLinear = (value) => (value <= 0.03928 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4);

function relativeLuminance(hex) {
  const [r, g, b] = [1, 3, 5].map((offset) => parseInt(hex.slice(offset, offset + 2), 16) / 255);
  return 0.2126 * toLinear(r) + 0.7152 * toLinear(g) + 0.0722 * toLinear(b);
}

function contrastRatio(foreground, background) {
  const [lighter, darker] = [relativeLuminance(foreground), relativeLuminance(background)].sort(
    (a, b) => b - a,
  );
  return (lighter + 0.05) / (darker + 0.05);
}

const AA_TEXT = 4.5;
const AA_NON_TEXT = 3;

/** [foreground, background, minimum ratio] */
const REQUIREMENTS = [
  ...['canvas', 'surface', 'surfaceRaised', 'surfaceHigh'].flatMap((background) => [
    ['ink', background, AA_TEXT],
    ['inkMuted', background, AA_TEXT],
    ['inkSubtle', background, AA_TEXT],
    ['accent', background, AA_TEXT],
  ]),
  ['accent', 'accentSoft', AA_TEXT],
  ['onAccent', 'accent', AA_TEXT],
  ['danger', 'canvas', AA_TEXT],
  ['danger', 'surface', AA_TEXT],
  ['danger', 'dangerSoft', AA_TEXT],
  ['success', 'canvas', AA_TEXT],
  ['success', 'surface', AA_TEXT],
  // Outline-only controls (the unchecked checkbox rim).
  ['controlBorder', 'canvas', AA_NON_TEXT],
  ['controlBorder', 'surface', AA_NON_TEXT],
];

const palettes = parsePalettes(tokenSource);

test('every theme is parsed from the token source', () => {
  assert.deepEqual(
    Object.keys(palettes).sort(),
    ['clayPalette', 'darkPalette', 'midnightPalette', 'palette', 'paperPalette'],
  );
});

for (const [name, colors] of Object.entries(palettes)) {
  test(`${name} meets contrast requirements`, () => {
    for (const [foreground, background, minimum] of REQUIREMENTS) {
      assert.ok(colors[foreground], `${name} is missing token "${foreground}"`);
      assert.ok(colors[background], `${name} is missing token "${background}"`);
      const ratio = contrastRatio(colors[foreground], colors[background]);
      assert.ok(
        ratio >= minimum,
        `${name}: ${foreground} on ${background} is ${ratio.toFixed(2)}:1, needs ${minimum}:1`,
      );
    }
  });

  test(`${name} keeps the surface ladder monotonic`, () => {
    // Each step must move away from the canvas, or "raised" stops meaning anything.
    const steps = ['canvas', 'surface', 'surfaceRaised', 'surfaceHigh'].map((token) =>
      relativeLuminance(colors[token]),
    );
    const ascending = steps.every((value, index) => index === 0 || value > steps[index - 1]);
    const descending = steps.every((value, index) => index === 0 || value < steps[index - 1]);
    assert.ok(
      ascending || descending,
      `${name} surface ladder is not monotonic: ${steps.map((v) => v.toFixed(4)).join(' -> ')}`,
    );
  });
}
