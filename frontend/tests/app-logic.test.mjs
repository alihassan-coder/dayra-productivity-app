import test from 'node:test';
import assert from 'node:assert/strict';
import { validateRegistration } from '../utils/validation.ts';
import { toggleTaskCompletion } from '../utils/tasks.ts';

test('registration accepts the intended username/password flow', () => {
  assert.equal(validateRegistration({ name: 'Ali', username: ' Ali.Hassan ', password: 'safe-pass', confirmPassword: 'safe-pass' }), null);
});

test('registration rejects whitespace, invalid usernames, weak passwords, and mismatches', () => {
  assert.match(validateRegistration({ name: ' ', username: 'ali', password: 'safe-pass', confirmPassword: 'safe-pass' }) ?? '', /call you/);
  assert.match(validateRegistration({ name: 'Ali', username: 'ali hassan', password: 'safe-pass', confirmPassword: 'safe-pass' }) ?? '', /letters/);
  assert.match(validateRegistration({ name: 'Ali', username: 'ali', password: 'short', confirmPassword: 'short' }) ?? '', /8 characters/);
  assert.match(validateRegistration({ name: 'Ali', username: 'ali', password: 'safe-pass', confirmPassword: 'different' }) ?? '', /do not match/);
});

test('optimistic completion updates only the selected task and supports undo', () => {
  const original = [{ id: 'one', status: 'pending', title: 'First' }, { id: 'two', status: 'blocked', title: 'Second' }];
  const completed = toggleTaskCompletion(original, 'one');
  assert.equal(completed[0].status, 'completed');
  assert.equal(completed[1], original[1]);
  assert.equal(toggleTaskCompletion(completed, 'one')[0].status, 'pending');
});
