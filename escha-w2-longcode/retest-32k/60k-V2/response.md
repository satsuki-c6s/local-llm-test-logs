# 60k V2

## reasoning (23267字)

Let me analyze the failing test. The error is:

```
YAMLException: expected hexadecimal character (1:8)
 1 | {"\uDC89": false}
------------^
```

The counterexample is:
```json
[{"\udc89":false},{"skipInvalid":false,"sortKeys":false,"noRefs":false,"noCompatMode":false,"condenseFlow":false,"indent":1,"flowLevel":0,"styles":{"!!null":"lowercase","!!int":"decimal","!!bool":"lowercase","!!float":"lowercase"}}]
```

So the object being dumped has a key `"\udc89"` which is a lone surrogate (high surrogate without a low surrogate pair). When the dumper outputs this key in double-quoted style, it produces `"\uDC89"` in the YAML output. But when the loader tries to parse `"\uDC89"`, it expects a valid hex escape sequence.

Let me trace through the code:

1. The dumper's `escapeString` function handles the escaping of double-quoted strings.
2. For characters >= 0x10000, it uses `encodeHex` which produces `\U` + 8 hex digits.
3. For characters <= 0xFFFF, it uses `encodeHex` which produces `\u` + 4 hex digits.

The problem is with the character `\uDC89`. This is a lone surrogate (high surrogate, 0xDC89). In JavaScript, `charCodeAt` returns this value. When the dumper processes this character:

In `escapeString`:
```javascript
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
```

