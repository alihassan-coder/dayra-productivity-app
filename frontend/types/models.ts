export type TaskStatus = 'pending' | 'in_progress' | 'completed' | 'blocked' | 'cancelled';
export type Priority = 'low' | 'medium' | 'high' | 'urgent';

export interface User {
  id: string;
  name: string;
  username: string;
  timezone?: string;
  theme?: 'system' | 'light' | 'dark' | 'paper' | 'midnight' | 'clay';
  ai_tone?: 'calm' | 'direct' | 'encouraging' | 'balanced';
}

export interface TaskEvent { id: string; event_type: string; note?: string; created_at: string }
export interface Task {
  id: string;
  title: string;
  description?: string;
  status: TaskStatus;
  priority: Priority;
  due_at?: string;
  estimated_minutes?: number;
  project_id?: string;
  goal_id?: string;
  tags?: string[];
  blocker_note?: string;
  blocker_category?: string;
  postponement_count?: number;
  events?: TaskEvent[];
  created_at: string;
}
export interface Goal { id: string; title: string; description?: string; status: string; deadline?: string; progress?: number; ai_summary?: string }
export interface Project { id: string; title: string; description?: string; status: string; goal_id?: string; task_count?: number; completed_task_count?: number }
export interface Commitment { id: string; title: string; due_at?: string; status: string }
export interface Memory { id: string; content: string; category?: string; created_at: string }
export interface Message { id: string; role: 'user' | 'assistant'; content: string; created_at: string }
export interface Conversation { id: string; title?: string; updated_at?: string; last_message_at?: string; messages?: Message[] }
export interface Insight { id?: string; title: string; body: string; kind?: string }
export interface Review { id: string; period_start: string; summary?: string; notes?: string; completed_tasks?: Task[]; incomplete_tasks?: Task[]; blockers?: string[] }
export interface NotificationPreferences {
  enabled: boolean;
  daily_briefing_enabled: boolean;
  daily_briefing_time: string;
  evening_review_enabled: boolean;
  evening_review_time: string;
  overdue_follow_up: boolean;
  quiet_hours_enabled: boolean;
  quiet_hours_start: string;
  quiet_hours_end: string;
  intensity: 'minimal' | 'balanced' | 'proactive';
}
