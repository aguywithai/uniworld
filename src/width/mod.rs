//! Display width calculation for terminals and other fixed-width layouts.
//!
//! - East Asian wide and full-width characters take 2 columns
//! - An emoji takes 2 columns, however many characters it is made of
//! - Combining marks and invisible characters take 0
//! - Everything else takes 1
//!
//! Unicode has no standard for terminal widths, and terminals differ. This model is
//! deterministic and does not tailor ambiguous-width characters to a locale.

use crate::data::grapheme_break::{gcb, is_extended_pictographic, Gcb};
use crate::data::line_break::is_east_asian_wide;
use crate::data::properties::{is_default_ignorable, is_emoji, is_emoji_modifier};
use crate::segment::grapheme_cluster_boundaries;

const ZERO_WIDTH_JOINER: char = '\u{200D}';
const EMOJI_PRESENTATION: char = '\u{FE0F}';

/// Compute the display width of a string in column cells.
///
/// The string is measured one grapheme cluster at a time, so an emoji built from
/// several characters counts once.
#[must_use]
pub fn display_width(s: &str) -> u32 {
    let mut starts = grapheme_cluster_boundaries(s).peekable();
    let mut width = 0;
    while let Some(start) = starts.next() {
        let end = starts.peek().copied().unwrap_or(s.len());
        width += cluster_width(&s[start..end]);
    }
    width
}

/// Width of one grapheme cluster.
fn cluster_width(cluster: &str) -> u32 {
    if is_emoji_sequence(cluster) {
        return 2;
    }
    let mut width = 0;
    for (i, ch) in cluster.char_indices() {
        // Vowels and finals join the leading consonant's block in a Hangul syllable.
        if i > 0 && matches!(gcb(ch), Gcb::V | Gcb::T) {
            continue;
        }
        width += char_width(ch);
    }
    width
}

/// Returns true for a cluster of several characters that is drawn as one emoji.
/// Flags need no case here: each of their two characters is 1 wide.
fn is_emoji_sequence(cluster: &str) -> bool {
    let mut chars = cluster.chars();
    let (Some(first), Some(second)) = (chars.next(), chars.next()) else {
        return false;
    };
    if !is_emoji(first as u32) {
        return false;
    }
    second == EMOJI_PRESENTATION
        || is_emoji_modifier(second as u32)
        || (is_extended_pictographic(first as u32) && cluster.contains(ZERO_WIDTH_JOINER)
            && chars.any(|c| is_extended_pictographic(c as u32)))
}

/// Compute the display width of a single character on its own.
#[must_use]
pub fn char_width(ch: char) -> u32 {
    let cp = ch as u32;
    // Terminals draw a soft hyphen, and the Hangul fillers hold a syllable's place.
    let drawn = matches!(cp, 0x00AD | 0x115F);
    if (ch.is_control() || is_default_ignorable(cp)) && !drawn {
        return 0;
    }
    // Skin tones are Extend, but they are drawn as a coloured square on their own.
    if matches!(gcb(ch), Gcb::Extend | Gcb::Zwj | Gcb::SpacingMark) && !is_emoji_modifier(cp) {
        return 0;
    }
    if is_east_asian_wide(cp) {
        return 2;
    }
    1
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn width_ascii() {
        assert_eq!(display_width(""), 0);
        assert_eq!(display_width("abc"), 3);
    }

    #[test]
    fn width_cjk() {
        // 一 is East Asian wide.
        let s = "a一b";
        assert_eq!(display_width(s), 1 + 2 + 1);
    }

    #[test]
    fn width_combining() {
        let s = "e\u{0301}"; // e + combining acute
        assert_eq!(display_width(s), 1);
    }

    #[test]
    fn width_emoji_is_two_columns() {
        for s in [
            "\u{1F600}",                                               // grinning face
            "\u{1F468}\u{200D}\u{1F469}\u{200D}\u{1F467}",             // family
            "\u{1F469}\u{200D}\u{1F4BB}",                              // woman technologist
            "\u{2764}\u{FE0F}",                                        // red heart
            "\u{1F44D}\u{1F3FD}",                                      // thumbs up, medium skin
            "\u{261D}\u{1F3FD}",                                       // pointing up, medium skin
            "1\u{FE0F}\u{20E3}",                                       // keycap 1
            "\u{1F1E8}\u{1F1E6}",                                      // flag of Canada
            "\u{1F3F4}\u{E0067}\u{E0062}\u{E0073}\u{E0063}\u{E0074}\u{E007F}", // Scotland
        ] {
            assert_eq!(display_width(s), 2, "{s:?}");
        }
    }

    #[test]
    fn width_text_presentation_stays_narrow() {
        assert_eq!(display_width("\u{2764}"), 1);
        assert_eq!(display_width("\u{2764}\u{FE0E}"), 1);
        assert_eq!(display_width("12"), 2);
    }

    #[test]
    fn width_hangul_jamo_syllable() {
        assert_eq!(display_width("\u{1112}\u{1161}\u{11AB}"), 2);
    }

    #[test]
    fn width_invisible() {
        assert_eq!(display_width("a\u{200B}\u{2060}b"), 2);
    }
}
