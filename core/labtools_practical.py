"""Lab practical record for every machine: aim, requirements, precautions, procedure, conclusion.

Each test kind (and some kind:mode pairs) has a template; machine-specific words are filled in.
The procedure combines a preparation part, the machine's own operating steps (the same steps the
3D tutor walks through) and a shutdown part, like a practical file in a real lab.
"""

PPE = ["Lab coat (buttoned)", "Nitrile gloves", "Safety goggles"]

# aim: {name} = machine, {sample} = chosen sample. need = apparatus and materials. prec = precautions.
T = {
    "incubate": dict(
        aim="To grow {sample} at its correct temperature in the {name} and measure growth as optical density (OD600).",
        need=["{name}", "Inoculated culture tubes or flasks / Petri plates", "Sterile inoculating loop", "Bunsen burner or spirit lamp",
              "Thermometer (to cross-check the display)", "Spectrophotometer and cuvettes for OD600", "Marker pen and labels", "70% ethanol for wiping"],
        prec=["Check the set temperature on a separate thermometer before loading cultures.", "Do not open the door often; every opening drops the temperature.",
              "Keep plates upside down so condensation does not drip on colonies.", "Never incubate an unknown culture above 37 °C unless told to; pathogens grow best near body temperature.",
              "Wipe spills at once with disinfectant and report them."]),
    "incubate:shake": dict(
        aim="To grow {sample} in a shaking incubator and see how temperature and shaking (aeration) affect growth (OD600).",
        need=["{name}", "Conical flasks with cotton plugs or vented caps (fill only 10-20% of volume)", "Sterile broth medium", "Starter culture",
              "Flask clamps fitted to the platform", "Spectrophotometer and cuvettes", "Pipettes and sterile tips"],
        prec=["Fix every flask firmly in its clamp before starting the shaker.", "Balance flasks across the platform.",
              "Do not overfill flasks; liquid can splash out and air cannot mix in.", "Stop the shaker fully before opening the lid."]),
    "incubate:anaerobic": dict(
        aim="To grow {sample} without oxygen in the {name} and compare growth with and without anaerobic conditions.",
        need=["{name}", "Anaerobic gas cylinder (N2/H2/CO2 mix) or gas packs", "Anaerobic indicator strip", "Pre-reduced media plates", "Sterile loop", "Gloves for the glove ports"],
        prec=["Check the indicator strip turns colourless (no oxygen) before trusting results.", "Load material through the airlock, never by opening the main chamber.",
              "Gas mixtures with hydrogen are flammable; keep flames away.", "Check gloves for holes before putting your hands in."]),
    "sterilize:steam": dict(
        aim="To sterilise {sample} in the {name} using steam under pressure (121 °C, 15 psi) and confirm sterility with an indicator.",
        need=["{name}", "Distilled water for the chamber", "Autoclave tape or chemical indicator strip", "Biological indicator (Geobacillus spores) for validation",
              "Heat-resistant gloves", "Autoclavable bags/trays", "Loosely capped bottles (caps half turned)"],
        prec=["Fill water to the mark before switching on; never run the autoclave dry.", "Loosen all caps; closed bottles can burst.",
              "Never open the lid while the pressure gauge is above zero.", "Wear heat-resistant gloves and stand aside when opening; steam burns.",
              "Do not autoclave flammable solvents, bleach or sealed containers."]),
    "sterilize:dry": dict(
        aim="To sterilise dry glassware ({sample}) in the {name} with hot air (160-180 °C) and check the time-temperature needed.",
        need=["{name}", "Clean, dry glassware wrapped in aluminium foil or in metal canisters", "Heat-resistant gloves or tongs", "Thermometer", "Chemical indicator strip"],
        prec=["Only dry, heat-stable items: no plastics, rubber or liquids.", "Let glassware cool inside the oven before removing it to prevent cracking.",
              "Do not open the door during the cycle.", "Use tongs or heat gloves; metal racks stay hot for a long time."]),
    "heat": dict(
        aim="To heat {sample} to the correct temperature in the {name} and keep it stable.",
        need=["{name}", "Thermometer or temperature probe", "Suitable heat-proof vessel (borosilicate glass)", "Heat-resistant gloves or tongs", "Timer", "Sample and labels"],
        prec=["Never leave a heating device unattended.", "Keep flammable solvents away from hot surfaces.", "Use only borosilicate (Borosil / Pyrex) glass.",
              "Check the water level in water baths before switching on.", "Let equipment cool before cleaning."]),
    "cold": dict(
        aim="To store {sample} at its correct temperature in the {name} and check that the temperature is right for it.",
        need=["{name}", "Labelled tubes, boxes or racks", "Freezer-safe gloves (cryo gloves for -80 °C)", "Thermometer / temperature log sheet", "Inventory sheet"],
        prec=["Label every item with name, date and contents before storing.", "Do not keep food or drinks in lab fridges or freezers.",
              "Close the door quickly; long openings warm the chamber.", "Wear cryo gloves at -80 °C; very cold metal causes burns.",
              "Never store flammable solvents in an ordinary (non spark-proof) fridge."]),
    "weigh": dict(
        aim="To weigh {sample} accurately on the {name} using correct taring and weighing technique.",
        need=["{name}", "Weighing boat or butter paper", "Clean spatula", "Sample", "Brush for cleaning", "Calibration weight (for checking)"],
        prec=["Place the balance on a level, vibration-free bench; check the level bubble.", "Close the draft shield doors before reading.",
              "Never weigh warm objects; rising air makes the reading wrong.", "Do not put chemicals directly on the pan.",
              "Do not exceed the maximum capacity.", "Clean spills on the pan immediately with the brush."]),
    "mix": dict(
        aim="To mix {sample} completely with the {name} at the correct speed.",
        need=["{name}", "Sample in a suitable container (beaker, flask or tube)", "Magnetic stir bar (for stirrers)", "Stir bar retriever", "Cap or Parafilm for tubes"],
        prec=["Start at low speed and increase slowly to avoid splashing.", "Cap tubes before vortexing.", "Keep hair, sleeves and cables away from moving parts.",
              "Do not heat flammable liquids on a stirrer hot plate."]),
    "centrifuge": dict(
        aim="To separate {sample} into its parts using the {name} at the correct speed (RCF, × g) and time.",
        need=["{name}", "Correct rotor and buckets / adapters", "Centrifuge tubes of the right size with caps", "Sample", "Balance tube (same mass, filled with water)",
              "Balance or scale to match tube masses", "Pipettes to collect the supernatant", "Tube rack"],
        prec=["Always balance tubes opposite each other with equal mass.", "Use only tubes rated for the speed you set.", "Close the lid before starting and never open it while the rotor is spinning.",
              "Stop at once if you hear unusual noise or vibration.", "Use sealed buckets/aerosol caps for infectious samples, and open them inside a biosafety cabinet."]),
    "meter": dict(
        aim="To measure the {q} of {sample} with the {name} after calibration.",
        need=["{name}", "Electrode / probe", "Standard (calibration) solutions", "Distilled water wash bottle", "Tissue paper", "Clean beakers", "Samples"],
        prec=["Calibrate with fresh standards before measuring.", "Rinse the probe with distilled water between samples and blot gently; never rub it.",
              "Keep the electrode tip wet in storage solution; a dry electrode gives wrong readings.", "Measure all samples at the same temperature."]),
    "purify": dict(
        aim="To produce purified water with the {name} and check its quality by conductivity.",
        need=["{name}", "Feed water supply", "Clean collection bottle or carboy", "Conductivity meter", "Log book"],
        prec=["Check that cooling water is flowing before switching on a still.", "Never let the boiler run dry.", "Discard the first portion of water collected.",
              "Store purified water covered; it absorbs CO2 and dust from air."]),
    "airflow": dict(
        aim="To use the {name} correctly so that you and your work are protected while handling {sample}.",
        need=["{name}", "70% ethanol and lint-free wipes", "Materials needed for the work, sprayed with ethanol before entering", "Waste container inside the cabinet", "Airflow monitor / tissue strip test"],
        prec=["Switch on the blower 10-15 minutes before work.", "Keep the sash at the marked working height.", "Do not block the front or back grilles with objects.",
              "Work at least 10 cm inside the cabinet; move slowly to keep the air curtain.", "Never use an open flame inside a biosafety cabinet.", "Know which cabinet type protects what: the laminar flow hood protects the sample, not you."]),
    "vacuum": dict(
        aim="To apply vacuum with the {name} for {sample} and reach the correct pressure.",
        need=["{name}", "Thick-walled vacuum tubing", "Trap (cold trap or filter flask) between pump and work", "Vacuum gauge", "Clamp", "Safety screen"],
        prec=["Always use a trap so liquids and vapours do not enter the pump.", "Use only thick-walled glassware under vacuum; ordinary flasks can implode.",
              "Check oil level (oil pumps) before running.", "Release the vacuum slowly before switching off."]),
    "desiccate": dict(
        aim="To dry and store {sample} in the {name} and check the drying by mass loss.",
        need=["{name}", "Desiccant (silica gel with colour indicator, or CaCl2)", "Vacuum grease for the lid", "Sample in an open dish", "Analytical balance"],
        prec=["Replace or regenerate silica gel when it changes colour.", "Slide the lid sideways to open; never lift it straight up.",
              "Release vacuum slowly before opening a vacuum desiccator.", "Let hot items cool a little before putting them in."]),
    "flame": dict(
        aim="To use the {name} safely to get the correct flame for {sample}.",
        need=["{name}", "Gas supply and rubber tubing in good condition", "Lighter or matches", "Tripod and wire gauze", "Heat-resistant mat", "Inoculating loop (for sterilising)"],
        prec=["Check the tubing for cracks; test for leaks with soap solution, never with a flame.", "Light the match first, then open the gas.",
              "Tie hair back and keep paper and solvents away.", "Never leave a lit burner unattended; turn off gas at the tap when done.", "Use the blue (non-luminous) flame for heating."]),
    "microscope": dict(
        aim="To observe {sample} under the {name}, choose the right magnification and focus a clear image.",
        need=["{name}", "Prepared slide of {sample} (or fresh mount)", "Coverslips", "Immersion oil (for 100×)", "Lens paper and lens cleaner", "Stains if needed", "Notebook for drawing"],
        prec=["Carry the microscope with two hands: one on the arm, one under the base.", "Always start with the lowest objective.",
              "Use the fine focus only at high power; never lower the objective onto the slide while looking through the eyepiece.",
              "Clean oil off the 100× lens with lens paper after use.", "Switch off the lamp and lower the light before putting the cover on."]),
    "spectrum": dict(
        aim="To record the absorbance of {sample} with the {name} and find its concentration using Beer-Lambert law (A = εcl).",
        need=["{name}", "Quartz cuvettes (UV) or glass/plastic cuvettes (visible)", "Blank (the solvent alone)", "Standard solutions", "Micropipette and tips", "Lint-free tissue"],
        prec=["Warm up the lamp for 15-20 minutes.", "Hold cuvettes by the frosted sides; fingerprints absorb light.",
              "Blank the instrument with the same solvent as the sample.", "Keep absorbance between 0.1 and 1.0; dilute if higher.", "Wipe drips off the cuvette before inserting."]),
    "spectrum:nano": dict(
        aim="To measure the concentration and purity (A260/280, A260/230) of {sample} with the {name} using 1-2 µL.",
        need=["{name}", "Micropipette (0.5-10 µL) and tips", "Blank buffer (same as the sample's buffer)", "Lint-free wipes", "Nuclease-free water"],
        prec=["Clean the pedestal with water and dry it before and after each sample.", "Blank with the exact buffer the sample is in.",
              "Mix the sample gently before loading; do not vortex genomic DNA.", "A260/280 near 1.8 (DNA) or 2.0 (RNA) means pure."]),
    "irspec": dict(
        aim="To record the infrared spectrum of {sample} with the {name} and identify its functional groups.",
        need=["{name}", "ATR crystal / KBr pellet press", "Spatula", "Sample", "Isopropanol and wipes for cleaning", "Reference spectra"],
        prec=["Take a background scan before the sample.", "Clean the crystal between samples so peaks do not carry over.",
              "Keep KBr dry; water gives a broad false peak near 3400 cm-1.", "Laser instruments (Raman): never look into the beam."]),
    "fluor": dict(
        aim="To measure fluorescence of {sample} with the {name} at the correct excitation and emission wavelengths.",
        need=["{name}", "Quartz fluorescence cuvette (4 clear sides) or assay tubes", "Fluorescent dye / standards", "Blank buffer", "Micropipette and tips"],
        prec=["Protect dyes from light; they bleach.", "Use the blank to subtract background.", "Very strong samples quench: dilute if the signal saturates.",
              "Use the correct excitation and emission settings for the dye."]),
    "color": dict(
        aim="To measure the colour of {sample} with the {name} and express it in numbers.",
        need=["{name}", "White and black calibration tiles", "Sample cup or cuvette", "Sample", "Tissue"],
        prec=["Calibrate on the white tile before measuring.", "Measure each sample three times at different spots and average.",
              "Keep the measuring head clean and the sample surface flat."]),
    "atomic": dict(
        aim="To find the amount of {element} in {sample} with the {name} using a calibration curve.",
        need=["{name}", "Hollow cathode lamp / source for {element}", "Standard solutions of {element}", "Digested sample", "Volumetric flasks and pipettes", "Acid-washed glassware", "Fume extraction"],
        prec=["Switch on the exhaust before lighting the flame or plasma.", "Use acid-washed plastic or glassware to avoid contamination.",
              "Wear goggles; acid digests are corrosive.", "Never look at the flame or plasma without the shield.", "Run a blank and a check standard every 10 samples."]),
    "nmr": dict(
        aim="To record the NMR spectrum of {sample} with the {name} and work out its structure from the peaks.",
        need=["{name}", "NMR tube (5 mm) and cap", "Deuterated solvent (CDCl3, D2O, DMSO-d6)", "Sample (5-20 mg)", "Pasteur pipette", "Depth gauge"],
        prec=["Remove all metal objects, phones and cards before going near the magnet.", "People with pacemakers must stay outside the 5-gauss line.",
              "Set the tube depth with the gauge.", "Never use chipped or scratched NMR tubes."]),
    "mass": dict(
        aim="To find the mass (m/z) and identity of {sample} with the {name}.",
        need=["{name}", "Sample vial", "LC-MS grade solvent", "Calibration (tuning) solution", "Syringe or autosampler"],
        prec=["Calibrate before running.", "Use only MS-grade solvents and filtered samples.", "Never use non-volatile buffers like phosphate.", "Keep the source clean."]),
    "cd": dict(
        aim="To record the circular dichroism spectrum of {sample} and estimate its secondary structure (helix, sheet, coil).",
        need=["{name}", "Quartz cuvette (0.1-1 mm)", "Protein sample in low-absorbing buffer", "Nitrogen gas supply", "Blank buffer"],
        prec=["Flush with nitrogen before switching on the lamp.", "Avoid chloride and other buffers that absorb below 200 nm.", "Subtract the buffer blank."]),
    "chrom": dict(
        aim="To separate the components of {sample} with the {name}, identify them by retention time and find their amount by peak area.",
        need=["{name}", "Column suited to the sample", "Mobile phase (HPLC grade, filtered and degassed) or carrier gas", "Standards", "Sample vials and syringe filters (0.22/0.45 µm)", "Micropipettes"],
        prec=["Filter and degas all solvents.", "Filter every sample; particles block the column.", "Watch the pressure; stop if it goes above the column limit.",
              "Equilibrate the column until the baseline is flat.", "Work with solvents in a ventilated place; many are toxic and flammable."]),
    "tlc": dict(
        aim="To separate {sample} by {method} and identify the components by their Rf values.",
        need=["Developing tank with lid", "{plate}", "Solvent (mobile phase)", "Capillary tubes for spotting", "Pencil and ruler", "UV lamp or iodine/ninhydrin for visualising", "Forceps"],
        prec=["Mark the base line with pencil, never pen (ink also runs).", "Keep spots small and above the solvent level.", "Let the tank saturate with vapour before running.",
              "Mark the solvent front as soon as you take the plate out.", "Use the tank in a fume hood; solvents are volatile."]),
    "pcr": dict(
        aim="To amplify a target DNA region ({sample}) with the {name} and check the product on an agarose gel.",
        need=["{name}", "PCR tubes or plate", "Template DNA", "Forward and reverse primers", "PCR master mix (Taq polymerase, dNTPs, MgCl2, buffer)", "Nuclease-free water",
              "Micropipettes and filter tips", "Ice box", "Mini centrifuge", "Agarose gel set-up for checking"],
        prec=["Set up reactions on ice and add the enzyme last.", "Use filter tips and a separate area for setting up, to prevent contamination.",
              "Always include a negative control (no template).", "Close tube caps firmly; the lid heater prevents evaporation.", "Do not touch the hot block."]),
    "qpcr": dict(
        aim="To measure the amount of target ({sample}) in real time with the {name} using Ct values.",
        need=["{name}", "Optical plate and optical seal", "SYBR Green or probe master mix", "Primers", "Template (cDNA/DNA) and standards", "Micropipettes and filter tips", "Plate centrifuge"],
        prec=["Include no-template controls and a standard curve.", "Do not write on the optical seal or touch it with bare fingers.", "Spin the plate to remove bubbles.",
              "Run replicates (at least triplicates)."]),
    "dpcr": dict(
        aim="To count target DNA copies in {sample} exactly with the {name} by splitting the reaction into thousands of partitions.",
        need=["{name}", "Partition plate / droplet cartridge", "dPCR master mix", "Primers and probe", "Template", "Micropipettes"],
        prec=["Avoid bubbles when loading.", "Dilute the sample so that not all partitions are positive.", "Include negative controls."]),
    "gel": dict(
        aim="To separate {sample} by size with the {name} and estimate sizes from a ladder.",
        need=["{name} with power supply", "Agarose (or acrylamide for protein)", "Running buffer (TAE/TBE or Tris-glycine-SDS)", "Gel casting tray and comb", "DNA/protein ladder",
              "Loading dye", "Stain (EtBr, SYBR Safe, or Coomassie)", "Micropipette and tips", "Gel documentation system / UV transilluminator"],
        prec=["DNA runs to the red (positive) electrode: 'run to red'.", "Check that the buffer covers the gel by 3-5 mm.", "Switch off power before opening the lid.",
              "Ethidium bromide is a mutagen; wear nitrile gloves and use the marked area.", "Wear a UV face shield when looking at gels on a UV box."]),
    "blot": dict(
        aim="To detect a specific molecule in {sample} by {blot} blotting: separate, transfer to a membrane and probe it.",
        need=["Gel electrophoresis set-up", "Transfer apparatus", "Membrane (nitrocellulose / PVDF / nylon)", "Filter papers and sponges", "Transfer buffer", "Blocking solution",
              "Probe or primary and secondary antibodies", "Wash buffer (TBST)", "Detection reagent (ECL) and imager"],
        prec=["Remove all air bubbles between gel and membrane.", "Never let the membrane dry.", "Wet PVDF in methanol first.",
              "Make the sandwich in the right order: membrane on the positive side of the gel.", "Handle the membrane only with forceps."]),
    "seq": dict(
        aim="To read the DNA sequence of {sample} with the {name} and check its quality score.",
        need=["{name}", "Purified DNA template", "Sequencing primer / library kit", "Sequencing reagents and cartridges", "Micropipettes", "Analysis software"],
        prec=["Check DNA quantity and purity before loading.", "Avoid contaminating the template with other DNA.", "Load reagents in the correct positions."]),
    "extract": dict(
        aim="To extract {mol} from {sample} with the {name} and check yield and purity.",
        need=["{name}", "Extraction kit (lysis, wash and elution buffers)", "Spin columns or magnetic beads", "Sample", "Micropipettes and filter tips", "Microcentrifuge tubes", "Ice"],
        prec=["Work on ice for RNA; use RNase-free tubes and tips.", "Follow the kit order exactly.", "Wear gloves; buffers contain chaotropic salts.", "Do not let beads dry too long."]),
    "electroporate": dict(
        aim="To put DNA into {sample} cells with an electric pulse in the {name} and get transformed cells.",
        need=["{name}", "Electrocompetent cells (kept on ice)", "Plasmid DNA (salt-free)", "Electroporation cuvettes (chilled)", "Recovery medium (SOC)", "Selective agar plates"],
        prec=["Use salt-free DNA; salt causes arcing.", "Keep cells and cuvettes ice-cold.", "Dry the outside of the cuvette before inserting.", "Never touch the cuvette chamber during the pulse."]),
    "imaging": dict(
        aim="To capture and analyse an image of {sample} with the {name}.",
        need=["{name}", "Stained gel / blot / plate", "Gloves", "Analysis software"],
        prec=["Close the door before turning on UV.", "Avoid saturated (over-exposed) pixels; they cannot be measured.", "Wipe the surface after use."]),
    "reader": dict(
        aim="To measure {sample} in a 96-well plate with the {name} and work out results from standards.",
        need=["{name}", "96-well plate (clear for absorbance, black for fluorescence)", "Standards and blanks", "Samples and reagents", "Multichannel pipette", "Plate sealer"],
        prec=["Remove bubbles before reading.", "Use the right plate type for the detection mode.", "Run samples in duplicate or triplicate.", "Read within the time given in the assay protocol."]),
    "washer": dict(
        aim="To wash a 96-well ELISA plate with the {name} evenly without drying the wells.",
        need=["{name}", "Wash buffer (PBS-Tween)", "Waste bottle", "Coated ELISA plate"],
        prec=["Prime the washer before use.", "Do not let wells dry between steps.", "Empty the waste bottle before it is full; it contains biohazard."]),
    "colony": dict(
        aim="To count the colonies of {sample} with the {name} and find the number of bacteria per mL (CFU/mL).",
        need=["{name}", "Incubated agar plates from serial dilutions", "Marker pen", "Calculator"],
        prec=["Count only plates with 30-300 colonies.", "Keep plates closed while counting.", "Autoclave plates after counting."]),
    "cellcount": dict(
        aim="To count cells in {sample} and find their concentration and viability with the {name}.",
        need=["{name}", "Haemocytometer or counting slide", "Trypan blue stain", "Micropipette and tips", "Cell suspension"],
        prec=["Mix the suspension well before sampling.", "Count dead (blue) and live cells separately.", "Disinfect slides after use."]),
    "airsample": dict(
        aim="To check how many microbes are in the air of {sample} with the {name}.",
        need=["{name}", "Agar plates or strips", "Incubator", "70% ethanol"],
        prec=["Disinfect the sampler head before and after use.", "Note the location and air volume.", "Incubate the plates upside down."]),
    "streak": dict(
        aim="To get isolated single colonies of {sample} by streaking with the {name}.",
        need=["{name}", "Sterile agar plates", "Culture", "Inoculating loop", "Bunsen burner"],
        prec=["Flame the loop until red hot and let it cool before touching the culture.", "Open the plate lid only a little.", "Label the base of the plate, not the lid."]),
    "microid": dict(
        aim="To identify {sample} and test its antibiotic sensitivity with the {name}.",
        need=["{name}", "Pure culture", "Identification cards / panels", "Saline and densitometer (McFarland 0.5)", "Sterile swabs"],
        prec=["Use a pure, fresh (18-24 h) culture.", "Adjust turbidity exactly to McFarland 0.5.", "Handle cultures inside a biosafety cabinet."]),
    "growth": dict(
        aim="To follow the growth curve of {sample} with the {name} and find the doubling time.",
        need=["{name}", "Culture", "Broth medium", "Microplate or cuvettes", "Pipettes"],
        prec=["Start all wells with the same inoculum.", "Include medium-only blanks.", "Keep the lid on to avoid evaporation."]),
    "filter": dict(
        aim="To separate or concentrate {sample} with the {name} and check the recovery.",
        need=["{name}", "Membrane / cartridge of the correct pore size", "Pump or vacuum source", "Collection vessels", "Buffer", "Pressure gauge"],
        prec=["Choose the pore size by the size of what you want to keep.", "Wet and flush the membrane before use.", "Do not exceed the pressure limit.", "Keep the system closed for sterile work."]),
    "filter:dialysis": dict(
        aim="To remove salt or small molecules from {sample} by dialysis and follow how fast they leave.",
        need=["Dialysis tubing or cassette (correct MWCO)", "Clips", "Large beaker of buffer (100× sample volume)", "Magnetic stirrer", "Conductivity meter"],
        prec=["Soak and rinse the tubing before use.", "Leave space in the bag; water moves in.", "Change the buffer 2-3 times.", "Work at 4 °C for proteins."]),
    "clinical": dict(
        aim="To run the {panel} test on {sample} with the {name}, compare values with reference ranges and interpret them.",
        need=["{name}", "Patient sample in the correct tube ({tube})", "Calibrators and quality control (QC) material", "Reagent packs", "Sample cups", "Biohazard waste bin"],
        prec=["Treat every sample as infectious (universal precautions).", "Check the patient name and ID on the tube matches the request.", "Run QC before patient samples; do not report if QC fails.",
              "Use the correct tube: wrong anticoagulant gives wrong results.", "Never report a critical value without telling the doctor at once."]),
    "food": dict(
        aim="To find the {test} content of {sample} with the {name}.",
        need=["{name}", "Food sample (ground and mixed)", "Analytical balance", "{extra}", "Desiccator", "Tongs and heat gloves"],
        prec=["Take a well-mixed, representative sample.", "Weigh accurately and record the empty container weight.", "Cool hot crucibles in a desiccator before weighing.",
              "Work in a fume hood for acids and solvents.", "Run each sample in duplicate."]),
    "texture": dict(
        aim="To measure the firmness and texture of {sample} with the {name}.",
        need=["{name}", "Correct probe", "Samples cut to the same size", "Ruler"],
        prec=["Calibrate force and height before testing.", "Test samples at the same temperature.", "Keep hands away from the moving probe."]),
    "rheo": dict(
        aim="To measure the viscosity of {sample} with the {name} at a set speed and temperature.",
        need=["{name}", "Spindle / geometry", "Sample container", "Water bath", "Thermometer"],
        prec=["Choose the spindle so torque is between 10% and 90%.", "Keep the temperature constant.", "Remove air bubbles.", "Clean the spindle after each sample."]),
    "bioreactor": dict(
        aim="To grow {sample} in the {name} under controlled temperature, pH, oxygen and stirring, and follow growth and product formation.",
        need=["{name}", "Sterile medium", "Inoculum (starter culture)", "pH and DO probes (calibrated)", "Acid, base and antifoam bottles", "Air supply with sterile filter", "Sampling syringe"],
        prec=["Calibrate pH and DO probes before sterilisation.", "Sterilise the vessel and check all ports are closed.", "Take samples aseptically.",
              "Watch foam; add antifoam before it reaches the filter.", "Check pressure relief and never block the exhaust filter."]),
    "dryer": dict(
        aim="To dry {sample} with the {name} without damaging it and check the final moisture.",
        need=["{name}", "Sample (frozen for freeze drying / liquid feed for spray drying)", "Trays or flasks", "Balance", "Moisture analyser"],
        prec=["Freeze samples fully before starting a freeze dryer.", "Check the condenser is cold and the vacuum holds.", "Release vacuum slowly.", "Spray dryer: watch outlet temperature to avoid burning the product."]),
    "lyse": dict(
        aim="To break open the cells of {sample} with the {name} and release their contents.",
        need=["{name}", "Cell suspension on ice", "Lysis buffer with protease inhibitors", "Ice bath", "Centrifuge to clear the lysate", "Ear protection (sonicator)"],
        prec=["Keep the sample on ice; heat destroys proteins.", "Use short pulses with rests.", "Wear ear protection near a sonicator.", "Never run a sonicator probe in air."]),
    "glass": dict(
        aim="To use the {name} correctly for {sample}.",
        need=["{name}", "Distilled water wash bottle", "Sample / solution", "Labels"],
        prec=["Check for cracks and chips before use; never use broken glassware.", "Read volumes at eye level at the bottom of the meniscus.",
              "Use a pipette filler, never your mouth.", "Put broken glass only in the broken glass box.", "Heat only borosilicate glass, and never heat volumetric glassware."]),
    "ecg": dict(
        aim="To record a 12-lead ECG of {sample} with the {name} and read the heart rate and rhythm.",
        need=["{name}", "10 electrodes and leads", "Electrode gel or pre-gelled pads", "Alcohol swabs and razor", "Couch", "ECG paper"],
        prec=["Explain the test and get consent; keep privacy.", "Clean skin and place electrodes exactly (V1-V6 positions).", "Ask the patient to lie still and relaxed; movement causes artefacts.",
              "Check paper speed 25 mm/s and gain 10 mm/mV."]),
    "xray": dict(
        aim="To take an X-ray image of {sample} with the {name} using the correct exposure (kV, mAs).",
        need=["{name}", "Detector / cassette", "Lead aprons and thyroid shields", "Positioning aids", "Patient ID details"],
        prec=["Check pregnancy status of female patients before exposure.", "Keep everyone not needed out of the room; operator stays behind the lead screen.",
              "Use the lowest dose that gives a good image (ALARA).", "Collimate to the area of interest only.", "Give the patient a lead shield where possible."]),
}

