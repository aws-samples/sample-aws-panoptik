export interface LogEntry {
  timestamp: string;
  message: string;
  log_stream: string;
  ingestion_time: string;
}

export interface LogsResponse {
  log_group: string;
  entries: LogEntry[];
  next_token: string | null;
}

export interface LogQueryResponse {
  query_id: string;
  status: string;
  results: LogEntry[];
}

export interface ActivityEvent {
  event_name: string;
  event_time: string;
  username: string;
  source_ip: string;
  event_source: string;
  read_only: boolean;
  error_code: string | null;
  error_message: string | null;
}

export interface ActivityResponse {
  resource_id: string;
  events: ActivityEvent[];
  cached_at: string | null;
}
