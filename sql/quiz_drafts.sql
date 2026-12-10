begin;
create table if not exists public.quiz_drafts (
    user_id text primary key,
    attempt_id uuid not null unique,
    revision integer not null default 0,
    question_ids jsonb not null,
    matkul text not null,
    deadline timestamptz,
    answers jsonb not null default '{}'::jsonb
);
alter table public.quiz_drafts enable row level security;
revoke all on public.quiz_drafts from public, anon, authenticated;
grant select, insert, update, delete on public.quiz_drafts to service_role;
commit;
