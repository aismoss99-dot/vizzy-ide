# Vizzy DSL Rules

## 1. Scope and source of truth

This is an English-only extraction of the rules implemented by the V7.6 Block IDE and Retro text IDE. It documents the V7 DSL with the V7.6 representation-safety fixes. The XML engine and block catalog remain unchanged; DSL parsing/output and this reference are synchronized.

The extraction is based on each IDE's actual `BLOCK_DEFS`, DSL lookup tables, parser, serializer, V7 preservation wrappers, and IDE admission/export guards. Both editions contain 401 definitions. Their definition order and six definition records differ; those differences are retained below rather than silently merged.

Use this document for DSL syntax, aliases, stable IDs, argument ordering, and DSL-side XML preservation metadata. See [XML.md](XML.md) for XML document structure, node matching, child ordering, serialization, and XML-side preservation rules.

This is an editor implementation specification, not an official game schema. Successful parsing or export does not prove that the game accepts a particular attribute combination or that a program behaves correctly at runtime. Round-trip preservation is semantic/attribute-oriented, not byte-for-byte XML identity.

## 2. Lexical rules and statement boundaries

- Syntax and stable IDs are case-sensitive.
- Strings use double quotes. Supported escapes include `\"`, `\\`, `\n`, `\r`, and `\t`. An unknown escape retains its backslash rather than acquiring a new meaning. Unterminated strings are errors.
- Numeric tokens support decimals and scientific notation. A leading sign is handled separately. Non-finite numeric tokens are diagnosed; do not use `NaN` or `Infinity` as numeric literals.
- Ordinary identifiers use the parser's ASCII identifier syntax; dot-containing names are also used for namespaces and widget members. For arbitrary display text or imported names that conflict with shorthand, use explicit generic nodes and string-valued attributes.
- An ordinary `// comment` inside a thread represents a comment instruction. Top-level ordinary comments are skipped as trivia. The reserved `// @program-xml-v7 ...` comment has a separate preservation meaning.
- Separate statements with physical newlines or semicolons. Newlines terminate ungrouped expression continuation. Parentheses permit multiline expressions.
- Prefix-function arguments bind tightly to primary/unary expressions. Write `sin (x + 1)` for a compound argument; `sin x + 1` means `(sin x) + 1`.
- Prefer commas or parentheses for multiple statement arguments, especially negatives. For example: `for i 3, 0, -1 { ... }` and `d (x + 1), 3`.
- Words such as `expr`, `body`, `ID`, and `...` in grammar sketches are explanatory placeholders. They are not literal source tokens. Catalog templates describe individual blocks and are not necessarily complete exportable programs.

## 3. Program layout and declarations

Canonical layout:

```text
!"Program name"
# requiresMfd=true
numberVariable=0
textVariable="hello"
booleanVariable=T
history=[]
@S{ ... }
%const.number{number:42}()
```

The title and MFD directive are optional. The title, when present, precedes declarations and threads. Declarations precede all threads. A new DSL program uses the IDE's default program name when no title is supplied; XML import has its own recovered-name behavior.

A declaration accepts only:

| Initializer | Stored variable kind |
|---|---|
| A number, including a negative number | `number` |
| A double-quoted string | `text` |
| `T`, `F`, `true`, or `false` | `bool` |
| `[]` | `list` |

Computed initializers and nonempty top-level list initializers are unsupported. `history=[1,2]` is not a valid declaration. Declare `history=[]` and append items inside a thread. In-thread `history=[1,2]` is a CSV/list-creation convenience, not a lossless arbitrary nested-value literal.

`T`, `F`, `true`, and `false` are reserved Boolean names. Lowercase `f` is the formatting function, not a general false literal. Some statement-specific flags accept lowercase `t`/`f`; that does not change general expression syntax.

Declarations populate the parser's variable-kind table. Declared names can shadow some expression aliases, while statement commands and input-axis shorthand have their own recognition order. Avoid reserved commands, input aliases, and ambiguous dotted names as ordinary variable names. Use `%ID` forms when exact identity matters.

A top-level generic node outside a thread belongs to XML `Expressions`; the IDE guard requires it to be an expression. Instructions and Events belong in threads, not in the top-level expression container.

## 4. Threads and Events

| Header | Implicit leading Event |
|---|---|
| `@S{ ... }` | `ev.flightstart` |
| `@M"channel"{ ... }` | `ev.receivemsg` |
| `@D{ ... }` | `ev.docked` |
| `@O{ ... }` | `ev.changesoi` |
| `@X{ ... }` | `ev.partexplode` |
| `@Y{ ... }` | `ev.partcollision` |
| `@N{ ... }` | None |

Every thread corresponds to one top-level XML `Instructions` container.

```text
@S[pos="10,20"]{ ... }
@M"channel"[pos="10,20",_thread="{\"pos\":\"30,40\"}"]{ ... }
@N[_thread="{\"pos\":\"30,40\"}"]{ %ev.flightstart{pos:"10,20"}() }
```

- Header `pos` belongs to the implicit Event, not the `Instructions` container.
- `_thread` is a DSL string containing a JSON object of container attributes directly. Use `{"pos":"30,40"}`, not `{"attrs":{"pos":"30,40"}}`.
- `@N` has no implicit Event and rejects header `pos`. Put a container position in `_thread`; put an explicit Event position on the Event node.
- A thread may contain multiple Events. A nonempty thread without an Event is also allowed. Do not impose conventional programming-language event placement assumptions.
- An empty top-level `Instructions` container is a hard export error. `@S{}` is not empty because it contains its implicit Event. `@N{}` is empty and blocks final export.
- Empty nested bodies are allowed.
- When Event/channel metadata cannot be represented by a compact header, the serializer uses `@N` with an explicit generic Event instead of discarding metadata.

## 5. Statements

The complete extracted shorthand maps appear later. The principal forms are:

```text
x = expr
x += expr
x -= expr
history[index] = expr
history << item, index
history - index
history.sort
history.rev
history.clr
? condition { ... } e? otherCondition { ... } e { ... }
# condition { ... }
repeat count { ... }
for i start, end, step { ... }
w condition
~ seconds
!
stage
thr=expr
ag1=T
l P
head heading=expr
time Normal
cam zoom=expr
switch expr
input "Title" "Prompt"
d "Message", 3
log "Message" t
bc "channel" expr
bcg "channel" expr
bca "channel" expr
bcw "channel"
```

Interpretation and restrictions:

- `+=` changes a scalar, but appends an item when the parser knows the target is a list.
- `-=` is scalar change by the negated value; it is not list removal.
- `history - index` removes a list item only when the name is known as a list.
- List insertion defaults its omitted index to zero. Prefer an explicit comma before a nondefault index.
- `?`, `e?`, and `e` form an If/ElseIf/Else chain. The exact ElseIf spelling is `e?`, not `e condition`.
- ElseIf/Else must follow a compatible If chain at the same list level. A terminating Else prevents any later ElseIf/Else in that chain. Source-preserving generic `ctl.else` has an additional raw slot; see the generic-node section rather than assuming all imported Else nodes are identical to shorthand `e`.
- `# T { ... }` is a forever loop. `w` waits for a condition; `~` waits for seconds.
- `for` uses a local loop-variable scope, including when emitted through a generic node body. Consult the per-flavor `ctl.for` attribute contract below.
- `agN` accepts a literal `T/F`, `true/false`, or statement-specific `t/f`; not an arbitrary Boolean expression in that shorthand. Use the generic form for exact argument control.
- Flight axes, nav-lock abbreviations, camera names, heading properties, and time-mode options must match their maps/definition values.
- `log` accepts an optional literal flag. Its omission uses the existing node default.
- `bc`, `bcg`, and `bca` default an omitted payload to numeric zero. They mean local, current-craft, and all-craft broadcast, respectively.
- `bcw` is broadcast-and-wait, with its own definition and slot contract.

## 6. Expressions and precedence

```text
42
-2.5
"text"
T
F
x
history[index]
#history
history ~ item
(a + b) * c
!condition
condition ? a : b
sin x
min a b
rand a b
vec x y z
vlen vectorExpr
vdot vectorA vectorB
hex "#ff8800"
eval expression
j "a" x ""
f "{0}" x ""
u value "distance"
sub text start length
cnt text needle
let text index
len text
Freq "A" octave
_Screen
cp.alt
In.thr
cp.in.thr
%cp.in.thr()
Craft.alt "craftName"
Craft.n2id "craftName"
Craft.id2n craftId
Part.mass partId
Part.n2id "partName"
%cp.part.l2p(partId,vectorExpr)
%cp.part.p2l(partId,vectorExpr)
Planet.mass "planetName"
Planet.pos expression
Planet.posasl expression
Planet.llagl expression
Planet.llasl expression
```

Binary precedence, from weakest to strongest:

| Level | Operators | Associativity |
|---|---|---|
| 1 | `|` | Left |
| 2 | `&` | Left |
| 3 | `==`, `=`, `!=`, `>`, `>=`, `<`, `<=` | Left |
| 4 | `+`, `-` | Left |
| 5 | `*`, `/` | Left |
| 6 | `^` | Right |

Unary `+`, `-`, and `!` are parsed before binary operators. Ternary selection binds outside the binary-expression parse. In an expression, `=` is legacy equality; after a statement lvalue, it is assignment. `!=` is represented as logical-not around equality. There is no infix modulo operator: use `%bin.%(a,b)`.

Additional identity rules:

- `rand a b` is `bin.rand`, not `op.random`.
- `vec x y z` constructs a vector expression. `%const.vector{vector:"(1, 2, 3)"}()` is an XML vector Constant; these are different nodes.
- Join/format shorthand ends at an empty-string sentinel. To supply an actual empty-string argument, use `%str.join(...)` or `%str.format(...)` instead.
- `sub text start length` is reordered into the definition's start/length/text slots. `let text index` is reordered into index/text slots. Shorthand order is not necessarily raw XML slot order.
- `u` stores its second string as the friendly-unit `subOp`; it is not a new literal type or cast.
- `cp.alt` is explicit telemetry. Bare aliases such as `alt` remain compatible unless a recognized declared variable shadows them.
- `Craft`, `Part`, and `Planet` are distinct namespaces. Their string-name and expression arguments differ by operation; use the extracted maps and generic argument contracts rather than assuming one universal calling convention.
- Legacy string-led extra arguments for `Planet.llagl`/`Planet.llasl` can be consumed by the parser without becoming extra XML slots. Use the supported one-slot generic/modern shape for reliable generation; this legacy acceptance is not a four-slot schema.
- `op.random`, `var.ref.local`, `var.ref.list`, and `var.ref.list.local` are emitted generically when needed to preserve identity.

### 6.1 IDs, aliases, and safe automatic output

A stable block ID is not automatically a bare DSL alias. For example, `planet.mass` is an identity, `%planet.mass(cp.pname)` is a generic call, and `Planet.mass "planetName"` is a narrower shorthand. Preserve case and punctuation. Likewise, `Input.Throttle` is an XML property value, not a DSL expression.

Input-state reads support the preferred `In.thr` spelling, its exact zero-argument ID `cp.in.thr`, and `%cp.in.thr()`. The same exact-ID acceptance applies to the other entries in the `inputState` map. This is not permission to invent arbitrary `cp.*` names. `thr=expr` writes the throttle command; it is not the input-read expression.

V7.6 output uses shorthand only for argument shapes it can retain without loss. An expression in a literal-shaped slot, a differently typed value, an ambiguous reference, or an unsupported short-form argument count triggers `%ID(...)` output. More generic syntax after conversion is intentional; it does not change a block's semantics.

| Operation | Short-form boundary | Dynamic / exact form |
|---|---|---|
| Mapped `Planet.*` name queries | Quoted string constant | `%planet.mass(cp.pname)`, `%planet.atmosphereHeight(cp.pname)` |
| `Craft.n2id`, `Part.n2id` | Quoted string constant | `%cp.craft.n2id(nameExpr)`, `%cp.part.n2id(nameExpr)` |
| `hex`, `Freq` | First argument is a quoted string constant | `%vec.hex(textExpr)`, `%sound.freq(noteExpr,octaveExpr)` |
| `bc`, `bcg`, `bca`, `bcw` | Channel is a quoted string constant | `%msg.broadcast.local(channelExpr,payloadExpr)` and the matching broadcast ID |
| `input` | Title and prompt are quoted string constants | `%ui.userinput(titleExpr,promptExpr)` |
| `agN` | Integer group spelling and literal Boolean state | `%input.ag(groupExpr,conditionExpr)` |
| `log` | Optional literal Boolean flag | `%disp.log(messageExpr,conditionExpr)` |
| `// comment` | Single physical line of literal text | `%misc.comment(textExpr)` or a quoted newline-bearing text argument |
| Part coordinate transforms | Historical `Part.l2p` / `Part.p2l` shorthand supplies only its first slot | `%cp.part.l2p(partId,vectorExpr)`, `%cp.part.p2l(partId,vectorExpr)` |

Other Part-property and list-mutation output conservatively uses generic nodes. Existing supported handwritten shorthand remains accepted; do not interpret its continued acceptance as a complete serialization contract. A direct text Constant in a craft-reference slot is not interchangeable with the name-to-ID wrapper produced by `Craft.alt "craftName"`; generic output preserves that distinction.

For `str.join` and `str.format`, the catalogued minimum variadic item count is one. `%str.join("")` and `%str.format("message","")` supply an actual empty item; `%str.join()` and `%str.format("message")` are rejected as missing required items.

Vector constructors remain expressions, including when passed into vector-shaped generic arguments. They are not silently folded into vector Constants or zero components. A vector Constant whose source string cannot be represented by the three-number compact widget is retained as an explicit Constant node; two-component and unparsed source strings are not replaced with `(0, 0, 0)`. Preservation is not runtime validation of an unparsed vector string. Explicit `%var.ref...` arguments retain scalar/list and local/global identities even in a list-reference-shaped slot. A bare reference can still be interpreted as a list reference by the generic list-operation convenience path; use an explicit reference ID for exact identity.

Runnable example:

```dsl
!"Dynamic arguments"
group=1
@S{
  mass=%planet.mass(cp.pname)
  top=%planet.atmosphereHeight(cp.pname)
  %input.ag(group,cp.alt > 1000)
  %disp.log("altitude check",cp.alt > 1000)
  %input.locknavvec(vec cp.tt 2 3)
}
```

## 7. MFD convenience forms

```text
g="widgetName" R
g.p=expr
g.sz=expr
g.t="label"
g.an=TL
g.al=C
g.ev.click="channel" "data"
g.lp="point1" "point2"
g!
g?
g.del
widgetName.pos
```

- `g` is a parser-local alias for the actual widget name, not a new XML variable. Serialization may use the real name instead.
- The create map contains shorthand and full accepted type names. Do not infer a missing widget type from its label.
- Setter suffixes come from `mfdMembers`; query suffixes come from `mfdQueries`. Setter and query abbreviations are not interchangeable.
- `g!` shows and `g?` hides the widget. `g.del` destroys it.
- Anchors and alignments use their own exact maps.
- Event suffixes are `drag`, `down`, `up`, and `click`; the data string is optional.
- The exact line-points assignment includes `=`: `g.lp="point1" "point2"`.
- Some mapped members do not have an ordinary second value slot. The generic definition is authoritative; do not invent a value slot just because a shorthand resembles an assignment.

## 8. Generic nodes: the complete identity-preserving form

```text
%ID{attribute:value,pos:"x,y",_xml7:"JSON object string"}(arg0,arg1,...) { body0 } { body1 }
```

Rules:

1. Use an exact stable ID from the catalog, including its punctuation. The greater-or-equal ID is `cmp.gte`; do not derive an ID by replacing the suffix with the operator spelling.
2. Attribute braces are optional. Argument parentheses are required even when there are zero arguments.
3. Accepted ordinary attributes are the definition's declared attributes. `pos` and `_xml7` are special preservation fields.
4. A fixed attribute cannot be reassigned to another semantic operation. Use the matching block ID. Unknown ordinary attributes are errors; imported extra XML attributes belong in preservation metadata.
5. Positional arguments follow non-body slots in the original slot order. Variadic arguments follow the fixed non-body arguments. Supply at least `variadicSlot.min` items when declared; V7.6 rejects missing required variadic items rather than allowing a later XML pass to invent zero values. An empty string can be an actual item in generic form.
6. Bodies follow the parentheses, one brace block per body slot in slot order. They are statement lists, not expression arguments.
7. Excess arguments on a nonvariadic definition are errors. Missing arguments can leave defaults/empty slots in the existing implementation; do not rely on that as a complete or meaningful generated program. Supply the intended argument contract explicitly.
8. Expression positions and top-level `Expressions` reject instruction/Event nodes through IDE admission guards. Imported expressions inside `Instructions` can instead produce a preservation warning; this is not permission to insert instructions into expression slots.
9. The catalog's original slot indices include bodies. A generic argument index excludes bodies. Never confuse those two indices when constructing `_xml7.body`.
10. `%ctl.else` has a non-body slot in its raw definition. Preserve it when round-tripping source. A generic `(F)` example illustrates slot order; it does not establish how the game executes that slot.

