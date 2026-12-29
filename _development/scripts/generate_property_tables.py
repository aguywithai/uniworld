"""
Generate the Word_Break, Sentence_Break and miscellaneous property tables.

Writes:
  src/data/word_break.rs      from WordBreakProperty.txt
  src/data/sentence_break.rs  from SentenceBreakProperty.txt
  src/data/properties.rs      from emoji-data.txt, DerivedCoreProperties.txt,
                              LineBreak.txt, EastAsianWidth.txt, UnicodeData.txt

Run from repo root:
  python _development/scripts/generate_property_tables.py
"""

from ucd import (
    DATA_DIR, code_points, general_categories, parse_property, to_ranges, ucd_version, value_ranges,
)

HEADER = """//! Auto-generated {what}.
//! Do not edit manually.
//! Generated from {source} (Unicode {version}).
//!
//! Run: python _development/scripts/generate_property_tables.py
"""

# (UCD name, Rust variant, doc comment)
WORD_BREAK = [
    ("CR", "Cr", "Carriage return"),
    ("LF", "Lf", "Line feed"),
    ("Newline", "Newline", "Other mandatory line ends"),
    ("Extend", "Extend", "Combining marks and other characters that attach to the one before"),
    ("Format", "Format", "Invisible formatting characters"),
    ("ZWJ", "Zwj", "Zero-width joiner"),
    ("ALetter", "ALetter", "Letters that form words"),
    ("Hebrew_Letter", "HebrewLetter", "Hebrew letters"),
    ("Numeric", "Numeric", "Digits"),
    ("Katakana", "Katakana", "Katakana, which joins into runs"),
    ("Single_Quote", "SingleQuote", "Apostrophe"),
    ("Double_Quote", "DoubleQuote", "Quotation mark"),
    ("MidLetter", "MidLetter", "Joins letters on both sides"),
    ("MidNumLet", "MidNumLet", "Joins letters or digits on both sides"),
    ("MidNum", "MidNum", "Joins digits on both sides"),
    ("ExtendNumLet", "ExtendNumLet", "Connectors such as the underscore"),
    ("WSegSpace", "WSegSpace", "Spaces that stay together"),
    ("Regional_Indicator", "RegionalIndicator", "Flag letters"),
]

SENTENCE_BREAK = [
    ("CR", "Cr", "Carriage return"),
    ("LF", "Lf", "Line feed"),
    ("Sep", "Sep", "Paragraph separators"),
    ("Extend", "Extend", "Combining marks"),
    ("Format", "Format", "Invisible formatting characters"),
    ("Sp", "Sp", "Spaces"),
    ("Lower", "Lower", "Lowercase letters"),
    ("Upper", "Upper", "Uppercase letters"),
    ("OLetter", "OLetter", "Letters without case"),
    ("Numeric", "Numeric", "Digits"),
    ("ATerm", "ATerm", "Full stops, which may not end a sentence"),
    ("STerm", "STerm", "Marks that end a sentence"),
    ("Close", "Close", "Closing punctuation and quotation marks"),
    ("SContinue", "SContinue", "Punctuation that continues a sentence"),
]


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(f"Wrote {path.name}")


def break_property(filename, enum, func, title, values, out_name):
    data = parse_property(filename)
    unknown = set(data) - {ucd for ucd, _, _ in values}
    if unknown:
        raise SystemExit(f"{filename} has values this script does not know: {sorted(unknown)}")
    variants = {ucd: rust for ucd, rust, _ in values}
    rows = value_ranges({variants[k]: v for k, v in data.items()})
    out = [HEADER.format(what=f"{title} property table", source=filename, version=ucd_version())]
    out.append(f"/// {title} property value (UAX #29).")
    out.append("#[derive(Clone, Copy, Debug, Eq, PartialEq)]")
    out.append(f"pub enum {enum} {{")
    for _, rust, doc in values:
        out.append(f"    /// {doc}")
        out.append(f"    {rust},")
    out.append("    /// Any other character")
    out.append("    Other,")
    out.append("}\n")
    out.append(f"/// {len(rows)} ranges, sorted for binary search.")
    out.append(f"const RANGES: &[(u32, u32, {enum})] = &[")
    out.extend(f"    (0x{s:04X}, 0x{e:04X}, {enum}::{v})," for s, e, v in rows)
    out.append("];\n")
    out.append(f"/// Returns the {title} value of a character.")
    out.append("#[must_use]")
    out.append(f"pub fn {func}(c: char) -> {enum} {{")
    out.append(f"    super::lookup(RANGES, c as u32).unwrap_or({enum}::Other)")
    out.append("}\n")
    write(DATA_DIR / out_name, "\n".join(out))


