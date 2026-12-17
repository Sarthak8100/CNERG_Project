"""Validate <PLACE>/<OBJECT>/<TIME> tags on Hindi Vaani transcriptions.

Usage:
  python validate_slots.py --input annotations.jsonl            # fields: transcription, tagged_transcription
  python validate_slots.py --selftest                           # worked examples + negative tests
Exit code 1 if any ERROR (E-code) is found. Requires PyYAML.
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
TAG_RE = re.compile(r"<(/?)([A-Za-z]+)>")
DEVANAGARI_LETTER = re.compile(r"[ऄ-हक़-ॡॲ-ॿ]")
TOKEN_RE = re.compile(r"[^\s\"'“”‘’।,.!?;:()\[\]{}<>|\-]+")
SUFFIXES = ["ियाँ", "ियां", "ियों", "ों", "ें", "ीं", "े", "ी", "ा"]


def norm(s):
    s = unicodedata.normalize("NFD", s).replace("़", "")
    s = unicodedata.normalize("NFC", s).replace("ँ", "ं")
    return s.lower().strip()


def lemma_candidates(tok):
    t = norm(tok)
    out = [t]
    for suf in SUFFIXES:
        if t.endswith(suf) and len(t) > len(suf) + 1:
            stem = t[: -len(suf)]
            out += [stem + "ा", stem + "ी", stem]
            break
    return out


def is_letter(ch):
    return bool(ch) and (ch.isalnum() or "ऀ" <= ch <= "ॿ")


class Spec:
    def __init__(self, path):
        d = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        self.d = d
        n = lambda xs: {norm(x) for x in xs}
        b = d["boundaries"]
        self.outer = set(b["allowed_outer_chars"])
        self.inner_forbidden = set(b["forbidden_inner_chars"])
        pp = d["postpositions"]
        self.simple_pp = n(pp["simple"])
        self.genitive = n(pp["genitive"])
        self.compound_pp = [norm(x).split() for x in pp["compound"]]
        self.hard = n(d["hard_boundary_tokens"])
        si = d["span_initial_forbidden"]
        self.determiners = n(si["determiners_quantifiers"])
        self.numerals = n(si["numerals"])
        self.time_initial_ok = n(si["time_allowed_initial"])
        self.adjectives = n(si["descriptive_adjectives"])
        self.adj_exceptions = n(si["exceptions"])
        self.lex_place_compounds = n(d["lexicalized_place_compounds"])
        self.class_lex = {}
        for cls, words in d["class_lexicon"].items():
            for w in words:
                self.class_lex[norm(w)] = cls
        self.homographs = n(d["homographs"])
        sp = d["structural_parts"]
        self.structural = n(sp["words"])
        self.loc_next = n(sp["locative_next"])
        self.loc_compound = [norm(x).split() for x in sp["locative_compound"]]
        self.never = {}
        for cat, words in d["never_tag"].items():
            for w in words:
                self.never[norm(w)] = cat
        self.skip_markers = n(d["row_skip"]["non_hindi_markers"])
        self.meta_res = [re.compile(p) for p in d["meta_note_patterns"]]

    def classify(self, tok):
        """('never', category) | ('class', TAG) | (None, None). Candidates are tried in order
        (exact form first) against BOTH lexicons, so 'कमरे' -> 'कमरा' (PLACE) wins over 'कमर'."""
        for c in lemma_candidates(tok):
            if c in self.structural:
                return "structural", None
            if c in self.never:
                return "never", self.never[c]
            if c in self.class_lex:
                return "class", self.class_lex[c]
        return None, None

    def lookup(self, tok, table):
        kind, val = self.classify(tok)
        if table is self.never:
            return val if kind == "never" else None
        return val if kind == "class" else None


def parse(tagged):
    """Return (raw_text, spans[(tag, start, end)], errors). Offsets are in raw coordinates."""
    raw, spans, errs, open_tag, pos = [], [], [], None, 0
    rlen = 0
    for m in TAG_RE.finditer(tagged):
        chunk = tagged[pos:m.start()]
        raw.append(chunk)
        rlen += len(chunk)
        pos = m.end()
        closing, name = m.group(1) == "/", m.group(2)
        if name not in ("PLACE", "OBJECT", "TIME"):
            errs.append(("E01", f"unknown tag <{m.group(1)}{name}>"))
            continue
        if not closing:
            if open_tag:
                errs.append(("E02", f"<{name}> opened inside <{open_tag[0]}>"))
                continue
            open_tag = (name, rlen)
        else:
            if not open_tag or open_tag[0] != name:
                errs.append(("E01", f"unmatched </{name}>"))
                continue
            spans.append((name, open_tag[1], rlen))
            open_tag = None
    raw.append(tagged[pos:])
    if open_tag:
        errs.append(("E01", f"unclosed <{open_tag[0]}>"))
    return "".join(raw), spans, errs


def structural_class(spec, raw, end):
    """R4.4: a fixed structural part is PLACE when the next word(s) are a locative postposition."""
    m = re.match(r"[ \t]+(\S+)(?:[ \t]+(\S+))?", raw[end:])
    if not m:
        return "OBJECT"
    w1, w2 = norm(m.group(1)), norm(m.group(2) or "")
    if w1 in spec.loc_next or any(cp == [w1, w2] for cp in spec.loc_compound):
        return "PLACE"
    return "OBJECT"


def derive_entities(tagged):
    """R1.3: all three keys, exact span text, deduplicated in first-occurrence order."""
    raw, spans, _ = parse(tagged)
    ents = {"PLACE": [], "OBJECT": [], "TIME": []}
    for tag, st, en in sorted(spans, key=lambda x: x[1]):
        if raw[st:en] not in ents[tag]:
            ents[tag].append(raw[st:en])
    return ents


def row_status(spec, raw):
    if not DEVANAGARI_LETTER.search(raw):
        return "skipped_no_devanagari"
    toks = {norm(t) for t in TOKEN_RE.findall(raw)}
    if toks & spec.skip_markers:
        return "skipped_non_hindi"
    return "tagged"


def contains_seq(toks, seq):
    return any(toks[i:i + len(seq)] == seq for i in range(len(toks) - len(seq) + 1))


def validate(spec, raw_in, tagged):
    E, W = [], []
    raw, spans, perr = parse(tagged)
    E += perr
    if raw_in is not None and raw != raw_in:
        E.append(("E03", "tagged text without tags differs from transcription"))
    status = row_status(spec, raw)
    if status != "tagged" and spans:
        E.append(("E14", f"row is {status} but has {len(spans)} tag(s)"))
    meta = [(m.start(), m.end()) for r in spec.meta_res for m in r.finditer(raw)]
    covered = set()

    for tag, s, e in spans:
        text = raw[s:e]
        covered.update(range(s, e))
        where = f"<{tag}>{text}</{tag}>"
        if not text.strip() or text != text.strip():
            E.append(("E04", where))
            continue
        before = raw[s - 1] if s > 0 else ""
        after = raw[e] if e < len(raw) else ""
        if before == "-":
            frag = re.search(r"(\S+)-$", raw[:s])
            first = norm(text.split()[0])
            if not frag or not first.startswith(norm(frag.group(1))):
                E.append(("E05", f"{where}: '-' before span is not a stutter fragment"))
        elif before and before not in spec.outer:
            E.append(("E05", f"{where}: span starts mid-word"))
        if after and after not in spec.outer:
            E.append(("E05", f"{where}: span ends mid-word (fused token?)"))
        for i, ch in enumerate(text):
            if ch in spec.inner_forbidden:
                E.append(("E06", f"{where}: '{ch}' inside span"))
                break
            if ch in ".-" and not (is_letter(text[i - 1:i]) and is_letter(text[i + 1:i + 2])):
                E.append(("E06", f"{where}: '{ch}' at word edge inside span"))
                break
        if any(a < e and s < b for a, b in meta):
            E.append(("E13", where))

        toks = [norm(t) for t in text.split()]
        ntext = " ".join(toks)
        for t in toks:
            parts = t.split("-")
            if len(parts) == 2 and parts[0] and parts[1].startswith(parts[0]):
                E.append(("E05", f"{where}: stutter fragment/repetition '{t}' inside span"))
        edge_pp = spec.simple_pp | spec.genitive
        if toks[0] in edge_pp or toks[-1] in edge_pp:
            E.append(("E07", where))
        if any(t in spec.hard for t in toks) or any(contains_seq(toks, cp) for cp in spec.compound_pp):
            E.append(("E08", where))
        first = toks[0].split("-")[0]
        if tag == "TIME":
            if first in spec.determiners and first not in spec.time_initial_ok:
                E.append(("E09", where))
        else:
            if first in spec.determiners or first in spec.numerals or first.isdigit():
                E.append(("E09", where))
            if first in spec.adjectives and ntext not in spec.adj_exceptions:
                E.append(("E10", where))

        head = text.split()[-1]
        if ntext not in spec.lex_place_compounds:
            cat = spec.lookup(head, spec.never)
            if cat and not (cat == "generic_time_alone" and len(toks) > 1):
                E.append(("E11", f"{where}: head is {cat}"))
            if spec.classify(head)[0] == "structural":
                want = structural_class(spec, raw, e)
                if want != tag:
                    E.append(("E12", f"{where}: structural part should be {want} here (R4.4)"))
            elif norm(head) not in spec.homographs:
                cls = spec.lookup(head, spec.class_lex)
                if cls and cls != tag:
                    E.append(("E12", f"{where}: head '{head}' is {cls}"))
        if norm(head) in {"फोटो", "चित्र", "पिक्चर", "तस्वीर"}:
            W.append(("W03", where))
        nxt = re.match(r"[ \t]+(\S+)", raw[e:])
        if len(toks) == 1 and nxt and norm(nxt.group(1)) == toks[0]:
            E.append(("E15", where))

    if status == "tagged":
        for m in TOKEN_RE.finditer(raw):
            tok = m.group()
            if m.start() in covered or any(a <= m.start() < b for a, b in meta):
                continue
            nt = norm(tok)
            fused = re.match(r"^(.+?)(है|हैं)$", nt)
            if fused and spec.lookup(fused.group(1), spec.class_lex):
                W.append(("W02", tok))
                continue
            if nt in spec.homographs or spec.lookup(tok, spec.never):
                continue
            nxt = TOKEN_RE.search(raw, m.end())
            if nxt and norm(nxt.group()) == nt and raw[m.end():nxt.start()].strip() == "":
                continue  # earlier copy of an immediate repetition (Sec. 4.5)
            if raw[m.end():m.end() + 1] == "-":
                continue  # stutter fragment
            cls = spec.lookup(tok, spec.class_lex)
            if spec.classify(tok)[0] == "structural":
                cls = structural_class(spec, raw, m.end())
            if cls:
                W.append(("W01", f"{tok} ({cls})"))
    return status, E, W


def selftest(spec):
    ok = True
    for line in (HERE / "worked_examples.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        ex = json.loads(line)
        _, E, W = validate(spec, ex["raw"], ex["tagged"])
        got = sorted({c for c, _ in E})
        want = sorted(ex.get("expect_errors", []))
        flag = "PASS" if got == want else "FAIL"
        ok &= got == want
        print(f"{flag} {ex['id']:<6} errors={got} expected={want} warnings={[w for w in W]}")
        if ex["id"].startswith("X"):
            print("       entities:", json.dumps(derive_entities(ex["tagged"]), ensure_ascii=False))
        if got != want:
            for c, msg in E:
                print("      ", c, msg)
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", default=str(HERE / "hindi_slot_spec.yaml"))
    ap.add_argument("--input")
    ap.add_argument("--raw-field", default="transcription")
    ap.add_argument("--tagged-field", default="tagged_transcription")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    spec = Spec(a.spec)
    if a.selftest:
        sys.exit(0 if selftest(spec) else 1)
    n_err = 0
    for i, line in enumerate(Path(a.input).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        status, E, W = validate(spec, row.get(a.raw_field), row[a.tagged_field])
        if "entities" in row and row["entities"] != derive_entities(row[a.tagged_field]):
            E.append(("E16", "entities column does not match the tags"))
        if row.get("row_status") and row["row_status"] != status:
            E.append(("E14", f"row_status {row['row_status']!r} != computed {status!r}"))
        n_err += len(E)
        for c, msg in E + W:
            print(f"line {i}\t{row.get('file_name', '')}\t{c}\t{msg}")
    print(f"done: {n_err} error(s)")
    sys.exit(1 if n_err else 0)


if __name__ == "__main__":
    main()
