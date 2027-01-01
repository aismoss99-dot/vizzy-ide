# Vizzy XML Rules

## 1. Scope and source of truth

This English-only reference extracts the XML rules actually used by the V7.6 Block IDE and Retro text IDE. It describes the existing parser, serializer, V7 compatibility/preservation layer, IDE admission/export guards, and the complete definition catalogs. It is not an official game XSD. V7.6 changes DSL representation safety, not the XML engine or block definitions.

Each flavor has 401 stable block definitions. The Block IDE is the baseline catalog below; six differing Retro definition records are reproduced separately. Do not assume that a matching display name implies the same XML shape. In particular, the screen-size expression differs between flavors.

For DSL syntax, aliases, generic-node argument order, and the DSL representation of preservation metadata, see [dsl.md](dsl.md).

The supported guarantee is preservation of represented semantic identities and source attributes where implemented, not byte-identical XML. IDs, whitespace, empty-element spelling, entity spelling, attribute order, and ordinary numeric lexical forms may normalize. Successful editor import/export is not game-runtime validation.

## 2. XML syntax boundary

The effective V7 tokenizer is a strict browser `DOMParser` pass, even though an older source section is labeled a tolerant scanner. Later wrappers replace that older behavior. Read the effective wrapped functions, not only the first function declaration or its comments.

- The document must be well-formed XML and have a `Program` root recognized by the implementation.
- DOCTYPE input is rejected. The editor does not provide a DTD/external-entity import path.
- Non-whitespace text and CDATA inside represented elements are rejected. XML values belong in attributes or supported child elements, not mixed character content.
- Whitespace-only text is not part of the internal element tree.
- XML comments and processing instructions are not preserved as arbitrary source text. A Vizzy comment instruction is a real defined element, not an XML comment.
- Element names and semantic attribute values are case-sensitive. Do not assume namespace-prefixed names are equivalent to the unprefixed names in the catalog.
- Unknown ordinary elements, unrecognized semantic discriminators, missing required value children, and extra unrepresentable children stop import instead of being silently skipped/defaulted by the old tolerant parser.
- An imported list's retained `Items` tree is a special preservation path; see Section 5. It is not a general permission for unknown executable nodes.

On output, attributes are escaped for `&`, `<`, `>`, and double quotes. Attribute newline, carriage return, and tab are written as `&#10;`, `&#13;`, and `&#9;`. Preserved attribute names must match the implementation's accepted name pattern: `^[A-Za-z_][\w.:-]*$`.

## 3. Program document structure

Canonical shape:

```text
Program
  Variables?                 at most one
    Variable*
      Items?                 list initialization tree
  Instructions*              top-level instruction stacks
    Event / instruction / preserved expression nodes
  Expressions?               at most one
    expression nodes
```

The serializer normally emits children in this order: `Variables`, each top-level `Instructions`, then `Expressions`. Import recognizes those containers by name; original ordering between different container kinds is not promised to survive.

- Direct `Program` children other than `Variables`, `Instructions`, and `Expressions` are rejected.
- More than one `Variables` or more than one `Expressions` container is rejected rather than merged.
- Missing `Variables` or missing top-level `Instructions` can be reported as container warnings, not automatically treated as malformed XML.
- An entirely empty top-level `Instructions` is a hard structural export error. Zero top-level stacks is distinct from one empty stack.
- Missing empty `Variables`/`Expressions` containers can be preserved as absent. Newly generated programs normally include their empty containers.

### 3.1 Program attributes

| Attribute | Implemented meaning |
|---|---|
| `name` | Program name; XML-escaped on output |
| `requiresMfd` | Imported as true only for the exact string `true`; an explicit `false` has a preservation flag |
| `pos` | If present, retained as an extra root attribute rather than interpreted as a fixed coordinate format |
| Other source attributes | Retained in the program preservation metadata where supported |

An absent name gets the XML parser's recovered-name default. A snapshot records that the name was absent; output omits it while the current name remains unchanged. An explicitly empty name is not the same as an absent name.

The serializer normally omits false `requiresMfd`. The preservation flag restores an originally explicit `requiresMfd="false"`. Do not assume arbitrary non-Boolean strings in this semantic attribute are preserved as equivalent values.

## 4. Variables: declarations versus reference expressions

`Variable` has two different roles. Its location and attributes matter.

### 4.1 Declaration inside `Variables`

```xml
<Variables>
  <Variable name="altitude" number="0" />
  <Variable name="message" text="hello" />
  <Variable name="ready" bool="true" />
  <Variable name="history"><Items /></Variable>
</Variables>
```

The parser determines declaration kind in this order:

1. An `Items` child makes it a list.
2. Otherwise, `text` makes it text.
3. Otherwise, `bool` makes it Boolean.
4. Otherwise, it is numeric and reads `number`, with the existing defaulting behavior.

Use one intended initializer shape. The parser's priority is not a promise that conflicting initializer attributes are a supported game schema. Ordinary numeric declaration values are converted through JavaScript `Number`; arbitrary numeric lexical spelling is not retained. Boolean values are recognized by the exact string `true`.

Only `Variable` children are accepted inside `Variables`. A declaration may not contain multiple `Items` containers or other direct child element types. Missing declaration names and missing numeric initializers can acquire existing defaults; do not describe this as preservation of every omission on every declaration field.

Extra declaration attributes, including `pos`, have a preservation path. The standard declaration fields `name`, `number`, `text`, and `bool` have their own model handling and are not a universal opaque attribute bag.

### 4.2 Variable reference inside an expression slot

```xml
<Variable list="false" local="false" variableName="altitude" />
```

- `variableName` names the referenced variable.
- `list` distinguishes scalar/list reference identities.
- `local` distinguishes global/local identities.
- The four corresponding stable IDs are `var.ref`, `var.ref.local`, `var.ref.list`, and `var.ref.list.local`.
- These are expression nodes, not declarations. Do not substitute `name` for `variableName` or move a declaration into an expression slot.
- Fixed/default attribute details differ slightly between Block and Retro; consult the exact catalog and flavor overrides.

### 4.3 Craft-name lookup wrapper

A name-shaped craft reference may serialize as:

```xml
<CraftProperty property="Craft.NameToID" style="craft-id">
  <Constant text="craftName" />
</CraftProperty>
```

A craft-reference-shaped slot may instead hold another recognized expression, including a numeric expression. This wrapper is a convenience shape, not the only allowed expression shape.

## 5. List `Items` preservation

For a newly generated list declaration, the base serializer emits `<Items />`. Imported list initializer trees can be retained in variable metadata and reinserted during export.

The preserved tree uses `{tag, attrs, children}`. It retains element structure and attributes rather than converting all list values into an editable DSL literal. While that tree exists for a list variable, it remains authoritative during export; modifying only the displayed/list initializer value does not necessarily rewrite it.

The import wrapper recursively rejects `Instructions` and recognized instruction/Event definitions within an initializer. It does not implement a complete independent schema validator for every possible child of an opaque retained `Items` tree. Some unrecognized tree elements can therefore be retained there even though an unrecognized executable expression would be rejected in an ordinary expression slot. That behavior is a preservation implementation detail, not proof that such values are understood by the editor or accepted by the game.

The DSL's top-level `[]` restriction does not mean imported XML list items are discarded. Conversely, an opaque retained list tree is not evidence that arbitrary nested nonempty DSL list literals are supported.

## 6. Top-level and nested `Instructions`

Each top-level `Instructions` corresponds to one thread. Source attributes on the container, including missing/empty versus present `pos`, are retained separately from child Event positions.

- Multiple Event nodes in one stack are allowed.
- Nonempty stacks without an Event are allowed.
- Do not require an Event to be unique or synthesize an Event into an eventless source stack.
- Empty top-level stacks block final export.
- Expressions imported inside an instruction stack are preserved with a warning where the implementation supports them. This is different from placing an instruction in an expression slot, which is rejected.

A definition's `body` slot consumes an `Instructions` child at that exact position. An omitted body container means an empty body and consumes no child. Empty nested bodies are legal. Normally the serializer omits an empty nested `Instructions`, but an explicitly present source empty body can be preserved using body metadata.

For example, a loop has value children followed by a nested body according to its definition. Do not flatten body instructions into sibling value arguments or invent an extra body container for a non-body slot.

## 7. Definition matching and semantic identity

The stable ID is an internal DSL/editor identity. It is not normally written as an XML attribute. The XML parser selects a definition from the tag's candidates.

### 7.1 Primary matching

The original matcher considers:

1. Exact element tag.
2. Requested node kind, if any; instruction-kind requests also allow Events.
3. The definition's default `style`, when the original exact match requires it.
4. The definition's `op`, where present.
5. Fixed attributes declared by the definition.
6. For `Constant`, the presence of the relevant literal attribute.

Fixed-attribute matches contribute to a score. The first candidate with the best score wins; declaration order can therefore matter. Do not build a separate matcher that ignores all discriminators or assumes tag alone is enough.

### 7.2 V7 compatibility fallback

If the original matcher fails, the installed compatibility matcher retries while disregarding style as a semantic discriminator. It still checks tag, requested kind, operation, fixed attributes, and Constant literal identity.

Compatibility details include:

- A missing fixed attribute whose expected value is the string `false` may match as false.
- `gte` may match a definition whose operation is `ge`, and `lte` one whose operation is `le`.
- A legacy `function="ceil"` can match the fixed `ceiling` function.
- Highest score and definition order still resolve candidates.

Source spellings/omissions that differ from generated defaults may be retained by preservation metadata. This fallback is not arbitrary-function support and does not make `style` an editor-controlled feature. Imported styles do not redefine stable semantic identity. Truly ambiguous or unrecognized discriminator combinations are not universally recoverable.

## 8. Node attributes and ordered children

Each catalog entry contains:

| Field | Meaning |
|---|---|
| `id` | Stable editor/DSL identity |
| `tag` | XML element name |
| `kind` | `event`, `instr`, or `expr` |
| `attrs` | Declared XML attributes, with fixed values, defaults, and option data |
| `op` | Operation discriminator, if separately declared |
| `style` | Generated default presentation style, or null/absent |
| `hasId` | Whether the base node serializer emits a numbered `id` |
| `slots` | Ordered child contract, including body slots |
| `variadicSlot` | Variable-length child tail, where present |
| `trailingBlank` | Whether a trailing blank text Constant is required by the operation |

Do not interpret an option label key as its XML value. Option pairs contain the actual serialized value and a label key; the English label dictionary is included below for lookup.

### 8.1 Child-slot kinds

| Slot | XML handling |
|---|---|
| `e` | One recognized expression child |
| `t`, `n`, `b`, `v` | A literal-shaped slot that may hold an actual typed Constant or a recognized expression |
| `varref` | Usually a Variable reference expression; other recognized expressions are possible |
| `craftid` | Usually a craft name-to-ID wrapper; other recognized expressions are possible |
| `body` | A nested `Instructions` container, or omission for an empty body |

Non-body children consume one child in order. Body slots only consume a child if it is `Instructions`. Variadic children follow fixed slots. Extra children on nonvariadic nodes are rejected as unrepresentable.

The IDE's admission guard rejects instruction/Event nodes in any expression argument, including literal-shaped, reference-shaped, and variadic positions. It also rejects instruction/Event nodes under top-level `Expressions`. This is a structural rule, not a general numeric/text/Boolean type checker.

### 8.2 DSL conversion boundary

Literal-shaped XML slots are not restricted to the constants accepted by a particular DSL shorthand. A planet-name slot may contain a recognized expression such as the current planet property. Its dynamic DSL representation is `%planet.mass(cp.pname)`, not the string-only `Planet.mass "name"` shorthand.

V7.6 preserves dynamic arguments through generic DSL output instead of replacing them with constants or emitting an unreadable shorthand. This also applies to dynamic activation-group/log flags, broadcast channels, comments, dialog text, and other literal-shaped arguments. Reference flags and vector-construction identities remain significant; do not cast them just to fit a shorthand.

XML-only import/export and XML-to-DSL-to-XML are distinct paths. Verification of the first does not certify the second, and comparison of catalog records does not test either executable behavior. Cross-format tests should compare represented structure and attributes after normalizing only permitted differences such as generated IDs and formatting. Unknown game-runtime behavior is not resolved by a successful conversion.

### 8.3 Missing values and placeholders

The base serializer can emit default Constants and `<!-- EMPTY SLOT -->` comments for unresolved editor slots. This is draft/default behavior, not a guarantee that an incomplete program is meaningful or game-valid. Import does not silently manufacture missing required child values when doing so would lose source information; the V7 wrapper turns the older parser's replacement/default/skip diagnostics into an import failure.

## 9. Constants, Boolean presentation, and vectors

Representative Constant forms:

```xml
<Constant number="42" />
<Constant text="hello" />
<Constant style="true" bool="true" />
<Constant vector="(1, 2, 3)" />
```

Use the actual stored literal attribute to identify its storage type. A text attribute containing `123` or `#ff8800` remains text. A slot's default shape does not automatically cast the supplied value.

A literal can remain a full explicit node instead of being collapsed into a small editor value when collapsing would lose position or source metadata. Some text-shaped slot definitions add `xmlAttrs` such as replacement-related attributes when a text literal is emitted through that convenience path; retain those slot flags rather than applying them to all Constants. If collapsing an imported Constant would invent slot-specific attributes that were absent in the source, V7.6 retains an explicit Constant node instead.

Boolean style presence is source-sensitive. Explicit source style, including an empty or nondefault value, can be retained; an absent style can remain absent. Newly created Boolean nodes/literal slots have context-specific style defaults in the serializer. Do not normalize every Boolean to a universally required `style="true"` or `style="false"` regardless of source and parent.

`Constant vector="..."` and the vector-construction expression are different definitions. The existing literal-widget parser/folding helper expects three comma-separated values; two-component values must not be assumed safe through every compact editing path. V7.6 retains a full explicit Constant node when its source vector string cannot be represented by the three-number compact widget, rather than substituting zero components. This includes two-component and unparsed source strings; preserving a source string does not validate its game-runtime meaning. Manual compact-widget editing still has its own three-component limits.

The vector/tuple icon does not establish dimensionality. PID pitch/roll values are user-confirmed three-component; MFD color is user-confirmed RGB with three components. No numeric color range is asserted. Color is a usage hint, not a fifth Constant storage attribute. Other color APIs do not automatically inherit MFD's confirmed dimensionality.

## 10. Variadic string operations and stop sentinels

Definitions with `variadicSlot` consume the remaining expression children after fixed slots. A definition with `trailingBlank` expects a final empty text Constant:

```xml
<Constant text="" />
```

That final Constant is a terminator, not an ordinary user argument. A missing required terminator triggers the compatibility wrapper's no-loss import boundary rather than silently accepting an auto-added source change. Extra attributes on an existing terminator are retained in sentinel metadata. A terminator with child elements is rejected.

DSL `j`/`f` shorthand also uses an empty-string stop marker. The generic DSL form is necessary when an actual empty-string argument would otherwise be confused with that marker.

## 11. IDs, positions, and generated output

### 11.1 IDs

Before serializing a program, `renumberIds` walks top-level threads and their nested instruction bodies in traversal order. Nodes with `hasId` receive sequential IDs starting at zero. Expressions normally have no numbered ID.

Imported instruction IDs are not a stable external identity and are not preserved verbatim. Do not compare round trips by numeric ID equality.

### 11.2 Positions

`pos` is preserved as an opaque source string, with absence distinct from an empty string. Preservation paths exist for represented nodes, explicit constants, Program, Variables/Variable/Items-related retained trees, top-level and nested Instructions, and Expressions containers as implemented.

Event position and thread-container position are separate attributes on separate elements. In DSL, they correspond to header `pos` and `_thread`, respectively.

### 11.3 Formatting

The base output begins with `<?xml version="1.0" encoding="utf-8"?>`. It emits default attributes from the chosen definition, serializes children in slot order, and normally omits empty nested bodies. When program/variable metadata requires a DOM postpass, `XMLSerializer` can normalize formatting further.

Attribute order, quote/entity spelling, indentation, self-closing versus expanded empty elements, and the original placement of XML comments are not preservation guarantees.

## 12. Preservation metadata and restoration order

Metadata is internal editor state, not a new required XML namespace or a new block type. DSL carries it through `_xml7`, `_thread`, and the reserved program comment.

### 12.1 Per-node metadata

- `attrs`: Extra/overridden source attributes for the opening tag.
- `drop`: Source-absent attributes that would otherwise be synthesized.
- `omitted`: Default snapshots for source-absent nonfixed attributes; suppress the attribute only while the value remains unchanged.
- `body`: Original slot-index map storing nested Instructions `attrs` and `present` status.
- `sentinel`: Retained blank text Constant tree for variadic string operations.

The serializer first generates the normal node, then patches only its opening tag for node-level attribute overrides/omissions. Children have already passed through their own serialization paths. This prevents a parent override from globally rewriting descendant attributes.

Source default styles, explicit blank styles, missing fixed-false attributes, and recognized legacy spellings may use this path. It does not change the chosen stable definition or authorize a style editing feature.

### 12.2 Program/container metadata

- `root`: Extra Program attributes.
- `variablesContainer` / `expressionsContainer`: Container attributes; `null` records original absence and suppresses an empty generated container.
- `threads`: Top-level Instructions attribute objects in program state; DSL places these in `_thread` headers rather than the reserved program comment.
- `explicitFalseMfd`: Restores an explicit false MFD attribute.
- `omittedName`: Name snapshot for an originally missing Program name.
- Variable-level `xml7.attrs` and `xml7.items`: Extra declaration attributes and retained Items trees.

During the program postpass, root/container/variable/thread attributes and Items trees are restored. A retained absent container can be omitted only while it remains empty; adding real content requires a container.

Preservation is selective and semantic, not an opaque copy of every source byte. For example, declaration numeric lexical spelling and some standard-field omissions normalize, and imported block IDs are renumbered. Keep original files when exact original text is required.

## 13. Errors, warnings, and export boundaries

Hard import/structure errors include malformed XML, DOCTYPE, unsupported mixed text, unrecognized ordinary nodes, invalid fixed discriminators, unsupported root children, duplicate singleton containers, missing required value children, excess children, instruction/Event nodes in expression positions, invalid preservation data, orphan/invalid branch ordering, and empty top-level instruction stacks at final export.

Warnings include missing optional containers, nondefault preserved style, and retained expressions in instruction stacks. Warnings are not automatically converted into dropped source content.

The strict wrapper checks the older parser's diagnostics and refuses imports that would skip, replace, ignore, or default meaningful source structure. UI export guards also apply structural checks. Calling one low-level serializer function alone is not equivalent to completing the full IDE import/admission/export sequence.

No rule here establishes that all combinations of advisory types, MFD enum encodings, vector dimensions, or unknown retained list items execute correctly in the game.

## 14. Complete XML examples

Each `xml` fence in this section is intended as a complete importable program for both flavors unless stated otherwise.

### 14.1 Declarations, an Event, an instruction, and a loose expression

```xml
<?xml version="1.0" encoding="utf-8"?>
<Program name="XML example" requiresMfd="false" pos="1,2">
  <Variables pos="3,4">
    <Variable name="altitude" number="0" />
    <Variable name="message" text="hello" />
    <Variable name="ready" bool="true" />
    <Variable name="history"><Items /></Variable>
  </Variables>
  <Instructions pos="30,40">
    <Event event="FlightStart" id="0" style="flight-start" pos="10,20" />
    <WaitSeconds id="1" style="wait-seconds">
      <Constant number="0.2" />
    </WaitSeconds>
  </Instructions>
  <Expressions pos="5,6">
    <Constant text="Stored text" pos="7,8" />
  </Expressions>
</Program>
```

### 14.2 Nonempty eventless stack

```xml
<?xml version="1.0" encoding="utf-8"?>
<Program name="Eventless stack">
  <Variables />
  <Instructions>
    <WaitSeconds id="0" style="wait-seconds">
      <Constant number="0.1" />
    </WaitSeconds>
  </Instructions>
  <Expressions />
</Program>
```

## 15. Complete extracted definition catalog

The records below contain the exact raw Block IDE definitions, not inferred XML schemas. `null`, absence, empty strings, fixed values, option values, slot order, and original flags are deliberately distinguished. English display names and an English label-key dictionary are supplied for readability. A default style is a generated presentation value, not the sole semantic identity.

### `ev.flightstart` — On Flight Start

```json
{
  "id": "ev.flightstart",
  "tag": "Event",
  "style": "flight-start",
  "op": null,
  "kind": "event",
  "cat": "event",
  "hasId": true,
  "attrs": [
    {
      "name": "event",
      "type": "fixed",
      "value": "FlightStart"
    }
  ],
  "slots": [],
  "labelKey": "blk.ev.flightstart"
}
```

### `ev.receivemsg` — On Receive Message

```json
{
  "id": "ev.receivemsg",
  "tag": "Event",
  "style": "receive-msg",
  "op": null,
  "kind": "event",
  "cat": "event",
  "hasId": true,
  "attrs": [
    {
      "name": "event",
      "type": "fixed",
      "value": "ReceiveMessage"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.channel",
      "xmlAttrs": {
        "canReplace": "false"
      }
    }
  ],
  "labelKey": "blk.ev.receivemsg"
}
```

### `ev.docked` — On Docked

```json
{
  "id": "ev.docked",
  "tag": "Event",
  "style": "craft-docked",
  "op": null,
  "kind": "event",
  "cat": "event",
  "hasId": true,
  "attrs": [
    {
      "name": "event",
      "type": "fixed",
      "value": "Docked"
    }
  ],
  "slots": [],
  "labelKey": "blk.ev.docked"
}
```

