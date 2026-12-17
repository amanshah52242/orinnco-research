
import requests
import time
import re
import xml.etree.ElementTree as ET

BLAST_URL = "https://blast.ncbi.nlm.nih.gov/Blast.cgi"
TIMEOUT = 60


def clean_sequence(sequence):
    lines = []

    for line in sequence.splitlines():
        line = line.strip()

        if line and not line.startswith(">"):
            lines.append(line)

    return "".join(lines).replace(" ", "").upper()


def validate_sequence(sequence, program):
    sequence = clean_sequence(sequence)

    if not sequence:
        raise ValueError("Please enter a sequence.")

    if program == "blastn":
        allowed = set("ACGTUNRYKMSWBDHV")
        invalid = set(sequence) - allowed

        if invalid:
            raise ValueError(
                "Invalid nucleotide symbols: " + ", ".join(sorted(invalid))
            )

        sequence = sequence.replace("U", "T")

    elif program == "blastp":
        allowed = set("ABCDEFGHIKLMNPQRSTVWXYZUO*")
        invalid = set(sequence) - allowed

        if invalid:
            raise ValueError(
                "Invalid amino acid symbols: " + ", ".join(sorted(invalid))
            )

    else:
        raise ValueError("Unsupported BLAST program.")

    if len(sequence) < 10:
        raise ValueError("Sequence must contain at least 10 characters.")

    # BLAST_MAX_LENGTH: keeps searches fast and fair for NCBI's free service
    max_length = 20000 if program == "blastn" else 5000
    if len(sequence) > max_length:
        raise ValueError(
            f"Sequence is too long ({len(sequence):,} characters). "
            f"The limit is {max_length:,} for this search."
        )

    return sequence


def submit_blast(sequence, program="blastn", database=None):
    sequence = validate_sequence(sequence, program)

    if database is None:
        database = "nt" if program == "blastn" else "nr"

    response = requests.post(
        BLAST_URL,
        data={
            "CMD": "Put",
            "PROGRAM": program,
            "DATABASE": database,
            "QUERY": sequence,
            "HITLIST_SIZE": 20,
            "FORMAT_TYPE": "XML"
        },
        timeout=TIMEOUT
    )

    response.raise_for_status()

    match = re.search(r"RID\s*=\s*([A-Z0-9-]+)", response.text)

    if not match:
        raise RuntimeError(
            "NCBI did not return a Request ID. Please try again later."
        )

    rid = match.group(1)

    rtoe_match = re.search(r"RTOE\s*=\s*(\d+)", response.text)
    estimated_seconds = int(rtoe_match.group(1)) if rtoe_match else 20

    return {
        "rid": rid,
        "estimated_seconds": estimated_seconds,
        "program": program,
        "database": database,
        "sequence_length": len(sequence)
    }


def fetch_blast_results(rid, max_wait=600):
    start_time = time.time()

    while time.time() - start_time < max_wait:

        response = requests.get(
            BLAST_URL,
            params={
                "CMD": "Get",
                "RID": rid,
                "FORMAT_OBJECT": "SearchInfo"
            },
            timeout=TIMEOUT
        )

        response.raise_for_status()
        status_text = response.text

        if "Status=FAILED" in status_text:
            raise RuntimeError("NCBI BLAST search failed.")

        if "Status=UNKNOWN" in status_text:
            raise RuntimeError("BLAST Request ID is unknown or expired.")

        if "Status=READY" in status_text:
            if "ThereAreHits=yes" in status_text:
                break

            if "ThereAreHits=no" in status_text:
                return []

        time.sleep(10)

    else:
        raise TimeoutError(
            "BLAST search is taking too long. Please try again later."
        )

    result_response = requests.get(
        BLAST_URL,
        params={
            "CMD": "Get",
            "RID": rid,
            "FORMAT_TYPE": "XML"
        },
        timeout=TIMEOUT
    )

    result_response.raise_for_status()

    return parse_blast_xml(result_response.text)


def parse_blast_xml(xml_text):
    root = ET.fromstring(xml_text)

    results = []

    for iteration in root.findall(".//Iteration"):

        query_length = int(
            iteration.findtext("Iteration_query-len", "0")
        )

        for hit in iteration.findall(".//Hit"):

            hit_id = hit.findtext("Hit_id", "")
            title = hit.findtext("Hit_def", "Unknown")
            accession = hit.findtext("Hit_accession", "")

            hsps = hit.findall(".//Hsp")

            if not hsps:
                continue

            best_hsp = max(
                hsps,
                key=lambda h: float(
                    h.findtext("Hsp_bit-score", "0")
                )
            )

            identity = int(
                best_hsp.findtext("Hsp_identity", "0")
            )

            alignment_length = int(
                best_hsp.findtext("Hsp_align-len", "1")
            )

            percentage_identity = round(
                identity / alignment_length * 100, 2
            )

            query_from = int(
                best_hsp.findtext("Hsp_query-from", "0")
            )

            query_to = int(
                best_hsp.findtext("Hsp_query-to", "0")
            )

            query_coverage = (
                round(
                    (query_to - query_from + 1)
                    / query_length * 100, 2
                )
                if query_length else 0
            )

            results.append({
                "title": title,
                "accession": accession,
                "hit_id": hit_id,
                "identity": percentage_identity,
                "query_coverage": query_coverage,
                "evalue": best_hsp.findtext(
                    "Hsp_evalue", "N/A"
                ),
                "bit_score": best_hsp.findtext(
                    "Hsp_bit-score", "N/A"
                ),
                "alignment_length": alignment_length,
                "source": "NCBI BLAST"
            })

    results.sort(
        key=lambda item: float(item["bit_score"]),
        reverse=True
    )

    return results
