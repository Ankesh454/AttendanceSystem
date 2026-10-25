-- Repair the schema fields reported as pending by Admin > Settings / System.
-- Run this in the SQL Editor for the same Supabase project configured by the app.
-- Safe to rerun: every column addition is guarded with IF NOT EXISTS.

alter table public.students
    add column if not exists is_active boolean not null default true;

alter table public.teachers
    add column if not exists is_active boolean not null default true;

alter table public.teachers
    add column if not exists phone_number text;

alter table public.admins
    add column if not exists is_active boolean not null default true;

notify pgrst, 'reload schema';
