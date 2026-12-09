/* rx6.c: like rx7.c, with all registers.  Reads "FLAGS <tab> hex(pattern) <tab> hex(string) <tab> start ..."
   lines and prints what regexec says with nmatch 6: "so,eo/so1,eo1/.../so5,eo5" or "no", then "+" or "-"
   for the same pattern compiled with REG_NOSUB.  FLAGS: E = REG_EXTENDED, N = REG_NEWLINE, U = UTF-8 locale.
   start > 0 is passed with REG_STARTEND.  Each case runs in a child with a 2 s alarm: "timeout" if it does
   not return.  */
#ifdef HAVE_CONFIG_H
# include <config.h>
#endif
#include <locale.h>
#include <regex.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/wait.h>
#define NM 6
static int unhex (char *s)
{
  int n = 0;
  for (char *p = s; p[0] && p[1]; p += 2)
    { unsigned v; sscanf (p, "%2x", &v); s[n++] = v; }
  s[n] = 0;
  return n;
}
int main (void)
{
  static char line[65536];
  while (fgets (line, sizeof line, stdin))
    {
      line[strcspn (line, "\n")] = 0;
      char *pat = strchr (line, '\t'); if (!pat) continue; *pat++ = 0;
      char *str = strchr (pat, '\t'); if (!str) continue; *str++ = 0;
      char *st = strchr (str, '\t'); if (!st) continue; *st++ = 0;
      int start = atoi (st);
      unhex (pat); int len = unhex (str);
      fflush (stdout);
      pid_t pid = fork ();
      if (pid == 0)
        {
          alarm (2);
          if (strchr (line, 'U') && !setlocale (LC_ALL, "en_US.UTF-8")) { printf ("nolocale\n"); fflush (stdout); _exit (0); }
          int fl = (strchr (line, 'E') ? REG_EXTENDED : 0) | (strchr (line, 'N') ? REG_NEWLINE : 0);
          regex_t r; regmatch_t m[NM];
          if (regcomp (&r, pat, fl)) { printf ("error\n"); fflush (stdout); _exit (0); }
          m[0].rm_so = start; m[0].rm_eo = len;
          if (regexec (&r, str, NM, m, REG_STARTEND)) printf ("no");
          else
            for (int i = 0; i < NM; i++)
              printf ("%s%d,%d", i ? "/" : "", i <= (int) r.re_nsub ? (int) m[i].rm_so : -2, i <= (int) r.re_nsub ? (int) m[i].rm_eo : -2);
          regfree (&r);
          regcomp (&r, pat, fl | REG_NOSUB);
          m[0].rm_so = start; m[0].rm_eo = len;
          printf (" %c\n", regexec (&r, str, 0, m, REG_STARTEND) ? '-' : '+');
          fflush (stdout); _exit (0);
        }
      int status; waitpid (pid, &status, 0);
      if (WIFSIGNALED (status)) printf ("timeout\n");
    }
  return 0;
}
