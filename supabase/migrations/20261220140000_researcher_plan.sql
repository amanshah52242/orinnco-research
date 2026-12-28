-- ORINNCO: Researcher / PhD plan (subscriptions.plan = 'researcher').
-- Run once in Supabase > SQL Editor before turning on online payments. Safe to run again.
-- Plans: free, pro (= Student plan, Rs 1001/year), college (institutional seat rate based on the current Student price, Rs 1001/year),
--        researcher (= Researcher / PhD plan, Rs 1111/year: everything).

-- Replace the old check on subscriptions.plan (it allowed only free / pro / college)
DO $$
DECLARE c record;
BEGIN
    FOR c IN SELECT conname FROM pg_constraint
             WHERE conrelid = 'public.subscriptions'::regclass AND contype = 'c'
               AND pg_get_constraintdef(oid) ILIKE '%plan%'
    LOOP
        EXECUTE format('ALTER TABLE public.subscriptions DROP CONSTRAINT %I', c.conname);
    END LOOP;
END $$;

ALTER TABLE public.subscriptions ADD CONSTRAINT subscriptions_plan_check
    CHECK (plan IN ('free', 'pro', 'college', 'researcher'));