### `ev.changesoi` — On SOI Change

```json
{
  "id": "ev.changesoi",
  "tag": "Event",
  "style": "change-soi",
  "op": null,
  "kind": "event",
  "cat": "event",
  "hasId": true,
  "attrs": [
    {
      "name": "event",
      "type": "fixed",
      "value": "ChangeSoi"
    }
  ],
  "slots": [],
  "labelKey": "blk.ev.changesoi"
}
```

### `ev.partexplode` — On Part Explode

```json
{
  "id": "ev.partexplode",
  "tag": "Event",
  "style": "part-explode",
  "op": null,
  "kind": "event",
  "cat": "event",
  "hasId": true,
  "attrs": [
    {
      "name": "event",
      "type": "fixed",
      "value": "PartExplode"
    }
  ],
  "slots": [],
  "labelKey": "blk.ev.partexplode"
}
```

### `ev.partcollision` — On Part Collision

```json
{
  "id": "ev.partcollision",
  "tag": "Event",
  "style": "part-collision",
  "op": null,
  "kind": "event",
  "cat": "event",
  "hasId": true,
  "attrs": [
    {
      "name": "event",
      "type": "fixed",
      "value": "PartCollision"
    }
  ],
  "slots": [],
  "labelKey": "blk.ev.partcollision"
}
```

### `ctl.waituntil` — Wait Until

```json
{
  "id": "ctl.waituntil",
  "tag": "WaitUntil",
  "style": "wait-until",
  "op": null,
  "kind": "instr",
  "cat": "control",
  "hasId": true,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.condition"
    }
  ],
  "labelKey": "blk.ctl.waituntil"
}
```

### `ctl.if` — If

```json
{
  "id": "ctl.if",
  "tag": "If",
  "style": "if",
  "op": null,
  "kind": "instr",
  "cat": "control",
  "hasId": true,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.condition"
    },
    {
      "kind": "body",
      "labelKey": "arg.then"
    }
  ],
  "labelKey": "blk.ctl.if"
}
```

### `ctl.elseif` — Else If

```json
{
  "id": "ctl.elseif",
  "tag": "ElseIf",
  "style": "else-if",
  "op": null,
  "kind": "instr",
  "cat": "control",
  "hasId": true,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.condition"
    },
    {
      "kind": "body",
      "labelKey": "arg.then"
    }
  ],
  "labelKey": "blk.ctl.elseif",
  "sibling": true
}
```

### `ctl.else` — Else

```json
{
  "id": "ctl.else",
  "tag": "ElseIf",
  "style": "else",
  "op": null,
  "kind": "instr",
  "cat": "control",
  "hasId": true,
  "slots": [
    {
      "kind": "b",
      "fixed": true,
      "labelKey": "arg.always"
    },
    {
      "kind": "body",
      "labelKey": "arg.then"
    }
  ],
  "labelKey": "blk.ctl.else",
  "sibling": true
}
```

### `ctl.while` — While

```json
{
  "id": "ctl.while",
  "tag": "While",
  "style": "while",
  "op": null,
  "kind": "instr",
  "cat": "control",
  "hasId": true,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.condition"
    },
    {
      "kind": "body",
      "labelKey": "arg.loop"
    }
  ],
  "labelKey": "blk.ctl.while"
}
```

### `ctl.break` — Break

```json
{
  "id": "ctl.break",
  "tag": "Break",
  "style": "break",
  "op": null,
  "kind": "instr",
  "cat": "control",
  "hasId": true,
  "slots": [],
  "labelKey": "blk.ctl.break"
}
```

### `ctl.activatestage` — Activate Stage

```json
{
  "id": "ctl.activatestage",
  "tag": "ActivateStage",
  "style": "activate-stage",
  "op": null,
  "kind": "instr",
  "cat": "control",
  "hasId": true,
  "slots": [],
  "labelKey": "blk.ctl.activatestage"
}
```

### `ctl.waitseconds` — Wait Seconds

```json
{
  "id": "ctl.waitseconds",
  "tag": "WaitSeconds",
  "style": "wait-seconds",
  "op": null,
  "kind": "instr",
  "cat": "control",
  "hasId": true,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.seconds"
    }
  ],
  "labelKey": "blk.ctl.waitseconds"
}
```

### `ctl.repeat` — Repeat N Times

```json
{
  "id": "ctl.repeat",
  "tag": "Repeat",
  "style": "repeat",
  "op": null,
  "kind": "instr",
  "cat": "control",
  "hasId": true,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.count"
    },
    {
      "kind": "body",
      "labelKey": "arg.loop"
    }
  ],
  "labelKey": "blk.ctl.repeat"
}
```

### `ctl.for` — For Loop

```json
{
  "id": "ctl.for",
  "tag": "For",
  "style": "for",
  "op": null,
  "kind": "instr",
  "cat": "control",
  "hasId": true,
  "attrs": [
    {
      "name": "var",
      "type": "text",
      "default": "i"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.start"
    },
    {
      "kind": "e",
      "labelKey": "arg.end"
    },
    {
      "kind": "e",
      "labelKey": "arg.step"
    },
    {
      "kind": "body",
      "labelKey": "arg.loop"
    }
  ],
  "labelKey": "blk.ctl.for"
}
```

### `misc.comment` — Comment

```json
{
  "id": "misc.comment",
  "tag": "Comment",
  "style": "comment",
  "op": null,
  "kind": "instr",
  "cat": "control",
  "hasId": true,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.comment",
      "xmlAttrs": {
        "style": "comment-text",
        "canReplace": "false"
      }
    }
  ],
  "labelKey": "blk.misc.comment"
}
```

### `var.set` — Set Variable

```json
{
  "id": "var.set",
  "tag": "SetVariable",
  "style": "set-variable",
  "op": null,
  "kind": "instr",
  "cat": "variable",
  "hasId": true,
  "slots": [
    {
      "kind": "varref",
      "labelKey": "arg.variable"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.var.set"
}
```

### `var.change` — Change Variable

```json
{
  "id": "var.change",
  "tag": "ChangeVariable",
  "style": "change-variable",
  "op": null,
  "kind": "instr",
  "cat": "variable",
  "hasId": true,
  "slots": [
    {
      "kind": "varref",
      "labelKey": "arg.variable"
    },
    {
      "kind": "e",
      "labelKey": "arg.delta"
    }
  ],
  "labelKey": "blk.var.change"
}
```

### `var.set.listinit` — Create List

```json
{
  "id": "var.set.listinit",
  "tag": "SetVariable",
  "style": "list-init",
  "op": null,
  "kind": "instr",
  "cat": "variable",
  "hasId": true,
  "slots": [
    {
      "kind": "varref",
      "labelKey": "arg.variable",
      "isList": true
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.var.setlist"
}
```

### `var.ref` — Variable Reference

```json
{
  "id": "var.ref",
  "tag": "Variable",
  "style": null,
  "op": null,
  "kind": "expr",
  "cat": "variable",
  "hasId": false,
  "attrs": [
    {
      "name": "list",
      "type": "fixed",
      "value": "false"
    },
    {
      "name": "local",
      "type": "fixed",
      "value": "false"
    },
    {
      "name": "variableName",
      "type": "text",
      "default": "x"
    }
  ],
  "slots": [],
  "labelKey": "blk.var.ref"
}
```

### `var.ref.local` — Local Variable Reference

```json
{
  "id": "var.ref.local",
  "tag": "Variable",
  "style": null,
  "op": null,
  "kind": "expr",
  "cat": "variable",
  "hasId": false,
  "attrs": [
    {
      "name": "list",
      "type": "fixed",
      "value": "false"
    },
    {
      "name": "local",
      "type": "fixed",
      "value": "true"
    },
    {
      "name": "variableName",
      "type": "text",
      "default": "i"
    }
  ],
  "slots": [],
  "labelKey": "blk.var.ref.local"
}
```

### `var.ref.list` — List Reference

```json
{
  "id": "var.ref.list",
  "tag": "Variable",
  "style": null,
  "op": null,
  "kind": "expr",
  "cat": "variable",
  "hasId": false,
  "attrs": [
    {
      "name": "list",
      "type": "fixed",
      "value": "true"
    },
    {
      "name": "local",
      "type": "fixed",
      "value": "false"
    },
    {
      "name": "variableName",
      "type": "text",
      "default": "list"
    }
  ],
  "slots": [],
  "labelKey": "blk.var.ref"
}
```

### `var.ref.list.local` — Local List Reference

```json
{
  "id": "var.ref.list.local",
  "tag": "Variable",
  "style": null,
  "op": null,
  "kind": "expr",
  "cat": "variable",
  "hasId": false,
  "attrs": [
    {
      "name": "list",
      "type": "fixed",
      "value": "true"
    },
    {
      "name": "local",
      "type": "fixed",
      "value": "true"
    },
    {
      "name": "variableName",
      "type": "text",
      "default": "list"
    }
  ],
  "slots": [],
  "labelKey": "blk.var.ref"
}
```

### `cmp.=` — Equals (=)

```json
{
  "id": "cmp.=",
  "tag": "Comparison",
  "style": "op-eq",
  "op": "=",
  "kind": "expr",
  "cat": "logic",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.left"
    },
    {
      "kind": "e",
      "labelKey": "arg.right"
    }
  ],
  "labelKey": "blk.op.eq"
}
```

### `cmp.g` — Greater Than (>)

```json
{
  "id": "cmp.g",
  "tag": "Comparison",
  "style": "op-gt",
  "op": "g",
  "kind": "expr",
  "cat": "logic",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.left"
    },
    {
      "kind": "e",
      "labelKey": "arg.right"
    }
  ],
  "labelKey": "blk.op.gt"
}
```

### `cmp.l` — Less Than (<)

```json
{
  "id": "cmp.l",
  "tag": "Comparison",
  "style": "op-lt",
  "op": "l",
  "kind": "expr",
  "cat": "logic",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.left"
    },
    {
      "kind": "e",
      "labelKey": "arg.right"
    }
  ],
  "labelKey": "blk.op.lt"
}
```

### `cmp.gte` — Greater or Equal (≥)

```json
{
  "id": "cmp.gte",
  "tag": "Comparison",
  "style": "op-gte",
  "op": "ge",
  "kind": "expr",
  "cat": "logic",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.left"
    },
    {
      "kind": "e",
      "labelKey": "arg.right"
    }
  ],
  "labelKey": "blk.op.gte"
}
```

### `cmp.lte` — Less or Equal (≤)

```json
{
  "id": "cmp.lte",
  "tag": "Comparison",
  "style": "op-lte",
  "op": "le",
  "kind": "expr",
  "cat": "logic",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.left"
    },
    {
      "kind": "e",
      "labelKey": "arg.right"
    }
  ],
  "labelKey": "blk.op.lte"
}
```

### `bin.+` — Add (+)

```json
{
  "id": "bin.+",
  "tag": "BinaryOp",
  "style": "op-add",
  "op": "+",
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.left"
    },
    {
      "kind": "e",
      "labelKey": "arg.right"
    }
  ],
  "labelKey": "blk.op.add"
}
```

### `bin.-` — Subtract (−)

```json
{
  "id": "bin.-",
  "tag": "BinaryOp",
  "style": "op-sub",
  "op": "-",
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.left"
    },
    {
      "kind": "e",
      "labelKey": "arg.right"
    }
  ],
  "labelKey": "blk.op.sub"
}
```

### `bin.*` — Multiply (×)

```json
{
  "id": "bin.*",
  "tag": "BinaryOp",
  "style": "op-mul",
  "op": "*",
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.left"
    },
    {
      "kind": "e",
      "labelKey": "arg.right"
    }
  ],
  "labelKey": "blk.op.mul"
}
```

### `bin./` — Divide (÷)

```json
{
  "id": "bin./",
  "tag": "BinaryOp",
  "style": "op-div",
  "op": "/",
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.left"
    },
    {
      "kind": "e",
      "labelKey": "arg.right"
    }
  ],
  "labelKey": "blk.op.div"
}
```

### `bin.^` — Power (^)

```json
{
  "id": "bin.^",
  "tag": "BinaryOp",
  "style": "op-exp",
  "op": "^",
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.left"
    },
    {
      "kind": "e",
      "labelKey": "arg.right"
    }
  ],
  "labelKey": "blk.op.exp"
}
```

### `bin.%` — a % b

```json
{
  "id": "bin.%",
  "tag": "BinaryOp",
  "style": "op-mod",
  "op": "%",
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.left"
    },
    {
      "kind": "e",
      "labelKey": "arg.right"
    }
  ],
  "labelKey": "blk.op.mod"
}
```

### `bin.atan2` — Atan2

```json
{
  "id": "bin.atan2",
  "tag": "BinaryOp",
  "style": "op-atan-2",
  "op": "atan2",
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.y"
    },
    {
      "kind": "e",
      "labelKey": "arg.x"
    }
  ],
  "labelKey": "blk.op.atan2"
}
```

### `bin.min` — Min

```json
{
  "id": "bin.min",
  "tag": "BinaryOp",
  "style": "op-min",
  "op": "min",
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.a"
    },
    {
      "kind": "e",
      "labelKey": "arg.b"
    }
  ],
  "labelKey": "blk.op.min"
}
```

### `bin.max` — Max

```json
{
  "id": "bin.max",
  "tag": "BinaryOp",
  "style": "op-max",
  "op": "max",
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.a"
    },
    {
      "kind": "e",
      "labelKey": "arg.b"
    }
  ],
  "labelKey": "blk.op.max"
}
```

### `bin.rand` — Random

```json
{
  "id": "bin.rand",
  "tag": "BinaryOp",
  "style": "op-rand",
  "op": "rand",
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.min"
    },
    {
      "kind": "e",
      "labelKey": "arg.max"
    }
  ],
  "labelKey": "blk.op.rand"
}
```

### `bool.and` — And

```json
{
  "id": "bool.and",
  "tag": "BoolOp",
  "style": "op-and",
  "op": "and",
  "kind": "expr",
  "cat": "logic",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.a"
    },
    {
      "kind": "e",
      "labelKey": "arg.b"
    }
  ],
  "labelKey": "blk.op.and"
}
```

### `bool.or` — Or

```json
{
  "id": "bool.or",
  "tag": "BoolOp",
  "style": "op-or",
  "op": "or",
  "kind": "expr",
  "cat": "logic",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.a"
    },
    {
      "kind": "e",
      "labelKey": "arg.b"
    }
  ],
  "labelKey": "blk.op.or"
}
```

### `op.not` — Not

```json
{
  "id": "op.not",
  "tag": "Not",
  "style": "op-not",
  "op": null,
  "kind": "expr",
  "cat": "logic",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.op.not"
}
```

### `mathfn.abs` — abs(x)

```json
{
  "id": "mathfn.abs",
  "tag": "MathFunction",
  "style": "op-math",
  "op": null,
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "attrs": [
    {
      "name": "function",
      "type": "fixed",
      "value": "abs"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.op.abs"
}
```

### `mathfn.sin` — sin(x)

```json
{
  "id": "mathfn.sin",
  "tag": "MathFunction",
  "style": "op-math",
  "op": null,
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "attrs": [
    {
      "name": "function",
      "type": "fixed",
      "value": "sin"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.op.sin"
}
```

### `mathfn.cos` — cos(x)

```json
{
  "id": "mathfn.cos",
  "tag": "MathFunction",
  "style": "op-math",
  "op": null,
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "attrs": [
    {
      "name": "function",
      "type": "fixed",
      "value": "cos"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.op.cos"
}
```

### `mathfn.tan` — tan(x)

```json
{
  "id": "mathfn.tan",
  "tag": "MathFunction",
  "style": "op-math",
  "op": null,
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "attrs": [
    {
      "name": "function",
      "type": "fixed",
      "value": "tan"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.op.tan"
}
```

### `mathfn.asin` — asin(x)

```json
{
  "id": "mathfn.asin",
  "tag": "MathFunction",
  "style": "op-math",
  "op": null,
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "attrs": [
    {
      "name": "function",
      "type": "fixed",
      "value": "asin"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.op.asin"
}
```

### `mathfn.acos` — acos(x)

```json
{
  "id": "mathfn.acos",
  "tag": "MathFunction",
  "style": "op-math",
  "op": null,
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "attrs": [
    {
      "name": "function",
      "type": "fixed",
      "value": "acos"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.op.acos"
}
```

### `mathfn.atan` — atan(x)

```json
{
  "id": "mathfn.atan",
  "tag": "MathFunction",
  "style": "op-math",
  "op": null,
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "attrs": [
    {
      "name": "function",
      "type": "fixed",
      "value": "atan"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.op.atan"
}
```

### `mathfn.sqrt` — sqrt(x)

```json
{
  "id": "mathfn.sqrt",
  "tag": "MathFunction",
  "style": "op-math",
  "op": null,
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "attrs": [
    {
      "name": "function",
      "type": "fixed",
      "value": "sqrt"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.op.sqrt"
}
```

### `mathfn.floor` — floor(x)

```json
{
  "id": "mathfn.floor",
  "tag": "MathFunction",
  "style": "op-math",
  "op": null,
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "attrs": [
    {
      "name": "function",
      "type": "fixed",
      "value": "floor"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.op.floor"
}
```

### `mathfn.ceil` — ceil(x)

```json
{
  "id": "mathfn.ceil",
  "tag": "MathFunction",
  "style": "op-math",
  "op": null,
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "attrs": [
    {
      "name": "function",
      "type": "fixed",
      "value": "ceiling"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.op.ceil"
}
```

### `mathfn.round` — round(x)

```json
{
  "id": "mathfn.round",
  "tag": "MathFunction",
  "style": "op-math",
  "op": null,
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "attrs": [
    {
      "name": "function",
      "type": "fixed",
      "value": "round"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.op.round"
}
```

### `mathfn.ln` — ln(x)

```json
{
  "id": "mathfn.ln",
  "tag": "MathFunction",
  "style": "op-math",
  "op": null,
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "attrs": [
    {
      "name": "function",
      "type": "fixed",
      "value": "ln"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.op.ln"
}
```

### `mathfn.log` — log(x)

```json
{
  "id": "mathfn.log",
  "tag": "MathFunction",
  "style": "op-math",
  "op": null,
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "attrs": [
    {
      "name": "function",
      "type": "fixed",
      "value": "log"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.op.log"
}
```

### `mathfn.deg2rad` — deg→rad

```json
{
  "id": "mathfn.deg2rad",
  "tag": "MathFunction",
  "style": "op-math",
  "op": null,
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "attrs": [
    {
      "name": "function",
      "type": "fixed",
      "value": "deg2rad"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.op.deg2rad"
}
```

### `mathfn.rad2deg` — rad→deg

```json
{
  "id": "mathfn.rad2deg",
  "tag": "MathFunction",
  "style": "op-math",
  "op": null,
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "attrs": [
    {
      "name": "function",
      "type": "fixed",
      "value": "rad2deg"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.op.rad2deg"
}
```

### `const.bool` — Boolean

```json
{
  "id": "const.bool",
  "tag": "Constant",
  "style": null,
  "op": null,
  "kind": "expr",
  "cat": "const",
  "hasId": false,
  "attrs": [
    {
      "name": "bool",
      "type": "select",
      "options": [
        [
          "true",
          "val.true"
        ],
        [
          "false",
          "val.false"
        ]
      ],
      "default": "true"
    }
  ],
  "slots": [],
  "labelKey": "blk.const.bool"
}
```

### `const.number` — Number

```json
{
  "id": "const.number",
  "tag": "Constant",
  "style": null,
  "op": null,
  "kind": "expr",
  "cat": "const",
  "hasId": false,
  "attrs": [
    {
      "name": "number",
      "type": "number",
      "default": 0
    }
  ],
  "slots": [],
  "labelKey": "blk.const.number"
}
```

### `const.text` — Text

```json
{
  "id": "const.text",
  "tag": "Constant",
  "style": null,
  "op": null,
  "kind": "expr",
  "cat": "const",
  "hasId": false,
  "attrs": [
    {
      "name": "text",
      "type": "text",
      "default": ""
    }
  ],
  "slots": [],
  "labelKey": "blk.const.text"
}
```

### `op.conditional` — Conditional (?:)

```json
{
  "id": "op.conditional",
  "tag": "Conditional",
  "style": "conditional",
  "op": null,
  "kind": "expr",
  "cat": "logic",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.condition"
    },
    {
      "kind": "e",
      "labelKey": "arg.iftrue"
    },
    {
      "kind": "e",
      "labelKey": "arg.iffalse"
    }
  ],
  "labelKey": "blk.op.conditional"
}
```

### `op.evaluate` — Evaluate Expression

```json
{
  "id": "op.evaluate",
  "tag": "EvaluateExpression",
  "style": "evaluate-expression",
  "op": null,
  "kind": "expr",
  "cat": "logic",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.op.evaluate"
}
```

### `str.join` — Join Text

```json
{
  "id": "str.join",
  "tag": "StringOp",
  "style": "join",
  "op": "join",
  "kind": "expr",
  "cat": "string",
  "hasId": false,
  "slots": [],
  "variadicSlot": {
    "kind": "e",
    "labelKey": "arg.part",
    "min": 1
  },
  "trailingBlank": true,
  "labelKey": "blk.str.join"
}
```

### `str.format` — Format Text

