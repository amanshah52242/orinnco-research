-- Private in-app notifications for college teacher/student workflows.
create table if not exists public.college_notifications (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    college_id uuid not null references public.colleges(id) on delete cascade,
    title text not null,
    message text,
    kind text not null default 'general',
    link text,
    created_at timestamptz not null default now(),
    read_at timestamptz
);
create index if not exists college_notifications_user_created_idx
    on public.college_notifications(user_id, created_at desc);
create index if not exists college_notifications_unread_idx
    on public.college_notifications(user_id, read_at)
    where read_at is null;
alter table public.college_notifications enable row level security;
drop policy if exists "Users can read own college notifications" on public.college_notifications;
create policy "Users can read own college notifications"
    on public.college_notifications for select
    using (auth.uid() = user_id);
