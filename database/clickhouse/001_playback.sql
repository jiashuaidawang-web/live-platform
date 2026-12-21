CREATE TABLE IF NOT EXISTS playback_sample (
    session_id String, sample_at DateTime64(3,'UTC'), bytes_sent UInt64,
    startup_ms Nullable(UInt32), stalled_ms UInt32
) ENGINE=MergeTree ORDER BY (session_id,sample_at);