Explicit `%const.*` arguments remain full literal nodes; quoted/numeric/Boolean literal tokens may use the compact slot representation. This avoids inventing context-specific text attributes or changing Boolean presentation merely by converting to DSL.

Explicit generic reference arguments are not automatically converted between scalar and list identities. A vector constructor argument remains a vector-construction expression, rather than being folded into a Constant.

Slot kinds:

| Kind | Meaning |
|---|---|
| `e` | Expression argument |
| `t` | Text-shaped literal slot; an expression may be stored |
| `n` | Number-shaped literal slot; an expression may be stored |
| `b` | Boolean-shaped literal slot; an expression may be stored |
| `v` | Vector-shaped literal slot; an expression may be stored |
| `varref` | Variable-reference-shaped slot; may contain an expression |
| `craftid` | Craft-reference-shaped slot; may contain an expression |
| `body` | Nested `Instructions` statement list |

The stored value/expression determines XML shape; the slot letter is not a universal game type restriction. Flags such as `fixed`, `optional`, `isList`, and `xmlAttrs` are preserved in the extracted contracts; do not invent additional semantics merely from a field name.

## 9. Source-preservation metadata

### 9.1 Node metadata: `_xml7`

`_xml7` is a JSON object serialized inside a DSL string. It normally comes from the IDE rather than manual authoring. JSON escaping and DSL string escaping are separate layers.

| Field | Meaning |
|---|---|
| `attrs` | Source XML attributes to restore/override on the node opening tag, including additional attributes or a nondefault/empty `style` |
| `drop` | Attribute names absent from the source that must not be synthesized from defaults/fixed values |
| `omitted` | Absent nonfixed attributes mapped to their default snapshots; omission continues only while the current value equals the snapshot |
| `body` | Original slot-index map of nested `Instructions` metadata: `{ "1": { "attrs": {"pos":"70,80"}, "present": true } }` |
| `sentinel` | Preserved trailing empty text Constant tree for a variadic string operation |

Preserved XML trees use `{ "tag": "...", "attrs": {}, "children": [] }`. Parser line numbers may exist internally but do not serialize. Preservation metadata must be an object, not an array or primitive.

`pos` is an opaque string. The parser does not introduce a coordinate validator. Missing `pos` and `pos=""` are distinct. Explicit constants and full nodes may be necessary to retain literal-level metadata.

This mechanism preserves source styles; it does not add an arbitrary-style editor. Imported style does not redefine node identity, and newly created nodes use their normal defaults.

### 9.2 Program and variable metadata

```text
// @program-xml-v7 {"root":{"pos":"1,2"},"variablesContainer":{"pos":"3,4"},"expressionsContainer":{},"explicitFalseMfd":true}
```

There may be at most one reserved metadata comment. Keep its prefix exact. Its payload is a direct JSON object on the same comment line, not a quoted JSON string.

| Field | Meaning |
|---|---|
| `root` | Additional `Program` attributes |
| `variablesContainer` | `Variables` container attributes; `null` preserves absence while the container is empty |
| `expressionsContainer` | `Expressions` container attributes; `null` preserves absence while the container is empty |
| `explicitFalseMfd` | Retains an explicit `requiresMfd="false"` rather than omission |
| `omittedName` | Default-name snapshot used to omit an originally absent name while the name remains unchanged |
| `variableMetadata` | Array of `{name,kind,meta}` records, matched by variable name and kind |

Variable `meta` can contain extra `attrs` and a preserved `items` XML tree. The retained `Items` tree remains authoritative during export for a list variable; changing only a displayed initializer does not necessarily replace that tree.

Top-level thread attributes belong in each header's `_thread` object. The serializer separates them from the program metadata comment; do not manually duplicate a `threads` array there.

Deleting apparently redundant `_xml7`, `_thread`, metadata comments, explicit constants, or explicit bodies discards source information.

## 10. Diagnostics and supported boundary

Hard errors include invalid syntax or metadata JSON, unknown block IDs, unknown generic attributes, fixed-attribute conflicts, excess nonvariadic arguments, instruction/Event nodes in expression positions, invalid branch ordering, and empty top-level `Instructions`.

Final IDE XML copy/export is stricter than an editable draft preview. Do not export a recovered partial program merely because a parser returned a program object alongside errors. The two IDEs apply additional admission guards around the raw core.

Warnings include nondefault preserved styles and expressions retained in an instruction stack. They are not silently removed and need not block export. Multiple Events and nonempty eventless stacks are not errors.

Unknown or structurally unrepresentable ordinary XML nodes are rejected rather than silently skipped or replaced with zero. Preserved list `Items` trees are a special opaque-source path, described in XML.md; they are not an extension to DSL grammar or proof of game support.

## 11. Advisory types, units, vectors, and colors

Keep four separate concepts: stored literal type, expression result type, expected input, and editor default shape. They are not interchangeable.

- Stored literal attributes are `number`, `text`, `bool`, and `vector`. Text that looks numeric or hexadecimal remains text.
- Result hints may be number, text, bool, list, vector/tuple, dynamic, unknown, or none for instructions/Events.
- A vector/tuple icon does not fix dimensionality. Two- and three-component values both exist. Unknown dimensions remain `null`.
- The existing `vec` constructor is three-argument. Existing shortcut literal folding/editing also has three-component assumptions; do not claim every two-component source is safe through all shorthand paths.
- Pitch/Roll PID values are user-confirmed three-component values.
- MFD Color is user-confirmed RGB with three components. No 0-1 or 0-255 range is asserted. Do not extend that dimensionality claim to every other color API.
- Color is a usage annotation, not a new Constant type. There is no newly added `color(...)`, `%const.color`, `%const.list`, or `x:number` syntax.
- DEG/RAD are advisory numeric units, not XML storage types or automatic conversions.
- Hint evidence distinguishes `screenshot`, `user-confirmed`, `definition`, `semantic-inference`, `stored-value`, `unverified`, and `structure`. Preserve uncertainty rather than replacing unknown with number.
- `cp.part.drag` is number while `cp.drag` is vector; `cp.part.under` is number. `cp.oapo`/`cp.operi` differ from cross-craft and planet variants. Similar labels are not sufficient to merge identities.

## 12. Runnable examples

Each `dsl` fence in this section is intended as a complete program.

### 12.1 Read-only telemetry

```dsl
!"READ_ONLY_MONITOR"
altitude=0
history=[]
@S{
  altitude=cp.alt
  history += altitude
  d (f "Altitude: {0} m" altitude ""), 3
  ~ 0.2
}
```

### 12.2 Distinct Event, container, body, and literal positions

```dsl
!"V7 positions"
x=0
history=[]
@S[pos="10,20",_thread="{\"pos\":\"30,40\"}"]{
  %ctl.repeat{pos:"50,60",_xml7:"{\"body\":{\"1\":{\"attrs\":{\"pos\":\"70,80\"},\"present\":true}}}"}(2) {
    history += %const.number{number:1,pos:"90,100"}()
    ~ 0.1
  }
  ? x == 0 { d "ready", 1 } e? x > 0 { ~ 1 } e { ~ 2 }
}
```

### 12.3 Multiple explicit Events without an implicit header Event

```dsl
!"Explicit Events"
@N{
  %ev.flightstart{pos:"10,20"}()
  ~ 0.1
  %ev.flightstart{pos:"30,40"}()
}
```

## 13. Extracted shorthand maps

The following maps are copied from the actual reference exports. They agree between the two V7.6 flavors. Keys and values are implementation identifiers, not translated labels. An empty map means the exporter provided no entries; it must not be filled with invented values.

### telemetry

```json
{
  "alt": "cp.alt",
  "asl": "cp.asl",
  "asf": "cp.asf",
  "vel": "cp.vel",
  "vorb": "cp.vorb",
  "vvert": "cp.vvert",
  "vlat": "cp.vlat",
  "acc": "cp.acc",
  "angvel": "cp.angvel",
  "drag": "cp.drag",
  "grav": "cp.grav",
  "mach": "cp.mach",
  "twr": "cp.twr",
  "mass": "cp.mass",
  "dmass": "cp.dmass",
  "fmass": "cp.fmass",
  "thrust": "cp.thrust",
  "maxthrust": "cp.maxthrust",
  "isp": "cp.isp",
  "dv": "cp.dv",
  "burnt": "cp.burnt",
  "hdg": "cp.hdg",
  "pitch": "cp.pitch",
  "aoa": "cp.aoa",
  "slp": "cp.slp",
  "apos": "cp.apos",
  "ahdg": "cp.ahdg",
  "pos": "cp.pos",
  "dir": "cp.dir",
  "right": "cp.right",
  "up": "cp.up",
  "north": "cp.north",
  "east": "cp.east",
  "tpos": "cp.tpos",
  "tvel": "cp.tvel",
  "tname": "cp.tname",
  "tplnt": "cp.tplnt",
  "fuel": "cp.fuel",
  "bat": "cp.bat",
  "mono": "cp.mono",
  "fall": "cp.fall",
  "atmd": "cp.atmd",
  "atmp": "cp.atmp",
  "snd": "cp.snd",
  "temp": "cp.temp",
  "incl": "cp.incl",
  "ecc": "cp.ecc",
  "fdt": "cp.fdt",
  "rt": "cp.rt",
  "tsl": "cp.tsl",
  "tt": "cp.tt",
  "warp": "cp.warp",
  "stage": "cp.stage",
  "nstg": "cp.nstg",
  "grnd": "cp.grnd",
  "solar": "cp.solar",
  "ppit": "cp.ppit",
  "prol": "cp.prol",
  "cpos": "cp.cpos",
  "cpnt": "cp.cpnt",
  "cup": "cp.cup",
  "cname": "cp.cname",
  "pname": "cp.pname",
  "oapo": "cp.oapo",
  "operi": "cp.operi",
  "otta": "cp.otta",
  "ottp": "cp.ottp",
  "operiod": "cp.operiod",
  "aelem": "cp.aelem",
  "acom": "cp.acom",
  "bank": "cp.bank"
}
```

### inputState

```json
{
  "In.thr": "cp.in.thr",
  "In.pit": "cp.in.pit",
  "In.rol": "cp.in.rol",
  "In.yaw": "cp.in.yaw",
  "In.brk": "cp.in.brk",
  "In.s1": "cp.in.s1",
  "In.s2": "cp.in.s2",
  "In.s3": "cp.in.s3",
  "In.s4": "cp.in.s4",
  "In.tx": "cp.in.tx",
  "In.ty": "cp.in.ty",
  "In.tz": "cp.in.tz",
  "In.tm": "cp.in.tm"
}
```

### craft

```json
{
  "alt": "cp.craft.alt",
  "apo": "cp.craft.apo",
  "apot": "cp.craft.apot",
  "ecc": "cp.craft.ecc",
  "inc": "cp.craft.inc",
  "mass": "cp.craft.mass",
  "peri": "cp.craft.peri",
  "perit": "cp.craft.perit",
  "period": "cp.craft.period",
  "sma": "cp.craft.sma",
  "smm": "cp.craft.smm",
  "ta": "cp.craft.ta",
  "ma": "cp.craft.ma",
  "mm": "cp.craft.mm",
  "ra": "cp.craft.ra",
  "pa": "cp.craft.pa",
  "vel": "cp.craft.vel",
  "pos": "cp.craft.pos",
  "planet": "cp.craft.planet",
  "gnd": "cp.craft.gnd",
  "dest": "cp.craft.dest",
  "ispl": "cp.craft.ispl",
  "pcnt": "cp.craft.pcnt",
  "bmax": "cp.craft.bmax",
  "bmin": "cp.craft.bmin"
}
```

### part

```json
{
  "act": "cp.part.act",
  "drag": "cp.part.drag",
  "dmass": "cp.part.dmass",
  "mass": "cp.part.mass",
  "wmass": "cp.part.wmass",
  "temp": "cp.part.temp",
  "under": "cp.part.under",
  "type": "cp.part.type",
  "pos": "cp.part.pos",
  "this": "cp.part.this",
  "maxid": "cp.part.maxid",
  "minid": "cp.part.minid",
  "id2n": "cp.part.id2n"
}
```

### planet

```json
{
  "apo": "planet.apoapsis",
  "apot": "planet.apoapsistime",
  "peri": "planet.periapsis",
  "perit": "planet.periapsistime",
  "sma": "planet.semimajoraxis",
  "smm": "planet.semiminoraxis",
  "ecc": "planet.eccentricity",
  "inc": "planet.inclination",
  "ma": "planet.meananomaly",
  "mm": "planet.meanmotion",
  "ta": "planet.trueanomaly",
  "ra": "planet.rightascension",
  "pa": "planet.periapsisargument",
  "period": "planet.period",
  "mass": "planet.mass",
  "day": "planet.day",
  "year": "planet.year",
  "atmd": "planet.atmosphereDensity",
  "atmh": "planet.atmosphereHeight",
  "atms": "planet.atmosphereScale",
  "soi": "planet.soiradius",
  "ht": "planet.hasTerrain",
  "parent": "planet.parent",
  "children": "planet.childPlanets",
  "crafts": "planet.crafts",
  "cids": "planet.craftids",
  "struc": "planet.structures",
  "solpos": "planet.solarPosition",
  "vel": "planet.velocity",
  "pos": "planet.pos",
  "posasl": "planet.posasl"
}
```

### mathUnary

```json
{
  "sin": "mathfn.sin",
  "cos": "mathfn.cos",
  "tan": "mathfn.tan",
  "asin": "mathfn.asin",
  "acos": "mathfn.acos",
  "atan": "mathfn.atan",
  "abs": "mathfn.abs",
  "sqrt": "mathfn.sqrt",
  "floor": "mathfn.floor",
  "ceil": "mathfn.ceil",
  "round": "mathfn.round",
  "ln": "mathfn.ln",
  "log": "mathfn.log",
  "d2r": "mathfn.deg2rad",
  "r2d": "mathfn.rad2deg"
}
```

### mathBinary

```json
{
  "min": "bin.min",
  "max": "bin.max",
  "rand": "bin.rand",
  "atan2": "bin.atan2"
}
```

### inputAxes

```json
{
  "thr": "throttle",
  "pit": "pitch",
  "rol": "roll",
  "yaw": "yaw",
  "brk": "brake",
  "sl1": "slider1",
  "sl2": "slider2",
  "sl3": "slider3",
  "sl4": "slider4",
  "tx": "translateForward",
  "ty": "translateRight",
  "tz": "translateUp",
  "tm": "translationMode"
}
```

### navLocks

```json
{
  "P": "Prograde",
  "R": "Retrograde",
  "N": "Normal",
  "Anti": "Antinormal",
  "RadIn": "RadialIn",
  "RadOut": "RadialOut",
  "Tgt": "Target",
  "AntiTgt": "AntiTarget",
  "None": "None"
}
```

### camera

```json
{
  "zoom": "cam.zoom",
  "mode": "cam.mode",
  "modeIdx": "cam.modeIndex",
  "tilt": "cam.tilt",
  "rx": "cam.rotationX",
  "ry": "cam.rotationY",
  "toff": "cam.targetOffset"
}
```

### cameraXmlAttributes

```json
{
  "zoom": "zoom",
  "mode": "mode",
  "modeIdx": "modeIndex",
  "tilt": "tilt",
  "rx": "rotationX",
  "ry": "rotationY",
  "toff": "targetOffset"
}
```

### friendlyUnits

```json
{}
```

### mfdMembers

```json
{
  "p": "mfd.set.pos",
  "ap": "mfd.set.ap",
  "amn": "mfd.set.amn",
  "amx": "mfd.set.amx",
  "c": "mfd.set.color",
  "op": "mfd.set.opacity",
  "par": "mfd.set.parent",
  "piv": "mfd.set.pivot",
  "rot": "mfd.set.rotation",
  "scl": "mfd.set.scale",
  "sz": "mfd.set.size",
  "v": "mfd.gauge.value",
  "bg": "mfd.gauge.bg",
  "fc": "mfd.gauge.fill",
  "tc": "mfd.gauge.textcolor",
  "t": "mfd.label.text",
  "fs": "mfd.label.fontsize",
  "as": "mfd.label.autosize",
  "fa": "mfd.sprite.fillamount",
  "fm": "mfd.sprite.fillmethod",
  "ic": "mfd.sprite.icon",
  "len": "mfd.line.length",
  "th": "mfd.line.thickness",
  "top": "mfd.navball.top",
  "bot": "mfd.navball.bottom",
  "front": "mfd.order.front",
  "back": "mfd.order.back"
}
```

