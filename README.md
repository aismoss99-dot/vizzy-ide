# Vizzy IDE

Two standalone browser editors and English DSL/XML references for **Vizzy in Juno: New Origins**.

This repository contains the **V7.4 single-file editions**. Each editor includes its own application JavaScript and CSS: there is no build step, package installation, or separate assets directory to manage.

This is an unofficial project. It is not affiliated with or endorsed by Jundroo.

## Repository contents

| File | Purpose |
| --- | --- |
| [IDE com.html](IDE%20com.html) | Visual block IDE for building programs and importing/exporting Vizzy DSL and XML. |
| [codeIDE.html](codeIDE.html) | Retro text IDE for editing DSL with XML preview/export, a mobile editing keyboard, and local draft persistence. |
| [dsl.md](dsl.md) | English DSL rules, shorthand maps, complete block argument/body contracts, and preservation metadata. |
| [XML.md](XML.md) | English XML structure, matching and serialization rules, complete raw block definitions, and preservation limits. |
| [LICENSE](LICENSE) | MIT license for this software and its accompanying documentation. |

The two rule documents cover **389 block definitions per editor** and explicitly retain the **six definition records that differ between the visual and Retro editions**. They describe the actual editor implementation rather than an independently invented grammar or an official game schema.

## Quick start

1. Download or clone the repository.
2. Open `IDE com.html` for the visual editor, or `codeIDE.html` for the Retro text editor.
3. Import an existing program or start editing, then export your work as needed.

Core editing works without a network connection. Optional remote fonts fall back to local fonts when unavailable. AI requests, when explicitly used in the visual editor, require a reachable API endpoint.

Some browsers restrict storage, clipboard access, downloads, or API requests when a page is opened with a `file://` URL. If you encounter those restrictions, serve the folder locally instead:

```sh
python3 -m http.server 8000
```

Then open:

- Visual editor: `http://localhost:8000/IDE%20com.html`
- Retro editor: `http://localhost:8000/codeIDE.html`

Use a modern browser. Development checks were performed in Chromium; identical behavior across all browsers, mobile keyboards, and embedded browser environments is not guaranteed.

## Static hosting

The HTML files can be hosted directly on GitHub Pages or another static web host. No server-side application is required for the editors themselves.

Keep the filenames and relative Markdown links consistent. In this repository, the XML reference is named **`XML.md`** with uppercase `XML`; case matters on many hosts. Because there is no `index.html`, link directly to the desired editor rather than assuming the site root will open one automatically.

The repository intentionally contains the standalone editors and references, not the separate multi-file distribution or Skill/CLI package.

## Main features

### Visual editor

- Visual block editing with the existing editor layout.
- DSL and XML import/export.
- Instruction-versus-expression placement guards.
- Position and source-metadata preservation for supported structures.
- An optional AI panel with explicit API protocol selection, test requests, timeout, cancellation, and configurable request settings.

### Retro text editor

- Text-first DSL editing with XML preview/export.
- Desktop keyboard and mouse support.
- A mobile editing keyboard and adjustable keyboard sizing.
- Automatic local saving of raw DSL, including unfinished or syntactically invalid drafts.
- Local draft controls for saving, loading, recovering a previous draft, downloading, and clearing stored drafts.

Retro remains a text IDE. It does not include the visual editor's block interface or AI panel.

## DSL and XML references

Start with [dsl.md](dsl.md) for language syntax and examples. Use [XML.md](XML.md) for XML node shapes, attribute discriminators, ordered children, and import/export behavior.

Important boundaries:

- Stable block IDs identify operations; labels and source styles are not interchangeable semantic identities.
- Multiple Events in one `Instructions` stack and nonempty eventless stacks are supported. An empty top-level stack is different and can block export.
- Preservation is semantic/attribute-oriented, **not byte-for-byte XML preservation**. IDs, whitespace, entity spelling, attribute order, and ordinary numeric formatting may normalize.
- Preserve generated `_xml7`, `_thread`, and reserved program metadata when source fidelity matters. Removing apparently redundant metadata may discard source information.
- Source styles may be retained for compatibility; there is no arbitrary-style editing feature.
- Type hints are advisory, not a new static type system or an automatic conversion mechanism.
- A vector/tuple icon does not establish a fixed number of components. MFD color is documented as user-confirmed three-component RGB, without asserting a numeric range or extending that conclusion to every color API.

