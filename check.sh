#!/bin/sh
# check.sh: run the reproducers of https://github.com/jasisz/sed-bugs
# against a sed.
#
#   ./check.sh              # checks "sed"
#   SED=gsed ./check.sh
#   SED=/usr/bin/sed ./check.sh
#
# Prints one line per bug: "affected", "not affected", or "n/a" when this
# sed lacks the feature the reproducer needs.  No command runs for more
# than 5 seconds.
#
# SPDX-License-Identifier: MIT

SED=${SED:-sed}
LC_ALL=C; export LC_ALL
tmp=${TMPDIR:-/tmp}/sedbugs.$$
mkdir "$tmp" || exit 1
trap 'rm -rf "$tmp"' 0
trap 'exit 1' 1 2 15

# run INPUT ARGS...: feed the printf format INPUT to $SED ARGS; leave its
# output in $tmp/out.  Status 124 if it took more than 5 seconds.
run () {
  input=$1; shift
  printf "$input" > "$tmp/in"
  { "$SED" "$@" < "$tmp/in" > "$tmp/out" 2> "$tmp/err"; echo $? > "$tmp/st"; } 2> /dev/null &
  pid=$!
  n=0
  while kill -0 $pid 2> /dev/null; do
    n=$((n + 1))
    if [ $n -gt 50 ]; then
      # The subshell and the sed it started.
      pkill -P $pid 2> /dev/null; kill $pid 2> /dev/null
      wait $pid 2> /dev/null
      echo 124 > "$tmp/st"
      return 124
    fi
    sleep 0.1 2> /dev/null || sleep 1
  done
  wait $pid 2> /dev/null
  return "$(cat "$tmp/st" 2> /dev/null || echo 1)"
}

# is EXPECTED INPUT ARGS...: does the output equal the printf format
# EXPECTED?
is () {
  expected=$1; shift
  run "$@" || return 1
  printf "$expected" > "$tmp/exp"
  cmp -s "$tmp/exp" "$tmp/out"
}

affected=0 checks=0
report () { # NUMBER STATE TITLE
  printf '#%-2s %-13s %s\n' "$1" "$2" "$3"
  checks=$((checks + 1))
  [ "$2" = affected ] && affected=$((affected + 1))
}

# check NUMBER TITLE -- NEEDS... -- WANT...: NEEDS is an "is" test that
# shows this sed has the feature; WANT is the "is" test a correct sed
# passes.
check () {
  num=$1 title=$2; shift 3
  needs=
  while [ "$1" != -- ]; do needs="$needs $(printf '%s\n' "$1" | sed "s/'/'\\\\''/g; s/^/'/; s/\$/'/")"; shift; done
  shift
  if ! eval "is $needs"; then
    report "$num" "n/a" "$title"
  elif is "$@"; then
    report "$num" "not affected" "$title"
  else
    report "$num" affected "$title"
  fi
}

echo "$SED: $("$SED" --version 2> /dev/null | sed 's/^.*(GNU sed)/GNU sed/; 1q' | grep . || echo 'no --version, not GNU sed')"

check 1 '\` and \'"'"' act like ^ and $ in an address with M' \
  -- 'a\nb\n' 'a\nb\n' -n 'N;/b$/Mp' \
  -- '' 'a\nb\n' -n 'N;/\`b/Mp'

check 2 "a '*' after \\> is a repetition for one matcher, a literal for the other" \
  -- 'x\n' 'x\n' -n '/x\>/p' \
  -- 'x*\n' 'x*\n' -n '/x\>*$/p'

check 3 'an anchor inside a repeated group is lost: (^b){1,2}' \
  -- 'Xb\n' 'bb\n' -E 's/(^b){1}/X/' \
  -- 'Xb\n' 'bb\n' -E 's/(^b){1,2}/X/'

check 3 'the same with \<: \(\<b\)\{1,2\}' \
  -- 'Xb\n' 'bb\n' 's/\(\<b\)\{1\}/X/' \
  -- 'Xb\n' 'bb\n' 's/\(\<b\)\{1,2\}/X/'

check 4 's/b*\B/X/g puts an empty match at a word boundary' \
  -- 'Xb\n' 'ab\n' 's/a\B/X/' \
  -- 'Xb cXc\n' 'bb cc\n' 's/b*\B/X/g'

check 4 'the same without g: s/ *\B/X/ on "a- b" puts X before the b' \
  -- 'a-X\n' 'a- \n' 's/ \B/X/' \
  -- 'a-X b\n' 'a- b\n' 's/ *\B/X/'

check 5 'an alternation loses the leftmost match' \
  -- 'Xbb\n' 'a1abb\n' -E 's/a.[ab]/X/' \
  -- 'Xbb\n' 'a1abb\n' -E 's/a.[ab]|c*.b+/X/'

check 6 's/((a*|b)*)*/X/ never returns' \
  -- 'X\n' 'b\n' -E 's/(a*|b)*/X/' \
  -- 'X\n' 'b\n' -E 's/((a*|b)*)*/X/'

check 7 "without M, '\$' holds before a newline in the middle of a match" \
  -- 'a\nb\n' 'a\nb\n' -E 'N;s/a$/X/' \
  -- 'a\nb\n' 'a\nb\n' -E 'N;s/a$./X/'

check 7 "without M, '^' holds after a newline in the middle of a match" \
  -- 'a\nb\n' 'a\nb\n' -E 'N;s/^b/X/' \
  -- 'a\nb\n' 'a\nb\n' -E 'N;s/.^b/X/'

check 9 'with a back-reference, groups after an empty repetition stay unset' \
  -- '[b][c]\n' 'bcc\n' -E 's/(b)*(c)\2/[\1][\2]/' \
  -- '[b][c]\n' 'bcc\n' -E 's/(a*|b)*(c)\2/[\1][\2]/'

check 9 'the same code leaves a group with a start and no end: sed crashes' \
  -- '[a]\n' 'aa\n' -E 's/(a)\1/[\1]/' \
  -- '[]\n' 'ab\n' -E 's/(.*)*\1/[\1]/'

check 10 'a group reports text that it cannot match: (b(a*)*)* on "bb"' \
  -- '[b]\n' 'bb\n' -E 's/(b(a)*)*/[\1]/' \
  -- '[b]\n' 'bb\n' -E 's/(b(a*)*)*/[\1]/'

check 12 'a match that starts later is missed: \(\(a*\)\2b\)*\2 on "ab"' \
  -- 'aX\n' 'ab\n' 's/\(\(a*\)\2b\)\2/X/' \
  -- 'aX\n' 'ab\n' 's/\(\(a*\)\2b\)*\2/X/'

# 14 (an empty round leaves its registers) cannot be seen through sed:
# see c/probe.c.

check 13 'a stack overflow with empty back-references (glibc 18037)' \
  -- 'X\n' '\n' -E 's/()(\1\1)/X/' \
  -- 'X\n' '\n' -E 's/()(\1\1)+/X/'

echo "$affected of $checks checks affected"