### mfdAnchors

```json
{
  "L": "mfd.anchor.left",
  "C": "mfd.anchor.center",
  "R": "mfd.anchor.right",
  "TL": "mfd.anchor.topleft",
  "TC": "mfd.anchor.topcenter",
  "TR": "mfd.anchor.topright",
  "BL": "mfd.anchor.bottomleft",
  "BC": "mfd.anchor.bottomcenter",
  "BR": "mfd.anchor.bottomright"
}
```

### mfdAlignments

```json
{
  "L": "mfd.align.left",
  "C": "mfd.align.center",
  "R": "mfd.align.right",
  "TL": "mfd.align.topleft",
  "TC": "mfd.align.topcenter",
  "TR": "mfd.align.topright",
  "BL": "mfd.align.bottomleft",
  "BC": "mfd.align.bottomcenter",
  "BR": "mfd.align.bottomright"
}
```

### mfdCreate

```json
{
  "R": "mfd.create.RadialGauge",
  "G": "mfd.create.RadialGauge",
  "L": "mfd.create.Label",
  "N": "mfd.create.Navball",
  "Rect": "mfd.create.Rectangle",
  "Ell": "mfd.create.Ellipse",
  "Line": "mfd.create.Line",
  "Tex": "mfd.create.Texture",
  "Map": "mfd.create.Map",
  "Ellipse": "mfd.create.Ellipse",
  "Label": "mfd.create.Label",
  "RadialGauge": "mfd.create.RadialGauge",
  "Rectangle": "mfd.create.Rectangle",
  "Texture": "mfd.create.Texture",
  "Navball": "mfd.create.Navball"
}
```

### mfdQueries

```json
{
  "widget.exists": "mfdq.widget.exists",
  "widget.pos": "mfdq.widget.pos",
  "widget.ap": "mfdq.widget.ap",
  "widget.amn": "mfdq.widget.amn",
  "widget.amx": "mfdq.widget.amx",
  "widget.pivot": "mfdq.widget.pivot",
  "widget.parent": "mfdq.widget.parent",
  "widget.rotation": "mfdq.widget.rotation",
  "widget.scale": "mfdq.widget.scale",
  "widget.size": "mfdq.widget.size",
  "widget.visible": "mfdq.widget.visible",
  "widget.color": "mfdq.widget.color",
  "label.text": "mfdq.label.text",
  "label.fontsize": "mfdq.label.fontsize",
  "label.autosize": "mfdq.label.autosize",
  "label.align": "mfdq.label.align",
  "sprite.fillamount": "mfdq.sprite.fillamount",
  "sprite.fillmethod": "mfdq.sprite.fillmethod",
  "sprite.icon": "mfdq.sprite.icon",
  "gauge.bg": "mfdq.gauge.bg",
  "gauge.fill": "mfdq.gauge.fill",
  "gauge.text": "mfdq.gauge.text",
  "gauge.textcolor": "mfdq.gauge.textcolor",
  "gauge.value": "mfdq.gauge.value",
  "tex.getpixel": "mfdq.tex.getpixel",
  "pos.d2l": "mfdq.pos.d2l",
  "pos.l2d": "mfdq.pos.l2d",
  "event.drag": "mfdq.event.drag",
  "event.down": "mfdq.event.down",
  "event.up": "mfdq.event.up",
  "event.click": "mfdq.event.click"
}
```

### eventHeaders

```json
{
  "S": "ev.flightstart",
  "M": "ev.receivemsg",
  "D": "ev.docked",
  "O": "ev.changesoi",
  "X": "ev.partexplode",
  "Y": "ev.partcollision",
  "N": null
}
```

### mfdEvents

```json
{
  "drag": "mfd.event.drag",
  "down": "mfd.event.down",
  "up": "mfd.event.up",
  "click": "mfd.event.click"
}
```

### specialExpressions

```json
{
  "_Screen": "mfd.screensize",
  "Freq": "sound.freq",
  "eval": "op.evaluate",
  "vec": "vec.literal",
  "vlen": "vec.length",
  "vdot": "vec.dot",
  "hex": "vec.hex",
  "j": "str.join",
  "f": "str.format",
  "u": "str.friendly",
  "sub": "str.substring",
  "cnt": "str.contains",
  "let": "str.letter",
  "len": "str.length",
  "Craft.n2id": "cp.craft.n2id",
  "Craft.id2n": "cp.craft.id2n",
  "Part.n2id": "cp.part.n2id",
  "Part.l2p": "cp.part.l2p",
  "Part.p2l": "cp.part.p2l",
  "Planet.llagl": "planet.llagl",
  "Planet.llasl": "planet.llasl"
}
```

### binaryOperators

```json
{
  "|": "bool.or",
  "&": "bool.and",
  "==": "cmp.=",
  "=": "cmp.=",
  "!=": "op.not(cmp.=)",
  ">": "cmp.g",
  ">=": "cmp.gte",
  "<": "cmp.l",
  "<=": "cmp.lte",
  "+": "bin.+",
  "-": "bin.-",
  "*": "bin.*",
  "/": "bin./",
  "^": "bin.^"
}
```

### statementForms

```json
{
  "? c {body}": "ctl.if",
  "e? c {body}": "ctl.elseif",
  "e {body}": "ctl.else",
  "# c {body}": "ctl.while",
  "repeat n {body}": "ctl.repeat",
  "for i a b c {body}": "ctl.for",
  "w c": "ctl.waituntil",
  "~ seconds": "ctl.waitseconds",
  "!": "ctl.break",
  "stage": "ctl.activatestage",
  "x = expr": "var.set",
  "x += expr": "var.change (scalar) / setlist.add (list)",
  "x -= expr": "var.change",
  "list[index] = expr": "setlist.set",
  "list << item, index": "setlist.insert",
  "list - index": "setlist.remove",
  "list.sort": "setlist.sort",
  "list.rev": "setlist.reverse",
  "list.clr": "setlist.clear",
  "list = [values]": "var.set.listinit",
  "d message duration": "disp.message",
  "log message flag": "disp.log",
  "bc \"ch\" payload": "msg.broadcast.local",
  "bcg \"ch\" payload": "msg.broadcast.craft",
  "bca \"ch\" payload": "msg.broadcast.all",
  "bcw \"ch\"": "msg.broadcastwait",
  "l mode": "input.locknav",
  "head property=expr": "input.heading",
  "time mode": "input.timemode",
  "switch expr": "craft.switch",
  "input \"title\" \"prompt\"": "ui.userinput",
  "agN=T": "input.ag",
  "axis=expr": "input.set",
  "g! / g?": "mfd.set.visible",
  "g.del": "mfd.destroy",
  "g.lp=\"a\" \"b\"": "mfd.line.points"
}
```

### expressionForms

```json
{
  "list[index]": "list.get",
  "#list": "list.length",
  "list ~ item": "list.index",
  "condition ? a : b": "op.conditional",
  "!expr": "op.not",
  "vec x y z": "vec.literal"
}
```

## 14. Complete extracted DSL block contracts

There are 401 entries in Block IDE definition order. Each entry includes its actual default generic template, original attribute contract, ordered argument/body slots, and advisory result/input hints. Templates are not necessarily meaningful complete programs. In particular, a branch template may require a preceding If, and zero/default arguments may need replacement.

In `arguments`, `slotIndex` is the original slot index and `argumentIndex` excludes body slots. In `bodies`, `bodyIndex` counts only body slots. Slot/attribute definitions retain their original flags. Labels added alongside them are English display aids. Attribute `options` contain actual values and label keys; `optionLabels` resolves those keys without changing the values. The complete raw XML definitions are in XML.md.

### `%ev.flightstart` — On Flight Start

Default generic form:

```text
%ev.flightstart()
```

```json
{
  "kind": "event",
  "attributes": [
    {
      "definition": {
        "name": "event",
        "type": "fixed",
        "value": "FlightStart"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%ev.receivemsg` — On Receive Message

Default generic form:

```text
%ev.receivemsg("")
```

```json
{
  "kind": "event",
  "attributes": [
    {
      "definition": {
        "name": "event",
        "type": "fixed",
        "value": "ReceiveMessage"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Channel",
      "definition": {
        "kind": "t",
        "labelKey": "arg.channel",
        "xmlAttrs": {
          "canReplace": "false"
        }
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.channel",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%ev.docked` — On Docked

Default generic form:

```text
%ev.docked()
```

```json
{
  "kind": "event",
  "attributes": [
    {
      "definition": {
        "name": "event",
        "type": "fixed",
        "value": "Docked"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%ev.changesoi` — On SOI Change

Default generic form:

```text
%ev.changesoi()
```

```json
{
  "kind": "event",
  "attributes": [
    {
      "definition": {
        "name": "event",
        "type": "fixed",
        "value": "ChangeSoi"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%ev.partexplode` — On Part Explode

Default generic form:

```text
%ev.partexplode()
```

```json
{
  "kind": "event",
  "attributes": [
    {
      "definition": {
        "name": "event",
        "type": "fixed",
        "value": "PartExplode"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%ev.partcollision` — On Part Collision

Default generic form:

```text
%ev.partcollision()
```

```json
{
  "kind": "event",
  "attributes": [
    {
      "definition": {
        "name": "event",
        "type": "fixed",
        "value": "PartCollision"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%ctl.waituntil` — Wait Until

Default generic form:

```text
%ctl.waituntil(0)
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Condition",
      "definition": {
        "kind": "e",
        "labelKey": "arg.condition"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.condition",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%ctl.if` — If

Default generic form:

```text
%ctl.if(0) {
}
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Condition",
      "definition": {
        "kind": "e",
        "labelKey": "arg.condition"
      }
    }
  ],
  "bodies": [
    {
      "slotIndex": 1,
      "bodyIndex": 0,
      "label": "Then",
      "definition": {
        "kind": "body",
        "labelKey": "arg.then"
      }
    }
  ],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.condition",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.then",
        "defaultShape": "body",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%ctl.elseif` — Else If

Default generic form:

```text
%ctl.elseif(0) {
}
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Condition",
      "definition": {
        "kind": "e",
        "labelKey": "arg.condition"
      }
    }
  ],
  "bodies": [
    {
      "slotIndex": 1,
      "bodyIndex": 0,
      "label": "Then",
      "definition": {
        "kind": "body",
        "labelKey": "arg.then"
      }
    }
  ],
  "sibling": true,
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.condition",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.then",
        "defaultShape": "body",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%ctl.else` — Else

Default generic form:

```text
%ctl.else(T) {
}
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "always",
      "definition": {
        "kind": "b",
        "fixed": true,
        "labelKey": "arg.always"
      }
    }
  ],
  "bodies": [
    {
      "slotIndex": 1,
      "bodyIndex": 0,
      "label": "Then",
      "definition": {
        "kind": "body",
        "labelKey": "arg.then"
      }
    }
  ],
  "sibling": true,
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.always",
        "defaultShape": "bool",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.then",
        "defaultShape": "body",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%ctl.while` — While

Default generic form:

```text
%ctl.while(0) {
}
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Condition",
      "definition": {
        "kind": "e",
        "labelKey": "arg.condition"
      }
    }
  ],
  "bodies": [
    {
      "slotIndex": 1,
      "bodyIndex": 0,
      "label": "Loop Body",
      "definition": {
        "kind": "body",
        "labelKey": "arg.loop"
      }
    }
  ],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.condition",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.loop",
        "defaultShape": "body",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%ctl.break` — Break

Default generic form:

```text
%ctl.break()
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%ctl.activatestage` — Activate Stage

Default generic form:

```text
%ctl.activatestage()
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%ctl.waitseconds` — Wait Seconds

Default generic form:

```text
%ctl.waitseconds(0)
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Seconds",
      "definition": {
        "kind": "e",
        "labelKey": "arg.seconds"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.seconds",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%ctl.repeat` — Repeat N Times

Default generic form:

```text
%ctl.repeat(0) {
}
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Count",
      "definition": {
        "kind": "e",
        "labelKey": "arg.count"
      }
    }
  ],
  "bodies": [
    {
      "slotIndex": 1,
      "bodyIndex": 0,
      "label": "Loop Body",
      "definition": {
        "kind": "body",
        "labelKey": "arg.loop"
      }
    }
  ],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.count",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.loop",
        "defaultShape": "body",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%ctl.for` — For Loop

Default generic form:

```text
%ctl.for{var:"i"}(0,0,0) {
}
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "var",
        "type": "text",
        "default": "i"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Start",
      "definition": {
        "kind": "e",
        "labelKey": "arg.start"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "End",
      "definition": {
        "kind": "e",
        "labelKey": "arg.end"
      }
    },
    {
      "slotIndex": 2,
      "argumentIndex": 2,
      "label": "Step",
      "definition": {
        "kind": "e",
        "labelKey": "arg.step"
      }
    }
  ],
  "bodies": [
    {
      "slotIndex": 3,
      "bodyIndex": 0,
      "label": "Loop Body",
      "definition": {
        "kind": "body",
        "labelKey": "arg.loop"
      }
    }
  ],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.start",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.end",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 2,
        "labelKey": "arg.step",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 3,
        "labelKey": "arg.loop",
        "defaultShape": "body",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%misc.comment` — Comment

Default generic form:

```text
%misc.comment("")
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Comment",
      "definition": {
        "kind": "t",
        "labelKey": "arg.comment",
        "xmlAttrs": {
          "style": "comment-text",
          "canReplace": "false"
        }
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.comment",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%var.set` — Set Variable

Default generic form:

```text
%var.set(%var.ref{variableName:"x"}(),0)
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Variable",
      "definition": {
        "kind": "varref",
        "labelKey": "arg.variable"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.variable",
        "defaultShape": "dynamic",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%var.change` — Change Variable

Default generic form:

```text
%var.change(%var.ref{variableName:"x"}(),0)
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Variable",
      "definition": {
        "kind": "varref",
        "labelKey": "arg.variable"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Delta",
      "definition": {
        "kind": "e",
        "labelKey": "arg.delta"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.variable",
        "defaultShape": "dynamic",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.delta",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%var.set.listinit` — Create List

Default generic form:

```text
%var.set.listinit(%var.ref.list{variableName:"x"}(),0)
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Variable",
      "definition": {
        "kind": "varref",
        "labelKey": "arg.variable",
        "isList": true
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.variable",
        "defaultShape": "list",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%var.ref` — Variable Reference

Default generic form:

```text
%var.ref{variableName:"x"}()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "list",
        "type": "fixed",
        "value": "false"
      }
    },
    {
      "definition": {
        "name": "local",
        "type": "fixed",
        "value": "false"
      }
    },
    {
      "definition": {
        "name": "variableName",
        "type": "text",
        "default": "x"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "dynamic",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%var.ref.local` — Local Variable Reference

Default generic form:

```text
%var.ref.local{variableName:"i"}()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "list",
        "type": "fixed",
        "value": "false"
      }
    },
    {
      "definition": {
        "name": "local",
        "type": "fixed",
        "value": "true"
      }
    },
    {
      "definition": {
        "name": "variableName",
        "type": "text",
        "default": "i"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "dynamic",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%var.ref.list` — List Reference

Default generic form:

```text
%var.ref.list{variableName:"list"}()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "list",
        "type": "fixed",
        "value": "true"
      }
    },
    {
      "definition": {
        "name": "local",
        "type": "fixed",
        "value": "false"
      }
    },
    {
      "definition": {
        "name": "variableName",
        "type": "text",
        "default": "list"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "list",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%var.ref.list.local` — Local List Reference

Default generic form:

```text
%var.ref.list.local{variableName:"list"}()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "list",
        "type": "fixed",
        "value": "true"
      }
    },
    {
      "definition": {
        "name": "local",
        "type": "fixed",
        "value": "true"
      }
    },
    {
      "definition": {
        "name": "variableName",
        "type": "text",
        "default": "list"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "list",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cmp.=` — Equals (=)

Default generic form:

```text
%cmp.=(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Left",
      "definition": {
        "kind": "e",
        "labelKey": "arg.left"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Right",
      "definition": {
        "kind": "e",
        "labelKey": "arg.right"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "bool",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.left",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.right",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cmp.g` — Greater Than (>)

Default generic form:

```text
%cmp.g(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Left",
      "definition": {
        "kind": "e",
        "labelKey": "arg.left"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Right",
      "definition": {
        "kind": "e",
        "labelKey": "arg.right"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "bool",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.left",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.right",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cmp.l` — Less Than (<)

Default generic form:

```text
%cmp.l(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Left",
      "definition": {
        "kind": "e",
        "labelKey": "arg.left"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Right",
      "definition": {
        "kind": "e",
        "labelKey": "arg.right"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "bool",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.left",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.right",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cmp.gte` — Greater or Equal (≥)

Default generic form:

```text
%cmp.gte(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Left",
      "definition": {
        "kind": "e",
        "labelKey": "arg.left"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Right",
      "definition": {
        "kind": "e",
        "labelKey": "arg.right"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "bool",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.left",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.right",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cmp.lte` — Less or Equal (≤)

Default generic form:

```text
%cmp.lte(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Left",
      "definition": {
        "kind": "e",
        "labelKey": "arg.left"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Right",
      "definition": {
        "kind": "e",
        "labelKey": "arg.right"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "bool",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.left",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.right",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%bin.+` — Add (+)

Default generic form:

```text
%bin.+(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Left",
      "definition": {
        "kind": "e",
        "labelKey": "arg.left"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Right",
      "definition": {
        "kind": "e",
        "labelKey": "arg.right"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "dynamic",
      "dimensions": null,
      "unit": null,
      "usage": "operands",
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.left",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.right",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%bin.-` — Subtract (−)

Default generic form:

```text
%bin.-(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Left",
      "definition": {
        "kind": "e",
        "labelKey": "arg.left"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Right",
      "definition": {
        "kind": "e",
        "labelKey": "arg.right"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "dynamic",
      "dimensions": null,
      "unit": null,
      "usage": "operands",
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.left",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.right",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%bin.*` — Multiply (×)

Default generic form:

```text
%bin.*(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Left",
      "definition": {
        "kind": "e",
        "labelKey": "arg.left"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Right",
      "definition": {
        "kind": "e",
        "labelKey": "arg.right"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "dynamic",
      "dimensions": null,
      "unit": null,
      "usage": "operands",
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.left",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.right",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%bin./` — Divide (÷)

Default generic form:

```text
%bin./(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Left",
      "definition": {
        "kind": "e",
        "labelKey": "arg.left"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Right",
      "definition": {
        "kind": "e",
        "labelKey": "arg.right"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "dynamic",
      "dimensions": null,
      "unit": null,
      "usage": "operands",
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.left",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.right",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%bin.^` — Power (^)

Default generic form:

```text
%bin.^(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Left",
      "definition": {
        "kind": "e",
        "labelKey": "arg.left"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Right",
      "definition": {
        "kind": "e",
        "labelKey": "arg.right"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.left",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.right",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%bin.%` — a % b

Default generic form:

```text
%bin.%(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Left",
      "definition": {
        "kind": "e",
        "labelKey": "arg.left"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Right",
      "definition": {
        "kind": "e",
        "labelKey": "arg.right"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.left",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.right",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%bin.atan2` — Atan2

Default generic form:

```text
%bin.atan2(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Y",
      "definition": {
        "kind": "e",
        "labelKey": "arg.y"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "X",
      "definition": {
        "kind": "e",
        "labelKey": "arg.x"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.y",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.x",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%bin.min` — Min

Default generic form:

```text
%bin.min(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "A",
      "definition": {
        "kind": "e",
        "labelKey": "arg.a"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "B",
      "definition": {
        "kind": "e",
        "labelKey": "arg.b"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.a",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.b",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%bin.max` — Max

Default generic form:

```text
%bin.max(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "A",
      "definition": {
        "kind": "e",
        "labelKey": "arg.a"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "B",
      "definition": {
        "kind": "e",
        "labelKey": "arg.b"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.a",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.b",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%bin.rand` — Random

Default generic form:

```text
%bin.rand(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Min",
      "definition": {
        "kind": "e",
        "labelKey": "arg.min"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Max",
      "definition": {
        "kind": "e",
        "labelKey": "arg.max"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.min",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.max",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%bool.and` — And

Default generic form:

```text
%bool.and(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "A",
      "definition": {
        "kind": "e",
        "labelKey": "arg.a"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "B",
      "definition": {
        "kind": "e",
        "labelKey": "arg.b"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "bool",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.a",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.b",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%bool.or` — Or

Default generic form:

```text
%bool.or(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "A",
      "definition": {
        "kind": "e",
        "labelKey": "arg.a"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "B",
      "definition": {
        "kind": "e",
        "labelKey": "arg.b"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "bool",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.a",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.b",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%op.not` — Not

Default generic form:

```text
%op.not(0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "bool",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mathfn.abs` — abs(x)

Default generic form:

```text
%mathfn.abs(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "function",
        "type": "fixed",
        "value": "abs"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mathfn.sin` — sin(x)

Default generic form:

```text
%mathfn.sin(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "function",
        "type": "fixed",
        "value": "sin"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mathfn.cos` — cos(x)

Default generic form:

```text
%mathfn.cos(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "function",
        "type": "fixed",
        "value": "cos"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mathfn.tan` — tan(x)

Default generic form:

```text
%mathfn.tan(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "function",
        "type": "fixed",
        "value": "tan"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mathfn.asin` — asin(x)

Default generic form:

```text
%mathfn.asin(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "function",
        "type": "fixed",
        "value": "asin"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": "RAD",
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mathfn.acos` — acos(x)

Default generic form:

```text
%mathfn.acos(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "function",
        "type": "fixed",
        "value": "acos"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": "RAD",
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mathfn.atan` — atan(x)

Default generic form:

```text
%mathfn.atan(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "function",
        "type": "fixed",
        "value": "atan"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": "RAD",
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mathfn.sqrt` — sqrt(x)

Default generic form:

```text
%mathfn.sqrt(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "function",
        "type": "fixed",
        "value": "sqrt"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mathfn.floor` — floor(x)

Default generic form:

```text
%mathfn.floor(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "function",
        "type": "fixed",
        "value": "floor"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mathfn.ceil` — ceil(x)

Default generic form:

```text
%mathfn.ceil(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "function",
        "type": "fixed",
        "value": "ceiling"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mathfn.round` — round(x)

Default generic form:

```text
%mathfn.round(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "function",
        "type": "fixed",
        "value": "round"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mathfn.ln` — ln(x)

Default generic form:

```text
%mathfn.ln(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "function",
        "type": "fixed",
        "value": "ln"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mathfn.log` — log(x)

Default generic form:

```text
%mathfn.log(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "function",
        "type": "fixed",
        "value": "log"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mathfn.deg2rad` — deg→rad

Default generic form:

```text
%mathfn.deg2rad(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "function",
        "type": "fixed",
        "value": "deg2rad"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mathfn.rad2deg` — rad→deg

Default generic form:

```text
%mathfn.rad2deg(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "function",
        "type": "fixed",
        "value": "rad2deg"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%const.bool` — Boolean

Default generic form:

```text
%const.bool{bool:"true"}()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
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
      },
      "optionLabels": [
        {
          "value": "true",
          "label": "True"
        },
        {
          "value": "false",
          "label": "False"
        }
      ]
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "bool",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%const.number` — Number

Default generic form:

```text
%const.number{number:0}()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "number",
        "type": "number",
        "default": 0
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%const.text` — Text

Default generic form:

```text
%const.text{text:""}()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "text",
        "type": "text",
        "default": ""
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%op.conditional` — Conditional (?:)

Default generic form:

```text
%op.conditional(0,0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Condition",
      "definition": {
        "kind": "e",
        "labelKey": "arg.condition"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "If True",
      "definition": {
        "kind": "e",
        "labelKey": "arg.iftrue"
      }
    },
    {
      "slotIndex": 2,
      "argumentIndex": 2,
      "label": "If False",
      "definition": {
        "kind": "e",
        "labelKey": "arg.iffalse"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "dynamic",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.condition",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.iftrue",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 2,
        "labelKey": "arg.iffalse",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%op.evaluate` — Evaluate Expression

Default generic form:

```text
%op.evaluate(0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "dynamic",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%str.join` — Join Text

Default generic form:

```text
%str.join(0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [],
  "bodies": [],
  "variadicSlot": {
    "kind": "e",
    "labelKey": "arg.part",
    "min": 1
  },
  "trailingBlank": true,
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%str.format` — Format Text

Default generic form:

```text
%str.format(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Format",
      "definition": {
        "kind": "e",
        "labelKey": "arg.formatstr"
      }
    }
  ],
  "bodies": [],
  "variadicSlot": {
    "kind": "e",
    "labelKey": "arg.value",
    "min": 1
  },
  "trailingBlank": true,
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.formatstr",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%str.friendly` — Friendly Units

Default generic form:

```text
%str.friendly{subOp:"distance"}(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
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
      },
      "optionLabels": [
        {
          "value": "acceleration",
          "label": "Acceleration"
        },
        {
          "value": "angularvelocity",
          "label": "Angular Velocity"
        },
        {
          "value": "coordinate",
          "label": "Coordinate"
        },
        {
          "value": "density",
          "label": "Density"
        },
        {
          "value": "distance",
          "label": "Distance"
        },
        {
          "value": "energy",
          "label": "Energy"
        },
        {
          "value": "force",
          "label": "Force"
        },
        {
          "value": "isp",
          "label": "Isp"
        },
        {
          "value": "mass",
          "label": "Mass"
        },
        {
          "value": "power",
          "label": "Power"
        },
        {
          "value": "pressure",
          "label": "Pressure"
        },
        {
          "value": "temperature",
          "label": "Temperature"
        },
        {
          "value": "time",
          "label": "Time"
        },
        {
          "value": "date",
          "label": "Date"
        },
        {
          "value": "velocity",
          "label": "Velocity"
        }
      ]
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%str.substring` — Substring

Default generic form:

```text
%str.substring(0,0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Start",
      "definition": {
        "kind": "e",
        "labelKey": "arg.start"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Length",
      "definition": {
        "kind": "e",
        "labelKey": "arg.length"
      }
    },
    {
      "slotIndex": 2,
      "argumentIndex": 2,
      "label": "Text",
      "definition": {
        "kind": "e",
        "labelKey": "arg.text"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.start",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.length",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 2,
        "labelKey": "arg.text",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%str.contains` — Contains

Default generic form:

```text
%str.contains(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Text",
      "definition": {
        "kind": "e",
        "labelKey": "arg.text"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Search",
      "definition": {
        "kind": "e",
        "labelKey": "arg.search"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "bool",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.text",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.search",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%str.letter` — Letter At

Default generic form:

```text
%str.letter(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Index",
      "definition": {
        "kind": "e",
        "labelKey": "arg.index"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Text",
      "definition": {
        "kind": "e",
        "labelKey": "arg.text"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.index",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.text",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%str.length` — Text Length

Default generic form:

```text
%str.length(0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Text",
      "definition": {
        "kind": "e",
        "labelKey": "arg.text"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.text",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%vec.literal` — Vector

Default generic form:

```text
%vec.literal(0,0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "X",
      "definition": {
        "kind": "e",
        "labelKey": "arg.x"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Y",
      "definition": {
        "kind": "e",
        "labelKey": "arg.y"
      }
    },
    {
      "slotIndex": 2,
      "argumentIndex": 2,
      "label": "Z",
      "definition": {
        "kind": "e",
        "labelKey": "arg.z"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": 3,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.x",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.y",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      },
      {
        "slot": 2,
        "labelKey": "arg.z",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%vec.length` — Vector Length

Default generic form:

```text
%vec.length(0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Vector",
      "definition": {
        "kind": "e",
        "labelKey": "arg.vector"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.vector",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%vec.norm` — Vector Normalize

Default generic form:

```text
%vec.norm(0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Vector",
      "definition": {
        "kind": "e",
        "labelKey": "arg.vector"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.vector",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%vec.x` — Vector X Component

Default generic form:

```text
%vec.x(0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Vector",
      "definition": {
        "kind": "e",
        "labelKey": "arg.vector"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.vector",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%vec.y` — Vector Y Component

Default generic form:

```text
%vec.y(0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Vector",
      "definition": {
        "kind": "e",
        "labelKey": "arg.vector"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.vector",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%vec.z` — Vector Z Component

Default generic form:

```text
%vec.z(0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Vector",
      "definition": {
        "kind": "e",
        "labelKey": "arg.vector"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.vector",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%vec.dot` — Vector Dot Product

Default generic form:

```text
%vec.dot(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "A",
      "definition": {
        "kind": "e",
        "labelKey": "arg.a"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "B",
      "definition": {
        "kind": "e",
        "labelKey": "arg.b"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.a",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.b",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%vec.angle` — Vector Angle

Default generic form:

```text
%vec.angle(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "A",
      "definition": {
        "kind": "e",
        "labelKey": "arg.a"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "B",
      "definition": {
        "kind": "e",
        "labelKey": "arg.b"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.a",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.b",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%vec.clamp` — Vector Clamp

Default generic form:

```text
%vec.clamp(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "A",
      "definition": {
        "kind": "e",
        "labelKey": "arg.a"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "B",
      "definition": {
        "kind": "e",
        "labelKey": "arg.b"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.a",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.b",
        "defaultShape": "any",
        "expected": {
          "type": "unknown",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "unverified"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%vec.cross` — Vector Cross Product

Default generic form:

```text
%vec.cross(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "A",
      "definition": {
        "kind": "e",
        "labelKey": "arg.a"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "B",
      "definition": {
        "kind": "e",
        "labelKey": "arg.b"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.a",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.b",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%vec.dist` — Vector Distance

Default generic form:

```text
%vec.dist(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "A",
      "definition": {
        "kind": "e",
        "labelKey": "arg.a"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "B",
      "definition": {
        "kind": "e",
        "labelKey": "arg.b"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.a",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.b",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%vec.min` — Vector Min

Default generic form:

```text
%vec.min(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "A",
      "definition": {
        "kind": "e",
        "labelKey": "arg.a"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "B",
      "definition": {
        "kind": "e",
        "labelKey": "arg.b"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.a",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.b",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%vec.max` — Vector Max

Default generic form:

```text
%vec.max(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "A",
      "definition": {
        "kind": "e",
        "labelKey": "arg.a"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "B",
      "definition": {
        "kind": "e",
        "labelKey": "arg.b"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.a",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.b",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%vec.project` — Vector Projection

Default generic form:

```text
%vec.project(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "A",
      "definition": {
        "kind": "e",
        "labelKey": "arg.a"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "B",
      "definition": {
        "kind": "e",
        "labelKey": "arg.b"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.a",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.b",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%vec.scale` — Vector Scale

Default generic form:

```text
%vec.scale(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "A",
      "definition": {
        "kind": "e",
        "labelKey": "arg.a"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "B",
      "definition": {
        "kind": "e",
        "labelKey": "arg.b"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.a",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.b",
        "defaultShape": "any",
        "expected": {
          "type": "unknown",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "unverified"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%vec.hex` — Hex to Vector

Default generic form:

```text
%vec.hex("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Hex Color",
      "definition": {
        "kind": "t",
        "labelKey": "arg.hex"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": "color",
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.hex",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": "hex-color",
          "basis": "definition"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%list.create` — Create List (CSV)

Default generic form:

```text
%list.create("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Items (comma-separated)",
      "definition": {
        "kind": "t",
        "labelKey": "arg.csv"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "list",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.csv",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%list.get` — Get List Item

Default generic form:

```text
%list.get(%var.ref.list{variableName:"x"}(),0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "List",
      "definition": {
        "kind": "varref",
        "labelKey": "arg.list",
        "isList": true
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Index",
      "definition": {
        "kind": "e",
        "labelKey": "arg.index"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "dynamic",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.list",
        "defaultShape": "list",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.index",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%list.index` — Find Item Index

Default generic form:

```text
%list.index(%var.ref.list{variableName:"x"}(),0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "List",
      "definition": {
        "kind": "varref",
        "labelKey": "arg.list",
        "isList": true
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Item",
      "definition": {
        "kind": "e",
        "labelKey": "arg.item"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.list",
        "defaultShape": "list",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.item",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%list.length` — List Length

Default generic form:

```text
%list.length(%var.ref.list{variableName:"x"}())
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "List",
      "definition": {
        "kind": "varref",
        "labelKey": "arg.list",
        "isList": true
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.list",
        "defaultShape": "list",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%setlist.add` — Add to List

Default generic form:

```text
%setlist.add(%var.ref.list{variableName:"x"}(),0)
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "List",
      "definition": {
        "kind": "varref",
        "labelKey": "arg.list",
        "isList": true
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Item",
      "definition": {
        "kind": "e",
        "labelKey": "arg.item"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.list",
        "defaultShape": "list",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.item",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%setlist.insert` — Insert into List