def properties():
    version = ucd_version()
    gc = general_categories()
    assigned = set().union(*gc.values())
    emoji = parse_property("emoji-data.txt")
    derived = parse_property("DerivedCoreProperties.txt")
    line_break = parse_property("LineBreak.txt")
    width = parse_property("EastAsianWidth.txt")
    incb = parse_property("DerivedCoreProperties.txt", field=2, name="InCB")
    pictographic = code_points(emoji["Extended_Pictographic"])
    quotes = code_points(line_break["QU"])

    sets = [
        ("is_emoji", "Emoji: can be shown as an emoji when followed by U+FE0F.",
         code_points(emoji["Emoji"])),
        ("is_emoji_modifier", "Emoji_Modifier: the skin tones.",
         code_points(emoji["Emoji_Modifier"])),
        ("is_default_ignorable", "Default_Ignorable_Code_Point: normally drawn as nothing.",
         code_points(derived["Default_Ignorable_Code_Point"])),
        ("is_initial_quote", "Quotation marks (Line_Break QU) that open: General_Category Pi.",
         quotes & gc["Pi"]),
        ("is_final_quote", "Quotation marks (Line_Break QU) that close: General_Category Pf.",
         quotes & gc["Pf"]),
        ("is_complex_context_mark", "Line_Break SA with General_Category Mn or Mc (LB1).",
         code_points(line_break["SA"]) & (gc["Mn"] | gc["Mc"])),
        ("is_unassigned_pictographic", "Extended_Pictographic but not yet assigned (LB30b).",
         pictographic - assigned),
        ("is_halfwidth", "East_Asian_Width H.", code_points(width["H"])),
    ]

    out = [HEADER.format(
        what="property tables used by several algorithms",
        source="emoji-data.txt, DerivedCoreProperties.txt, LineBreak.txt, "
               "EastAsianWidth.txt and UnicodeData.txt",
        version=version)]
    out.append("/// The Unicode version of every table in this crate: (major, minor, update).")
    out.append(f"pub const UNICODE_VERSION: (u8, u8, u8) = ({', '.join(version.split('.'))});\n")
    out.append("/// Indic_Conjunct_Break property value (UAX #29, rule GB9c).")
    out.append("#[derive(Clone, Copy, Debug, Eq, PartialEq)]")
    out.append("pub enum InCb {")
    for value in ("Consonant", "Extend", "Linker"):
        out.append(f"    {value},")
    out.append("}\n")
    out.append("const INCB_RANGES: &[(u32, u32, InCb)] = &[")
    out.extend(f"    (0x{s:04X}, 0x{e:04X}, InCb::{v})," for s, e, v in value_ranges(incb))
    out.append("];\n")
    out.append("/// Returns the Indic_Conjunct_Break value of a character, if it has one.")
    out.append("#[must_use]")
    out.append("pub fn incb(c: char) -> Option<InCb> {")
    out.append("    super::lookup(INCB_RANGES, c as u32)")
    out.append("}")
    for func, doc, cps in sets:
        table = func.removeprefix("is_").upper() + "_RANGES"
        out.append(f"\nconst {table}: &[(u32, u32)] = &[")
        out.extend(f"    (0x{s:04X}, 0x{e:04X})," for s, e in to_ranges(cps))
        out.append("];\n")
        out.append(f"/// {doc}")
        out.append("#[must_use]")
        out.append(f"pub fn {func}(cp: u32) -> bool {{")
        out.append(f"    super::contains({table}, cp)")
        out.append("}")
    write(DATA_DIR / "properties.rs", "\n".join(out) + "\n")


if __name__ == "__main__":
    break_property("WordBreakProperty.txt", "Wb", "wb", "Word_Break", WORD_BREAK, "word_break.rs")
    break_property("SentenceBreakProperty.txt", "Sb", "sb", "Sentence_Break", SENTENCE_BREAK,
                   "sentence_break.rs")
    properties()
