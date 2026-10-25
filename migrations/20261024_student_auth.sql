-- Add optional student credentials without changing existing biometric data.
-- Existing students keep NULL username/password_hash and can continue using FaceID.
alter table public.students
    add column if not exists username text,
    add column if not exists password_hash text;

-- Usernames are normalized to lowercase by the application. This expression
-- index also prevents case-only duplicates if rows are inserted outside it.
create unique index if not exists students_username_lower_uidx
    on public.students (lower(username))
    where username is not null;
