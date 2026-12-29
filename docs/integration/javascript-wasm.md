# JavaScript / WebAssembly integration

This guide shows how to use UniWorld from JavaScript via WebAssembly.

## 1. Install

```bash
npm install uniworld
```

The same import works in Node, in bundlers such as Vite and webpack, and directly in a browser.
`require("uniworld")` also works in Node. To build the package from source, run
`bash _development/scripts/build_npm.sh`, which writes it to `pkg/`.

## 2. Use it

Example (ES module):

```js
import init, {
  grapheme_boundaries,
  normalize_nfc,
  display_width,
} from "uniworld";

async function main() {
  await init(); // loads the WASM file in a browser; does nothing in Node

  const text = "Hello, \u4e16\u754c \ud83d\udc4b";

  const g = grapheme_boundaries(text);
  console.log("grapheme breaks (UTF-8 byte offsets):", g);

  const nfc = normalize_nfc(text);
  console.log("NFC:", nfc);

  const w = display_width(text);
  console.log("display width:", w);
}

main();
```

## 3. API surface

The WASM module exposes a subset of the Rust APIs:

- Segmentation: `grapheme_boundaries`, `word_boundaries`, `word_boundaries_with_dictionary`, `sentence_boundaries`
- Normalization: `normalize_nfc`, `normalize_nfd`, `normalize_nfkc`, `normalize_nfkd`
- Case mapping: `to_lowercase`, `to_uppercase`, `to_titlecase`, `case_fold`
- Width and truncation: `display_width`, `truncate_graphemes`, `truncate_display_width`
- Cursor: `move_right`, `move_left`

The package includes TypeScript definitions with the exact signatures.

## More information

- **[Project website](https://aguywithai.world/opensource/uniworld/)** -- Full project documentation and ecosystem
- **[UniWorld on npm](https://www.npmjs.com/package/uniworld)** -- Package page
- **[GitHub repository](https://github.com/aguywithai/uniworld)** -- Source code, issues, conformance tests
- **[Other integration guides](README.md)** -- Python, C, Go
- **[VS Code extension](../../extensions/vscode/README.md)** -- UniWorld in your editor (also uses WASM)
- **[PowerShell module](../../extensions/powershell/README.md)** -- UniWorld in your terminal
- **[Unicode Showcase](../UniWorld_Unicode_Showcase_TEST_OUTPUT.md)** -- Multi-script stress test