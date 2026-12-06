-- Private bucket for retail CSV uploads. Django uses its server-side Supabase
-- secret key, so browser clients receive no direct bucket permissions.
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES (
    'retail-datasets',
    'retail-datasets',
    false,
    52428800,
    ARRAY['text/csv', 'application/vnd.ms-excel', 'application/octet-stream']
)
ON CONFLICT (id) DO UPDATE
SET name = EXCLUDED.name,
    public = false,
    file_size_limit = EXCLUDED.file_size_limit,
    allowed_mime_types = EXCLUDED.allowed_mime_types;