```json
{
  "id": "str.format",
  "tag": "StringOp",
  "style": "format",
  "op": "format",
  "kind": "expr",
  "cat": "string",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.formatstr"
    }
  ],
  "variadicSlot": {
    "kind": "e",
    "labelKey": "arg.value",
    "min": 1
  },
  "trailingBlank": true,
  "labelKey": "blk.str.format"
}
```

### `str.friendly` — Friendly Units

```json
{
  "id": "str.friendly",
  "tag": "StringOp",
  "style": "friendly",
  "op": "friendly",
  "kind": "expr",
  "cat": "string",
  "hasId": false,
  "attrs": [
    {
      "name": "subOp",
      "type": "select",
      "options": [
        [
          "acceleration",
          "suboo.acceleration"
        ],
        [
          "angularvelocity",
          "suboo.angularvelocity"
        ],
        [
          "coordinate",
          "suboo.coordinate"
        ],
        [
          "density",
          "suboo.density"
        ],
        [
          "distance",
          "suboo.distance"
        ],
        [
          "energy",
          "suboo.energy"
        ],
        [
          "force",
          "suboo.force"
        ],
        [
          "isp",
          "suboo.isp"
        ],
        [
          "mass",
          "suboo.mass"
        ],
        [
          "power",
          "suboo.power"
        ],
        [
          "pressure",
          "suboo.pressure"
        ],
        [
          "temperature",
          "suboo.temperature"
        ],
        [
          "time",
          "suboo.time"
        ],
        [
          "date",
          "suboo.date"
        ],
        [
          "velocity",
          "suboo.velocity"
        ]
      ],
      "default": "distance"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.str.friendly"
}
```

### `str.substring` — Substring

```json
{
  "id": "str.substring",
  "tag": "StringOp",
  "style": "substring",
  "op": "substring",
  "kind": "expr",
  "cat": "string",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.start"
    },
    {
      "kind": "e",
      "labelKey": "arg.length"
    },
    {
      "kind": "e",
      "labelKey": "arg.text"
    }
  ],
  "labelKey": "blk.str.substring"
}
```

### `str.contains` — Contains

```json
{
  "id": "str.contains",
  "tag": "StringOp",
  "style": "contains",
  "op": "contains",
  "kind": "expr",
  "cat": "string",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.text"
    },
    {
      "kind": "e",
      "labelKey": "arg.search"
    }
  ],
  "labelKey": "blk.str.contains"
}
```

### `str.letter` — Letter At

```json
{
  "id": "str.letter",
  "tag": "StringOp",
  "style": "letter",
  "op": "letter",
  "kind": "expr",
  "cat": "string",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.index"
    },
    {
      "kind": "e",
      "labelKey": "arg.text"
    }
  ],
  "labelKey": "blk.str.letter"
}
```

### `str.length` — Text Length

```json
{
  "id": "str.length",
  "tag": "StringOp",
  "style": "length",
  "op": "length",
  "kind": "expr",
  "cat": "string",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.text"
    }
  ],
  "labelKey": "blk.str.length"
}
```

### `vec.literal` — Vector

```json
{
  "id": "vec.literal",
  "tag": "Vector",
  "style": "vec",
  "op": null,
  "kind": "expr",
  "cat": "vector",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.x"
    },
    {
      "kind": "e",
      "labelKey": "arg.y"
    },
    {
      "kind": "e",
      "labelKey": "arg.z"
    }
  ],
  "labelKey": "blk.vec.literal"
}
```

### `vec.length` — Vector Length

```json
{
  "id": "vec.length",
  "tag": "VectorOp",
  "style": "vec-op-1",
  "op": "length",
  "kind": "expr",
  "cat": "vector",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.vector"
    }
  ],
  "labelKey": "blk.vec.length"
}
```

### `vec.norm` — Vector Normalize

```json
{
  "id": "vec.norm",
  "tag": "VectorOp",
  "style": "vec-op-1",
  "op": "norm",
  "kind": "expr",
  "cat": "vector",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.vector"
    }
  ],
  "labelKey": "blk.vec.norm"
}
```

### `vec.x` — Vector X Component

```json
{
  "id": "vec.x",
  "tag": "VectorOp",
  "style": "vec-op-1",
  "op": "x",
  "kind": "expr",
  "cat": "vector",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.vector"
    }
  ],
  "labelKey": "blk.vec.x"
}
```

### `vec.y` — Vector Y Component

```json
{
  "id": "vec.y",
  "tag": "VectorOp",
  "style": "vec-op-1",
  "op": "y",
  "kind": "expr",
  "cat": "vector",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.vector"
    }
  ],
  "labelKey": "blk.vec.y"
}
```

### `vec.z` — Vector Z Component

```json
{
  "id": "vec.z",
  "tag": "VectorOp",
  "style": "vec-op-1",
  "op": "z",
  "kind": "expr",
  "cat": "vector",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.vector"
    }
  ],
  "labelKey": "blk.vec.z"
}
```

### `vec.dot` — Vector Dot Product

```json
{
  "id": "vec.dot",
  "tag": "VectorOp",
  "style": "vec-op-2",
  "op": "dot",
  "kind": "expr",
  "cat": "vector",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.a"
    },
    {
      "kind": "e",
      "labelKey": "arg.b"
    }
  ],
  "labelKey": "blk.vec.dot"
}
```

### `vec.angle` — Vector Angle

```json
{
  "id": "vec.angle",
  "tag": "VectorOp",
  "style": "vec-op-2",
  "op": "angle",
  "kind": "expr",
  "cat": "vector",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.a"
    },
    {
      "kind": "e",
      "labelKey": "arg.b"
    }
  ],
  "labelKey": "blk.vec.angle"
}
```

### `vec.clamp` — Vector Clamp

```json
{
  "id": "vec.clamp",
  "tag": "VectorOp",
  "style": "vec-op-2",
  "op": "clamp",
  "kind": "expr",
  "cat": "vector",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.a"
    },
    {
      "kind": "e",
      "labelKey": "arg.b"
    }
  ],
  "labelKey": "blk.vec.clamp"
}
```

### `vec.cross` — Vector Cross Product

```json
{
  "id": "vec.cross",
  "tag": "VectorOp",
  "style": "vec-op-2",
  "op": "cross",
  "kind": "expr",
  "cat": "vector",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.a"
    },
    {
      "kind": "e",
      "labelKey": "arg.b"
    }
  ],
  "labelKey": "blk.vec.cross"
}
```

### `vec.dist` — Vector Distance

```json
{
  "id": "vec.dist",
  "tag": "VectorOp",
  "style": "vec-op-2",
  "op": "dist",
  "kind": "expr",
  "cat": "vector",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.a"
    },
    {
      "kind": "e",
      "labelKey": "arg.b"
    }
  ],
  "labelKey": "blk.vec.dist"
}
```

### `vec.min` — Vector Min

```json
{
  "id": "vec.min",
  "tag": "VectorOp",
  "style": "vec-op-2",
  "op": "min",
  "kind": "expr",
  "cat": "vector",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.a"
    },
    {
      "kind": "e",
      "labelKey": "arg.b"
    }
  ],
  "labelKey": "blk.vec.min"
}
```

### `vec.max` — Vector Max

```json
{
  "id": "vec.max",
  "tag": "VectorOp",
  "style": "vec-op-2",
  "op": "max",
  "kind": "expr",
  "cat": "vector",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.a"
    },
    {
      "kind": "e",
      "labelKey": "arg.b"
    }
  ],
  "labelKey": "blk.vec.max"
}
```

### `vec.project` — Vector Projection

```json
{
  "id": "vec.project",
  "tag": "VectorOp",
  "style": "vec-op-2",
  "op": "project",
  "kind": "expr",
  "cat": "vector",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.a"
    },
    {
      "kind": "e",
      "labelKey": "arg.b"
    }
  ],
  "labelKey": "blk.vec.project"
}
```

### `vec.scale` — Vector Scale

```json
{
  "id": "vec.scale",
  "tag": "VectorOp",
  "style": "vec-op-2",
  "op": "scale",
  "kind": "expr",
  "cat": "vector",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.a"
    },
    {
      "kind": "e",
      "labelKey": "arg.b"
    }
  ],
  "labelKey": "blk.vec.scale"
}
```

### `vec.hex` — Hex to Vector

```json
{
  "id": "vec.hex",
  "tag": "VectorOp",
  "style": "vec-op-color",
  "op": "hex",
  "kind": "expr",
  "cat": "vector",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.hex"
    }
  ],
  "labelKey": "blk.vec.hex"
}
```

### `list.create` — Create List (CSV)

```json
{
  "id": "list.create",
  "tag": "ListOp",
  "style": "list-create",
  "op": "create",
  "kind": "expr",
  "cat": "list",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.csv"
    }
  ],
  "labelKey": "blk.list.create"
}
```

### `list.get` — Get List Item

```json
{
  "id": "list.get",
  "tag": "ListOp",
  "style": "list-get",
  "op": "get",
  "kind": "expr",
  "cat": "list",
  "hasId": false,
  "slots": [
    {
      "kind": "varref",
      "labelKey": "arg.list",
      "isList": true
    },
    {
      "kind": "e",
      "labelKey": "arg.index"
    }
  ],
  "labelKey": "blk.list.get"
}
```

### `list.index` — Find Item Index

```json
{
  "id": "list.index",
  "tag": "ListOp",
  "style": "list-index",
  "op": "index",
  "kind": "expr",
  "cat": "list",
  "hasId": false,
  "slots": [
    {
      "kind": "varref",
      "labelKey": "arg.list",
      "isList": true
    },
    {
      "kind": "e",
      "labelKey": "arg.item"
    }
  ],
  "labelKey": "blk.list.index"
}
```

### `list.length` — List Length

```json
{
  "id": "list.length",
  "tag": "ListOp",
  "style": "list-length",
  "op": "length",
  "kind": "expr",
  "cat": "list",
  "hasId": false,
  "slots": [
    {
      "kind": "varref",
      "labelKey": "arg.list",
      "isList": true
    }
  ],
  "labelKey": "blk.list.length"
}
```

### `setlist.add` — Add to List

```json
{
  "id": "setlist.add",
  "tag": "SetList",
  "style": "list-add",
  "op": "add",
  "kind": "instr",
  "cat": "list",
  "hasId": true,
  "slots": [
    {
      "kind": "varref",
      "labelKey": "arg.list",
      "isList": true
    },
    {
      "kind": "e",
      "labelKey": "arg.item"
    }
  ],
  "labelKey": "blk.sl.add"
}
```

### `setlist.insert` — Insert into List

```json
{
  "id": "setlist.insert",
  "tag": "SetList",
  "style": "list-insert",
  "op": "insert",
  "kind": "instr",
  "cat": "list",
  "hasId": true,
  "slots": [
    {
      "kind": "varref",
      "labelKey": "arg.list",
      "isList": true
    },
    {
      "kind": "e",
      "labelKey": "arg.index"
    },
    {
      "kind": "e",
      "labelKey": "arg.item2"
    }
  ],
  "labelKey": "blk.sl.insert"
}
```

### `setlist.remove` — Remove from List

```json
{
  "id": "setlist.remove",
  "tag": "SetList",
  "style": "list-remove",
  "op": "remove",
  "kind": "instr",
  "cat": "list",
  "hasId": true,
  "slots": [
    {
      "kind": "varref",
      "labelKey": "arg.list",
      "isList": true
    },
    {
      "kind": "e",
      "labelKey": "arg.item"
    }
  ],
  "labelKey": "blk.sl.remove"
}
```

### `setlist.set` — Set List Item

```json
{
  "id": "setlist.set",
  "tag": "SetList",
  "style": "list-set",
  "op": "set",
  "kind": "instr",
  "cat": "list",
  "hasId": true,
  "slots": [
    {
      "kind": "varref",
      "labelKey": "arg.list",
      "isList": true
    },
    {
      "kind": "e",
      "labelKey": "arg.item"
    },
    {
      "kind": "e",
      "labelKey": "arg.item2"
    }
  ],
  "labelKey": "blk.sl.set"
}
```

### `setlist.sort` — Sort List

```json
{
  "id": "setlist.sort",
  "tag": "SetList",
  "style": "list-sort",
  "op": "sort",
  "kind": "instr",
  "cat": "list",
  "hasId": true,
  "slots": [
    {
      "kind": "varref",
      "labelKey": "arg.list",
      "isList": true
    }
  ],
  "labelKey": "blk.sl.sort"
}
```

### `setlist.reverse` — Reverse List

```json
{
  "id": "setlist.reverse",
  "tag": "SetList",
  "style": "list-reverse",
  "op": "reverse",
  "kind": "instr",
  "cat": "list",
  "hasId": true,
  "slots": [
    {
      "kind": "varref",
      "labelKey": "arg.list",
      "isList": true
    }
  ],
  "labelKey": "blk.sl.reverse"
}
```

### `setlist.clear` — Clear List

```json
{
  "id": "setlist.clear",
  "tag": "SetList",
  "style": "list-clear",
  "op": "clear",
  "kind": "instr",
  "cat": "list",
  "hasId": true,
  "slots": [
    {
      "kind": "varref",
      "labelKey": "arg.list",
      "isList": true
    }
  ],
  "labelKey": "blk.sl.clear"
}
```

### `input.set` — Set Control Input

```json
{
  "id": "input.set",
  "tag": "SetInput",
  "style": "set-input",
  "op": null,
  "kind": "instr",
  "cat": "input",
  "hasId": true,
  "attrs": [
    {
      "name": "input",
      "type": "select",
      "options": [
        [
          "throttle",
          "si.throttle"
        ],
        [
          "pitch",
          "si.pitch"
        ],
        [
          "roll",
          "si.roll"
        ],
        [
          "yaw",
          "si.yaw"
        ],
        [
          "brake",
          "si.brake"
        ],
        [
          "slider1",
          "si.slider1"
        ],
        [
          "slider2",
          "si.slider2"
        ],
        [
          "slider3",
          "si.slider3"
        ],
        [
          "slider4",
          "si.slider4"
        ],
        [
          "translateForward",
          "si.tforward"
        ],
        [
          "translateRight",
          "si.tright"
        ],
        [
          "translateUp",
          "si.tup"
        ],
        [
          "translationMode",
          "si.tmode"
        ]
      ],
      "default": "throttle"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.input.set"
}
```

### `input.ag` — Set Activation Group

```json
{
  "id": "input.ag",
  "tag": "SetActivationGroup",
  "style": "set-ag",
  "op": null,
  "kind": "instr",
  "cat": "input",
  "hasId": true,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.agnumber"
    },
    {
      "kind": "b",
      "labelKey": "arg.state"
    }
  ],
  "labelKey": "blk.input.ag"
}
```

### `input.locknav` — Lock Nav Sphere

```json
{
  "id": "input.locknav",
  "tag": "LockNavSphere",
  "style": "lock-nav-sphere",
  "op": null,
  "kind": "instr",
  "cat": "input",
  "hasId": true,
  "attrs": [
    {
      "name": "indicatorType",
      "type": "select",
      "options": [
        [
          "Prograde",
          "nl.prograde"
        ],
        [
          "Retrograde",
          "nl.retrograde"
        ],
        [
          "Normal",
          "nl.normal"
        ],
        [
          "Antinormal",
          "nl.antinormal"
        ],
        [
          "RadialIn",
          "nl.radialin"
        ],
        [
          "RadialOut",
          "nl.radialout"
        ],
        [
          "Target",
          "nl.target"
        ],
        [
          "AntiTarget",
          "nl.antitarget"
        ],
        [
          "None",
          "nl.none"
        ]
      ],
      "default": "Prograde"
    }
  ],
  "slots": [],
  "labelKey": "blk.input.locknav"
}
```

### `input.heading` — Set Target Heading

```json
{
  "id": "input.heading",
  "tag": "SetTargetHeading",
  "style": "set-heading",
  "op": null,
  "kind": "instr",
  "cat": "input",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "select",
      "options": [
        [
          "heading",
          "th.heading"
        ],
        [
          "pitch",
          "th.pitch"
        ],
        [
          "pid-pitch",
          "th.pidpitch"
        ],
        [
          "pid-roll",
          "th.pidroll"
        ]
      ],
      "default": "heading"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.input.heading"
}
```

### `input.timemode` — Set Time Mode

```json
{
  "id": "input.timemode",
  "tag": "SetTimeMode",
  "style": "set-time-mode",
  "op": null,
  "kind": "instr",
  "cat": "input",
  "hasId": true,
  "attrs": [
    {
      "name": "mode",
      "type": "select",
      "options": [
        [
          "Normal",
          "tm.normal"
        ],
        [
          "SlowMotion",
          "tm.slow"
        ],
        [
          "FastForward",
          "tm.fast"
        ],
        [
          "Paused",
          "tm.paused"
        ],
        [
          "TimeWarp1",
          "tm.warp1"
        ],
        [
          "TimeWarp2",
          "tm.warp2"
        ],
        [
          "TimeWarp3",
          "tm.warp3"
        ],
        [
          "TimeWarp4",
          "tm.warp4"
        ],
        [
          "TimeWarp5",
          "tm.warp5"
        ],
        [
          "TimeWarp6",
          "tm.warp6"
        ],
        [
          "TimeWarp7",
          "tm.warp7"
        ],
        [
          "TimeWarp8",
          "tm.warp8"
        ],
        [
          "TimeWarp9",
          "tm.warp9"
        ],
        [
          "TimeWarp10",
          "tm.warp10"
        ]
      ],
      "default": "Normal"
    }
  ],
  "slots": [],
  "labelKey": "blk.input.timemode"
}
```

### `cam.zoom` — Camera Zoom

```json
{
  "id": "cam.zoom",
  "tag": "SetCameraProperty",
  "style": "set-camera",
  "op": null,
  "kind": "instr",
  "cat": "camera",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "zoom"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.cam.zoom"
}
```

### `cam.mode` — Camera Mode

```json
{
  "id": "cam.mode",
  "tag": "SetCameraProperty",
  "style": "set-camera",
  "op": null,
  "kind": "instr",
  "cat": "camera",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "mode"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.cam.mode"
}
```

### `cam.modeIndex` — Camera Mode Index

```json
{
  "id": "cam.modeIndex",
  "tag": "SetCameraProperty",
  "style": "set-camera",
  "op": null,
  "kind": "instr",
  "cat": "camera",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "modeIndex"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.cam.modeindex"
}
```

### `cam.tilt` — Camera Tilt

```json
{
  "id": "cam.tilt",
  "tag": "SetCameraProperty",
  "style": "set-camera",
  "op": null,
  "kind": "instr",
  "cat": "camera",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "tilt"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.cam.tilt"
}
```

### `cam.rotationX` — Camera Pitch (Rot X)

```json
{
  "id": "cam.rotationX",
  "tag": "SetCameraProperty",
  "style": "set-camera",
  "op": null,
  "kind": "instr",
  "cat": "camera",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "rotationX"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.cam.rotx"
}
```

### `cam.rotationY` — Camera Yaw (Rot Y)

```json
{
  "id": "cam.rotationY",
  "tag": "SetCameraProperty",
  "style": "set-camera",
  "op": null,
  "kind": "instr",
  "cat": "camera",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "rotationY"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.cam.roty"
}
```

### `cam.targetOffset` — Camera Target Offset

```json
{
  "id": "cam.targetOffset",
  "tag": "SetCameraProperty",
  "style": "set-camera",
  "op": null,
  "kind": "instr",
  "cat": "camera",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "targetOffset"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.cam.toffset"
}
```

### `msg.broadcast.local` — Broadcast (Local)

```json
{
  "id": "msg.broadcast.local",
  "tag": "BroadcastMessage",
  "style": "broadcast-msg",
  "op": null,
  "kind": "instr",
  "cat": "message",
  "hasId": true,
  "attrs": [
    {
      "name": "global",
      "type": "fixed",
      "value": "false"
    },
    {
      "name": "local",
      "type": "fixed",
      "value": "true"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.channel"
    },
    {
      "kind": "e",
      "labelKey": "arg.payload"
    }
  ],
  "labelKey": "blk.msg.local"
}
```

### `msg.broadcast.craft` — Broadcast (This Craft)

```json
{
  "id": "msg.broadcast.craft",
  "tag": "BroadcastMessage",
  "style": "broadcast-msg-craft",
  "op": null,
  "kind": "instr",
  "cat": "message",
  "hasId": true,
  "attrs": [
    {
      "name": "global",
      "type": "fixed",
      "value": "false"
    },
    {
      "name": "local",
      "type": "fixed",
      "value": "false"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.channel"
    },
    {
      "kind": "e",
      "labelKey": "arg.payload"
    }
  ],
  "labelKey": "blk.msg.craft"
}
```

### `msg.broadcast.all` — Broadcast (All Crafts)

```json
{
  "id": "msg.broadcast.all",
  "tag": "BroadcastMessage",
  "style": "broadcast-msg-all-crafts",
  "op": null,
  "kind": "instr",
  "cat": "message",
  "hasId": true,
  "attrs": [
    {
      "name": "global",
      "type": "fixed",
      "value": "true"
    },
    {
      "name": "local",
      "type": "fixed",
      "value": "true"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.channel"
    },
    {
      "kind": "e",
      "labelKey": "arg.payload"
    }
  ],
  "labelKey": "blk.msg.all"
}
```

### `msg.broadcastwait` — Broadcast and Wait

```json
{
  "id": "msg.broadcastwait",
  "tag": "BroadcastMessageAndWait",
  "style": "broadcast-msg-wait",
  "op": null,
  "kind": "instr",
  "cat": "message",
  "hasId": true,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.channel"
    }
  ],
  "labelKey": "blk.msg.wait"
}
```

