create or replace function public.orinnco_sync_payment_amount_minor()
returns trigger
language plpgsql
set search_path = public
as $$
begin
  -- Backward compatibility for an older Streamlit instance that still inserts
  -- amount_paise but does not yet send the newer amount_minor column.
  if new.amount_minor is null then
    new.amount_minor := new.amount_paise;
  end if;

  if new.amount_paise is null then
    new.amount_paise := new.amount_minor;
  end if;

  return new;
end;
$$;

drop trigger if exists trg_orinnco_sync_payment_amount_minor on public.payments;
create trigger trg_orinnco_sync_payment_amount_minor
before insert or update of amount_paise, amount_minor
on public.payments
for each row
execute function public.orinnco_sync_payment_amount_minor();
