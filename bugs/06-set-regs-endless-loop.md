# 6. `s/((a*|b)*)*/X/` never returns, on one byte of input

*gnulib regex (the same source as glibc's), seen through GNU sed and GNU
grep. Status: reported by someone else on bug-gnulib, 2026-12-05; a fix
exists.*

```
$ echo b | gsed -E 's/((a*|b)*)*/X/'
(no output; killed after 6 seconds)
```

The input is the single letter `b`, and sed does not come back. This
is not the well-known slowness of a backtracking matcher on a long
input, where time grows with the text: one byte is enough. It is a loop
that goes round the same few steps for ever.

The loop is only entered when the caller asks where the groups are. An
address, which just wants to know whether the line matches, answers at
once:

```
$ echo b | gsed -E '/((a*|b)*)*/s/^/Y/'
Yb
```

GNU grep 3.12 behaves the same way: counting matching lines works, and
`-o`, which needs the position of the match, hangs.

```
$ echo b | ggrep -cE '((a*|b)*)*'
1
$ echo b | ggrep -oE '((a*|b)*)*'
(no output; killed after 6 seconds)
```

## Why it happens

The intuition: gnulib's matcher first finds out that there is a match
and where it ends, and then retraces it to learn which group matched
what. When retracing, it has to get through repetitions whose body can
match nothing at all, such as `(a*)*`, without going round them for
ever. Its rule is: at a fork, take the first way, unless that way
leads somewhere I have already been at this position in the text; then
take the second. That rule gets it *out of* an empty repetition. But
the walk has no memory of the forks it has passed, so it can never go
back and take a different turn at one of them. Here it needs to: the
only way to make progress is to pick `b` in the alternation, and the
walk never gets back to the alternation.

In terms of the code: without a back-reference in the pattern,
`set_regs` in `regexec.c` walks the pruned states with no fail stack.
At a node with two epsilon transitions, `proceed_next_node` takes the
first unless its destination is already in `eps_via_nodes`, and then
the second. For `((a*|b)*)*` on `b`, the walk enters both repetitions
and takes `a*` in the alternation, which matches nothing. Back at the
inner repetition, the way into the body "has been passed", so it
leaves the inner repetition. The outer repetition cannot be left yet,
because `b` has not been matched, so the walk enters it again; at the
inner repetition it makes the same choice as before; and so on without
end. It never reaches the alternation a second time, where the same
rule would at last have chosen `b`.

[`c/probe.c`](../c/probe.c) runs each of these in a child process with
a five-second limit. Built against gnulib master (commit 0f073fdc1b,
2026-12-07):

```
#6  ok       (a*|b)*        on "b" with registers: (0,1)(0,1)
#6  BUG      ((a*|b)*)*     on "b" with registers: no answer in 5 s, expected (0,1)(0,1)(0,1)
#6  BUG      (a*|b|a*)*     on "b" with registers: no answer in 5 s, expected (0,1)(0,1)
#6  BUG      x((a*|b)*)*(c*) on "xbbcc" with registers: no answer in 5 s, expected (0,5)(1,3)(2,3)(3,5)
```

## How old it is, and who is affected

We were not the first to see it. Chengsong Tan reported it to
bug-gnulib on 2026-12-05, three days before the fuzzer of
[sedes](https://github.com/jasisz/sedes) ran into it, with the pattern
`(a*|b|a*)*` and an analysis but no patch:
<https://lists.gnu.org/archive/html/bug-gnulib/2026-12/msg00023.html>.
That report says it reproduces identically in glibc 2.35 and in the
gnulib bundled with GNU sed 4.10. We ran it only with gnulib's copy, on
macOS: GNU sed 4.10, GNU sed's git master (4.10.68-a179) and GNU grep
3.12 all hang. We did not check how far back it goes.

It takes a repetition nested in a repetition, over an alternative that
can match the empty string, and a caller that wants the groups (sed's
`s`, `grep -o`, `regexec` with `nmatch` of 2 or more). Nobody writes
`((a*|b)*)*` on purpose; patterns put together by a program are where
it would show up.

## The fix

The fix has two parts. First, noticing the loop exactly: at one
position in the text, the walk's next step depends only on the node it
is at and on the set of nodes it has passed, and that set only grows.
So once the walk has been at more nodes in a row than the set holds,
without adding one, it has been at some node twice with the same set,
and it will never end; a walk that does end never gets that far. This
means no answer that came back before can change. Second, when that
happens, the registers are set by a different walk, which at each
position searches for its way depth-first instead of following the
rule above, and always ends.

The patch, with tests for gnulib's `tests/test-regex.c`, is
[`patches/gnulib/regex/0001-regex-end-the-walk-that-sets-the-registers.patch`](../patches/gnulib/regex/0001-regex-end-the-walk-that-sets-the-registers.patch).
With it, all four probe lines above say `ok`. The simpler repair that
the original report hints at (take the second way only if it has not
been passed either) ends `(a*|b|a*)*` but not `((a*|b)*)*`.

The fix was also checked on random patterns of this shape, nested
repetitions over alternatives that can be empty
([`c/gen6.py`](../c/gen6.py), [`c/rx6.c`](../c/rx6.c),
[`c/check6.py`](../c/check6.py), [`c/cmp6.py`](../c/cmp6.py); see
[`c/README.md`](../c/README.md) for how the C files were built). The
checker has its own matcher, because Python's `re` takes exponential
time on patterns like these. A small run made again for this page:

```
python3 c/gen6.py 2000 1 > c6
./rx6-master < c6 > o6-master
./rx6-6 < c6 > o6-6
python3 c/cmp6.py o6-master o6-6
```
```
o6-master vs o6-6: 2000 cases, same answer 1994, different answer 0, timeout only in the first 6, only in the second 0, in both 0
```

`rx6-master` is linked with the regex of gnulib master, `rx6-6` with the
patched one; a "timeout" is a case that did not answer in two seconds.
So six of 2000 random patterns hang the unpatched library, all six
answer with the patch, and no other answer, down to the last register,
is different. In the larger runs made while the fix was written (60000
patterns) 433 hung before; with the patch 432 of them answer and the
last one is a pattern whose compilation alone takes more than the two
seconds.

## Status

Reported by Chengsong Tan on bug-gnulib, 2026-12-05 (link above); no
reply there yet when this was written. Our analysis and patch have not
been sent yet.

---
Commands on this page were run on macOS 27.0 (arm64) with `LC_ALL=C`;
`gsed` is GNU sed 4.10 and `ggrep` is GNU grep 3.12, both from Homebrew.
Each command was given 6 seconds. Back to the [index](../README.md).
