/* probe.c: check the C library's regex for the bugs of
   https://github.com/jasisz/sed-bugs that are not in sed itself
   (#3, #4, #5, #6, #7, #9, #10, #12, #13, #14).

     cc probe.c && ./a.out

   Each line says "ok" or "BUG" and shows what regexec returned.  Only
   <regex.h> is used; the second #4 check needs the GNU interface
   (re_search) and is skipped elsewhere.  A library without GNU's \< and
   \b, or without back-references in an ERE, reports those patterns as
   "skipped".  The checks that may hang or crash run in a child process
   that is given 5 seconds.

   SPDX-License-Identifier: MIT  */
#ifdef HAVE_CONFIG_H
# include <config.h>
#endif
#ifndef _GNU_SOURCE
# define _GNU_SOURCE 1
#endif
#include <regex.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <sys/wait.h>

static int bugs;

/* Print S with its newlines as \n, in at least WIDTH columns.  */
static void
show (const char *s, int width)
{
  int n = 0;
  for (; *s; s++, n++)
    if (*s == '\n')
      printf ("\\n"), n++;
    else
      putchar (*s);
  for (; n < width; n++)
    putchar (' ');
}

/* Does this library know the GNU operator in PAT, which must then match
   all of STR?  */
static int
has2 (const char *pat, const char *str)
{
  regex_t r;
  regmatch_t m[1];
  int yes;
  if (regcomp (&r, pat, REG_EXTENDED))
    return 0;
  yes = (regexec (&r, str, 1, m, 0) == 0
         && m[0].rm_so == 0 && m[0].rm_eo == (int) strlen (str));
  regfree (&r);
  return yes;
}

static int
has (const char *pat)
{
  return has2 (pat, "b");
}

/* Match PAT (an ERE) against STR; SO..EO is the expected match, SO < 0
   for none.  NOSUB: compile with REG_NOSUB and check only whether it
   matches.  */
static void
t (const char *id, const char *pat, const char *str, int nosub,
   int so, int eo)
{
  regex_t r;
  regmatch_t m[3];
  char got[64];
  int ok;

  if (regcomp (&r, pat, REG_EXTENDED | (nosub ? REG_NOSUB : 0)))
    {
      printf ("%-3s skipped  %-14s (does not compile here)\n", id, pat);
      return;
    }
  if (regexec (&r, str, nosub ? 0 : 3, m, 0))
    {
      strcpy (got, "no match");
      ok = so < 0;
    }
  else if (nosub)
    {
      strcpy (got, "match");
      ok = 0 <= so;
    }
  else
    {
      sprintf (got, "match [%d,%d)", (int) m[0].rm_so, (int) m[0].rm_eo);
      ok = m[0].rm_so == so && m[0].rm_eo == eo;
    }
  regfree (&r);
  bugs += !ok;
  printf ("%-3s %-8s ", id, ok ? "ok" : "BUG");
  show (pat, 14);
  printf ("%s on \"", nosub ? " REG_NOSUB" : "");
  show (str, 0);
  printf ("\": %s", got);
  if (!ok)
    {
      if (so < 0)
        printf (", expected no match");
      else if (nosub)
        printf (", expected a match");
      else
        printf (", expected [%d,%d)", so, eo);
    }
  putchar ('\n');
}

/* Match PAT (an ERE) against STR with registers, in a child that is
   given 5 seconds; WANT is the expected result as this function prints
   it: "(so,eo)" for the match and each of the pattern's groups.  */
