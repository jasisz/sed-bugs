# 13. `()(\1\1)+` overflows the stack

*gnulib regex (the same source as glibc's), seen through GNU sed and GNU
grep. Status: known upstream as glibc bug 18037 (2015); not yet reported
by us; a fix exists.*

```
$ gsed -E 's/()(\1\1)+/X/' <<< ''; echo "exit status $?"
/bin/bash: line 1: 61151 Segmentation fault: 11  gsed -E 's/()(\1\1)+/X/' <<< ''
exit status 139
```

The input is an empty line, and the input does not matter: the pattern
alone is enough. An empty group, two back-references to it, and a `+`
around them send the matcher into a recursion that has no end, and the
process dies when the stack runs out. It does not need `s`; an address
does it too, and so does GNU grep 3.12, which at least catches the
overflow and says what happened:

```
$ ggrep -E '()(\1\1)+' <<< ''; echo "exit status $?"
ggrep: stack overflow
exit status 2
```

Without the `+` the same pattern is harmless:

```
$ echo | gsed -E 's/()(\1\1)/X/'
X
```

## Why it happens

The intuition: a back-reference to an empty group matches the empty
string, so the matcher can "pass" it without moving forward in the
text. Two functions in the matcher follow such a back-reference to
whatever comes next, at the same position, by calling themselves. Each
has a guard against the obvious trap of coming straight back to the
back-reference it started from. Neither is guarded against *two* empty
back-references in a loop, which simply take turns: from the first to
the second, from the second to the first, each call one level deeper.

In terms of the code, in `regexec.c`: `sift_states_bkref` calls
`sift_states_backward`, which calls `update_cur_sifted_state`, which
calls `sift_states_bkref` again. It skips only the back-reference node
that the sifting context came from; the comment says "Avoid infinite
loop for the REs like "()\1+"". And `check_dst_limits_calc_pos_1` does
not recurse when the destination is the node it came from (its comment
names `()\1*\1*`); with two back-references it goes from one to the
other and back.

[`c/probe.c`](../c/probe.c), built against gnulib master (commit
0f073fdc1b, 2026-12-07), runs it in a child process:

```
#13 ok       ()(\1\1)       on "" with registers: (0,0)(0,0)(0,0)
#13 BUG      ()(\1\1)+      on "" with registers: crashed (signal 11), expected (0,0)(0,0)(0,0)
```

## How old it is, and who is affected

It is [glibc bug 18037](https://sourceware.org/bugzilla/show_bug.cgi?id=18037),
"infinite recursion (stack overflow) in regexec.c
(sift_states_bkref->sift_states_backward->update_cur_sifted_state)",
filed in February 2015 and still open. That report uses the pattern
`()\1++`, which crashes GNU sed 4.10 here in the same way. So it is at
least eleven years old.

We ran it only with gnulib's copy of the regex code, on macOS: GNU sed
4.10, GNU sed's git master (4.10.68-a179) and GNU grep 3.12. The
bugzilla entry is against glibc itself; nothing here was run on glibc,
and `cc c/probe.c && ./a.out` checks. Anything that hands a pattern
from outside to `regcomp`/`regexec` can be made to crash with it, but
only by whoever chooses the pattern; no input text triggers it under an
ordinary pattern.

We came to it from the other side: while testing the fix for
[#9](09-backreference-unset-groups.md) with random patterns that have
back-references, some cases that had been counted as timeouts turned
out to be crashes.

## The fix

Both recursions now stop when they meet something they are already in
the middle of. `sift_states_bkref` skips a cache entry that is already
among the limits of the sifting context, which is the case exactly
while a caller is sifting for it. `check_dst_limits_calc_pos_1` is
handed the chain of entries that the recursion is following and does
not follow one that is already in it; going round again could not find
anything the first round did not. The patch, with tests for gnulib's
`tests/test-regex.c`, is
[`patches/gnulib/regex/0001-regex-do-not-recurse-without-end-over-empty-back-ref.patch`](../patches/gnulib/regex/0001-regex-do-not-recurse-without-end-over-empty-back-ref.patch).
With it, the second probe line says `ok`.

The fix was also checked on random patterns with back-references
([`c/gen9.py`](../c/gen9.py), [`c/rx6.c`](../c/rx6.c),
[`c/cmp6.py`](../c/cmp6.py); see [`c/README.md`](../c/README.md) for how
the C files were built). A small run made again for this page:

```
python3 c/gen9.py 2000 21 ref > c9
./rx6-master < c9 > o9-master
./rx6-13 < c9 > o9-13
python3 c/cmp6.py o9-master o9-13
```
```
o9-master vs o9-13: 2000 cases, same answer 1972, different answer 0, timeout only in the first 25, only in the second 0, in both 3
```

`rx6-master` is linked with the regex of gnulib master, `rx6-13` with
the patched one; a "timeout" is a case that gave no answer in two
seconds, whether it crashed or hung. So 25 of 2000 random patterns that
gave no answer before now give one, and no answer that came back before
is different. In the larger run made while the fix was written (100000
patterns) the count was 1278, again with no other answer changed.

## Status

Known upstream: glibc bug 18037 (2015), open. Not yet reported to
bug-gnulib by us.

---
Commands on this page were run on macOS 27.0 (arm64) with `LC_ALL=C`;
`gsed` is GNU sed 4.10 and `ggrep` is GNU grep 3.12, both from Homebrew.
The number before `Segmentation fault` is a process id and will differ;
exit status 139 is 128 + 11, SIGSEGV. Back to the [index](../README.md).
