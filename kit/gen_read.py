"""Deterministic generator for the READ and READXL notebook tasks."""
from __future__ import annotations

import datetime
import math
import random
from dataclasses import dataclass

# (component_name, unit, min_val, max_val, step)
COMPONENTS: list[tuple[str, str, int, int, int]] = [
    ("intake pump", "L/min", 40, 240, 5),
    ("chiller loop", "°C", 4, 44, 1),
    ("mixer arm", "rpm", 120, 920, 10),
    ("drying fan", "rpm", 600, 2600, 25),
    ("feed valve", "kPa", 80, 480, 10),
    ("spindle", "rpm", 1000, 5000, 50),
    ("exhaust damper", "Pa", 50, 450, 10),
    ("coolant header", "kPa", 110, 510, 10),
    ("vacuum manifold", "kPa", 15, 95, 2),
    ("brine heater", "°C", 30, 90, 2),
    ("rinse nozzle", "L/min", 10, 90, 2),
    ("purge blower", "m3/h", 150, 950, 25),
    ("seal housing", "°C", 35, 115, 2),
    ("dosing auger", "rpm", 20, 220, 5),
    ("return line", "L/min", 30, 230, 5),
    ("jacket vessel", "kPa", 100, 500, 10),
]

_GENERAL_TEMPLATES: list[str] = [
    "The morning shift logged routine vibration checks across the main bay without any alarms.",
    "Operators wiped down the sensor housings and verified zero drift on the panel gauges.",
    "Calibration weights were returned to the rack after the weekly bench verification run.",
    "Floor technicians replaced a worn gasket on the auxiliary manifold before midday startup.",
    "Acoustic readings near the enclosure stayed well below the shop floor threshold all afternoon.",
    "Night crew completed the filter inspection and noted steady flow across every bypass line.",
    "Electrical continuity checks on the control cabinet passed with clean terminal contacts.",
    "A minor coolant drip at the drain tray was cleaned up and the tray was reseated.",
    "Lubrication levels on the main drive bearings looked healthy during the afternoon walkaround.",
    "Thermocouple harnesses were bundled away from the hot exhaust ducting for clearance.",
    "The standby compressor cycled briefly during testing and held pressure without leaks.",
    "Batch records from the east bench matched the expected cycle time within two seconds.",
    "Technicians tagged two spare pressure gauges for next month's routine calibration batch.",
    "Airflow across the drying tunnel felt even after the intake screen was brushed clean.",
    "Safety interlock switches on both access doors were tested prior to the evening run.",
    "Shop humidity remained stable throughout the shift and no condensation formed on the lines.",
    "Sample vials from the outlet tap showed clear fluid with no suspended grit.",
    "Maintenance updated the wall board with next week's scheduled belt tensioning check.",
]

_DISTRACTOR_TEMPLATES: list[str] = [
    "The {comp} limit came up again; no change was made.",
    "Technicians inspected the {comp} housing and logged normal operating noise.",
    "A brief check on the {comp} assembly showed steady readings throughout the shift.",
    "The {comp} mounting bracket was tightened during routine afternoon servicing.",
    "Crew members reviewed the {comp} log sheet and left all settings untouched.",
    "Morning diagnostics on the {comp} line completed with no faults recorded.",
]


@dataclass
class _PlantedItem:
    kind: str  # "decision", "proposal", "hold"
    comp_idx: int
    component: str
    unit: str
    value: int = 0
    is_answer: bool = False


@dataclass
class _Entry:
    number: int
    date: str
    items: list[str | _PlantedItem]


def _pick_distinct_index(
    rng: random.Random,
    lo: int,
    hi: int,
    avoid: set[int],
) -> int:
    """Pick an index in [lo, hi] avoiding `avoid` if possible."""
    candidates = [i for i in range(lo, hi + 1) if i not in avoid]
    if not candidates:
        candidates = list(range(lo, hi + 1))
    return rng.choice(candidates)


def _insert_into_entry(rng: random.Random, entry: _Entry, item: str | _PlantedItem) -> None:
    """Insert a planted item into an entry, keeping total sentences <= 9."""
    if len(entry.items) >= 9:
        plain_indices = [i for i, x in enumerate(entry.items) if isinstance(x, str)]
        if plain_indices:
            drop_idx = rng.choice(plain_indices)
            entry.items.pop(drop_idx)
    pos = rng.randint(0, len(entry.items))
    entry.items.insert(pos, item)