static void
tr (const char *id, const char *pat, const char *str, const char *want)
{
  int fd[2];
  pid_t pid;
  int st = 0;
  char got[256];
  ssize_t n = 0;
  int ok;

  fflush (stdout);
  if (pipe (fd) != 0 || (pid = fork ()) < 0)
    return;
  if (pid == 0)
    {
      regex_t r;
      regmatch_t m[6];
      char buf[256];
      int len = 0;
      size_t i;
      alarm (5);
      if (regcomp (&r, pat, REG_EXTENDED))
        len = sprintf (buf, "does not compile here");
      else if (regexec (&r, str, 6, m, 0))
        len = sprintf (buf, "no match");
      else
        for (i = 0; i <= r.re_nsub && i < 6; i++)
          len += sprintf (buf + len, "(%d,%d)",
                          (int) m[i].rm_so, (int) m[i].rm_eo);
      if (write (fd[1], buf, len) != len)
        _exit (1);
      _exit (0);
    }
  close (fd[1]);
  waitpid (pid, &st, 0);
  if (!WIFSIGNALED (st))
    n = read (fd[0], got, sizeof got - 1);
  close (fd[0]);
  if (WIFSIGNALED (st) && WTERMSIG (st) != SIGALRM)
    sprintf (got, "crashed (signal %d)", WTERMSIG (st));
  else if (n <= 0)
    strcpy (got, "no answer in 5 s");
  else
    got[n] = 0;
  if (strcmp (got, "does not compile here") == 0)
    {
      printf ("%-3s skipped  %-14s (does not compile here)\n", id, pat);
      return;
    }
  ok = strcmp (got, want) == 0;
  bugs += !ok;
  printf ("%-3s %-8s %-14s on \"%s\" with registers: %s", id,
          ok ? "ok" : "BUG", pat, str, got);
  if (!ok)
    printf (", expected %s", want);
  putchar ('\n');
}

