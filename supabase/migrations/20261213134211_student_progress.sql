create table public.pulse_applications (
  student_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  slug text not null check (slug ~ '^[a-z0-9][a-z0-9-]{1,90}$'),
  status text not null check (status in ('Interested','Preparing','Applied','Not applying')),
  deadline date,
  revision uuid not null default gen_random_uuid(),
  primary key (student_id, slug)
);
alter table public.pulse_applications enable row level security;
revoke all on public.pulse_applications from public, anon, authenticated;
grant select, delete on public.pulse_applications to authenticated;
grant insert (slug,status,deadline), update (status,deadline,revision) on public.pulse_applications to authenticated;
create policy student_owns_application on public.pulse_applications
  for all to authenticated
  using ((select auth.uid()) = student_id)
  with check ((select auth.uid()) = student_id);
