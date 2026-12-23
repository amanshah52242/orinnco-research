-- Country-based multi-currency pricing metadata for ORINNCO.
-- Run once in Supabase SQL Editor before enabling international checkout.
ALTER TABLE public.payments
    ALTER COLUMN amount_paise TYPE BIGINT,
    ADD COLUMN IF NOT EXISTS amount_minor BIGINT,
    ADD COLUMN IF NOT EXISTS currency TEXT NOT NULL DEFAULT 'INR',
    ADD COLUMN IF NOT EXISTS country TEXT NOT NULL DEFAULT 'IN';

-- Preserve historical INR rows; their paise value is also their smallest-unit value.
UPDATE public.payments
SET amount_minor = amount_paise
WHERE amount_minor IS NULL;

ALTER TABLE public.college_plan_orders
    ALTER COLUMN amount_paise TYPE BIGINT,
    ADD COLUMN IF NOT EXISTS amount_minor BIGINT,
    ADD COLUMN IF NOT EXISTS currency TEXT NOT NULL DEFAULT 'INR',
    ADD COLUMN IF NOT EXISTS country TEXT NOT NULL DEFAULT 'IN';

UPDATE public.college_plan_orders
SET amount_minor = amount_paise
WHERE amount_minor IS NULL;

ALTER TABLE public.payments
    ALTER COLUMN amount_minor SET NOT NULL;
ALTER TABLE public.college_plan_orders
    ALTER COLUMN amount_minor SET NOT NULL;
