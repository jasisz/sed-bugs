# patches/

Fixes for the bugs that have one in good standing. Each file is a
`git format-patch` commit with a GNU-style commit message and tests, and
each is offered under the license of the project it is for (GNU sed,
gnulib). None has been submitted upstream as a patch yet; the reports
that have been sent say that a fix exists.

## gnulib

Each patch applies on its own to gnulib master as of 2026-12-07 (commit
0f073fdc1b); they are independent of each other.

| Bug | Patch |
|---|---|
| [#2](../bugs/02-star-after-word-anchor.md) | [`gnulib/dfa/0001-dfa-parse-a-repetition-after-b-B-as-regex-does.patch`](gnulib/dfa/0001-dfa-parse-a-repetition-after-b-B-as-regex-does.patch) |
| [#3](../bugs/03-anchor-in-repeated-group.md) | [`gnulib/regex/0001-regex-check-an-anchor-in-every-copy-of-a-repeated-su.patch`](gnulib/regex/0001-regex-check-an-anchor-in-every-copy-of-a-repeated-su.patch) |
| [#4](../bugs/04-empty-match-misplaced.md) | [`gnulib/regex/0001-regex-report-an-empty-match-where-it-was-found.patch`](gnulib/regex/0001-regex-report-an-empty-match-where-it-was-found.patch) |
| [#6](../bugs/06-set-regs-endless-loop.md) | [`gnulib/regex/0001-regex-end-the-walk-that-sets-the-registers.patch`](gnulib/regex/0001-regex-end-the-walk-that-sets-the-registers.patch) |
| [#7](../bugs/07-anchors-at-embedded-newline.md) | [`gnulib/regex/0001-regex-without-newline_anchor-and-do-not-match-at-a-n.patch`](gnulib/regex/0001-regex-without-newline_anchor-and-do-not-match-at-a-n.patch) |
| [#13](../bugs/13-empty-backreference-stack-overflow.md) | [`gnulib/regex/0001-regex-do-not-recurse-without-end-over-empty-back-ref.patch`](gnulib/regex/0001-regex-do-not-recurse-without-end-over-empty-back-ref.patch) |
| [#14](../bugs/14-empty-round-registers.md) | [`gnulib/regex/0001-regex-forget-an-empty-round-of-a-repetition-when-ano.patch`](gnulib/regex/0001-regex-forget-an-empty-round-of-a-repetition-when-ano.patch) |

The six regex patches were checked for this repository by building
[`c/probe.c`](../c/probe.c) against gnulib master with and without each
one: every patch turns the probe lines of its bug to `ok` and changes
no other line.

There is no patch here for #9 and #10 (fixes exist but are still being
worked on) or for #12 (the patch that was tried was withdrawn; the
write-up says why).

## sed

Two patches for `sed/regexp.c`, to be applied in order on GNU sed
master (commit a179e7a, version 4.10.68-a179):

| Patch | What |
|---|---|
| [`sed/0001-...`](sed/0001-sed-and-in-an-address-with-M-match-at-the-buffer-s-e.patch) | fixes [#1](../bugs/01-buffer-anchors-with-M.md) |
| [`sed/0002-...`](sed/0002-sed-do-not-consult-the-DFA-where-it-parses-a-BRE-dif.patch) | works around [#2](../bugs/02-star-after-word-anchor.md) in sed until `dfa.c` is fixed |

A build of sed master with both applied passes
[`check.sh`](../check.sh) for #1 and #2.