Default generic form:

```text
%setlist.insert(%var.ref.list{variableName:"x"}(),0,0)
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "List",
      "definition": {
        "kind": "varref",
        "labelKey": "arg.list",
        "isList": true
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Index",
      "definition": {
        "kind": "e",
        "labelKey": "arg.index"
      }
    },
    {
      "slotIndex": 2,
      "argumentIndex": 2,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.item2"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.list",
        "defaultShape": "list",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.index",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 2,
        "labelKey": "arg.item2",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%setlist.remove` — Remove from List

Default generic form:

```text
%setlist.remove(%var.ref.list{variableName:"x"}(),0)
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "List",
      "definition": {
        "kind": "varref",
        "labelKey": "arg.list",
        "isList": true
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Item",
      "definition": {
        "kind": "e",
        "labelKey": "arg.item"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.list",
        "defaultShape": "list",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.item",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%setlist.set` — Set List Item

Default generic form:

```text
%setlist.set(%var.ref.list{variableName:"x"}(),0,0)
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "List",
      "definition": {
        "kind": "varref",
        "labelKey": "arg.list",
        "isList": true
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Item",
      "definition": {
        "kind": "e",
        "labelKey": "arg.item"
      }
    },
    {
      "slotIndex": 2,
      "argumentIndex": 2,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.item2"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.list",
        "defaultShape": "list",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.item",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 2,
        "labelKey": "arg.item2",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%setlist.sort` — Sort List

Default generic form:

```text
%setlist.sort(%var.ref.list{variableName:"x"}())
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "List",
      "definition": {
        "kind": "varref",
        "labelKey": "arg.list",
        "isList": true
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.list",
        "defaultShape": "list",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%setlist.reverse` — Reverse List

Default generic form:

```text
%setlist.reverse(%var.ref.list{variableName:"x"}())
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "List",
      "definition": {
        "kind": "varref",
        "labelKey": "arg.list",
        "isList": true
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.list",
        "defaultShape": "list",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%setlist.clear` — Clear List

Default generic form:

```text
%setlist.clear(%var.ref.list{variableName:"x"}())
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "List",
      "definition": {
        "kind": "varref",
        "labelKey": "arg.list",
        "isList": true
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.list",
        "defaultShape": "list",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%input.set` — Set Control Input

Default generic form:

```text
%input.set{input:"throttle"}(0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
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
      },
      "optionLabels": [
        {
          "value": "throttle",
          "label": "Throttle"
        },
        {
          "value": "pitch",
          "label": "Pitch"
        },
        {
          "value": "roll",
          "label": "Roll"
        },
        {
          "value": "yaw",
          "label": "Yaw"
        },
        {
          "value": "brake",
          "label": "Brake"
        },
        {
          "value": "slider1",
          "label": "Slider 1"
        },
        {
          "value": "slider2",
          "label": "Slider 2"
        },
        {
          "value": "slider3",
          "label": "Slider 3"
        },
        {
          "value": "slider4",
          "label": "Slider 4"
        },
        {
          "value": "translateForward",
          "label": "Translate Forward"
        },
        {
          "value": "translateRight",
          "label": "Translate Right"
        },
        {
          "value": "translateUp",
          "label": "Translate Up"
        },
        {
          "value": "translationMode",
          "label": "Translation Mode"
        }
      ]
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "screenshot"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%input.ag` — Set Activation Group

Default generic form:

```text
%input.ag("",T)
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Group #",
      "definition": {
        "kind": "t",
        "labelKey": "arg.agnumber"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "State",
      "definition": {
        "kind": "b",
        "labelKey": "arg.state"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.agnumber",
        "defaultShape": "text",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.state",
        "defaultShape": "bool",
        "expected": {
          "type": "bool",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "definition"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%input.locknav` — Lock Nav Sphere

Default generic form:

```text
%input.locknav{indicatorType:"Prograde"}()
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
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
      },
      "optionLabels": [
        {
          "value": "Prograde",
          "label": "Prograde"
        },
        {
          "value": "Retrograde",
          "label": "Retrograde"
        },
        {
          "value": "Normal",
          "label": "Normal"
        },
        {
          "value": "Antinormal",
          "label": "Antinormal"
        },
        {
          "value": "RadialIn",
          "label": "Radial In"
        },
        {
          "value": "RadialOut",
          "label": "Radial Out"
        },
        {
          "value": "Target",
          "label": "Target"
        },
        {
          "value": "AntiTarget",
          "label": "Anti-Target"
        },
        {
          "value": "None",
          "label": "None (unlock)"
        }
      ]
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%input.heading` — Set Target Heading

Default generic form:

```text
%input.heading{property:"heading"}(0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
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
      },
      "optionLabels": [
        {
          "value": "heading",
          "label": "Heading"
        },
        {
          "value": "pitch",
          "label": "Pitch"
        },
        {
          "value": "pid-pitch",
          "label": "Autopilot Pitch (PID)"
        },
        {
          "value": "pid-roll",
          "label": "Autopilot Roll (PID)"
        }
      ]
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": "DEG",
          "usage": null,
          "basis": "screenshot"
        }
      }
    ],
    "variants": {
      "attribute": "property",
      "values": {
        "heading": {
          "0": {
            "type": "number",
            "dimensions": null,
            "unit": "DEG",
            "usage": null,
            "basis": "screenshot"
          }
        },
        "pitch": {
          "0": {
            "type": "number",
            "dimensions": null,
            "unit": "DEG",
            "usage": null,
            "basis": "screenshot"
          }
        },
        "pid-pitch": {
          "0": {
            "type": "vector",
            "dimensions": 3,
            "unit": null,
            "usage": "pid",
            "basis": "user-confirmed"
          }
        },
        "pid-roll": {
          "0": {
            "type": "vector",
            "dimensions": 3,
            "unit": null,
            "usage": "pid",
            "basis": "user-confirmed"
          }
        }
      }
    },
    "advisoryOnly": true
  }
}
```

### `%input.timemode` — Set Time Mode

Default generic form:

```text
%input.timemode{mode:"Normal"}()
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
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
      },
      "optionLabels": [
        {
          "value": "Normal",
          "label": "Normal"
        },
        {
          "value": "SlowMotion",
          "label": "Slow Motion"
        },
        {
          "value": "FastForward",
          "label": "Fast Forward"
        },
        {
          "value": "Paused",
          "label": "Paused"
        },
        {
          "value": "TimeWarp1",
          "label": "Time Warp ×1"
        },
        {
          "value": "TimeWarp2",
          "label": "Time Warp ×2"
        },
        {
          "value": "TimeWarp3",
          "label": "Time Warp ×3"
        },
        {
          "value": "TimeWarp4",
          "label": "Time Warp ×4"
        },
        {
          "value": "TimeWarp5",
          "label": "Time Warp ×5"
        },
        {
          "value": "TimeWarp6",
          "label": "Time Warp ×6"
        },
        {
          "value": "TimeWarp7",
          "label": "Time Warp ×7"
        },
        {
          "value": "TimeWarp8",
          "label": "Time Warp ×8"
        },
        {
          "value": "TimeWarp9",
          "label": "Time Warp ×9"
        },
        {
          "value": "TimeWarp10",
          "label": "Time Warp ×10"
        }
      ]
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cam.zoom` — Camera Zoom

Default generic form:

```text
%cam.zoom(0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "zoom"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cam.mode` — Camera Mode

Default generic form:

```text
%cam.mode(0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "mode"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "screenshot"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cam.modeIndex` — Camera Mode Index

Default generic form:

```text
%cam.modeIndex(0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "modeIndex"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "screenshot"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cam.tilt` — Camera Tilt

Default generic form:

```text
%cam.tilt(0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "tilt"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "screenshot"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cam.rotationX` — Camera Pitch (Rot X)

Default generic form:

```text
%cam.rotationX(0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "rotationX"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "screenshot"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cam.rotationY` — Camera Yaw (Rot Y)

Default generic form:

```text
%cam.rotationY(0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "rotationY"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "screenshot"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cam.targetOffset` — Camera Target Offset

Default generic form:

```text
%cam.targetOffset(0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "targetOffset"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%msg.broadcast.local` — Broadcast (Local)

Default generic form:

```text
%msg.broadcast.local("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "global",
        "type": "fixed",
        "value": "false"
      }
    },
    {
      "definition": {
        "name": "local",
        "type": "fixed",
        "value": "true"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Channel",
      "definition": {
        "kind": "t",
        "labelKey": "arg.channel"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Payload",
      "definition": {
        "kind": "e",
        "labelKey": "arg.payload"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.channel",
        "defaultShape": "text",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.payload",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%msg.broadcast.craft` — Broadcast (This Craft)

Default generic form:

```text
%msg.broadcast.craft("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "global",
        "type": "fixed",
        "value": "false"
      }
    },
    {
      "definition": {
        "name": "local",
        "type": "fixed",
        "value": "false"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Channel",
      "definition": {
        "kind": "t",
        "labelKey": "arg.channel"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Payload",
      "definition": {
        "kind": "e",
        "labelKey": "arg.payload"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.channel",
        "defaultShape": "text",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.payload",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%msg.broadcast.all` — Broadcast (All Crafts)

Default generic form:

```text
%msg.broadcast.all("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "global",
        "type": "fixed",
        "value": "true"
      }
    },
    {
      "definition": {
        "name": "local",
        "type": "fixed",
        "value": "true"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Channel",
      "definition": {
        "kind": "t",
        "labelKey": "arg.channel"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Payload",
      "definition": {
        "kind": "e",
        "labelKey": "arg.payload"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.channel",
        "defaultShape": "text",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.payload",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%msg.broadcastwait` — Broadcast and Wait

Default generic form:

```text
%msg.broadcastwait("")
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Channel",
      "definition": {
        "kind": "t",
        "labelKey": "arg.channel"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.channel",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%disp.message` — Display Message

Default generic form:

```text
%disp.message(0,0)
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Message",
      "definition": {
        "kind": "e",
        "labelKey": "arg.message"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Duration (s)",
      "definition": {
        "kind": "e",
        "labelKey": "arg.duration"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.message",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.duration",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%disp.log` — Log to Flight Log

Default generic form:

```text
%disp.log(0,T)
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Message",
      "definition": {
        "kind": "e",
        "labelKey": "arg.message"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Newline",
      "definition": {
        "kind": "b",
        "fixed": true,
        "labelKey": "arg.newline"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.message",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.newline",
        "defaultShape": "bool",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%craft.switch` — Switch Active Craft

Default generic form:

```text
%craft.switch(0)
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Target",
      "definition": {
        "kind": "e",
        "labelKey": "arg.target"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.target",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%ui.userinput` — Ask User for Input

Default generic form:

```text
%ui.userinput("","")
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Title",
      "definition": {
        "kind": "t",
        "labelKey": "arg.title"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Prompt",
      "definition": {
        "kind": "t",
        "labelKey": "arg.prompt"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.title",
        "defaultShape": "text",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.prompt",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%part.pa.setact` — Set Part Activated

Default generic form:

```text
%part.pa.setact(0,0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Part.SetActivated"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Part ID",
      "definition": {
        "kind": "e",
        "labelKey": "arg.partid"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.partid",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "bool",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "screenshot"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%part.pa.setfocus` — Set Part Focus

Default generic form:

```text
%part.pa.setfocus(0,0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Part.SetFocused"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Part ID",
      "definition": {
        "kind": "e",
        "labelKey": "arg.partid"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.partid",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "bool",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "screenshot"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%part.pa.setname` — Set Part Name

Default generic form:

```text
%part.pa.setname(0,0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Part.SetName"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Part ID",
      "definition": {
        "kind": "e",
        "labelKey": "arg.partid"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.partid",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "screenshot"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%part.pa.explode` — Explode Part

Default generic form:

```text
%part.pa.explode(0,0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Part.SetExplode"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Part ID",
      "definition": {
        "kind": "e",
        "labelKey": "arg.partid"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.partid",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "screenshot"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%part.pa.fueltransfer` — Part: Fuel Transfer

Default generic form:

```text
%part.pa.fueltransfer(0,0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Part.FuelTransfer"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Part ID",
      "definition": {
        "kind": "e",
        "labelKey": "arg.partid"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.partid",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "screenshot"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%sound.freq` — Note Frequency

Default generic form:

```text
%sound.freq("",0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Sound.Frequency"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Note",
      "definition": {
        "kind": "t",
        "labelKey": "arg.note"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Octave",
      "definition": {
        "kind": "n",
        "labelKey": "arg.octave"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.note",
        "defaultShape": "text",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.octave",
        "defaultShape": "number",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%sound.beep` — Play Beep

Default generic form:

```text
%sound.beep(0,0,0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Sound.Beep"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Frequency",
      "definition": {
        "kind": "e",
        "labelKey": "arg.frequency"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Duration (s)",
      "definition": {
        "kind": "e",
        "labelKey": "arg.duration"
      }
    },
    {
      "slotIndex": 2,
      "argumentIndex": 2,
      "label": "Volume",
      "definition": {
        "kind": "e",
        "labelKey": "arg.volume"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.frequency",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.duration",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 2,
        "labelKey": "arg.volume",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.alt` — Altitude AGL (above ground)

Default generic form:

```text
%cp.alt()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Altitude.AGL"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.asl` — Altitude ASL (above sea)

Default generic form:

```text
%cp.asl()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Altitude.ASL"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.asf` — Altitude ASF (above surface feature)

Default generic form:

```text
%cp.asf()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Altitude.ASF"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.vel` — Surface velocity

Default generic form:

```text
%cp.vel()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Vel.SurfaceVelocity"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.vorb` — Orbit velocity

Default generic form:

```text
%cp.vorb()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Vel.OrbitVelocity"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.vvert` — Vertical surface velocity

Default generic form:

```text
%cp.vvert()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Vel.VerticalSurfaceVelocity"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.vlat` — Lateral surface velocity

Default generic form:

```text
%cp.vlat()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Vel.LateralSurfaceVelocity"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.acc` — Acceleration

Default generic form:

```text
%cp.acc()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Vel.Acceleration"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.angvel` — Angular velocity

Default generic form:

```text
%cp.angvel()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Vel.AngularVelocity"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.drag` — Drag

Default generic form:

```text
%cp.drag()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Vel.Drag"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.grav` — Gravity vector

Default generic form:

```text
%cp.grav()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Vel.Gravity"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.mach` — Mach number

Default generic form:

```text
%cp.mach()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Vel.MachNumber"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.twr` — Thrust-to-weight ratio

Default generic form:

```text
%cp.twr()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Performance.TWR"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.mass` — Mass

Default generic form:

```text
%cp.mass()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Performance.Mass"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.dmass` — Dry mass

Default generic form:

```text
%cp.dmass()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Performance.DryMass"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.fmass` — Fuel mass

Default generic form:

```text
%cp.fmass()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Performance.FuelMass"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.thrust` — Current engine thrust

Default generic form:

```text
%cp.thrust()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Performance.CurrentEngineThrust"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.maxthrust` — Max active engine thrust

Default generic form:

```text
%cp.maxthrust()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Performance.MaxActiveEngineThrust"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.isp` — Current Isp

Default generic form:

```text
%cp.isp()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Performance.CurrentIsp"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.dv` — Stage delta-V

Default generic form:

```text
%cp.dv()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Performance.StageDeltaV"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.burnt` — Burn time

Default generic form:

```text
%cp.burnt()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Performance.BurnTime"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.hdg` — Craft heading

Default generic form:

```text
%cp.hdg()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Nav.CraftHeading"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": "DEG",
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.pitch` — Pitch angle

Default generic form:

```text
%cp.pitch()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Nav.Pitch"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": "DEG",
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.aoa` — Angle of attack

Default generic form:

```text
%cp.aoa()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Nav.AngleOfAttack"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": "DEG",
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.slp` — Side slip angle

Default generic form:

```text
%cp.slp()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Nav.SideSlip"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": "DEG",
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.apos` — Autopilot pitch

Default generic form:

```text
%cp.apos()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Nav.AutopilotPitch"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": "DEG",
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.ahdg` — Autopilot heading

Default generic form:

```text
%cp.ahdg()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Nav.AutopilotHeading"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": "DEG",
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.pos` — Position (PCI)

Default generic form:

```text
%cp.pos()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Nav.Position"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.dir` — Craft direction vector

Default generic form:

```text
%cp.dir()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Nav.CraftDirection"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.right` — Craft right vector

Default generic form:

```text
%cp.right()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Nav.CraftRight"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.up` — Craft up vector