For `\uDC89` (0xDC89), `codePointAt` returns 0xDC89 (since it's a lone surrogate, not a valid pair). `isPrintable(0xDC89)` - let's check:
- `0x00020 <= 0xDC89 && 0xDC89 <= 0x00007E` → false (0xDC89 > 0x7E)
- `(0x000A1 <= 0xDC89 && 0xDC89 <= 0x00D7FF) && 0xDC89 !== 0x2028 && 0xDC89 !== 0x2029` → 0xDC89 is in range 0xA1 to 0xD7FF, so this is true!

Wait, 0xDC89 is in the range 0x000A1 to 0x00D7FF. So `isPrintable(0xDC89)` returns true. But 0xDC89 is a surrogate code point, not a valid Unicode character!

So the dumper outputs the raw character `\uDC89` in the output string. Then when the loader reads it back, it sees the raw surrogate character in the double-quoted string.

Wait, let me re-read the error. The error says:
```
 1 | {"\uDC89": false}
------------^
```

The position is at column 8 (0-indexed column 7). Let me count: `{`, `"`, `\`, `u`, `D`, `C`, `8`, `9` - that's position 8 (1-indexed). So the loader is trying to parse `\uDC89` as a hex escape.

Wait, actually looking more carefully at the error message: `expected hexadecimal character (1:8)`. The position 1:8 means line 1, column 8. The string is `{"\uDC89": false}`. Position 8 would be the `D` in `\uDC89`? No wait, let me count:
- Position 1: `{`
- Position 2: `"`
- Position 3: `\`
- Position 4: `u`
- Position 5: `D`
- Position 6: `C`
- Position 7: `8`
- Position 8: `9`

Hmm, actually the error says column 8. Let me look at the `readDoubleQuotedScalar` function:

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
```

So when the loader encounters `\u`, it expects 4 hex characters. `D`, `C`, `8`, `9` are all valid hex characters. So why would it fail?

Wait, let me re-read the error. The error is at position (1:8). Let me look at the actual output more carefully.

Actually wait - the issue might be different. Let me look at what the dumper actually outputs. The key is `\uDC89` which is a lone surrogate. In JavaScript, a string containing a lone surrogate is represented as a single character in the string (length 1). 

In `escapeString`, when we encounter this character:
- `codePointAt(string, i)` returns 0xDC89
- `isPrintable(0xDC89)` → Let me check again:
  - `0x00020 <= 0xDC89 && 0xDC89 <= 0x00007E` → 0xDC89 > 0x7E, false
  - `(0x000A1 <= 0xDC89 && 0xDC89 <= 0x00D7FF)` → 0xDC89 is between 0xA1 and 0xD7FF, true
  - `0xDC89 !== 0x2028 && 0xDC89 !== 0x2029` → true
  - So `isPrintable(0xDC89)` returns true!

So the dumper outputs the raw character (the lone surrogate) in the output. The output would be something like `{"\uDC89": false}` where `\uDC89` is the actual surrogate character (not an escape sequence).

Now when the loader reads this back:
- It sees `"` (double quote)
- Then it sees the raw surrogate character `\uDC89`
- Since it's not a backslash, it's not an escape sequence
- It just reads it as a regular character

Wait, but the error says "expected hexadecimal character". That means the loader IS interpreting something as a hex escape. Let me re-read...

Actually, wait. Let me look at the error message more carefully:

```
 1 | {"\uDC89": false}
------------^
```

The `^` is at position 8 (0-indexed position 7). Let me count the characters in `{"\uDC89": false}`:
- Index 0: `{`
- Index 1: `"`
- Index 2: `\`
- Index 3: `u`
- Index 4: `D`
- Index 5: `C`
- Index 6: `8`
- Index 7: `9`
- Index 8: `"`

Wait, the `^` is under position 8 (1-indexed), which is index 7 (0-indexed). That's the `9` character. But `9` is a valid hex character...

Hmm, let me reconsider. Maybe the output isn't what I think. Let me think about what the dumper actually produces.

The key is the string `\uDC89` (a lone surrogate). In the dumper's `escapeString`:
- `char = codePointAt(string, 0)` → 0xDC89
- `isPrintable(0xDC89)` → true (as analyzed above)
- So it outputs `string[0]` which is the lone surrogate character

So the YAML output would be: `{"<lone surrogate char>": false}`

Now when the loader reads this:
- It sees `{` → flow mapping
- It sees `"` → double-quoted scalar
- It reads characters until closing `"`
- The lone surrogate character is just a regular character in the string

Wait, but the error says "expected hexadecimal character". That means the loader is encountering a `\` followed by something it interprets as a hex escape. 

OH WAIT. I think I misread the error. Let me look again:

```
 1 | {"\uDC89": false}
------------^
```

The `^` is at position 8. In the displayed string `{"\uDC89": false}`, if we count:
- Position 1: `{`
- Position 2: `"`
- Position 3: `\`
- Position 4: `u`
- Position 5: `D`
- Position 6: `C`
- Position 7: `8`
- Position 8: `9`

So position 8 is `9`. But `9` is a valid hex digit. Unless... the actual character at that position isn't `9` but something else.

Wait, I think the issue is that the displayed snippet shows `\uDC89` as literal text (backslash, u, D, C, 8, 9), but the actual character in the buffer might be different.

Actually, let me reconsider. The dumper outputs the raw lone surrogate character. In the snippet display, it might be shown as `\uDC89` (the escape representation). But in the actual buffer, it's the raw surrogate character.

When the loader reads the double-quoted scalar:
- It encounters the raw surrogate character (0xDC89)
- This is not a backslash, so it's treated as a regular character
- It should just be added to the result

But wait - the error says "expected hexadecimal character". This means the loader IS encountering a backslash and trying to parse a hex escape. 

Let me re-examine. Maybe the issue is different. Let me look at what `escapeString` actually produces for a lone surrogate.

Actually, I realize I need to look more carefully at the `isPrintable` function:

```javascript
function isPrintable(c) {
  return  (0x00020 <= c && c <= 0x00007E)
      || ((0x000A1 <= c && c <= 0x00D7FF) && c !== 0x2028 && c !== 0x2029)
      || ((0x0E000 <= c && c <= 0x00FFFD) && c !== CHAR_BOM)
      ||  (0x10000 <= c && c <= 0x10FFFF);
}
```

0xDC89 is in the range [0x000A1, 0x00D7FF], so `isPrintable(0xDC89)` is true. But 0xDC89 is a surrogate code point, which is NOT a valid Unicode character. The YAML spec says printable characters are those in certain ranges, but surrogates are not valid characters.

So the bug is that `isPrintable` returns true for surrogate code points (0xD800-0xDFFF), which are not valid Unicode characters. The dumper then outputs the raw surrogate character, which when read back by the loader causes issues.

Actually wait, let me think about what happens when the loader reads a raw surrogate character in a double-quoted string. The loader just reads it as a regular character. It shouldn't cause a "expected hexadecimal character" error.

Unless... the issue is that the lone surrogate character, when written to the output string, gets encoded in some way that produces a backslash sequence?

Actually, let me think about this differently. In JavaScript, a string containing a lone surrogate (like `\uDC89`) is a valid string (though it represents an invalid Unicode character). When this string is written to output, it's just the surrogate code unit.

When the loader reads this back, it reads the character 0xDC89. Since it's not a backslash, it's treated as a regular character. The `captureSegment` function would include it in the result.

But wait - the error says "expected hexadecimal character". Let me look at where this error is thrown:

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
```

This is only reached when `ch === 0x5C` (backslash) and the next character is `x`, `u`, or `U`. So the loader IS encountering a backslash followed by `u` (or `x` or `U`).

This means the dumper IS outputting `\uDC89` as a literal escape sequence (backslash, u, D, C, 8, 9). But wait, that's what `encodeHex` would produce for a character in the range 0x0001-0xFFFF.

Let me re-examine `escapeString`:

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

For the lone surrogate 0xDC89:
- `codePointAt(string, 0)` returns 0xDC89 (since it's a lone surrogate, not a pair)
- `ESCAPE_SEQUENCES[0xDC89]` → undefined (not in the map)
- `isPrintable(0xDC89)` → true (as we determined)
- So it outputs `string[0]` which is the raw surrogate character

So the output contains the raw surrogate character, NOT `\uDC89` as text.

Now when the loader reads this:
- It's in a double-quoted scalar
- It encounters the raw surrogate character (0xDC89)
- It's not a backslash, so it's just a regular character
- It gets added to the result via `captureSegment`

This should work fine... unless there's something else going on.

Wait, let me re-read the error message more carefully:

```
Got error: YAMLException: expected hexadecimal character (1:8)

 1 | {"\uDC89": false}
------------^
```

The snippet shows `{"\uDC89": false}`. The `^` is at position 8. If the actual buffer contains the raw surrogate character, the snippet display might show it as `\uDC89` (the escape representation of the character). But the position 8 in the display corresponds to... let me count again with the raw character:

If the buffer is `{`, `"`, `<surrogate>`, `"`, `:`, ` `, `f`, `a`, `l`, `s`, `e`, `}`:
- Position 1: `{`
- Position 2: `"`
- Position 3: `<surrogate>` (displayed as `\uDC89` in the snippet)
- Position 4: `"`
- Position 5: `:`
- Position 6: ` `
- Position 7: `f`
- Position 8: `a`

That doesn't match the `^` position.

Alternatively, if the buffer literally contains the text `\uDC89` (backslash, u, D, C, 8, 9):
- Position 1: `{`
- Position 2: `"`
- Position 3: `\`
- Position 4: `u`
- Position 5: `D`
- Position 6: `C`
- Position 7: `8`
- Position 8: `9`

And the `^` is at position 8, which is `9`. But `9` is a valid hex character. So why would it fail?

Hmm, unless the actual character at position 8 is NOT `9` but something else that looks like `9` in the display. Or maybe the position counting is different.

Wait, I need to look at the `generateError` function:

```javascript
function generateError(state, message) {
  var mark = {
    name:     state.filename,
    buffer:   state.input.slice(0, -1), // omit trailing \0
    position: state.position,
    line:     state.line,
    column:   state.position - state.lineStart
  };
```

The column is `state.position - state.lineStart`. And the error message shows `(1:8)` which means line 1, column 8. So `state.position - state.lineStart = 8`, meaning the position is 8 characters from the start of the line (0-indexed position 8, or 1-indexed position 9?).

Actually, looking at the snippet display:
```
 1 | {"\uDC89": false}
------------^
```

The `^` is under the 8th character (0-indexed position 7). Let me count: `{`(0), `"`(1), `\`(2), `u`(3), `D`(4), `C`(5), `8`(6), `9`(7). So position 7 (0-indexed) is `9`.

But wait, the column in the error is 8 (1-indexed?), which would be position 7 (0-indexed). And the `^` is at position 7 (0-indexed), which is `9`.

But `9` IS a valid hex character. So why does `fromHexCode(0x39)` fail?

```javascript
function fromHexCode(c) {
  var lc;

  if ((0x30/* 0 */ <= c) && (c <= 0x38/* 8 */)) {
    return c - 0x30;
  }

  /*eslint-disable no-bitwise*/
  lc = c | 0x20;

  if ((0x61/* a */ <= lc) && (lc <= 0x66/* f */)) {
    return lc - 0x61 + 10;
  }

  return -1;
}
```

Wait! Look at this: `c <= 0x38/* 8 */`. This only accepts digits 0-8! It does NOT accept 9! The comment says `/* 8 */` but the actual check is `c <= 0x38` which is the character `8`. So `9` (0x39) is NOT accepted!

This is the bug! The `fromHexCode` function only accepts hex digits 0-8, not 9. It should be `c <= 0x39` (i.e., `9`).

Let me verify: `0x30` is `0`, `0x31` is `1`, ..., `0x38` is `8`, `0x39` is `9`. The condition `(0x30 <= c) && (c <= 0x38)` means it accepts characters from `0` to `8` but NOT `9`. This is clearly a bug - it should be `c <= 0x39`.

So the fix is to change `c <= 0x38/* 8 */` to `c <= 0x39/* 9 */` in the `fromHexCode` function in `lib/loader.js`.

Let me verify this makes sense with the error:
- The dumper outputs the key as a double-quoted string
- The key contains a lone surrogate `\uDC89`
- Since `isPrintable(0xDC89)` is true, the dumper outputs the raw character
- Wait, but then the loader wouldn't encounter a `\u` escape...

Hmm, let me reconsider. Maybe the dumper DOES output `\uDC89` as an escape sequence. Let me re-examine.

Actually wait - I need to re-examine `isPrintable` more carefully:

```javascript
function isPrintable(c) {
  return  (0x00020 <= c && c <= 0x00007E)
      || ((0x000A1 <= c && c <= 0x00D7FF) && c !== 0x2028 && c !== 0x2029)
      || ((0x0E000 <= c && c <= 0x00FFFD) && c !== CHAR_BOM)
      ||  (0x10000 <= c && c <= 0x10FFFF);
}
```

0xDC89: 
- First condition: 0x20 <= 0xDC89 <= 0x7E → 0xDC89 > 0x7E, false
- Second condition: 0xA1 <= 0xDC89 <= 0xD7FF → true, and 0xDC89 !== 0x2028 and 0xDC89 !== 0x2029 → true
- So `isPrintable(0xDC89)` is true.

So the dumper outputs the raw surrogate character. The output string contains the actual surrogate code point.

Now when the loader reads this double-quoted scalar:
- It reads characters one by one
- When it hits the surrogate character (0xDC89), it's not a backslash, so it's just a regular character
- It gets captured in `captureSegment`

This should work fine. The loader should successfully parse it.

But the error says "expected hexadecimal character". This means the loader IS encountering a backslash followed by a hex escape. So either:
1. The dumper IS outputting `\uDC89` as text (backslash + u + D + C + 8 + 9)
2. Or there's something else going on

Let me re-examine the dumper's `escapeString` more carefully. Actually, wait - maybe I'm wrong about `isPrintable`. Let me check if there's a different version of the code or if I'm misreading.

Actually, I just realized - maybe the issue is that the lone surrogate, when written to the output, gets encoded differently. In JavaScript, a string containing a lone surrogate is just a string with that code unit. When you write it to a file or output, it's just that code unit.

But wait - the error snippet shows `{"\uDC89": false}`. If the actual buffer contains the raw surrogate character, the snippet display would show it as the actual character (or as `\uDC89` if the display escapes it). The `^` position would be at the surrogate character.

Let me look at the snippet generation code:

```javascript
function getLine(buffer, lineStart, lineEnd, position, maxLineLength) {
  ...
  return {
    str: head + buffer.slice(lineStart, lineEnd).replace(/\t/g, '→') + tail,
    pos: position - lineStart + head.length // relative position
  };
}
```

The snippet just slices the buffer. If the buffer contains a raw surrogate character, it would be displayed as that character. In the error output, it's shown as `\uDC89` which might just be how the terminal displays the surrogate character.

OK so let me think about this differently. The error is "expected hexadecimal character" at position (1:8). The column is 8 (0-indexed position 7 from line start). 

If the buffer is: `{`, `"`, `\`, `u`, `D`, `C`, `8`, `9`, `"`, `:`, ...
Then position 7 (0-indexed) is `9`. And `fromHexCode(0x39)` returns -1 because the check is `c <= 0x38`.

So the dumper IS outputting `\uDC89` as a literal escape sequence (backslash, u, D, C, 8, 9). This means `isPrintable(0xDC89)` must be false, or the character is being handled differently.

Wait, let me re-read `escapeString`:

```javascript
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
```

For the lone surrogate 0xDC89:
- `codePointAt(string, 0)` → 0xDC89 (lone surrogate, not a pair)
- `ESCAPE_SEQUENCES[0xDC89]` → undefined
- `isPrintable(0xDC89)` → true (as we determined)
- So it outputs `string[0]` (the raw surrogate)

So the output contains the raw surrogate character, NOT `\uDC89` as text.

But then the loader shouldn't encounter a hex escape... unless the raw surrogate character, when read by the loader, triggers something.

Actually, wait. Let me look at the loader's `readDoubleQuotedScalar` more carefully:

```javascript
while ((ch = state.input.charCodeAt(state.position)) !== 0) {
    if (ch === 0x22/* " */) {
      captureSegment(state, captureStart, state.position, true);
      state.position++;
      return true;

    } else if (ch === 0x5C/* \ */) {
      captureSegment(state, captureStart, state.position, true);
      ch = state.input.charCodeAt(++state.position);

      if (is_EOL(ch)) {
        skipSeparationSpace(state, false, nodeIndent);
      } else if (ch < 256 && simpleEscapeCheck[ch]) {
        state.result += simpleEscapeMap[ch];
        state.position++;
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
      } else {
        throwError(state, 'unknown escape sequence');
      }

      captureStart = captureEnd = state.position;

    } else if (is_EOL(ch)) {
      ...
    } else {
      state.position++;
      captureEnd = state.position;
    }
}
```

So the loader only enters the hex escape path when it encounters a backslash (`0x5C`). If the buffer contains a raw surrogate character (not a backslash), it would just fall into the `else` branch and increment position.

So for the error to occur, the buffer MUST contain a backslash followed by `u` (or `x` or `U`). This means the dumper IS outputting `\uDC89` as text.

But we established that `isPrintable(0xDC89)` is true, so the dumper should output the raw character...

Unless I'm wrong about `isPrintable`. Let me double-check:
- 0xDC89 in decimal is 56457
- 0x000A1 = 161
- 0x00D7FF = 55295

Wait! 0x00D7FF = 55295. And 0xDC89 = 56457. So 0xDC89 > 0xD7FF!

Let me recalculate: 0xD7FF = 13*4096 + 7*256 + 15*16 + 15 = 53248 + 1792 + 240 + 15 = 55295. And 0xDC89 = 13*4096 + 12*256 + 8*16 + 9 = 53248 + 3072 + 128 + 9 = 56457.

So 0xDC89 (56457) > 0xD7FF (55295). Therefore `isPrintable(0xDC89)` is FALSE!

I made an arithmetic error earlier. Let me re-verify:
- 0xD7FF: D=13, 7=7, F=15, F=15 → 13*4096 + 7*256 + 15*16 + 15 = 53248 + 1792 + 240 + 15 = 55295
- 0xDC89: D=13, C=12, 8=8, 9=9 → 13*4096 + 12*256 + 8*16 + 9 = 53248 + 3072 + 128 + 9 = 56457

Yes, 0xDC89 > 0xD7FF. So `isPrintable(0xDC89)` is false.

Therefore, in `escapeString`:
- `isPrintable(0xDC89)` is false
- So it goes to the `else` branch: `result += escapeSeq || encodeHex(char)`
- `escapeSeq` is undefined
- `encodeHex(0xDC89)` → since 0xDC89 <= 0xFFFF, it produces `\uDC89`

So the dumper outputs `\uDC89` (backslash, u, D, C, 8, 9) in the YAML output.

Now the loader reads this:
- Encounters `\` (backslash)
- Next char is `u` → `escapedHexLen('u')` = 4
- Reads 4 hex characters: D, C, 8, 9
- For `9` (0x39): `fromHexCode(0x39)` checks `0x30 <= 0x39 && 0x39 <= 0x38` → 0x39 > 0x38, so it returns -1!
- Error: "expected hexadecimal character"

So the bug is in `fromHexCode`: it only accepts digits 0-8, not 9. The fix is to change `c <= 0x38` to `c <= 0x39`.

Let me verify: `0x38` is the character `8` (ASCII 56), and `0x39` is the character `9` (ASCII 57). The condition should be `c <= 0x39` to include `9`.

So the fix in `lib/loader.js` is:

```diff
-  if ((0x30/* 0 */ <= c) && (c <= 0x38/* 8 */)) {
+  if ((0x30/* 0 */ <= c) && (c <= 0x39/* 9 */)) {
```

This is a clear bug - the hex digit `9` is not being recognized as a valid hex character.

Let me write the unified diff:

```diff
--- a/lib/loader.js
+++ b/lib/loader.js
@@ -...
-  if ((0x30/* 0 */ <= c) && (c <= 0x38/* 8 */)) {
+  if ((0x30/* 0 */ <= c) && (c <= 0x39/* 9 */)) {
```

Let me find the exact line number. Looking at the `fromHexCode` function in the loader:

```javascript
function fromHexCode(c) {
  var lc;

  if ((0x30/* 0 */ <= c) && (c <= 0x38/* 8 */)) {
    return c - 0x30;
  }

  /*eslint-disable no-bitwise*/
  lc = c | 0x20;

  if ((0x61/* a */ <= lc) && (lc <= 0x66/* f */)) {
    return lc - 0x61 + 10;
  }

  return -1;
}
```

The fix is to change `0x38/* 8 */` to `0x39/* 9 */`.

Now let me format this as a proper unified diff with the file paths `a/lib/loader.js` and `b/lib/loader.js`.


## content



Looking at the error, the dumper outputs `\uDC89` as a hex escape for the lone surrogate character (since `isPrintable(0xDC89)` is false because 0xDC89 > 0xD7FF). When the loader reads this back, it encounters `\u` and tries to parse 4 hex digits: `D`, `C`, `8`, `9`. The `fromHexCode` function fails on `9` because it only accepts digits 0–8 (the condition is `c <= 0x38` which is the character `'8'`), not 9.

The bug is in `fromHexCode` in `lib/loader.js`: the upper bound for decimal hex digits is `0x38` (character `'8'`) instead of `0x39` (character `'9'`).

```diff
--- a/lib/loader.js
+++ b/lib/loader.js
@@ -1,1 +1,1 @@
-  if ((0x30/* 0 */ <= c) && (c <= 0x38/* 8 */)) {
+  if ((0x30/* 0 */ <= c) && (c <= 0x39/* 9 */)) {
```
