ALTER TABLE releases
  ADD COLUMN IF NOT EXISTS restored_from_release_id UUID REFERENCES releases(id) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS idx_releases_restored_from_release_id
  ON releases(restored_from_release_id);

