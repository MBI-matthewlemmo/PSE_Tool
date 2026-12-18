"""Build a lossless, edition-specific reference dataset; never infer legacy aliases."""
from collections import Counter, defaultdict
import csv
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent.parent
SID = "408-2026-IE"
DIVISIONS = {100: "General Provisions", 200: "Earthwork", 300: "Base Courses", 400: "Flexible Pavements", 500: "Rigid Pavements", 600: "Incidental Construction", 700: "Material", 800: "Roadside Development", 900: "Traffic Accommodation and Control", 1000: "Structures", 1100: "Manufactured Material", 1200: "Intelligent Transportation System Devices"}
SOURCE_PDF = "PUB408-2026-IE"


def clean_space(text):
    return re.sub(r"\s+", " ", text).strip()


def excerpt(text, limit=650):
    text = clean_space(text)
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0] + " [...]"


def find_sections(pages):
    sections = []
    for page in pages:
        text = page.get("body", page["text"])
        lines = text.splitlines()
        for i, line in enumerate(lines):
            match = re.match(r"^\s*SECTION\s+(\d{3,4})\s*[-—–]\s*(.*)", line)
            if not match or int(match[1]) % 100 == 0:
                continue
            number, title = match.groups()
            extra = []
            for follow in lines[i + 1:]:
                if re.match(r"^\s*" + number + r"\.\d", follow):
                    break
                if follow.strip():
                    extra.append(follow.strip())
            sections.append({"section_id": f"{SID}:S{number}", "number": number, "title": clean_space(" ".join([title, *extra])), "pdf_start": page["pdf_page"]})
    return sections


def parse_toc(text):
    # Flatten only the TOC, so wrapped rows resolve to their own repeated page key.
    text = clean_space(text)
    pattern = re.compile(r"(?<!\d)(\d{3,4})\s+(.+?)\s+\1\s*[-–̶]\s*1\s+\1\s*[-–̶]\s*(\d+)(?!\d)")
    result = {}
    for match in pattern.finditer(text):
        number, title, end = match.groups()
        # An intervening division heading or previous footer can precede a row.
        if "Section From" in title or "SECTION " in title or int(number) % 100 == 0:
            continue
        result[number] = {"title": title, "printed_start": f"{number} - 1", "printed_end": f"{number} - {end}", "pages": int(end)}
    return result


def reference_tokens(text):
    refs = []
    full = r"\d{3,4}(?:\.\d{1,2})?(?:(?:\([a-z0-9]+\))+(?:\d+)?)?(?:\.[a-z0-9]+)*"
    token = re.compile(full + r"|\([a-z]\)(?:\d+)?(?:\.[a-z0-9]+)*", re.I)
    for m in re.finditer(r"\bSections?\s+", text):
        before = text[max(0, m.start()-45):m.start()]
        if re.search(r"(?:P\.\s*S\.|U\.\s*S\.\s*C\.|C\.?\s*F\.?\s*R\.?|Pa\.\s*C\.\s*S\.)\s*$", before, re.I):
            continue
        tail = text[m.end():]
        first = re.match(full, tail)
        if not first or re.match(r"\d", tail[first.end():]) or re.search(r"^\s*(?:of the|of)\s+.*(?:Code|Act|CFR|statute)", tail[first.end():first.end()+100], re.I):
            continue
        prev = first[0].rstrip(".")
        refs.append(prev)
        pos = first.end()
        while True:
            connector = re.match(r"\s*(?:,\s*(?:(?:and|or)\s+)?|(?:and|or)\s+)", tail[pos:])
            if not connector:
                break
            pos += connector.end()
            following = token.match(tail, pos)
            if not following:
                break
            value = following[0].rstrip(".")
            if value.startswith("("):
                value = prev.split("(", 1)[0] + value
            refs.append(value)
            prev = value
            pos = following.end()
    return sorted(set(refs))


