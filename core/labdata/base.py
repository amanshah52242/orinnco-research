"""Helper to write catalog entries compactly."""


def E(name, arch, kind, domains, principle, uses, amount, when, why, specs, price, makers, **kw):
    """One machine.

    name      shown everywhere and used for search
    arch      3D model type (core/labtools_3d.py)
    kind      test type (core/labtools_sim.py)
    domains   "Microbiology, Clinical" (first one = where it is used most)
    principle how it works
    uses      "use one; use two; ..."
    amount    how much sample / volume it takes (kitna)
    when      when to use it (kab)
    why       why it matters (kyu)
    specs     "spec one; spec two"
    price     approximate price in India
    makers    typical manufacturers and suppliers
    kw        alias=[...], color=0xRRGGBB, sim="pcr" (hands-on 3D sim in core/lab3d.py),
              and kind-specific settings such as q=, samples=, panel=, mode=, img=
    """
    return dict(
        name=name, arch=arch, kind=kind,
        domains=[d.strip() for d in domains.split(",") if d.strip()],
        principle=principle,
        uses=[u.strip() for u in uses.split(";") if u.strip()],
        amount=amount, when=when, why=why,
        specs=[s.strip() for s in specs.split(";") if s.strip()],
        price=price, makers=makers, **kw,
    )