### `disp.message` — Display Message

```json
{
  "id": "disp.message",
  "tag": "DisplayMessage",
  "style": "display",
  "op": null,
  "kind": "instr",
  "cat": "display",
  "hasId": true,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.message"
    },
    {
      "kind": "e",
      "labelKey": "arg.duration"
    }
  ],
  "labelKey": "blk.disp.message"
}
```

### `disp.log` — Log to Flight Log

```json
{
  "id": "disp.log",
  "tag": "LogFlight",
  "style": "flightlog",
  "op": null,
  "kind": "instr",
  "cat": "display",
  "hasId": true,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.message"
    },
    {
      "kind": "b",
      "fixed": true,
      "labelKey": "arg.newline"
    }
  ],
  "labelKey": "blk.disp.log"
}
```

### `craft.switch` — Switch Active Craft

```json
{
  "id": "craft.switch",
  "tag": "SwitchCraft",
  "style": "switch-craft",
  "op": null,
  "kind": "instr",
  "cat": "craft",
  "hasId": true,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.target"
    }
  ],
  "labelKey": "blk.craft.switch"
}
```

### `ui.userinput` — Ask User for Input

```json
{
  "id": "ui.userinput",
  "tag": "UserInput",
  "style": "user-input",
  "op": null,
  "kind": "instr",
  "cat": "misc",
  "hasId": true,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.title"
    },
    {
      "kind": "t",
      "labelKey": "arg.prompt"
    }
  ],
  "labelKey": "blk.ui.userinput"
}
```

### `part.pa.setact` — Set Part Activated

```json
{
  "id": "part.pa.setact",
  "tag": "SetCraftProperty",
  "style": "set-part",
  "op": null,
  "kind": "instr",
  "cat": "part",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Part.SetActivated"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.partid"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.pa.setact"
}
```

### `part.pa.setfocus` — Set Part Focus

```json
{
  "id": "part.pa.setfocus",
  "tag": "SetCraftProperty",
  "style": "set-part",
  "op": null,
  "kind": "instr",
  "cat": "part",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Part.SetFocused"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.partid"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.pa.setfocus"
}
```

### `part.pa.setname` — Set Part Name

```json
{
  "id": "part.pa.setname",
  "tag": "SetCraftProperty",
  "style": "set-part",
  "op": null,
  "kind": "instr",
  "cat": "part",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Part.SetName"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.partid"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.pa.setname"
}
```

### `part.pa.explode` — Explode Part

```json
{
  "id": "part.pa.explode",
  "tag": "SetCraftProperty",
  "style": "set-part",
  "op": null,
  "kind": "instr",
  "cat": "part",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Part.SetExplode"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.partid"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.pa.explode"
}
```

### `part.pa.fueltransfer` — Part: Fuel Transfer

```json
{
  "id": "part.pa.fueltransfer",
  "tag": "SetCraftProperty",
  "style": "set-part",
  "op": null,
  "kind": "instr",
  "cat": "part",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Part.FuelTransfer"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.partid"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.pa.fueltransfer"
}
```

### `sound.freq` — Note Frequency

```json
{
  "id": "sound.freq",
  "tag": "CraftProperty",
  "style": "note-frequency",
  "op": null,
  "kind": "expr",
  "cat": "sound",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Sound.Frequency"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.note"
    },
    {
      "kind": "n",
      "labelKey": "arg.octave"
    }
  ],
  "labelKey": "blk.sound.freq"
}
```

### `sound.beep` — Play Beep

```json
{
  "id": "sound.beep",
  "tag": "SetCraftProperty",
  "style": "play-beep",
  "op": null,
  "kind": "instr",
  "cat": "sound",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Sound.Beep"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.frequency"
    },
    {
      "kind": "e",
      "labelKey": "arg.duration"
    },
    {
      "kind": "e",
      "labelKey": "arg.volume"
    }
  ],
  "labelKey": "blk.sound.beep"
}
```

### `cp.alt` — Altitude AGL (above ground)

```json
{
  "id": "cp.alt",
  "tag": "CraftProperty",
  "style": "prop-altitude",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Altitude.AGL"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.alt"
}
```

### `cp.asl` — Altitude ASL (above sea)

```json
{
  "id": "cp.asl",
  "tag": "CraftProperty",
  "style": "prop-altitude",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Altitude.ASL"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.asl"
}
```

### `cp.asf` — Altitude ASF (above surface feature)

```json
{
  "id": "cp.asf",
  "tag": "CraftProperty",
  "style": "prop-altitude",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Altitude.ASF"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.asf"
}
```

### `cp.vel` — Surface velocity

```json
{
  "id": "cp.vel",
  "tag": "CraftProperty",
  "style": "prop-velocity",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Vel.SurfaceVelocity"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.vel"
}
```

### `cp.vorb` — Orbit velocity

```json
{
  "id": "cp.vorb",
  "tag": "CraftProperty",
  "style": "prop-velocity",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Vel.OrbitVelocity"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.vorb"
}
```

### `cp.vvert` — Vertical surface velocity

```json
{
  "id": "cp.vvert",
  "tag": "CraftProperty",
  "style": "prop-velocity",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Vel.VerticalSurfaceVelocity"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.vvert"
}
```

### `cp.vlat` — Lateral surface velocity

```json
{
  "id": "cp.vlat",
  "tag": "CraftProperty",
  "style": "prop-velocity",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Vel.LateralSurfaceVelocity"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.vlat"
}
```

### `cp.acc` — Acceleration

```json
{
  "id": "cp.acc",
  "tag": "CraftProperty",
  "style": "prop-velocity",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Vel.Acceleration"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.acc"
}
```

### `cp.angvel` — Angular velocity

```json
{
  "id": "cp.angvel",
  "tag": "CraftProperty",
  "style": "prop-velocity",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Vel.AngularVelocity"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.angvel"
}
```

### `cp.drag` — Drag

```json
{
  "id": "cp.drag",
  "tag": "CraftProperty",
  "style": "prop-velocity",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Vel.Drag"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.drag"
}
```

### `cp.grav` — Gravity vector

```json
{
  "id": "cp.grav",
  "tag": "CraftProperty",
  "style": "prop-velocity",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Vel.Gravity"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.grav"
}
```

### `cp.mach` — Mach number

```json
{
  "id": "cp.mach",
  "tag": "CraftProperty",
  "style": "prop-velocity",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Vel.MachNumber"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.mach"
}
```

### `cp.twr` — Thrust-to-weight ratio

```json
{
  "id": "cp.twr",
  "tag": "CraftProperty",
  "style": "prop-performance",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Performance.TWR"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.twr"
}
```

### `cp.mass` — Mass

```json
{
  "id": "cp.mass",
  "tag": "CraftProperty",
  "style": "prop-performance",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Performance.Mass"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.mass"
}
```

### `cp.dmass` — Dry mass

```json
{
  "id": "cp.dmass",
  "tag": "CraftProperty",
  "style": "prop-performance",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Performance.DryMass"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.dmass"
}
```

### `cp.fmass` — Fuel mass

```json
{
  "id": "cp.fmass",
  "tag": "CraftProperty",
  "style": "prop-performance",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Performance.FuelMass"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.fmass"
}
```

### `cp.thrust` — Current engine thrust

```json
{
  "id": "cp.thrust",
  "tag": "CraftProperty",
  "style": "prop-performance",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Performance.CurrentEngineThrust"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.thrust"
}
```

### `cp.maxthrust` — Max active engine thrust

```json
{
  "id": "cp.maxthrust",
  "tag": "CraftProperty",
  "style": "prop-performance",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Performance.MaxActiveEngineThrust"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.maxthrust"
}
```

### `cp.isp` — Current Isp

```json
{
  "id": "cp.isp",
  "tag": "CraftProperty",
  "style": "prop-performance",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Performance.CurrentIsp"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.isp"
}
```

### `cp.dv` — Stage delta-V

```json
{
  "id": "cp.dv",
  "tag": "CraftProperty",
  "style": "prop-performance",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Performance.StageDeltaV"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.dv"
}
```

### `cp.burnt` — Burn time

```json
{
  "id": "cp.burnt",
  "tag": "CraftProperty",
  "style": "prop-performance",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Performance.BurnTime"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.burnt"
}
```

### `cp.hdg` — Craft heading

```json
{
  "id": "cp.hdg",
  "tag": "CraftProperty",
  "style": "prop-nav",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Nav.CraftHeading"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.hdg"
}
```

### `cp.pitch` — Pitch angle

```json
{
  "id": "cp.pitch",
  "tag": "CraftProperty",
  "style": "prop-nav",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Nav.Pitch"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.pitch"
}
```

### `cp.aoa` — Angle of attack

```json
{
  "id": "cp.aoa",
  "tag": "CraftProperty",
  "style": "prop-nav",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Nav.AngleOfAttack"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.aoa"
}
```

### `cp.slp` — Side slip angle

```json
{
  "id": "cp.slp",
  "tag": "CraftProperty",
  "style": "prop-nav",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Nav.SideSlip"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.slp"
}
```

### `cp.apos` — Autopilot pitch

```json
{
  "id": "cp.apos",
  "tag": "CraftProperty",
  "style": "prop-nav",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Nav.AutopilotPitch"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.apos"
}
```

### `cp.ahdg` — Autopilot heading

```json
{
  "id": "cp.ahdg",
  "tag": "CraftProperty",
  "style": "prop-nav",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Nav.AutopilotHeading"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.ahdg"
}
```

### `cp.pos` — Position (PCI)

```json
{
  "id": "cp.pos",
  "tag": "CraftProperty",
  "style": "prop-nav",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Nav.Position"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.pos"
}
```

### `cp.dir` — Craft direction vector

```json
{
  "id": "cp.dir",
  "tag": "CraftProperty",
  "style": "prop-nav",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Nav.CraftDirection"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.dir"
}
```

### `cp.right` — Craft right vector

```json
{
  "id": "cp.right",
  "tag": "CraftProperty",
  "style": "prop-nav",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Nav.CraftRight"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.right"
}
```

### `cp.up` — Craft up vector

```json
{
  "id": "cp.up",
  "tag": "CraftProperty",
  "style": "prop-nav",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Nav.CraftUp"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.up"
}
```

### `cp.north` — North vector

```json
{
  "id": "cp.north",
  "tag": "CraftProperty",
  "style": "prop-nav",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Nav.North"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.north"
}
```

### `cp.east` — East vector

```json
{
  "id": "cp.east",
  "tag": "CraftProperty",
  "style": "prop-nav",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Nav.East"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.east"
}
```

### `cp.bank` — Bank Angle

```json
{
  "id": "cp.bank",
  "tag": "CraftProperty",
  "style": "prop-nav",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Nav.BankAngle"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.bank"
}
```

### `cp.tpos` — Target position

```json
{
  "id": "cp.tpos",
  "tag": "CraftProperty",
  "style": "prop-nav",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Target.Position"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.tpos"
}
```

### `cp.tvel` — Target velocity

```json
{
  "id": "cp.tvel",
  "tag": "CraftProperty",
  "style": "prop-velocity",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Target.Velocity"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.tvel"
}
```

### `cp.tname` — Target name

```json
{
  "id": "cp.tname",
  "tag": "CraftProperty",
  "style": "prop-name",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Target.Name"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.tname"
}
```

### `cp.tplnt` — Target planet

```json
{
  "id": "cp.tplnt",
  "tag": "CraftProperty",
  "style": "prop-name",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Target.Planet"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.tplnt"
}
```

### `cp.fuel` — Fuel in stage

```json
{
  "id": "cp.fuel",
  "tag": "CraftProperty",
  "style": "prop-fuel",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Fuel.FuelInStage"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.fuel"
}
```

### `cp.bat` — Battery charge

```json
{
  "id": "cp.bat",
  "tag": "CraftProperty",
  "style": "prop-fuel",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Fuel.Battery"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.bat"
}
```

### `cp.mono` — Monopropellant

```json
{
  "id": "cp.mono",
  "tag": "CraftProperty",
  "style": "prop-fuel",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Fuel.Mono"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.mono"
}
```

### `cp.fall` — Fuel in all stages

```json
{
  "id": "cp.fall",
  "tag": "CraftProperty",
  "style": "prop-fuel",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Fuel.AllStages"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.fall"
}
```

### `cp.atmd` — Air density

```json
{
  "id": "cp.atmd",
  "tag": "CraftProperty",
  "style": "prop-atmosphere",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Atmosphere.AirDensity"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.atmd"
}
```

### `cp.atmp` — Air pressure

```json
{
  "id": "cp.atmp",
  "tag": "CraftProperty",
  "style": "prop-atmosphere",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Atmosphere.AirPressure"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.atmp"
}
```

### `cp.snd` — Speed of sound

```json
{
  "id": "cp.snd",
  "tag": "CraftProperty",
  "style": "prop-atmosphere",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Atmosphere.SpeedOfSound"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.snd"
}
```

### `cp.temp` — Temperature

```json
{
  "id": "cp.temp",
  "tag": "CraftProperty",
  "style": "prop-atmosphere",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Atmosphere.Temperature"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.temp"
}
```

### `cp.aelem` — Elements

```json
{
  "id": "cp.aelem",
  "tag": "CraftProperty",
  "style": "prop-atmosphere",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Atmosphere.Elements"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.aelem"
}
```

### `cp.acom` — Composition

```json
{
  "id": "cp.acom",
  "tag": "CraftProperty",
  "style": "prop-atmosphere",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Atmosphere.Composition"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.acom"
}
```

### `cp.incl` — Orbit inclination

```json
{
  "id": "cp.incl",
  "tag": "CraftProperty",
  "style": "prop-orbit",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Orbit.Inclination"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.incl"
}
```

### `cp.ecc` — Orbit eccentricity

```json
{
  "id": "cp.ecc",
  "tag": "CraftProperty",
  "style": "prop-orbit",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Orbit.Eccentricity"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.ecc"
}
```

### `cp.oapo` — Apoapsis

```json
{
  "id": "cp.oapo",
  "tag": "CraftProperty",
  "style": "prop-orbit",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Orbit.Apoapsis"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.oapo"
}
```

### `cp.operi` — Periapsis

```json
{
  "id": "cp.operi",
  "tag": "CraftProperty",
  "style": "prop-orbit",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Orbit.Periapsis"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.operi"
}
```

### `cp.otta` — Time To Apoapsis

```json
{
  "id": "cp.otta",
  "tag": "CraftProperty",
  "style": "prop-orbit",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Orbit.TimeToApoapsis"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.otta"
}
```

### `cp.ottp` — Time To Periapsis

```json
{
  "id": "cp.ottp",
  "tag": "CraftProperty",
  "style": "prop-orbit",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Orbit.TimeToPeriapsis"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.ottp"
}
```

### `cp.operiod` — Period

```json
{
  "id": "cp.operiod",
  "tag": "CraftProperty",
  "style": "prop-orbit",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Orbit.Period"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.operiod"
}
```

### `cp.fdt` — Frame delta time

```json
{
  "id": "cp.fdt",
  "tag": "CraftProperty",
  "style": "prop-time",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Time.FrameDeltaTime"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.fdt"
}
```

### `cp.rt` — Real time

```json
{
  "id": "cp.rt",
  "tag": "CraftProperty",
  "style": "prop-time",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Time.RealTime"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.rt"
}
```

### `cp.tsl` — Time since launch

```json
{
  "id": "cp.tsl",
  "tag": "CraftProperty",
  "style": "prop-time",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Time.TimeSinceLaunch"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.tsl"
}
```

### `cp.tt` — Total time

```json
{
  "id": "cp.tt",
  "tag": "CraftProperty",
  "style": "prop-time",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Time.TotalTime"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.tt"
}
```

### `cp.warp` — Time warp factor

```json
{
  "id": "cp.warp",
  "tag": "CraftProperty",
  "style": "prop-time",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Time.WarpAmount"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.warp"
}
```

### `cp.stage` — Current stage

```json
{
  "id": "cp.stage",
  "tag": "CraftProperty",
  "style": "prop-misc",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Misc.Stage"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.stage"
}
```

### `cp.nstg` — Number of stages

```json
{
  "id": "cp.nstg",
  "tag": "CraftProperty",
  "style": "prop-misc",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Misc.NumStages"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.nstg"
}
```

### `cp.grnd` — Is grounded

```json
{
  "id": "cp.grnd",
  "tag": "CraftProperty",
  "style": "prop-misc",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Misc.Grounded"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.grnd"
}
```

### `cp.solar` — Solar radiation

```json
{
  "id": "cp.solar",
  "tag": "CraftProperty",
  "style": "prop-misc",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Misc.SolarRadiation"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.solar"
}
```

### `cp.ppit` — Autopilot PID pitch

```json
{
  "id": "cp.ppit",
  "tag": "CraftProperty",
  "style": "prop-misc",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Misc.PidPitch"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.ppit"
}
```

### `cp.prol` — Autopilot PID roll

```json
{
  "id": "cp.prol",
  "tag": "CraftProperty",
  "style": "prop-misc",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Misc.PidRoll"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.prol"
}
```

### `cp.cpos` — Camera position

```json
{
  "id": "cp.cpos",
  "tag": "CraftProperty",
  "style": "prop-misc",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Misc.CameraPosition"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.cpos"
}
```

### `cp.cpnt` — Camera pointing

```json
{
  "id": "cp.cpnt",
  "tag": "CraftProperty",
  "style": "prop-misc",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Misc.CameraPointing"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.cpnt"
}
```

### `cp.cup` — Camera up vector

```json
{
  "id": "cp.cup",
  "tag": "CraftProperty",
  "style": "prop-misc",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Misc.CameraUp"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.cup"
}
```

### `cp.cname` — Craft name

```json
{
  "id": "cp.cname",
  "tag": "CraftProperty",
  "style": "prop-name",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Name.Craft"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.cname"
}
```

### `cp.pname` — Orbited planet name

```json
{
  "id": "cp.pname",
  "tag": "CraftProperty",
  "style": "prop-name",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Orbit.Planet"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.pname"
}
```

### `cp.in.thr` — Throttle input

```json
{
  "id": "cp.in.thr",
  "tag": "CraftProperty",
  "style": "prop-input",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Input.Throttle"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.in.thr"
}
```

### `cp.in.pit` — Pitch input

```json
{
  "id": "cp.in.pit",
  "tag": "CraftProperty",
  "style": "prop-input",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Input.Pitch"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.in.pit"
}
```

### `cp.in.rol` — Roll input

```json
{
  "id": "cp.in.rol",
  "tag": "CraftProperty",
  "style": "prop-input",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Input.Roll"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.in.rol"
}
```

### `cp.in.yaw` — Yaw input

```json
{
  "id": "cp.in.yaw",
  "tag": "CraftProperty",
  "style": "prop-input",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Input.Yaw"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.in.yaw"
}
```

### `cp.in.brk` — Brake input

```json
{
  "id": "cp.in.brk",
  "tag": "CraftProperty",
  "style": "prop-input",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Input.Brake"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.in.brk"
}
```

### `cp.in.s1` — Slider 1 input

```json
{
  "id": "cp.in.s1",
  "tag": "CraftProperty",
  "style": "prop-input",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Input.Slider1"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.in.s1"
}
```

### `cp.in.s2` — Slider 2 input

```json
{
  "id": "cp.in.s2",
  "tag": "CraftProperty",
  "style": "prop-input",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Input.Slider2"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.in.s2"
}
```

### `cp.in.s3` — Slider 3 input

```json
{
  "id": "cp.in.s3",
  "tag": "CraftProperty",
  "style": "prop-input",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Input.Slider3"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.in.s3"
}
```

### `cp.in.s4` — Slider 4 input

```json
{
  "id": "cp.in.s4",
  "tag": "CraftProperty",
  "style": "prop-input",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Input.Slider4"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.in.s4"
}
```

### `cp.in.tx` — Translate forward input

```json
{
  "id": "cp.in.tx",
  "tag": "CraftProperty",
  "style": "prop-input",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Input.TranslateForward"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.in.tx"
}
```

### `cp.in.ty` — Translate right input

```json
{
  "id": "cp.in.ty",
  "tag": "CraftProperty",
  "style": "prop-input",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Input.TranslateRight"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.in.ty"
}
```

### `cp.in.tz` — Translate up input

```json
{
  "id": "cp.in.tz",
  "tag": "CraftProperty",
  "style": "prop-input",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Input.TranslateUp"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.in.tz"
}
```

### `cp.in.tm` — Translation mode

```json
{
  "id": "cp.in.tm",
  "tag": "CraftProperty",
  "style": "prop-input",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Input.TranslationMode"
    }
  ],
  "slots": [],
  "labelKey": "blk.cp.in.tm"
}
```

### `cp.craft.alt` — Craft: altitude

```json
{
  "id": "cp.craft.alt",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.Altitude"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.alt"
}
```

### `cp.craft.apo` — Craft: apoapsis

```json
{
  "id": "cp.craft.apo",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.Apoapsis"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.apo"
}
```

### `cp.craft.apot` — Craft: time to apoapsis

```json
{
  "id": "cp.craft.apot",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.ApoapsisTime"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.apot"
}
```

### `cp.craft.ecc` — Craft: eccentricity

```json
{
  "id": "cp.craft.ecc",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.Eccentricity"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.ecc"
}
```

### `cp.craft.inc` — Craft: inclination

