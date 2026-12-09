# 4. An empty match is reported to the right of where it is

*gnulib regex (the same source as glibc's), seen through GNU sed.
Status: reported to bug-gnulib, 2026-12-09; a fix exists.*

A simple pattern, no groups, no back-references, and sed puts the
replacement in a place where the pattern does not match:

```
$ echo 'a- b' | gsed 's/ *\B/X/'
a- Xb
```

`\B` means "not at the edge of a word". The pattern asks for any number
of spaces followed by such a place. Reading `a- b` from the left, the
first place where that works is between the `-` and the space: zero
spaces, and neither neighbour is a word character, so `\B` holds. The
right answer is therefore `a-X b`. What sed prints instead has the `X`
between the space and the `b`. That spot is the edge of the word `b`,
exactly where `\B` does *not* hold, and where the pattern could not
match on its own:

```
$ echo ' b' | gsed 's/ \B/X/'
 b
```

With the `g` flag the misplaced match becomes an extra one:

```
$ echo 'bb cc' | gsed 's/b*\B/X/g'
XbX cXc
```

The expected output is `Xb cXc`. The second `X`, between `bb` and the
space, sits at a word boundary.

## Why it happens

The intuition: when the matcher fails to find a match starting at some
position, it has usually learned something that lets it skip ahead. If
the pattern begins with `b*` and the text has three `b`s here, there is
no point in trying again from the second and third `b`. So the matcher
keeps a count of how many characters it may skip. That is a sound
optimisation for a *failed* attempt. The bug is that in one case the
attempt did not fail: it found an empty match right at the start. The
match is kept, but the skip count is applied anyway, and the match is
reported that many characters further right.

In terms of the code: in `regexec.c`, `check_matching` tells its caller
through `*p_match_first` how far the next attempt may skip, namely past
the characters on which the initial state came back to itself
(`next_start_idx`). The loop over the input clears `p_match_first` as
soon as it finds a match (the comment says "We found a match, do not
modify match_first below"). The code *before* the loop, which notes
that the initial state itself accepts the empty string, does not. If
that empty match stays the only one, `next_start_idx` is still added to
the caller's `match_first`, and `re_search_internal` reports the match
that far to the right. It needs an anchor after the star (`\B`, `\>`,
`$`): without one, the state that came back to itself accepts again
inside the loop, and the count is dropped as it should be. A group
around the star hides the bug too, because the group's nodes make the
state after the space differ from the initial one, so nothing is
counted:

```
$ echo 'a- b' | gsed 's/\( *\)\B/X/'
a-X b
```

[`c/probe.c`](../c/probe.c), built against gnulib master (commit
0f073fdc1b, 2026-12-07), shows it without sed, through `regexec` and
through `re_search` with a start offset:

```
#4  BUG       *\B           on "a- b": match [3,3), expected [2,2)
#4  BUG      b*\B           on "bb cc" from offset 1: [2,2), expected [1,1): 2 is a word boundary
```

## How old it is, and who is affected

We did not find when it began. The skip-ahead count has been in
`regexec.c` for as long as gnulib has had the file (2005), and we found
no earlier report of this in glibc's bugzilla or on the GNU lists, so
as far as we can tell it is new to the record. GNU sed 4.10 and GNU
sed's git master (4.10.68-a179) both show it.

We ran it only with gnulib's copy of the regex code, on macOS. glibc's
`posix/regexec.c` has the same code, so glibc is very likely affected;
nothing here was run on glibc, and `cc c/probe.c && ./a.out` checks.
The pattern has to be able to match the empty string and end in an
anchor after a star, which is not exotic: "optional spaces up to a
boundary" is a thing people write. A caller that only asks whether a
line matches gets the right answer; one that uses the position (sed's
`s`, anything that replaces or extracts) gets the wrong place.

It was found by the differential fuzzer of
[sedes](https://github.com/jasisz/sedes).

## The fix

Three lines: clear `p_match_first` in that branch too. The patch, with
tests for gnulib's `tests/test-regex.c`, is
[`patches/gnulib/regex/0001-regex-report-an-empty-match-where-it-was-found.patch`](../patches/gnulib/regex/0001-regex-report-an-empty-match-where-it-was-found.patch).
With it, both probe lines above say `ok`.

The fix was also checked on random patterns of this shape (a starred
item, an anchor, searched from various offsets) against a reference
matcher built on Python's `re` ([`c/gen4.py`](../c/gen4.py),
[`c/rx7.c`](../c/rx7.c), [`c/oracle7.py`](../c/oracle7.py); see
[`c/README.md`](../c/README.md) for how the C files were built). A small
run made again for this page:

```
python3 c/gen4.py 2000 1 > c4
./rx7-master < c4 > o4-master
./rx7-4 < c4 > o4-4
python3 c/oracle7.py c4 o4-master o4-4
```
```
o4-master: answered 2000, wrong with registers 3, wrong with REG_NOSUB 0, timeout 0, regcomp error 0
o4-4: answered 2000, wrong with registers 0, wrong with REG_NOSUB 0, timeout 0, regcomp error 0
the two differ on 3: reference agrees with the first on 0, with the second on 3, with neither on 0
```

`rx7-master` is linked with the regex of gnulib master, `rx7-4` with the
patched one. The larger run made while the fix was written, 20000
patterns, had 83 wrong answers before and none after.

## Status

Reported to bug-gnulib, 2026-12-09, with the cause and the offer of the
patch.

---
Commands on this page were run on macOS 27.0 (arm64) with `LC_ALL=C`;
`gsed` is GNU sed 4.10 from Homebrew. Back to the [index](../README.md).
