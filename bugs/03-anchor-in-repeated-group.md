# 3. An anchor inside a repeated group is checked only the first time round

*gnulib regex (the same source as glibc's), seen through GNU sed and GNU
grep. Status: open in glibc's bugzilla since 2010; reported to bug-gnulib
with the cause on 2026-12-09; a fix exists.*

Asking for "one or two" of something should never match less than asking
for exactly one. Here it does: a pattern that matches with `{1}` stops
matching when the count is relaxed to `{1,2}`.

```
$ echo bb | gsed -E 's/(^b){1}/X/'
Xb
$ echo bb | gsed -E 's/(^b){1,2}/X/'
bb
```

`(^b)` matches the `b` at the start of the line, once. It cannot match
twice, because the second `b` is not at the start of the line. So
`(^b){1,2}` should match exactly what `(^b){1}` matches, and sed should
print `Xb` both times. The second command finds no match at all.

The same happens with `+`, and with the word anchors `\<` and `\b`:

```
$ echo bb | gsed 's/\(\<b\)\{1\}/X/'
Xb
$ echo bb | gsed 's/\(\<b\)\{1,2\}/X/'
bb
$ echo bb | gsed -E 's/(\<b)+/X/'
bb
$ echo bb | gsed -E 's/(\bb){1,2}/X/'
X
```

The last line is wrong in the other direction. There is no word
boundary between the two `b`s, so `\bb` can match only the first one and
the result should be `Xb`; instead both were replaced.

Stranger still, the answer depends on whether the caller wants to know
*where* the match is or only *whether* there is one. A sed address only
asks whether, and `s` asks where, so the two disagree about the same
regex on the same line:

```
$ echo bb | gsed -n -E '/(^b){1,2}/p'
bb
$ echo bb | gsed -E 's/(^b){1,2}/X/'
bb
```

The address says the line matches (it is printed); `s` finds nothing to
replace. GNU grep 3.12 shows the same split: it counts the line as
matching, and then has no match to print.

```
$ echo bb | ggrep -cE '(^b){1,2}'
1
$ echo bb | ggrep -oE '(^b){1,2}'
$ echo bb | ggrep -oE '(^b){1}'
b
```

## Why it happens

The intuition first. The matcher does not have a notion of "repeat this
group up to twice". When it compiles `(^b){1,2}` it makes a second copy
of the group and treats the pattern as `(^b)(^b)?`. The bug is that the
anchor in the copy is never checked. The matcher therefore believes
that `bb` is two rounds of `^b`, which is false. What happens next
depends on who is asking. If only a yes or no is wanted, the answer is
"yes" (right here, by luck; with `\b` it can be a plain false "yes").
If the positions of the groups are wanted, a second pass retraces the
match, finds no way to make the two-round match hold together, and
gives up with "no match" instead of falling back to the one-round
match that does exist.

In terms of the code: `parse_dup_op` in `regcomp.c` expands `X{1,2}`,
`X{2}` and `X+` by copying the subtree with `duplicate_tree`, which
sets a flag called `duplicated` on every copied token. That flag exists
so that `free_token` frees a bracket expression only once. Later,
`calc_eclosure_iter` reads the same flag as if it meant "this node was
made by `duplicate_node`" (a different kind of copy), and for an anchor
followed by such a node it skips `duplicate_node_closure`, the step
that hands the anchor's constraint on to the nodes after it. In the
second and later copies of the group the anchor is therefore not part
of the states that the forward pass builds. Afterwards either
`set_regs` finds no path for the match it was given and `regexec`
returns `REG_NOMATCH`, or the false match is returned as it is.

[`c/probe.c`](../c/probe.c), built against gnulib master (commit
0f073fdc1b, 2026-12-07), shows both kinds of wrong answer, and the
disagreement between the two ways of asking:

```
#3  BUG      (^b){1,2}      on "bb": no match, expected [0,1)
#3  ok       (\<b){1}       on "bb": match [0,1)
#3  BUG      (\<b){1,2}     on "bb": no match, expected [0,1)
#3  ok       (\<b){1,2}     REG_NOSUB on "bb": match
#3  BUG      (\<b)+         on "bb": no match, expected [0,1)
#3  BUG      (\<b*){2}      on "bb": no match, expected [0,2)
#3  BUG      (\bb){1,2}     on "bb": match [0,2), expected [0,1)
#3  BUG      (.*\band){2}   on "hand and band": match [0,13), expected no match
#3  BUG      ([0-9]+([^0-9]+|$)){2} REG_NOSUB on "xxx 888": match, expected no match
#3  ok       ([0-9]+([^0-9]+|$)){2} on "xxx 888": no match
```

## How old it is, and who is affected

The last three lines of that output are the test cases of two reports
that are still open in glibc's bugzilla:

- [glibc bug 11783](https://sourceware.org/bugzilla/show_bug.cgi?id=11783),
  "Wrong result with RE_NO_SUB, $ and {n}", filed in July 2010;
- [glibc bug 26653](https://sourceware.org/bugzilla/show_bug.cgi?id=26653),
  "regex mishandles \b inside interval expressions", filed in September
  2020.

Both are this bug, seen from two sides; neither names the cause. So it
has been on record for more than sixteen years.

We ran it only with gnulib's copy of the regex code, which is what GNU
sed and GNU grep use on macOS. glibc's `posix/regcomp.c` is the same
source, and the two bugzilla entries were filed against glibc, so glibc
is very likely affected; nothing here was run on glibc, and
`cc c/probe.c && ./a.out` on a glibc system tells in a second.
Everything that calls `regcomp`/`regexec` from that code is in reach:
sed, grep, and any program that uses the C library's regex. It takes a
group that contains `^`, `$`, `\<`, `\>`, `\b` or `\B` and is repeated
with an interval or `+`.

## The fix

The fix is about eight lines: tell the nodes that `duplicate_node` made
by their entry in `org_indices` (now -1 for every other node) instead of
by the flag, in `calc_eclosure_iter` and `search_duplicated_node`. The
patch, with tests for gnulib's `tests/test-regex.c`, is
[`patches/gnulib/regex/0001-regex-check-an-anchor-in-every-copy-of-a-repeated-su.patch`](../patches/gnulib/regex/0001-regex-check-an-anchor-in-every-copy-of-a-repeated-su.patch).
With it, all ten probe lines above say `ok`.

The fix was also checked on random patterns, with Python's `re` used
only as the judge of whether a match exists at all
([`c/rxgen.py`](../c/rxgen.py), [`c/rxdiff.c`](../c/rxdiff.c),
[`c/rxoracle.py`](../c/rxoracle.py); see [`c/README.md`](../c/README.md)
for how the C files were built). A small run made again for this page:

```
python3 c/rxgen.py 2000 1 > c3
./rxdiff-master < c3 > o3-master
./rxdiff-3 < c3 > o3-3
python3 c/rxoracle.py c3 o3-master
python3 c/rxoracle.py c3 o3-3
```
```
o3-master cases 1718 wrong with registers 2 wrong with REG_NOSUB 4
o3-3 cases 1718 wrong with registers 0 wrong with REG_NOSUB 0
```

`rxdiff-master` is linked with the regex of gnulib master, `rxdiff-3`
with the patched one. The larger run made while the fix was written,
40000 patterns, had 69 wrong answers before and none after.

## Status

Known upstream as glibc bugs 11783 (2010) and 26653 (2020), both open.
Reported to bug-gnulib, 2026-12-09, with the cause and the offer of the
patch.

---
Commands on this page were run on macOS 27.0 (arm64) with `LC_ALL=C`;
`gsed` is GNU sed 4.10 and `ggrep` is GNU grep 3.12, both from Homebrew.
Back to the [index](../README.md).
