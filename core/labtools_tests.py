"""Every test a machine can perform.

A machine's main test comes from its own kind. Extra tests reuse other simulators with a
different mode, panel, element or image type, the way one real instrument runs several methods.
Each sample inside a test is a further variant (for example each specimen or each assay).
"""
from core.labtools_sim import get_kind

MAIN = {
    "incubate": "Culture incubation and growth", "sterilize": "Sterilisation cycle", "heat": "Heating to a set temperature", "cold": "Cold storage check",
    "weigh": "Accurate weighing", "mix": "Mixing", "centrifuge": "Centrifugal separation", "meter": "Measurement", "purify": "Water purification",
    "airflow": "Safe aseptic work", "vacuum": "Vacuum application", "desiccate": "Drying and dry storage", "flame": "Flame and heating",
    "microscope": "Observe a specimen", "spectrum": "UV-Vis absorbance and concentration", "irspec": "Infrared / Raman spectrum", "fluor": "Fluorescence measurement",
    "color": "Colour measurement", "atomic": "Element analysis", "nmr": "NMR spectrum", "mass": "Mass spectrum (m/z)", "cd": "Secondary structure (CD)",
    "chrom": "Chromatographic separation", "tlc": "Chromatography and Rf values", "pcr": "PCR amplification", "qpcr": "Real-time quantification (Ct)",
    "dpcr": "Absolute copy counting", "gel": "Gel electrophoresis", "blot": "Blotting and detection", "seq": "DNA sequencing", "extract": "Nucleic acid extraction",
    "electroporate": "Electroporation (transformation)", "imaging": "Gel / blot imaging", "reader": "Microplate assay", "washer": "Plate washing",
    "colony": "Colony count (CFU/mL)", "cellcount": "Cell count and viability", "airsample": "Air microbial count", "streak": "Streak plate isolation",
    "microid": "Identification and antibiotic sensitivity", "growth": "Growth curve and doubling time", "filter": "Filtration / separation",
    "clinical": "Clinical test", "food": "Food analysis", "texture": "Texture analysis", "rheo": "Viscosity", "bioreactor": "Fermentation run",
    "dryer": "Drying", "lyse": "Cell disruption", "glass": "Use the apparatus", "ecg": "12-lead ECG", "xray": "X-ray imaging",
}
PANEL_LABEL = {"biochem": "Clinical chemistry (glucose, urea, creatinine, LFT)", "cbc": "Complete blood count (CBC)", "lyte": "Electrolytes (Na, K, Cl)",
               "abg": "Blood gas (pH, pO2, pCO2)", "coag": "Coagulation (PT/INR, aPTT)", "hba1c": "HbA1c (diabetes control)", "urine": "Urine routine (dipstick)",
               "esr": "ESR", "thyroid": "Thyroid profile (TSH, T3, T4)", "clia": "Hormones and markers (CLIA)", "bili": "Bilirubin", "glucose": "Blood glucose",
               "osmo": "Osmolality"}
IMG_LABEL = {"bright": "Bright-field", "dark": "Dark-field", "phase": "Phase contrast", "fluor": "Fluorescence", "confocal": "Confocal optical sections",
             "polar": "Polarised light", "stereo": "3D low-power (stereo)", "sem": "Surface imaging (SEM)", "tem": "Internal ultrastructure (TEM)", "afm": "Surface topography (AFM)"}
ELEMENT_NAME = {"Na": "Sodium", "K": "Potassium", "Li": "Lithium", "Ca": "Calcium", "Pb": "Lead", "Cd": "Cadmium", "As": "Arsenic", "Zn": "Zinc", "Fe": "Iron", "Hg": "Mercury"}
FOOD_LABEL = {"moisture": "Moisture content", "fat": "Fat content", "protein": "Protein content", "ash": "Ash (total minerals)", "energy": "Energy (kcal)", "fiber": "Crude fibre"}
CHROM_LABEL = {"hplc": "HPLC separation", "uhplc": "UHPLC fast separation", "gc": "GC separation of volatiles", "gcms": "GC-MS identification", "lcms": "LC-MS identification",
               "ic": "Ion chromatography", "fplc": "Protein purification (FPLC)", "flash": "Flash purification", "prep": "Preparative purification"}

