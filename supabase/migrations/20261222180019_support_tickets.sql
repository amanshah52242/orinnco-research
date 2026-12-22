-- ORINNCO Support Center: private user tickets with admin-managed status and replies.
create table if not exists public.support_tickets (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    email text,
    category text not null default 'General',
    subject text not null,
    message text not null,
    status text not null default 'Open'
        check (status in ('Open', 'In progress', 'Waiting for user', 'Resolved', 'Closed')),
    admin_response text,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index if not exists support_tickets_user_created_idx
    on public.support_tickets (user_id, created_at desc);

alter table public.support_tickets enable row level security;

drop policy if exists "Users can view their own support tickets" on public.support_tickets;
create policy "Users can view their own support tickets"
    on public.support_tickets for select
    to authenticated
    using ((select auth.uid()) = user_id);

drop policy if exists "Users can create their own support tickets" on public.support_tickets;
create policy "Users can create their own support tickets"
    on public.support_tickets for insert
    to authenticated
    with check ((select auth.uid()) = user_id);

grant select, insert on public.support_tickets to authenticated;
grant all on public.support_tickets to service_role;

-- Remove broad default grants inherited by this project; users can only read and create their own tickets.
revoke all on public.support_tickets from anon;
revoke update, delete on public.support_tickets from authenticated;