def categories_for(heading, text, division):
    categories = []
    for name, pattern in [("description", r"DESCRIPTION"), ("materials", r"MATERIAL|AGGREGATE|CEMENT|ASPHALT"), ("construction", r"CONSTRUCTION"), ("measurement", r"MEASUREMENT|MEASURED"), ("payment", r"PAYMENT")]:
        if re.search(pattern, heading, re.I):
            categories.append(name)
    if division in [700, 1100] and "materials" not in categories:
        categories.append("materials")
    for name, pattern in [("incidental work", r"\bincidental\b"), ("testing", r"\btest(?:ing|s)?\b"), ("acceptance", r"\baccept(?:ance|ed|able)\b"), ("certification", r"\bcertif(?:y|ied|ication|ications)\b"), ("submittals", r"\bsubmit|shop drawings|QC Plan"), ("warranty", r"\bwarrant(?:y|ies)\b"), ("referenced standards", r"\b(?:AASHTO|ASTM|PTM|Bulletin|Publication|Standard Drawings|NEMA|NTCIP|ANSI|ACI|AWS|NFPA|NEC|UL)\b")]:
        if re.search(pattern, text, re.I):
            categories.append(name)
    return categories or ["general requirements"]


def parse_requirements(section, pages):
    number = section.get("number")
    division = (int(number) // 100) * 100 if number else None
    segments = []
    top_ref = number or section["section_id"].split(":")[-1]
    top_heading = section.get("title", "Supporting provisions")
    letter = ""
    subnumber = ""
    current = None
    top_segment_index = context_group = 0
    for page in pages:
        body = page.get("body", page.get("text", ""))
        for line in body.splitlines(keepends=True):
            stripped = line.strip()
            explicit = re.match(r"^" + re.escape(number or "NEVER") + r"\.(\d{1,2})\.?\s+(.+?)(?:[—–]|--|\.\s+|$)", stripped)
            if explicit and (not re.match(r"[A-Z]", explicit[2]) or re.match(r"Table\b", explicit[2])):
                explicit = None
            roman = re.match(r"^([IVXLCDM]+)\.\s+(.+?)(?:[—–]|--|$)", stripped) if not number else None
            letter_match = re.match(r"^\(([a-z])\)\s+(.*)", stripped)
            num_match = re.match(r"^(\d{1,2}(?:\.[a-z0-9]+)*)\.?(?:\s+)(.*)", stripped)
            boundary = False
            if explicit:
                top_ref = number + "." + explicit[1]
                top_heading = explicit[2].strip(" .-")
                letter = subnumber = ""
                ref = top_ref
                heading = top_heading
                boundary = True
            elif roman:
                top_ref = section.get("support_key", section["section_id"].split(":")[-1]) + "." + roman[1]
                top_heading = roman[2]
                letter = subnumber = ""
                ref, heading = top_ref, top_heading
                boundary = True
            elif letter_match:
                letter = letter_match[1]
                subnumber = ""
                ref = top_ref + "(" + letter + ")"
                heading = letter_match[2].split(". ", 1)[0].strip()
                boundary = True
            elif num_match and len(num_match[2]) and not re.match(r"[\d%≥≤<>]", num_match[2]) and re.match(r"[A-Z]", num_match[2]):
                subnumber = num_match[1]
                suffix = subnumber.rstrip(".")
                ref = top_ref + ("(" + letter + ")" if letter else "") + suffix
                heading = num_match[2].split(". ", 1)[0].strip()
                boundary = True
            if current is None or boundary:
                if explicit or roman or current is None:
                    top_segment_index = context_group = len(segments)
                elif letter_match:
                    context_group = len(segments)
                current = {"clause_ref": ref if boundary else top_ref, "heading": heading if boundary else top_heading, "top_heading": top_heading, "text": "", "pdf_pages": [], "printed_pages": [], "_top_index": top_segment_index, "_context_group": context_group, "_context_ref": top_ref + ("(" + letter + ")" if letter else "")}
                segments.append(current)
            current["text"] += line
            if page["pdf_page"] not in current["pdf_pages"]:
                current["pdf_pages"].append(page["pdf_page"])
                if page.get("printed_page"):
                    current["printed_pages"].append(page["printed_page"])
    rows = []
    locator_counts = Counter(seg["clause_ref"] for seg in segments)
    for ordinal, segment in enumerate(segments, 1):
        text = segment["text"].rstrip("\n")
        if not text.strip():
            continue
        base_id = f"{section['section_id']}:R{ordinal:05d}"
        cat = categories_for(segment["top_heading"], text, division)
        context_ref = segment["_context_ref"]
        context_segments = [seg for i, seg in enumerate(segments) if seg["_context_group"] == segment["_context_group"] or i == segment["_top_index"]]
        context_text = "\n".join(seg["text"].rstrip("\n") for seg in context_segments)
        context_pages = sorted({n for seg in context_segments for n in seg["pdf_pages"]})
        context_printed = list(dict.fromkeys(n for seg in context_segments for n in seg["printed_pages"]))
        # Splitting is exact; never use excerpts for the full requirement column.
        chunks = [text[i:i + 28000] for i in range(0, len(text), 28000)]
        for part, chunk in enumerate(chunks, 1):
            rows.append({"requirement_id": base_id + f":P{part:02d}", "clause_id": base_id, "section_id": section["section_id"], "section_number": number, "clause_ref": segment["clause_ref"], "heading": segment["heading"], "categories": cat, "summary": excerpt(text), "text": chunk, "part": part, "parts": len(chunks), "pdf_pages": segment["pdf_pages"], "printed_pages": segment["printed_pages"], "section_references": reference_tokens(text), "source_id": SOURCE_PDF, "locator_basis": "Explicit numbered headings and source nested labels; unnumbered continuation inherits preceding heading", "locator_warning": "Repeated printed locator, potentially a referenced modification block or table label; use unique requirement ID, source heading and PDF page" if locator_counts[segment["clause_ref"]] > 1 else None, "context_ref": context_ref, "context_pdf_pages": context_pages, "_context_printed": context_printed, "_context_text": context_text})
    return rows


def normalize_bids(rows):
    unique = {}
    for i, raw in enumerate(rows, 2):
        row = {"item_code": raw["Item Number"], "description": raw["Item Description"], "project": raw["Project"], "district": raw["District"], "letting_date": datetime.strptime(raw["Let"], "%m/%d/%Y").date().isoformat(), "quantity": float(raw["Quantity"]), "unit": raw["Unit of Measure"], "bid_rank": int(raw["Bid Rank"]), "unit_price": float(raw["Unit Price"]), "source_id": "BIDS-PD-DOWNLOAD", "source_row": i, "bidder_name": None}
        key = tuple(row[k] for k in ["item_code", "project", "district", "letting_date", "unit", "bid_rank"])
        row["bid_id"] = "BID:" + hashlib.sha256("|".join(map(str, key)).encode()).hexdigest()[:20]
        if key in unique and any(unique[key][k] != row[k] for k in ["quantity", "unit_price"]):
            raise ValueError("Conflicting bid values for exact identity")
        unique.setdefault(key, row)
    return sorted(unique.values(), key=lambda r: (r["item_code"], r["letting_date"], r["project"], r["bid_rank"]))


def map_items(catalog, sections, requirements, dates, bids):
    lookup = {s["number"]: s for s in sections if s.get("number")}
    payment = defaultdict(list)
    for r in requirements:
        if "payment" in r["categories"] and r["part"] == 1:
            payment[r["section_id"]].append(r)
    bid_counts = Counter(b["item_code"] for b in bids)
    results = []
    for item in catalog:
        number = str(int(item["prefix"]))
        section = lookup.get(number)
        verification = item.get("verification", {})
        matched = []
        # Small explicit matches are defensible from unit + named pay work.
        if section:
            candidates = payment[section["section_id"]]
            for r in candidates:
                ref, desc, unit = r["clause_ref"], item["description"], item["uom"]
                ok = (number == "201" and ref == "201.4" and desc == "CLEARING AND GRUBBING" and unit == "LS") or (number == "930" and ((ref == "930.4(a)" and desc == "POST MOUNTED SIGNS, TYPE A" and unit == "SF") or (ref == "930.4(b)" and desc == "STEEL S OR W BEAM POSTS" and unit == "LB") or (ref == "930.4(c)" and desc == "BREAKAWAY SYSTEM REPLACEMENT" and unit == "EA"))) or (number == "960" and ((ref == "960.4(a)" and unit == "LF" and "HOT THERMOPLASTIC PAVEMENT MARKINGS" in desc and "LEGEND" not in desc) or (ref == "960.4(b)" and unit == "EA" and "THERMOPLASTIC" in desc and "LEGEND" in desc)))
                if ok:
                    matched.append(r)
        use = dates.get(item["code"], {})
        results.append({"item_id": "ECMS:" + item["code"], "code": item["code"], "prefix": item["prefix"], "suffix": item["suffix"], "description": item["description"], "unit": item["uom"], "original_unit": verification.get("sourceUom"), "historical_status": item.get("status"), "current_ecms_verified": False, "discipline": item.get("discipline"), "prefix_description": item.get("prefixDescription"), "use_from": use.get("use_from"), "use_to": use.get("use_to"), "date_source_row": use.get("source_row"), "section_id": section["section_id"] if section else None, "section_number": number if section else None, "section_title": section["title"] if section else None, "section_pdf_start": section["pdf_start"] if section else None, "mapping_status": "Section-level link" if section else "No direct 2026 section", "mapping_note": "Prefix equals numbered section; individual payment applicability requires scope review" if section else "No exact numbered section; legacy aliases and similar descriptions are not mapped", "section_payment_refs": sorted(set(r["clause_ref"] for r in payment.get(section["section_id"], []))) if section else [], "matched_payment_refs": [r["clause_ref"] for r in matched], "matched_requirement_ids": [r["requirement_id"] for r in matched], "payment_match_basis": "Named pay work and exact unit" if matched else None, "bid_observation_count": bid_counts[item["code"]], "catalog_source_id": "ECMS-MASTER", "catalog_source_row": item.get("sourceRow"), "source_schema": verification.get("schema"), "review_flags": verification.get("reviewFlags", [])})
    return results


def extract_pages(pdf):
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(str(pdf))
    pages = []
    for i in range(len(doc)):
        page = doc[i]
        tp = page.get_textpage()
        raw_text = tp.get_text_range().replace("\r\r\n", "\n").replace("\r\n", "\n").replace("\r", "\n")
        text = raw_text.replace("\ufffe", "-")
        tp.close()
        images = sum(1 for obj in page.get_objects() if obj.type == 3)
        page.close()
        printed = next((line.strip().replace("–", "-") for line in text.splitlines()[:7] if re.fullmatch(r"(?:\d{3,4}|TOC|[A-E]\d*)\s*[-–]\s*\d+|i|\d+", line.strip())), None)
        body = text.split("Initial Edition\n", 1)[-1] if "Initial Edition\n" in text else text
        pages.append({"pdf_page": i + 1, "printed_page": printed, "text": text, "body": body, "raw_text": raw_text, "hyphen_normalizations": raw_text.count("\ufffe"), "unmapped_glyphs": raw_text.count("\ufffd"), "image_count": images, "source_id": SOURCE_PDF, "section_id": None})
    doc.close()
    return pages


def supporting_sections(pages, numbered):
    appendix_start = next(p["pdf_page"] for p in pages if p["pdf_page"] > 1400 and p["body"].startswith("APPENDIX A\nMETRIC"))
    result = []
    for page in pages[appendix_start - 1:]:
        body = page["body"]
        top = page["text"].splitlines()[0]
        match = re.match(r"APPENDIX\s+([A-C])\s*\n(.+)", body)
        if match and "DSP" not in top:
            key, title = "APP" + match[1], match[2]
        elif "Designated Special Provision " in top and (" - 1" in (page["printed_page"] or "")) and body.startswith("DSP"):
            dsp = re.match(r"DSP\s*(\d+)\s*[-—–.]?\s*(.*)", body)
            if not dsp:
                continue
            key, title = "DSP" + dsp[1], dsp[2]
            title = title or clean_space(body.splitlines()[1])
        elif page["pdf_page"] == 1520:
            key, title = "TRANSMITTAL", "Initial Edition Transmittal Letter"
        elif page["pdf_page"] == 1521:
            key, title = "CHANGES", "Index of Changes"
        else:
            continue
        result.append({"section_id": f"{SID}:{key}", "number": None, "support_key": key, "title": title, "pdf_start": page["pdf_page"]})
    # DSP cover wording varies; use source header + first printed page for all DSPs.
    existing = {s.get("support_key") for s in result}
    for page in pages[appendix_start - 1:1519]:
        m = re.search(r"Designated Special Provision (\d+) \(DSP", page["text"].splitlines()[0])
        if m and page.get("printed_page") == f"C{m[1]} - 1" and "DSP" + m[1] not in existing:
            lines = [line.strip() for line in page["body"].splitlines() if line.strip()]
            result.append({"section_id": f"{SID}:DSP{m[1]}", "number": None, "support_key": "DSP" + m[1], "title": clean_space(" ".join(lines[:2])), "pdf_start": page["pdf_page"]})
            existing.add("DSP" + m[1])
    return sorted(result, key=lambda s: s["pdf_start"])


def build_relationships(requirements, items):
    matched = defaultdict(list)
    for item in items:
        for rid in item["matched_requirement_ids"]:
            matched[rid].append(item["code"])
    rel = []
    patterns = [("Incidental work", r"\bincidental\b"), ("Included work", r"\b(?:includes?|included in|including payment|unit price includes)\b"), ("Separate payment", r"\b(?:paid for under|paid for separately|paid separately|pay separately|separate pay item|separate payment)\b"), ("No additional payment", r"\b(?:no additional cost|no additional payment|will not be paid|will not pay|no payment will be made|not make.*payment|no separate payment|not (?:be )?paid (?:for )?separately)\b")]
    grouped = defaultdict(list)
    for r in requirements:
        grouped[r["clause_id"]].append(r)
    for parts in grouped.values():
        r = dict(parts[0])
        r["text"] = "".join(p["text"] for p in sorted(parts, key=lambda p: p["part"]))
        refs = r["section_references"]
        for kind, pattern in patterns:
            match = re.search(pattern, r["text"], re.I)
            if not match:
                continue
            if kind == "Incidental work" and not re.search(r"\bincidental (?:to|work)\b", r["text"], re.I):
                continue
            if kind == "Included work" and not re.search(r"\b(?:unit price|price includes|cost includes|cost of .* includes|includes all|included in.*(?:price|cost|payment)|this work (?:is|includes)|work includes|include payment)\b", r["text"], re.I):
                continue
            # Preserve the complete source clause and conditions, with no inferred child code.
            sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z])", clean_space(r["text"]))
            relevant = [s for s in sentences if re.search(pattern, s, re.I)]
            if kind == "Separate payment":
                relevant = [s for s in relevant if not re.search(r"\b(?:no separate payment|not (?:be )?paid (?:for )?separately|no (?:additional )?payment)\b", s, re.I)]
                if not relevant:
                    continue
            context = r.get("_context_text", r["text"])
            target_text = r["text"] if kind == "Separate payment" and re.search(r"following.*(?:paid|payment)|(?:paid|payment).*following", r["text"], re.I | re.S) else " ".join(relevant)
            rel.append({"relationship_id": f"REL:{r['requirement_id']}:{kind.replace(' ', '-')}", "section_id": r["section_id"], "parent_work": r["heading"], "related_work": excerpt(r["text"], 1800) if kind == "Separate payment" else " ".join(relevant), "relationship_type": kind, "conditions_and_exceptions": context, "target_section_refs": reference_tokens(target_text), "applicable_item_codes": matched[r["requirement_id"]], "requirement_id": r["requirement_id"], "clause_ref": r["clause_ref"], "context_ref": r.get("context_ref"), "pdf_pages": r.get("context_pdf_pages", r["pdf_pages"]), "printed_pages": r.get("_context_printed", r["printed_pages"]), "source_id": SOURCE_PDF, "interpretation_status": "Source wording and enclosing clause retained; scope and exceptions require review"})
        if refs:
            rel.append({"relationship_id": f"REL:{r['requirement_id']}:Reference", "section_id": r["section_id"], "parent_work": r["heading"], "related_work": "Referenced sections " + ", ".join(refs), "relationship_type": "Referenced work", "conditions_and_exceptions": r["text"], "target_section_refs": refs, "applicable_item_codes": [], "requirement_id": r["requirement_id"], "clause_ref": r["clause_ref"], "context_ref": r.get("context_ref"), "pdf_pages": r["pdf_pages"], "printed_pages": r["printed_pages"], "source_id": SOURCE_PDF, "interpretation_status": "Reference does not establish separate payment or item applicability"})
    # Section 930 identifies distinct pay work and excludes post furnishing from sign price.
    # Retain both clauses as evidence instead of transferring the sign inclusion to posts.
    sign = next((r for r in requirements if r["clause_ref"] == "930.4(a)" and r["part"] == 1), None)
    posts = next((r for r in requirements if r["clause_ref"] == "930.4(b)" and r["part"] == 1), None)
    if sign and posts and "but not furnishing and galvanizing posts" in clean_space(sign["text"]) and "Steel S or W Beam Posts. Pound" in clean_space(posts["text"]):
        rel.append({"relationship_id": f"REL:{posts['requirement_id']}:Separate-payment", "section_id": posts["section_id"], "parent_work": "Post Mounted Signs, Type A", "related_work": "Steel S or W Beam Posts. Pound", "relationship_type": "Separate payment", "conditions_and_exceptions": sign["text"] + "\n" + posts["text"], "target_section_refs": ["930.4(b)"], "applicable_item_codes": matched[posts["requirement_id"]], "requirement_id": posts["requirement_id"], "clause_ref": posts["clause_ref"], "context_ref": "930.4(a); 930.4(b)", "pdf_pages": sorted(set(sign["pdf_pages"] + posts["pdf_pages"])), "printed_pages": list(dict.fromkeys(sign["printed_pages"] + posts["printed_pages"])), "source_id": SOURCE_PDF, "interpretation_status": "Distinct pay work/unit in 930.4(b), with post furnishing excluded from sign price by 930.4(a); erection remains included in sign price"})
    return rel


