export interface RegistrationInput { name: string; username: string; password: string; confirmPassword: string }
export function validateRegistration(input: RegistrationInput): string | null {
  const username = input.username.trim().toLowerCase();
  if (!input.name.trim()) return 'Tell us what to call you.';
  if (username.length < 3 || username.length > 32) return 'Username must be between 3 and 32 characters.';
  if (!/^[a-z0-9._-]+$/.test(username)) return 'Use letters, numbers, dots, dashes, or underscores.';
  if (input.password.length < 8) return 'Password must be at least 8 characters.';
  if (input.password !== input.confirmPassword) return 'Passwords do not match.';
  return null;
}
