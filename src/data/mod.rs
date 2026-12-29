//! Unicode property tables and dictionary data.
//!
//! Every `.rs` table here is generated from the Unicode Character Database by the
//! scripts in `_development/scripts/`. The dictionaries come from ICU.

pub mod bidi_class;
pub mod casemap;
pub mod grapheme_break;
pub mod line_break;
pub mod normalization;
pub mod properties;
pub mod sentence_break;
pub mod word_break;

/// Finds the value whose range holds `cp` in a sorted range table.
fn lookup<T: Copy>(table: &[(u32, u32, T)], cp: u32) -> Option<T> {
    let i = table.partition_point(|&(_, end, _)| end < cp);
    table.get(i).filter(|&&(start, _, _)| start <= cp).map(|&(_, _, value)| value)
}

/// Returns true if one of the ranges in a sorted range table holds `cp`.
fn contains(table: &[(u32, u32)], cp: u32) -> bool {
    let i = table.partition_point(|&(_, end)| end < cp);
    table.get(i).is_some_and(|&(start, _)| start <= cp)
}