FOOD_EXTRA = {"moisture": "Moisture dishes", "fat": "Extraction thimbles and petroleum ether / hexane", "protein": "Digestion tubes, H2SO4, catalyst tablets, boric acid, 0.1 N HCl for titration",
              "ash": "Silica / porcelain crucibles", "energy": "Bomb, oxygen cylinder, benzoic acid standard, cotton fuse", "fiber": "Crucibles, H2SO4 and NaOH solutions, filter"}
TUBES = {"biochem": "plain/gel serum tube (red or yellow cap)", "cbc": "EDTA tube (purple cap)", "lyte": "lithium heparin tube (green cap)", "abg": "heparinised syringe, no air bubbles",
         "coag": "sodium citrate tube (blue cap), filled to the line", "hba1c": "EDTA tube (purple cap)", "urine": "sterile urine container (midstream sample)", "esr": "citrate / EDTA tube",
         "thyroid": "serum tube", "clia": "serum tube", "bili": "serum tube protected from light", "glucose": "fluoride tube (grey cap) or capillary blood", "osmo": "serum tube or urine container"}
PANEL_NAME = {"biochem": "clinical chemistry (glucose, urea, creatinine, liver enzymes)", "cbc": "complete blood count", "lyte": "electrolyte (Na, K, Cl)", "abg": "blood gas (pH, pO2, pCO2)",
              "coag": "coagulation (PT/INR, aPTT)", "hba1c": "HbA1c", "urine": "urine", "esr": "ESR", "thyroid": "thyroid (TSH, T3, T4)", "clia": "immunoassay (hormones, markers)",
              "bili": "bilirubin", "glucose": "blood glucose", "osmo": "osmolality"}