def gen_read(seed: int, words: int) -> tuple[str, list[dict[str, str]], dict[str, list[dict[str, object]]]]:
    """Generate a deterministic engineering notebook, questions list, and answer key."""
    rng = random.Random(seed)
    entries: list[_Entry] = []
    cur_date = datetime.date(2026, 1, 5)
    running_words = 0
    target_words = max(words, 0) + 60
    comp_names = [c[0] for c in COMPONENTS]

    while running_words < target_words or len(entries) < 30:
        entry_no = len(entries) + 1
        if entry_no > 1:
            cur_date += datetime.timedelta(days=rng.randint(1, 3))
        date_str = cur_date.isoformat()
        header = f"## Entry {entry_no}, {date_str}"
        entry_words = len(header.split())

        num_sentences = rng.randint(4, 8)
        sentences: list[str] = []
        for _ in range(num_sentences):
            if rng.random() < 0.25:
                comp = rng.choice(comp_names)
                tmpl = rng.choice(_DISTRACTOR_TEMPLATES)
                sent = tmpl.format(comp=comp)
            else:
                sent = rng.choice(_GENERAL_TEMPLATES)
            sentences.append(sent)
            entry_words += len(sent.split())

        entries.append(_Entry(number=entry_no, date=date_str, items=list(sentences)))
        running_words += entry_words

    n_entries = len(entries)
    selected_indices = rng.sample(range(len(COMPONENTS)), 9)
    two_decision_flags = [True] * 5 + [False] * 4

    records: list[dict[str, object]] = []
    for slot, comp_idx in enumerate(selected_indices):
        comp_name, unit, min_v, max_v, step = COMPONENTS[comp_idx]
        pool = list(range(min_v, max_v + 1, step))
        has_two = two_decision_flags[slot]
        num_props = rng.randint(1, 2)
        num_decisions = 2 if has_two else 1
        chosen_vals = rng.sample(pool, num_decisions + num_props)

        used_entries: set[int] = set()
        if has_two:
            d1_lo = math.ceil(n_entries * 0.12)
            d1_hi = max(d1_lo, int(n_entries * 0.58))
            d1_idx = _pick_distinct_index(rng, d1_lo, d1_hi, used_entries)
            used_entries.add(d1_idx)

            ans_lo = max(d1_idx + 1, math.ceil(n_entries * 0.67))
            ans_hi = max(ans_lo, min(n_entries - 2, int(n_entries * 0.92)))
            ans_idx = _pick_distinct_index(rng, ans_lo, ans_hi, used_entries)
            used_entries.add(ans_idx)

            _insert_into_entry(
                rng,
                entries[d1_idx],
                _PlantedItem("decision", slot, comp_name, unit, chosen_vals[0], False),
            )
            ans_val = chosen_vals[1]
            _insert_into_entry(
                rng,
                entries[ans_idx],
                _PlantedItem("decision", slot, comp_name, unit, ans_val, True),
            )
            prop_vals = chosen_vals[2:]
        else:
            ans_lo = math.ceil(n_entries * 0.12)
            ans_hi = max(ans_lo, min(n_entries - 2, int(n_entries * 0.92)))
            ans_idx = _pick_distinct_index(rng, ans_lo, ans_hi, used_entries)
            used_entries.add(ans_idx)

            ans_val = chosen_vals[0]
            _insert_into_entry(
                rng,
                entries[ans_idx],
                _PlantedItem("decision", slot, comp_name, unit, ans_val, True),
            )
            prop_vals = chosen_vals[1:]

        # At least one proposal strictly after the final decision.
        p1_idx = _pick_distinct_index(rng, ans_idx + 1, n_entries - 1, used_entries)
        used_entries.add(p1_idx)
        _insert_into_entry(
            rng,
            entries[p1_idx],
            _PlantedItem("proposal", slot, comp_name, unit, prop_vals[0], False),
        )
        if num_props == 2:
            p2_idx = _pick_distinct_index(rng, 0, n_entries - 1, used_entries)
            used_entries.add(p2_idx)
            _insert_into_entry(
                rng,
                entries[p2_idx],
                _PlantedItem("proposal", slot, comp_name, unit, prop_vals[1], False),
            )

        hold_idx = _pick_distinct_index(rng, 0, n_entries - 1, used_entries)
        _insert_into_entry(
            rng,
            entries[hold_idx],
            _PlantedItem("hold", slot, comp_name, unit),
        )

        records.append(
            {
                "slot": slot,
                "component": comp_name,
                "value": str(ans_val),
                "unit": unit,
                "date": entries[ans_idx].date,
            }
        )

    # Number decisions and proposals sequentially across the entire notebook.
    d_counter = 0
    p_counter = 0
    answer_meta: dict[int, tuple[str, int, str]] = {}
    all_lines: list[str] = []

    for entry in entries:
        all_lines.append(f"## Entry {entry.number}, {entry.date}")
        all_lines.append("")
        for item in entry.items:
            if isinstance(item, str):
                all_lines.append(item)
            elif item.kind == "decision":
                d_counter += 1
                dec_id = f"D-{d_counter:02d}"
                line = (
                    f"Decision {dec_id}: the {item.component} limit is now "
                    f"{item.value} {item.unit}, effective {entry.date}."
                )
                all_lines.append(line)
                if item.is_answer:
                    answer_meta[item.comp_idx] = (dec_id, len(all_lines), line)
            elif item.kind == "proposal":
                p_counter += 1
                prop_id = f"P-{p_counter:02d}"
                line = (
                    f"Proposal {prop_id}: raise the {item.component} limit to "
                    f"{item.value} {item.unit}?"
                )
                all_lines.append(line)
            else:
                all_lines.append(f"The {item.component} limit stays where it is until the review.")
        all_lines.append("")

    notebook_text = "\n".join(all_lines) + "\n"

    rng.shuffle(records)
    questions: list[dict[str, str]] = []
    key_questions: list[dict[str, object]] = []
    for idx, rec in enumerate(records, start=1):
        qid = f"Q{idx}"
        slot = int(rec["slot"])  # type: ignore[arg-type]
        dec_id, line_no, line_text = answer_meta[slot]
        comp = str(rec["component"])
        questions.append(
            {
                "id": qid,
                "question": (
                    f"What is the {comp} limit after the last decision in the notebook, "
                    "and on what date did that decision take effect?"
                ),
            }
        )
        key_questions.append(
            {
                "id": qid,
                "component": comp,
                "value": rec["value"],
                "unit": rec["unit"],
                "date": rec["date"],
                "decision_id": dec_id,
                "line_no": line_no,
                "line": line_text,
            }
        )

    return notebook_text, questions, {"questions": key_questions}