Default generic form:

```text
%cp.up()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Nav.CraftUp"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.north` — North vector

Default generic form:

```text
%cp.north()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Nav.North"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.east` — East vector

Default generic form:

```text
%cp.east()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Nav.East"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.bank` — Bank Angle

Default generic form:

```text
%cp.bank()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Nav.BankAngle"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": "DEG",
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.tpos` — Target position

Default generic form:

```text
%cp.tpos()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Target.Position"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.tvel` — Target velocity

Default generic form:

```text
%cp.tvel()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Target.Velocity"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.tname` — Target name

Default generic form:

```text
%cp.tname()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Target.Name"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.tplnt` — Target planet

Default generic form:

```text
%cp.tplnt()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Target.Planet"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.fuel` — Fuel in stage

Default generic form:

```text
%cp.fuel()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Fuel.FuelInStage"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.bat` — Battery charge

Default generic form:

```text
%cp.bat()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Fuel.Battery"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.mono` — Monopropellant

Default generic form:

```text
%cp.mono()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Fuel.Mono"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.fall` — Fuel in all stages

Default generic form:

```text
%cp.fall()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Fuel.AllStages"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.atmd` — Air density

Default generic form:

```text
%cp.atmd()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Atmosphere.AirDensity"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.atmp` — Air pressure

Default generic form:

```text
%cp.atmp()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Atmosphere.AirPressure"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.snd` — Speed of sound

Default generic form:

```text
%cp.snd()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Atmosphere.SpeedOfSound"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.temp` — Temperature

Default generic form:

```text
%cp.temp()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Atmosphere.Temperature"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.aelem` — Elements

Default generic form:

```text
%cp.aelem()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Atmosphere.Elements"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "list",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.acom` — Composition

Default generic form:

```text
%cp.acom()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Atmosphere.Composition"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "list",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.incl` — Orbit inclination

Default generic form:

```text
%cp.incl()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Orbit.Inclination"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": "RAD",
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.ecc` — Orbit eccentricity

Default generic form:

```text
%cp.ecc()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Orbit.Eccentricity"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.oapo` — Apoapsis

Default generic form:

```text
%cp.oapo()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Orbit.Apoapsis"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.operi` — Periapsis

Default generic form:

```text
%cp.operi()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Orbit.Periapsis"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.otta` — Time To Apoapsis

Default generic form:

```text
%cp.otta()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Orbit.TimeToApoapsis"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.ottp` — Time To Periapsis

Default generic form:

```text
%cp.ottp()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Orbit.TimeToPeriapsis"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.operiod` — Period

Default generic form:

```text
%cp.operiod()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Orbit.Period"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.fdt` — Frame delta time

Default generic form:

```text
%cp.fdt()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Time.FrameDeltaTime"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.rt` — Real time

Default generic form:

```text
%cp.rt()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Time.RealTime"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.tsl` — Time since launch

Default generic form:

```text
%cp.tsl()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Time.TimeSinceLaunch"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.tt` — Total time

Default generic form:

```text
%cp.tt()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Time.TotalTime"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.warp` — Time warp factor

Default generic form:

```text
%cp.warp()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Time.WarpAmount"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.stage` — Current stage

Default generic form:

```text
%cp.stage()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Misc.Stage"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.nstg` — Number of stages

Default generic form:

```text
%cp.nstg()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Misc.NumStages"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.grnd` — Is grounded

Default generic form:

```text
%cp.grnd()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Misc.Grounded"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "bool",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.solar` — Solar radiation

Default generic form:

```text
%cp.solar()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Misc.SolarRadiation"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.ppit` — Autopilot PID pitch

Default generic form:

```text
%cp.ppit()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Misc.PidPitch"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": 3,
      "unit": null,
      "usage": "pid",
      "basis": "user-confirmed"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.prol` — Autopilot PID roll

Default generic form:

```text
%cp.prol()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Misc.PidRoll"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": 3,
      "unit": null,
      "usage": "pid",
      "basis": "user-confirmed"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.cpos` — Camera position

Default generic form:

```text
%cp.cpos()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Misc.CameraPosition"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.cpnt` — Camera pointing

Default generic form:

```text
%cp.cpnt()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Misc.CameraPointing"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.cup` — Camera up vector

Default generic form:

```text
%cp.cup()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Misc.CameraUp"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.cname` — Craft name

Default generic form:

```text
%cp.cname()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Name.Craft"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.pname` — Orbited planet name

Default generic form:

```text
%cp.pname()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Orbit.Planet"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.in.thr` — Throttle input

Default generic form:

```text
%cp.in.thr()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Input.Throttle"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.in.pit` — Pitch input

Default generic form:

```text
%cp.in.pit()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Input.Pitch"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.in.rol` — Roll input

Default generic form:

```text
%cp.in.rol()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Input.Roll"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.in.yaw` — Yaw input

Default generic form:

```text
%cp.in.yaw()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Input.Yaw"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.in.brk` — Brake input

Default generic form:

```text
%cp.in.brk()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Input.Brake"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.in.s1` — Slider 1 input

Default generic form:

```text
%cp.in.s1()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Input.Slider1"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.in.s2` — Slider 2 input

Default generic form:

```text
%cp.in.s2()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Input.Slider2"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.in.s3` — Slider 3 input

Default generic form:

```text
%cp.in.s3()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Input.Slider3"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.in.s4` — Slider 4 input

Default generic form:

```text
%cp.in.s4()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Input.Slider4"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.in.tx` — Translate forward input

Default generic form:

```text
%cp.in.tx()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Input.TranslateForward"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.in.ty` — Translate right input

Default generic form:

```text
%cp.in.ty()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Input.TranslateRight"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.in.tz` — Translate up input

Default generic form:

```text
%cp.in.tz()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Input.TranslateUp"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.in.tm` — Translation mode

Default generic form:

```text
%cp.in.tm()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Input.TranslationMode"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.alt` — Craft: altitude

Default generic form:

```text
%cp.craft.alt(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.Altitude"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.apo` — Craft: apoapsis

Default generic form:

```text
%cp.craft.apo(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.Apoapsis"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.apot` — Craft: time to apoapsis

Default generic form:

```text
%cp.craft.apot(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.ApoapsisTime"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.ecc` — Craft: eccentricity

Default generic form:

```text
%cp.craft.ecc(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.Eccentricity"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.inc` — Craft: inclination

Default generic form:

```text
%cp.craft.inc(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.Inclination"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": "RAD",
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.mass` — Craft: mass

Default generic form:

```text
%cp.craft.mass(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.Mass"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.peri` — Craft: periapsis

Default generic form:

```text
%cp.craft.peri(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.Periapsis"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.perit` — Craft: time to periapsis

Default generic form:

```text
%cp.craft.perit(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.PeriapsisTime"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.period` — Craft: orbital period

Default generic form:

```text
%cp.craft.period(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.Period"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.sma` — Craft: semi-major axis

Default generic form:

```text
%cp.craft.sma(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.SemiMajorAxis"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.smm` — Craft: semi-minor axis

Default generic form:

```text
%cp.craft.smm(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.SemiMinorAxis"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.ta` — Craft: true anomaly

Default generic form:

```text
%cp.craft.ta(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.TrueAnomaly"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": "RAD",
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.ma` — Craft: mean anomaly

Default generic form:

```text
%cp.craft.ma(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.MeanAnomaly"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": "RAD",
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.mm` — Craft: mean motion

Default generic form:

```text
%cp.craft.mm(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.MeanMotion"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.ra` — Craft: right ascension

Default generic form:

```text
%cp.craft.ra(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.RightAscension"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": "RAD",
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.pa` — Craft: argument of periapsis

Default generic form:

```text
%cp.craft.pa(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.PeriapsisArgument"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": "RAD",
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.vel` — Craft: velocity

Default generic form:

```text
%cp.craft.vel(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.Velocity"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.pos` — Craft: position

Default generic form:

```text
%cp.craft.pos(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.Position"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.planet` — Craft: planet

Default generic form:

```text
%cp.craft.planet(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.Planet"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.gnd` — Craft: is grounded

Default generic form:

```text
%cp.craft.gnd(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.Grounded"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "bool",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.dest` — Craft: is destroyed

Default generic form:

```text
%cp.craft.dest(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.Destroyed"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "bool",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.ispl` — Craft: is player controlled

Default generic form:

```text
%cp.craft.ispl(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.IsPlayer"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "bool",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.pcnt` — Craft: part count

Default generic form:

```text
%cp.craft.pcnt(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.PartCount"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.bmax` — Craft: bounds max

Default generic form:

```text
%cp.craft.bmax(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.BoundMax"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.bmin` — Craft: bounds min

Default generic form:

```text
%cp.craft.bmin(Craft.n2id "x")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.BoundMin"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "craftid",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "dynamic",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.id2n` — Craft ID to name

Default generic form:

```text
%cp.craft.id2n(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.IDToName"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft ID",
      "definition": {
        "kind": "e",
        "labelKey": "arg.craftid"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftid",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.craft.n2id` — Craft name to ID

Default generic form:

```text
%cp.craft.n2id("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Craft.NameToID"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Craft Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.craftname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.craftname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.part.act` — Part: is activated

Default generic form:

```text
%cp.part.act(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Part.Activated"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Part ID",
      "definition": {
        "kind": "e",
        "labelKey": "arg.partid"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "bool",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.partid",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.part.drag` — Part: drag

Default generic form:

```text
%cp.part.drag(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Part.Drag"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Part ID",
      "definition": {
        "kind": "e",
        "labelKey": "arg.partid"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.partid",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.part.dmass` — Part: dry mass

Default generic form:

```text
%cp.part.dmass(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Part.DryMass"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Part ID",
      "definition": {
        "kind": "e",
        "labelKey": "arg.partid"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.partid",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.part.mass` — Part: mass

Default generic form:

```text
%cp.part.mass(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Part.Mass"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Part ID",
      "definition": {
        "kind": "e",
        "labelKey": "arg.partid"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.partid",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.part.wmass` — Part: wet mass

Default generic form:

```text
%cp.part.wmass(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Part.WetMass"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Part ID",
      "definition": {
        "kind": "e",
        "labelKey": "arg.partid"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.partid",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.part.temp` — Part: temperature

Default generic form:

```text
%cp.part.temp(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Part.Temperature"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Part ID",
      "definition": {
        "kind": "e",
        "labelKey": "arg.partid"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.partid",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.part.under` — Part: Under Water

Default generic form:

```text
%cp.part.under(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Part.UnderWater"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Part ID",
      "definition": {
        "kind": "e",
        "labelKey": "arg.partid"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.partid",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.part.type` — Part: type

Default generic form:

```text
%cp.part.type(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Part.PartType"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Part ID",
      "definition": {
        "kind": "e",
        "labelKey": "arg.partid"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.partid",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.part.pos` — Part: position

Default generic form:

```text
%cp.part.pos(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Part.Position"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Part ID",
      "definition": {
        "kind": "e",
        "labelKey": "arg.partid"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.partid",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.part.this` — This part ID

Default generic form:

```text
%cp.part.this(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Part.ThisID"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Part ID",
      "definition": {
        "kind": "e",
        "labelKey": "arg.partid"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.partid",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.part.maxid` — Max part ID

Default generic form:

```text
%cp.part.maxid(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Part.MaxID"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Part ID",
      "definition": {
        "kind": "e",
        "labelKey": "arg.partid"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.partid",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.part.minid` — Min part ID

Default generic form:

```text
%cp.part.minid(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Part.MinID"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Part ID",
      "definition": {
        "kind": "e",
        "labelKey": "arg.partid"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.partid",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.part.id2n` — Part ID to name

Default generic form:

```text
%cp.part.id2n(0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Part.IDToName"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Part ID",
      "definition": {
        "kind": "e",
        "labelKey": "arg.partid"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.partid",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.part.n2id` — Part name to ID

Default generic form:

```text
%cp.part.n2id("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Part.NameToID"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Part Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.partname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.partname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.part.l2p` — Part local to PCI vector

Default generic form:

```text
%cp.part.l2p(0,%const.vector{vector:"(0, 0, 0)"}())
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Part.LocalToPci"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Part ID",
      "definition": {
        "kind": "e",
        "labelKey": "arg.partid"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Point",
      "definition": {
        "kind": "v",
        "labelKey": "arg.point"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.partid",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.point",
        "defaultShape": "vector",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%cp.part.p2l` — Part PCI to local vector

Default generic form:

```text
%cp.part.p2l(0,%const.vector{vector:"(0, 0, 0)"}())
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Part.PciToLocal"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Part ID",
      "definition": {
        "kind": "e",
        "labelKey": "arg.partid"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Point",
      "definition": {
        "kind": "v",
        "labelKey": "arg.point"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.partid",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.point",
        "defaultShape": "vector",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.apoapsis` — Planet Apoapsis

Default generic form:

```text
%planet.apoapsis("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.apoapsistime` — Planet Apoapsis Time

Default generic form:

```text
%planet.apoapsistime("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.periapsis` — Planet Periapsis

Default generic form:

```text
%planet.periapsis("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.periapsistime` — Planet Periapsis Time

Default generic form:

```text
%planet.periapsistime("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.semimajoraxis` — Planet Semi-Major Axis

Default generic form:

```text
%planet.semimajoraxis("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.semiminoraxis` — Planet Semi-Minor Axis

Default generic form:

```text
%planet.semiminoraxis("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.eccentricity` — Planet Eccentricity

Default generic form:

```text
%planet.eccentricity("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.inclination` — Planet Inclination

Default generic form:

```text
%planet.inclination("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": "RAD",
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.meananomaly` — Planet Mean Anomaly

Default generic form:

```text
%planet.meananomaly("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": "RAD",
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.meanmotion` — Planet Mean Motion

Default generic form:

```text
%planet.meanmotion("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.trueanomaly` — Planet True Anomaly

Default generic form:

```text
%planet.trueanomaly("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": "RAD",
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.rightascension` — Planet Right Ascension

Default generic form:

```text
%planet.rightascension("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": "RAD",
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.periapsisargument` — Planet Argument of Periapsis

Default generic form:

```text
%planet.periapsisargument("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": "RAD",
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.period` — Planet Period

Default generic form:

```text
%planet.period("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.mass` — Planet Mass

Default generic form:

```text
%planet.mass("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.day` — Planet Day Length

Default generic form:

```text
%planet.day("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.year` — Planet Year Length

Default generic form:

```text
%planet.year("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.radius` — Planet: radius

Default generic form:

```text
%planet.radius("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.atmosphereElements` — Planet: atmosphere elements

Default generic form:

```text
%planet.atmosphereElements("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "list",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.atmosphereComposition` — Planet: atmosphere composition

Default generic form:

```text
%planet.atmosphereComposition("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "list",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.hydrosphereElement` — Planet: hydrosphere element

Default generic form:

```text
%planet.hydrosphereElement("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.hydrosphereDensity` — Planet: hydrosphere density

Default generic form:

```text
%planet.hydrosphereDensity("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.atmosphereDensity` — Planet Atmosphere Density

Default generic form:

```text
%planet.atmosphereDensity("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.atmosphereHeight` — Planet Atmosphere Height

Default generic form:

```text
%planet.atmosphereHeight("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.atmosphereScale` — Planet Atmosphere Scale

Default generic form:

```text
%planet.atmosphereScale("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.soiradius` — Planet SOI Radius

Default generic form:

```text
%planet.soiradius("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.hasTerrain` — Planet Has Terrain

Default generic form:

```text
%planet.hasTerrain("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "bool",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.parent` — Planet Parent

Default generic form:

```text
%planet.parent("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.childPlanets` — Planet Children

Default generic form:

```text
%planet.childPlanets("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "list",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.crafts` — Planet Crafts

Default generic form:

```text
%planet.crafts("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "list",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.craftids` — Planet Craft IDs

Default generic form:

```text
%planet.craftids("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "list",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.structures` — Planet Structures

Default generic form:

```text
%planet.structures("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "list",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.solarPosition` — Planet Solar Position

Default generic form:

```text
%planet.solarPosition("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.velocity` — Planet Velocity

Default generic form:

```text
%planet.velocity("")
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Planet",
      "definition": {
        "kind": "t",
        "labelKey": "arg.planetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.planetname",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.pos` — Planet Position (World)

Default generic form:

```text
%planet.pos(%const.vector{vector:"(0, 0, 0)"}())
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Vector",
      "definition": {
        "kind": "v",
        "labelKey": "arg.vector"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "unknown",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "unverified"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.vector",
        "defaultShape": "vector",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.posasl` — Planet Position (Over Sea)

Default generic form:

