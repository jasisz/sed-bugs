# 12. With back-references, a match that starts later in the line is missed

*gnulib regex (the same source as glibc's), seen through GNU sed.
Status: reported by someone else on bug-gnulib, 2026-12-05; no fix.*

```
$ echo ab | gsed 's/\(\(a*\)\2b\)*\2/X/'
ab
```

The pattern looks worse than it is. Nothing matches at the start of the
line, but the single `b` at offset 1 does: one round of the outer
group, with `\(a*\)` matching nothing, `\2` matching that nothing again,
then `b`, then the final `\2`, nothing once more. So the answer should
be `aX`. sed finds no match. Yet when the same regex is used as an
address, which only asks whether the line matches, the answer is yes:

```
$ echo ab | gsed -n '/\(\(a*\)\2b\)*\2/p'
ab
```

And without the outer star, where the match at offset 1 is the same
one, `s` finds it:

```
$ echo ab | gsed 's/\(\(a*\)\2b\)\2/X/'
aX
```

## Why it happens

The intuition: gnulib's matcher works in two passes. The first is fast
and, when back-references are involved, a little too generous: it can
believe in a match that does not really exist, because it does not
track what each group contains. The second pass, which works out the
groups, is the one that knows. So when the second pass cannot confirm a
match that the first pass proposed at some starting position, the right
thing to do is to move on and try the next starting position. Instead,
the search gives up altogether and reports "no match".

In terms of the code: with back-references, the states that
`check_matching` logs allow more than the pattern does, and `set_regs`
decides. When `set_regs` finds no way for the longest candidate,
`re_search_internal` tries shorter ones from the same start (that much
was added by commit eff1848fd4 in April 2026, "regex: fix missed short
match with backrefs"). When none of them has a way, it returns
`REG_NOMATCH` for the whole search instead of going on to the next
start. Here there is indeed no match at offset 0, because zero rounds
of the outer group leave `\2` unset; the match at offset 1 is never
tried.

[`c/probe.c`](../c/probe.c), built against gnulib master (commit
0f073fdc1b, 2026-12-07), with the same pattern written as an extended
regular expression:

```
#12 ok       ((a*)\2b)\2    on "ab" with registers: (1,2)(1,2)(1,1)
#12 BUG      ((a*)\2b)*\2   on "ab" with registers: no match, expected (1,2)(1,2)(1,1)
#12 ok       ((a*)\2b)*\2   REG_NOSUB on "ab": match
```

## How old it is, and who is affected

This is the second of the two bugs in Chengsong Tan's report to
bug-gnulib of 2026-12-05, the one that also has
[#6](06-set-regs-endless-loop.md):
<https://lists.gnu.org/archive/html/bug-gnulib/2026-12/msg00023.html>.
That report says both reproduce identically in glibc 2.35. We ran it
only with gnulib's copy of the code, on macOS: GNU sed 4.10 and GNU
sed's git master (4.10.68-a179). It needs back-references and a caller
that asks for the groups.

## Why there is no fix here

The obvious repair is to go on to the next starting position when no
registers can be found, and it does fix the example above. We wrote
that patch and withdrew it, because it trades one wrong answer for
another kind. The second pass does not only fail when no match exists
at a position; it also sometimes fails to find the registers of a
match that *does* exist there (the rest of
[#9](09-backreference-unset-groups.md)). In those cases "go on to the
next start" turns an honest "no match" into a match further to the
right, which is not the leftmost one and looks perfectly plausible. In
our random tests the patch made far more answers wrong in that way than
it made right. A sound fix needs the second pass to be able to tell "no
match exists here" from "I did not find one", and today it cannot.

## Status

Reported by Chengsong Tan on bug-gnulib, 2026-12-05 (link above). Our
analysis has not been sent yet. No patch.

---
Commands on this page were run on macOS 27.0 (arm64) with `LC_ALL=C`;
`gsed` is GNU sed 4.10 from Homebrew. Back to the [index](../README.md).
