import React from 'react';
import type { ViewProps } from 'react-native';
import { Surface } from './Surface';

/**
 * Backwards-compatible alias for a raised {@link Surface}. New screens should
 * use `Surface` directly so the ladder level is explicit at the call site.
 */
export function Card({ onPress, style, children, ...props }: ViewProps & { onPress?: () => void }) {
  return (
    <Surface level="raised" onPress={onPress} style={style} {...props}>
      {children}
    </Surface>
  );
}
