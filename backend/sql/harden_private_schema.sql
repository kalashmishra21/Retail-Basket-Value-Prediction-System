-- Enforce row-level access control on every table in the private Django schema.
-- The Django backend uses the table owner; Data API roles have no schema access.
ALTER TABLE retail."django_admin_log" ENABLE ROW LEVEL SECURITY;
ALTER TABLE retail."users" ENABLE ROW LEVEL SECURITY;
ALTER TABLE retail."users_groups" ENABLE ROW LEVEL SECURITY;
ALTER TABLE retail."users_user_permissions" ENABLE ROW LEVEL SECURITY;
ALTER TABLE retail."datasets" ENABLE ROW LEVEL SECURITY;
ALTER TABLE retail."model_metrics" ENABLE ROW LEVEL SECURITY;
ALTER TABLE retail."predictions" ENABLE ROW LEVEL SECURITY;
ALTER TABLE retail."notification_settings" ENABLE ROW LEVEL SECURITY;
ALTER TABLE retail."prediction_features" ENABLE ROW LEVEL SECURITY;
ALTER TABLE retail."api_request_logs" ENABLE ROW LEVEL SECURITY;
ALTER TABLE retail."auth_permission" ENABLE ROW LEVEL SECURITY;
ALTER TABLE retail."auth_group" ENABLE ROW LEVEL SECURITY;
ALTER TABLE retail."auth_group_permissions" ENABLE ROW LEVEL SECURITY;
ALTER TABLE retail."authtoken_token" ENABLE ROW LEVEL SECURITY;
ALTER TABLE retail."django_content_type" ENABLE ROW LEVEL SECURITY;
ALTER TABLE retail."django_session" ENABLE ROW LEVEL SECURITY;
ALTER TABLE retail."django_migrations" ENABLE ROW LEVEL SECURITY;
