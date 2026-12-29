#!/usr/bin/env bash
# Build the npm package into pkg/: one build for browsers and bundlers, one for Node.
# Needs: wasm32-unknown-unknown target, and wasm-bindgen-cli matching Cargo.lock's wasm-bindgen.
set -euo pipefail
cd "$(dirname "$0")/../.."

cargo build --release --target wasm32-unknown-unknown --features wasm
WASM=target/wasm32-unknown-unknown/release/uniworld.wasm
rm -rf pkg
wasm-bindgen "$WASM" --out-dir pkg --target web --typescript
wasm-bindgen "$WASM" --out-dir pkg/node --target nodejs --no-typescript
echo '{ "type": "commonjs" }' > pkg/node/package.json

VERSION=$(grep '^version = ' Cargo.toml | head -1 | sed 's/.*"\(.*\)".*/\1/')
export VERSION
node <<'NODE'
const fs = require('fs');
const names = Object.keys(require('./pkg/node/uniworld.js')).filter(n => !n.startsWith('__'));
// Node loads the module at import time, so init() has nothing left to do there.
fs.writeFileSync('pkg/node/index.mjs',
    `import core from './uniworld.js';\nexport default async function init() { return core; }\n` +
    `export const {\n${names.map(n => `    ${n},\n`).join('')}} = core;\n`);
fs.writeFileSync('pkg/package.json', JSON.stringify({
    name: 'uniworld',
    version: process.env.VERSION,
    description: 'Correct Unicode text handling for every script: bidi, line breaking, segmentation, normalization',
    keywords: ['unicode', 'bidi', 'grapheme', 'segmentation', 'line-breaking', 'normalization', 'display-width'],
    homepage: 'https://aguywithai.world/opensource/uniworld/',
    license: 'MIT AND Unicode-3.0',
    repository: { type: 'git', url: 'git+https://github.com/aguywithai/uniworld.git' },
    type: 'module',
    main: 'node/uniworld.js',
    module: 'uniworld.js',
    types: 'uniworld.d.ts',
    exports: {
        '.': {
            types: './uniworld.d.ts',
            node: { import: './node/index.mjs', require: './node/uniworld.js' },
            default: './uniworld.js',
        },
        './uniworld_bg.wasm': './uniworld_bg.wasm',
    },
    sideEffects: false,
}, null, 2) + '\n');
NODE
cp LICENSE LICENSE-UNICODE.txt README.md pkg/
