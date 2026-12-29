//! UAX #29: Grapheme cluster boundary detection.
//!
//! A grapheme cluster is what a user perceives as a single character
//! (e.g. base + combining marks, emoji with modifiers, Indic conjuncts).
//! Implements the extended grapheme cluster boundary rules (GB1-GB999).

use crate::data::grapheme_break::{gcb, Gcb};
use crate::data::properties::{incb, InCb};

/// Returns the byte offsets of grapheme cluster boundaries in `s`.
///
/// Boundaries are the start of each cluster; the first boundary is always 0.
/// Implements UAX #29 Unicode Text Segmentation (extended grapheme cluster).
#[must_use]
pub fn grapheme_boundaries(s: &str) -> Vec<usize> {
    let mut v = Vec::new();
    let mut it = grapheme_cluster_boundaries(s);
    while let Some(off) = it.next() {
        v.push(off);
    }
    v
}

/// Iterator over grapheme cluster boundaries in a string (UAX #29).
#[derive(Clone)]
pub struct GraphemeClusterBoundaries<'a> {
    s: &'a str,
    /// Next byte offset to consider as a potential boundary (start of a cluster).
    next_byte: usize,
}

impl<'a> GraphemeClusterBoundaries<'a> {
    #[must_use]
    pub const fn new(s: &'a str) -> Self {
        Self { s, next_byte: 0 }
    }
}

impl<'a> Iterator for GraphemeClusterBoundaries<'a> {
    type Item = usize;

    fn next(&mut self) -> Option<Self::Item> {
        let len = self.s.len();
        if self.next_byte > len {
            return None;
        }
        let start = self.next_byte;
        let rest = self.s.get(self.next_byte..)?;
        if rest.is_empty() {
            self.next_byte = len + 1;
            return None; // empty string or past end: no boundary to yield
        }
        let mut prev: Option<Gcb> = None;
        let mut context = Context::default();
        for (byte_off, ch) in rest.char_indices() {
            let next = gcb(ch);
            let next_incb = incb(ch);
            if prev.is_some_and(|p| break_between(p, next, next_incb, &context)) {
                self.next_byte = start + byte_off;
                return Some(start);
            }
            context.advance(next, next_incb);
            prev = Some(next);
        }
        self.next_byte = len + 1;
        Some(start)
    }
}

/// What the rules need to know about the cluster so far, beyond its last character.
#[derive(Default)]
struct Context {
    /// GB11: the cluster ends in Extended_Pictographic Extend*.
    after_pictographic: bool,
    /// GB11: the cluster ends in Extended_Pictographic Extend* ZWJ.
    after_pictographic_zwj: bool,
    /// GB9c: the cluster ends in a consonant and then only InCB Extend or Linker.
    after_consonant: bool,
    /// GB9c: as `after_consonant`, with at least one Linker.
    after_linker: bool,
    /// GB12 and GB13: how many Regional_Indicators end the cluster.
    regional_indicators: usize,
}

impl Context {
    fn advance(&mut self, gcb: Gcb, incb: Option<InCb>) {
        self.after_pictographic_zwj = self.after_pictographic && gcb == Gcb::Zwj;
        self.after_pictographic = gcb == Gcb::ExtendedPictographic
            || (self.after_pictographic && gcb == Gcb::Extend);
        match incb {
            Some(InCb::Consonant) => {
                self.after_consonant = true;
                self.after_linker = false;
            }
            Some(InCb::Linker) => self.after_linker = self.after_consonant,
            Some(InCb::Extend) => {}
            None => {
                self.after_consonant = false;
                self.after_linker = false;
            }
        }
        if gcb == Gcb::RegionalIndicator {
            self.regional_indicators += 1;
        } else {
            self.regional_indicators = 0;
        }
    }
}

/// Returns true if there is a grapheme cluster boundary between prev and next (UAX #29).
fn break_between(prev: Gcb, next: Gcb, next_incb: Option<InCb>, context: &Context) -> bool {
    match (prev, next) {
        // GB3: CR x LF
        (Gcb::Cr, Gcb::Lf) => false,
        // GB4, GB5: break around controls
        (Gcb::Control | Gcb::Cr | Gcb::Lf, _) | (_, Gcb::Control | Gcb::Cr | Gcb::Lf) => true,
        // GB6, GB7, GB8: Hangul syllables
        (Gcb::L, Gcb::L | Gcb::V | Gcb::Lv | Gcb::Lvt)
        | (Gcb::Lv | Gcb::V, Gcb::V | Gcb::T)
        | (Gcb::Lvt | Gcb::T, Gcb::T) => false,
        // GB9, GB9a: x (Extend | ZWJ | SpacingMark)
        (_, Gcb::Extend | Gcb::Zwj | Gcb::SpacingMark) => false,
        // GB9b: Prepend x
        (Gcb::Prepend, _) => false,
        // GB9c: Consonant [Extend Linker]* Linker [Extend Linker]* x Consonant
        _ if context.after_linker && next_incb == Some(InCb::Consonant) => false,
        // GB11: Extended_Pictographic Extend* ZWJ x Extended_Pictographic
        (Gcb::Zwj, Gcb::ExtendedPictographic) => !context.after_pictographic_zwj,
        // GB12, GB13: Regional_Indicators pair up
        (Gcb::RegionalIndicator, Gcb::RegionalIndicator) => context.regional_indicators % 2 == 0,
        // GB999: any / any
        _ => true,
    }
}

/// Returns an iterator over grapheme cluster start byte offsets.
#[must_use]
pub const fn grapheme_cluster_boundaries(s: &str) -> GraphemeClusterBoundaries<'_> {
    GraphemeClusterBoundaries::new(s)
}
