export function toggleTaskCompletion<T extends { id: string; status: string }>(tasks: T[], id: string): T[] {
  return tasks.map(task => task.id === id ? { ...task, status: task.status === 'completed' ? 'pending' : 'completed' } : task);
}
