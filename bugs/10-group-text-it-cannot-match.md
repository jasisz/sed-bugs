# 10. A group reports text that the group cannot match

*gnulib regex (the same source as glibc's), seen through GNU sed.
Status: not yet reported; a fix exists but is not published here yet.*

```
$ echo bb | gsed -E 's/(b(a*)*)*/[\1]/'
[bb]
```

Group 1 is `(b(a*)*)`: one `b`, followed by any number of `a`s. Whatever
else is true, the text of group 1 has to be something that this piece
of the pattern can match, and `bb` is not: there is only one `b` in the
group. The whole pattern matches `bb` in two rounds of the outer star,
one `b` each, and by the usual rule a group in a repetition reports its
last round, so the answer should be `[b]`. That is what macOS sed
prints:

```
$ echo bb | /usr/bin/sed -E 's/(b(a*)*)*/[\1]/'
[b]
```

The same with `?` in place of the inner star, and for contrast a
version where the inner group cannot be empty, which comes out right:

```
$ echo bab | gsed -E 's/(b(a*)?)*/[\1]/'
[bab]
$ echo bab | gsed -E 's/(b(a)*)*/[\1]/'
[b]
```

## Why it happens

The intuition: while the matcher works out which group matched what, it
has a rule for optional groups that match the empty string. When such a
group closes empty but had matched something earlier, the matcher
prefers the earlier, non-empty result and restores it. The trouble is
that it restores a snapshot of *all* the groups, not just that one. If
an enclosing group has been opened since the snapshot was taken, its
new starting point is overwritten with the old one, and when it closes
it stretches from the start of an earlier round to the end of this one.

In terms of the code: `update_regs` in `regexec.c`. When an optional
group closes after matching the empty string and it has matched before,
all registers are copied back from `prev_idx_match`, the snapshot taken
at the last close that was not empty. On `bb`: the first round ends
with the snapshot holding group 1 = (0,1) and group 2 = (1,1). The
second round opens group 1 at offset 1; the inner group closes empty at
offset 2 and the snapshot comes back; group 1 starts at 0 again, and
closes as (0,2).

[`c/probe.c`](../c/probe.c), built against gnulib master (commit
0f073fdc1b, 2026-12-07); the registers are the whole match, then group
1, then group 2:

```
#10 BUG      (b(a*)*)*      on "bb" with registers: (0,2)(0,2)(1,1), expected (0,2)(1,2)(2,2)
#10 BUG      (b(a*)?)*      on "bab" with registers: (0,3)(0,3)(1,2), expected (0,3)(2,3)(3,3)
```

## How old it is, and who is affected

We did not find when it began or any earlier report. A relative has
been open since March 2004:
[glibc bug 52](https://sourceware.org/bugzilla/show_bug.cgi?id=52),
"Repeated and nested subexpressions", where an inner group keeps text
from an earlier round of the outer one. That is a different defect (the
text there is at least something the group can match), and it is not
addressed here.

We ran it only with gnulib's copy of the regex code, on macOS: GNU sed
4.10 and GNU sed's git master (4.10.68-a179). glibc's regex is the same
source, so it is very likely affected; nothing here was run on glibc,
and `cc c/probe.c && ./a.out` checks. The whole match is always right;
only callers that read the groups of a repeated group with an optional
part inside see anything.

It was found by a checker written to test the fix for
[#6](06-set-regs-endless-loop.md) ([`c/check6.py`](../c/check6.py)),
which verifies that the text of every group is something the group's
own pattern matches. It complained about answers that had nothing to do
with #6.

## Status

Not yet reported. A fix has been written: the snapshot is put back only
if the groups that are open around it were open, from the same place,
when it was taken. It sits on top of the fix for
[#14](14-empty-round-registers.md) and belongs with the one for
[#9](09-backreference-unset-groups.md), which is still being worked on,
so it is not included here yet.

---
Commands on this page were run on macOS 27.0 (arm64) with `LC_ALL=C`;
`gsed` is GNU sed 4.10 from Homebrew. Back to the [index](../README.md).
