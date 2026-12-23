-- ORINNCO college plan checkout orders. Only the server service role can read/write these records.
create table if not exists public.college_plan_orders (
    id uuid primary key default gen_random_uuid(),
    reference_id text not null unique,
    payment_link_id text unique,
    institution_name text not null check (char_length(institution_name) between 2 and 150),
    buyer_name text not null check (char_length(buyer_name) between 2 and 100),
    buyer_email text not null check (char_length(buyer_email) between 5 and 150),
    phone text,
    city text,
    tier text not null check (tier in ('department', 'campus', 'custom')),
    seat_limit integer not null check (seat_limit between 1 and 100000),
    dean_email text not null,
    dean_name text,
    second_admin_email text,
    second_admin_name text,
    second_admin_role text not null default 'hod' check (second_admin_role in ('hod', 'lab_instructor')),
    amount_paise integer not null check (amount_paise > 0),
    status text not null default 'pending' check (status in ('pending', 'paid', 'activated', 'cancelled')),
    college_id uuid references public.colleges(id) on delete set null,
    paid_at timestamptz,
    created_at timestamptz not null default now()
);
create index if not exists college_plan_orders_status_created_idx
    on public.college_plan_orders (status, created_at desc);
alter table public.college_plan_orders enable row level security;
revoke all on public.college_plan_orders from anon, authenticated;
grant all on public.college_plan_orders to service_role;
