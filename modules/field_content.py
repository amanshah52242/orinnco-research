
FIELD_CONTENT = {
    "Biochemistry": {
        "Enzymes": {
            "description": "Enzymes are biological catalysts that accelerate biochemical reactions without being consumed.",
            "mechanism": [
                "Substrate binds to the enzyme's active site.",
                "An enzyme-substrate complex is formed.",
                "The enzyme lowers the activation energy.",
                "Products are released and the enzyme becomes available again."
            ],
            "examples": ["Amylase", "Lipase", "Protease", "Cellulase"],
            "applications": [
                "Clinical diagnosis",
                "Food processing",
                "Industrial biotechnology",
                "Pharmaceutical production"
            ],
            "keywords": ["Active site", "Substrate", "Activation energy", "Enzyme kinetics"]
        },
        "Proteins": {
            "description": "Proteins are biological macromolecules made of amino acids linked by peptide bonds.",
            "mechanism": [
                "Amino acids are joined through peptide bonds.",
                "The polypeptide chain folds into a specific structure.",
                "Interactions between amino acid residues stabilise the structure.",
                "The final structure determines protein function."
            ],
            "examples": ["Hemoglobin", "Insulin", "Albumin", "Collagen"],
            "applications": ["Diagnostics", "Drug development", "Enzyme technology"],
            "keywords": ["Amino acids", "Peptide bond", "Protein folding", "Denaturation"]
        },
        "Metabolism": {
            "description": "Metabolism includes all chemical reactions that maintain life, including catabolism and anabolism.",
            "mechanism": [
                "Nutrients enter metabolic pathways.",
                "Catabolic reactions break molecules down and release energy.",
                "ATP and metabolic intermediates are generated.",
                "Anabolic reactions use energy to build cellular components."
            ],
            "examples": ["Glycolysis", "TCA cycle", "Gluconeogenesis", "Beta oxidation"],
            "applications": ["Clinical biochemistry", "Nutrition", "Metabolic disease research"],
            "keywords": ["ATP", "Glycolysis", "Catabolism", "Anabolism"]
        }
    },

    "Microbiology": {
        "Bacteriology": {
            "description": "Bacteriology is the study of bacteria, including their structure, growth, physiology and identification.",
            "mechanism": [
                "Bacteria obtain nutrients from their environment.",
                "Cellular metabolism provides energy for growth.",
                "DNA replication prepares the cell for division.",
                "Binary fission produces two daughter cells."
            ],
            "examples": ["Escherichia coli", "Bacillus subtilis", "Staphylococcus aureus"],
            "applications": ["Medical diagnosis", "Food microbiology", "Industrial fermentation"],
            "keywords": ["Bacterial cell wall", "Gram staining", "Binary fission", "Culture"]
        },
        "Virology": {
            "description": "Virology studies viruses, their structures, replication and interactions with host cells.",
            "mechanism": [
                "A virus attaches to a susceptible host cell.",
                "Viral genetic material enters the host cell.",
                "Host machinery helps produce viral components.",
                "New viral particles assemble and may be released."
            ],
            "examples": ["Influenza virus", "HIV", "Hepatitis B virus"],
            "applications": ["Vaccine development", "Diagnostics", "Antiviral research"],
            "keywords": ["Capsid", "Viral genome", "Host cell", "Replication"]
        },
        "Mycology": {
            "description": "Mycology is the scientific study of fungi, including yeasts, moulds and mushrooms.",
            "mechanism": [
                "Fungal spores germinate under suitable conditions.",
                "Hyphae grow and form a mycelium in filamentous fungi.",
                "Fungi absorb nutrients from their surroundings.",
                "Many fungi reproduce through spores or budding."
            ],
            "examples": ["Aspergillus niger", "Saccharomyces cerevisiae", "Penicillium"],
            "applications": ["Antibiotic production", "Food production", "Industrial enzyme production"],
            "keywords": ["Hyphae", "Mycelium", "Spores", "Yeast"]
        }
    },

    "Biotechnology": {
        "Genetic Engineering": {
            "description": "Genetic engineering involves the deliberate modification of genetic material using molecular techniques.",
            "mechanism": [
                "A target gene is identified.",
                "The DNA sequence is isolated or amplified.",
                "The gene is inserted into a suitable vector or modified directly.",
                "Modified cells are selected and analysed."
            ],
            "examples": ["Recombinant insulin", "CRISPR-Cas systems", "GM crops"],
            "applications": ["Medicine", "Agriculture", "Research", "Industrial biotechnology"],
            "keywords": ["Recombinant DNA", "Plasmid", "Restriction enzyme", "CRISPR"]
        },
        "Fermentation": {
            "description": "Fermentation is a microbial or cellular process used to convert substrates into useful products.",
            "mechanism": [
                "A suitable production microorganism is selected.",
                "A nutrient-rich medium is prepared.",
                "Microorganisms grow under controlled conditions.",
                "The target product is recovered and purified."
            ],
            "examples": ["Ethanol", "Lactic acid", "Antibiotics", "Industrial enzymes"],
            "applications": ["Food industry", "Pharmaceuticals", "Biofuels", "Enzyme production"],
            "keywords": ["Inoculum", "Substrate", "Bioreactor", "Downstream processing"]
        },
        "Bioprocess Engineering": {
            "description": "Bioprocess engineering applies engineering principles to biological production systems.",
            "mechanism": [
                "A biological production system is selected.",
                "Process parameters are optimised.",
                "Biological conversion takes place in a controlled system.",
                "Products are recovered, purified and quality-tested."
            ],
            "examples": ["Enzyme production", "Bioreactor operation", "Waste valorisation"],
            "applications": ["Industrial biotechnology", "Pharmaceutical production", "Environmental biotechnology"],
            "keywords": ["Bioreactor", "Scale-up", "Mass transfer", "Process optimisation"]
        }
    },

    "Molecular Biology": {
        "DNA": {
            "description": "DNA stores hereditary information in the form of a sequence of nucleotides.",
            "mechanism": [
                "DNA consists of two antiparallel polynucleotide strands.",
                "Complementary bases pair through hydrogen bonds.",
                "DNA helicase helps separate strands during replication.",
                "DNA polymerase synthesises new complementary strands."
            ],
            "examples": ["Chromosomal DNA", "Plasmid DNA", "Mitochondrial DNA"],
            "applications": ["Genetic testing", "Forensic science", "Molecular diagnostics"],
            "keywords": ["Nucleotide", "Double helix", "Replication", "Base pairing"]
        },
        "PCR": {
            "description": "Polymerase Chain Reaction amplifies a selected DNA region in vitro.",
            "mechanism": [
                "Denaturation separates the DNA strands.",
                "Annealing allows primers to bind target sequences.",
                "Extension allows DNA polymerase to synthesise new DNA.",
                "Repeated cycles increase the amount of target DNA."
            ],
            "examples": ["Conventional PCR", "RT-PCR", "qPCR"],
            "applications": ["Pathogen detection", "Genetic analysis", "Research"],
            "keywords": ["Primer", "Taq polymerase", "Denaturation", "Amplification"]
        }
    },

    "Bioinformatics": {
        "Genomics": {
            "description": "Genomics studies the complete DNA content of an organism, including genes and their organisation.",
            "mechanism": [
                "Biological samples provide DNA.",
                "DNA sequencing generates sequence reads.",
                "Computational tools assemble and analyse sequences.",
                "Genomic variations and biological patterns are interpreted."
            ],
            "examples": ["Whole genome sequencing", "Comparative genomics", "Genome annotation"],
            "applications": ["Disease research", "Evolutionary biology", "Precision medicine"],
            "keywords": ["Genome", "Sequencing", "Annotation", "Variant"]
        },
        "Proteomics": {
            "description": "Proteomics is the large-scale study of proteins expressed by a biological system.",
            "mechanism": [
                "Proteins are extracted from biological samples.",
                "Proteins or peptides are separated.",
                "Mass spectrometry helps identify proteins.",
                "Protein abundance and modifications are analysed."
            ],
            "examples": ["LC-MS/MS", "Protein expression profiling", "Phosphoproteomics"],
            "applications": ["Biomarker discovery", "Drug research", "Disease studies"],
            "keywords": ["Mass spectrometry", "Peptide", "Protein identification"]
        }
    },

    "Cell Biology": {
        "Cell Structure": {
            "description": "Cell biology studies the structure and function of cells, the basic units of life.",
            "mechanism": [
                "The plasma membrane forms the cell boundary.",
                "Cytoplasm contains organelles and cellular components.",
                "Organelles perform specialised functions.",
                "Cellular activities are coordinated through signalling and regulation."
            ],
            "examples": ["Nucleus", "Mitochondria", "Ribosomes", "Endoplasmic reticulum"],
            "applications": ["Histology", "Cancer research", "Cell culture"],
            "keywords": ["Organelle", "Membrane", "Cytoplasm", "Nucleus"]
        },
        "Cell Signalling": {
            "description": "Cell signalling is the process through which cells receive and respond to information.",
            "mechanism": [
                "A signalling molecule binds to its receptor.",
                "The receptor activates intracellular signalling components.",
                "A signalling cascade transmits and amplifies the signal.",
                "The cell produces a specific response."
            ],
            "examples": ["Insulin signalling", "GPCR signalling", "MAPK pathway"],
            "applications": ["Cancer biology", "Drug discovery", "Cell physiology"],
            "keywords": ["Receptor", "Ligand", "Signal transduction", "Second messenger"]
        }
    },

    "Immunology": {
        "Antibodies": {
            "description": "Antibodies are immunoglobulin proteins produced by B-cell-derived plasma cells that recognise specific antigens.",
            "mechanism": [
                "An antigen is recognised by a B-cell receptor.",
                "Activated B cells may receive helper T-cell signals.",
                "B cells proliferate and differentiate into plasma cells.",
                "Plasma cells secrete antigen-specific antibodies."
            ],
            "examples": ["IgG", "IgM", "IgA", "IgE", "IgD"],
            "applications": ["Serological diagnosis", "Immunotherapy", "Research"],
            "keywords": ["Antigen", "Immunoglobulin", "B cells", "Plasma cells"]
        },
        "Vaccines": {
            "description": "Vaccines train the immune system to recognise specific pathogens or antigens and develop protective immune memory.",
            "mechanism": [
                "A vaccine presents an antigen or instructions for antigen production.",
                "The immune system recognises the antigen.",
                "Adaptive immune responses are activated.",
                "Memory B and T cells can support faster future responses."
            ],
            "examples": ["Live attenuated", "Inactivated", "Subunit", "mRNA vaccines"],
            "applications": ["Infectious disease prevention", "Public health"],
            "keywords": ["Antigen", "Immune memory", "Adjuvant", "Immunisation"]
        }
    },

    "Neuroscience": {
        "Neurobiology": {
            "description": "Neurobiology studies the structure, function and organisation of the nervous system.",
            "mechanism": [
                "Neurons receive information through dendrites and other inputs.",
                "Signals are integrated near the cell body and axon initial segment.",
                "Action potentials travel along the axon when threshold is reached.",
                "Synapses transmit signals to other neurons or target cells."
            ],
            "examples": ["Sensory neurons", "Motor neurons", "Interneurons"],
            "applications": ["Neurological research", "Brain disorders", "Neuropharmacology"],
            "keywords": ["Neuron", "Axon", "Dendrite", "Action potential"]
        },
        "Neurochemistry": {
            "description": "Neurochemistry studies chemical processes and signalling molecules in the nervous system.",
            "mechanism": [
                "Neurotransmitters are synthesised in neurons.",
                "They are released from presynaptic terminals.",
                "They bind to receptors on target cells.",
                "Their actions are terminated by reuptake, degradation or diffusion."
            ],
            "examples": ["Dopamine", "Serotonin", "GABA", "Glutamate"],
            "applications": ["Neuropharmacology", "Mental health research", "Neurological disease research"],
            "keywords": ["Neurotransmitter", "Synapse", "Receptor", "Reuptake"]
        }
    }
}