int
main (void)
{
  /* Back-references in an ERE are an extension (GNU has them, macOS
     does not).  */
  int bkref = has2 ("(a)\\1", "aa");

  /* #5: an alternation loses the leftmost match (macOS libc).  */
  t ("#5", "a.[ab]", "a1abb", 0, 0, 3);
  t ("#5", "a..", "a1abb", 0, 0, 3);
  t ("#5", "a..|.b+", "a1abb", 0, 0, 3);
  t ("#5", "a.[ab]|c*.b+", "a1abb", 0, 0, 3);

  /* #3: an anchor inside a repeated group (glibc bugs 11783, 26653).  */
  t ("#3", "(^b){1,2}", "bb", 0, 0, 1);
  if (has ("\\<b") && has ("\\bb"))
    {
      t ("#3", "(\\<b){1}", "bb", 0, 0, 1);
      t ("#3", "(\\<b){1,2}", "bb", 0, 0, 1);
      t ("#3", "(\\<b){1,2}", "bb", 1, 0, 1);
      t ("#3", "(\\<b)+", "bb", 0, 0, 1);
      t ("#3", "(\\<b*){2}", "bb", 0, 0, 2);
      t ("#3", "(\\bb){1,2}", "bb", 0, 0, 1);
      t ("#3", "(.*\\band){2}", "hand and band", 0, -1, -1);
    }
  else
    printf ("#3  skipped  the patterns with \\< and \\b (not GNU regex)\n");

  /* #3 with '$': glibc bug 11783.  With registers the answer is right.  */
  t ("#3", "([0-9]+([^0-9]+|$)){2}", "xxx 888", 1, -1, -1);
  t ("#3", "([0-9]+([^0-9]+|$)){2}", "xxx 888", 0, -1, -1);

  /* #7: without REG_NEWLINE, '$' and '^' next to a newline that the
     pattern consumes.  */
  t ("#7", "a$", "a\nb", 0, -1, -1);
  t ("#7", "a$\n", "a\nb", 0, -1, -1);
  t ("#7", "a$.", "a\nb", 0, -1, -1);
  t ("#7", "\n^b", "a\nb", 0, -1, -1);
  t ("#7", ".^b", "a\nb", 0, -1, -1);

  /* #4: an empty match reported to the right of where it is.  */
  if (has2 ("-\\B ", "- "))
    t ("#4", " *\\B", "a- b", 0, 2, 2);
  else
    printf ("#4  skipped  the pattern with \\B (not GNU regex)\n");

#ifdef RE_SYNTAX_POSIX_BASIC
  /* #4 again: the same from a start offset, where it was found.  */
  {
    struct re_pattern_buffer pb;
    struct re_registers regs;
    const char *pat = "b*\\B", *str = "bb cc";
    memset (&pb, 0, sizeof pb);
    memset (&regs, 0, sizeof regs);
    re_set_syntax (RE_SYNTAX_POSIX_BASIC);
    if (re_compile_pattern (pat, strlen (pat), &pb))
      printf ("#4  skipped  %s (does not compile here)\n", pat);
    else
      {
        int len = strlen (str);
        int pos = re_search (&pb, str, len, 1, len - 1, &regs);
        int end = pos < 0 ? -1 : (int) regs.end[0];
        int ok = pos == 1 && end == 1;
        bugs += !ok;
        printf ("#4  %-8s %-14s on \"%s\" from offset 1: [%d,%d)%s\n",
                ok ? "ok" : "BUG", pat, str, pos, end,
                ok ? "" : ", expected [1,1): 2 is a word boundary");
      }
  }
#else
  printf ("#4  skipped  (needs re_search)\n");
#endif

  /* #6: regexec never returns when registers are asked for.  */
  tr ("#6", "(a*|b)*", "b", "(0,1)(0,1)");
  tr ("#6", "((a*|b)*)*", "b", "(0,1)(0,1)(0,1)");
  tr ("#6", "(a*|b|a*)*", "b", "(0,1)(0,1)");
  tr ("#6", "x((a*|b)*)*(c*)", "xbbcc", "(0,5)(1,3)(2,3)(3,5)");

  if (!bkref)
    {
      printf ("#9  skipped  the patterns with back-references "
              "(none in an ERE here); so #12, #13\n");
      goto no_bkref;
    }

  /* #9: with a back-reference in the pattern, the registers are left
     as they were when a repetition's body first matched the empty
     string.  */
  tr ("#9", "(a*|b)*(c)", "bcc", "(0,2)(0,1)(1,2)");
  tr ("#9", "(a*|b)*(c)\\2", "bcc", "(0,3)(0,1)(1,2)");
  tr ("#9", "(a*)*(b)\\2", "bb", "(0,2)(0,0)(0,1)");
  /* The back-reference matches only the empty string of the last round
     of the repetition.  */
  tr ("#9", "(a?)*\\1", "ab", "(0,1)(1,1)");
  tr ("#9", "(.*)*\\1", "ab", "(0,2)(2,2)");

  /* #12: no registers fit a match at offset 0, and the search stops
     instead of going on to offset 1 (bug-gnulib 2026-12/msg00023).  */
  tr ("#12", "((a*)\\2b)\\2", "ab", "(1,2)(1,2)(1,1)");
  tr ("#12", "((a*)\\2b)*\\2", "ab", "(1,2)(1,2)(1,1)");
  t ("#12", "((a*)\\2b)*\\2", "ab", 1, 0, 1);

  /* #13: two back-references that match the empty string, in a
     repetition: the stack overflows (glibc bug 18037).  */
  tr ("#13", "()(\\1\\1)", "", "(0,0)(0,0)(0,0)");
  tr ("#13", "()(\\1\\1)+", "", "(0,0)(0,0)(0,0)");

 no_bkref:
  /* #10: a group in a repeated group matches the empty string, and the
     start of the outer group goes back to an earlier round.  */
  tr ("#10", "(b(a*)*)*", "bb", "(0,2)(1,2)(2,2)");
  tr ("#10", "(b(a*)?)*", "bab", "(0,3)(2,3)(3,3)");

  /* #14: a round of a repetition that matched nothing leaves its
     registers behind, though another round follows it.  */
  tr ("#14", "((x*)|a)*", "a", "(0,1)(0,1)(-1,-1)");

  printf ("%d of the checks show a bug\n", bugs);
  return bugs != 0;
}
