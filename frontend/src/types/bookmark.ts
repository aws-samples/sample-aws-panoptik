export interface Bookmark {
  bookmark_id: string;
  user_id: string;
  name: string;
  view_state: Record<string, unknown>;
  created_at: string;
}

export interface BookmarkCreate {
  name: string;
  view_state: Record<string, unknown>;
}
