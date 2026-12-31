# DocumentDB Compatibility Test Coverage Guidelines

**Purpose**: Define compatibility test coverage requirements for DocumentDB features to ensure complete validation.

**Target Spec Version**: MongoDB 8.2.4 (see `.github/workflows/pr-tests.yml` for the authoritative image version)

**xfail Policy**: `engine_xfail("mongodb")` is for confirmed MongoDB bugs where MongoDB itself returns incorrect results. DocumentDB failures are **not** handled here — they are tracked in the DocumentDB main repo.

**Usage**: Use this document as a checklist when adding tests for a feature. Walk through each numbered section and confirm coverage exists or is not applicable.

---

## High-Level Guidelines

### Compatibility Tests, Not Functional Tests

These are **compatibility tests based on feature specs**. We validate that DocumentDB produces the same output as the spec defines for each feature's own behavior. We do **not** comprehensively test shared/implied behavior that belongs to other features.

**What to test**: Behavior specific to the feature under test.  
**What NOT to test**: Shared infrastructure behavior that is already covered by the feature that owns it.

**Example**: When testing `$divide`:
- ✅ Test that `$divide` returns correct results for numeric type combinations (this is `$divide`'s own spec)
- ✅ Test that `$divide` rejects invalid types with correct error codes (this is `$divide`'s own spec)
- ❌ Do NOT exhaustively test field path resolution like `"$a.b.c"` on deeply nested arrays (this belongs to the expression engine tests under `expressions/`)
- ✅ DO add one smoke test that `$divide` accepts a field path input (confirms wiring, not field path semantics)

The distinction: thorough coverage of shared mechanics lives in the feature that owns them. Per-feature tests only confirm the wiring works (one test per expression type, not exhaustive permutations).

### Adding Tests Requires Multiple Paths

Adding tests for a single feature often requires modifications across multiple directories:

1. **Feature's dedicated path** — Core behavior, argument validation, type coverage  
   Example: `tests/core/operator/expressions/arithmetic/divide/`

2. **Parent folder** — Interaction tests with sibling features (only add if their interactions have special specs)  
   Example: `tests/core/operator/expressions/test_expressions_combination_date_construct_operators.py` (e.g., `$dateToString` wrapping `$dateFromString` round-trip verifies millisecond preservation; `$toDate` vs `$convert` equivalence for string/long/ObjectId inputs)

3. **Upper-level container feature** — Wiring tests in pipeline stages that consume the feature  
   Example: `tests/core/operator/aggregation/stages/project/test_operators_in_project.py` (one test confirming `$divide` works in `$project`)

4. **Cross-cutting feature paths** — Tests combining with orthogonal features  
   Example: `tests/cross_cutting/collation/test_collation_find.py` (e.g., adding a new string comparison operator requires a test that it respects collation strength levels for case/accent insensitivity)

**Concrete example** — adding `$strcasecmp`:
| Path | What goes there |
|------|----------------|
| `expressions/string/strcasecmp/test_strcasecmp.py` | Core: string comparisons, argument count validation (0, 1, 3+ args error), null/missing per position, all BSON types per position |
| `expressions/string/strcasecmp/test_strcasecmp_unicode.py` | Unicode: multi-byte chars, accented characters, locale-sensitive ordering |
| `expressions/string/` (parent) | Interaction: `$strcasecmp` with `$concat` output, `$toLower`/`$toUpper` — verify comparison after case transformation |
| `stages/project/test_operators_in_project.py` | Wiring: one test of `$strcasecmp` in `$project` |
| `stages/group/test_operators_in_group.py` | Wiring: one test of `$strcasecmp` in `$group` |
| `stages/match/test_operators_in_match_expr.py` | Wiring: one test of `$strcasecmp` in `$match` + `$expr` |
| `cross_cutting/collation/test_collation_aggregate.py` | Cross-cutting: `$strcasecmp` ignores collation (it always uses simple binary comparison) — verify it does NOT change behavior when collation is set |

---

## Global Rules

- **No error precedence tests** — Don't test which error fires first when multiple params are invalid. Each error should be tested individually.
- **One layer deep only** — Test the feature itself and one layer of composition.
  - `$project` with expressions: one test per operator, no edge cases of the operator.
  - `$lookup` sub-pipeline: verify stages are accepted/rejected, don't test the stage's full behavior inside the sub-pipeline.
- **No engine-specific implementation details** — Don't test internal storage details (wiredTiger, engine-specific fields, etc.). These belong in engine-specific test suites, not compatibility tests.
- **Tests belong in the feature's folder** — `$abs` type validation goes in `expressions/arithmetic/abs/`, not in `stages/project/`. Testing `$abs` inside `$project` is a `$project` context test (one simple case), not an `$abs` test.
- **No deprecated / removed features** — Do not write tests for the following deprecated or removed MongoDB features:
  - **`mapReduce` command** — removed in MongoDB 8.0.
  - **`reIndex` command** — removed in MongoDB 6.0.
  - **JavaScript `function` in queries** — server-side JavaScript execution is deprecated.
  - **`$accumulator` operator** — custom JavaScript accumulator; depends on deprecated server-side JS.
  - **`$where` operator** — server-side JavaScript query operator; deprecated.
  - **`currentOp` command** — administrative/diagnostic command; not in scope for compatibility tests.
  - **`filemd5` command** — GridFS internal command; deprecated in MongoDB 6.0.
  - **`collStats` command** — deprecated in MongoDB 6.2 in favor of the `$collStats` aggregation stage.

---

## Core Testing Principles

### 1. Data Type Coverage
**Rule**: Every command/operator input must be tested with ALL DocumentDB data types. Use constants and datasets from `framework/test_constants.py` for consistent test values.

**Standard Data Types** (non-deprecated BSON types):
- **Numeric**: double, int, long, decimal128 → `NUMERIC`, `NUMERIC_INT32`, `NUMERIC_INT64`, `NUMERIC_DOUBLE`, `NUMERIC_DECIMAL128`
- **String**: string
- **Boolean**: bool
- **Date**: date
- **Null**: null
- **Object**: object
- **Array**: array
- **Binary data**: binData
- **ObjectId**: objectId
- **Regular Expression**: regex
- **JavaScript**: javascript
- **Timestamp**: timestamp
- **MinKey**: minKey
- **MaxKey**: maxKey

**Type Test Matrix**:
- Valid types (should succeed)
- Invalid types (should fail with appropriate error code)
- Type conversion behavior
- Type precedence in operations
- Values echoed in a response (for example `upserted._id` of `update`) keep the BSON type of the value sent, at the top level and nested in a document or array; a second command that echoes the same value (`lastErrorObject.upserted` of `findAndModify`) needs a case for each sub-case, not for every type

---

### 2. Arithmetic Operator Coverage
**Rule**: Arithmetic operators must test all numeric type combinations and edge cases.

**Multi-Input Operators** (e.g., $add, $subtract, $multiply, $divide, $mod):

**Numeric Type Combinations**:
```
double + double → double
double + int → double
double + long → double
double + decimal128 → decimal128
int + int → int
int + long → long
int + decimal128 → decimal128
long + long → long
long + decimal128 → decimal128
decimal128 + decimal128 → decimal128
```

**Single-Input Operators** (e.g., $ln, $log10, $exp, $abs, $ceil, $floor, $sqrt, $trunc):

**Input → Output Type Conversion**:
```
double → double
int → double (for operators that produce non-integer results like $ln, $exp, $sqrt)
int → int (for operators that preserve integers like $abs, $ceil, $floor, $trunc)
long → double (for operators that produce non-integer results)
long → long (for operators that preserve integers)
decimal128 → decimal128
```
Note: Check each operator's specific return type rules. The general pattern is: decimal128 input always returns decimal128; other numeric types return double unless the operator preserves integer types.

Note: Distinguish between fractional doubles (2.5) and whole-number doubles (3.0). Some operators coerce whole-number doubles to int, producing different behavior than fractional doubles.

**Edge Cases for Arithmetic**:
- **NaN handling**: operation with NaN → NaN
- **Infinity handling**: 
  - number + Infinity → Infinity
  - Infinity + Infinity → Infinity
  - Infinity + (-Infinity) → NaN
  - -Infinity + (-Infinity) → -Infinity
- **Overflow**: `INT32_MAX` + 1 → long, `INT64_MAX` + 1 → double
- **Underflow**: `INT32_MIN` - 1 → long, `INT64_MIN` - 1 → double
- **Sign handling**: positive, negative, zero
- **Negative zero**: `DOUBLE_NEGATIVE_ZERO` → verify behavior (some operators normalize to `0.0`, others preserve `-0.0`); `DECIMAL128_NEGATIVE_ZERO` → verify; `NumberDecimal("-0E+N")` and `NumberDecimal("-0E-N")` → verify exponent preservation
- **Special values**: MinKey, MaxKey combinations
- **Two's complement asymmetry (single-input operators)**: `INT32_MIN` has no positive int counterpart → must promote to long; `INT64_MIN` has no positive long counterpart → verify overflow/error behavior
- **Double precision boundaries**: `DOUBLE_NEAR_MAX`, `DOUBLE_MIN_SUBNORMAL`, `DOUBLE_MIN_NEGATIVE_SUBNORMAL`, `DOUBLE_NEAR_MIN`, `DOUBLE_NEGATIVE_ZERO` → use `NUMERIC_DOUBLE` from `test_constants.py`
- **Infinity in each position and type pairing**: an operator that takes two numbers is tested with infinity as each operand and with each type pairing (double with Decimal128 included), because each pairing can take its own path
- **Sign quadrants for overflow**: an operator whose overflow check depends on operand signs is tested with both operands negative, only the left negative and only the right negative, and with each operand value the operation treats specially (for multiplication, `-1` and `0`)
- **Operand order**: a commutative operator with a type-pair dispatch is tested with each type pair in both orders (for example number and Date)

---

### 3. Expression Type Coverage
**Rule**: Expression types and field paths must be tested at two levels: thorough expression engine tests (under `expressions/`) that cover shared behavior like field path resolution and nesting, and per-operator smoke tests (under each operator's folder) that confirm each operator accepts each expression type.

**Expression Types**:
- **Literal**: `1`, `"hello"`, `true`
- **Field**: `"$x"`, `"$a.b"`
- **System Variables**: `$$ROOT`, `$$CURRENT`, `$$REMOVE`
- **Expression operator**: `{$abs: -1}`, `{$add: [1, 2]}`
- **Array expression**: `["$x", "$y"]`, `[{$abs: -1}]`
- **Object expression**: `{a: "$x"}`, `{a: {$abs: -1}}`

#### Expression Engine Tests (under `expressions/`)
Tests the expression parser/evaluator mechanics (field path resolution, nesting, system variables). These are shared behavior across all operators — run once with a representative operator.

Example path: `documentdb_tests/compatibility/tests/core/operator/expressions/test_field_paths.py`

**Embedding/Nesting (thorough)**:
- Expression in object: `{a: {$abs: -1}}`
- Expression in array: `[{$abs: -1}]`
- Nested expressions: `{$add: [{$abs: "$x"}, {$abs: "$y"}]}`
- Deep nesting: `{$add: [1, {$abs: {$ceil: {$sqrt: "$x"}}}]}`
- Complex: `{a: [{$add: [1, {$abs: "$x"}]}, {b: {$ceil: "$y"}}]}`

**Field Path Resolution (thorough)**:
- Simple: `"$a"` on `{a: 1}`
- Nested object: `"$a.b"` on `{a: {b: 1}}`
- Composite array: `"$a.b"` on `{a: [{b: 1}, {b: 2}]}`
- Array index: `"$a.0.b"` on `{a: [{b: 1}, {b: 2}]}`
- Nested arrays: `"$a.b"` on `{a: [[{b: 1}], [{b: 2}]]}`
- Deep nested: `"$a.b.c.d"` on `{a: {b: [{c: [{d: 1}]}]}}`
- Non-existent: `"$missing"` → null
- Non-existent nested: `"$x.y.0"` on `{}`
- Array index path in expression context: `"$a.0.b"` — valid in filter query, verify behavior in aggregation expressions

**System Variables (thorough)**:
- `$$ROOT` in various nesting contexts
- `$$CURRENT` equivalence to field paths
- `$$REMOVE` in conditional branches
- `$let` with complex variable definitions

#### Per-Operator Tests (under each operator's folder)
Each operator must test these because behavior differs per operator and per input.

Example path: `documentdb_tests/compatibility/tests/core/operator/expressions/arithmetic/divide/test_divide.py`

**Per-operator expression type tests (one test per type)**: Each operator must verify it handles each expression type correctly, as behavior may differ per operator:
- With array expression input: `{$add: [["$x", "$y"]]}` — array containing field references
- With object expression input: `{$add: {a: "$x"}}` — object with field reference values
- With composite array input: doc `{a: [{b: 1}, {b: 2}]}`, expression `{$add: "$a.b"}` — field path resolving to array from array-of-objects

**`$missing` field behavior**: operators handling differ. Must test per operator and per input position

**Array index paths in expression context**: `"$a.0.b"` — verify whether the operator supports this for `{"a": {"0": {"b": 1}}}` or `{"a": [{"b": 1}, {"b": 2}]}`

**System variables**: only test if the official documentation says the operator supports them

---

### 4. Argument Handling
**Rule 1**: Test various argument counts and formats.

**Argument Count Variations**:
- **No arguments**: `{$add: []}`
- **Single argument**: `{$add: [1]}` and `{$add: 1}`
- **Two arguments**: `{$add: [1, 2]}`
- **Multiple arguments**: `{$add: [1, 2, 3, 4]}`

**Rule 2**: Each input position must be tested independently against all applicable rules. Different input positions may accept different types.

**Per-Input-Position Coverage**:
- **Data types**: test every valid and invalid data type per position
- **Expression types**: literal, field, expression operator, array expression, object expression per position
- **All other applicable rules** from this document (edge cases, special values, etc.)

**Examples**:
- `$add`: 2 kinds of input — 1st accepts date or numeric; 2nd and beyond accept numeric only.
- `$sum`: 1 kind of input — all inputs are numeric, test rules once on any single input position (no need to repeat for each position).
- `$subtract`: 2 inputs, each must be tested with every data type, expression type, and applicable rules independently.
- `$cond`: 3 inputs (condition, then, else) — each has different valid types and semantics.

**Rule 3**: Test correlations between inputs that interact. Only test meaningful combinations where both inputs are valid types but their interaction produces different behavior.

**Correlation Testing**:
- Identify which inputs interact (affect each other's behavior or output)
- Test valid cross-input combinations that produce different behavior
- Skip combinations where one input doesn't affect the other's semantics
- Skip (invalid, invalid) pairs — different engines may parse inputs in different order, returning different error codes for the same (invalid, invalid) combination. Per-input tests already verify each invalid type is rejected.

**Examples**:
- `$add`: 1st is date → test 2nd with all numeric types (int/long/double/decimal128). No need to test 2nd with invalid types again (already covered by per-input testing).
- `$unwind`: `path` and `includeArrayIndex` can conflict (same path) → test permutations. `preserveNullAndEmptyArrays` has no significant interaction with the other two → no correlation tests needed.

**Rule 4**: An input that must be an integer must be tested with every numeric type that can carry an integral value, and with values that cannot be represented as an integer.

**Integral Input Cases**:
- **Integral non-int types**: a whole-number double (`2.0`), a long (`Int64(2)`) and an integral Decimal128 (`Decimal128("2")`), which are accepted
- **Fractional values**: a fractional double (`2.5`) and a fractional Decimal128 (`Decimal128("2.5")`), which are rejected
- **Beyond the 64-bit integer range**: doubles at `2^63` and beyond either end of the range (for example `9.3e18`, `-9.3e18`), Decimal128 values beyond it (for example `Decimal128("1E30")`), and ±Infinity

**Examples**: `$dateFromParts` `day`, `hour`, `minute`, `second`, `millisecond`; `n` of `$firstN`.

**Rule 5**: An input with a documented range must be tested at and just past each bound.

**Range Cases**:
- **Each bound exactly** (accepted) and **one past each bound** (rejected)
- **Out of range as each numeric type**: int, long, double and Decimal128, because each type can take a different conversion path before the range check
- **Ranges that cross 32-bit limits**: for an int32 limit, a long just above `INT32_MAX` and a double above it

**Examples**: `$dateFromParts` `month`/`day`/`hour`/`minute` in [-32768, 32767] and `isoWeekYear` in [1, 9999]; `$filter` `limit` within int32.

**Rule 6**: An input that is a count (`n`, `limit`, a size) must be tested with the values a count can't take and with counts larger than the input. Rule 6 adds to Rule 4 for a count that must be an integer; cases both rules name are tested once.

**Count Cases**:
- non-numeric (string, bool), null, zero, negative zero, negative, fractional, NaN, ±Infinity, Decimal128 NaN
- an integral Decimal128 and a long
- a count larger than the input, which returns the whole input

**Examples**: `n` of `$firstN`, `$lastN`, `$maxN`, `$minN`.

**Rule 7**: An argument that is a byte offset into a string must be tested with an offset at the start of, inside, and after a multi-byte UTF-8 character, for each offset argument.

**Examples**: start and end of `$indexOfBytes`.

**Rule 8**: An operator that takes a specification object must be tested with each way the specification can be malformed, one case per way.

**Specification Cases**:
- **Not an object**: a scalar, a string and an array in place of the object
- **Unknown field**: one extra field next to the valid fields
- **Each required field missing**, one case per field

**Examples**: `$zip`; `$sortArray`.

**Rule 9**: A string argument that the operator parses as a name must be tested with an embedded NUL (`\x00`) character, and the case must be rejected. This applies only to arguments parsed as names, not to every operator that accepts a field path.

**Examples**: the `as` of `$map` and `$filter`; the `field` of `$setField` and `$unsetField`; a `$$` variable reference inside `$let`.

**Rule 10**: An argument that names other stored objects of the same kind, which the command links to the named object, must be tested with each link the server refuses, one case per link.

**Link Cases**:
- **Missing object**: a name that no stored object has
- **The object itself**: the command's own object in the list
- **A cycle**: a link to an object that already reaches the command's object, directly and through one more object

**Example**: the `roles` of `grantRolesToRole`.

---

### 5. Date Arithmetic Coverage
**Rule**: Date operations must test numeric additions and special cases.

**Date Test Cases**:
- **Date + numeric types**: ISODate + int/long/double/decimal128
- **Rounding behavior**: Date + fractional values: `0.1`, `0.49`, `0.5`, `0.51`, `0.6`, `1.5`, `-0.5`, `-0.51`
- **Invalid combinations**:
  - Date + Date (should fail)
  - Date + Infinity (should fail)
  - Date + NaN (should fail)
  - Date + non-numeric types (should fail)
- **Overflow**: Date + LONG_MAX (should fail)
- **Result before the epoch**: a result before 1970 is valid; test it, including the last millisecond before the epoch (-1 ms)
- **Timezone awareness**: Use `CodecOptions(tz_aware=True, tzinfo=timezone.utc)` to verify timezone-aware datetime decoding, e.g. `datetime(2024, 1, 1, tzinfo=timezone.utc)`

---

### 6. Error Code Validation
**Rule**: Invalid operations must return correct error codes. Only assert on error codes, not error messages — messages are not part of the spec and may change between versions.

**Error Test Pattern**:
```
For each invalid_type in [string, object, array, ...]:
    Test operation with invalid_type fails with error code X
```

**Data-dependent errors**: when an error depends on a document's values rather than on the command's shape, it is raised when processing reaches that document, not at parse time. For such an error, also test:
- A `$limit` that ends the output before the failing document is reached: no error, and the result is the documents before it.
- The documents delivered before the error: read the cursor with `cursor.batchSize` 1 and 101, then `getMore` with the same batch size until the end or the error, and check both the delivered documents and the error code. A batch that reaches the failing document fails as a whole.

---

### 7. Decimal128 Precision Coverage
**Rule**: Decimal128 operations must test precision boundaries. Use `NUMERIC_DECIMAL128` and individual constants from `test_constants.py` (e.g., `DECIMAL128_MAX`, `DECIMAL128_MIN`, `DECIMAL128_SMALL_EXPONENT`).

**Decimal128 Test Cases**:
- **Precision boundaries**: `DECIMAL128_MAX`, `DECIMAL128_MIN`, `DECIMAL128_SMALL_EXPONENT`, `DECIMAL128_LARGE_EXPONENT`, `DECIMAL128_ZERO`, `DECIMAL128_NEGATIVE_ZERO`
- **High precision**: Results with >35 digits
- **Exponent boundaries**: Maximum and minimum exponents
- **Rounding behavior**: Precision loss scenarios
- **Special values**: Decimal128 Infinity, NaN

---

### 8. Null Field Handling
**Rule**: Test null propagation and missing field behavior.

**Null Patterns**:
- **Null propagation**: operation(value, null) → null
- **Null + Null**: null

---

### 9. Numeric Equivalence in Grouping/Comparison
**Rule**: Test that numerically equivalent values across types are treated as identical for grouping, matching, and deduplication.

**Equivalence Groups**:
- `NumberInt(1)`, `NumberLong(1)`, `1.0`, `NumberDecimal("1")` → same group
- `NumberInt(0)`, `NumberLong(0)`, `0.0`, `NumberDecimal("0")` → same group
- `false` vs `0`, `true` vs `1` → **NOT** equivalent (BSON type distinction)

**Applies to**: `$group`, `$match`, `$lookup`, `$addToSet`, `$setUnion`, `$setIntersection`, indexes, `$eq`/`$ne` comparisons, `distinct`

---

### 10. BSON Type Distinction
**Rule**: Test that values of different BSON types are treated as distinct even when they appear equivalent in some languages.

**Key Distinctions**:
- `false` vs `NumberInt(0)` → distinct
- `true` vs `NumberInt(1)` → distinct
- `null` vs `$missing` → check per-operator (some treat as same, some don't)
- `""` (empty string) vs `null` → distinct

**Applies to**: any context involving comparison, grouping, deduplication, or matching

---

### 11. Expression Operator in Pipeline Contexts
**Rule**: Each expression operator must have one test case in each pipeline context. When generating tests for an operator (e.g., `$add`), create one test case per context in the corresponding stage/feature folder.

**Does NOT apply to**: query operators (i.e., operators under `operators/query/`). These are tested via `find()` and command filter parameters, not via aggregation pipeline stages.

**Pipeline Contexts** (one test case per operator per context):
- In `core/operator/aggregation/stages/project`: `{$project: {result: {$op: "$field"}}}`
- In `core/operator/aggregation/stages/match` with `$expr`: `{$match: {$expr: {$gt: [{$op: "$field"}, value]}}}`
- In `core/operator/aggregation/stages/group` expression: `{$group: {_id: null, result: {$max: {$op: "$field"}}}}` and `{$group: {_id: {$max: {$op: "$field"}}}}`
- Don't need to add for every operator in find filter $expr: (should have same behavior with aggregation with $expr)
- Don't need to add for every operator in `find()` computed projection: (should have same behavior with aggregation)
- Don't need to add for every operator in `core/operator/aggregation/stages/set`: (alias for `$addFields`, separate code path)
- Don't need to add for every operator in `$lookup` and `$facet` pipeline: (too deep nesting)
- Don't need to add for window-only operators in `$setWindowFields`

**Example**: generating `$add` tests adds test cases in these files:
- `stages/project/test_operators_in_project.py`
- `stages/match/test_operators_in_match_expr.py`
- `stages/group/test_operators_in_group.py`

**Applies to**: all expression operators (`$abs`, `$add`, `$ceil`, `$floor`, `$sqrt`, `$concat`, etc.)

---

### 12. Object Expression Test Coverage
**Rule**: All sizes, shapes, and types of documents must be tested in object expressions.

**Key Cases**:
- Documents of different shapes must be tested:
  - Empty documents
  - Flat documents, including all scalar types
  - Deeply nested documents ($a.b.c.d)
  - Nested arrays (`{arr: [[1,2], [3,4]]}`, `{obj: {arr: [1,2,3]}}`)
- For object manipulation:
  - Overwriting existing fields returns object with new value
  - Removing non-existent fields has no effect and returns original object
  - Original document is not updated, only the returned object
  - $set/unsetField does not traverse objects or arrays, it only works upon top level fields
    - Test this using $replaceWith
  - Field names with periods or dollar ($) signs require $replaceWith
- Inputs other than objects, nulls, or undefined values are rejected
- Verify that $mergeObjects accepts an array of any number of objects
- For $mergeObjects, verify that field conflicts prioritize the last document

**Applies to**: object expression operators (`$mergeObjects`, `$setField`, `$unsetField`, `$getField`)

---
### 13. Meta Operator Coverage
	 
	 **Rule**: `$meta` should be tested in the two modes supported by version 8.x: `textScore` and `indexKey`. These operators
	 have little effect in isolation, but return metadata of query results.
	 
	 **textScore**
	 - Returns a float score indicating how well a document matches a `$text` search.
	 - If `textScore` is used without a `$text` an error is returned.
	 - `$meta` tests do not comprehensively test `$text` queries, only that the `$meta` operator returns text scores when a `$text` query is used.
	 
	 **indexKey**
	 - If an index is used in a query `indexKey` returns the key of that index.
	 - `indexKey` should be tested with different index types while minimally testing the indexes themselves.
	   - Basic, compound key, array, sparse, text, and hashed indexes
	 - If no index is used, the field is absent.
	 
	 **argument validation**
	 - A non-string argument (for example `1`) is rejected.
	 - A string that names no metadata field is rejected.
	 
	 ---
	

### 14. Variable Operator Coverage
**Rule**: Variable operators must be tested for value passthrough fidelity, expression suppression, scoping, and argument validation.

**Behavior**:
- **BSON type passthrough**: Test all BSON types to verify no coercion or precision loss. Type distinctions must be preserved (e.g. false ≠ 0, "" ≠ null, Decimal128("-0E+3") preserves exponent).
- **Expression suppression**: `$literal` returns its argument as-is — expressions, field paths, and system variables are treated as plain values, not evaluated. `$let` evaluates `in` only within its declared variable scope.
- **Project disambiguation**: `{"$literal": 1}` sets a field to value 1, not an inclusion flag — same for 0, true, false. Objects with dollar-prefixed keys, dot-containing keys, or operator-named keys are returned unchanged.
- **Scoping** (`$let`): Variables in vars cannot reference each other. Nested `$let` can shadow outer variables without leaking. System variables (`$$ROOT`, `$$CURRENT`, `$$REMOVE`, `$$NOW`) are accessible but cannot be redefined in vars.
- **Variable naming** (`$let`): Names must start with a lowercase letter or non-ASCII character. Uppercase, digits, special characters, and system variable names are rejected as starting characters. Dots and hyphens are rejected anywhere; underscores and digits are allowed after the first character.
- **Path lookup** (`$let`): `"$$x.a.b"` traverses the variable's value. Non-existent paths omit the field. Paths on array-of-objects return an array of matched values. Null propagates; missing field paths omit the field. A path below a variable that holds a scalar, `MinKey` or `MaxKey` (for example `"$$x.a"` where x is `MinKey`), or that is bound to a missing value or `$$REMOVE`, omits the field.
- **Argument validation**: `$literal` takes exactly one argument. `$let` requires both vars (object) and in — missing either, non-object vars, or unknown fields produce distinct errors.
- **Operator interaction**: Variable operators should be tested in combination with conditional (`$cond`), iteration (`$map`, `$reduce`, `$filter`), and access control (`$redact`) operators to verify scope isolation.

**Applies to**: `$let`, `$literal`

---

### 15. Pipeline Stage Coverage
**Rule**: Each aggregation pipeline stage must be tested for its core semantics, parameter validation, document handling, and interactions with adjacent stages. Stage tests live under `tests/core/operator/stages/$stageName/`. Data type coverage (section 1), error code validation (section 6), and boundary values follow the same rules as other operators.

**Core Semantics**:
- Primary operation on basic input
- Empty input and non-existent collection both produce correct output without error
- Works as the sole pipeline stage
- Documented size thresholds: when a stage's documentation says it switches algorithm by input size or by the ratio of a parameter to the input size (for example `$sample` below 5% of a collection of more than 100 documents), test the primary operation on each side of the threshold, with a collection large enough to reach the small-ratio side; assert the documented result only (count, distinct documents, documents from the input), never plan stage names

**Parameter Validation**:
- Test every BSON type against the parameter. Numeric stages (`$limit`, `$skip`, `$sample`) accept int32, int64, whole-number double, whole-number Decimal128. Document stages (`$match`, `$project`, `$group`, `$set`) reject non-documents. String stages (`$count`, `$unwind`) reject non-strings.
- Extra keys in the stage document must error
- Validation errors fire at parse time — verify on empty and non-existent collections
- Test error precedence within a stage and cross-stage (first invalid stage by position wins)

**Document Handling**:
- Pass-through stages (`$limit`, `$skip`, `$sort`, `$match`) must preserve all BSON types unchanged, including deprecated types
- Reshaping stages (`$project`, `$set`, `$unset`, `$addFields`) must be tested with all BSON types as values
- Projection-mode inference: a projection whose only specification is an operator that does not itself include or exclude (`$slice`, `$meta`, `$elemMatch`) is tested with `_id` absent, `_id: 1` and `_id: 0`, because `_id` decides whether the rest of the document is kept
- New-document stages (`$count`, `$group`, `$bucket`, `$sortByCount`) must verify output field names and types
- `_id`-synthesizing stages (`$bucket`, `$bucketAuto`) must verify `_id` in `output`: `$bucket` rejects it; `$bucketAuto` lets an `_id` accumulator override the default `{min, max}` boundary

**Stage Interactions**:
- Multi-stage interaction tests belong in the parent `stages/` directory, not in individual stage folders. Per `FOLDER_STRUCTURE.md`, interactions between same-level features go in the parent folder (e.g., `stages/test_stages_combination_sort.py`, `stages/test_stages_position_match.py`).
- Test interactions where ordering affects results or where adjacent stages compose non-obviously (e.g., optimization coalescence, count-modifying vs non-count-modifying intervening stages, additive vs min-taking consecutive stages)
- Cover common multi-stage usage patterns for the stage under test
- When an adjacent pair is merged by the optimizer (for example `$lookup` followed by `$unwind`), test each option of the absorbed stage on the merged pair, including the unmatched case with `preserveNullAndEmptyArrays` and the array-index output for it (`null`), and an output path that collides with an existing field
- When a `$match` follows a reshaping stage, test a predicate on a field the stage writes, one on a field it does not write, both mixed under `$or`, `$nor` and `$and`, a predicate on a child path of a written field, and one on a path with a numeric component, because each part may be evaluated on a different side of the stage and the result must not change. For `$unwind`, `$lookup`, `$graphLookup` and `$unionWith`, test a predicate on a written and on an unwritten field

**Out of Scope**:
- Cross-cutting concerns (views, capped collections, timeseries) belong in their own directories
- Aggregate command options (`allowDiskUse`, etc.) belong in aggregate command tests
- Non-observable optimizer behavior belongs in `explain` tests

---

### 16. Collection Command Coverage
**Rule**: Each collection command must be tested for its core behavior, argument validation, response structure, and behavior across collection variants. Command tests live under `tests/core/collections/commands/$commandName/`. Data type coverage (section 1) and error code validation (section 6) follow the same rules as other features.

**Core Behavior**:
- Primary operation succeeds and returns expected response fields
- Behavior on non-existent collections (some commands succeed silently, others error)
- Behavior on empty collections created explicitly vs implicitly

**Argument Validation**:
- Test all BSON types against each required argument — invalid types must be rejected with correct error codes
- Test invalid values for string arguments (empty, system prefixes, illegal characters where applicable)
- Test accepted and rejected values for each command-specific option
- Unrecognized fields in the command document must be rejected

**Response Structure**:
- Verify all response fields and their types for the command's success case
- Verify response varies correctly based on collection state (e.g., index count, collection existence)

**Collection Variants**:
- The collection type is an input to the command — test each supported type with one representative case showing the command works, and verify correct errors for unsupported types
- Test command-specific behavior that varies by collection type (e.g., errors that only occur on views due to internal rewriting)
- Do not test the collection type's own semantics (pipeline composition, chaining, eviction) — those belong in the feature's dedicated directory

---

### 17. $expr Coverage in Filter/Query Contexts
**Rule**: Any command or stage that accepts a query/filter expression must include `$expr` tests.

**Applies to**: expression operators only. Query operators (under `operators/query/`) do not need `$expr` tests — they are tested directly in their query/filter form.

**Commands with a filter parameter**:
- `find`, `update`, `delete`, `findAndModify`, `count`, `distinct`

**Commands with a query parameter**:
- `listCollections`, `listDatabases`

**Stages with a match expression**:
- `$match`, `$lookup` subpipeline

**Operand order**: when a filter `$expr` compares an indexed field with a constant, test `$gt`, `$gte`, `$lt` and `$lte` with the constant (and `null`) on the left as well as on the right, because a rewrite into an index bound must flip the operator and the result must not change

---

### 18. Accumulator Coverage

  **Rule**: Each accumulator must be tested for its expression error propagation, empty-group result, order dependence, and sibling-accumulator interactions. Tests live under
  `tests/core/operator/accumulators/$accumulator/`. Sibling-accumulator interactions live in `tests/core/operator/accumulators/test_accumulators_$op_integration.py`.

  The expression-form of dual-form operators (`$max`, `$min`, `$sum`, `$avg`, `$first`, `$last`, etc.) is tested separately under `tests/core/operator/expressions/accumulator/$op/` and is out of scope for the
  accumulator-form file.

  **Expression Error Propagation**:
  Errors raised during sub-expression evaluation propagate through the accumulator without being caught:
  - `{$op: {$divide: [1, "$v"]}}` → `CONVERSION_FAILURE_ERROR` (field violation)
  - `{$op: {$divide: ["$v", 0]}}` → `DIVIDE_BY_ZERO_V2_ERROR` (literal violation)

  **Empty-Group Behavior**:
  Each accumulator defines a result for an empty group (zero matching documents). Verify the documented value for `{$group: {_id: null, r: {$op: ...}}}` against an empty collection. Result varies per accumulator
  (e.g. 0, null, [], {}) — refer to the accumulator's spec.

  **Order Dependence**:
  Some accumulators are order-dependent (their result depends on input order); others are order-independent. Verify per accumulator which category it belongs to per its spec, and:

  - For order-dependent accumulators, tests asserting a specific result must include a preceding `$sort`. Tests without `$sort` are flaky. (e.g. $first)
  - For order-independent accumulators, the result must be the same regardless of input order. Verify this by running the same input twice with different `$sort` directions and asserting identical results.

  **Result Size Limit**:
  `$topN` and `$bottomN` in `$group` whose result grows past the accumulator memory limit fail with error 146; `allowDiskUse` does not avoid it. In `$setWindowFields`, `$push`, `$topN` and `$bottomN` fail with error 146 past the memory limit, and with error 10334 when the result fits the memory limit but the output document exceeds the 16 MB BSON limit; test both. Build the input from few documents and a large value so the data stays small and the result is large.

  **Numeric Accumulators with Non-Numeric or Non-Finite Values**:
  - A numeric accumulator (`$sum`, `$avg`) skips non-numeric values in any position. Test one after each running-total type (long, double, Decimal128) and one before the first number.
  - An accumulator or operator that reduces a list (`$stdDevSamp`, `$stdDevPop`) is tested with NaN and each infinity as the only value and among finite values, in the expression form with several arguments and with an array argument.

  **Tested in Other Folders** (in scope, but add under a different folder):
  - **Host-stage compatibility** — when adding a new accumulator, add one smoke case for each host stage that supports it (`$group`, `$bucket`, `$bucketAuto`, `$setWindowFields`) under that stage's folder
  (`stages/$stage/`), per the container-features rule (one test per sub-feature, no edge cases). Edge cases that are genuinely accumulator-specific stay in `accumulators/$op/`.
  - **Stage-level error codes** (e.g. `$bucketAuto` wrapping `DIVIDE_BY_ZERO_V2_ERROR` as `BadValue`) — under `stages/bucketAuto/`, parameterized over a representative accumulator.

 ** Scope that Covered by Other rules**:
  - **Numeric equivalence in grouping** (used by `$addToSet`, `$setUnion`) — covered by §9 Numeric Equivalence in Grouping/Comparison.
  - **Output type validation** — covered by §1 Data Type Coverage.

 **Out of Scope**:
  - **BSON comparison ordering** (used by `$max`/`$min`/`$top`/`$bottom`) — `bson_types/test_bson_types_ordering.py`; per-accumulator coverage limited to a small wiring sample.

---

### 19. Foundational Spec Behaviors — Test Once

  **Rule**: Foundational spec behaviors (BSON type ordering, collation rules, GeoJSON parsing, etc.) are tested comprehensively in their dedicated directory and assumed consistent
  elsewhere. Consumers test only that they correctly delegate to the foundational behavior, not the foundational behavior itself.

  **Rationale**: We are compatibility tests, not comprehensive functional tests. Re-verifying foundational behavior across every consumer multiplies cases without adding signal — if the foundational behavior diverges, it shows
  in the foundational test, not in 50 downstream tests.

  **Examples**:
  - BSON type ordering → `tests/core/bson_types/`. Operators that use it (e.g. `$max`, `$gt`, `$sort`) get 1-2 wiring cases, not the full type-pair matrix.
  - Collation comparison → `tests/core/collation/`. Commands that accept `collation` test syntactic acceptance only. Sub-fields testing and semantic behavior is in 'tests/core/collation/'.
  - GeoJSON parsing and validation → `geospatial/specifiers/geometry/`. Geo operators that accept GeoJSON — test that the operator wires to the GeoJSON parser, not GeoJSON syntax tests.
  - Wire-protocol namespace validation → TBD. Commands that take a namespace as their first field — single representative case, not the full character matrix.
  - Field path validation  → Issue #118.

  **Test naming convention**: wiring tests typically use the suffix `_bson_wiring.py` or `_<feature>_wiring.py`. Compare to `tests/core/operator/expressions/comparisons/gt/test_gt_bson_wiring.py` for the right
  shape — small, representative, explicitly named.

  **Carve-outs**: Per Rule 2's exception, parameters whose behavior genuinely varies per command (readConcern, writeConcern) are still tested exhaustively per command. The "test once" rule applies to behaviors that
   should be uniform across consumers.

---

### 20. Undocumented Type Coercion — Test Per Command

**Rule**: When a command parameter's *accepted-type set in practice* is broader than the spec documents, test the observed coercion in that command's test file. Engines may diverge here; documented-only coverage hides the gap.

**Rationale**: This is the inverse of §19. Foundational behaviors that have a single source of truth get tested once; coercion behaviors that have *no* source of truth get tested per consumer because that's the only place divergence shows up. Spec wording is necessary but not sufficient — the engine's actual accepted-type set is the contract real applications depend on.

**Applies to** (any param type, not just bool):
- **Boolean** params accepting numeric/null coercion — `bypassDocumentValidation`, `ordered`, `multi`, `upsert`, `dryRun`, `force`. Test `True`/`False`/omitted plus `1`/`0`/`1.0`/`0.0`/`Int64`/`Decimal128`/`null`/`-0.0`/`NaN`/`Infinity` per the canonical matrix (e.g. `tests/core/aggregation/commands/aggregate/test_aggregate_bypass_validation.py`).
- **Integer** params accepting whole-number doubles / Decimal128, or rejecting fractionals — `limit`, `skip`, `batchSize`, `maxTimeMS`, `freeSpaceTargetMB`. Test int32, Int64, whole-number double (`3.0`), whole-number Decimal128 (`"3"`), fractional double (`3.5`) rejection, negative values, overflow.
- **String** params with empty-string / null treatment — verify whether empty string and other types are coerced or rejected.
- **Document** params with null-as-omitted / empty-doc / array-rejection behavior — `query`, `sort`, `projection`, `writeConcern`, `let`, `collation`. Test that null is treated as omitted, empty doc is accepted, and array is rejected with the correct error code.

**Skip when**:
- §19 Foundational Spec Behaviors covers the coercion (e.g. BSON type ordering).
- The coercion is identical across all consumers and centralized in a dedicated test directory — delegate to that site instead.

**Method**: When in doubt, find the most thoroughly-tested consumer of the same parameter (grep `tests/core/` for the param name) and mirror its matrix. If no consumer has thorough coverage, this PR is a good place to set the precedent.

**Example**: `aggregate`'s `bypassDocumentValidation` matrix tests Int64, Decimal128, NaN, Infinity, -Infinity, negative zero alongside the documented `True`/`False`/null cases. PRs adding `bypassDocumentValidation` to `insert`, `update`, `findAndModify` should mirror this matrix.

---

### 21. Query-Operator Containers

**Rule**: Containers that accept a query expression (`$pull` condition, `arrayFilters`, positional `$`) test one case per query operator they accept (`$eq`, `$ne`, `$gt`, `$gte`, `$lt`, `$lte`, `$in`, `$nin`, `$exists`, `$type`, `$regex`, `$mod`, `$all`, `$size`, `$or`, `$not`, `$and`, plus implicit-and).

Same shape as §11, applied to a different axis: §11 covers expression operators in pipeline stages; §21 covers query operators in update/find features that take a query expression. Container-specific contracts (rejections, no-ops, shape constraints) live in the container's own test files alongside its other behavior.

Positional `$` is also tested on a dotted path whose array sits above another array (arrays at two or more levels of the path), because the matched element is chosen from the outermost array.

---

### 22. Window Operator Coverage

**Rule**: Each window operator is tested for its computation correctness across different frame shapes, while shared `$setWindowFields` stage mechanics (frame parsing, partitionBy, sortBy validation, error codes) are tested once at the stage level.

**Per-operator tests** (under `tests/core/operator/window/$operator/`):
- **Documents-mode frame computation**: operator's computed result under whole-partition ["unbounded", "unbounded"], cumulative ["unbounded", "current"], reverse-cumulative ["current","unbounded"], and sliding frame shapes [-1,1] — verifies the operator produces correct values *given* a set of documents in the frame. This is distinct from stage-level frame boundary tests which verify that the correct documents are *selected into* the frame.
- **Field paths**: operator handles nested fields (`"a.b.c"`), missing fields, field exists with `null` value (distinct from missing), array fields, arrays at intermediate path level (`"arr.nested.value"` where `arr` is an array of objects), and numeric path components (`"arr.0.field"`)
- **Numeric precision**: type mixing (Int32/Int64/Double/Decimal128), overflow, catastrophic cancellation. For operators computed by an incremental/online update over the frame (`$avg`, `$stdDevPop`, `$stdDevSamp`, `$covariancePop`, `$covarianceSamp`), overflow of an *intermediate* value is distinct from overflow of the result and must be tested separately — see the multi-expression operator notes under **Category applicability** for the required cases and why a single "large values" test is insufficient.
- **Special floats**: NaN/Infinity propagation in removable vs non-removable windows
- **Non-numeric handling**: null, missing, string, boolean, date, object, array values in the expression field
- **Argument validation**: operator rejects invalid input shapes — unknown keys in the operator spec, wrong argument type (e.g. string where object expected), missing required parameters, and extra parameters. Each operator defines its accepted shape (empty object for rank operators, expression for accumulators, named params for $shift/$expMovingAvg/etc.); anything outside that shape must error with the correct code.
- **Order independence**: for order-independent operators ($sum, $avg, $min, $max, $count, $stdDevPop, $stdDevSamp, $addToSet, $setUnion, $median, $percentile, $minN, $maxN), verify that changing the sort order does not affect the computed result over the same frame. Order-dependent operators ($first, $last, $rank, $denseRank, $documentNumber, $shift, $linearFill, $push, $firstN, $lastN, $topN, $bottomN) must produce different results when sort order changes.

**Tested at the stage level** (under `tests/core/operator/stages/setWindowFields/`):
- Frame validation errors (documents, range, time-range): invalid bound types, malformed arrays, conflicting modes — these are operator-agnostic
- Stage-level parameter validation: verify the `$setWindowFields` stage document structure per the spec. For each parameter below, test both valid inputs (succeeds) and invalid inputs (errors with correct code):
  - `partitionBy`: optional. Valid: expression (`"$field"`), literal value, omitted (entire collection = one partition). Invalid: test is not needed — any expression is accepted.
  - `sortBy`: optional in some cases, required in others. Valid: object with field-direction pairs (`{"field": 1}`, `{"a": 1, "b": -1}`), omitted when using unbounded `["unbounded", "unbounded"]` documents-mode window with a non-rank operator. Invalid/errors: omitted when using (1) rank/order operators (`$rank`, `$denseRank`, `$documentNumber`), (2) bounded documents-mode windows (e.g., `[-1, 1]`, `["unbounded", "current"]`, `["current", "unbounded"]`), (3) `$linearFill` operator, (4) range-mode or time-range-mode windows. Also invalid: non-object type, empty object, direction values other than 1/-1. For range/time-range windows specifically: `null` (treated as omitted) and `{}` (no sort fields) are also rejected since range requires exactly one ascending sort field.
  - `output`: required. Valid: document with one or more output fields, each containing a window operator and optional `window` key; dotted field names create embedded documents (same semantics as `$addFields`/`$set`). Invalid: omitted, non-document type, empty document, output field with no recognized window operator.
  - `window`: optional per output field (omitting defaults to unbounded whole-partition). Valid: document with exactly one of `documents` or `range`. Invalid: empty document, both `documents` and `range` specified, unknown keys inside `window`, non-document type.
  - `window.documents`: valid: two-element array where each element is `"current"`, `"unbounded"`, or an integer; lower bound ≤ upper bound. Invalid: non-array, array with fewer or more than 2 elements, non-integer numeric bounds (e.g., 1.5), string values other than `"current"`/`"unbounded"`, lower bound > upper bound.
  - `window.range`: valid: two-element array where each element is `"current"`, `"unbounded"`, or a number; lower bound ≤ upper bound; requires `sortBy` on a single ascending field. Invalid: non-array, array with fewer or more than 2 elements, string values other than `"current"`/`"unbounded"`, lower bound > upper bound, `sortBy` with multiple fields, descending sort direction.
  - `window.unit`: optional; when specified, converts `range` window to time-based. Valid: `"year"`, `"quarter"`, `"month"`, `"week"`, `"day"`, `"hour"`, `"minute"`, `"second"`, `"millisecond"`. Invalid: unrecognized string, non-string type, used with `documents` mode (should be rejected or ignored — verify behavior), fractional numeric bounds (e.g., 1.5 hours — time-range bounds must be integers).
  - Unknown top-level keys in the `$setWindowFields` stage document are rejected with an error.
- Documents-mode frame boundaries: using `$sum` as a sample operator, verify that document-based frame boundary specifications (centered, trailing, leading, non-overlapping) correctly control which documents are selected into the window. Edge cases: empty frame, single-element frame, and frame wider than the partition.
- Range-mode frame boundaries: using `$sum` as a sample operator, verify that numeric range-based frame bounds correctly define the window of documents selected for computation.
- Time-range-mode frame boundaries: using `$sum` as a sample operator, verify that time-based range frame bounds correctly define the window of documents selected for computation.
- Range and time-range sortBy value types: a range window needs every sortBy value to be a number (no `unit`), and a time-range window needs every sortBy value to be a date. The check is made per document while the stage runs (a data-dependent error, see §6), so test it with documents:
  - on every frame shape: offset bounds (`[-1, 1]`), bounds with no offset (`["unbounded", 0]`, `[0, "unbounded"]`, `[0, 0]`), the `"current"` keyword forms (`["unbounded", "current"]`, `["current", "unbounded"]`, `["current", "current"]`; in a range window `"current"` is the current document's position, not its value, so it leaves out tied documents that `0` takes in) and `["unbounded", "unbounded"]`;
  - with each wrong type: missing, null, string, object, bool, array (a stored array, and the array a dotted sortBy path gives through an array or through an array index that misses), a date in a numeric range; for a time range also a number and a Timestamp;
  - with a wrong-typed document alone in a later partition, and with each window operator kind (accumulator, array output, `$count`), because the check does not depend on the operator;
  - with valid values that must be accepted: NaN and ±Infinity, as double and Decimal128, are numbers; numerically equal values of different numeric types (int, long, double, Decimal128) are one value for the range bounds (§9).
- Type-based frame membership: a document whose sortBy value is a scalar outside the window's type class is in no frame, so a frame bounded by `"unbounded"` ends at the last value of the window's type. Test it where the error is not reached: a `$limit` that stops before a wrong-typed document that sorts after the valid values returns the frames without it, and so do the documents delivered before the error (§6). An array sortBy value is tested for rejection only.
- Documents-mode windows do not check the sortBy type: a documents window accepts sortBy values of every type, including missing, where a range window with the same sortBy rejects them.
- Partitioning: using `$sum` as a sample operator, verify that the stage correctly isolates computation within each partition when data spans multiple partitions.
- Sort interaction: using `$sum` as a sample operator, verify that the stage respects the specified sort order and that changing sort order produces correspondingly different results.
- Pipeline stage composition: using `$sum` as a sample operator, verify that the stage composes correctly with preceding and following pipeline stages (e.g., `$match` before, `$project` after).
- Multiple window fields with different operators and different window specifications: verify that a single `$setWindowFields` stage correctly computes results when the `output` document contains multiple fields, each using a different window operator (e.g., `$sum`, `$avg`, `$max`) with a different `window` specification (e.g., one with documents-mode `[-1, 1]`, another with `["unbounded", "current"]`, another with range-mode bounds). Each operator must independently respect its own frame without cross-contamination.
- Default window when `window` key is omitted: using `$sum` as a sample operator, verify that omitting the `window` key from an output field defaults to unbounded-to-unbounded (whole partition) regardless of whether `sortBy` is present. Frameless operators have implicit behavior that is tested in their own folders.

**Why per-operator frame tests are NOT duplicated stage-level tests**: Stage-level frame tests (with a representative operator like `$sum`) verify that the correct documents are selected into the frame. Per-operator frame tests for whole-partition ["unbounded", "unbounded"], cumulative ["unbounded", "current"], reverse-cumulative ["current","unbounded"], and sliding frame shapes [-1,1] verify that the operator computes the correct result *given* those documents — different operators produce different values for the same frame. This is especially important for operators where the formula interacts with frame boundaries (e.g. `$stdDevSamp` returns null for single-element frames due to N-1 divisor).

**Shared infrastructure**: Helpers and common test data live in `tests/core/operator/window/utils/`. The `run_window_operator()` helper and `BASIC_DOCS` dataset are shared across all window operators.

**Category applicability** — not all dimensions apply to all operators:

- **Frameless operators** ($rank, $denseRank, $documentNumber, $shift, $expMovingAvg, $locf, $linearFill): skip documents-mode, range-mode, time-range-mode frame tests. Verify that specifying a `window` key is rejected with correct error. Test operator-specific mechanics instead.

- **Rank operators** ($rank, $denseRank, $documentNumber): no expression input, no numeric precision or non-numeric handling tests. Takes empty object only (`$rank: {}`) — verify non-empty object, field path string, and other non-empty values are rejected with correct error. Core dimension is **tie handling** — no ties, all ties, partial ties at beginning/middle/end, multi-field sortBy tie-breaking. $rank skips positions after ties (1,1,3); $denseRank does not (1,1,2); $documentNumber assigns unique positions regardless (1,2,3).

- **N-parameter operators** ($firstN, $lastN, $topN, $bottomN, $minN, $maxN): test `n`=1, `n`=partition-size, `n`>partition-size (returns all available), `n`=0 (error or empty per spec), invalid `n` (negative, fractional, string, null → error codes). For $top/$topN/$bottom/$bottomN, also test the operator's own `sortBy` and `output` parameters.

- **Constant output expression** (`$topN`, `$bottomN` in `$group` and `$setWindowFields`; `$top`, `$bottom` in `$setWindowFields`): besides field references, test a constant expression (string literal, `{$literal: x}`) for `output`. `$topN`/`$bottomN` return the constant once per document in the frame or group (at most `n`) and `[]` for an empty frame; `$top`/`$bottom` return the constant itself and `null` for an empty frame.

- **Elements leaving a removable frame** (operators updated incrementally for sliding frames: `$push`, `$first`, `$min`, `$max`, `$median`, `$percentile`, `$topN`, `$bottomN`): on a sliding frame such as `[-1, 0]`, test a leaving value that is a normal value, null and missing. Compare with the whole-partition result of the same operator where they must agree.

- **Multi-key `sortBy` in `$topN`/`$bottomN`**: test ties on the leading key resolved by a later key, and `{$meta: "textScore"}` as a sort key (after `$match` with `$text`), in both `$group` and `$setWindowFields`; in `$group` also test ties on every key.

- **Multi-expression operators** ($covariancePop, $covarianceSamp): take two expressions `["$x", "$y"]`. Test null/missing/type-mixing per expression position independently. $covarianceSamp with single element → null (N-1 divisor).

  **Overflow requirements.** Covariance is computed by an online (Welford-style) update whose *intermediate* values — the per-row deviation `xᵢ - x̄`, the running mean, and the deviation product — can overflow independently of whether the final result is representable. Overflow tests must therefore distinguish four cases, because a single "large values" test cannot tell them apart and passing one says nothing about the others. Required for both `$covariancePop` and `$covarianceSamp`, on both the double and Decimal128 paths (`DOUBLE_NEAR_MAX` / `1e308`; `DECIMAL128_MAX` / `DECIMAL128_MIN`):

  1. **Identical large values — no overflow in the formula.** All `xᵢ` equal at maximum magnitude (e.g. `x=[DECIMAL128_MAX]×3`, `y=[1,2,3]`). Every deviation `xᵢ - x̄` is exactly `0` regardless of magnitude, so the formula never requires `Σxᵢ`. The server nonetheless derives the mean from a running sum and reports a signed Infinity once that sum overflows, which makes its result **count-dependent**: `n=2` returns `0` while `n≥3` returns an Infinity, for input whose mathematical value is the same either way. Cover both counts and mirror on the `y` side, and record the observed value per count rather than assuming a single expectation covers the shape.

  2. **Intermediate deviation overflow, representable result.** Opposing maximum magnitudes in the *same* column (e.g. `x=[DECIMAL128_MAX, DECIMAL128_MIN]`), so that `xᵢ - x̄` overflows while the mathematical result is within range. This is the only shape that exercises deviation overflow, and it must assert the **sign** of the result, not merely that it is non-finite — an implementation whose overflowing deviation corrupts the running mean can invert the sign of the deviation product, and `+Infinity` where `-Infinity` is expected would satisfy a non-finiteness-only assertion. Cover both a positively-correlated pair (`x=y=[MAX, MIN]`, limit `+∞`) and an anti-correlated pair (`x=[MAX, MIN]`, `y=[MIN, MAX]`, limit `-∞`).

  3. **Product overflow with finite deviations.** Opposing magnitudes large enough that the deviation *product* overflows but each deviation stays finite (e.g. `x=y=[1e200, -1e200]`). Keeping this separate from case 2 is what distinguishes an overflow arising in the deviation step from one arising in the product step; collapsed together, a failure cannot be attributed to either.

  4. **Result exceeds type range.** Mathematical result beyond the type's maximum.

  Cases 1 and 2 must not be collapsed into one test: case 1's expected value is finite and case 2's is infinite, and the two have opposite failure modes. Note also that a literal `Infinity` *input* does not exercise any of these — non-finite inputs are typically short-circuited into counters before the online update runs, so Infinity-input tests belong under **Special floats**, not here.

  As everywhere in this document, expected values are the reference server's observed behavior (§ *Target Spec Version*), including where that behavior is an artifact of its accumulation strategy rather than the mathematically exact answer. Verify each expectation against a live reference instance rather than deriving it from the formula.

- **Gap-filler operators** ($locf, $linearFill): core dimension is **gap definition and boundary behavior** — null/missing as gaps, first value in partition is gap (no prior anchor → null), last value is gap, consecutive gaps, partition boundary isolation. $linearFill requires at least two non-null numeric anchors to interpolate.

- **Calculus operators** ($derivative, $integral): require `unit` parameter (time unit string) when sortBy is date, omit `unit` when sortBy is numeric. Test zero delta in sortBy (division by zero for $derivative), single document in frame → null.

- **$expMovingAvg**: `N` mode vs `alpha` mode (mutually exclusive). Test N=1 (no smoothing), alpha=1 (no memory), invalid values (N=0, alpha>1). First document result equals first value.

- **$shift**: uses `by` (int offset), `output` (expression), `default` (value when offset exceeds partition). Test positive/negative/zero `by`, large offset beyond partition → default returned.

- **Array-output operators** ($push, $addToSet, $firstN, $lastN, $topN, $bottomN, $minN, $maxN, $concatArrays, $setUnion): empty-frame result is `[]` (not null). Test output ordering (deterministic for ordered operators, unordered for $addToSet/$setUnion), deduplication semantics ($addToSet, $setUnion), mixed BSON types in output.

- **Order-dependent vs order-independent**: Order-independent operators ($sum, $avg, $min, $max, $count, $stdDevPop, $stdDevSamp, $addToSet, $setUnion, $median, $percentile, $minN, $maxN) — sort test verifies **same result** with different sort orders. Order-dependent operators ($first, $last, $push, $rank, $denseRank, $documentNumber, $shift, $locf, $linearFill, $derivative, $integral, $expMovingAvg, $concatArrays) — sort test verifies **different results** with different sort orders.

- **Non-numeric handling varies by category**: Accumulators **ignore** non-numeric values (compute on remaining numerics; all-non-numeric → null). N-selectors and $shift **return** non-numeric values as-is. $push/$concatArrays **collect** values of any type. $addToSet/$setUnion **collect unique** values of any type. Gap-fillers treat non-numeric as gaps to fill.

- **Default window when `window` key is omitted**: Tested at the stage level (see below). One representative test using `$sum` verifies that omitting the `window` key defaults to unbounded-to-unbounded (whole partition). Per-operator tests do not need to repeat this.

- **$median and $percentile**: `method` parameter ("approximate" is the only valid value). $percentile additionally takes `p` (array of doubles in [0,1], non-empty). Test boundary percentiles (p=0, p=1, p=0.5), multiple percentiles in single call, invalid `p` values.

### 23. Change Stream Event Coverage

**Rule**: Test each change stream event type on seven axes. For each event, list
the cases for every axis. Use the event reference page and the reference page
for the command that produces the event. Coverage is complete when every case
is tested or marked not applicable, with the reason recorded in the docstring
of the test file that covers that axis. Put the tests in
`tests/changeStreams/$eventName/`.

The test inputs are the triggering command, collection type, and
`$changeStream` options. Section 1 applies only to events that carry user
documents; it does not apply to metadata-only events. Use the reference
server's behavior as the expected result.

**1. Emission**

- List and test each supported form of the triggering command.
- Assert the exact number of events.
- Do not assert the order of events produced by one command.

**2. Non-emission**

Test each case in which the event must not appear:

- The command fails.
- The command succeeds but changes nothing.
- The server performs the change as a side effect of another operation.
- A stream on a different namespace must not receive the event.

**3. Gating options**

Test each option that controls whether the event appears or which fields it
contains, such as `showExpandedEvents` and `showSystemEvents`. Test `true`,
`false`, and omitted. The command must have the same effect on the data in all
three cases. If the event has no gating option, mark the case not applicable.

**4. Event shape**

- Check that every documented field is present and has the correct type.
- Check that fields the event must not contain are absent.
- Check field values when the event reference defines a value rule.
- Transaction fields (`lsid` and `txnNumber`) are present only for events
  produced inside a transaction.
- Decode dates with a timezone-aware codec.

**5. Payload fidelity**

When event data comes from another feature, compare it with the output of that
feature. Test one case for each distinct representation listed in the other
feature's test folder. Do not repeat every option of the other feature
(Section 19). If the command deletes or changes the data, read the expected
value before running the command.

**6. Scope and resumption**

- Test collection, database, and cluster scopes. The event shape must be the
  same at each scope.
- Test `resumeAfter`, `startAfter`, and `startAtOperationTime`.
- Resuming from an event token must return only later events.
- If one command produces multiple events, verify that the tokens are distinct.
  Resume from a middle token and verify that only later events are replayed.

**7. Collection variants**

Test each supported collection type: regular, capped, view, and time-series.
Record whether the event is produced and what it contains. Do not retest the
collection type's own semantics, such as capped eviction, view pipelines, or
time-series bucketing. Mark a type not applicable when the event cannot occur
on that type or the suite does not cover it.

**Tested once in the shared change stream tests (Section 19)**

- Resume-token format.
- Cursor and `getMore` lifecycle.
- `invalidate` behavior.
- `fullDocument*` options.
- `$changeStream` option validation.
- Rejection of a stream opened on a view.
- Pipeline stages following `$changeStream`.

Test each event in its own folder. Do not test one event in another event's
folder or repeat the shared cases in each event folder.

**Out of scope**

- Oplog rewrite and `$match` pushdown because they are not observable.
- Engine-specific storage details.
- Axes that require a topology the suite does not run. Mark these cases not
  applicable.
- Transaction fields for events that cannot occur inside a transaction. Mark
  these cases not applicable.

**Helpers**

Put shared helpers in `tests/changeStreams/utils/`. These helpers open and close
streams, read events through a marker document, and close cursors.

**Applies to**: every `operationType` listed on the MongoDB Change Events
reference page.

---

### 24. Index Key Order Coverage

**Rule**: An option whose result depends on an index's key order must be tested on a compound index with each key-direction combination, because each key's direction changes which documents the option selects and which inputs it rejects.

**Direction Cases**:
- All keys ascending, and all keys descending
- Mixed directions with the first key ascending, and with the first key descending
- Three keys with a direction change in the middle
- Bounds that are equal on the first key, so a later key (in its own direction) decides
- `MinKey` and `MaxKey` on a later key

**Examples**: `min` and `max` of `find`.

---

### 26. Array Sort Input Order Coverage

**Rule**: An operator that sorts an array (`$sortArray`, the `$sort` update modifier) must be tested with arrays of 64 or more elements in each input order below, and the result must be the fully sorted array, because a sort can handle a long input differently from a short one, and each of these orders takes a different path through it.

**Input Orders**:
- Two sorted halves that interleave one element at a time
- Two sorted halves that interleave in blocks, with 8 or more consecutive elements from one half
- A long sorted part followed by a short one, and a short part followed by a long one
- Three sorted parts of unequal length
- Parts sorted opposite to the requested direction
- Many repeated values

**Equal sort keys**: a sort of more than 16 elements must not assert the relative order of elements whose sort keys compare equal but that differ (documents with the same sort field, `1` and `1.0`), because that order is not defined. Use distinct keys, or repeated values that are identical.

---

## Test Category Checklist

For any DocumentDB feature, ensure coverage of:

- [ ] **Argument handling**: empty, single, multiple arguments; per-input-position coverage of types, expressions, and applicable rules
- [ ] **Input correlation**: meaningful cross-input combinations where inputs interact; skip redundant invalid-type cross-products
- [ ] **Expression types (per-operator)**: one test per type — literal, field, expression operator, array expression input (`[["$x", "$y"]]`), object expression input (`{a: "$x"}`)
- [ ] **`$missing` field behavior**: per operator, per input position
- [ ] **Array index paths**: `$a.0.b` in expression context — verify validity outside filter queries
- [ ] **Null/$missing propagation**: per operator, per input position — short-circuit vs propagate vs ignore
- [ ] **NaN handling**: NaN propagation and combinations
- [ ] **Infinity handling**: Infinity, -Infinity combinations
- [ ] **Type validation**: all valid and invalid types
- [ ] **Date arithmetic**: date operations and edge cases (if applicable)
- [ ] **Edge cases**: boundary values, special combinations
- [ ] **Field lookup**: simple, nested, array, non-existent, composite, composite array
- [ ] **Sign handling**: positive, negative, zero
- [ ] **Type conversion**: all numeric type combinations
- [ ] **Overflow handling**: `INT32_MAX`, `INT64_MAX` boundaries; for operators with incremental intermediate state, also intermediate-value overflow with a **signed** expectation (§22)
- [ ] **Underflow handling**: `INT32_MIN`, `INT64_MIN` boundaries
- [ ] **Decimal128 precision**: high precision, boundaries (if applicable)
- [ ] **Error codes**: correct error codes for invalid operations
- [ ] **Undocumented type coercion**: per command — when the engine accepts more types than the spec documents (numeric→bool, whole-double→int, null-as-omitted, etc.), mirror the canonical matrix from the most thoroughly-tested consumer (§20)
- [ ] **Numeric equivalence**: equivalent values across numeric types grouped/matched correctly (if applicable)
- [ ] **BSON type distinction**: different BSON types treated as distinct (if applicable)
- [ ] **Pipeline stage interaction**: interaction with preceding/following stages (if pipeline stage)
- [ ] **Pipeline stage core semantics**: primary operation, empty input, non-existent collection, sole stage (if pipeline stage)
- [ ] **Pipeline stage parameter validation**: accepted types, rejected values, stage shape, parse-time validation (if pipeline stage)
- [ ] **Pipeline stage document handling**: pass-through preservation or output shape verification (if pipeline stage)
- [ ] **Pipeline contexts**: one test case per operator per context — $project, $addFields, $match+$expr, $group (if expression operator — NOT query operators)
- [ ] **Collection command core behavior**: success response, non-existent collection, empty collection (if collection command)
- [ ] **Collection command argument validation**: name type/value, options, unrecognized fields (if collection command)
- [ ] **Removed and find-only command options**: `find` is sent each option it once took (`maxScan`, `snapshot`), and `count` and `distinct`, which return no cursor, are sent each `find`-only option (the cursor flags, `min`, `max`); each is rejected as an unknown field
- [ ] **Collection command response structure**: all response fields and types verified (if collection command)
- [ ] **Collection command variants**: behavior across collection types — regular, capped, views (if collection command)
- [ ] **$expr in filter/query contexts**: commands with filter (find, update, delete, findAndModify, count, distinct), commands with query (listCollections, listDatabases), stages ($match, $lookup subpipeline) (if expression operator — NOT query operators)
- [ ] **System variables**: $$ROOT, $$CURRENT, $$REMOVE, $let — only if official documentation says supported
- [ ] **Negative zero**: `DOUBLE_NEGATIVE_ZERO` and `DECIMAL128_NEGATIVE_ZERO` behavior (if numeric operator)
- [ ] **Double precision boundaries**: `DOUBLE_NEAR_MAX`, `DOUBLE_MIN_SUBNORMAL`, `DOUBLE_NEAR_MIN` (if accepts double)
- [ ] **Change stream event**: emission, non-emission, gating options, event shape, payload fidelity, scope and resumption, collection variants (if change stream event)
- [ ] **Index key order**: options read in an index's key order tested on each compound key-direction combination (§24)
- [ ] **Array sort input order**: array-sorting operators tested with 64 or more elements in each input order, with no assertion on the order of equal keys (§26)
- [ ] **Multi-index plans**: when a filter can be answered by combining indexes, test the result with those indexes present: an AND of predicates on two separately indexed fields, an `$or` with an index per arm, an `$or` arm that only a partial index's filter matches, and an `$or` arm with `$ne`, `$nin`, `$type` or `$regex` on an indexed field; assert returned documents only, never plan stage names
- [ ] **Access-path-dependent results**: when a command can be served from an index alone or from the documents and the answers can differ (absent field as null, key order), test the index-served shape (every filter, sort and projection field in one non-multikey index, `_id` excluded) and its fetch counterpart (one field outside the index, or a multikey index); assert returned documents only, never plan stage names; when key order is the difference, compare with an order-sensitive assertion (the default document comparison ignores field order)
- [ ] **Index-choice independence**: when several access paths (indexes, index combinations, or a collection scan) can serve one filter, test once for each way they can be combined that the result equals the collection-scan answer; sort by `_id` or compare as a set, and assert returned documents only, never plan stage names. When no filter can use an index but several indexes' leading keys match the requested sort (a shorter and a longer match, or the same match on a narrower and a wider index), test that the sort order equals the collection-scan order, ending the sort with `_id` so ties are ordered

---

## Standard Test Datasets

All test constants and datasets are defined in `framework/test_constants.py`. Import from there — do not duplicate values.

**Key datasets**:
- `NUMERIC` — all numeric boundary values across int32, int64, double, float, decimal128
- `NUMERIC_INT32`, `NUMERIC_INT64`, `NUMERIC_DOUBLE`, `NUMERIC_FLOAT`, `NUMERIC_DECIMAL128` — per-type lists
- `NEGATIVE_NUMERIC`, `ZERO_NUMERIC`, `POSITIVE_NUMERIC` — sign-grouped lists
- `NOT_A_NUMBER` — `float("nan")`, `Decimal128("nan")`
- Individual constants: `INT32_MIN`, `INT32_MAX`, `INT64_MIN`, `INT64_MAX`, `DOUBLE_NEGATIVE_ZERO`, `DECIMAL128_MAX`, `DECIMAL128_MIN`, `MISSING`, etc.

**Not yet in `test_constants.py`** (add as needed):
- Date dataset (ISODate values)
- Non-numeric dataset (string, object, array, BinData, ObjectId, bool, Timestamp, MinKey, MaxKey, UUID)

---
