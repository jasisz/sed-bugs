# 1. In an address with `M`, `` \` `` and `\'` behave like `^` and `$`

*GNU sed. Status: not yet reported; a fix exists.*

GNU sed has two pairs of anchors. `^` and `$` are the usual ones, and
with the `M` flag they also match at the start and end of every line
inside the pattern space. The other pair, `` \` `` and `\'`, is there
for exactly the case where you do not want that: the manual says they
"always match the beginning or the end of the buffer". In an address,
they do not:

```
$ printf 'a\nb\n' | gsed -n 'N;/\`b/Mp'
a
b
```

After `N` the pattern space is `a`, newline, `b`. The address asks for
a `b` at the very beginning of the buffer; the buffer begins with `a`,
so nothing should be printed. The address matched anyway, as if
`` \` `` were `^`. The `s` command, given the same regex and the same
buffer, gets it right and substitutes nothing:

```
$ printf 'a\nb\n' | gsed -n 'N;s/\`b/X/Mp'
```

`\'` has the same problem at the other end:

```
$ printf 'a\nb\n' | gsed -n "N;/a\\'/Mp"
a
b
```

## Why it happens

GNU sed carries two matchers. One is the full regex matcher (gnulib's
`regex`), which can also say where groups are. The other is a fast
automaton (gnulib's `dfa.c`, the same code that makes grep fast), which
can only say yes or no. For an address, yes or no is all that is
needed, so when the `M` flag is on and the regex has no back-reference,
sed takes the automaton's "yes" without asking the full matcher. And
`dfa.c` reads `` \` `` as `^` and `\'` as `$`. For grep that is
harmless, because grep's buffer is a single line and the two pairs mean
the same there. In sed's multi-line pattern space they do not. `s`
needs the position of the match, so it always goes on to the full
matcher, which knows the difference; that is why address and `s`
disagree.

## How old it is, and who is affected

The shortcut for addresses with `M` came into `sed/regexp.c` with commit
7c5b3be (October 2016), so the bug has been there since GNU sed 4.3. We
ran GNU sed 4.10 and git master (4.10.68-a179). It is in sed itself:
the regex library answers correctly, and grep is not affected. A script
has to use `M` together with `` \` `` or `\'` in an address, on a
pattern space of more than one line, to meet it.

This one was not found by fuzzing but by reading that part of
`regexp.c` while looking for ways to make GNU sed's matching faster.

## The fix

sed notes at compile time whether a regex may contain `` \` `` or `\'`,
and for such a regex does not take the automaton's match as final when
the buffer holds a newline. The patch, with a test for sed's test
suite, is
[`patches/sed/0001-sed-and-in-an-address-with-M-match-at-the-buffer-s-e.patch`](../patches/sed/0001-sed-and-in-an-address-with-M-match-at-the-buffer-s-e.patch).
A build of sed master with the series in `patches/sed` applied prints
nothing for the first command, as it should. One relative is left alone by the patch: with `-z` and `M`,
`s` too sees `` \` `` at the start of each line.

## Status

Not yet reported.

---
Commands on this page were run on macOS 27.0 (arm64) with `LC_ALL=C`;
`gsed` is GNU sed 4.10 from Homebrew. Back to the [index](../README.md).