def _tmpl(m):
    for key in (f"{m['kind']}:{m.get('mode') or m.get('task') or ''}", m["kind"]):
        if key in T:
            return T[key]
    return T["glass"]


def _fill(text, m, sample):
    mode = m.get("mode") or ""
    words = dict(
        name=m["name"], sample=sample or "the sample", q=(m.get("q") or ("value",))[0], element=m.get("element", "the element"),
        method="paper chromatography" if mode == "paper" else "thin layer chromatography (TLC)",
        plate="Whatman No. 1 chromatography paper" if mode == "paper" else "TLC plate (silica gel on aluminium/glass)",
        blot={"western": "Western (protein)", "southern": "Southern (DNA)", "northern": "Northern (RNA)"}.get(mode, ""),
        mol="RNA" if mode == "rna" else "DNA", panel=PANEL_NAME.get(m.get("panel", ""), "laboratory"), tube=TUBES.get(m.get("panel", ""), "correct sample tube"),
        test=m.get("test", "nutrient"), extra=FOOD_EXTRA.get(m.get("test", ""), "Sample containers"),
    )
    try:
        return text.format(**words)
    except (KeyError, IndexError):
        return text


def _glass_use(m):
    task = m.get("task")
    return {"measure": "measuring liquid volumes", "heat": "heating liquids", "organise": "holding test tubes", "pour": "pouring and transferring liquids",
            "filter": "filtering a mixture", "extract": "separating two liquids that do not mix", "store": "storing solutions", "evaporate": "evaporating a small volume",
            "stir": "stirring solutions", "read": "holding a sample for the spectrophotometer", "spin": "holding samples for centrifugation", "freeze": "freezing samples for storage",
            "smear": "making a smear or mount", "mount": "covering a mounted specimen", "transfer": "transferring small amounts of solid", "stab": "making a stab culture"}.get(task, "the experiment")


