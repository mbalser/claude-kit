# Bash SAST Rules (Datadog Static Analysis)

Auto-generated. Follow these rules when writing Bash code.
Source: <https://docs.datadoghq.com/security/code_security/static_analysis/static_analysis_rules>

## Error (7 rules)

| Ruleset | ID | Rule |
|---------|-----|------|
| security | `local-expansion-in-remote-command` | Avoid client-side expansion inside double-quoted ssh arguments. Arguments to ssh are assembled by the local shell first. Inside double quotes, parameter expansion, command
substitution, and arithmetic expansion run on the client before anything is sent, so the remote command often sees
literal values from the local machine rather than the remote one, and attacker-influenced content can change what runs remotely (CWE-78). Prefer single-quoted remote snippets so the remote shell sees $ and backticks literally (for example, ssh host 'echo "$HOSTNAME"'),
or escape dollars in double quotes when you intentionally expand locally (for example, ssh host "echo \$HOSTNAME"). |
| security | `avoid-eval-on-list-expansions` | Avoid eval on list expansions ($@ and ${name[@]}). List expansions expand to multiple words—chiefly $@ (positional parameters) and ${name[@]} (array
elements). Feeding those into eval runs another round of shell parsing on the expanded words, so quoting
and word boundaries can shift in dangerous ways and open the door to command injection (CWE-78). Prefer fixing the data flow, calling commands without eval, or restructuring so each argument is handled
safely without another round of shell parsing. |
| security | `dont-execute-command-substitution-output` | Do not execute command substitution output as a command. When the command name is $(...), the shell runs the inner command, captures its output, and then tries to
execute that text as another command. That is usually a mistake and can amount to running arbitrary text
(CWE-78). Prefer running the inner command directly; for example, use if which foo; then instead of
if $(which foo); then. If you mean to run generated shell code, use eval with a quoted string and
careful escaping. |
| security | `dont-inject-data-into-shell-code-strings` | Do not inject data into shell code strings (sh -c). The script argument to sh -c is run by a new shell. If that argument is double-quoted and contains
parameter expansion ($var, ${var}), the outer shell substitutes values into the string before the
inner shell parses it, which can turn filenames or other input into command injection (CWE-78). Prefer passing data as operands after the script (e.g. sh -c 'cmd "$1"' _ "$path")
or a single-quoted script so the outer shell does not expand into the -c text. |
| security | `printf-format-variable` | Don't use variables as printf format strings. Using a variable as the printf format string can allow format-string injection.
If the value is user-controlled, format specifiers like %s, %q, or %n can change output
behavior and leak or corrupt data unexpectedly. Always pass a fixed format literal and keep untrusted data in arguments, for example:
printf '%s' "$var". |
| security | `prevent-option-injection-via-globs` | Globs starting with * or ? may be parsed as CLI options. When a glob is the first character of an argument (* or ?), expansion can yield paths that start with
-. Many programs then treat those operands as flags, which changes behavior (argument injection, CWE-88). Prefer ./ before the glob (e.g. rm ./*) or end option parsing with -- (e.g. rm -- *). echo and
printf are common exceptions because they do not parse operands as options the same way. |
| security | `guard-rm-rf-variable-paths` | Guard rm when unset variable expands to filesystem root path. A pattern like rm -rf "$DIR/"* deletes files under $DIR. If $DIR is empty, the quoted part becomes
nothing and the glob can expand from the filesystem root, with catastrophic effect. Use a form that fails when the variable is unset or empty, for example rm -rf "${DIR:?}/"*, or assign and
validate the path before running rm. |

## Warning (17 rules)

| Ruleset | ID | Rule |
|---------|-----|------|
| code-quality | `ambiguous-argument-concatenation` | Avoid ambiguous argument concatenation with $@ or ${name[@]}. Putting literal text and a list expansion ($@ or ${name[@]}) inside the same double-quoted word is
ambiguous: Bash concatenates the literal with only the first and last expanded words in a surprising way, so
the resulting argv is hard to predict and easy to get wrong. Prefer separate arguments, use $* when a single string is acceptable, or quote only the literal so the
list expansion stands alone. |
| code-quality | `ambiguous-compound-test-operators` | Avoid combining test operators with -a or -o. Inside [ ... ], combining expressions with -a (logical and) or -o (logical or) is easy to get wrong:
POSIX marks those XSI combining operators as obsolescent and notes that many such expressions are ambiguously
defined. Precedence also differs from shell && and ||. It is better to chain separate bracket tests with shell logical operators. For example, replace
[ -f file -a -r file ] with [ -f file ] && [ -r file ].
In Bash, you can also use [[ ... ]] and combine conditions with && or || instead of -a and -o. |
| code-quality | `deprecated-bracket-arithmetic` | Avoid deprecated $[expr] arithmetic expansion syntax. The $[expression] form is an old Bash arithmetic expansion. It was never documented in POSIX, and Bash 5.2 removed
support for it without a clear parse error in all cases, so scripts can fail silently on newer systems. Use the standard $((expression)) form instead, which is widely supported and portable. |
| security | `avoid-parsing-ps-output` | Avoid parsing ps output for process matching. Text from ps depends on locale, column layout, and flags, so piping it into tools that match or reshape lines is
easy to get wrong and can match unrelated fields (CWE-88). Prefer pgrep / pkill when you only need PIDs or
simple patterns, or read /proc where appropriate. If you need fields ps provides, combine pgrep to select PIDs
with a focused ps -p (or similar) instead of grepping full ps listings. |
| code-quality | `dont-for-loop-over-find-output` | Do not for-loop over find command substitution output. A for loop over $(find ...) (or backticks) relies on word splitting.
Filenames with spaces or glob characters break the loop or match wrong paths. Prefer find -exec, find -print0 with while read -d '', or globs where appropriate. |
| code-quality | `dont-mask-return-values` | Do not mask command exit status in export assignments. Combining export with command substitution on one line hides the exit status of the command. The assignment
runs a command, but the overall status comes from export, which usually succeeds.
Assign first, then export: foo="$(mycmd)" and then export foo.
Literal values such as export foo=bar do not have this problem. |
| security | `premature-expansion-in-trap` | Do not use expanding double quotes in trap handler actions. The trap builtin stores an action to run later. If that action is a double-quoted string, a parameter
expansion, command substitution, and an arithmetic expansion run when trap is executed, not when the signal
arrives. Values can be empty, stale, or wrong at exit time. As an alternative, use a single-quoted handler so the shell parses expansions when the trap runs, not at
registration. For example, it is better to use trap 'rm -f "$tmp"' EXIT instead of trap "rm -f $tmp" EXIT, and
trap 'echo finished at $(date)' EXIT instead of trap "echo finished at $(date)" EXIT.
If you need a literal dollar sign in the registered text, escape it inside double quotes (for example, trap "rm -f \$tmp" EXIT) or use
single quotes and a different quoting strategy for the path. |
| security | `double-quote-variable-expansions` | Double quote to prevent globbing and word splitting. Unquoted variable expansions like $var or $1 undergo word splitting and glob expansion before the command receives them. An argument containing spaces becomes multiple arguments, and patterns like * expand to matching filenames. Quoting as "$var" prevents this. This rule may not apply if you intentionally want word splitting or glob expansion, for example when building a dynamic argument list. |
| security | `double-quote-command-substitutions` | Double-quote command substitutions to avoid word splitting and globs. The output of $(...) or backticks is split on whitespace and treated as glob patterns unless it is quoted.
That can turn one logical value into several arguments or unexpected filenames. Wrap the substitution in double quotes: "$(...)". Single-quoted strings do not perform that expansion; use
them only when you mean a literal, not when you want to run the inner command and use its output safely. |
| code-quality | `handle-cd-failures` | Handle cd failures. Scripts that run commands after changing directory should ensure the directory change succeeded.
A failed cd (wrong path, missing dir, permission denied, broken symlink) leaves later commands running in the previous directory, which can cause confusing or destructive behavior. Require an explicit check: use cd /some/path || exit in the main script or cd /some/path || return inside a function. |
| security | `mkdir-mode-applies-to-deepest-only` | Mode flag in mkdir -p applies to deepest directory only. mkdir -p -m 700 /a/b/c sets mode 700 on c but leaves /a and /a/b with default umask permissions if those
intermediate directories are created in the same invocation. Fresh intermediates can have unintended permissions. When permissions must apply to every created segment, set modes explicitly: chmod each path, call mkdir per
level, or create parents first with the desired mode. |
| security | `unquoted-patterns-in-double-brackets` | Quote right-hand side values in [[ == / != ]] to avoid unintended glob matching. In [[ "$x" == $y ]] or [[ "$x" != $y ]], an unquoted right-hand side is interpreted
as a pattern, not a literal string. If $y is wildcard-like (for example *) or attacker-
controlled, the condition may match unexpectedly and bypass access checks. Quote the right-hand side to force literal comparison, for example:
[[ "$x" == "$y" ]]. |
| security | `avoid-unquoted-unset` | Quote unset arguments that can undergo pathname expansion. Arguments to unset are expanded like other words: unquoted *, ?, and [ can trigger pathname expansion, so
a matching filename can replace the argument and unset the wrong name (CWE-88). That is especially easy to
miss with array elements written as unset arr[0] or unset foo[index], where [ starts a glob character class. Quote or use single-quoted words so the name reaches unset literally, for example unset 'foo[index]' or
unset 'arr[0]' instead of the unquoted forms. |
| security | `shebang-non-absolute-path` | Shebang interpreter is not an absolute path. A shebang should point to an absolute interpreter path immediately after #!.
Relative forms such as #!bash or #!bin/sh are not rooted at / and may execute an unintended binary depending on
environment configuration. Prefer explicit absolute paths like #!/bin/bash, #!/usr/bin/bash, or #!/bin/sh to make interpreter selection
predictable and reduce path-hijacking risk (CWE-426). |
| security | `sudo-does-not-affect-redirection` | sudo does not affect redirects. Redirects occur in the current shell context, not under sudo, possibly causing permission issues. To write to a privileged file: cmd | sudo tee file > /dev/null
To append to a privileged file: cmd | sudo tee -a file > /dev/null
To read from a privileged file: sudo cat file | cmd If you intentionally want to redirect as the current user while running the command as root,
this message can be ignored. |
| security | `use-print0-with-xargs` | Use find -print0 with xargs -0 for safe path boundaries. xargs splits input on whitespace by default, so paths with spaces, quotes, or newlines are mangled or
split into wrong arguments (CWE-88).
When find output is piped into xargs, use find -print0 and
xargs -0 or xargs --null, or use find -exec ... + instead of a pipe. |
| code-quality | `read-interprets-backslashes` | Use read -r so backslashes in input are not treated as escapes. The read builtin treats backslashes as line-continuation and escape markers unless you pass -r (raw).
Input lines that contain backslashes can be changed or split in surprising ways. Use read -r (or a
combined short-option token that includes r, such as -re) for normal line input, especially when
reading paths or data you do not control. |

## Notice (11 rules)

| Ruleset | ID | Rule |
|---------|-----|------|
| code-quality | `missing-shebang` | Add a valid shebang as the first line of executable shell scripts. Without #! on line one, a script run directly is executed by whatever /bin/sh points to (often dash or ash), not
necessarily Bash. Bash-only syntax can then fail in confusing ways or behave differently than on your interactive
shell. Put a valid interpreter line first, for example #!/usr/bin/env bash or an absolute path like
#!/bin/bash, matching what you actually need. |
| code-quality | `useless-cat` | Avoid cat when it only forwards one file to the next command. When cat reads one path and its output is piped to another command, the cat step is usually redundant.
Pass the file path to that command or use shell redirection instead. |
| code-quality | `double-negation-in-string-test` | Avoid double negation in string test. Using ! with [ -z … ], [ -n … ], or the same inside [[ … ]] is a double negative: [ ! -z x ] means the
same as [ -n x ], and [ ! -n x ] the same as [ -z x ]. Prefer the direct -n or -z form for clarity.
The same applies when ! is placed before the whole test, as in ! [ -z x ], which is equivalent to [ -n x ]. |
| code-quality | `avoid-iteration-over-command-output` | Avoid iteration over command output. A for loop over command output (e.g. $(ls ...) or backticks) splits on whitespace and can break on filenames with spaces
or glob characters.
Prefer globs (e.g. for f in dir/*) or find (e.g. find . -name '*.mp3' -exec some command {} \;) instead. |
| code-quality | `avoid-ls-grep-pipelines` | Avoid ls piped to grep (prefer globs or find). Parsing ls output is fragile (locale, columns, odd filenames). Piping ls to grep is a common anti-pattern.
Prefer shell globs, find, or tools that work on paths instead of ls text. |
| code-quality | `deprecated-egrep-fgrep` | egrep and fgrep are deprecated. egrep and fgrep are legacy commands. They were deemed obsolescent by POSIX and removed from the standard.
They are planned to be removed entirely in a future release. Prefer grep -E for extended regular expressions and grep -F for fixed-string matching. |
| code-quality | `missing-spaces-around-comparison-operator` | Missing spaces around comparison operator. In Bash [[ ... ]], comparison operators such as = and == must be separate tokens with spaces on both
sides. If they are glued to operands (e.g. [[ 0=1 ]]), the shell does not treat them as operators:
[[ 0=1 ]] is equivalent to [[ -n 0=1 ]] (non-empty string), not an equality test. This rule detects
that glued form when it parses as a single word. |
| code-quality | `no-old-style-command-substitution` | Prefer dollar parens over backticks for command substitution. This rule flags the use of old-style command substitution (`command`) and encourages the use of the alternative form ($(command) instead). Backtick command substitution has several drawbacks: it has undefined behavior with quoting in POSIX, uses a custom escaping mode that can produce surprising results, and is difficult to nest (e.g. nesting backticks requires escaping inner backticks). The $(...) form avoids these issues, is specified by POSIX, and is supported by all common shells (bash, ksh, etc.). It also makes nested command substitution straightforward, as in $(outer $(inner)). To comply with this rule, replace every backtick command substitution with the equivalent $(…) form. For example, write echo "You are running on $(uname)" instead of echo "You are running on \uname`", and dir=$(dirname “$file”) instead of `` dir=dirname “$file”``. The behavior is the same; only the syntax changes. Tools like shfmt can convert backticks to$(…)` automatically. |
| security | `avoid-echo-to-sed-pipeline` | Prefer parameter expansion over echo-to-sed for text replacements. Feeding shell-expanded text into sed through an echo pipeline adds another program and more quoting and parsing
steps than doing the same work in the shell alone, which increases the risk of mistakes and injection vulnerabilities (CWE-116).
When the change is essentially string substitution, Bash parameter expansion (${var/pat/repl}, ${var//pat/repl},
${var/#pat/repl}, ${var/%pat/repl}) is often more readable and less error-prone. |
| security | `single-quote-character-classes` | Single-quote character classes to prevent glob expansion. Unquoted bracket expressions like [:digit:] or [a-z] passed as arguments to tr are subject to shell glob expansion before the command executes. An attacker who can influence the contents of the working directory can create files with matching names to inject unintended arguments into tr, altering its behavior in unexpected ways (CWE-88) Use single quotes to ensure the expression is passed literally: tr -cd '[:digit:]'. |
| code-quality | `avoid-indirect-exit-code-check` | Test commands directly instead of reading $? in a bracket test. Writing a command and then testing $? in a separate [/[[/test condition is redundant and brittle:
another command between them changes $?, set -e can exit before the check, and [/[[ themselves
overwrite $? before the branch body runs. It is better to use if cmd; then, if ! cmd; then, or capturing the output with
if ! out=$(cmd); then instead of inspecting $? in the conditional. |

---
35 rules from: bash-code-quality, bash-security