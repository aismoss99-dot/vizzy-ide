# Vizzy IDE

A browser-based workspace for writing Vizzy programs for **Juno: New Origins**, with a visual block editor, a Retro text editor, and English DSL/XML references.

Both editors are standalone HTML files. Download, open in your browser, and start editing—no installation or build tools required.

## Editors

### Visual IDE — `IDE com.html`

Build and edit programs with blocks, import and export DSL/XML, and use the optional AI panel for programming assistance.

### Retro IDE — `codeIDE.html`

Write DSL in a terminal-inspired text editor with XML preview, a mobile editing keyboard, and automatic local draft saving.

## Getting started

1. Download this repository and extract it.
2. Open **`IDE com.html`** for the visual editor or **`codeIDE.html`** for the text editor.
3. Start a program or import an existing file, then export your work when ready.

Core editing works offline. Optional web fonts and AI services require a network connection.

If your browser restricts local-file features, run a local server from the downloaded folder:

```sh
python3 -m http.server 8000
```

Then open the [visual editor](http://localhost:8000/IDE%20com.html) or the [Retro editor](http://localhost:8000/codeIDE.html).

The HTML files can also be hosted on GitHub Pages or another static web host.

## Documentation

- **[dsl.md](dsl.md)** — DSL syntax, expressions, statements, shorthand mappings, block arguments, and examples.
- **[XML.md](XML.md)** — XML structure, block definitions, attribute rules, and import/export behavior.

The references are extracted from the editors and document their supported behavior, including differences between the two editions.

## AI assistance

The visual editor includes adapters for OpenAI Chat Completions, OpenAI Responses, Anthropic Messages, and Gemini `generateContent`. Chat-compatible providers can use the Chat Completions adapter.

Select the protocol, enter your endpoint and model, and use **Test API** before sending a program. Availability depends on the provider, account, model, and browser CORS policy; live provider access has not been verified with real credentials. API requests may incur charges.

Keys stay in memory unless you enable remembering them, which stores them in plaintext browser storage. AI requests go to your configured endpoint and may include the current program when context is enabled. Do not publish API keys or send private code to an untrusted endpoint.

## Saving your work

Retro saves drafts in your browser, including unfinished DSL. Local drafts are not cloud backups and may be lost if browser data is cleared. Export important programs and keep a copy of the original XML before editing.

Review exported programs and test them in the game before relying on their behavior.

## Feedback

Bug reports and suggestions are welcome through repository issues or **aismoss99@Gmail.com**. Please include reproduction steps and remove keys or private data from examples.

## License

[MIT](LICENSE) · Copyright (c) 2026 aismoss99@Gmail.com.

This is an unofficial project and is not affiliated with or endorsed by Jundroo. Game assets, trademarks, and separately licensed third-party materials remain the property of their respective owners.
