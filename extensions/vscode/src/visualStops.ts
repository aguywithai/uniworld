// Screen order of the cursor positions on one editor line.
//
// VS Code does not lay a line out as a single bidirectional paragraph:
//   - the line is always left-to-right, even if it starts with Arabic/Hebrew;
//   - every syntax token that contains right-to-left text is isolated, so
//     two Arabic strings on one line keep their left-to-right order.
// Extensions cannot read the tokens, so `splitParts` approximates them:
// string contents, comments and words are separate parts.
//
// Kept free of `vscode` imports so it can be tested with plain Node.

export interface BidiCore {
    bidi_levels(text: string): Uint8Array;
    bidi_reorder(text: string): Uint32Array;
    grapheme_boundaries(text: string): Uint32Array;
}

const RTL = /[\u0590-\u08FF\uFB1D-\uFDFF\uFE70-\uFEFC\u200F\u202B\u202E\u2067\u{10800}-\u{10FFF}\u{1E800}-\u{1EFFF}]/u;
const LRM = '\u200E';
const PROSE = new Set(['plaintext', 'markdown', 'log', 'git-commit', 'scminput', 'latex', 'restructuredtext']);
const HASH_COMMENT = new Set(['python', 'shellscript', 'ruby', 'perl', 'r', 'yaml', 'dockerfile', 'makefile', 'powershell', 'toml', 'julia', 'elixir', 'coffeescript', 'ini', 'properties']);
const DASH_COMMENT = new Set(['sql', 'lua', 'haskell']);

interface Cell { left: number; right: number; rtl: boolean; }

export function hasRtl(text: string): boolean {
    return RTL.test(text);
}

/** Start offsets (UTF-16) of the parts VS Code is expected to isolate. Always begins with 0. */
export function splitParts(text: string, languageId: string): number[] {
    const starts = new Set<number>([0]);
    const add = (i: number) => { if (i < text.length) { starts.add(i); } };
    const indent = text.length - text.trimStart().length;
    add(indent);
    if (PROSE.has(languageId)) {
        return [...starts];
    }

    const word = /[\p{L}\p{M}\p{N}_$]+/uy;
    let i = indent;
    let quote = '';
    while (i < text.length) {
        const c = text[i];
        if (quote) {
            if (c === '\\' && i + 1 < text.length) {
                add(i);
                i += 2;
                add(i);
            } else if (quote === '`' && text.startsWith('${', i)) {
                const end = text.indexOf('}', i);
                add(i);
                i = end < 0 ? text.length : end + 1;
                add(i);
            } else if (c === quote) {
                add(i);
                i++;
                add(i);
                quote = '';
            } else {
                i++;
            }
            continue;
        }
        const comment =
            (text.startsWith('//', i) && !HASH_COMMENT.has(languageId)) ||
            text.startsWith('/*', i) ||
            (c === '#' && HASH_COMMENT.has(languageId)) ||
            (text.startsWith('--', i) && DASH_COMMENT.has(languageId));
        if (comment) {
            // The marker and the comment text have the same colour, so they form one part.
            add(i);
            const close = text.startsWith('/*', i) ? text.indexOf('*/', i + 2) : -1;
            if (close < 0) {
                break;
            }
            i = close + 2;
            add(i);
            continue;
        }
        // An apostrophe without a partner (Rust lifetimes, contractions) is not a string.
        if ((c === '"' || c === '`' || (c === "'" && text.indexOf("'", i + 1) > 0))) {
            quote = c;
            add(i);
            i++;
            add(i);
            continue;
        }
        word.lastIndex = i;
        const m = word.exec(text);
        if (m) {
            if (hasRtl(m[0])) {
                add(i);
                add(i + m[0].length);
            }
            i += m[0].length;
        } else {
            i++;
        }
    }
    return [...starts].sort((a, b) => a - b);
}

/**
 * Cursor positions (UTF-16 offsets) from screen left to screen right.
 *
 * Every grapheme boundary appears exactly once. Where the first and last
 * position of an Arabic run share a screen place with a neighbour, both stay in the list:
 * dropping one would make it unreachable with the arrow keys.
 */
export function visualStops(core: BidiCore, text: string, languageId: string): number[] {
    const utf8 = Buffer.from(text, 'utf8');
    const bounds: number[] = [];
    let prevByte = 0;
    let chars = 0;
    for (const b of [0, ...core.grapheme_boundaries(text), utf8.length]) {
        if (b > prevByte) {
            chars += utf8.toString('utf8', prevByte, b).length;
            prevByte = b;
        } else if (bounds.length) {
            continue;
        }
        bounds.push(chars);
    }
    if (!hasRtl(text)) {
        return bounds;
    }

    // Left and right screen edge of each code point (keyed by UTF-16 offset), and its direction.
    const cells = new Map<number, Cell>();
    const partStarts = splitParts(text, languageId);
    const isPartStart = new Set(partStarts);
    let base = 0;
    partStarts.forEach((start, n) => {
        const part = text.slice(start, partStarts[n + 1] ?? text.length);
        const offsets: number[] = [];
        for (let i = start; i < start + part.length; i += text.codePointAt(i)! > 0xffff ? 2 : 1) {
            offsets.push(i);
        }
        if (hasRtl(part)) {
            // A leading LRM gives the part VS Code's left-to-right base direction.
            const levels = core.bidi_levels(LRM + part);
            let col = base;
            for (const logical of core.bidi_reorder(LRM + part)) {
                if (logical > 0) {
                    cells.set(offsets[logical - 1], { left: col, right: col + 1, rtl: levels[logical] % 2 === 1 });
                    col++;
                }
            }
        } else {
            offsets.forEach((o, k) => cells.set(o, { left: base + k, right: base + k + 1, rtl: false }));
        }
        base += offsets.length;
    });

    // One cell per grapheme cluster. Invisible direction marks have no cell of their own.
    const clusters: Cell[] = [];
    for (let k = 0; k + 1 < bounds.length; k++) {
        let cell: Cell | undefined;
        for (let i = bounds[k]; i < bounds[k + 1]; i++) {
            const c = cells.get(i);
            if (c) {
                cell = cell
                    ? { left: Math.min(cell.left, c.left), right: Math.max(cell.right, c.right), rtl: cell.rtl }
                    : c;
            }
        }
        if (!cell) {
            const p = clusters[k - 1];
            const edge = p ? (p.rtl ? p.left : p.right) : 0;
            cell = { left: edge, right: edge, rtl: p ? p.rtl : false };
        }
        clusters.push(cell);
    }

    // Where VS Code draws the cursor: at the start of a part, on the near edge of the character
    // after it; elsewhere on the far edge of the character before it. Where the direction
    // changes inside a part those two edges differ, and VS Code uses the leftmost one.
    const x = bounds.map((offset, k) => {
        const before = clusters[k - 1];
        const after = clusters[k];
        const near = after && (after.rtl ? after.right : after.left);
        const far = before && (before.rtl ? before.left : before.right);
        if (after && (!before || isPartStart.has(offset))) {
            return near;
        }
        return after ? Math.min(far, near) : far;
    });
    return bounds
        .map((offset, k) => ({ offset, x: x[k] }))
        .sort((a, b) => a.x - b.x || a.offset - b.offset)
        .map(s => s.offset);
}
