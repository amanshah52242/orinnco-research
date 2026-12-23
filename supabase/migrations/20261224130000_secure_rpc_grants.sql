-- Ensure the atomic payment/college and revenue RPCs are not callable
-- through the public PostgREST API by anonymous or authenticated clients.
REVOKE ALL ON FUNCTION public.orinnco_activate_payment(TEXT, INTEGER, TEXT, TEXT)
    FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.orinnco_activate_payment(TEXT, INTEGER, TEXT, TEXT)
    TO service_role;

REVOKE ALL ON FUNCTION public.orinnco_activate_college_order(UUID)
    FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.orinnco_activate_college_order(UUID)
    TO service_role;

REVOKE ALL ON FUNCTION public.orinnco_revenue_totals()
    FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.orinnco_revenue_totals()
    TO service_role;