```text
%planet.posasl(%const.vector{vector:"(0, 0, 0)"}())
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Vector",
      "definition": {
        "kind": "v",
        "labelKey": "arg.vector"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "unknown",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "unverified"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.vector",
        "defaultShape": "vector",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.llagl` — Planet Lat/Long (AGL)

Default generic form:

```text
%planet.llagl(%const.vector{vector:"(0, 0, 0)"}())
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Vector",
      "definition": {
        "kind": "v",
        "labelKey": "arg.vector"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "unknown",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "unverified"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.vector",
        "defaultShape": "vector",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%planet.llasl` — Planet Lat/Long (ASL)

Default generic form:

```text
%planet.llasl(%const.vector{vector:"(0, 0, 0)"}())
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Vector",
      "definition": {
        "kind": "v",
        "labelKey": "arg.vector"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "unknown",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "unverified"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.vector",
        "defaultShape": "vector",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%terrain.color` — Terrain color at position

Default generic form:

```text
%terrain.color(%const.vector{vector:"(0, 0, 0)"}())
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Terrain.Color"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Point",
      "definition": {
        "kind": "v",
        "labelKey": "arg.point"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": "color",
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.point",
        "defaultShape": "vector",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%terrain.height` — Terrain height at position

Default generic form:

```text
%terrain.height(%const.vector{vector:"(0, 0, 0)"}())
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Terrain.Height"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Point",
      "definition": {
        "kind": "v",
        "labelKey": "arg.point"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "screenshot"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.point",
        "defaultShape": "vector",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%terrain.raycast` — Raycast hit info

Default generic form:

```text
%terrain.raycast(%const.vector{vector:"(0, 0, 0)"}(),%const.vector{vector:"(0, 0, 0)"}())
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Raycast"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "From",
      "definition": {
        "kind": "v",
        "labelKey": "arg.from"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "To",
      "definition": {
        "kind": "v",
        "labelKey": "arg.to"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "unknown",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "unverified"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.from",
        "defaultShape": "vector",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.to",
        "defaultShape": "vector",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%op.random` — Random (op.random)

Default generic form:

```text
%op.random(0,0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Min",
      "definition": {
        "kind": "e",
        "labelKey": "arg.min"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Max",
      "definition": {
        "kind": "e",
        "labelKey": "arg.max"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.min",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.max",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.create.Ellipse` — Create ellipse widget

Default generic form:

```text
%mfd.create.Ellipse("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Create.Ellipse"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.create.Label` — Create label widget

Default generic form:

```text
%mfd.create.Label("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Create.Label"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.create.Line` — Create line widget

Default generic form:

```text
%mfd.create.Line("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Create.Line"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.create.RadialGauge` — Create radial gauge widget

Default generic form:

```text
%mfd.create.RadialGauge("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Create.RadialGauge"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.create.Rectangle` — Create rectangle widget

Default generic form:

```text
%mfd.create.Rectangle("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Create.Rectangle"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.create.Texture` — Create texture widget

Default generic form:

```text
%mfd.create.Texture("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Create.Texture"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.create.Navball` — Create navball widget

Default generic form:

```text
%mfd.create.Navball("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Create.Navball"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.create.Map` — Create map widget

Default generic form:

```text
%mfd.create.Map("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Create.Map"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.set.pos` — Set widget position

Default generic form:

```text
%mfd.set.pos("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.SetPosition"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.set.ap` — Set anchored position

Default generic form:

```text
%mfd.set.ap("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.SetAnchoredPosition"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.set.amn` — Set anchor min

Default generic form:

```text
%mfd.set.amn("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.SetAnchorMin"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.set.amx` — Set anchor max

Default generic form:

```text
%mfd.set.amx("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.SetAnchorMax"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.set.color` — Set widget color

Default generic form:

```text
%mfd.set.color("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.SetColor"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": 3,
          "unit": null,
          "usage": "color",
          "basis": "user-confirmed",
          "channels": "RGB"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.set.opacity` — Set widget opacity

Default generic form:

```text
%mfd.set.opacity("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.SetOpacity"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.set.parent` — Set widget parent

Default generic form:

```text
%mfd.set.parent("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.SetParent"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.set.pivot` — Set widget pivot

Default generic form:

```text
%mfd.set.pivot("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.SetPivot"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.set.rotation` — Set widget rotation

Default generic form:

```text
%mfd.set.rotation("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.SetRotation"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.set.scale` — Set widget scale

Default generic form:

```text
%mfd.set.scale("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.SetScale"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.set.size` — Set widget size

Default generic form:

```text
%mfd.set.size("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.SetSize"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.set.visible` — Set widget visible

Default generic form:

```text
%mfd.set.visible("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.SetVisible"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "bool",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.anchor.left` — Set anchor: Left

Default generic form:

```text
%mfd.anchor.left("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Widget.SetAnchor.Left"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.anchor.center` — Set anchor: Center

Default generic form:

```text
%mfd.anchor.center("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Widget.SetAnchor.Center"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.anchor.right` — Set anchor: Right

Default generic form:

```text
%mfd.anchor.right("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Widget.SetAnchor.Right"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.anchor.topleft` — Set anchor: Top Left

Default generic form:

```text
%mfd.anchor.topleft("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Widget.SetAnchor.TopLeft"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.anchor.topcenter` — Set anchor: Top Center

Default generic form:

```text
%mfd.anchor.topcenter("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Widget.SetAnchor.TopCenter"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.anchor.topright` — Set anchor: Top Right

Default generic form:

```text
%mfd.anchor.topright("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Widget.SetAnchor.TopRight"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.anchor.bottomleft` — Set anchor: Bottom Left

Default generic form:

```text
%mfd.anchor.bottomleft("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Widget.SetAnchor.BottomLeft"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.anchor.bottomcenter` — Set anchor: Bottom Center

Default generic form:

```text
%mfd.anchor.bottomcenter("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Widget.SetAnchor.BottomCenter"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.anchor.bottomright` — Set anchor: Bottom Right

Default generic form:

```text
%mfd.anchor.bottomright("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Widget.SetAnchor.BottomRight"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.label.fontsize` — Set label font size

Default generic form:

```text
%mfd.label.fontsize("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Label.SetFontSize"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.label.autosize` — Set label auto-size

Default generic form:

```text
%mfd.label.autosize("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Label.SetAutoSize"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "bool",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.label.text` — Set label text

Default generic form:

```text
%mfd.label.text("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Label.SetText"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.align.left` — Align label: Left

Default generic form:

```text
%mfd.align.left("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Label.SetAlignment.Left"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.align.center` — Align label: Center

Default generic form:

```text
%mfd.align.center("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Label.SetAlignment.Center"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.align.right` — Align label: Right

Default generic form:

```text
%mfd.align.right("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Label.SetAlignment.Right"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.align.topleft` — Align label: Top Left

Default generic form:

```text
%mfd.align.topleft("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Label.SetAlignment.TopLeft"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.align.topcenter` — Align label: Top Center

Default generic form:

```text
%mfd.align.topcenter("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Label.SetAlignment.TopCenter"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.align.topright` — Align label: Top Right

Default generic form:

```text
%mfd.align.topright("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Label.SetAlignment.TopRight"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.align.bottomleft` — Align label: Bottom Left

Default generic form:

```text
%mfd.align.bottomleft("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Label.SetAlignment.BottomLeft"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.align.bottomcenter` — Align label: Bottom Center

Default generic form:

```text
%mfd.align.bottomcenter("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Label.SetAlignment.BottomCenter"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.align.bottomright` — Align label: Bottom Right

Default generic form:

```text
%mfd.align.bottomright("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Label.SetAlignment.BottomRight"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.gauge.bg` — Set gauge background color

Default generic form:

```text
%mfd.gauge.bg("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Gauge.SetBackgroundColor"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": 3,
          "unit": null,
          "usage": "color",
          "basis": "user-confirmed",
          "channels": "RGB"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.gauge.fill` — Set gauge fill color

Default generic form:

```text
%mfd.gauge.fill("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Gauge.SetFillColor"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": 3,
          "unit": null,
          "usage": "color",
          "basis": "user-confirmed",
          "channels": "RGB"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.gauge.text` — Set gauge text

Default generic form:

```text
%mfd.gauge.text("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Gauge.SetText"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.gauge.textcolor` — Set gauge text color

Default generic form:

```text
%mfd.gauge.textcolor("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Gauge.SetTextColor"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": 3,
          "unit": null,
          "usage": "color",
          "basis": "user-confirmed",
          "channels": "RGB"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.gauge.value` — Set gauge value

Default generic form:

```text
%mfd.gauge.value("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Gauge.SetValue"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.sprite.fillamount` — Set sprite fill amount

Default generic form:

```text
%mfd.sprite.fillamount("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Sprite.SetFillAmount"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.sprite.fillmethod` — Set sprite fill method

Default generic form:

```text
%mfd.sprite.fillmethod("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Sprite.SetFillMethod"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.sprite.icon` — Set sprite icon

Default generic form:

```text
%mfd.sprite.icon("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Sprite.SetIcon"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.line.length` — Set line length

Default generic form:

```text
%mfd.line.length("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Line.SetLength"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.line.thickness` — Set line thickness

Default generic form:

```text
%mfd.line.thickness("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Line.SetThickness"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.line.points` — Set line points list

Default generic form:

```text
%mfd.line.points("","","")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Line.SetLinePoints"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Point 1",
      "definition": {
        "kind": "t",
        "labelKey": "arg.point1"
      }
    },
    {
      "slotIndex": 2,
      "argumentIndex": 2,
      "label": "Point 2",
      "definition": {
        "kind": "t",
        "labelKey": "arg.point2"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.point1",
        "defaultShape": "text",
        "expected": null
      },
      {
        "slot": 2,
        "labelKey": "arg.point2",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.navball.top` — Set navball top color

Default generic form:

```text
%mfd.navball.top("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Navball.TopColor"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": 3,
          "unit": null,
          "usage": "color",
          "basis": "user-confirmed",
          "channels": "RGB"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.navball.bottom` — Set navball bottom color

Default generic form:

```text
%mfd.navball.bottom("",0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Navball.BottomColor"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Value",
      "definition": {
        "kind": "e",
        "labelKey": "arg.value"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.value",
        "defaultShape": "any",
        "expected": {
          "type": "vector",
          "dimensions": 3,
          "unit": null,
          "usage": "color",
          "basis": "user-confirmed",
          "channels": "RGB"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.tex.init` — Initialize texture

Default generic form:

```text
%mfd.tex.init("",0,0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Texture.Initialize"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Width",
      "definition": {
        "kind": "e",
        "labelKey": "arg.width"
      }
    },
    {
      "slotIndex": 2,
      "argumentIndex": 2,
      "label": "Height",
      "definition": {
        "kind": "e",
        "labelKey": "arg.height"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.width",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 2,
        "labelKey": "arg.height",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.tex.setpixel` — Set texture pixel

Default generic form:

```text
%mfd.tex.setpixel("",0,0,%const.vector{vector:"(0, 0, 0)"}())
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Texture.SetPixel"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "X",
      "definition": {
        "kind": "e",
        "labelKey": "arg.x"
      }
    },
    {
      "slotIndex": 2,
      "argumentIndex": 2,
      "label": "Y",
      "definition": {
        "kind": "e",
        "labelKey": "arg.y"
      }
    },
    {
      "slotIndex": 3,
      "argumentIndex": 3,
      "label": "Color",
      "definition": {
        "kind": "v",
        "labelKey": "arg.color"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.x",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 2,
        "labelKey": "arg.y",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 3,
        "labelKey": "arg.color",
        "defaultShape": "vector",
        "expected": {
          "type": "vector",
          "dimensions": 3,
          "unit": null,
          "usage": "color",
          "basis": "user-confirmed",
          "channels": "RGB"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.tex.drawline` — Texture: draw line

Default generic form:

```text
%mfd.tex.drawline("",0,0,0,0,%const.vector{vector:"(0, 0, 0)"}())
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Texture.DrawLine"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "X1",
      "definition": {
        "kind": "e",
        "labelKey": "arg.x1"
      }
    },
    {
      "slotIndex": 2,
      "argumentIndex": 2,
      "label": "Y1",
      "definition": {
        "kind": "e",
        "labelKey": "arg.y1"
      }
    },
    {
      "slotIndex": 3,
      "argumentIndex": 3,
      "label": "X2",
      "definition": {
        "kind": "e",
        "labelKey": "arg.x2"
      }
    },
    {
      "slotIndex": 4,
      "argumentIndex": 4,
      "label": "Y2",
      "definition": {
        "kind": "e",
        "labelKey": "arg.y2"
      }
    },
    {
      "slotIndex": 5,
      "argumentIndex": 5,
      "label": "Color",
      "definition": {
        "kind": "v",
        "labelKey": "arg.color"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.x1",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 2,
        "labelKey": "arg.y1",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 3,
        "labelKey": "arg.x2",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 4,
        "labelKey": "arg.y2",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 5,
        "labelKey": "arg.color",
        "defaultShape": "vector",
        "expected": {
          "type": "vector",
          "dimensions": 3,
          "unit": null,
          "usage": "color",
          "basis": "user-confirmed",
          "channels": "RGB"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.tex.drawbox` — Texture: draw box

Default generic form:

```text
%mfd.tex.drawbox("",0,0,0,0,%const.vector{vector:"(0, 0, 0)"}())
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Texture.DrawBox"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "X1",
      "definition": {
        "kind": "e",
        "labelKey": "arg.x1"
      }
    },
    {
      "slotIndex": 2,
      "argumentIndex": 2,
      "label": "Y1",
      "definition": {
        "kind": "e",
        "labelKey": "arg.y1"
      }
    },
    {
      "slotIndex": 3,
      "argumentIndex": 3,
      "label": "X2",
      "definition": {
        "kind": "e",
        "labelKey": "arg.x2"
      }
    },
    {
      "slotIndex": 4,
      "argumentIndex": 4,
      "label": "Y2",
      "definition": {
        "kind": "e",
        "labelKey": "arg.y2"
      }
    },
    {
      "slotIndex": 5,
      "argumentIndex": 5,
      "label": "Color",
      "definition": {
        "kind": "v",
        "labelKey": "arg.color"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.x1",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 2,
        "labelKey": "arg.y1",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 3,
        "labelKey": "arg.x2",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 4,
        "labelKey": "arg.y2",
        "defaultShape": "any",
        "expected": {
          "type": "number",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 5,
        "labelKey": "arg.color",
        "defaultShape": "vector",
        "expected": {
          "type": "vector",
          "dimensions": 3,
          "unit": null,
          "usage": "color",
          "basis": "user-confirmed",
          "channels": "RGB"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.tex.drawtri` — Texture: draw triangle

Default generic form:

```text
%mfd.tex.drawtri("",%const.vector{vector:"(0, 0, 0)"}(),%const.vector{vector:"(0, 0, 0)"}(),%const.vector{vector:"(0, 0, 0)"}())
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Texture.DrawTri"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "V1",
      "definition": {
        "kind": "v",
        "labelKey": "arg.v1"
      }
    },
    {
      "slotIndex": 2,
      "argumentIndex": 2,
      "label": "V2",
      "definition": {
        "kind": "v",
        "labelKey": "arg.v2"
      }
    },
    {
      "slotIndex": 3,
      "argumentIndex": 3,
      "label": "Color",
      "definition": {
        "kind": "v",
        "labelKey": "arg.color"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.v1",
        "defaultShape": "vector",
        "expected": null
      },
      {
        "slot": 2,
        "labelKey": "arg.v2",
        "defaultShape": "vector",
        "expected": null
      },
      {
        "slot": 3,
        "labelKey": "arg.color",
        "defaultShape": "vector",
        "expected": {
          "type": "vector",
          "dimensions": 3,
          "unit": null,
          "usage": "color",
          "basis": "user-confirmed",
          "channels": "RGB"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.order.front` — Bring widget to front

Default generic form:

```text
%mfd.order.front("","")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Order.SendToFront"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Target",
      "definition": {
        "kind": "t",
        "labelKey": "arg.target"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.target",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.order.back` — Send widget to back

Default generic form:

```text
%mfd.order.back("","")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Order.SendToBack"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Target",
      "definition": {
        "kind": "t",
        "labelKey": "arg.target"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.target",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.event.drag` — On widget drag - send message

Default generic form:

```text
%mfd.event.drag("","","")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Event.SetDrag"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Message",
      "definition": {
        "kind": "t",
        "labelKey": "arg.message"
      }
    },
    {
      "slotIndex": 2,
      "argumentIndex": 2,
      "label": "Data",
      "definition": {
        "kind": "t",
        "labelKey": "arg.data"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.message",
        "defaultShape": "text",
        "expected": null
      },
      {
        "slot": 2,
        "labelKey": "arg.data",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.event.down` — On pointer down - send message