```json
{
  "id": "cp.craft.inc",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.Inclination"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.inc"
}
```

### `cp.craft.mass` — Craft: mass

```json
{
  "id": "cp.craft.mass",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.Mass"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.mass"
}
```

### `cp.craft.peri` — Craft: periapsis

```json
{
  "id": "cp.craft.peri",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.Periapsis"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.peri"
}
```

### `cp.craft.perit` — Craft: time to periapsis

```json
{
  "id": "cp.craft.perit",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.PeriapsisTime"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.perit"
}
```

### `cp.craft.period` — Craft: orbital period

```json
{
  "id": "cp.craft.period",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.Period"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.period"
}
```

### `cp.craft.sma` — Craft: semi-major axis

```json
{
  "id": "cp.craft.sma",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.SemiMajorAxis"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.sma"
}
```

### `cp.craft.smm` — Craft: semi-minor axis

```json
{
  "id": "cp.craft.smm",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.SemiMinorAxis"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.smm"
}
```

### `cp.craft.ta` — Craft: true anomaly

```json
{
  "id": "cp.craft.ta",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.TrueAnomaly"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.ta"
}
```

### `cp.craft.ma` — Craft: mean anomaly

```json
{
  "id": "cp.craft.ma",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.MeanAnomaly"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.ma"
}
```

### `cp.craft.mm` — Craft: mean motion

```json
{
  "id": "cp.craft.mm",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.MeanMotion"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.mm"
}
```

### `cp.craft.ra` — Craft: right ascension

```json
{
  "id": "cp.craft.ra",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.RightAscension"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.ra"
}
```

### `cp.craft.pa` — Craft: argument of periapsis

```json
{
  "id": "cp.craft.pa",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.PeriapsisArgument"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.pa"
}
```

### `cp.craft.vel` — Craft: velocity

```json
{
  "id": "cp.craft.vel",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.Velocity"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.vel"
}
```

### `cp.craft.pos` — Craft: position

```json
{
  "id": "cp.craft.pos",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.Position"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.pos"
}
```

### `cp.craft.planet` — Craft: planet

```json
{
  "id": "cp.craft.planet",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.Planet"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.planet"
}
```

### `cp.craft.gnd` — Craft: is grounded

```json
{
  "id": "cp.craft.gnd",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.Grounded"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.gnd"
}
```

### `cp.craft.dest` — Craft: is destroyed

```json
{
  "id": "cp.craft.dest",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.Destroyed"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.dest"
}
```

### `cp.craft.ispl` — Craft: is player controlled

```json
{
  "id": "cp.craft.ispl",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.IsPlayer"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.ispl"
}
```

### `cp.craft.pcnt` — Craft: part count

```json
{
  "id": "cp.craft.pcnt",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.PartCount"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.pcnt"
}
```

### `cp.craft.bmax` — Craft: bounds max

```json
{
  "id": "cp.craft.bmax",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.BoundMax"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.bmax"
}
```

### `cp.craft.bmin` — Craft: bounds min

```json
{
  "id": "cp.craft.bmin",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.BoundMin"
    }
  ],
  "slots": [
    {
      "kind": "craftid",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.bmin"
}
```

### `cp.craft.id2n` — Craft ID to name

```json
{
  "id": "cp.craft.id2n",
  "tag": "CraftProperty",
  "style": "craft",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.IDToName"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.craftid"
    }
  ],
  "labelKey": "blk.cp.craft.id2n"
}
```

### `cp.craft.n2id` — Craft name to ID

```json
{
  "id": "cp.craft.n2id",
  "tag": "CraftProperty",
  "style": "craft-id",
  "op": null,
  "kind": "expr",
  "cat": "craft",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Craft.NameToID"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.craftname"
    }
  ],
  "labelKey": "blk.cp.craft.n2id"
}
```

### `cp.part.act` — Part: is activated

```json
{
  "id": "cp.part.act",
  "tag": "CraftProperty",
  "style": "part",
  "op": null,
  "kind": "expr",
  "cat": "part",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Part.Activated"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.partid"
    }
  ],
  "labelKey": "blk.cp.part.act"
}
```

### `cp.part.drag` — Part: drag

```json
{
  "id": "cp.part.drag",
  "tag": "CraftProperty",
  "style": "part",
  "op": null,
  "kind": "expr",
  "cat": "part",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Part.Drag"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.partid"
    }
  ],
  "labelKey": "blk.cp.part.drag"
}
```

### `cp.part.dmass` — Part: dry mass

```json
{
  "id": "cp.part.dmass",
  "tag": "CraftProperty",
  "style": "part",
  "op": null,
  "kind": "expr",
  "cat": "part",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Part.DryMass"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.partid"
    }
  ],
  "labelKey": "blk.cp.part.dmass"
}
```

### `cp.part.mass` — Part: mass

```json
{
  "id": "cp.part.mass",
  "tag": "CraftProperty",
  "style": "part",
  "op": null,
  "kind": "expr",
  "cat": "part",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Part.Mass"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.partid"
    }
  ],
  "labelKey": "blk.cp.part.mass"
}
```

### `cp.part.wmass` — Part: wet mass

```json
{
  "id": "cp.part.wmass",
  "tag": "CraftProperty",
  "style": "part",
  "op": null,
  "kind": "expr",
  "cat": "part",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Part.WetMass"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.partid"
    }
  ],
  "labelKey": "blk.cp.part.wmass"
}
```

### `cp.part.temp` — Part: temperature

```json
{
  "id": "cp.part.temp",
  "tag": "CraftProperty",
  "style": "part",
  "op": null,
  "kind": "expr",
  "cat": "part",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Part.Temperature"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.partid"
    }
  ],
  "labelKey": "blk.cp.part.temp"
}
```

### `cp.part.under` — Part: Under Water

```json
{
  "id": "cp.part.under",
  "tag": "CraftProperty",
  "style": "part",
  "op": null,
  "kind": "expr",
  "cat": "part",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Part.UnderWater"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.partid"
    }
  ],
  "labelKey": "blk.cp.part.under"
}
```

### `cp.part.type` — Part: type

```json
{
  "id": "cp.part.type",
  "tag": "CraftProperty",
  "style": "part",
  "op": null,
  "kind": "expr",
  "cat": "part",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Part.PartType"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.partid"
    }
  ],
  "labelKey": "blk.cp.part.type"
}
```

### `cp.part.pos` — Part: position

```json
{
  "id": "cp.part.pos",
  "tag": "CraftProperty",
  "style": "part",
  "op": null,
  "kind": "expr",
  "cat": "part",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Part.Position"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.partid"
    }
  ],
  "labelKey": "blk.cp.part.pos"
}
```

### `cp.part.this` — This part ID

```json
{
  "id": "cp.part.this",
  "tag": "CraftProperty",
  "style": "part",
  "op": null,
  "kind": "expr",
  "cat": "part",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Part.ThisID"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.partid"
    }
  ],
  "labelKey": "blk.cp.part.this"
}
```

### `cp.part.maxid` — Max part ID

```json
{
  "id": "cp.part.maxid",
  "tag": "CraftProperty",
  "style": "part",
  "op": null,
  "kind": "expr",
  "cat": "part",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Part.MaxID"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.partid"
    }
  ],
  "labelKey": "blk.cp.part.maxid"
}
```

### `cp.part.minid` — Min part ID

```json
{
  "id": "cp.part.minid",
  "tag": "CraftProperty",
  "style": "part",
  "op": null,
  "kind": "expr",
  "cat": "part",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Part.MinID"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.partid"
    }
  ],
  "labelKey": "blk.cp.part.minid"
}
```

### `cp.part.id2n` — Part ID to name

```json
{
  "id": "cp.part.id2n",
  "tag": "CraftProperty",
  "style": "part",
  "op": null,
  "kind": "expr",
  "cat": "part",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Part.IDToName"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.partid"
    }
  ],
  "labelKey": "blk.cp.part.id2n"
}
```

### `cp.part.n2id` — Part name to ID

```json
{
  "id": "cp.part.n2id",
  "tag": "CraftProperty",
  "style": "part-id",
  "op": null,
  "kind": "expr",
  "cat": "part",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Part.NameToID"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.partname"
    }
  ],
  "labelKey": "blk.cp.part.n2id"
}
```

### `cp.part.l2p` — Part local to PCI vector

```json
{
  "id": "cp.part.l2p",
  "tag": "CraftProperty",
  "style": "part-transform",
  "op": null,
  "kind": "expr",
  "cat": "part",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Part.LocalToPci"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.partid"
    },
    {
      "kind": "v",
      "labelKey": "arg.point"
    }
  ],
  "labelKey": "blk.cp.part.l2p"
}
```

### `cp.part.p2l` — Part PCI to local vector

```json
{
  "id": "cp.part.p2l",
  "tag": "CraftProperty",
  "style": "part-transform",
  "op": null,
  "kind": "expr",
  "cat": "part",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Part.PciToLocal"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.partid"
    },
    {
      "kind": "v",
      "labelKey": "arg.point"
    }
  ],
  "labelKey": "blk.cp.part.p2l"
}
```

### `planet.apoapsis` — Planet Apoapsis

```json
{
  "id": "planet.apoapsis",
  "tag": "Planet",
  "style": "planet",
  "op": "apoapsis",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.apoapsis"
}
```

### `planet.apoapsistime` — Planet Apoapsis Time

```json
{
  "id": "planet.apoapsistime",
  "tag": "Planet",
  "style": "planet",
  "op": "apoapsistime",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.apoapsistime"
}
```

### `planet.periapsis` — Planet Periapsis

```json
{
  "id": "planet.periapsis",
  "tag": "Planet",
  "style": "planet",
  "op": "periapsis",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.periapsis"
}
```

### `planet.periapsistime` — Planet Periapsis Time

```json
{
  "id": "planet.periapsistime",
  "tag": "Planet",
  "style": "planet",
  "op": "periapsistime",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.periapsistime"
}
```

### `planet.semimajoraxis` — Planet Semi-Major Axis

```json
{
  "id": "planet.semimajoraxis",
  "tag": "Planet",
  "style": "planet",
  "op": "semimajoraxis",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.semimajoraxis"
}
```

### `planet.semiminoraxis` — Planet Semi-Minor Axis

```json
{
  "id": "planet.semiminoraxis",
  "tag": "Planet",
  "style": "planet",
  "op": "semiminoraxis",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.semiminoraxis"
}
```

### `planet.eccentricity` — Planet Eccentricity

```json
{
  "id": "planet.eccentricity",
  "tag": "Planet",
  "style": "planet",
  "op": "eccentricity",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.eccentricity"
}
```

### `planet.inclination` — Planet Inclination

```json
{
  "id": "planet.inclination",
  "tag": "Planet",
  "style": "planet",
  "op": "inclination",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.inclination"
}
```

### `planet.meananomaly` — Planet Mean Anomaly

```json
{
  "id": "planet.meananomaly",
  "tag": "Planet",
  "style": "planet",
  "op": "meananomaly",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.meananomaly"
}
```

### `planet.meanmotion` — Planet Mean Motion

```json
{
  "id": "planet.meanmotion",
  "tag": "Planet",
  "style": "planet",
  "op": "meanmotion",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.meanmotion"
}
```

### `planet.trueanomaly` — Planet True Anomaly

```json
{
  "id": "planet.trueanomaly",
  "tag": "Planet",
  "style": "planet",
  "op": "trueanomaly",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.trueanomaly"
}
```

### `planet.rightascension` — Planet Right Ascension

```json
{
  "id": "planet.rightascension",
  "tag": "Planet",
  "style": "planet",
  "op": "rightascension",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.rightascension"
}
```

### `planet.periapsisargument` — Planet Argument of Periapsis

```json
{
  "id": "planet.periapsisargument",
  "tag": "Planet",
  "style": "planet",
  "op": "periapsisargument",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.periapsisargument"
}
```

### `planet.period` — Planet Period

```json
{
  "id": "planet.period",
  "tag": "Planet",
  "style": "planet",
  "op": "period",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.period"
}
```

### `planet.mass` — Planet Mass

```json
{
  "id": "planet.mass",
  "tag": "Planet",
  "style": "planet",
  "op": "mass",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.mass"
}
```

### `planet.day` — Planet Day Length

```json
{
  "id": "planet.day",
  "tag": "Planet",
  "style": "planet",
  "op": "day",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.day"
}
```

### `planet.year` — Planet Year Length

```json
{
  "id": "planet.year",
  "tag": "Planet",
  "style": "planet",
  "op": "year",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.year"
}
```

### `planet.radius` — Planet: radius

```json
{
  "id": "planet.radius",
  "tag": "Planet",
  "style": "planet",
  "op": "radius",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.radius"
}
```

### `planet.atmosphereElements` — Planet: atmosphere elements

```json
{
  "id": "planet.atmosphereElements",
  "tag": "Planet",
  "style": "planet",
  "op": "atmosphereElements",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.atmosphereElements"
}
```

### `planet.atmosphereComposition` — Planet: atmosphere composition

```json
{
  "id": "planet.atmosphereComposition",
  "tag": "Planet",
  "style": "planet",
  "op": "atmosphereComposition",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.atmosphereComposition"
}
```

### `planet.hydrosphereElement` — Planet: hydrosphere element

```json
{
  "id": "planet.hydrosphereElement",
  "tag": "Planet",
  "style": "planet",
  "op": "hydrosphereElement",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.hydrosphereElement"
}
```

### `planet.hydrosphereDensity` — Planet: hydrosphere density

```json
{
  "id": "planet.hydrosphereDensity",
  "tag": "Planet",
  "style": "planet",
  "op": "hydrosphereDensity",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.hydrosphereDensity"
}
```

### `planet.atmosphereDensity` — Planet Atmosphere Density

```json
{
  "id": "planet.atmosphereDensity",
  "tag": "Planet",
  "style": "planet",
  "op": "atmosphereDensity",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.atmosphereDensity"
}
```

### `planet.atmosphereHeight` — Planet Atmosphere Height

```json
{
  "id": "planet.atmosphereHeight",
  "tag": "Planet",
  "style": "planet",
  "op": "atmosphereHeight",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.atmosphereHeight"
}
```

### `planet.atmosphereScale` — Planet Atmosphere Scale

```json
{
  "id": "planet.atmosphereScale",
  "tag": "Planet",
  "style": "planet",
  "op": "atmosphereScale",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.atmosphereScale"
}
```

### `planet.soiradius` — Planet SOI Radius

```json
{
  "id": "planet.soiradius",
  "tag": "Planet",
  "style": "planet",
  "op": "soiradius",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.soiradius"
}
```

### `planet.hasTerrain` — Planet Has Terrain

```json
{
  "id": "planet.hasTerrain",
  "tag": "Planet",
  "style": "planet",
  "op": "hasTerrain",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.hasTerrain"
}
```

### `planet.parent` — Planet Parent

```json
{
  "id": "planet.parent",
  "tag": "Planet",
  "style": "planet",
  "op": "parent",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.parent"
}
```

### `planet.childPlanets` — Planet Children

```json
{
  "id": "planet.childPlanets",
  "tag": "Planet",
  "style": "planet",
  "op": "childPlanets",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.childPlanets"
}
```

### `planet.crafts` — Planet Crafts

```json
{
  "id": "planet.crafts",
  "tag": "Planet",
  "style": "planet",
  "op": "crafts",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.crafts"
}
```

### `planet.craftids` — Planet Craft IDs

```json
{
  "id": "planet.craftids",
  "tag": "Planet",
  "style": "planet",
  "op": "craftids",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.craftids"
}
```

### `planet.structures` — Planet Structures

```json
{
  "id": "planet.structures",
  "tag": "Planet",
  "style": "planet",
  "op": "structures",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.structures"
}
```

### `planet.solarPosition` — Planet Solar Position

```json
{
  "id": "planet.solarPosition",
  "tag": "Planet",
  "style": "planet",
  "op": "solarPosition",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.solarPosition"
}
```

### `planet.velocity` — Planet Velocity

```json
{
  "id": "planet.velocity",
  "tag": "Planet",
  "style": "planet",
  "op": "velocity",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.planetname"
    }
  ],
  "labelKey": "blk.planet.velocity"
}
```

### `planet.pos` — Planet Position (World)

```json
{
  "id": "planet.pos",
  "tag": "Planet",
  "style": "planet-to-position",
  "op": "toPosition",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "v",
      "labelKey": "arg.vector"
    }
  ],
  "labelKey": "blk.planet.pos"
}
```

### `planet.posasl` — Planet Position (Over Sea)

```json
{
  "id": "planet.posasl",
  "tag": "Planet",
  "style": "planet-to-position-asl",
  "op": "toPositionOverSea",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "v",
      "labelKey": "arg.vector"
    }
  ],
  "labelKey": "blk.planet.posasl"
}
```

### `planet.llagl` — Planet Lat/Long (AGL)

```json
{
  "id": "planet.llagl",
  "tag": "Planet",
  "style": "planet-to-lat-long-agl",
  "op": "toLatLongAgl",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "v",
      "labelKey": "arg.vector"
    }
  ],
  "labelKey": "blk.planet.llagl"
}
```

### `planet.llasl` — Planet Lat/Long (ASL)

```json
{
  "id": "planet.llasl",
  "tag": "Planet",
  "style": "planet-to-lat-long-asl",
  "op": "toLatLongAsl",
  "kind": "expr",
  "cat": "planet",
  "hasId": false,
  "slots": [
    {
      "kind": "v",
      "labelKey": "arg.vector"
    }
  ],
  "labelKey": "blk.planet.llasl"
}
```

### `terrain.color` — Terrain color at position

```json
{
  "id": "terrain.color",
  "tag": "CraftProperty",
  "style": "terrain-query",
  "op": null,
  "kind": "expr",
  "cat": "misc",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Terrain.Color"
    }
  ],
  "slots": [
    {
      "kind": "v",
      "labelKey": "arg.point"
    }
  ],
  "labelKey": "blk.terrain.color"
}
```

### `terrain.height` — Terrain height at position

```json
{
  "id": "terrain.height",
  "tag": "CraftProperty",
  "style": "terrain-query",
  "op": null,
  "kind": "expr",
  "cat": "misc",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Terrain.Height"
    }
  ],
  "slots": [
    {
      "kind": "v",
      "labelKey": "arg.point"
    }
  ],
  "labelKey": "blk.terrain.height"
}
```

### `terrain.raycast` — Raycast hit info

```json
{
  "id": "terrain.raycast",
  "tag": "CraftProperty",
  "style": "raycast-query",
  "op": null,
  "kind": "expr",
  "cat": "misc",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Raycast"
    }
  ],
  "slots": [
    {
      "kind": "v",
      "labelKey": "arg.from"
    },
    {
      "kind": "v",
      "labelKey": "arg.to"
    }
  ],
  "labelKey": "blk.terrain.raycast"
}
```

### `op.random` — Random (op.random)

```json
{
  "id": "op.random",
  "tag": "BinaryOp",
  "style": "op-random",
  "op": "rand",
  "kind": "expr",
  "cat": "math",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.min"
    },
    {
      "kind": "e",
      "labelKey": "arg.max"
    }
  ],
  "labelKey": "blk.op.random"
}
```

### `mfd.create.Ellipse` — Create ellipse widget

```json
{
  "id": "mfd.create.Ellipse",
  "tag": "SetCraftProperty",
  "style": "create-mfd-widget",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Create.Ellipse"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.create.Ellipse"
}
```

### `mfd.create.Label` — Create label widget

```json
{
  "id": "mfd.create.Label",
  "tag": "SetCraftProperty",
  "style": "create-mfd-widget",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Create.Label"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.create.Label"
}
```

### `mfd.create.Line` — Create line widget

```json
{
  "id": "mfd.create.Line",
  "tag": "SetCraftProperty",
  "style": "create-mfd-widget",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Create.Line"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.create.Line"
}
```

### `mfd.create.RadialGauge` — Create radial gauge widget

```json
{
  "id": "mfd.create.RadialGauge",
  "tag": "SetCraftProperty",
  "style": "create-mfd-widget",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Create.RadialGauge"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.create.RadialGauge"
}
```

### `mfd.create.Rectangle` — Create rectangle widget

```json
{
  "id": "mfd.create.Rectangle",
  "tag": "SetCraftProperty",
  "style": "create-mfd-widget",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Create.Rectangle"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.create.Rectangle"
}
```

### `mfd.create.Texture` — Create texture widget

```json
{
  "id": "mfd.create.Texture",
  "tag": "SetCraftProperty",
  "style": "create-mfd-widget",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Create.Texture"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.create.Texture"
}
```

### `mfd.create.Navball` — Create navball widget

```json
{
  "id": "mfd.create.Navball",
  "tag": "SetCraftProperty",
  "style": "create-mfd-widget",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Create.Navball"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.create.Navball"
}
```

### `mfd.create.Map` — Create map widget

```json
{
  "id": "mfd.create.Map",
  "tag": "SetCraftProperty",
  "style": "create-mfd-widget",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Create.Map"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.create.Map"
}
```

### `mfd.set.pos` — Set widget position

```json
{
  "id": "mfd.set.pos",
  "tag": "SetCraftProperty",
  "style": "set-mfd-widget",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.SetPosition"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.set.pos"
}
```

### `mfd.set.ap` — Set anchored position

```json
{
  "id": "mfd.set.ap",
  "tag": "SetCraftProperty",
  "style": "set-mfd-widget",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.SetAnchoredPosition"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.set.ap"
}
```

### `mfd.set.amn` — Set anchor min

