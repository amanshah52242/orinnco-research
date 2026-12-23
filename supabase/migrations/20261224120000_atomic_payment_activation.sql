-- Make individual subscription activation and payment marking one atomic,
-- idempotent database transaction. The caller must verify the Razorpay link,
-- amount and currency before invoking this function.
CREATE OR REPLACE FUNCTION public.orinnco_activate_payment(
    p_payment_link_id TEXT,
    p_days INTEGER,
    p_bought_plan TEXT
) RETURNS TEXT
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_payment public.payments%ROWTYPE;
    v_subscription public.subscriptions%ROWTYPE;
    v_start TIMESTAMPTZ := NOW();
    v_plan TEXT;
BEGIN
    IF p_days IS NULL OR p_days < 1 OR p_days > 3650 THEN
        RAISE EXCEPTION 'Invalid subscription duration';
    END IF;
    IF p_bought_plan NOT IN ('pro', 'researcher') THEN
        RAISE EXCEPTION 'Invalid purchased plan';
    END IF;

    SELECT * INTO v_payment
    FROM public.payments
    WHERE payment_link_id = p_payment_link_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RETURN 'unknown';
    END IF;
    IF v_payment.status = 'paid' THEN
        RETURN 'already';
    END IF;
    IF v_payment.status <> 'created' THEN
        RETURN 'not_pending';
    END IF;

    SELECT * INTO v_subscription
    FROM public.subscriptions
    WHERE user_id = v_payment.user_id
    FOR UPDATE;

    IF FOUND AND v_subscription.status = 'active'
       AND v_subscription.current_period_end > v_start THEN
        v_start := v_subscription.current_period_end;
    END IF;

    v_plan := CASE
        WHEN p_bought_plan = 'researcher' THEN 'researcher'
        WHEN v_subscription.plan = 'researcher'
             AND v_subscription.status = 'active'
             AND (v_subscription.current_period_end IS NULL
                  OR v_subscription.current_period_end > NOW()) THEN 'researcher'
        ELSE 'pro'
    END;

    INSERT INTO public.subscriptions (
        user_id, plan, status, current_period_end, source, updated_at
    ) VALUES (
        v_payment.user_id, v_plan, 'active',
        v_start + make_interval(days => p_days), 'payment', NOW()
    )
    ON CONFLICT (user_id) DO UPDATE SET
        plan = EXCLUDED.plan,
        status = 'active',
        current_period_end = EXCLUDED.current_period_end,
        source = 'payment',
        updated_at = NOW();

    UPDATE public.payments
    SET status = 'paid',
        paid_at = NOW()
    WHERE id = v_payment.id;

    RETURN 'paid';
END;
$$;

REVOKE ALL ON FUNCTION public.orinnco_activate_payment(TEXT, INTEGER, TEXT) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.orinnco_activate_payment(TEXT, INTEGER, TEXT) TO service_role;
