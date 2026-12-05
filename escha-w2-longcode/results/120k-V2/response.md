# 120k V2

## reasoning (27398字)

Let me analyze the failing test. The error is:

```
YAMLException: expected hexadecimal character (1:8)
 1 | {"\uDC89": false}
------------^
```

The test is a property-based test (using fast-check) that dumps an object to YAML and then loads it back, expecting to get the original object. The counterexample shows an object with a key `"\uDC89"` (a lone surrogate character) mapped to `false`.

The issue is in the `escapeString` function in `lib/dumper.js`. When the dumper encounters a character that needs to be escaped in a double-quoted string, it calls `encodeHex(char)` for characters that don't have a simple escape sequence.

Let me look at `encodeHex`:

```javascript
function encodeHex(character) {
  var string, handle, length;

  string = character.toString(16).toUpperCase();

  if (character <= 0xFF) {
    handle = 'x';
    length = 2;
  } else if (character <= 0xFFFF) {
    handle = 'u';
    length = 4;
  } else if (character <= 0xFFFFFFFF) {
    handle = 'U';
    length = 8;
  } else {
    throw new YAMLException('code point within a string may not be greater than 0xFFFFFFFF');
  }

  return '\\' + handle + common.repeat('0', length - string.length) + string;
}
```

Now let's look at `escapeString`:

```javascript
function escapeString(string) {
  var result = '';
  var char = 0;
  var escapeSeq;

  for (var i = 0; i < string.length; char >= 0x10000 ? i += 2 : i++) {
    char = codePointAt(string, i);
    escapeSeq = ESCAPE_SEQUENCES[char];

    if (!escapeSeq && isPrintable(char)) {
      result += string[i];
      if (char >= 0x10000) result += string[i + 1];
    } else {
      result += escapeSeq || encodeHex(char);
    }
  }

  return result;
}
```

The problem: `\uDC89` is a lone surrogate (high surrogate without a corresponding low surrogate). When `codePointAt` is called on a lone surrogate, it returns the surrogate code point itself (e.g., 0xDC89). This is <= 0xFFFF, so `encodeHex` would produce `\uDC89`.

Wait, but the error says "expected hexadecimal character (1:8)". Let me think about what's happening.