```json
{
  "id": "mfd.set.amn",
  "tag": "SetCraftProperty",
  "style": "set-mfd-widget",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.SetAnchorMin"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.set.amn"
}
```

### `mfd.set.amx` — Set anchor max

```json
{
  "id": "mfd.set.amx",
  "tag": "SetCraftProperty",
  "style": "set-mfd-widget",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.SetAnchorMax"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.set.amx"
}
```

### `mfd.set.color` — Set widget color

```json
{
  "id": "mfd.set.color",
  "tag": "SetCraftProperty",
  "style": "set-mfd-widget",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.SetColor"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.set.color"
}
```

### `mfd.set.opacity` — Set widget opacity

```json
{
  "id": "mfd.set.opacity",
  "tag": "SetCraftProperty",
  "style": "set-mfd-widget",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.SetOpacity"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.set.opacity"
}
```

### `mfd.set.parent` — Set widget parent

```json
{
  "id": "mfd.set.parent",
  "tag": "SetCraftProperty",
  "style": "set-mfd-widget",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.SetParent"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.set.parent"
}
```

### `mfd.set.pivot` — Set widget pivot

```json
{
  "id": "mfd.set.pivot",
  "tag": "SetCraftProperty",
  "style": "set-mfd-widget",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.SetPivot"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.set.pivot"
}
```

### `mfd.set.rotation` — Set widget rotation

```json
{
  "id": "mfd.set.rotation",
  "tag": "SetCraftProperty",
  "style": "set-mfd-widget",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.SetRotation"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.set.rotation"
}
```

### `mfd.set.scale` — Set widget scale

```json
{
  "id": "mfd.set.scale",
  "tag": "SetCraftProperty",
  "style": "set-mfd-widget",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.SetScale"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.set.scale"
}
```

### `mfd.set.size` — Set widget size

```json
{
  "id": "mfd.set.size",
  "tag": "SetCraftProperty",
  "style": "set-mfd-widget",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.SetSize"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.set.size"
}
```

### `mfd.set.visible` — Set widget visible

```json
{
  "id": "mfd.set.visible",
  "tag": "SetCraftProperty",
  "style": "set-mfd-widget",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.SetVisible"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.set.visible"
}
```

### `mfd.anchor.left` — Set anchor: Left

```json
{
  "id": "mfd.anchor.left",
  "tag": "SetCraftProperty",
  "style": "set-mfd-anchor",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Widget.SetAnchor.Left"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.anchor.left"
}
```

### `mfd.anchor.center` — Set anchor: Center

```json
{
  "id": "mfd.anchor.center",
  "tag": "SetCraftProperty",
  "style": "set-mfd-anchor",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Widget.SetAnchor.Center"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.anchor.center"
}
```

### `mfd.anchor.right` — Set anchor: Right

```json
{
  "id": "mfd.anchor.right",
  "tag": "SetCraftProperty",
  "style": "set-mfd-anchor",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Widget.SetAnchor.Right"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.anchor.right"
}
```

### `mfd.anchor.topleft` — Set anchor: Top Left

```json
{
  "id": "mfd.anchor.topleft",
  "tag": "SetCraftProperty",
  "style": "set-mfd-anchor",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Widget.SetAnchor.TopLeft"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.anchor.topleft"
}
```

### `mfd.anchor.topcenter` — Set anchor: Top Center

```json
{
  "id": "mfd.anchor.topcenter",
  "tag": "SetCraftProperty",
  "style": "set-mfd-anchor",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Widget.SetAnchor.TopCenter"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.anchor.topcenter"
}
```

### `mfd.anchor.topright` — Set anchor: Top Right

```json
{
  "id": "mfd.anchor.topright",
  "tag": "SetCraftProperty",
  "style": "set-mfd-anchor",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Widget.SetAnchor.TopRight"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.anchor.topright"
}
```

### `mfd.anchor.bottomleft` — Set anchor: Bottom Left

```json
{
  "id": "mfd.anchor.bottomleft",
  "tag": "SetCraftProperty",
  "style": "set-mfd-anchor",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Widget.SetAnchor.BottomLeft"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.anchor.bottomleft"
}
```

### `mfd.anchor.bottomcenter` — Set anchor: Bottom Center

```json
{
  "id": "mfd.anchor.bottomcenter",
  "tag": "SetCraftProperty",
  "style": "set-mfd-anchor",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Widget.SetAnchor.BottomCenter"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.anchor.bottomcenter"
}
```

### `mfd.anchor.bottomright` — Set anchor: Bottom Right

```json
{
  "id": "mfd.anchor.bottomright",
  "tag": "SetCraftProperty",
  "style": "set-mfd-anchor",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Widget.SetAnchor.BottomRight"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.anchor.bottomright"
}
```

### `mfd.label.fontsize` — Set label font size

```json
{
  "id": "mfd.label.fontsize",
  "tag": "SetCraftProperty",
  "style": "set-mfd-label",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Label.SetFontSize"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.label.fontsize"
}
```

### `mfd.label.autosize` — Set label auto-size

```json
{
  "id": "mfd.label.autosize",
  "tag": "SetCraftProperty",
  "style": "set-mfd-label",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Label.SetAutoSize"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.label.autosize"
}
```

### `mfd.label.text` — Set label text

```json
{
  "id": "mfd.label.text",
  "tag": "SetCraftProperty",
  "style": "set-mfd-label",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Label.SetText"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.label.text"
}
```

### `mfd.align.left` — Align label: Left

```json
{
  "id": "mfd.align.left",
  "tag": "SetCraftProperty",
  "style": "set-mfd-alignment",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Label.SetAlignment.Left"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.align.left"
}
```

### `mfd.align.center` — Align label: Center

```json
{
  "id": "mfd.align.center",
  "tag": "SetCraftProperty",
  "style": "set-mfd-alignment",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Label.SetAlignment.Center"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.align.center"
}
```

### `mfd.align.right` — Align label: Right

```json
{
  "id": "mfd.align.right",
  "tag": "SetCraftProperty",
  "style": "set-mfd-alignment",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Label.SetAlignment.Right"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.align.right"
}
```

### `mfd.align.topleft` — Align label: Top Left

```json
{
  "id": "mfd.align.topleft",
  "tag": "SetCraftProperty",
  "style": "set-mfd-alignment",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Label.SetAlignment.TopLeft"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.align.topleft"
}
```

### `mfd.align.topcenter` — Align label: Top Center

```json
{
  "id": "mfd.align.topcenter",
  "tag": "SetCraftProperty",
  "style": "set-mfd-alignment",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Label.SetAlignment.TopCenter"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.align.topcenter"
}
```

### `mfd.align.topright` — Align label: Top Right

```json
{
  "id": "mfd.align.topright",
  "tag": "SetCraftProperty",
  "style": "set-mfd-alignment",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Label.SetAlignment.TopRight"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.align.topright"
}
```

### `mfd.align.bottomleft` — Align label: Bottom Left

```json
{
  "id": "mfd.align.bottomleft",
  "tag": "SetCraftProperty",
  "style": "set-mfd-alignment",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Label.SetAlignment.BottomLeft"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.align.bottomleft"
}
```

### `mfd.align.bottomcenter` — Align label: Bottom Center

```json
{
  "id": "mfd.align.bottomcenter",
  "tag": "SetCraftProperty",
  "style": "set-mfd-alignment",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Label.SetAlignment.BottomCenter"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.align.bottomcenter"
}
```

### `mfd.align.bottomright` — Align label: Bottom Right

```json
{
  "id": "mfd.align.bottomright",
  "tag": "SetCraftProperty",
  "style": "set-mfd-alignment",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Label.SetAlignment.BottomRight"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.align.bottomright"
}
```

### `mfd.gauge.bg` — Set gauge background color

```json
{
  "id": "mfd.gauge.bg",
  "tag": "SetCraftProperty",
  "style": "set-mfd-gauge",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Gauge.SetBackgroundColor"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.gauge.bg"
}
```

### `mfd.gauge.fill` — Set gauge fill color

```json
{
  "id": "mfd.gauge.fill",
  "tag": "SetCraftProperty",
  "style": "set-mfd-gauge",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Gauge.SetFillColor"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.gauge.fill"
}
```

### `mfd.gauge.text` — Set gauge text

```json
{
  "id": "mfd.gauge.text",
  "tag": "SetCraftProperty",
  "style": "set-mfd-gauge",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Gauge.SetText"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.gauge.text"
}
```

### `mfd.gauge.textcolor` — Set gauge text color

```json
{
  "id": "mfd.gauge.textcolor",
  "tag": "SetCraftProperty",
  "style": "set-mfd-gauge",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Gauge.SetTextColor"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.gauge.textcolor"
}
```

### `mfd.gauge.value` — Set gauge value

```json
{
  "id": "mfd.gauge.value",
  "tag": "SetCraftProperty",
  "style": "set-mfd-gauge",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Gauge.SetValue"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.gauge.value"
}
```

### `mfd.sprite.fillamount` — Set sprite fill amount

```json
{
  "id": "mfd.sprite.fillamount",
  "tag": "SetCraftProperty",
  "style": "set-mfd-sprite",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Sprite.SetFillAmount"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.sprite.fillamount"
}
```

### `mfd.sprite.fillmethod` — Set sprite fill method

```json
{
  "id": "mfd.sprite.fillmethod",
  "tag": "SetCraftProperty",
  "style": "set-mfd-sprite",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Sprite.SetFillMethod"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.sprite.fillmethod"
}
```

### `mfd.sprite.icon` — Set sprite icon

```json
{
  "id": "mfd.sprite.icon",
  "tag": "SetCraftProperty",
  "style": "set-mfd-sprite",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Sprite.SetIcon"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.sprite.icon"
}
```

### `mfd.line.length` — Set line length

```json
{
  "id": "mfd.line.length",
  "tag": "SetCraftProperty",
  "style": "set-mfd-line",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Line.SetLength"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.line.length"
}
```

### `mfd.line.thickness` — Set line thickness

```json
{
  "id": "mfd.line.thickness",
  "tag": "SetCraftProperty",
  "style": "set-mfd-line",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Line.SetThickness"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.line.thickness"
}
```

### `mfd.line.points` — Set line points list

```json
{
  "id": "mfd.line.points",
  "tag": "SetCraftProperty",
  "style": "set-mfd-line-points",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Line.SetLinePoints"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "t",
      "labelKey": "arg.point1"
    },
    {
      "kind": "t",
      "labelKey": "arg.point2"
    }
  ],
  "labelKey": "blk.mfd.line.points"
}
```

### `mfd.navball.top` — Set navball top color

```json
{
  "id": "mfd.navball.top",
  "tag": "SetCraftProperty",
  "style": "set-mfd-navball",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Navball.TopColor"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.navball.top"
}
```

### `mfd.navball.bottom` — Set navball bottom color

```json
{
  "id": "mfd.navball.bottom",
  "tag": "SetCraftProperty",
  "style": "set-mfd-navball",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Navball.BottomColor"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.value"
    }
  ],
  "labelKey": "blk.mfd.navball.bottom"
}
```

### `mfd.tex.init` — Initialize texture

```json
{
  "id": "mfd.tex.init",
  "tag": "SetCraftProperty",
  "style": "set-mfd-texture-initialize",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Texture.Initialize"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.width"
    },
    {
      "kind": "e",
      "labelKey": "arg.height"
    }
  ],
  "labelKey": "blk.mfd.tex.init"
}
```

### `mfd.tex.setpixel` — Set texture pixel

```json
{
  "id": "mfd.tex.setpixel",
  "tag": "SetCraftProperty",
  "style": "set-mfd-texture-setpixel",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Texture.SetPixel"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.x"
    },
    {
      "kind": "e",
      "labelKey": "arg.y"
    },
    {
      "kind": "v",
      "labelKey": "arg.color"
    }
  ],
  "labelKey": "blk.mfd.tex.setpixel"
}
```

### `mfd.tex.drawline` — Texture: draw line

```json
{
  "id": "mfd.tex.drawline",
  "tag": "SetCraftProperty",
  "style": "set-mfd-texture-drawline",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Texture.DrawLine"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.x1"
    },
    {
      "kind": "e",
      "labelKey": "arg.y1"
    },
    {
      "kind": "e",
      "labelKey": "arg.x2"
    },
    {
      "kind": "e",
      "labelKey": "arg.y2"
    },
    {
      "kind": "v",
      "labelKey": "arg.color"
    }
  ],
  "labelKey": "blk.mfd.tex.drawline"
}
```

### `mfd.tex.drawbox` — Texture: draw box

```json
{
  "id": "mfd.tex.drawbox",
  "tag": "SetCraftProperty",
  "style": "set-mfd-texture-drawbox",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Texture.DrawBox"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.x1"
    },
    {
      "kind": "e",
      "labelKey": "arg.y1"
    },
    {
      "kind": "e",
      "labelKey": "arg.x2"
    },
    {
      "kind": "e",
      "labelKey": "arg.y2"
    },
    {
      "kind": "v",
      "labelKey": "arg.color"
    }
  ],
  "labelKey": "blk.mfd.tex.drawbox"
}
```

### `mfd.tex.drawtri` — Texture: draw triangle

```json
{
  "id": "mfd.tex.drawtri",
  "tag": "SetCraftProperty",
  "style": "set-mfd-texture-drawtri",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Texture.DrawTri"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "v",
      "labelKey": "arg.v1"
    },
    {
      "kind": "v",
      "labelKey": "arg.v2"
    },
    {
      "kind": "v",
      "labelKey": "arg.color"
    }
  ],
  "labelKey": "blk.mfd.tex.drawtri"
}
```

### `mfd.order.front` — Bring widget to front

```json
{
  "id": "mfd.order.front",
  "tag": "SetCraftProperty",
  "style": "set-mfd-order-front",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Order.SendToFront"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "t",
      "labelKey": "arg.target"
    }
  ],
  "labelKey": "blk.mfd.order.front"
}
```

### `mfd.order.back` — Send widget to back

```json
{
  "id": "mfd.order.back",
  "tag": "SetCraftProperty",
  "style": "set-mfd-order-back",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Order.SendToBack"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "t",
      "labelKey": "arg.target"
    }
  ],
  "labelKey": "blk.mfd.order.back"
}
```

### `mfd.event.drag` — On widget drag - send message

```json
{
  "id": "mfd.event.drag",
  "tag": "SetCraftProperty",
  "style": "set-mfd-event",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Event.SetDrag"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "t",
      "labelKey": "arg.message"
    },
    {
      "kind": "t",
      "labelKey": "arg.data"
    }
  ],
  "labelKey": "blk.mfd.event.drag"
}
```

### `mfd.event.down` — On pointer down - send message

```json
{
  "id": "mfd.event.down",
  "tag": "SetCraftProperty",
  "style": "set-mfd-event",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Event.SetPointerDown"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "t",
      "labelKey": "arg.message"
    },
    {
      "kind": "t",
      "labelKey": "arg.data"
    }
  ],
  "labelKey": "blk.mfd.event.down"
}
```

### `mfd.event.up` — On pointer up - send message

```json
{
  "id": "mfd.event.up",
  "tag": "SetCraftProperty",
  "style": "set-mfd-event",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Event.SetPointerUp"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "t",
      "labelKey": "arg.message"
    },
    {
      "kind": "t",
      "labelKey": "arg.data"
    }
  ],
  "labelKey": "blk.mfd.event.up"
}
```

### `mfd.event.click` — On pointer click - send message

```json
{
  "id": "mfd.event.click",
  "tag": "SetCraftProperty",
  "style": "set-mfd-event",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Event.SetPointerClick"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "t",
      "labelKey": "arg.message"
    },
    {
      "kind": "t",
      "labelKey": "arg.data"
    }
  ],
  "labelKey": "blk.mfd.event.click"
}
```

### `mfd.destroy` — Destroy widget

```json
{
  "id": "mfd.destroy",
  "tag": "SetCraftProperty",
  "style": "destroy-mfd-widget",
  "op": null,
  "kind": "instr",
  "cat": "mfd",
  "hasId": true,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Destroy"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfd.destroy"
}
```

### `mfdq.widget.exists` — Widget exists?

```json
{
  "id": "mfdq.widget.exists",
  "tag": "CraftProperty",
  "style": "prop-mfd-widget",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Exists"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.widget.exists"
}
```

### `mfdq.widget.pos` — Widget position

```json
{
  "id": "mfdq.widget.pos",
  "tag": "CraftProperty",
  "style": "prop-mfd-widget",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Position"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.widget.pos"
}
```

### `mfdq.widget.ap` — Widget anchored position

```json
{
  "id": "mfdq.widget.ap",
  "tag": "CraftProperty",
  "style": "prop-mfd-widget",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.AnchoredPosition"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.widget.ap"
}
```

### `mfdq.widget.amn` — Widget anchor min

```json
{
  "id": "mfdq.widget.amn",
  "tag": "CraftProperty",
  "style": "prop-mfd-widget",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.AnchorMin"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.widget.amn"
}
```

### `mfdq.widget.amx` — Widget anchor max

```json
{
  "id": "mfdq.widget.amx",
  "tag": "CraftProperty",
  "style": "prop-mfd-widget",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.AnchorMax"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.widget.amx"
}
```

### `mfdq.widget.pivot` — Widget pivot

```json
{
  "id": "mfdq.widget.pivot",
  "tag": "CraftProperty",
  "style": "prop-mfd-widget",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Pivot"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.widget.pivot"
}
```

### `mfdq.widget.parent` — Widget parent

```json
{
  "id": "mfdq.widget.parent",
  "tag": "CraftProperty",
  "style": "prop-mfd-widget",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Parent"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.widget.parent"
}
```

### `mfdq.widget.rotation` — Widget rotation

```json
{
  "id": "mfdq.widget.rotation",
  "tag": "CraftProperty",
  "style": "prop-mfd-widget",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Rotation"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.widget.rotation"
}
```

### `mfdq.widget.scale` — Widget scale

```json
{
  "id": "mfdq.widget.scale",
  "tag": "CraftProperty",
  "style": "prop-mfd-widget",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Scale"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.widget.scale"
}
```

### `mfdq.widget.size` — Widget size

```json
{
  "id": "mfdq.widget.size",
  "tag": "CraftProperty",
  "style": "prop-mfd-widget",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Size"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.widget.size"
}
```

### `mfdq.widget.visible` — Widget is visible?

```json
{
  "id": "mfdq.widget.visible",
  "tag": "CraftProperty",
  "style": "prop-mfd-widget",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Visible"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.widget.visible"
}
```

### `mfdq.widget.color` — Widget color

```json
{
  "id": "mfdq.widget.color",
  "tag": "CraftProperty",
  "style": "prop-mfd-widget",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Color"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.widget.color"
}
```

### `mfdq.label.text` — Label text

```json
{
  "id": "mfdq.label.text",
  "tag": "CraftProperty",
  "style": "prop-mfd-label",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Label.Text"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.label.text"
}
```

### `mfdq.label.fontsize` — Label font size

```json
{
  "id": "mfdq.label.fontsize",
  "tag": "CraftProperty",
  "style": "prop-mfd-label",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Label.FontSize"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.label.fontsize"
}
```

### `mfdq.label.autosize` — Label auto-size

```json
{
  "id": "mfdq.label.autosize",
  "tag": "CraftProperty",
  "style": "prop-mfd-label",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Label.AutoSize"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.label.autosize"
}
```

### `mfdq.label.align` — Label alignment

```json
{
  "id": "mfdq.label.align",
  "tag": "CraftProperty",
  "style": "prop-mfd-label",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Label.Alignment"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.label.align"
}
```

### `mfdq.sprite.fillamount` — Sprite fill amount

```json
{
  "id": "mfdq.sprite.fillamount",
  "tag": "CraftProperty",
  "style": "prop-mfd-sprite",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Sprite.FillAmount"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.sprite.fillamount"
}
```

### `mfdq.sprite.fillmethod` — Sprite fill method

```json
{
  "id": "mfdq.sprite.fillmethod",
  "tag": "CraftProperty",
  "style": "prop-mfd-sprite",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Sprite.FillMethod"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.sprite.fillmethod"
}
```

### `mfdq.sprite.icon` — Sprite icon

```json
{
  "id": "mfdq.sprite.icon",
  "tag": "CraftProperty",
  "style": "prop-mfd-sprite",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Sprite.Icon"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.sprite.icon"
}
```

### `mfdq.gauge.bg` — Gauge background color

```json
{
  "id": "mfdq.gauge.bg",
  "tag": "CraftProperty",
  "style": "prop-mfd-gauge",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Gauge.BackgroundColor"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.gauge.bg"
}
```

### `mfdq.gauge.fill` — Gauge fill color

```json
{
  "id": "mfdq.gauge.fill",
  "tag": "CraftProperty",
  "style": "prop-mfd-gauge",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Gauge.FillColor"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.gauge.fill"
}
```

### `mfdq.gauge.text` — Gauge text

```json
{
  "id": "mfdq.gauge.text",
  "tag": "CraftProperty",
  "style": "prop-mfd-gauge",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Gauge.Text"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.gauge.text"
}
```

### `mfdq.gauge.textcolor` — Gauge text color

```json
{
  "id": "mfdq.gauge.textcolor",
  "tag": "CraftProperty",
  "style": "prop-mfd-gauge",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Gauge.TextColor"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.gauge.textcolor"
}
```

### `mfdq.gauge.value` — Gauge value

```json
{
  "id": "mfdq.gauge.value",
  "tag": "CraftProperty",
  "style": "prop-mfd-gauge",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Gauge.Value"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.gauge.value"
}
```