# machine id -> extra tests: (label, overrides). Overrides replace keys of the machine dict.
EXTRA = {
    # spectroscopy
    "uv-visible-spectrophotometer": [("DNA/RNA purity (A260/280)", dict(kind="spectrum", mode="nano")), ("Bacterial growth curve (OD600)", dict(kind="growth")),
                                     ("Colour of solutions", dict(kind="color"))],
    "nanodrop-spectrophotometer": [("Full UV-Vis scan", dict(kind="spectrum", mode=""))],
    "fluorimeter": [("dsDNA / RNA / protein quantification", dict(kind="fluor", mode="qubit"))],
    "spectrofluorometer": [("dsDNA / RNA / protein quantification", dict(kind="fluor", mode="qubit"))],
    "qubit-fluorometer": [("Fluorescence spectrum", dict(kind="fluor", mode=""))],
    "microplate-reader": [("Bacterial growth curve in a plate", dict(kind="growth")), ("Fluorescence assay", dict(kind="fluor", mode="qubit"))],
    "elisa-reader": [("MTT viability and Bradford protein", dict(kind="reader", assay="mtt"))],
    # clinical
    "semi-automatic-biochemistry-analyzer": [("Blood glucose", dict(panel="glucose")), ("Bilirubin", dict(panel="bili"))],
    "fully-automatic-biochemistry-analyzer": [("Electrolytes (ISE module)", dict(panel="lyte")), ("Blood glucose", dict(panel="glucose")),
                                              ("Bilirubin", dict(panel="bili")), ("HbA1c", dict(panel="hba1c"))],
    "blood-gas-analyzer": [("Electrolytes (Na, K, Cl)", dict(panel="lyte"))],
    "immunoassay-analyzer": [("Hormones and markers", dict(panel="clia"))],
    "clia-analyzer": [("Thyroid profile (TSH, T3, T4)", dict(panel="thyroid"))],
    # molecular biology
    "real-time-pcr-machine-qpcr": [("End-point PCR", dict(kind="pcr")), ("Absolute copies (digital)", dict(kind="dpcr"))],
    "gel-electrophoresis-unit": [("Protein gel (SDS-PAGE)", dict(mode="protein"))],
    "automated-dna-extractor": [("RNA extraction", dict(mode="rna"))],
    "rna-extraction-system": [("DNA extraction", dict(mode="dna"))],
    "western-blotting-system": [("Southern blot (DNA)", dict(mode="southern")), ("Northern blot (RNA)", dict(mode="northern"))],
    # chromatography
    "hplc-system": [("Preparative purification", dict(mode="prep"))],
    "uhplc-system": [("Standard HPLC method", dict(mode="hplc"))],
    "gc-ms": [("GC separation (FID)", dict(mode="gc")), ("Mass spectrum of a peak", dict(kind="mass"))],
    "lc-ms": [("HPLC (UV detector)", dict(mode="hplc")), ("Mass spectrum (m/z)", dict(kind="mass"))],
    "lc-ms-ms": [("HPLC (UV detector)", dict(mode="hplc")), ("Mass spectrum (m/z)", dict(kind="mass"))],
    # microscopy
    "compound-microscope": [("Dark-field (with dark-field condenser)", dict(img="dark")), ("Phase contrast (with phase kit)", dict(img="phase"))],
    "fluorescence-microscope": [("Bright-field", dict(img="bright"))],
    "confocal-microscope": [("Wide-field fluorescence", dict(img="fluor"))],
    "inverted-microscope": [("Bright-field", dict(img="bright")), ("Fluorescence", dict(img="fluor"))],
    "digital-microscope": [("3D low-power view", dict(img="stereo"))],
    "live-cell-imaging-system": [("Fluorescence time-lapse", dict(img="fluor"))],
    "electron-microscope": [("Internal ultrastructure (TEM mode)", dict(img="tem"))],
    "polarizing-microscope": [("Bright-field", dict(img="bright"))],
    # microbiology / general
    "incubator": [("Growth curve (OD600)", dict(kind="growth"))],
    "bacterial-incubator": [("Growth curve (OD600)", dict(kind="growth")), ("Colony count after incubation", dict(kind="colony"))],
    "orbital-shaker-incubator": [("Growth curve (OD600)", dict(kind="growth"))],
    "hot-air-oven": [("Drying at a set temperature", dict(kind="heat"))],
    "muffle-furnace": [("Fibre residue ashing", dict(test="fiber"))],
    "food-fat-analyzer": [("Moisture content", dict(test="moisture"))],
    "protein-analyzer": [("Fat content", dict(test="fat"))],
    "tangential-flow-filtration-system": [("Ultrafiltration (concentrate protein)", dict(mode="uf")), ("Microfiltration (clarify broth)", dict(mode="mf"))],
    "laminar-air-flow-cabinet": [("Streak plate isolation", dict(kind="streak"))],
    "biosafety-cabinet": [("Streak plate isolation", dict(kind="streak"))],
    # glassware
    "petri-dish": [("Streak plate isolation", dict(kind="streak")), ("Colony count", dict(kind="colony"))],
    "inoculation-needle": [("Streak plate isolation", dict(kind="streak"))],
    "glass-slide": [("Covering the mount", dict(task="mount"))],
    "test-tube": [("Arranging tubes for an experiment", dict(task="organise"))],
    "cuvette": [("Read absorbance in the spectrophotometer", dict(kind="spectrum", mode=""))],
}


def main_label(m):
    k = m["kind"]
    if k == "clinical":
        return PANEL_LABEL.get(m.get("panel"), MAIN[k])
    if k == "microscope":
        return IMG_LABEL.get(m.get("img"), "Bright-field") + " observation"
    if k == "food":
        return FOOD_LABEL.get(m.get("test"), MAIN[k])
    if k == "chrom":
        return CHROM_LABEL.get(m.get("mode"), MAIN[k])
    if k == "meter" and m.get("q"):
        return f"{m['q'][0]} measurement"
    if k == "atomic":
        return f"Element analysis ({len(get_kind(m).elements())} elements)"
    if k in ("gel", "blot", "extract") and m.get("mode"):
        return {"protein": "Protein gel (SDS-PAGE)", "western": "Western blot (protein)", "southern": "Southern blot (DNA)", "northern": "Northern blot (RNA)",
                "dna": "DNA extraction", "rna": "RNA extraction"}.get(m["mode"], MAIN[k])
    return MAIN.get(k, "Main test")


def tests_for(m):
    """List of (label, machine_variant). The first one is the machine's main test."""
    out = [(main_label(m), m)]
    for label, ov in EXTRA.get(m["id"], []):
        out.append((label, dict(m, **ov)))
    return out
