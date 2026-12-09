# 7. `$` and `^` hold next to a newline in the middle of a match

*gnulib regex (the same source as glibc's), seen through GNU sed.
Status: raised on bug-gnulib in 2021 and left open; not yet reported by
us; a fix exists.*

In sed, `N` appends the next input line to the pattern space, so the
text being matched is `a`, a newline, `b`. Without the `M` flag, `$`
means the end of that whole buffer and nothing else, and GNU sed agrees:

```
$ printf 'a\nb\n' | gsed -E 'N;s/a$/X/'
a
b
```

No match, which is right: the `a` is not at the end of the buffer. Now
make the pattern longer by one character:

```
$ printf 'a\nb\n' | gsed -E 'N;s/a$./X/'
Xb
```

This time `a$` matched, and the `.` after it went on to swallow the
newline. A pattern cannot match where its own beginning does not, so
one of the two answers has to be wrong, and it is the second. The same
happens with `^` after a character that consumes the newline:

```
$ printf 'a\nb\n' | gsed -E 'N;s/.^b/X/'
aX
```

The macOS sed finds no match in either case and leaves the two lines
alone:

```
$ printf 'a\nb\n' | /usr/bin/sed -E 'N;s/a$./X/'
a
b
$ printf 'a\nb\n' | /usr/bin/sed -E 'N;s/.^b/X/'
a
b
```

## Why it happens

The intuition: the matcher asks "is this the end of a line?" in two
different places, and the two places do not agree on what a newline
means. At the two ends of a match it asks properly, and takes into
account whether the caller wants newlines to count as line ends (in
sed: the `M` flag). In the middle of a match it uses precomputed
tables, and those tables were built on the assumption that a newline
is always a line end. So an anchor at the very end of the pattern
behaves, and an anchor with something after it does not.

In terms of the code: POSIX `regcomp` treats a newline as an ordinary
character unless `REG_NEWLINE` is given; in the GNU interface this is
the `newline_anchor` field. Where a match may begin or end, the
context comes from `re_string_context_at`, which honours
`newline_anchor`. The transition tables do not:
`group_nodes_into_DFAstates` lets a node with a "next is newline"
constraint accept the newline character, and `build_trtable` sends the
newline to the states for a newline context, both regardless of the
setting.

[`c/probe.c`](../c/probe.c), built against gnulib master (commit
0f073fdc1b, 2026-12-07), shows it with plain `regcomp` (flag
`REG_EXTENDED`, no `REG_NEWLINE`) and `regexec`:

```
#7  ok       a$             on "a\nb": no match
#7  BUG      a$\n           on "a\nb": match [0,2), expected no match
#7  BUG      a$.            on "a\nb": match [0,2), expected no match
#7  BUG      \n^b           on "a\nb": match [1,3), expected no match
#7  BUG      .^b            on "a\nb": match [1,3), expected no match
```

## How old it is, and who is affected

The same behaviour was raised on bug-gnulib in July 2021, for gawk,
where `/.^/` matched a newline:
<https://lists.gnu.org/archive/html/bug-gnulib/2021-07/msg00026.html>
("possible bug in regex and dfa"). That thread did not settle whether
it is a bug and ended without a patch. Our case for calling it one is
the pair of commands at the top: `a$.` matches where `a$` cannot.

We ran it only with gnulib's copy of the regex code, on macOS: GNU sed
4.10 and GNU sed's git master (4.10.68-a179). glibc's regex is the same
source, so it is very likely affected; nothing here was run on glibc,
and `cc c/probe.c && ./a.out` checks. It concerns callers that match
text with newlines in it without asking for `REG_NEWLINE`: sed scripts
that build a multi-line pattern space with `N`, `G` or `-z`, and
programs that run `regexec` over a whole buffer. A pattern with `$` or
`^` in the middle is rare when written by hand, which is probably why
this has survived.

It was found by the differential fuzzer of
[sedes](https://github.com/jasisz/sedes).

## The fix

The two table-building functions ask a new bit that records which
setting the tables were built for, and `regexec` and `re_search` throw
the cached tables away when the caller's `newline_anchor` differs from
it; that last part is needed because the GNU interface lets a caller
change the field after compiling, and sed does. Nothing changes for
callers that do want newlines to be line ends. The patch, with tests
for gnulib's `tests/test-regex.c`, is
[`patches/gnulib/regex/0001-regex-without-newline_anchor-and-do-not-match-at-a-n.patch`](../patches/gnulib/regex/0001-regex-without-newline_anchor-and-do-not-match-at-a-n.patch).
With it, all five probe lines above say `ok`. gawk takes some answers
from gnulib's other matcher, `dfa.c`, which this patch does not touch.

The fix was also checked on random patterns, extended and basic, with
and without `REG_NEWLINE`, in the C and a UTF-8 locale, against a
reference matcher built on Python's `re` ([`c/gen7.py`](../c/gen7.py),
[`c/rx7.c`](../c/rx7.c), [`c/oracle7.py`](../c/oracle7.py); see
[`c/README.md`](../c/README.md) for how the C files were built). A small
run made again for this page:

```
python3 c/gen7.py 2000 11 > c7
./rx7-master < c7 > o7-master
./rx7-7 < c7 > o7-7
python3 c/oracle7.py c7 o7-master o7-7
```
```
o7-master: answered 2000, wrong with registers 15, wrong with REG_NOSUB 23, timeout 0, regcomp error 0
o7-7: answered 2000, wrong with registers 0, wrong with REG_NOSUB 0, timeout 0, regcomp error 0
the two differ on 26: reference agrees with the first on 0, with the second on 26, with neither on 0
```

`rx7-master` is linked with the regex of gnulib master, `rx7-7` with the
patched one. In the larger runs made while the fix was written (120000
patterns) the patch changed 1105 answers, 1096 of them from wrong to
right and none from right to wrong; the other nine stayed wrong because
of [#3](03-anchor-in-repeated-group.md).

## Status

Raised on bug-gnulib in 2021 (link above), no patch there. Not yet
reported by us.

---
Commands on this page were run on macOS 27.0 (arm64) with `LC_ALL=C`;
`gsed` is GNU sed 4.10 from Homebrew. Back to the [index](../README.md).