The documents distinguish the two editors' definition differences instead of silently merging them. In particular, do not assume that every XML shape emitted by one flavor is interchangeable with the other flavor's representation.

## Optional AI integration

The **visual editor only** supports four explicit, non-streaming text API protocols:

- OpenAI Chat Completions, including services that expose a compatible Chat endpoint.
- OpenAI Responses.
- Anthropic Messages.
- Gemini native `generateContent`.

Choose the actual protocol, enter the **full operation endpoint**, and use a model ID available to your account. Endpoint compatibility does not imply that every provider or model accepts identical parameters. Advanced settings support request headers, body fields/templates, token-field choices, and response text paths.

Use the API test button before sending program context. The test sends a small prompt without the current program, but it may still incur provider charges. A successful test means that one request returned text; it does not establish that generated DSL is correct.

**Live provider access has not been verified using real service credentials.** Protocol handling was tested with mocked requests and responses. Your account permissions, model availability, quota, regional restrictions, gateway behavior, and browser CORS policy must be checked in your own environment.

A static page cannot bypass provider CORS. If direct browser requests are not supported, use your own trusted, appropriately secured backend proxy. This repository does not supply a proxy service. Cancellation or timeout stops the browser's wait; it does not guarantee that provider computation or billing stops.

## Privacy, keys, and local drafts

- Ordinary editing does not upload your program. The editors do not include a bundled cloud-sync backend.
- In the visual editor, an explicit AI request sends data to the endpoint you configure. Normal requests can include the current DSL/XML when program context is enabled; inspect that setting before sending.
- New API keys are memory-only by default. Opting into remembering a key stores it in **plaintext browser localStorage**. Previously remembered settings may be migrated with their remembered state intact. Use the key controls to stop remembering or clear stored keys.
- Do not hard-code secrets into HTML, saved header/body templates, public repositories, screenshots, or bug reports. Saved configuration is not a secret vault.
- Retro local persistence stores the raw draft rather than substituting the last successfully compiled XML. Cross-tab conflicts pause automatic overwriting.
- Browser drafts are **not backups or cloud synchronization**. Storage may be cleared, denied, or exhausted. Moving files or changing the origin/directory can change which drafts are accessible. Download important work separately.
- Optional Google Fonts resources may make external requests. Offline fallback fonts are available; no font binaries are bundled.

## Validation and limitations

Release checks included:

- 346 existing editor regression checks rerun against the standalone editions.
- Canonical default-shape DSL/XML round trips for all 389 definitions in each flavor.
- 55 mocked API transport checks and 18 standalone API browser checks.
- Offline loading and raw invalid/empty Retro draft restoration checks.
- Comparison confirming that each flavor's first eleven kernel files remained byte-identical to V7.3 before standalone inlining.

These are release-validation results, not a claim of exhaustive coverage. The test harness and full release reports are not included in this minimal repository.

No game-runtime or flight-behavior validation is claimed. Chromium mobile viewport tests are not exhaustive real-device tests. Default-shape round trips do not prove arbitrary XML byte identity or complete support for every two-component vector editing path. Keep original source files and test exported programs in the game before relying on them.

## Reporting issues

Open a repository issue, if available, or contact **aismoss99@Gmail.com**.

For a useful report, include the editor filename, browser/version, desktop or mobile environment, whether the page used `file://` or HTTP(S), reproduction steps, and a minimal non-sensitive DSL/XML example. Remove API keys, authorization headers, private program data, and other secrets before sharing logs or screenshots.

## License and acknowledgments

Copyright (c) 2026 aismoss99@Gmail.com.

This software and its accompanying documentation are released under the **MIT License**. See [LICENSE](LICENSE) for the full terms. Keep the copyright and permission notice when redistributing copies or substantial portions.

The license does not grant rights to the Juno: New Origins game, Jundroo trademarks, or third-party materials beyond the rights held by their respective owners. Any separately licensed third-party materials remain subject to their own applicable terms.

The editors are provided **as is**, without warranty. You are responsible for reviewing generated programs and for your use of any external API service.
