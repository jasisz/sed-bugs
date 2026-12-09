# 14. A round of a repetition that matched nothing leaves its mark on the groups

*gnulib regex (the same source as glibc's); visible only from C.
Status: not yet reported; a fix exists.*

This is the smallest of the lot, and sed cannot show it, because sed
prints a group that is unset and a group that is empty in the same way:
as nothing. It shows in the registers that `regexec` hands back to a C
program. [`c/probe.c`](../c/probe.c), built against gnulib master
(commit 0f073fdc1b, 2026-12-07), prints them as the whole match
followed by each group, with (-1,-1) for a group that took no part:

```
#14 BUG      ((x*)|a)*      on "a" with registers: (0,1)(0,1)(0,0), expected (0,1)(0,1)(-1,-1)
```

The pattern is a repeated choice between `(x*)` and `a`, and the text is
`a`. The match is one round, in which the second alternative matched
`a`. Group 2, the `(x*)`, played no part in that round, so it should be
unset. Instead it is reported as an empty match at offset 0.

## Why it happens

The intuition: there is more than one way to read `a` as a match of
`((x*)|a)*`. One is a single round that takes `a`. Another is a first
round in which `x*` matches nothing, followed by a second round that
takes `a`. The matcher, when it retraces the match to fill in the
groups, takes the first way it finds, and that can be the second
reading. A round that matches nothing is not really part of the match,
since a repetition is supposed to stop rather than go round on nothing,
but the group that was set during that round keeps its value.

In terms of the code: `set_regs` takes the first way through the pruned
states, and that way can contain a round that matches the empty string
followed by another round. `update_regs` already handles the opposite
order: an empty round that comes *after* a round with text is dropped,
by restoring an earlier snapshot of the registers (the same mechanism
that goes wrong in [#10](10-group-text-it-cannot-match.md)). Nothing
handles an empty round that comes first.

## How old it is, and who is affected

We did not find when it began or any earlier report. We ran it only
with gnulib's copy of the regex code, on macOS; glibc's regex is the
same source, so it is very likely affected, nothing here was run on
glibc, and `cc c/probe.c && ./a.out` checks. Only a C program that
distinguishes an unset group from an empty one can notice. macOS's libc
gives the expected registers.

It came to light while fixing [#9](09-backreference-unset-groups.md):
the first version of that fix made a few answers worse, and every one
of them was this. It matters mostly for that reason. The fixes for #9
and #10 make the matcher walk through empty rounds more often, and
without this fix each of them turns a few right answers into wrong
ones.

## The fix

When a group opens for a new round immediately after a round in which
it matched the empty string at the same place, the groups inside it
that are empty and at that place are unset: those are what the empty
round set. A group that holds text is from an earlier round and is left
alone. The patch, with tests for gnulib's `tests/test-regex.c`, is
[`patches/gnulib/regex/0001-regex-forget-an-empty-round-of-a-repetition-when-ano.patch`](../patches/gnulib/regex/0001-regex-forget-an-empty-round-of-a-repetition-when-ano.patch).
With it, the probe line above says `ok`. Its commit message describes
the limits: it does not count rounds, so in a few cases it unsets an
empty group from a round that an interval such as `{2,3}` strictly
needed.

The fix was also checked on random patterns of this shape, repeated
groups holding groups that can be empty ([`c/gen10.py`](../c/gen10.py),
[`c/rx6.c`](../c/rx6.c), [`c/check9s.py`](../c/check9s.py); see
[`c/README.md`](../c/README.md) for how the C files were built). The
checker tries every way the pattern can match and asks whether the
registers are those of one of them. A small run made again for this
page:

```
python3 c/gen10.py 2000 31 > c10
./rx6-master < c10 > o10-master
./rx6-14 < c10 > o10-14
python3 c/check9s.py c10 o10-14 o10-master 0
```
```
c10: cases 2000, skipped 22, same 1964, differ 14, fixed 13, broke 0, both_explained 1, neither 0, stock_timeout_now_answer 0, timeout_only_here 0
  here  answered 1961, timeout 17, unexplained 16, match_without_way 0, miss 0, not_leftmost_longest 0, nosub_differs 0
  stock answered 1961, timeout 17, unexplained 29, match_without_way 0, miss 0, not_leftmost_longest 0, nosub_differs 0
```

(The output goes on with a breakdown of the same numbers.) `rx6-master`
is linked with the regex of gnulib master ("stock"), `rx6-14` with the
patched one ("here"). Of the 14 answers that the patch changes, 13 go
from registers that no way of matching gives to registers that one
does, and none goes the other way. In the
larger runs made while the fix was written (60000 patterns) 449 answers
changed, 370 of them fixed and none broken.

## Status

Not yet reported.

---
The probe output on this page is from macOS 27.0 (arm64).
Back to the [index](../README.md).
