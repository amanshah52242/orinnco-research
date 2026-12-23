-- Track branded invoice delivery so retries never send duplicate emails.
alter table public.payments
  add column if not exists invoice_email_sent_at timestamptz;

create index if not exists payments_invoice_email_pending_idx
  on public.payments (status, created_at)
  where status = 'paid' and invoice_email_sent_at is null;