### `mfdq.tex.getpixel` — Get texture pixel color

```json
{
  "id": "mfdq.tex.getpixel",
  "tag": "CraftProperty",
  "style": "prop-mfd-texture-getpixel",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Texture.GetPixel"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "e",
      "labelKey": "arg.x"
    },
    {
      "kind": "e",
      "labelKey": "arg.y"
    }
  ],
  "labelKey": "blk.mfdq.tex.getpixel"
}
```

### `mfdq.pos.d2l` — Display to local position

```json
{
  "id": "mfdq.pos.d2l",
  "tag": "CraftProperty",
  "style": "prop-mfd-pos",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.DisplayToLocal"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "t",
      "labelKey": "arg.xy"
    }
  ],
  "labelKey": "blk.mfdq.pos.d2l"
}
```

### `mfdq.pos.l2d` — Local to display position

```json
{
  "id": "mfdq.pos.l2d",
  "tag": "CraftProperty",
  "style": "prop-mfd-pos",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.LocaltoDisplay"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    },
    {
      "kind": "t",
      "labelKey": "arg.xy"
    }
  ],
  "labelKey": "blk.mfdq.pos.l2d"
}
```

### `mfdq.event.drag` — Event message: widget drag

```json
{
  "id": "mfdq.event.drag",
  "tag": "CraftProperty",
  "style": "prop-mfd-event",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Event.Drag"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.event.drag"
}
```

### `mfdq.event.down` — Event message: pointer down

```json
{
  "id": "mfdq.event.down",
  "tag": "CraftProperty",
  "style": "prop-mfd-event",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Event.PointerDown"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.event.down"
}
```

### `mfdq.event.up` — Event message: pointer up

```json
{
  "id": "mfdq.event.up",
  "tag": "CraftProperty",
  "style": "prop-mfd-event",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Event.PointerUp"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.event.up"
}
```

### `mfdq.event.click` — Event message: pointer click

```json
{
  "id": "mfdq.event.click",
  "tag": "CraftProperty",
  "style": "prop-mfd-event",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.Event.PointerClick"
    }
  ],
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.widgetname"
    }
  ],
  "labelKey": "blk.mfdq.event.click"
}
```

### `mfd.screensize` — MFD Screen Size

```json
{
  "id": "mfd.screensize",
  "tag": "CraftProperty",
  "style": "prop-mfd-widget",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.ScreenSize"
    }
  ],
  "slots": [],
  "labelKey": "blk.mfd.screensize"
}
```

### `const.vector` — Vector Constant

```json
{
  "id": "const.vector",
  "tag": "Constant",
  "style": null,
  "op": null,
  "kind": "expr",
  "cat": "const",
  "hasId": false,
  "attrs": [
    {
      "name": "vector",
      "type": "text",
      "default": "(0, 0, 0)"
    }
  ],
  "slots": [],
  "labelKey": "blk.const.vector"
}
```

### `ag.query` — Activation Group State

```json
{
  "id": "ag.query",
  "tag": "ActivationGroup",
  "style": "activation-group",
  "op": null,
  "kind": "expr",
  "cat": "input",
  "hasId": false,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.agnumber"
    }
  ],
  "labelKey": "blk.ag.query"
}
```

### `msg.log` — Log Message

```json
{
  "id": "msg.log",
  "tag": "LogMessage",
  "style": "log",
  "op": null,
  "kind": "instr",
  "cat": "display",
  "hasId": true,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.message"
    }
  ],
  "labelKey": "blk.msg.log"
}
```

### `target.set` — Set Target

```json
{
  "id": "target.set",
  "tag": "SetTarget",
  "style": "set-target",
  "op": null,
  "kind": "instr",
  "cat": "craft",
  "hasId": true,
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.target"
    }
  ],
  "labelKey": "blk.target.set"
}
```

### `msg.speak` — Speak

```json
{
  "id": "msg.speak",
  "tag": "Speak",
  "style": "speak",
  "op": null,
  "kind": "instr",
  "cat": "message",
  "hasId": true,
  "slots": [
    {
      "kind": "t",
      "labelKey": "arg.text"
    },
    {
      "kind": "n",
      "labelKey": "arg.pitch"
    },
    {
      "kind": "n",
      "labelKey": "arg.rate"
    }
  ],
  "labelKey": "blk.msg.speak"
}
```

### `input.locknavvec` — Lock Nav Sphere (Vector)

```json
{
  "id": "input.locknavvec",
  "tag": "LockNavSphere",
  "style": "lock-nav-sphere-vector",
  "op": null,
  "kind": "instr",
  "cat": "input",
  "hasId": true,
  "attrs": [
    {
      "name": "indicatorType",
      "type": "fixed",
      "value": "Vector"
    }
  ],
  "slots": [
    {
      "kind": "v",
      "labelKey": "arg.vector"
    }
  ],
  "labelKey": "blk.input.locknavvec"
}
```

### `sound.playbeep` — Play Beep (Waveform)

```json
{
  "id": "sound.playbeep",
  "tag": "PlayBeep",
  "style": "play-beep-waveform",
  "op": null,
  "kind": "instr",
  "cat": "sound",
  "hasId": true,
  "attrs": [
    {
      "name": "waveform",
      "type": "select",
      "options": [
        [
          "Sine",
          "wf.sine"
        ],
        [
          "Square",
          "wf.square"
        ],
        [
          "Saw",
          "wf.saw"
        ],
        [
          "Triangle",
          "wf.triangle"
        ],
        [
          "Noise",
          "wf.noise"
        ]
      ],
      "default": "Sine"
    }
  ],
  "slots": [
    {
      "kind": "n",
      "labelKey": "arg.frequency"
    },
    {
      "kind": "n",
      "labelKey": "arg.volume"
    },
    {
      "kind": "n",
      "labelKey": "arg.duration"
    }
  ],
  "labelKey": "blk.sound.playbeep"
}
```

### `custom.instr` — Custom Instruction (Definition)

```json
{
  "id": "custom.instr",
  "tag": "CustomInstruction",
  "style": "custom-instruction",
  "op": null,
  "kind": "instr",
  "cat": "misc",
  "hasId": true,
  "attrs": [
    {
      "name": "callFormat",
      "type": "text",
      "default": ""
    },
    {
      "name": "format",
      "type": "text",
      "default": ""
    },
    {
      "name": "name",
      "type": "text",
      "default": ""
    }
  ],
  "slots": [],
  "labelKey": "blk.custom.instr"
}
```

### `custom.expr` — Custom Expression (Definition)

```json
{
  "id": "custom.expr",
  "tag": "CustomExpression",
  "style": "custom-expression",
  "op": null,
  "kind": "expr",
  "cat": "misc",
  "hasId": false,
  "attrs": [
    {
      "name": "callFormat",
      "type": "text",
      "default": ""
    },
    {
      "name": "format",
      "type": "text",
      "default": ""
    },
    {
      "name": "name",
      "type": "text",
      "default": ""
    }
  ],
  "slots": [],
  "variadicSlot": {
    "kind": "e",
    "labelKey": "arg.value",
    "min": 0
  },
  "labelKey": "blk.custom.expr"
}
```

### `call.instr` — Call Custom Instruction

```json
{
  "id": "call.instr",
  "tag": "CallCustomInstruction",
  "style": "call-custom-instruction",
  "op": null,
  "kind": "instr",
  "cat": "misc",
  "hasId": true,
  "attrs": [
    {
      "name": "call",
      "type": "text",
      "default": ""
    }
  ],
  "slots": [],
  "variadicSlot": {
    "kind": "e",
    "labelKey": "arg.value",
    "min": 0
  },
  "labelKey": "blk.call.instr"
}
```

### `call.expr` — Call Custom Expression

```json
{
  "id": "call.expr",
  "tag": "CallCustomExpression",
  "style": "call-custom-expression",
  "op": null,
  "kind": "expr",
  "cat": "misc",
  "hasId": false,
  "attrs": [
    {
      "name": "call",
      "type": "text",
      "default": ""
    }
  ],
  "slots": [],
  "variadicSlot": {
    "kind": "e",
    "labelKey": "arg.value",
    "min": 0
  },
  "labelKey": "blk.call.expr"
}
```

## 16. Exact Block/Retro definition differences

Comparison is by stable ID, not array position. Both flavors have 401 definitions; exactly the six records below differ. In particular, Block screen size uses a `CraftProperty` shape while Retro uses `MfdScreen`. These source-specific shapes must not be silently declared equivalent for import. The shared DSL `_Screen` shorthand emits the selected flavor's node.

### `ctl.for`

Block IDE definition:

```json
{
  "id": "ctl.for",
  "tag": "For",
  "style": "for",
  "op": null,
  "kind": "instr",
  "cat": "control",
  "hasId": true,
  "attrs": [
    {
      "name": "var",
      "type": "text",
      "default": "i"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.start"
    },
    {
      "kind": "e",
      "labelKey": "arg.end"
    },
    {
      "kind": "e",
      "labelKey": "arg.step"
    },
    {
      "kind": "body",
      "labelKey": "arg.loop"
    }
  ],
  "labelKey": "blk.ctl.for"
}
```

Retro definition:

```json
{
  "id": "ctl.for",
  "tag": "For",
  "style": "for",
  "op": null,
  "kind": "instr",
  "cat": "control",
  "hasId": true,
  "attrs": [
    {
      "name": "var",
      "type": "fixed",
      "value": "i"
    }
  ],
  "slots": [
    {
      "kind": "e",
      "labelKey": "arg.start"
    },
    {
      "kind": "e",
      "labelKey": "arg.end"
    },
    {
      "kind": "e",
      "labelKey": "arg.step"
    },
    {
      "kind": "body",
      "labelKey": "arg.loop"
    }
  ],
  "labelKey": "blk.ctl.for"
}
```

### `var.ref`

Block IDE definition:

```json
{
  "id": "var.ref",
  "tag": "Variable",
  "style": null,
  "op": null,
  "kind": "expr",
  "cat": "variable",
  "hasId": false,
  "attrs": [
    {
      "name": "list",
      "type": "fixed",
      "value": "false"
    },
    {
      "name": "local",
      "type": "fixed",
      "value": "false"
    },
    {
      "name": "variableName",
      "type": "text",
      "default": "x"
    }
  ],
  "slots": [],
  "labelKey": "blk.var.ref"
}
```

Retro definition:

```json
{
  "id": "var.ref",
  "tag": "Variable",
  "style": null,
  "op": null,
  "kind": "expr",
  "cat": "variable",
  "hasId": false,
  "attrs": [
    {
      "name": "list",
      "type": "fixed",
      "value": "false"
    },
    {
      "name": "local",
      "type": "text",
      "default": "false"
    },
    {
      "name": "variableName",
      "type": "text",
      "default": "x"
    }
  ],
  "slots": [],
  "labelKey": "blk.var.ref"
}
```

### `var.ref.local`

Block IDE definition:

```json
{
  "id": "var.ref.local",
  "tag": "Variable",
  "style": null,
  "op": null,
  "kind": "expr",
  "cat": "variable",
  "hasId": false,
  "attrs": [
    {
      "name": "list",
      "type": "fixed",
      "value": "false"
    },
    {
      "name": "local",
      "type": "fixed",
      "value": "true"
    },
    {
      "name": "variableName",
      "type": "text",
      "default": "i"
    }
  ],
  "slots": [],
  "labelKey": "blk.var.ref.local"
}
```

Retro definition:

```json
{
  "id": "var.ref.local",
  "tag": "Variable",
  "style": null,
  "op": null,
  "kind": "expr",
  "cat": "variable",
  "hasId": false,
  "attrs": [
    {
      "name": "list",
      "type": "fixed",
      "value": "false"
    },
    {
      "name": "local",
      "type": "fixed",
      "value": "true"
    },
    {
      "name": "variableName",
      "type": "text",
      "default": "x"
    }
  ],
  "slots": [],
  "labelKey": "blk.var.ref"
}
```

### `var.ref.list`

Block IDE definition:

```json
{
  "id": "var.ref.list",
  "tag": "Variable",
  "style": null,
  "op": null,
  "kind": "expr",
  "cat": "variable",
  "hasId": false,
  "attrs": [
    {
      "name": "list",
      "type": "fixed",
      "value": "true"
    },
    {
      "name": "local",
      "type": "fixed",
      "value": "false"
    },
    {
      "name": "variableName",
      "type": "text",
      "default": "list"
    }
  ],
  "slots": [],
  "labelKey": "blk.var.ref"
}
```

Retro definition:

```json
{
  "id": "var.ref.list",
  "tag": "Variable",
  "style": null,
  "op": null,
  "kind": "expr",
  "cat": "variable",
  "hasId": false,
  "attrs": [
    {
      "name": "list",
      "type": "fixed",
      "value": "true"
    },
    {
      "name": "local",
      "type": "text",
      "default": "false"
    },
    {
      "name": "variableName",
      "type": "text",
      "default": "x"
    }
  ],
  "slots": [],
  "labelKey": "blk.var.ref"
}
```

### `var.ref.list.local`

Block IDE definition:

```json
{
  "id": "var.ref.list.local",
  "tag": "Variable",
  "style": null,
  "op": null,
  "kind": "expr",
  "cat": "variable",
  "hasId": false,
  "attrs": [
    {
      "name": "list",
      "type": "fixed",
      "value": "true"
    },
    {
      "name": "local",
      "type": "fixed",
      "value": "true"
    },
    {
      "name": "variableName",
      "type": "text",
      "default": "list"
    }
  ],
  "slots": [],
  "labelKey": "blk.var.ref"
}
```

Retro definition:

```json
{
  "id": "var.ref.list.local",
  "tag": "Variable",
  "style": null,
  "op": null,
  "kind": "expr",
  "cat": "variable",
  "hasId": false,
  "attrs": [
    {
      "name": "list",
      "type": "fixed",
      "value": "true"
    },
    {
      "name": "local",
      "type": "fixed",
      "value": "true"
    },
    {
      "name": "variableName",
      "type": "text",
      "default": "x"
    }
  ],
  "slots": [],
  "labelKey": "blk.var.ref"
}
```

### `mfd.screensize`

Block IDE definition:

```json
{
  "id": "mfd.screensize",
  "tag": "CraftProperty",
  "style": "prop-mfd-widget",
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "attrs": [
    {
      "name": "property",
      "type": "fixed",
      "value": "Mfd.ScreenSize"
    }
  ],
  "slots": [],
  "labelKey": "blk.mfd.screensize"
}
```

Retro definition:

```json
{
  "id": "mfd.screensize",
  "tag": "MfdScreen",
  "style": null,
  "op": null,
  "kind": "expr",
  "cat": "mfd",
  "hasId": false,
  "slots": [],
  "labelKey": "blk.mfd.screensize"
}
```

## 17. English label-key dictionary

Raw definitions refer to label keys for blocks, slots, and option display names. The following map resolves them into English. These strings are display labels, not XML element names, XML attribute values, or semantic discriminators.

