# c/: the probe, and the random tests of the fixes

## probe.c

`probe.c` checks a C library's `regcomp`/`regexec` for the bugs that are
not in sed itself. It needs nothing but `<regex.h>`:

    cc c/probe.c && ./a.out

Each line says `ok`, `BUG` or `skipped` and shows what `regexec`
returned; the last line counts the bugs. Compiled like this it tests the
regex of the system's C library: glibc on a GNU/Linux system, Apple's
libc on macOS (where only #5 shows; the patterns with GNU's `\<`, `\b`
and `\B`, and with back-references in an extended regular expression,
are skipped because that library does not have them).

The results quoted in this repository for "gnulib master" come from the
same file linked with gnulib's own copy of the regex code instead:
gnulib's `lib/regex.c` (commit 0f073fdc1b, or one of the patched
branches), compiled with `-DHAVE_CONFIG_H` and the `config.h` of a
configured GNU sed tree, and linked with that tree's `lib/libsed.a` for
the few gnulib helpers that the file needs.

## The random tests

Each fix was tested by generating random patterns of the shape that
triggers the bug, running them through the regex library before and
after the patch, and judging the answers with a checker that does not
share code with the library. The pieces:

| Files | For | What the checker knows |
|---|---|---|
| `rxgen.py`, `rxdiff.c`, `rxoracle.py` | #3 | whether a match exists, from Python's `re` |
| `gen7.py`, `gen4.py`, `rx7.c`, `oracle7.py` | #7, #4 | the leftmost-longest match, found by exhaustion on top of Python's `re` |
| `gen6.py`, `rx6.c`, `check6.py`, `cmp6.py` | #6 | its own matcher for the pattern tree; all registers are compared |
| `gen9.py`, `check9s.py`, `cmp9.py` | #9, #13 | every way a pattern with back-references can match, with the registers of each |
| `gen10.py`, `check10.py`, `check9s.py`, `lost.py` | #10, #14 | the same, for repeated groups with optional groups inside |

`check9.py` is the older form of `check9s.py`; it counts a group that is
rightly unset as wrong, and is kept for comparison.

The generators take a count and a seed and write one case per line. The
C programs (`rxdiff.c`, `rx7.c`, `rx6.c`) read cases on standard input
and print the library's answer for each, running every case in a child
process with a two-second limit, since some patterns hang or crash the
library. Like `probe.c`, they test whatever regex they are linked with.
For example, against the system's C library:

    python3 c/gen7.py 2000 11 > cases
    cc c/rx7.c -o rx7
    ./rx7 < cases > out
    python3 c/oracle7.py cases out

The generated patterns use GNU extensions (`\<`, `\b`, `` \` `` and so
on), so the checkers' counts mean something only for GNU regex, that
is, gnulib's or glibc's. The commands run on macOS as well, but there
they mostly count features that Apple's library does not have.

The write-ups in `bugs/` give the exact commands and results of a small
run for each fix, made with gnulib master's regex and with the patched
one linked in as described above.

These files are under the MIT license (see `LICENSE`).
