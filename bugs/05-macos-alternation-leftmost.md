# 5. macOS: adding an alternative moves the match to the right

*macOS C library (`regcomp`/`regexec`), seen through `/usr/bin/sed -E` and
`/usr/bin/grep -E`. Status: being reported to Apple.*

A regular expression search is supposed to return the match that starts
earliest in the text. On macOS, an ordinary extended regular expression
with two alternatives can return a match that starts later, even though
the first alternative matches right at the beginning of the line.

```
$ echo a1abb | /usr/bin/sed -E 's/a../X/'
Xbb
$ echo a1abb | /usr/bin/sed -E 's/a..|.b+/X/'
a1X
```

The first command is the baseline: `a..` matches `a1a` at the start of
the line, and sed replaces it. The second command only adds an
alternative, `.b+`. Whatever that alternative matches, `a..` still
matches at offset 0, so the answer must still be `Xbb`. Instead macOS
replaces `abb`, which starts at offset 2. GNU sed gets it right:

```
$ echo a1abb | gsed -E 's/a..|.b+/X/'
Xbb
```

## Why it is wrong

POSIX says that the search finds the match that begins earliest in the
string, and only among matches that begin there does it prefer the
longest. An alternation `A|B` matches wherever `A` matches or `B`
matches, so adding `|B` to a pattern can add matches but can never take
one away. If `A` alone matches at offset 0, then `A|B` matches at
offset 0 as well, and nothing that starts at offset 2 may be chosen
over it. No knowledge of the implementation is needed to see that the
second answer above cannot be right.

The bug is in the C library, not in sed. The same two patterns handed
straight to `regcomp` and `regexec` by [`c/probe.c`](../c/probe.c) give:

```
#5  ok       a..            on "a1abb": match [0,3)
#5  BUG      a..|.b+        on "a1abb": match [2,5), expected [0,3)
```

So everything on macOS that asks the system regex where a match is gets
the same answer. grep's `-o`, which prints each match, shows one match
where there are two:

```
$ echo a1abb | /usr/bin/grep -oE 'a..|.b+'
abb
$ echo a1abb | ggrep -oE 'a..|.b+'
a1a
bb
```

(`ggrep` is GNU grep 3.12.) With sed's `g` flag the result is the same
kind of loss, one replacement instead of two:

```
$ echo a1abb | /usr/bin/sed -E 's/a..|.b+/X/g'
a1X
$ echo a1abb | gsed -E 's/a..|.b+/X/g'
XX
```

In every case we saw, a match is still found, so a plain `grep -E` that
only asks whether a line matches is not misled; what goes wrong is
*where* the match is, which is what `sed s`, `grep -o` and any program
that extracts or replaces text depend on. macOS awk has its own matcher
and is not affected:

```
$ echo a1abb | /usr/bin/awk '{ sub(/a..|.b+/, "X"); print }'
Xbb
```

The failure is sensitive to the exact shape of the pattern. Small
changes to either alternative make it go away:

```
$ echo a1abb | /usr/bin/sed -E 's/a..|.b/X/'
Xbb
$ echo a1abb | /usr/bin/sed -E 's/a.a|.b+/X/'
Xbb
$ echo a1abb | /usr/bin/sed -E 's/.b+|a../X/'
Xbb
```

We have not looked for the cause. According to `re_format(7)`, the regex
in macOS's libc "is based on a heavily modified subset of TRE", Ville
Laurikari's library, and its source is not something we have read.

## How it was found, and who is affected

The differential fuzzer of [sedes](https://github.com/jasisz/sedes)
runs each random script through three seds: sedes, GNU sed and the
macOS sed. Scripts that use only POSIX features should give the same
output in all three, and on about 17 of 20000 such scripts the macOS
sed stood alone with a match further right than the other two. The
fuzzer's own example, before it was cut down to the one above, was
`s/a.[ab]|c*.b+/X/` on the same input; that is the one
[`check.sh`](../check.sh) uses.

Affected: macOS 27.0 (build 26A428, arm64), the only version we have
run. We do not know how far back it goes. FreeBSD's libc uses a
different regex implementation (Henry Spencer's), so there is no reason
to expect the bug there. Upstream TRE and musl, whose regex also
descends from TRE, might share it; we have not run either.

## Status

Being reported to Apple through Feedback Assistant. No fix from us: the
code is Apple's.

---
Commands on this page were run on macOS 27.0 (arm64) with `LC_ALL=C`.
Back to the [index](../README.md).
