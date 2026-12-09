# Twelve bugs in sed and in the regex code under it

Bugs in GNU sed, in the regex matcher that gnulib shares with glibc, and
in the regex of the macOS C library. Each one has a reproducer that fits
on one line and a write-up that explains what goes wrong and why.

They turned up in December 2026 while testing
[sedes](https://github.com/jasisz/sedes), a new, fast sed written in
Rust whose output is meant to be byte for byte that of GNU sed 4.10.
The only way to trust a claim like that is to run both programs on a
great many random scripts and look at every difference, so that is what
its fuzzer does, with the macOS sed as a third opinion. Most differences were sedes being wrong.
A few were not: GNU sed disagreed with itself (an address matched where
`s` with the same regex did not), or gave an answer that could not be
right whatever the other two said, or never came back from a one-byte
input. Following each of those down led out of sed, into the regex code
that sed, grep and the C library share, and from there, by reading that
code and testing the fixes with more random patterns, to the rest of
the list.

None of these is a security problem. Every one needs a particular
pattern; none can be triggered by input text under an ordinary pattern.

## The list

| #  | Where | What goes wrong | Status |
|----|-------|-----------------|--------|
| [5](bugs/05-macos-alternation-leftmost.md) | macOS libc regex | `s/a..\|.b+/X/` on `a1abb` replaces `abb`, not the `a1a` at the start: adding an alternative moves the match to the right | being reported to Apple |
| [3](bugs/03-anchor-in-repeated-group.md) | gnulib/glibc regex | `(^b){1,2}` does not match `bb`, though `(^b){1}` does: an anchor in a repeated group is checked only the first time round | known: glibc bugs [11783](https://sourceware.org/bugzilla/show_bug.cgi?id=11783) (2010) and [26653](https://sourceware.org/bugzilla/show_bug.cgi?id=26653) (2020); reported to bug-gnulib, 2026-12-09; a fix exists |
| [9](bugs/09-backreference-unset-groups.md) | gnulib/glibc regex | with a back-reference in the pattern, groups come back empty or half set; `s/(.*)*\1/[\1]/` crashes sed with a bus error | not yet reported; a fix exists, not published yet |
| [4](bugs/04-empty-match-misplaced.md) | gnulib/glibc regex | `s/ *\B/X/` on `a- b` puts the `X` at a word boundary: an empty match is reported to the right of where it is | reported to bug-gnulib, 2026-12-09; a fix exists |
| [6](bugs/06-set-regs-endless-loop.md) | gnulib/glibc regex | `s/((a*\|b)*)*/X/` never returns, on one byte of input | [reported by someone else](https://lists.gnu.org/archive/html/bug-gnulib/2026-12/msg00023.html) on bug-gnulib, 2026-12-05; a fix exists |
| [13](bugs/13-empty-backreference-stack-overflow.md) | gnulib/glibc regex | `()(\1\1)+` overflows the stack | known: glibc bug [18037](https://sourceware.org/bugzilla/show_bug.cgi?id=18037) (2015); not yet reported by us; a fix exists |
| [7](bugs/07-anchors-at-embedded-newline.md) | gnulib/glibc regex | without `M`, `a$.` matches across a newline although `a$` cannot match there | [raised on bug-gnulib in 2021](https://lists.gnu.org/archive/html/bug-gnulib/2021-07/msg00026.html), no patch then; not yet reported by us; a fix exists |
| [1](bugs/01-buffer-anchors-with-M.md) | GNU sed | in an address with `M`, `` \` `` and `\'` behave like `^` and `$` | not yet reported; a fix exists |
| [2](bugs/02-star-after-word-anchor.md) | GNU sed, GNU grep (gnulib dfa) | `x\>*`: the `*` is a repetition for one matcher and a literal star for the other, so the answer depends on which one is asked | not yet reported; a fix exists |
| [10](bugs/10-group-text-it-cannot-match.md) | gnulib/glibc regex | `(b(a*)*)*` on `bb` reports `\1` as `bb`, which that group cannot match | not yet reported; a fix exists, not published yet |
| [12](bugs/12-later-match-missed.md) | gnulib/glibc regex | with back-references, a match that starts later in the line is missed | [reported by someone else](https://lists.gnu.org/archive/html/bug-gnulib/2026-12/msg00023.html) on bug-gnulib, 2026-12-05 (the same message as #6); no fix |
| [14](bugs/14-empty-round-registers.md) | gnulib/glibc regex | `((x*)\|a)*` on `a` sets `\2` though it took no part in the match (visible from C only) | not yet reported; a fix exists |

The numbers are the ones the bugs got as they were found, and the
reports, [`check.sh`](check.sh) and [`c/probe.c`](c/probe.c) use them,
so they have been kept; the table is in the order worth reading. There
is no #8 and no #11: those were two cases where the matched text is
right and only the choice of which group gets it is open to argument,
and they are not listed as bugs.

"A fix exists" links to a patch in [`patches/`](patches/README.md) where
the patch is in good standing; the write-up of each bug says which.

## Try it

[`check.sh`](check.sh) runs the reproducers against a sed and prints one
line per check. On macOS with Homebrew's GNU sed installed as `gsed`:

```
$ SED=gsed ./check.sh
gsed: GNU sed 4.10
#1  affected      \` and \' act like ^ and $ in an address with M
#2  affected      a '*' after \> is a repetition for one matcher, a literal for the other
#3  affected      an anchor inside a repeated group is lost: (^b){1,2}
#3  affected      the same with \<: \(\<b\)\{1,2\}
#4  affected      s/b*\B/X/g puts an empty match at a word boundary
#4  affected      the same without g: s/ *\B/X/ on "a- b" puts X before the b
#5  not affected  an alternation loses the leftmost match
#6  affected      s/((a*|b)*)*/X/ never returns
#7  affected      without M, '$' holds before a newline in the middle of a match
#7  affected      without M, '^' holds after a newline in the middle of a match
#9  affected      with a back-reference, groups after an empty repetition stay unset
#9  affected      the same code leaves a group with a start and no end: sed crashes
#10 affected      a group reports text that it cannot match: (b(a*)*)* on "bb"
#12 affected      a match that starts later is missed: \(\(a*\)\2b\)*\2 on "ab"
#13 affected      a stack overflow with empty back-references (glibc 18037)
14 of 15 checks affected
```

```
$ SED=/usr/bin/sed ./check.sh
/usr/bin/sed: no --version, not GNU sed
#1  n/a           \` and \' act like ^ and $ in an address with M
#2  n/a           a '*' after \> is a repetition for one matcher, a literal for the other
#3  not affected  an anchor inside a repeated group is lost: (^b){1,2}
#3  n/a           the same with \<: \(\<b\)\{1,2\}
#4  n/a           s/b*\B/X/g puts an empty match at a word boundary
#4  n/a           the same without g: s/ *\B/X/ on "a- b" puts X before the b
#5  affected      an alternation loses the leftmost match
#6  not affected  s/((a*|b)*)*/X/ never returns
#7  not affected  without M, '$' holds before a newline in the middle of a match
#7  not affected  without M, '^' holds after a newline in the middle of a match
#9  n/a           with a back-reference, groups after an empty repetition stay unset
#9  n/a           the same code leaves a group with a start and no end: sed crashes
#10 not affected  a group reports text that it cannot match: (b(a*)*)* on "bb"
#12 not affected  a match that starts later is missed: \(\(a*\)\2b\)*\2 on "ab"
#13 n/a           a stack overflow with empty back-references (glibc 18037)
1 of 15 checks affected
```

"n/a" means that this sed lacks the feature the check needs. No command
in the script runs for more than five seconds. A build of GNU sed's git
master (4.10.68-a179) gives the same result as 4.10 for every check.

[`c/probe.c`](c/probe.c) asks the C library's regex directly, without
any sed in between:

    cc c/probe.c && ./a.out

On macOS that tests Apple's libc, and only #5 shows. On a GNU/Linux
system it tests glibc, and this is the interesting run, because we have
not made it. See below.

## What was run, and what was not

Everything here was run on one machine: macOS 27.0 on arm64, with
`LC_ALL=C` unless a command says otherwise. `gsed` in the write-ups is
GNU sed 4.10 and `ggrep` is GNU grep 3.12, both from Homebrew;
`/usr/bin/sed` and `/usr/bin/grep` are the ones that come with macOS.
On a GNU/Linux system GNU sed is simply `sed`. Where a write-up says
"gnulib master" it means gnulib commit 0f073fdc1b of 2026-12-07, and
"GNU sed's git master" means version 4.10.68-a179, built here.

On macOS, GNU sed and GNU grep use the copy of the regex code that
gnulib provides. glibc's regex is the same source (gnulib's `lib/reg*`
files are shared with glibc's `posix/reg*`), and two of these bugs are
filed in glibc's own bugzilla, so glibc is very likely affected by
#3, #4, #6, #7, #9, #10, #12, #13 and #14. But nothing here was run on
glibc itself. `c/probe.c` checks, in a few seconds, and reports of what
it prints on a glibc system are welcome.

## How they were found

By the differential fuzzer of [sedes](https://github.com/jasisz/sedes)
(#2, #3, #4, #5, #6, #7), by reading GNU sed's matching code while
looking for ways to make it faster (#1), and by reading gnulib's
`regexec.c` and testing the fixes with random patterns (#9, #10, #13,
#14). #12 comes from the same public report as #6. The causes were
worked out by reading the code and by tracing instrumented builds.

## Files

- [`bugs/`](bugs/): one write-up per bug
- [`check.sh`](check.sh): the reproducers, against any sed
- [`c/probe.c`](c/probe.c): the same bugs against a C library's regex
- [`c/`](c/README.md): the generators and checkers used to test the
  fixes on random patterns
- [`patches/`](patches/README.md): the fixes, for GNU sed and for gnulib

## License

The scripts, the C files and the texts are under the MIT license; see
[`LICENSE`](LICENSE). The files in `patches/` are changes to GNU sed and
to gnulib and are offered under the license of the project each one is
for.

Szymon Teżewski, 2026
