-- Run this once in Supabase Dashboard > SQL Editor.
-- These tables use service-role access from Streamlit Secrets only.

create table if not exists public.app_db_snapshots (
  snapshot_id text primary key,
  created_at timestamptz not null default now(),
  db_payload jsonb not null
);

alter table public.app_db_snapshots enable row level security;
-- Do not add anon/authenticated policies. The Streamlit service-role key bypasses RLS.

create table if not exists public.generated_notebooks (
  student_id text not null,
  notebook_key text not null,
  payload jsonb not null,
  updated_at timestamptz not null default now(),
  primary key (student_id, notebook_key)
);

alter table public.generated_notebooks enable row level security;
-- Keep access restricted to the server-side service-role key.