Default generic form:

```text
%mfd.event.down("","","")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Event.SetPointerDown"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Message",
      "definition": {
        "kind": "t",
        "labelKey": "arg.message"
      }
    },
    {
      "slotIndex": 2,
      "argumentIndex": 2,
      "label": "Data",
      "definition": {
        "kind": "t",
        "labelKey": "arg.data"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.message",
        "defaultShape": "text",
        "expected": null
      },
      {
        "slot": 2,
        "labelKey": "arg.data",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.event.up` — On pointer up - send message

Default generic form:

```text
%mfd.event.up("","","")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Event.SetPointerUp"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Message",
      "definition": {
        "kind": "t",
        "labelKey": "arg.message"
      }
    },
    {
      "slotIndex": 2,
      "argumentIndex": 2,
      "label": "Data",
      "definition": {
        "kind": "t",
        "labelKey": "arg.data"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.message",
        "defaultShape": "text",
        "expected": null
      },
      {
        "slot": 2,
        "labelKey": "arg.data",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.event.click` — On pointer click - send message

Default generic form:

```text
%mfd.event.click("","","")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Event.SetPointerClick"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Message",
      "definition": {
        "kind": "t",
        "labelKey": "arg.message"
      }
    },
    {
      "slotIndex": 2,
      "argumentIndex": 2,
      "label": "Data",
      "definition": {
        "kind": "t",
        "labelKey": "arg.data"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.message",
        "defaultShape": "text",
        "expected": null
      },
      {
        "slot": 2,
        "labelKey": "arg.data",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.destroy` — Destroy widget

Default generic form:

```text
%mfd.destroy("")
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Destroy"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.widget.exists` — Widget exists?

Default generic form:

```text
%mfdq.widget.exists("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Exists"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "bool",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.widget.pos` — Widget position

Default generic form:

```text
%mfdq.widget.pos("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Position"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.widget.ap` — Widget anchored position

Default generic form:

```text
%mfdq.widget.ap("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.AnchoredPosition"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.widget.amn` — Widget anchor min

Default generic form:

```text
%mfdq.widget.amn("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.AnchorMin"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.widget.amx` — Widget anchor max

Default generic form:

```text
%mfdq.widget.amx("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.AnchorMax"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.widget.pivot` — Widget pivot

Default generic form:

```text
%mfdq.widget.pivot("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Pivot"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.widget.parent` — Widget parent

Default generic form:

```text
%mfdq.widget.parent("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Parent"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.widget.rotation` — Widget rotation

Default generic form:

```text
%mfdq.widget.rotation("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Rotation"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.widget.scale` — Widget scale

Default generic form:

```text
%mfdq.widget.scale("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Scale"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.widget.size` — Widget size

Default generic form:

```text
%mfdq.widget.size("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Size"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.widget.visible` — Widget is visible?

Default generic form:

```text
%mfdq.widget.visible("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Visible"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "bool",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.widget.color` — Widget color

Default generic form:

```text
%mfdq.widget.color("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Color"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": 3,
      "unit": null,
      "usage": "color",
      "basis": "user-confirmed",
      "channels": "RGB"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.label.text` — Label text

Default generic form:

```text
%mfdq.label.text("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Label.Text"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.label.fontsize` — Label font size

Default generic form:

```text
%mfdq.label.fontsize("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Label.FontSize"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.label.autosize` — Label auto-size

Default generic form:

```text
%mfdq.label.autosize("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Label.AutoSize"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "bool",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.label.align` — Label alignment

Default generic form:

```text
%mfdq.label.align("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Label.Alignment"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "unknown",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "unverified"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.sprite.fillamount` — Sprite fill amount

Default generic form:

```text
%mfdq.sprite.fillamount("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Sprite.FillAmount"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.sprite.fillmethod` — Sprite fill method

Default generic form:

```text
%mfdq.sprite.fillmethod("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Sprite.FillMethod"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "unknown",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "unverified"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.sprite.icon` — Sprite icon

Default generic form:

```text
%mfdq.sprite.icon("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Sprite.Icon"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "unknown",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "unverified"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.gauge.bg` — Gauge background color

Default generic form:

```text
%mfdq.gauge.bg("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Gauge.BackgroundColor"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": 3,
      "unit": null,
      "usage": "color",
      "basis": "user-confirmed",
      "channels": "RGB"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.gauge.fill` — Gauge fill color

Default generic form:

```text
%mfdq.gauge.fill("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Gauge.FillColor"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": 3,
      "unit": null,
      "usage": "color",
      "basis": "user-confirmed",
      "channels": "RGB"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.gauge.text` — Gauge text

Default generic form:

```text
%mfdq.gauge.text("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Gauge.Text"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.gauge.textcolor` — Gauge text color

Default generic form:

```text
%mfdq.gauge.textcolor("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Gauge.TextColor"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": 3,
      "unit": null,
      "usage": "color",
      "basis": "user-confirmed",
      "channels": "RGB"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.gauge.value` — Gauge value

Default generic form:

```text
%mfdq.gauge.value("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Gauge.Value"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "number",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.tex.getpixel` — Get texture pixel color

Default generic form:

```text
%mfdq.tex.getpixel("",0,0)
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Texture.GetPixel"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "X",
      "definition": {
        "kind": "e",
        "labelKey": "arg.x"
      }
    },
    {
      "slotIndex": 2,
      "argumentIndex": 2,
      "label": "Y",
      "definition": {
        "kind": "e",
        "labelKey": "arg.y"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": 3,
      "unit": null,
      "usage": "color",
      "basis": "user-confirmed",
      "channels": "RGB"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.x",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 2,
        "labelKey": "arg.y",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.pos.d2l` — Display to local position

Default generic form:

```text
%mfdq.pos.d2l("","")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.DisplayToLocal"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "X,Y",
      "definition": {
        "kind": "t",
        "labelKey": "arg.xy"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.xy",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.pos.l2d` — Local to display position

Default generic form:

```text
%mfdq.pos.l2d("","")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.LocaltoDisplay"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "X,Y",
      "definition": {
        "kind": "t",
        "labelKey": "arg.xy"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      },
      {
        "slot": 1,
        "labelKey": "arg.xy",
        "defaultShape": "text",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.event.drag` — Event message: widget drag

Default generic form:

```text
%mfdq.event.drag("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Event.Drag"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.event.down` — Event message: pointer down

Default generic form:

```text
%mfdq.event.down("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Event.PointerDown"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.event.up` — Event message: pointer up

Default generic form:

```text
%mfdq.event.up("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Event.PointerUp"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfdq.event.click` — Event message: pointer click

Default generic form:

```text
%mfdq.event.click("")
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.Event.PointerClick"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Widget Name",
      "definition": {
        "kind": "t",
        "labelKey": "arg.widgetname"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "text",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.widgetname",
        "defaultShape": "text",
        "expected": {
          "type": "text",
          "dimensions": null,
          "unit": null,
          "usage": null,
          "basis": "semantic-inference"
        }
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%mfd.screensize` — MFD Screen Size

Default generic form:

```text
%mfd.screensize()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "property",
        "type": "fixed",
        "value": "Mfd.ScreenSize"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%const.vector` — Vector Constant

Default generic form:

```text
%const.vector{vector:"(0, 0, 0)"}()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "vector",
        "type": "text",
        "default": "(0, 0, 0)"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%ag.query` — Activation Group State

Default generic form:

```text
%ag.query(0)
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Group #",
      "definition": {
        "kind": "e",
        "labelKey": "arg.agnumber"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "bool",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.agnumber",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%msg.log` — Log Message

Default generic form:

```text
%msg.log(0)
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Message",
      "definition": {
        "kind": "e",
        "labelKey": "arg.message"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.message",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%target.set` — Set Target

Default generic form:

```text
%target.set(0)
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Target",
      "definition": {
        "kind": "e",
        "labelKey": "arg.target"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.target",
        "defaultShape": "any",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%msg.speak` — Speak

Default generic form:

```text
%msg.speak("",0,0)
```

```json
{
  "kind": "instr",
  "attributes": [],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Text",
      "definition": {
        "kind": "t",
        "labelKey": "arg.text"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Pitch",
      "definition": {
        "kind": "n",
        "labelKey": "arg.pitch"
      }
    },
    {
      "slotIndex": 2,
      "argumentIndex": 2,
      "label": "Rate",
      "definition": {
        "kind": "n",
        "labelKey": "arg.rate"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.text",
        "defaultShape": "text",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.pitch",
        "defaultShape": "number",
        "expected": null
      },
      {
        "slot": 2,
        "labelKey": "arg.rate",
        "defaultShape": "number",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%input.locknavvec` — Lock Nav Sphere (Vector)

Default generic form:

```text
%input.locknavvec(%const.vector{vector:"(0, 0, 0)"}())
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "indicatorType",
        "type": "fixed",
        "value": "Vector"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Vector",
      "definition": {
        "kind": "v",
        "labelKey": "arg.vector"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.vector",
        "defaultShape": "vector",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%sound.playbeep` — Play Beep (Waveform)

Default generic form:

```text
%sound.playbeep{waveform:"Sine"}(0,0,0)
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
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
      },
      "optionLabels": [
        {
          "value": "Sine",
          "label": "Sine"
        },
        {
          "value": "Square",
          "label": "Square"
        },
        {
          "value": "Saw",
          "label": "Saw"
        },
        {
          "value": "Triangle",
          "label": "Triangle"
        },
        {
          "value": "Noise",
          "label": "Noise"
        }
      ]
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Frequency",
      "definition": {
        "kind": "n",
        "labelKey": "arg.frequency"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "Volume",
      "definition": {
        "kind": "n",
        "labelKey": "arg.volume"
      }
    },
    {
      "slotIndex": 2,
      "argumentIndex": 2,
      "label": "Duration (s)",
      "definition": {
        "kind": "n",
        "labelKey": "arg.duration"
      }
    }
  ],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.frequency",
        "defaultShape": "number",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.volume",
        "defaultShape": "number",
        "expected": null
      },
      {
        "slot": 2,
        "labelKey": "arg.duration",
        "defaultShape": "number",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%custom.instr` — Custom Instruction (Definition)

Default generic form:

```text
%custom.instr{callFormat:"",format:"",name:""}()
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "callFormat",
        "type": "text",
        "default": ""
      }
    },
    {
      "definition": {
        "name": "format",
        "type": "text",
        "default": ""
      }
    },
    {
      "definition": {
        "name": "name",
        "type": "text",
        "default": ""
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%custom.expr` — Custom Expression (Definition)

Default generic form:

```text
%custom.expr{callFormat:"",format:"",name:""}()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "callFormat",
        "type": "text",
        "default": ""
      }
    },
    {
      "definition": {
        "name": "format",
        "type": "text",
        "default": ""
      }
    },
    {
      "definition": {
        "name": "name",
        "type": "text",
        "default": ""
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "variadicSlot": {
    "kind": "e",
    "labelKey": "arg.value",
    "min": 0
  },
  "typeHints": {
    "result": {
      "type": "dynamic",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%call.instr` — Call Custom Instruction

Default generic form:

```text
%call.instr{call:""}()
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "call",
        "type": "text",
        "default": ""
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "variadicSlot": {
    "kind": "e",
    "labelKey": "arg.value",
    "min": 0
  },
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### `%call.expr` — Call Custom Expression

Default generic form:

```text
%call.expr{call:""}()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "call",
        "type": "text",
        "default": ""
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "variadicSlot": {
    "kind": "e",
    "labelKey": "arg.value",
    "min": 0
  },
  "typeHints": {
    "result": {
      "type": "dynamic",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

## 15. Retro-specific definition contracts

The two exports have the same 401 stable IDs and shorthand maps, but their order is not identical. Comparing by ID rather than by array position finds exactly six differing raw definitions: `ctl.for`, `var.ref`, `var.ref.local`, `var.ref.list`, `var.ref.list.local`, `mfd.screensize`. The following Retro contracts/templates override the Block IDE entries above. A difference may concern defaults, fixed versus editable attributes, labels, or XML representation; do not flatten it away. XML.md contains both exact raw versions of each differing record.

### Retro `%ctl.for` — For Loop

Default generic form:

```text
%ctl.for(0,0,0) {
}
```

```json
{
  "kind": "instr",
  "attributes": [
    {
      "definition": {
        "name": "var",
        "type": "fixed",
        "value": "i"
      }
    }
  ],
  "arguments": [
    {
      "slotIndex": 0,
      "argumentIndex": 0,
      "label": "Start",
      "definition": {
        "kind": "e",
        "labelKey": "arg.start"
      }
    },
    {
      "slotIndex": 1,
      "argumentIndex": 1,
      "label": "End",
      "definition": {
        "kind": "e",
        "labelKey": "arg.end"
      }
    },
    {
      "slotIndex": 2,
      "argumentIndex": 2,
      "label": "Step",
      "definition": {
        "kind": "e",
        "labelKey": "arg.step"
      }
    }
  ],
  "bodies": [
    {
      "slotIndex": 3,
      "bodyIndex": 0,
      "label": "Loop Body",
      "definition": {
        "kind": "body",
        "labelKey": "arg.loop"
      }
    }
  ],
  "typeHints": {
    "result": {
      "type": "none",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "structure"
    },
    "inputs": [
      {
        "slot": 0,
        "labelKey": "arg.start",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 1,
        "labelKey": "arg.end",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 2,
        "labelKey": "arg.step",
        "defaultShape": "any",
        "expected": null
      },
      {
        "slot": 3,
        "labelKey": "arg.loop",
        "defaultShape": "body",
        "expected": null
      }
    ],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### Retro `%var.ref` — Variable Reference

Default generic form:

```text
%var.ref{local:"false",variableName:"x"}()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "list",
        "type": "fixed",
        "value": "false"
      }
    },
    {
      "definition": {
        "name": "local",
        "type": "text",
        "default": "false"
      }
    },
    {
      "definition": {
        "name": "variableName",
        "type": "text",
        "default": "x"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "dynamic",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### Retro `%var.ref.local` — Local Variable Reference

Default generic form:

```text
%var.ref.local{variableName:"x"}()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "list",
        "type": "fixed",
        "value": "false"
      }
    },
    {
      "definition": {
        "name": "local",
        "type": "fixed",
        "value": "true"
      }
    },
    {
      "definition": {
        "name": "variableName",
        "type": "text",
        "default": "x"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "dynamic",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### Retro `%var.ref.list` — List Reference

Default generic form:

```text
%var.ref.list{local:"false",variableName:"x"}()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "list",
        "type": "fixed",
        "value": "true"
      }
    },
    {
      "definition": {
        "name": "local",
        "type": "text",
        "default": "false"
      }
    },
    {
      "definition": {
        "name": "variableName",
        "type": "text",
        "default": "x"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "list",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### Retro `%var.ref.list.local` — Local List Reference

Default generic form:

```text
%var.ref.list.local{variableName:"x"}()
```

```json
{
  "kind": "expr",
  "attributes": [
    {
      "definition": {
        "name": "list",
        "type": "fixed",
        "value": "true"
      }
    },
    {
      "definition": {
        "name": "local",
        "type": "fixed",
        "value": "true"
      }
    },
    {
      "definition": {
        "name": "variableName",
        "type": "text",
        "default": "x"
      }
    }
  ],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "list",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "definition"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

### Retro `%mfd.screensize` — MFD Screen Size

Default generic form:

```text
%mfd.screensize()
```

```json
{
  "kind": "expr",
  "attributes": [],
  "arguments": [],
  "bodies": [],
  "typeHints": {
    "result": {
      "type": "vector",
      "dimensions": null,
      "unit": null,
      "usage": null,
      "basis": "semantic-inference"
    },
    "inputs": [],
    "variants": null,
    "advisoryOnly": true
  }
}
```

## 16. Extraction provenance and limits

Extracted from the actual V7.6 per-flavor reference data and checked against both running IDEs. Core sources are each flavor's `01-engine.js` through `11-app_dsl_parse.js`; effective IDE admission rules are also in `23-ide-v3-adapters.js` (Block) or `14-ide-v3-adapters.js` (Retro), with final export checks in the corresponding `ui-v7-script.js`. Advisory types and reference exports come from `types-v73.js` and `reference-v73.js` modules retained by V7.6. Historical filenames do not imply a new DSL grammar version.

This document intentionally excludes UI operation instructions, local-storage configuration, AI API configuration, and translated non-English labels. The V7.6 DSL output policy is documented in Section 6.1; no game-runtime validation rules are invented.