```json
{
  "blk.ev.flightstart": "On Flight Start",
  "blk.ev.receivemsg": "On Receive Message",
  "arg.channel": "Channel",
  "blk.ev.docked": "On Docked",
  "blk.ev.changesoi": "On SOI Change",
  "blk.ev.partexplode": "On Part Explode",
  "blk.ev.partcollision": "On Part Collision",
  "blk.ctl.waituntil": "Wait Until",
  "arg.condition": "Condition",
  "blk.ctl.if": "If",
  "arg.then": "Then",
  "blk.ctl.elseif": "Else If",
  "blk.ctl.else": "Else",
  "arg.always": "always",
  "blk.ctl.while": "While",
  "arg.loop": "Loop Body",
  "blk.ctl.break": "Break",
  "blk.ctl.activatestage": "Activate Stage",
  "blk.ctl.waitseconds": "Wait Seconds",
  "arg.seconds": "Seconds",
  "blk.ctl.repeat": "Repeat N Times",
  "arg.count": "Count",
  "blk.ctl.for": "For Loop",
  "arg.start": "Start",
  "arg.end": "End",
  "arg.step": "Step",
  "blk.misc.comment": "Comment",
  "arg.comment": "Comment",
  "blk.var.set": "Set Variable",
  "arg.variable": "Variable",
  "arg.value": "Value",
  "blk.var.change": "Change Variable",
  "arg.delta": "Delta",
  "blk.var.setlist": "Create List",
  "blk.var.ref": "Variable",
  "blk.var.ref.local": "Local Variable (For index)",
  "blk.op.eq": "Equals (=)",
  "arg.left": "Left",
  "arg.right": "Right",
  "blk.op.gt": "Greater Than (>)",
  "blk.op.lt": "Less Than (<)",
  "blk.op.gte": "Greater or Equal (≥)",
  "blk.op.lte": "Less or Equal (≤)",
  "blk.op.add": "Add (+)",
  "blk.op.sub": "Subtract (−)",
  "blk.op.mul": "Multiply (×)",
  "blk.op.div": "Divide (÷)",
  "blk.op.exp": "Power (^)",
  "blk.op.mod": "a % b",
  "blk.op.atan2": "Atan2",
  "arg.y": "Y",
  "arg.x": "X",
  "blk.op.min": "Min",
  "arg.a": "A",
  "arg.b": "B",
  "blk.op.max": "Max",
  "blk.op.rand": "Random",
  "arg.min": "Min",
  "arg.max": "Max",
  "blk.op.and": "And",
  "blk.op.or": "Or",
  "blk.op.not": "Not",
  "blk.op.abs": "abs(x)",
  "blk.op.sin": "sin(x)",
  "blk.op.cos": "cos(x)",
  "blk.op.tan": "tan(x)",
  "blk.op.asin": "asin(x)",
  "blk.op.acos": "acos(x)",
  "blk.op.atan": "atan(x)",
  "blk.op.sqrt": "sqrt(x)",
  "blk.op.floor": "floor(x)",
  "blk.op.ceil": "ceil(x)",
  "blk.op.round": "round(x)",
  "blk.op.ln": "ln(x)",
  "blk.op.log": "log(x)",
  "blk.op.deg2rad": "deg→rad",
  "blk.op.rad2deg": "rad→deg",
  "blk.const.bool": "Boolean",
  "val.true": "True",
  "val.false": "False",
  "blk.const.number": "Number",
  "blk.const.text": "Text",
  "blk.op.conditional": "Conditional (?:)",
  "arg.iftrue": "If True",
  "arg.iffalse": "If False",
  "blk.op.evaluate": "Evaluate Expression",
  "blk.str.join": "Join Text",
  "blk.str.format": "Format Text",
  "arg.formatstr": "Format",
  "blk.str.friendly": "Friendly Units",
  "suboo.acceleration": "Acceleration",
  "suboo.angularvelocity": "Angular Velocity",
  "suboo.coordinate": "Coordinate",
  "suboo.density": "Density",
  "suboo.distance": "Distance",
  "suboo.energy": "Energy",
  "suboo.force": "Force",
  "suboo.isp": "Isp",
  "suboo.mass": "Mass",
  "suboo.power": "Power",
  "suboo.pressure": "Pressure",
  "suboo.temperature": "Temperature",
  "suboo.time": "Time",
  "suboo.date": "Date",
  "suboo.velocity": "Velocity",
  "blk.str.substring": "Substring",
  "arg.length": "Length",
  "arg.text": "Text",
  "blk.str.contains": "Contains",
  "arg.search": "Search",
  "blk.str.letter": "Letter At",
  "arg.index": "Index",
  "blk.str.length": "Text Length",
  "blk.vec.literal": "Vector",
  "arg.z": "Z",
  "blk.vec.length": "Vector Length",
  "blk.vec.norm": "Vector Normalize",
  "blk.vec.x": "Vector X Component",
  "blk.vec.y": "Vector Y Component",
  "blk.vec.z": "Vector Z Component",
  "blk.vec.angle": "Vector Angle",
  "blk.vec.clamp": "Vector Clamp",
  "blk.vec.cross": "Vector Cross Product",
  "blk.vec.dist": "Vector Distance",
  "blk.vec.min": "Vector Min",
  "blk.vec.max": "Vector Max",
  "blk.vec.project": "Vector Projection",
  "blk.vec.scale": "Vector Scale",
  "arg.vector": "Vector",
  "blk.vec.dot": "Vector Dot Product",
  "blk.vec.hex": "Hex to Vector",
  "arg.hex": "Hex Color",
  "blk.list.create": "Create List (CSV)",
  "arg.csv": "Items (comma-separated)",
  "blk.list.get": "Get List Item",
  "arg.list": "List",
  "blk.list.index": "Find Item Index",
  "arg.item": "Item",
  "blk.list.length": "List Length",
  "blk.sl.add": "Add to List",
  "blk.sl.insert": "Insert into List",
  "arg.item2": "Value",
  "blk.sl.remove": "Remove from List",
  "blk.sl.set": "Set List Item",
  "blk.sl.sort": "Sort List",
  "blk.sl.reverse": "Reverse List",
  "blk.sl.clear": "Clear List",
  "blk.input.set": "Set Control Input",
  "si.throttle": "Throttle",
  "si.pitch": "Pitch",
  "si.roll": "Roll",
  "si.yaw": "Yaw",
  "si.brake": "Brake",
  "si.slider1": "Slider 1",
  "si.slider2": "Slider 2",
  "si.slider3": "Slider 3",
  "si.slider4": "Slider 4",
  "si.tforward": "Translate Forward",
  "si.tright": "Translate Right",
  "si.tup": "Translate Up",
  "si.tmode": "Translation Mode",
  "blk.input.ag": "Set Activation Group",
  "arg.agnumber": "Group #",
  "arg.state": "State",
  "blk.input.locknav": "Lock Nav Sphere",
  "nl.prograde": "Prograde",
  "nl.retrograde": "Retrograde",
  "nl.normal": "Normal",
  "nl.antinormal": "Antinormal",
  "nl.radialin": "Radial In",
  "nl.radialout": "Radial Out",
  "nl.target": "Target",
  "nl.antitarget": "Anti-Target",
  "nl.none": "None (unlock)",
  "blk.input.heading": "Set Target Heading",
  "th.heading": "Heading",
  "th.pitch": "Pitch",
  "th.pidpitch": "Autopilot Pitch (PID)",
  "th.pidroll": "Autopilot Roll (PID)",
  "blk.input.timemode": "Set Time Mode",
  "tm.normal": "Normal",
  "tm.slow": "Slow Motion",
  "tm.fast": "Fast Forward",
  "tm.paused": "Paused",
  "tm.warp1": "Time Warp ×1",
  "tm.warp2": "Time Warp ×2",
  "tm.warp3": "Time Warp ×3",
  "tm.warp4": "Time Warp ×4",
  "tm.warp5": "Time Warp ×5",
  "tm.warp6": "Time Warp ×6",
  "tm.warp7": "Time Warp ×7",
  "tm.warp8": "Time Warp ×8",
  "tm.warp9": "Time Warp ×9",
  "tm.warp10": "Time Warp ×10",
  "blk.cam.zoom": "Camera Zoom",
  "blk.cam.mode": "Camera Mode",
  "blk.cam.modeindex": "Camera Mode Index",
  "blk.cam.tilt": "Camera Tilt",
  "blk.cam.rotx": "Camera Pitch (Rot X)",
  "blk.cam.roty": "Camera Yaw (Rot Y)",
  "blk.cam.toffset": "Camera Target Offset",
  "blk.msg.local": "Broadcast (Local)",
  "arg.payload": "Payload",
  "blk.msg.craft": "Broadcast (This Craft)",
  "blk.msg.all": "Broadcast (All Crafts)",
  "blk.msg.wait": "Broadcast and Wait",
  "blk.disp.message": "Display Message",
  "arg.message": "Message",
  "arg.duration": "Duration (s)",
  "blk.disp.log": "Log to Flight Log",
  "arg.newline": "Newline",
  "blk.craft.switch": "Switch Active Craft",
  "arg.target": "Target",
  "blk.ui.userinput": "Ask User for Input",
  "arg.title": "Title",
  "arg.prompt": "Prompt",
  "blk.pa.setact": "Set Part Activated",
  "arg.partid": "Part ID",
  "blk.pa.setfocus": "Set Part Focus",
  "blk.pa.setname": "Set Part Name",
  "blk.pa.explode": "Explode Part",
  "blk.pa.fueltransfer": "Part: Fuel Transfer",
  "blk.sound.freq": "Note Frequency",
  "arg.note": "Note",
  "arg.octave": "Octave",
  "blk.sound.beep": "Play Beep",
  "arg.frequency": "Frequency",
  "arg.volume": "Volume",
  "blk.cp.alt": "Altitude AGL (above ground)",
  "blk.cp.asl": "Altitude ASL (above sea)",
  "blk.cp.asf": "Altitude ASF (above surface feature)",
  "blk.cp.vel": "Surface velocity",
  "blk.cp.vorb": "Orbit velocity",
  "blk.cp.vvert": "Vertical surface velocity",
  "blk.cp.vlat": "Lateral surface velocity",
  "blk.cp.acc": "Acceleration",
  "blk.cp.angvel": "Angular velocity",
  "blk.cp.drag": "Drag",
  "blk.cp.grav": "Gravity vector",
  "blk.cp.mach": "Mach number",
  "blk.cp.twr": "Thrust-to-weight ratio",
  "blk.cp.mass": "Mass",
  "blk.cp.dmass": "Dry mass",
  "blk.cp.fmass": "Fuel mass",
  "blk.cp.thrust": "Current engine thrust",
  "blk.cp.maxthrust": "Max active engine thrust",
  "blk.cp.isp": "Current Isp",
  "blk.cp.dv": "Stage delta-V",
  "blk.cp.burnt": "Burn time",
  "blk.cp.hdg": "Craft heading",
  "blk.cp.pitch": "Pitch angle",
  "blk.cp.aoa": "Angle of attack",
  "blk.cp.slp": "Side slip angle",
  "blk.cp.apos": "Autopilot pitch",
  "blk.cp.ahdg": "Autopilot heading",
  "blk.cp.pos": "Position (PCI)",
  "blk.cp.dir": "Craft direction vector",
  "blk.cp.right": "Craft right vector",
  "blk.cp.up": "Craft up vector",
  "blk.cp.north": "North vector",
  "blk.cp.east": "East vector",
  "blk.cp.bank": "Bank Angle",
  "blk.cp.tpos": "Target position",
  "blk.cp.tvel": "Target velocity",
  "blk.cp.tname": "Target name",
  "blk.cp.tplnt": "Target planet",
  "blk.cp.fuel": "Fuel in stage",
  "blk.cp.bat": "Battery charge",
  "blk.cp.mono": "Monopropellant",
  "blk.cp.fall": "Fuel in all stages",
  "blk.cp.atmd": "Air density",
  "blk.cp.atmp": "Air pressure",
  "blk.cp.snd": "Speed of sound",
  "blk.cp.temp": "Temperature",
  "blk.cp.aelem": "Elements",
  "blk.cp.acom": "Composition",
  "blk.cp.incl": "Orbit inclination",
  "blk.cp.ecc": "Orbit eccentricity",
  "blk.cp.oapo": "Apoapsis",
  "blk.cp.operi": "Periapsis",
  "blk.cp.otta": "Time To Apoapsis",
  "blk.cp.ottp": "Time To Periapsis",
  "blk.cp.operiod": "Period",
  "blk.cp.fdt": "Frame delta time",
  "blk.cp.rt": "Real time",
  "blk.cp.tsl": "Time since launch",
  "blk.cp.tt": "Total time",
  "blk.cp.warp": "Time warp factor",
  "blk.cp.stage": "Current stage",
  "blk.cp.nstg": "Number of stages",
  "blk.cp.grnd": "Is grounded",
  "blk.cp.solar": "Solar radiation",
  "blk.cp.ppit": "Autopilot PID pitch",
  "blk.cp.prol": "Autopilot PID roll",
  "blk.cp.cpos": "Camera position",
  "blk.cp.cpnt": "Camera pointing",
  "blk.cp.cup": "Camera up vector",
  "blk.cp.cname": "Craft name",
  "blk.cp.pname": "Orbited planet name",
  "blk.cp.in.thr": "Throttle input",
  "blk.cp.in.pit": "Pitch input",
  "blk.cp.in.rol": "Roll input",
  "blk.cp.in.yaw": "Yaw input",
  "blk.cp.in.brk": "Brake input",
  "blk.cp.in.s1": "Slider 1 input",
  "blk.cp.in.s2": "Slider 2 input",
  "blk.cp.in.s3": "Slider 3 input",
  "blk.cp.in.s4": "Slider 4 input",
  "blk.cp.in.tx": "Translate forward input",
  "blk.cp.in.ty": "Translate right input",
  "blk.cp.in.tz": "Translate up input",
  "blk.cp.in.tm": "Translation mode",
  "blk.cp.craft.alt": "Craft: altitude",
  "arg.craftname": "Craft Name",
  "blk.cp.craft.apo": "Craft: apoapsis",
  "blk.cp.craft.apot": "Craft: time to apoapsis",
  "blk.cp.craft.ecc": "Craft: eccentricity",
  "blk.cp.craft.inc": "Craft: inclination",
  "blk.cp.craft.mass": "Craft: mass",
  "blk.cp.craft.peri": "Craft: periapsis",
  "blk.cp.craft.perit": "Craft: time to periapsis",
  "blk.cp.craft.period": "Craft: orbital period",
  "blk.cp.craft.sma": "Craft: semi-major axis",
  "blk.cp.craft.smm": "Craft: semi-minor axis",
  "blk.cp.craft.ta": "Craft: true anomaly",
  "blk.cp.craft.ma": "Craft: mean anomaly",
  "blk.cp.craft.mm": "Craft: mean motion",
  "blk.cp.craft.ra": "Craft: right ascension",
  "blk.cp.craft.pa": "Craft: argument of periapsis",
  "blk.cp.craft.vel": "Craft: velocity",
  "blk.cp.craft.pos": "Craft: position",
  "blk.cp.craft.planet": "Craft: planet",
  "blk.cp.craft.gnd": "Craft: is grounded",
  "blk.cp.craft.dest": "Craft: is destroyed",
  "blk.cp.craft.ispl": "Craft: is player controlled",
  "blk.cp.craft.pcnt": "Craft: part count",
  "blk.cp.craft.bmax": "Craft: bounds max",
  "blk.cp.craft.bmin": "Craft: bounds min",
  "blk.cp.craft.id2n": "Craft ID to name",
  "arg.craftid": "Craft ID",
  "blk.cp.craft.n2id": "Craft name to ID",
  "blk.cp.part.act": "Part: is activated",
  "blk.cp.part.drag": "Part: drag",
  "blk.cp.part.dmass": "Part: dry mass",
  "blk.cp.part.mass": "Part: mass",
  "blk.cp.part.wmass": "Part: wet mass",
  "blk.cp.part.temp": "Part: temperature",
  "blk.cp.part.under": "Part: Under Water",
  "blk.cp.part.type": "Part: type",
  "blk.cp.part.pos": "Part: position",
  "blk.cp.part.this": "This part ID",
  "blk.cp.part.maxid": "Max part ID",
  "blk.cp.part.minid": "Min part ID",
  "blk.cp.part.id2n": "Part ID to name",
  "blk.cp.part.n2id": "Part name to ID",
  "arg.partname": "Part Name",
  "blk.cp.part.l2p": "Part local to PCI vector",
  "arg.point": "Point",
  "blk.cp.part.p2l": "Part PCI to local vector",
  "blk.planet.apoapsis": "Planet Apoapsis",
  "arg.planetname": "Planet",
  "blk.planet.apoapsistime": "Planet Apoapsis Time",
  "blk.planet.periapsis": "Planet Periapsis",
  "blk.planet.periapsistime": "Planet Periapsis Time",
  "blk.planet.semimajoraxis": "Planet Semi-Major Axis",
  "blk.planet.semiminoraxis": "Planet Semi-Minor Axis",
  "blk.planet.eccentricity": "Planet Eccentricity",
  "blk.planet.inclination": "Planet Inclination",
  "blk.planet.meananomaly": "Planet Mean Anomaly",
  "blk.planet.meanmotion": "Planet Mean Motion",
  "blk.planet.trueanomaly": "Planet True Anomaly",
  "blk.planet.rightascension": "Planet Right Ascension",
  "blk.planet.periapsisargument": "Planet Argument of Periapsis",
  "blk.planet.period": "Planet Period",
  "blk.planet.mass": "Planet Mass",
  "blk.planet.day": "Planet Day Length",
  "blk.planet.year": "Planet Year Length",
  "blk.planet.radius": "Planet: radius",
  "blk.planet.atmosphereElements": "Planet: atmosphere elements",
  "blk.planet.atmosphereComposition": "Planet: atmosphere composition",
  "blk.planet.hydrosphereElement": "Planet: hydrosphere element",
  "blk.planet.hydrosphereDensity": "Planet: hydrosphere density",
  "blk.planet.atmosphereDensity": "Planet Atmosphere Density",
  "blk.planet.atmosphereHeight": "Planet Atmosphere Height",
  "blk.planet.atmosphereScale": "Planet Atmosphere Scale",
  "blk.planet.soiradius": "Planet SOI Radius",
  "blk.planet.hasTerrain": "Planet Has Terrain",
  "blk.planet.parent": "Planet Parent",
  "blk.planet.childPlanets": "Planet Children",
  "blk.planet.crafts": "Planet Crafts",
  "blk.planet.craftids": "Planet Craft IDs",
  "blk.planet.structures": "Planet Structures",
  "blk.planet.solarPosition": "Planet Solar Position",
  "blk.planet.velocity": "Planet Velocity",
  "blk.planet.pos": "Planet Position (World)",
  "blk.planet.posasl": "Planet Position (Over Sea)",
  "blk.planet.llagl": "Planet Lat/Long (AGL)",
  "blk.planet.llasl": "Planet Lat/Long (ASL)",
  "blk.terrain.color": "Terrain color at position",
  "blk.terrain.height": "Terrain height at position",
  "blk.terrain.raycast": "Raycast hit info",
  "arg.from": "From",
  "arg.to": "To",
  "blk.op.random": "Random",
  "blk.mfd.create.Ellipse": "Create ellipse widget",
  "arg.widgetname": "Widget Name",
  "blk.mfd.create.Label": "Create label widget",
  "blk.mfd.create.Line": "Create line widget",
  "blk.mfd.create.RadialGauge": "Create radial gauge widget",
  "blk.mfd.create.Rectangle": "Create rectangle widget",
  "blk.mfd.create.Texture": "Create texture widget",
  "blk.mfd.create.Navball": "Create navball widget",
  "blk.mfd.create.Map": "Create map widget",
  "blk.mfd.set.pos": "Set widget position",
  "blk.mfd.set.ap": "Set anchored position",
  "blk.mfd.set.amn": "Set anchor min",
  "blk.mfd.set.amx": "Set anchor max",
  "blk.mfd.set.color": "Set widget color",
  "blk.mfd.set.opacity": "Set widget opacity",
  "blk.mfd.set.parent": "Set widget parent",
  "blk.mfd.set.pivot": "Set widget pivot",
  "blk.mfd.set.rotation": "Set widget rotation",
  "blk.mfd.set.scale": "Set widget scale",
  "blk.mfd.set.size": "Set widget size",
  "blk.mfd.set.visible": "Set widget visible",
  "blk.mfd.anchor.left": "Set anchor: Left",
  "blk.mfd.anchor.center": "Set anchor: Center",
  "blk.mfd.anchor.right": "Set anchor: Right",
  "blk.mfd.anchor.topleft": "Set anchor: Top Left",
  "blk.mfd.anchor.topcenter": "Set anchor: Top Center",
  "blk.mfd.anchor.topright": "Set anchor: Top Right",
  "blk.mfd.anchor.bottomleft": "Set anchor: Bottom Left",
  "blk.mfd.anchor.bottomcenter": "Set anchor: Bottom Center",
  "blk.mfd.anchor.bottomright": "Set anchor: Bottom Right",
  "blk.mfd.label.fontsize": "Set label font size",
  "blk.mfd.label.autosize": "Set label auto-size",
  "blk.mfd.label.text": "Set label text",
  "blk.mfd.align.left": "Align label: Left",
  "blk.mfd.align.center": "Align label: Center",
  "blk.mfd.align.right": "Align label: Right",
  "blk.mfd.align.topleft": "Align label: Top Left",
  "blk.mfd.align.topcenter": "Align label: Top Center",
  "blk.mfd.align.topright": "Align label: Top Right",
  "blk.mfd.align.bottomleft": "Align label: Bottom Left",
  "blk.mfd.align.bottomcenter": "Align label: Bottom Center",
  "blk.mfd.align.bottomright": "Align label: Bottom Right",
  "blk.mfd.gauge.bg": "Set gauge background color",
  "blk.mfd.gauge.fill": "Set gauge fill color",
  "blk.mfd.gauge.text": "Set gauge text",
  "blk.mfd.gauge.textcolor": "Set gauge text color",
  "blk.mfd.gauge.value": "Set gauge value",
  "blk.mfd.sprite.fillamount": "Set sprite fill amount",
  "blk.mfd.sprite.fillmethod": "Set sprite fill method",
  "blk.mfd.sprite.icon": "Set sprite icon",
  "blk.mfd.line.length": "Set line length",
  "blk.mfd.line.thickness": "Set line thickness",
  "blk.mfd.line.points": "Set line points list",
  "arg.point1": "Point 1",
  "arg.point2": "Point 2",
  "blk.mfd.navball.top": "Set navball top color",
  "blk.mfd.navball.bottom": "Set navball bottom color",
  "blk.mfd.tex.init": "Initialize texture",
  "arg.width": "Width",
  "arg.height": "Height",
  "blk.mfd.tex.setpixel": "Set texture pixel",
  "arg.color": "Color",
  "blk.mfd.tex.drawline": "Texture: draw line",
  "arg.x1": "X1",
  "arg.y1": "Y1",
  "arg.x2": "X2",
  "arg.y2": "Y2",
  "blk.mfd.tex.drawbox": "Texture: draw box",
  "blk.mfd.tex.drawtri": "Texture: draw triangle",
  "arg.v1": "V1",
  "arg.v2": "V2",
  "blk.mfd.order.front": "Bring widget to front",
  "blk.mfd.order.back": "Send widget to back",
  "blk.mfd.event.drag": "On widget drag - send message",
  "arg.data": "Data",
  "blk.mfd.event.down": "On pointer down - send message",
  "blk.mfd.event.up": "On pointer up - send message",
  "blk.mfd.event.click": "On pointer click - send message",
  "blk.mfd.destroy": "Destroy widget",
  "blk.mfdq.widget.exists": "Widget exists?",
  "blk.mfdq.widget.pos": "Widget position",
  "blk.mfdq.widget.ap": "Widget anchored position",
  "blk.mfdq.widget.amn": "Widget anchor min",
  "blk.mfdq.widget.amx": "Widget anchor max",
  "blk.mfdq.widget.pivot": "Widget pivot",
  "blk.mfdq.widget.parent": "Widget parent",
  "blk.mfdq.widget.rotation": "Widget rotation",
  "blk.mfdq.widget.scale": "Widget scale",
  "blk.mfdq.widget.size": "Widget size",
  "blk.mfdq.widget.visible": "Widget is visible?",
  "blk.mfdq.widget.color": "Widget color",
  "blk.mfdq.label.text": "Label text",
  "blk.mfdq.label.fontsize": "Label font size",
  "blk.mfdq.label.autosize": "Label auto-size",
  "blk.mfdq.label.align": "Label alignment",
  "blk.mfdq.sprite.fillamount": "Sprite fill amount",
  "blk.mfdq.sprite.fillmethod": "Sprite fill method",
  "blk.mfdq.sprite.icon": "Sprite icon",
  "blk.mfdq.gauge.bg": "Gauge background color",
  "blk.mfdq.gauge.fill": "Gauge fill color",
  "blk.mfdq.gauge.text": "Gauge text",
  "blk.mfdq.gauge.textcolor": "Gauge text color",
  "blk.mfdq.gauge.value": "Gauge value",
  "blk.mfdq.tex.getpixel": "Get texture pixel color",
  "blk.mfdq.pos.d2l": "Display to local position",
  "arg.xy": "X,Y",
  "blk.mfdq.pos.l2d": "Local to display position",
  "blk.mfdq.event.drag": "Event message: widget drag",
  "blk.mfdq.event.down": "Event message: pointer down",
  "blk.mfdq.event.up": "Event message: pointer up",
  "blk.mfdq.event.click": "Event message: pointer click",
  "blk.mfd.screensize": "MFD Screen Size",
  "blk.const.vector": "Vector Constant",
  "blk.ag.query": "Activation Group State",
  "blk.msg.log": "Log Message",
  "blk.target.set": "Set Target",
  "blk.msg.speak": "Speak",
  "arg.pitch": "Pitch",
  "arg.rate": "Rate",
  "blk.input.locknavvec": "Lock Nav Sphere (Vector)",
  "blk.sound.playbeep": "Play Beep (Waveform)",
  "wf.sine": "Sine",
  "wf.square": "Square",
  "wf.saw": "Saw",
  "wf.triangle": "Triangle",
  "wf.noise": "Noise",
  "blk.custom.instr": "Custom Instruction (Definition)",
  "blk.custom.expr": "Custom Expression (Definition)",
  "blk.call.instr": "Call Custom Instruction",
  "blk.call.expr": "Call Custom Expression",
  "cat.event": "Events",
  "cat.control": "Control",
  "cat.variable": "Variables",
  "cat.input": "Craft Control",
  "cat.message": "Messages",
  "cat.display": "Display",
  "cat.math": "Math",
  "cat.logic": "Logic",
  "cat.string": "Text",
  "cat.vector": "Vector",
  "cat.list": "Lists",
  "cat.craft": "Telemetry",
  "cat.planet": "Planet",
  "cat.part": "Parts",
  "cat.sound": "Sound",
  "cat.mfd": "MFD",
  "cat.misc": "Misc",
  "cat.camera": "Camera",
  "cat.const": "Values"
}
```

## 18. Extraction provenance and limits

The catalog comes from the actual V7.6 `BLOCK_DEFS` exports. Behavioral rules were inspected in both flavors' `07-app_xml.js`, `08-app_xml_parse.js`, and the installed compatibility wrappers in `11-app_dsl_parse.js`, together with the IDE admission/export guards. Raw historical tolerant-parser messages are not taken as the effective V7.6 import policy where later wrappers override them.

Type annotations are advisory metadata and are not part of the raw XML definitions. This extraction does not add a game XSD, promise arbitrary unknown XML support, or claim true game execution. Consult dsl.md for DSL forms, all shorthand maps, complete argument/body contracts, and type-evidence limits.
