CREATE TABLE IF NOT EXISTS live_session (
  session_id VARCHAR(64) PRIMARY KEY,
  room_id VARCHAR(64) NOT NULL,
  state VARCHAR(24) NOT NULL,
  version BIGINT NOT NULL DEFAULT 0,
  created_at TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  INDEX idx_room_start (room_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