def write_csv(path, rows, fields=None):
    fields = fields or list(rows[0])
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: json.dumps(value, ensure_ascii=False, separators=(",", ":")) if isinstance(value, (list, dict)) else value for key, value in row.items()})


def build():
    pdf = ROOT / "Old/408_2026_ie.pdf"
    pages = extract_pages(pdf)
    numbered = find_sections(pages[13:1434])
    toc = parse_toc("\n".join(p["body"] for p in pages[1:12]))
    if set(toc) != {s["number"] for s in numbered}:
        raise ValueError(f"TOC mismatch: missing {set(s['number'] for s in numbered)-set(toc)}, extra {set(toc)-set(s['number'] for s in numbered)}")
    all_sections = [{"section_id": SID + ":PREFACE", "number": None, "support_key": "PREFACE", "title": "Preface and edition applicability", "pdf_start": 13}] + numbered + supporting_sections(pages, numbered)
    requirements = []
    for i, section in enumerate(all_sections):
        end = all_sections[i + 1]["pdf_start"] - 1 if i + 1 < len(all_sections) else len(pages)
        section["pdf_end"] = end
        section["division"] = DIVISIONS[(int(section["number"]) // 100) * 100] if section["number"] else "Appendices and supporting provisions"
        section["kind"] = "Specification section" if section["number"] else "Supporting provision"
        selected = pages[section["pdf_start"] - 1:end]
        for page in selected:
            page["section_id"] = section["section_id"]
        rr = parse_requirements(section, selected)
        requirements.extend(rr)
        section["requirement_count"] = len(rr)
        section["printed_start"] = selected[0]["printed_page"]
        section["printed_end"] = selected[-1]["printed_page"]
        section["toc_title"] = toc[section["number"]]["title"] if section["number"] else None
        section["toc_page_count"] = toc[section["number"]]["pages"] if section["number"] else None
        section["page_count_matches_toc"] = (end - section["pdf_start"] + 1 == section["toc_page_count"]) if section["number"] else None
        section["source_id"] = SOURCE_PDF
        for name in ["description", "materials", "construction", "measurement", "payment", "testing", "acceptance", "certification", "submittals", "warranty"]:
            selected_rr = [r for r in rr if name in r["categories"] and r["part"] == 1]
            section[name + "_summary"] = excerpt(" ".join(r["summary"] for r in selected_rr), 1200) if selected_rr else None
        section["summary_basis"] = "Source excerpts; [...] marks an excerpt, complete text is in Requirements"
    catalog = json.loads((ROOT / "workbooks/quantity-standard/item-catalog.json").read_text(encoding="utf-8"))
    with (ROOT / "Old/ECMS_0201_Items.csv").open(encoding="utf-8-sig", newline="") as handle:
        dates = {r["Item_Code"]: {"use_from": datetime.strptime(r["Use_From"], "%m/%d/%Y").date().isoformat(), "use_to": datetime.strptime(r["Use_To"], "%m/%d/%Y").date().isoformat(), "source_row": i} for i, r in enumerate(csv.DictReader(handle), 2)}
    with (ROOT / "Old/PDDownloadFile.csv").open(encoding="utf-8-sig", newline="") as handle:
        bids = normalize_bids(list(csv.DictReader(handle)))
    items = map_items(catalog, all_sections, requirements, dates, bids)
    relationships = build_relationships(requirements, items)
    # Retain long enclosing text in explicitly numbered parts, never an Excel-truncated cell.
    expanded = []
    for relationship in relationships:
        text = relationship["conditions_and_exceptions"]
        chunks = [text[i:i + 28000] for i in range(0, len(text), 28000)]
        for part, chunk in enumerate(chunks, 1):
            expanded.append({**relationship, "relationship_id": relationship["relationship_id"] + f":P{part:02d}", "relationship_group_id": relationship["relationship_id"], "part": part, "parts": len(chunks), "conditions_and_exceptions": chunk})
    relationships = expanded
    for r in requirements:
        r.pop("_context_text", None)
        r.pop("_context_printed", None)
    sources = []
    for source_id, relative, role in [(SOURCE_PDF, "Old/408_2026_ie.pdf", "2026 Initial Edition specification baseline"), ("CATALOG-CLEAN", "workbooks/quantity-standard/item-catalog.json", "Cleaned historical item catalog"), ("CATALOG-QUALITY", "workbooks/quantity-standard/catalog-quality.json", "Catalog validation and rejection provenance"), ("ECMS-MASTER", "Old/ECMS_Complete_Master_Items.csv", "Original shifted historical master export"), ("ECMS-0201", "Old/ECMS_0201_Items.csv", "Detailed Section 0201 item dates"), ("ECMS-PREFIX", "Old/ECMS_Prefix_Knowledge_Base.csv", "Historical prefix descriptions"), ("BIDS-PD-DOWNLOAD", "Old/PDDownloadFile.csv", "Original District 06 bid observations")]:
        path = ROOT / relative
        sources.append({"source_id": source_id, "filename": path.name, "relative_path": relative, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size, "role": role, "edition": "2026 Initial Edition" if source_id == SOURCE_PDF else None, "effective_date": "2026-04-10" if source_id == SOURCE_PDF else None, "pdf_pages": len(pages) if source_id == SOURCE_PDF else None, "currency": "Later 2026 changes unchecked" if source_id == SOURCE_PDF else "Historical local export; current ECMS unverified"})
    coverage = []
    def note(category, subject, count, detail, section_id=None, pdf_page=None):
        coverage.append({"coverage_id": f"COV:{len(coverage)+1:05d}", "category": category, "subject": subject, "count": count, "detail": detail, "section_id": section_id, "pdf_page": pdf_page})
    note("Inventory", "PDF pages", len(pages), "Every page retained in JSON page-text archive")
    note("Inventory", "Specification sections", len(numbered), "Body inventory reconciled against complete TOC")
    note("Inventory", "Supporting provisions", len(all_sections) - len(numbered), "Appendices, designated special provisions, transmittal and change index")
    note("Inventory", "ECMS item codes", len(items), "Exact codes retained, including unmatched historical items")
    note("Mapping", "Section-level links", sum(r["section_id"] is not None for r in items), "Prefix matches numbered 2026 section; does not establish individual payment applicability")
    note("Mapping", "No direct section", sum(r["section_id"] is None for r in items), "No legacy alias rewriting")
    note("Inventory", "Requirement records", len(requirements), "Complete clause text; numbered continuations for long text")
    note("Inventory", "Bid observations", len(bids), "Exact original records from 2022–2025, six codes, District 06")
    note("Currency", "Later 2026 changes", None, "Unchecked. Online update check blocked by approval service HTTP 404; user selected local baseline fallback.")
    note("Currency", "Current ECMS activity", None, "Historical Active status has not been verified against live ECMS")
    note("Excluded source", "ECMS_Price_History_0201.csv", 700, "Identical 100-observation series copied across seven codes; excluded from item-specific bid history")
    note("Missing information", "Use dates outside Section 0201", len(items) - len(dates), "Shifted master Use_From contains historical status, not a date; no dates inferred")
    note("Missing information", "Bidder names", len(bids), "Bid rank preserved; bidder identities unavailable")
    note("Extraction method", "Requirement categories", None, "Categories are navigation tags from explicit headings and source keywords; they are not executable payment rules")
    note("Extraction method", "Nested clause locators", None, "Explicit printed nested labels combined with current numbered heading; table rows and unnumbered content remain source text")
    for r in requirements:
        if r["locator_warning"] and r["part"] == 1:
            note("Ambiguous printed locator", r["clause_ref"], None, r["locator_warning"] + "; requirement " + r["requirement_id"], r["section_id"], r["pdf_pages"][0])
    note("Extraction method", "Nonbreaking hyphen normalization", sum(p["hyphen_normalizations"] for p in pages), "PDF extraction represents nonbreaking hyphens as U+FFFE, illegal in Excel XML. Normalize to ASCII hyphen; raw_text retained in JSON.")
    for p in pages:
        if p["unmapped_glyphs"]:
            note("Unmapped formula glyph", p["printed_page"] or "PDF page", p["unmapped_glyphs"], "Source font map leaves unknown formula symbols; complete rendered formula must be read in original PDF", p["section_id"], p["pdf_page"])
    included_dsps = {s["support_key"] for s in all_sections if s.get("support_key", "").startswith("DSP")}
    for dsp in ["DSP1", "DSP2", "DSP3", "DSP10", "DSP11", "DSP14"]:
        if dsp not in included_dsps:
            note("Missing referenced DSP text", dsp, None, "Listed in supplied TOC but no separate text pages in supplied PDF; retained as referenced gap", SID + ":APPC", 1445)
    for s in all_sections:
        if s["number"]:
            note("Section reconciliation", s["number"], s["pdf_end"] - s["pdf_start"] + 1, "TOC and body page count agree" if s["page_count_matches_toc"] else "TOC/body page count mismatch", s["section_id"], s["pdf_start"])
    section_numbers = {s["number"] for s in numbered}
    for ref in sorted({ref for r in requirements for ref in r["section_references"]}):
        if ref.split(".")[0] not in section_numbers:
            note("Unresolved reference", ref, None, "Referenced numbered section not present in this edition; retain source reference and review")
    for p in pages:
        if p["image_count"] or re.search(r"\bTABLE\s+[A-Z0-9]|flowchart|flow chart", p["body"], re.I):
            note("Visual content", p["printed_page"] or "PDF page", p["image_count"], "Tables, images or flowchart require source layout; full page text archived and PDF linked", p["section_id"], p["pdf_page"])
    data = {"schema_version": "pub408-ledger-v1", "baseline": {"edition": "2026 Initial Edition", "effective_date": "2026-04-10", "project_applicability": "Transmittal states projects let after April 10, 2026; contract provisions govern applicability", "later_2026_changes": "unchecked", "generated_date": "2026-10-08", "summary_method": "Source excerpts, with full clause text retained", "nested_locator_method": "Printed labels plus preceding explicit subsection; no legal scope inference"}, "items": items, "sections": all_sections, "requirements": requirements, "relationships": relationships, "bids": bids, "sources": sources, "coverage": coverage, "pages": pages}
    (OUT / "Pub408-2026-Ledger.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    for name in ["items", "sections", "requirements", "relationships", "bids", "sources", "coverage"]:
        rows = data[name]
        fields = list(dict.fromkeys(k for row in rows for k in row))
        write_csv(OUT / f"{name}.csv", [{k: row.get(k) for k in fields} for row in rows], fields)
    print(json.dumps({name: len(data[name]) for name in ["items", "sections", "requirements", "relationships", "bids", "sources", "coverage", "pages"]}))
    print("MAPPING", dict(Counter(r["mapping_status"] for r in items)))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    build()
