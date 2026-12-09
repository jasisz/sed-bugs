# 9. With a back-reference in the pattern, groups come back empty, and `(.*)*\1` crashes sed

*gnulib regex (the same source as glibc's), seen through GNU sed.
Status: not yet reported; a fix exists but is not published here yet.*

The shortest way to see it is a crash. This is GNU sed 4.10, and the
whole input is two letters:

```
$ gsed -E 's/(.*)*\1/[\1]/' <<< ab; echo "exit status $?"
/bin/bash: line 1: 61143 Bus error: 10           gsed -E 's/(.*)*\1/[\1]/' <<< ab
exit status 138
```

The crash is the loud form of a quieter problem: when a pattern
contains a back-reference, the matcher can report the right overall
match and the wrong contents for the groups. Compare these two
commands, which differ only in the `\2` at the end of the pattern:

```
$ echo bcc | gsed -E 's/(a*|b)*(c)/[\1][\2]/'
[b][c]c
$ echo bcc | gsed -E 's/(a*|b)*(c)\2/[\1][\2]/'
[][]
```

In the first, group 1 is `b` and group 2 is `c`, as they should be. In
the second the pattern goes on to match a second `c` through `\2`, so
the result should be `[b][c]`. The whole match is indeed found (all of
`bcc` was replaced), but both groups come out empty, even though the
match could only have succeeded by knowing that group 2 was `c`.

## Why it happens

The intuition: gnulib's matcher works in two passes. A fast first pass
finds out *that* there is a match and where it ends. A second pass
then retraces it to find out which group matched what. The second pass
has a rule for not going in circles, and when a back-reference is in
the pattern, that rule stops it too early: it declares itself done at
the very start of the string and hands back the groups in whatever
state they were in.

In terms of the code: the second pass is `set_regs` in `regexec.c`.
When the pattern has a back-reference it walks with a "fail stack" of
alternatives that it can go back to. Since commit 70b673eb76
(February 2021, "regex: fix longstanding backref match bug", the fix
for [glibc bug 11053](https://sourceware.org/bugzilla/show_bug.cgi?id=11053);
narrowed to the walk with a fail stack by 0b4fa3dada in May 2021),
the walk treats "I have been at this node before, at this position in
the string" like the end of the match: it goes back to an alternative
only if some group is open at that moment, and otherwise returns
success with the registers as they are. In `(a*|b)*(c)\2` on `bcc`,
the first round of `(a*|b)*` can match nothing, through `a*`. The walk
takes that round first, comes back to the repetition without having
consumed anything, no group is open, and it stops there, at position 0.

[`c/probe.c`](../c/probe.c) prints the registers as `regexec` returns
them: the whole match first, then each group, as (start,end), with
(-1,-1) for a group that is unset. Built against gnulib master (commit
0f073fdc1b, 2026-12-07):

```
#9  ok       (a*|b)*(c)     on "bcc" with registers: (0,2)(0,1)(1,2)
#9  BUG      (a*|b)*(c)\2   on "bcc" with registers: (0,3)(0,0)(-1,-1), expected (0,3)(0,1)(1,2)
#9  BUG      (a*)*(b)\2     on "bb" with registers: (0,2)(0,0)(-1,-1), expected (0,2)(0,0)(0,1)
#9  BUG      (a?)*\1        on "ab" with registers: (0,1)(0,1), expected (0,1)(1,1)
#9  BUG      (.*)*\1        on "ab" with registers: (0,2)(0,-1), expected (0,2)(2,2)
```

There are three flavours here. In the second and third lines a group
that the match used is reported as unset. In the fourth the registers
contradict the match: if group 1 were `a`, then `\1` would need a
second `a`, and there is none. The last line is the one behind the
crash: group 1 has a start and no end. A caller is entitled to expect
that a group is either unset or a proper range; sed takes the
registers as they come, and a group that begins at 0 and ends at -1 is
more than it can survive.

## How old it is, and who is affected

The early stop came in with the two commits of 2021 named above, so
this form of the problem is about five years old. GNU sed 4.10 and GNU
sed's git master (4.10.68-a179) both crash on the first command. We ran
it only with gnulib's copy of the code, on macOS; glibc's
`posix/regexec.c` is the same source (bug 11053 is marked fixed
there), so it is very likely affected, and `cc c/probe.c && ./a.out`
checks.

It takes a pattern with a back-reference *and*, before it, a repetition
whose body can match the empty string (`(a*)*`, `(a*|b)*`, `(.*)*`).
Such patterns are unusual, though a program that assembles regular
expressions from pieces can arrive at one without anybody writing it
by hand. A program that only asks whether there is a match is not
affected; one that reads the groups is. macOS's own sed does not accept
back-references in an extended regular expression at all, so the
comparison that found most of the other bugs says nothing here.

This one was not found by the fuzzer but by reading `set_regs` while
working out [#6](06-set-regs-endless-loop.md), which lives in the same
function. The crashing pattern turned up later, when a benchmark script
printed nothing.

## Status

Not yet reported. A fix has been written; it builds on the fixes for
[#14](14-empty-round-registers.md) and [#10](10-group-text-it-cannot-match.md)
and is still being worked on, so it is not included here yet. Even with
it, some patterns with back-references still get no registers where a
match exists ([#12](12-later-match-missed.md) is a neighbour): the two
passes of the matcher do not fully agree about back-references, and
that needs more than a patch to one function.

---
Commands on this page were run on macOS 27.0 (arm64) with `LC_ALL=C`;
`gsed` is GNU sed 4.10 from Homebrew. The number before `Bus error` is a
process id and will differ; exit status 138 is 128 + 10, the number of
SIGBUS on macOS. Back to the [index](../README.md).