def practical(m, setup, sample=None):
    t = _tmpl(m)
    sample_txt = sample if sample else (setup["samples"][0] if setup["samples"] else "")
    if m["kind"] == "glass":
        sample_txt = sample_txt or _glass_use(m)
    steps = setup["steps"]
    machine_steps = [s for s in steps if s["act"] not in ("ppe", "clean")]
    before = [
        "Read the aim, requirements and precautions; write the aim, date and sample name in your practical notebook.",
        "Wear your PPE: " + ", ".join(PPE).lower() + ".",
        "Collect every item on the requirements list and check each one off.",
        f"Inspect the {m['name']}: clean, undamaged, cables and tubing in good condition, and the last user's log is filled in.",
        "Label your samples clearly (name, date, sample ID).",
    ]
    after = [
        "Record the readings in your observation table, then write the result and conclusion.",
        f"Clean the {m['name']} and the bench, switch it off at the mains if required, and fill in the instrument log book.",
        "Throw waste in the correct bin: biohazard bag (autoclave first), sharps box, broken glass box or chemical waste.",
        "Remove gloves, wash your hands with soap, and put everything back in its place.",
    ]
    return dict(
        aim=_fill(t["aim"], m, sample_txt),
        principle=m["principle"],
        need=[_fill(x, m, sample_txt) for x in t["need"]],
        ppe=PPE + (["Heat-resistant gloves"] if m["kind"] in ("sterilize", "heat", "dryer") else [])
            + (["Cryo gloves and face shield"] if m["kind"] == "cold" else []) + (["UV face shield"] if m["kind"] in ("gel", "imaging") else [])
            + (["Lead apron"] if m["kind"] == "xray" else []),
        precautions=[_fill(x, m, sample_txt) for x in t["prec"]],
        before=before,
        during=[{"text": s["text"], "why": s.get("why", "")} for s in machine_steps],
        after=after,
    )


