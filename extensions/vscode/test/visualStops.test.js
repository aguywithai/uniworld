// Run with `npm test`. Expected orders were checked against cursor positions measured in VS Code 1.151.
const test = require('node:test');
const assert = require('node:assert');
const { visualStops, splitParts } = require('../out/visualStops.js');
const core = require('../wasm/uniworld.js');
const stops = (text, lang = 'typescript') => visualStops(core, text, lang);
const range = (a, b) => Array.from({ length: Math.abs(b - a) + 1 }, (_, i) => a + (b > a ? i : -i));

test('left-to-right text is in reading order', () => {
    assert.deepStrictEqual(stops("const a = 'x';"), range(0, 14));
    assert.deepStrictEqual(stops(''), [0]);
});

test('an Arabic string runs right to left inside left-to-right code', () => {
    assert.deepStrictEqual(stops("a: 'سلام',"), [0, 1, 2, 3, 7, 6, 5, 4, 8, 9, 10]);
});

test('two Arabic strings keep their left-to-right order', () => {
    const s = stops("['مرحبا', 'سلام']");
    assert.ok(s.indexOf(4) < s.indexOf(13));
});

test('a line that starts with Arabic is still laid out from the left', () => {
    assert.deepStrictEqual(stops('مرحبا hello', 'plaintext').slice(-6), range(6, 11));
});

test('every position is reachable exactly once', () => {
    for (const t of ["'مرحبا 123 abc عالم!'", "`سلام ${name} عليكم`", '// مرحبا hello عالم', "'👨‍👩‍👧 سلام'", 'a\u200Fب\u202Bx']) {
        const s = stops(t);
        assert.strictEqual(new Set(s).size, s.length);
        assert.ok(s.includes(0) && s.includes(t.length));
    }
});

test('escapes and template expressions split a string', () => {
    assert.deepStrictEqual(splitParts("'ا\\nب'", 'typescript'), [0, 1, 2, 4, 5]);
    assert.deepStrictEqual(splitParts("don't مرحبا", 'typescript'), [0, 6]);
});