The key is `"\uDC89"` - this is a lone surrogate character. In JavaScript, a lone surrogate is a valid character in a string (it's a valid UTF-16 code unit). When the dumper processes this string:

1. `codePointAt(string, i)` for a lone surrogate returns the surrogate value itself (e.g., 0xDC89).
2. `isPrintable(0xDC89)` - let's check: `0x000A1 <= 0xDC89 <= 0x00D7FF` - yes, 0xDC89 is in this range. So `isPrintable` returns true.
3. So the character is written as-is: `result += string[i]`.

Wait, but the error is about the *loader* failing to parse the output. Let me re-read the error:

```
Got error: YAMLException: expected hexadecimal character (1:8)
 1 | {"\uDC89": false}
------------^
```

So the dumper produced `{"\uDC89": false}` and the loader is trying to parse this. The loader sees `\u` and expects 4 hex characters after it. But `\uDC89` - wait, that IS 4 hex characters. Let me look more carefully.

Actually wait - the issue might be different. Let me look at what the dumper actually outputs for a lone surrogate.

The key `"\uDC89"` is a string containing a single character (a lone high surrogate). When the dumper processes this as a key in a flow mapping:

In `writeFlowMapping`, the key is written via `writeNode`. For a string key, it goes through `writeScalar`. 

In `writeScalar`, the string `"\uDC89"` (which is a single character, a lone surrogate) is processed. Let's trace through `chooseScalarStyle`:

The string is `"\uDC89"` - wait, no. The key is the string `\uDC89` (a single character, code point 0xDC89). 

Actually, let me reconsider. The object is `{"\uDC89": false}`. The key is the string consisting of the single character U+DC89 (a lone surrogate).

In `chooseScalarStyle`, for this single character:
- `isPlainSafeFirst(codePointAt(string, 0))` - codePointAt returns 0xDC89. Is it printable? Yes (0x000A1 <= 0xDC89 <= 0x00D7FF). Is it a whitespace? No. Is it an indicator? No. So `isPlainSafeFirst` returns true.
- `isPlainSafeLast(codePointAt(string, string.length - 1))` - same character, returns true.
- The loop: `char = codePointAt(string, 0)` = 0xDC89. `isPrintable(0xDC89)` = true. `isPlainSafe(0xDC89, null, inblock)` - should be true.
- So `plain` remains true.
- `hasLineBreak` is false, `hasFoldableLine` is false.
- So it returns `STYLE_PLAIN`.

So the dumper outputs the key as a plain scalar: `\uDC89` (the actual character). The output would be something like:
```
{<lone surrogate>: false}
```

But wait - when the loader reads this, it sees the lone surrogate character. In the loader, when reading a plain scalar or a double-quoted scalar...

Actually, let me re-read the error message more carefully:

```
 1 | {"\uDC89": false}
------------^
```

The `^` is at position 8 (0-indexed position 7, or 1-indexed position 8). Let me count: `{`, `"`, `\`, `u`, `D`, `C`, `8`, `9` - position 8 is the `9`. Wait, the error says "expected hexadecimal character (1:8)". 

Hmm, actually looking at the snippet: `{"\uDC89": false}`. Position 1:8 means line 1, column 8. Let me count characters:
- Position 1: `{`
- Position 2: `"`
- Position 3: `\`
- Position 4: `u`
- Position 5: `D`
- Position 6: `C`
- Position 7: `8`
- Position 8: `9`

Wait, that's 4 hex characters after `\u`. So `\uDC89` should be valid. Unless... the actual output is different.

Wait, I think the issue is that the dumper is outputting the lone surrogate character directly (as a plain scalar or in double quotes), and when the loader tries to parse it, something goes wrong.

Actually, let me reconsider. The dumper might be outputting the character as-is in a double-quoted string. Let me trace through more carefully.

Actually, I think the real issue is in `escapeString`. When the character is a lone surrogate (0xDC89), `isPrintable(0xDC89)` returns true (since 0x000A1 <= 0xDC89 <= 0x00D7FF). So the character is written as-is: `result += string[i]`.

But wait - a lone surrogate is NOT a valid Unicode character. It's a surrogate code point that only makes sense as part of a surrogate pair. When written to a YAML document, it's technically an invalid character. The YAML spec says non-printable characters should be escaped.

But the `isPrintable` function considers 0xDC89 as printable because it falls in the range 0x000A1 to 0x00D7FF. However, surrogate code points (0xD800-0xDFFF) are NOT valid Unicode characters - they're only valid as part of a surrogate pair.

So the bug is that `isPrintable` doesn't exclude surrogate code points. When the dumper writes a lone surrogate as a plain character in the output, the loader then tries to parse it and fails.

Wait, but the error message shows `{"\uDC89": false}` - this looks like the dumper DID escape it as `\uDC89`. Let me re-read...

Actually, looking at the error snippet again:
```
 1 | {"\uDC89": false}
------------^
```

The `^` is under position 8. If the output is literally `{"\uDC89": false}`, then the loader is trying to parse `\uDC89` as an escape sequence. `\u` expects 4 hex digits. `DC89` are 4 hex digits. So why would it fail?

Wait... unless the actual output contains the raw surrogate character, not the escaped form. The snippet display might be showing the raw character which looks like `\uDC89` in the error display.

Hmm, let me think about this differently. Let me look at what happens when the dumper processes the key `"\uDC89"` (a string with one character, code point 0xDC89).

In `writeScalar`:
- `chooseScalarStyle` is called.
- The string is a single character: the lone surrogate U+DC89.
- `codePointAt(string, 0)` returns 0xDC89 (since it's a lone surrogate, not a pair).
- `isPrintable(0xDC89)`: checks `0x000A1 <= 0xDC89 <= 0x00D7FF` → true.
- So the character is considered printable.
- `isPlainSafeFirst(0xDC89)`: checks various conditions. 0xDC89 is printable, not BOM, not whitespace, not any indicator. So returns true.
- `isPlainSafeLast(0xDC89)`: not whitespace, not colon. Returns true.
- In the loop, `isPlainSafe(0xDC89, null, inblock)` - should be true.
- So `plain` stays true.
- No line breaks, no foldable lines.
- Returns `STYLE_PLAIN`.

So the dumper outputs the key as a plain scalar: the raw lone surrogate character. The YAML output would be:
```
{<U+DC89>: false}
```

Now when the loader reads this, it encounters the lone surrogate character. In `readPlainScalar`, it reads characters until it hits a special character. The lone surrogate is just a regular character to the loader (it's a valid UTF-16 code unit). So it would be read as part of the plain scalar.

But wait - the error says "expected hexadecimal character". This suggests the loader is in `readDoubleQuotedScalar` and encountering a `\u` escape that's malformed.

Let me reconsider. Maybe the dumper IS using double quotes. Let me check `chooseScalarStyle` again more carefully.

Actually wait - I need to check if the key is being treated as a key in a flow mapping. In `writeFlowMapping`, the key is written with `writeNode(state, level, objectKey, false, false)`. The `iskey` parameter is `false` here... wait no, let me look at the actual code:

```javascript
if (!writeNode(state, level, objectKey, false, false)) {
```

Hmm, the parameters are `(state, level, object, block, compact, iskey, isblockseq)`. So `block=false, compact=false, iskey` is not passed... wait, let me look at the signature:

```javascript
function writeNode(state, level, object, block, compact, iskey, isblockseq) {
```

In `writeFlowMapping`:
```javascript
if (!writeNode(state, level, objectKey, false, false)) {
```

So `block=false, compact=false`, and `iskey` and `isblockseq` are undefined.

In `writeScalar`:
```javascript
var singleLineOnly = iskey
  || (state.flowLevel > -1 && level >= state.flowLevel);
```

Since `iskey` is undefined (falsy), `singleLineOnly` depends on flowLevel. With `flowLevel: 0` (from the test options), and `level` being 0 (top level), `state.flowLevel > -1 && level >= state.flowLevel` → `0 > -1 && 0 >= 0` → true. So `singleLineOnly = true`.

With `singleLineOnly = true`, the style check only considers plain and single/double quotes. And since the character is printable and plain-safe, it returns `STYLE_PLAIN`.

So the output is the raw lone surrogate character in the YAML. When the loader reads it...

Actually, wait. Let me look at the error more carefully. The error is:
```
YAMLException: expected hexadecimal character (1:8)
 1 | {"\uDC89": false}
------------^
```

The stack trace shows:
```
at readDoubleQuotedScalar (loader.js:675:13)
```

So the loader IS in `readDoubleQuotedScalar`. This means the dumper output the key in double quotes. But I just argued it would be plain...

Unless... the `isPrintable` check fails for the lone surrogate in some way I'm not seeing. Let me re-examine.

Actually, wait. Let me re-read `isPrintable`:

```javascript
function isPrintable(c) {
  return  (0x00020 <= c && c <= 0x00007E)
      || ((0x000A1 <= c && c <= 0x00D7FF) && c !== 0x2028 && c !== 0x2029)
      || ((0x0E000 <= c && c <= 0x00FFFD) && c !== CHAR_BOM)
      ||  (0x10000 <= c && c <= 0x10FFFF);
}
```

0xDC89 is in the range 0x000A1 to 0x00D7FF, so `isPrintable(0xDC89)` is true.

Hmm, but wait. Let me look at `chooseScalarStyle` more carefully for the case where `singleLineOnly` is true:

```javascript
if (singleLineOnly || forceQuotes) {
    // Case: no block styles.
    // Check for disallowed characters to rule out plain and single.
    for (i = 0; i < string.length; char >= 0x10000 ? i += 2 : i++) {
      char = codePointAt(string, i);
      if (!isPrintable(char)) {
        return STYLE_DOUBLE;
      }
      plain = plain && isPlainSafe(char, prevChar, inblock);
      prevChar = char;
    }
  }
```

For a lone surrogate (0xDC89), `isPrintable` returns true, so it doesn't return STYLE_DOUBLE. And `isPlainSafe` should return true. So it stays plain.

But wait - maybe the issue is different. Let me look at what happens with the `codePointAt` function for a lone surrogate:

```javascript
function codePointAt(string, pos) {
  var first = string.charCodeAt(pos), second;
  if (first >= 0xD800 && first <= 0xDBFF && pos + 1 < string.length) {
    second = string.charCodeAt(pos + 1);
    if (second >= 0xDC00 && second <= 0xDFFF) {
      return (first - 0xD800) * 0x400 + second - 0xDC00 + 0x10000;
    }
  }
  return first;
}
```

For a lone high surrogate (0xDC89), `first = 0xDC89`. The condition `first >= 0xD800 && first <= 0xDBFF` is FALSE because 0xDC89 > 0xDBFF. So it returns `first` = 0xDC89.

OK so `codePointAt` returns 0xDC89 for a lone high surrogate. And `isPrintable(0xDC89)` is true.

So the dumper outputs the raw character. The YAML document contains a raw lone surrogate. When the loader reads it...

Actually, I think the problem might be different. Let me look at what the dumper actually outputs. The key is a string containing one character: U+DC89. In the YAML output, this character is written as-is (plain style). 

But here's the thing: U+DC89 is a surrogate code point. In UTF-8 encoding, a lone surrogate cannot be encoded. When the YAML document is written to a string, the lone surrogate remains as a UTF-16 code unit in the JavaScript string. When the loader reads it back, it sees this character.

In the loader, when reading a plain scalar, it just reads characters. The lone surrogate is just a character. It should be read fine as part of the plain scalar.

But the error says it's in `readDoubleQuotedScalar`. So the dumper must be outputting the key in double quotes. Let me reconsider.

Wait, maybe I'm wrong about `singleLineOnly`. Let me re-check. The test options include `flowLevel: 0`. In `writeFlowMapping`, the key is written at `level` (which is 0 for top-level). `state.flowLevel` is 0. So `state.flowLevel > -1 && level >= state.flowLevel` → `0 > -1 && 0 >= 0` → true. So `singleLineOnly = true`.

With `singleLineOnly = true`, the style is either PLAIN, SINGLE, or DOUBLE. Since the character is printable and plain-safe, it should be PLAIN.

Hmm, but maybe I'm wrong about `isPlainSafe`. Let me check `isPlainSafe(0xDC89, null, inblock)`:

```javascript
function isPlainSafe(c, prev, inblock) {
  var cIsNsCharOrWhitespace = isNsCharOrWhitespace(c);
  var cIsNsChar = cIsNsCharOrWhitespace && !isWhitespace(c);
  return (
    inblock ? // c = flow-in
      cIsNsCharOrWhitespace
      : cIsNsCharOrWhitespace
        && c !== CHAR_COMMA
        && c !== CHAR_LEFT_SQUARE_BRACKET
        && c !== CHAR_RIGHT_SQUARE_BRACKET
        && c !== CHAR_LEFT_CURLY_BRACKET
        && c !== CHAR_RIGHT_CURLY_BRACKET
  )
    && c !== CHAR_SHARP
    && !(prev === CHAR_COLON && !cIsNsChar)
    || (isNsCharOrWhitespace(prev) && !isWhitespace(prev) && c === CHAR_SHARP)
    || (prev === CHAR_COLON && cIsNsChar);
}
```

For `c = 0xDC89`, `prev = null`, `inblock = false` (flow context):
- `isNsCharOrWhitespace(0xDC89)`: `isPrintable(0xDC89)` is true, not BOM, not CR, not LF. So true.
- `cIsNsChar = true && !isWhitespace(0xDC89)` → true.
- First part: `cIsNsCharOrWhitespace && c !== COMMA && c !== '[' && c !== ']' && c !== '{' && c !== '}'` → true.
- `c !== CHAR_SHARP` → true.
- `!(prev === CHAR_COLON && !cIsNsChar)` → `!(false && ...)` → true.
- So the first big expression is true.
- The `||` parts don't matter since the first is true.

So `isPlainSafe` returns true. The style is PLAIN.

So the dumper outputs: `{<U+DC89>: false}` where `<U+DC89>` is the actual lone surrogate character.

Now, when the loader reads this... it reads the plain scalar. The lone surrogate character is just a character in the string. It should be read as part of the key.

But wait - the error says it's in `readDoubleQuotedScalar`. So something is causing the loader to interpret the output as a double-quoted scalar. 

OH WAIT. I think I misread the error. Let me look again:

```
 1 | {"\uDC89": false}
------------^
```

Maybe the dumper IS outputting `"\uDC89"` (with actual backslash-u escape). Let me reconsider when the dumper would use double quotes.

Actually, I think the issue might be that `isPrintable` should return false for surrogate code points. Surrogate code points (0xD800-0xDFFF) are not valid Unicode characters - they're only valid as part of a surrogate pair. The YAML spec says non-printable characters must be escaped.

If `isPrintable` returned false for 0xDC89, then `chooseScalarStyle` would return `STYLE_DOUBLE`, and `escapeString` would be called. In `escapeString`, for the lone surrogate:
- `char = codePointAt(string, i)` = 0xDC89
- `escapeSeq = ESCAPE_SEQUENCES[0xDC89]` = undefined (not in the map)
- `isPrintable(0xDC89)` = false (if we fix it)
- So it goes to `encodeHex(0xDC89)` which produces `\uDC89`

Then the output would be `{"\uDC89": false}`. And the loader would parse `\uDC89` as a valid escape sequence (4 hex digits). So it should work!

But wait, the error says the loader fails with "expected hexadecimal character". If the output is `{"\uDC89": false}`, the loader should parse `\uDC89` fine. Unless...

Hmm, let me look at the loader's `readDoubleQuotedScalar` more carefully:

```javascript
} else if ((tmp = escapedHexLen(ch)) > 0) {
  hexLength = tmp;
  hexResult = 0;

  for (; hexLength > 0; hexLength--) {
    ch = state.input.charCodeAt(++state.position);

    if ((tmp = fromHexCode(ch)) >= 0) {
      hexResult = (hexResult << 4) + tmp;
    } else {
      throwError(state, 'expected hexadecimal character');
    }
  }

  state.result += charFromCodepoint(hexResult);
  state.position++;
```

So after `\u`, it reads 4 characters and checks each with `fromHexCode`. `fromHexCode` checks if the character is 0-9, a-f, or A-F. `D`, `C`, `8`, `9` are all valid hex characters. So this should work.

Unless the actual output is different. What if the dumper outputs the raw lone surrogate character (not escaped), and the loader encounters it in a context where it's trying to parse an escape sequence?

Wait, I think I need to reconsider. Let me look at what actually happens when the dumper writes the key.

The key is the string `\uDC89` (one character). In `writeFlowMapping`, the key is written via `writeNode`. Since it's a string, it goes to `writeScalar`. 

In `writeScalar`, `chooseScalarStyle` is called. As I analyzed, it returns `STYLE_PLAIN`. So the output is the raw character.

The YAML output would be: `{<raw U+DC89>: false}`

Now, when the loader reads this, it's in a flow mapping. It reads the key. The key starts with the lone surrogate character. In `readFlowCollection`, after the `{`, it calls `composeNode`. In `composeNode`, it tries various readers. `readPlainScalar` would read the lone surrogate as a plain scalar character.

But wait - the error trace shows `readDoubleQuotedScalar` is called. So the loader is trying to read a double-quoted scalar. This means the dumper output the key in double quotes.

Let me reconsider. Maybe I'm wrong about `isPrintable`. Let me check again:

```javascript
function isPrintable(c) {
  return  (0x00020 <= c && c <= 0x00007E)
      || ((0x000A1 <= c && c <= 0x00D7FF) && c !== 0x2028 && c !== 0x2029)
      || ((0x0E000 <= c && c <= 0x00FFFD) && c !== CHAR_BOM)
      ||  (0x10000 <= c && c <= 0x10FFFF);
}
```

0xDC89: 
- 0x00020 <= 0xDC89 <= 0x00007E? No (0xDC89 > 0x7E).
- 0x000A1 <= 0xDC89 <= 0x00D7FF? Yes (0xA1 <= 0xDC89 <= 0xD7FF). And 0xDC89 !== 0x2028 and 0xDC89 !== 0x2029. So this is TRUE.

So `isPrintable(0xDC89)` is indeed true.

Hmm, but maybe the issue is different. Let me look at the `codePointAt` function again and the loop in `escapeString`:

```javascript
for (var i = 0; i < string.length; char >= 0x10000 ? i += 2 : i++) {
```

For a lone surrogate (string length 1), `char` starts at 0. `char >= 0x10000` is false, so `i++`. `char = codePointAt(string, 0)` = 0xDC89.

Then in the next iteration check: `char >= 0x10000` is false (0xDC89 < 0x10000), so `i++`. Now `i = 1`, which is >= string.length (1), so the loop ends.

OK so `escapeString` would output the raw character if `isPrintable` is true.

But wait - I just realized something. The dumper might NOT be using `escapeString` at all if the style is PLAIN. Let me re-read `writeScalar`:

```javascript
switch (chooseScalarStyle(...)) {
  case STYLE_PLAIN:
    return string;
  case STYLE_SINGLE:
    return "'" + string.replace(/'/g, "''") + "'";
  ...
  case STYLE_DOUBLE:
    return '"' + escapeString(string, lineWidth) + '"';
```

If style is PLAIN, it just returns the string as-is. So the output contains the raw lone surrogate character.

Now, when the loader reads this YAML document `{<U+DC89>: false}`, it encounters the lone surrogate. In `readFlowCollection`, it calls `composeNode`. In `composeNode`, it tries `readPlainScalar`. The plain scalar reader reads characters until it hits a special character. The lone surrogate is just a regular character, so it's read as part of the plain scalar.

But the error trace shows `readDoubleQuotedScalar`! So the dumper must be outputting double quotes.

Let me reconsider. Maybe I'm wrong about the style. Let me look at `isPlainSafeFirst` more carefully:

```javascript
function isPlainSafeFirst(c) {
  return isPrintable(c) && c !== CHAR_BOM
    && !isWhitespace(c)
    && c !== CHAR_MINUS
    && c !== CHAR_QUESTION
    && c !== CHAR_COLON
    && c !== CHAR_COMMA
    && c !== CHAR_LEFT_SQUARE_BRACKET
    && c !== CHAR_RIGHT_SQUARE_BRACKET
    && c !== CHAR_LEFT_CURLY_BRACKET
    && c !== CHAR_RIGHT_CURLY_BRACKET
    && c !== CHAR_SHARP
    && c !== CHAR_AMPERSAND
    && c !== CHAR_ASTERISK
    && c !== CHAR_EXCLAMATION
    && c !== CHAR_VERTICAL_LINE
    && c !== CHAR_EQUALS
    && c !== CHAR_GREATER_THAN
    && c !== CHAR_SINGLE_QUOTE
    && c !== CHAR_DOUBLE_QUOTE
    && c !== CHAR_PERCENT
    && c !== CHAR_COMMERCIAL_AT
    && c !== CHAR_GRAVE_ACCENT;
}
```

For 0xDC89: `isPrintable` is true, not BOM, not whitespace, not any indicator. So `isPlainSafeFirst` returns true.

And `isPlainSafeLast(0xDC89)`: not whitespace, not colon. Returns true.

So the style should be PLAIN. The output is the raw character.

But the error shows the loader in `readDoubleQuotedScalar`. This is confusing.

Wait, maybe I need to look at this from a different angle. What if the issue is that the dumper outputs the raw lone surrogate, and when the loader reads it, the lone surrogate causes issues in the loader's character handling?

Actually, let me look at the loader's `readPlainScalar` more carefully. When it encounters the lone surrogate character, it just reads it as a regular character. The key would be the string containing the lone surrogate. Then when the test compares the loaded object with the original, it should match.

But the error is a YAMLException, not a comparison failure. So the loader is actually failing to parse the document.

Let me look at the error position: `(1:8)`. Line 1, column 8. If the output is `{<U+DC89>: false}`, column 8 would be... let me count: `{`(1), `<U+DC89>`(2-8?), `:`(9)... Hmm, the lone surrogate is one character in UTF-16, so it's one column. So: `{`(1), `<U+DC89>`(2), `:`(3), ` `(4), `f`(5), `a`(6), `l`(7), `s`(8), `e`(9), `}`(10). Column 8 would be `s` in "false". That doesn't match "expected hexadecimal character".

Unless the output is actually `{"\uDC89": false}` where `\uDC89` is a literal backslash-u-D-C-8-9 sequence (6 characters). Then: `{`(1), `"`(2), `\`(3), `u`(4), `D`(5), `C`(6), `8`(7), `9`(8), `"`(9), `:`(10)... Column 8 is `9`. And the error says "expected hexadecimal character" at position 8. But `9` IS a valid hex character!

Wait, unless the actual output has something different. What if the dumper outputs `\u` followed by the raw surrogate character? That would be `\u<raw U+DC89>`. Then after `\u`, the loader expects 4 hex characters. The first character after `\u` is the raw surrogate (0xDC89), which is NOT a hex character (it's not 0-9, a-f, A-F). So `fromHexCode` returns -1, and the error "expected hexadecimal character" is thrown.

But how would the dumper produce `\u<raw surrogate>`? That would happen if `encodeHex` is called with the surrogate value. Let me check: `encodeHex(0xDC89)`:
- `string = (0xDC89).toString(16).toUpperCase()` = `"DC89"`
- `character <= 0xFFFF` → true, so `handle = 'u'`, `length = 4`
- Returns `'\u' + '0' * (4 - 4) + 'DC89'` = `'\uDC89'`

So `encodeHex(0xDC89)` produces the string `\uDC89` (6 characters: backslash, u, D, C, 8, 9). This is a valid escape sequence. The loader should parse it fine.

So if the dumper uses `escapeString` and the character goes through `encodeHex`, the output is `\uDC89` which is valid. The loader should parse it correctly.

But the error says it fails. So maybe the dumper is NOT using `escapeString` for this character. It's using the raw character (STYLE_PLAIN). And the raw lone surrogate character in the output causes issues in the loader.

Actually, wait. Let me reconsider the whole flow. The test dumps an object and then loads it. The object has a key that is a lone surrogate string. 

Let me think about what the dumper actually outputs. The key is the string `\uDC89` (one UTF-16 code unit). In the YAML output, if it's plain style, the output contains the raw character. 

Now, when the loader reads this, it's in a flow mapping context. It reads the key. The key starts with the lone surrogate character. In `readPlainScalar`, the character is read as a regular character. The plain scalar is just the lone surrogate character.

But wait - maybe the issue is in how the loader handles the character. Let me look at `PATTERN_NON_PRINTABLE`:

```javascript
var PATTERN_NON_PRINTABLE = /[\x00-\x08\x0B\x0C\x0E-\x1F\x7F-\x84\x86-\x9F\uFFFE\uFFFF]|[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(?:[^\uD800-\uDBFF]|^)[\uDC00-\uDFFF]/;
```

This pattern matches non-printable characters. It includes:
- `[\uD800-\uDBFF](?![\uDC00-\uDFFF])` - a high surrogate NOT followed by a low surrogate (lone high surrogate)
- `(?:[^\uD800-\uDBFF]|^)[\uDC00-\uDFFF]` - a low surrogate NOT preceded by a high surrogate (lone low surrogate)

So `PATTERN_NON_PRINTABLE` DOES match lone surrogates! This means in `captureSegment`, if the result contains a lone surrogate, `throwError(state, 'the stream contains non-printable characters')` would be called.

But wait, `captureSegment` is called with `checkJson` parameter. In `readPlainScalar`, it's called with `false`:
```javascript
captureSegment(state, captureStart, captureEnd, false);
```

And in `captureSegment`:
```javascript
if (checkJson) {
  ...
} else if (PATTERN_NON_PRINTABLE.test(_result)) {
  throwError(state, 'the stream contains non-printable characters');
}
```

So if the plain scalar contains a lone surrogate, `PATTERN_NON_PRINTABLE.test(_result)` would be true, and the loader would throw "the stream contains non-printable characters".

But the error message is "expected hexadecimal character", not "the stream contains non-printable characters". So this isn't the path.

Hmm, let me reconsider. Maybe the dumper IS outputting double quotes. Let me look at this from a different angle.

Actually, I just realized I might be wrong about `isPrintable`. Let me look at the range more carefully:

```javascript
((0x000A1 <= c && c <= 0x00D7FF) && c !== 0x2028 && c !== 0x2029)
```

0xDC89 is between 0x000A1 and 0x00D7FF. So it's considered printable. But surrogate code points (0xD800-0xDFFF) are NOT valid Unicode characters. They should NOT be

## content