def conclusion(m, sample, res):
    lvl, text = res["verdict"]
    if lvl == "good":
        return f"The experiment was done correctly. {res['headline']}. {text}"
    if lvl == "warn":
        return f"The result is usable but not ideal: {res['headline']}. {text} Repeat with the correct settings for a reliable result."
    return f"The test did not work correctly: {res['headline']}. {text} Find the mistake in the notes, correct the settings and repeat."


def record_text(m, pr, sample, res=None):
    """Plain-text practical record, used in the report download."""
    L = [f"Experiment: {m['name']}", "", "AIM", f"  {pr['aim']}", "", "PRINCIPLE", f"  {pr['principle']}", "", "REQUIREMENTS"]
    L += [f"  - {x}" for x in pr["need"]] + ["", "SAFETY GEAR"] + [f"  - {x}" for x in pr["ppe"]] + ["", "PRECAUTIONS"]
    L += [f"  {i}. {x}" for i, x in enumerate(pr["precautions"], 1)] + ["", "PROCEDURE"]
    n = 0
    for part, items in (("Before", pr["before"]), ("Operating the machine", [d["text"] for d in pr["during"]]), ("After", pr["after"])):
        L.append(f"  {part}:")
        for x in items:
            n += 1
            L.append(f"   {n}. {x}")
    if res is not None:
        L += ["", "CONCLUSION", f"  {conclusion(m, sample, res)}"]
    return "\n".join(L)
