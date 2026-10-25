-- Compatibility migration for databases where the earlier draft of
-- 20261025_admin_dashboard.sql was applied. The singleton flag carried no
-- account information and prevented provisioning additional authorized admins.
alter table public.admins
    drop constraint if exists admins_singleton_key;

alter table public.admins
    drop column if exists singleton;
