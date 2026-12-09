# 2. `x\>*`: sed's two matchers read the `*` differently

*GNU sed and GNU grep, through gnulib's `dfa.c`. Status: not yet
reported; a fix exists.*

What does a `*` mean when the thing before it is not a character but an
anchor such as `\>` (end of word)? In a basic regular expression the
regex matcher's answer is the one it also gives after `^`: there is
nothing to repeat, so the `*` is an ordinary star character. By that
reading `x\>*$` matches the line `x*`. GNU sed does not print it:

```
$ echo 'x*' | gsed -n '/x\>*$/p'
```

And on the line `x`, an address and an `s` with the same regex disagree
about whether there is a match at all:

```
$ echo x | LC_ALL=C gsed -n '/x\>*/Mp'
x
$ echo x | LC_ALL=C gsed -n 's/x\>*/X/Mp'
```

The address matched and printed the line; `s` matched nothing. GNU grep
3.12 has the same split personality, and there it depends on the
locale:

```
$ echo x | LC_ALL=C ggrep -c 'x\>*'
1
$ echo x | LC_ALL=en_US.UTF-8 ggrep -c 'x\>*'
0
```

## Why it happens

GNU sed and GNU grep each carry two matchers from gnulib: the full
regex matcher, and a fast automaton (`dfa.c`) that can only answer yes
or no and is consulted first. The two have separate parsers, and they
parse this corner differently. After one of the six operators `\<`,
`\>`, `\b`, `\B`, `` \` `` and `\'`, the regex parser takes a following
`*` (and `\+`, `\?`, `\{`) as ordinary characters, just as it does
after `^`. `dfa.c` takes it as a repetition of the assertion, which
amounts to the assertion being optional. So for the regex matcher
`x\>*` means "x, end of word, a star", and for the automaton it means
"x". Which answer you get depends on which matcher has the last word,
and that depends on the command (address or `s`), on the `M` flag and
on the locale.

There is a further symptom, where the two parsers disagree about
whether the pattern is valid at all. An unfinished interval in that
position is just ordinary characters for the regex parser, but an
error for `dfa.c`, and since sed and grep run `dfa.c`'s parser on every
pattern, they stop:

```
$ printf 'x{1\n' | gsed -n '/x\>\{1/p'
gsed: invalid content of \{\}
$ printf 'x{1\n' | ggrep 'x\>\{1'
ggrep: invalid content of \{\}
```

Read the regex parser's way, the pattern matches the line `x{1`, and
that line should have been printed.

## How old it is, and who is affected

We do not know when the two parsers drifted apart, and found no earlier
report. We ran GNU sed 4.10, GNU sed's git master (4.10.68-a179) and GNU
grep 3.12. It needs a basic regular expression with a repetition
operator written directly after a word or buffer anchor, which is not
something people often mean to write; the cost is that when someone
does, the answer depends on things that should not matter.

It was found by the differential fuzzer of
[sedes](https://github.com/jasisz/sedes).

## The fix

There are two patches. The proper fix is in gnulib: six lines in
`dfa.c`'s lexer, so that after those operators a repetition operator is
handled as it is at the start of an expression, the way the regex
parser does it:
[`patches/gnulib/dfa/0001-dfa-parse-a-repetition-after-b-B-as-regex-does.patch`](../patches/gnulib/dfa/0001-dfa-parse-a-repetition-after-b-B-as-regex-does.patch).
The other is a workaround in sed for as long as `dfa.c` is unchanged:
sed keeps such a regex away from the automaton's answers
([`patches/sed/0002-sed-do-not-consult-the-DFA-where-it-parses-a-BRE-dif.patch`](../patches/sed/0002-sed-do-not-consult-the-DFA-where-it-parses-a-BRE-dif.patch)).
A build of sed master with the series in `patches/sed` applied prints
`x*` for the first command. The "invalid content" error is cured only
by the `dfa.c` patch.

## Status

Not yet reported.

---
Commands on this page were run on macOS 27.0 (arm64) with `LC_ALL=C`
unless the command says otherwise; `gsed` is GNU sed 4.10 and `ggrep`
is GNU grep 3.12, both from Homebrew. Back to the [index](../README.md).
