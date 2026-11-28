# pawk

Awk one-liners, run by Python.

`pawk` is one file of Python (no packages). It reads each line, splits it
into fields, runs your code, and prints the result. Your code can use awk
syntax (`$3`, `/re/`, `~`, `&&`, `NF`, `/p/,/q/`) and any Python you like.

```bash
awk  '{s+=$3} END {print s}' data.txt
pawk 's+=$3'                 data.txt

awk  '$3 > 100 && /sales/'   data.txt
pawk '$3 > 100 && /sales/'   data.txt     # same text, same output
```

`test.py` checks 101 classic awk one-liners (from Pement's list, the IBM
tutorial, Grymoire, and the opensource.com guide) against awk. All 101 give
the same output. pawk is shorter on 76, the same length on 23, longer on 2.
Total: awk 1813 chars, pawk 1103.

## Install

```bash
curl -O https://raw.githubusercontent.com/timmenzies/pawk/main/pawk
chmod +x pawk && mv pawk ~/.local/bin/
```

Needs Python 3.8+.

## Usage

```
pawk 'CODE' [-Fsep] [-Bbegin] [-Eend] [file ...]
```

| flag      | means                                | awk twin    |
|-----------|--------------------------------------|-------------|
| `-F,`     | field separator (`-F'\t'` for tabs)  | `-F,`       |
| `-Bcode`  | run once, before the first line      | `BEGIN { }` |
| `-Ecode`  | run once, after the last line        | `END { }`   |
| `file...` | input files (default: stdin)         | same        |

Flags go anywhere. Values attach with no space: `-F,`, not `-F ,`.
With only `-B`, pawk reads no input (like awk's BEGIN-only programs):
`pawk -B'8*math.log(4)'` is a calculator.

## Tutorial

The examples use `data.txt` from this repo. Its first lines are:

```
alice  sales   120  2024
bob    eng     300  2023
carol  sales    80  2024

dave   eng     450  2022
error: disk full
```

### 1. Fields

`$1` is the first field, `$NF` the last, `$(NF-1)` the one before it, and
`$0` the whole line. A missing field is `""`. (These are sugar for `F[1]`,
`F[NF]` ... `F` is a list. `L` is the line as a plain string.)

```bash
pawk '$2'            data.txt     # sales, eng, sales, ...
pawk '$3,$1'         data.txt     # 120 alice   (a tuple prints with spaces)
pawk 'F[2:4]'        data.txt     # fields 2 and 3 (slices are tuples)
pawk '+NF'           data.txt     # field count (see section 3 for why the +)
```

Other names: `NR` (line number), `FNR`, `FILENAME`, `prev` (the line before
this one), `length` (of the line), `OFS`, `ORS`, `OFMT`.

### 2. What gets printed

Your code returns a value. pawk prints by this rule:

| your code returns         | pawk prints          | like awk's              |
|---------------------------|----------------------|-------------------------|
| `True`, or a `/re/` that matches | the line      | a pattern               |
| `False`, `None`           | nothing              | a failed pattern        |
| a tuple                   | items, joined by OFS | `print a, b`            |
| a list                    | one item per line    | a `for` loop of prints  |
| anything else             | that value           | `print x`               |

So a test is a filter. Anything else is output.

```bash
pawk '$3 > 100'      data.txt     # filter
pawk '$3 * 2'        data.txt     # output
pawk 'NR,L'          data.txt     # numbered lines
```

Python's `and` / `or` give you awk's `pattern {action}`:

```bash
pawk '$1=="bob" and $3'      data.txt     # awk: $1=="bob" {print $3}
pawk '/dave/ and prev'       data.txt     # the line before each match
```

### 3. awk syntax that works as-is

pawk rewrites these before Python sees them (but never inside strings):

| you write      | pawk runs          |
|----------------|--------------------|
| `$3`, `$NF`, `$(NF-1)` | `F[3]`, `F[NF]`, `F[NF-1]` |
| `/re/`         | true if the line matches |
| `$2 ~ /re/`    | true if field 2 matches |
| `$2 !~ /re/`   | true if it does not |
| `&&`, `\|\|`, `!` | `and`, `or`, `not` |
| `/p/,/q/`      | true from a `p` line to a `q` line |
| `NR==3,NR==5`  | the same, for any two tests |
| `NF` alone     | true if the line is not blank |

So these run unchanged in both tools:

```bash
pawk '/AAA/ && /BBB/ && /CCC/'   data.txt
pawk '!/error/'                  data.txt
pawk '$2 ~ /^s/'                 data.txt
pawk '/BEGIN/,/END/'             data.txt
pawk 'NF'                        data.txt     # skip blank lines
pawk '!NF'                       data.txt     # only blank lines
```

Since bare `NF` is a test, write `+NF` to print the count.

`$` also works inside f-string braces: `pawk 'f"{$1}:{$3}"'`.

### 4. Fields do math by themselves

Fields are strings that act like numbers in math. You never write `float()`.
pawk uses awk's rules:

- Comparisons (`< > == !=`) use numbers if both sides look numeric, else
  strings.
- Arithmetic (`+ - * / % **`) always uses numbers. A non-number counts as 0.
- `abs()` leaves non-numbers alone.
- Floats print like awk: `9.0` as `9`, others with `OFMT` (`%.6g`).

To join strings, use an f-string, not `+`.

### 5. Statements, sums, and auto-END

Code can be statements. Separate them with `;`. If the last part is an
expression, pawk prints it:

```bash
pawk '$2="";L'       data.txt     # delete field 2 (setting a field rebuilds L)
pawk '$1=$1;L'       data.txt     # squeeze runs of spaces
```

These globals start empty:

| name   | starts as   | for                     |
|--------|-------------|-------------------------|
| `s`, `n` | `0`       | sums, counts, maxima    |
| `c`    | `Counter()` | counts per key          |
| `a`    | `{}`        | any dict                |
| `d`    | `[]`        | lines kept for later    |

If your code prints nothing per line and you give no `-E`, pawk prints `c`,
else `d`, else `s`, at the end. That replaces most END blocks:

```bash
pawk 's+=$3'                   data.txt   # sum col 3
pawk 's+=NF'                   data.txt   # word count
pawk 's+=R("foo")'             data.txt   # count lines with foo
pawk 's=max(s,$3)'             data.txt   # max col 3
pawk 'c[$1]+=1'                data.txt   # uniq -c on col 1
pawk 'NF and c.update({$2:n0($3)})' data.txt   # sum col 3 per col 2
```

For other END work, use `-E`. Its last expression prints too:

```bash
pawk '' -ENR                   data.txt   # wc -l
pawk '' -EL                    data.txt   # last line
pawk 'd+=[L]' -Ed[-2:]         data.txt   # tail -2
pawk 'd+=[L]' -Ed[::-1]        data.txt   # tac
pawk 'd+=[$1]' -E'sorted(d)'   data.txt   # col 1, sorted
pawk 'if NF:d+=[$3]' -Emean(d) data.txt   # mean of col 3
pawk 'if $3>s: s,a=$3,L' -Es,a data.txt   # max, and its line
```

### 6. Helpers

| helper            | does                                  | awk twin                 |
|-------------------|---------------------------------------|--------------------------|
| `R(p)`, `R(p,x)`  | regex search on `L`, or on `x`        | `/p/`, `x ~ /p/`         |
| `gsub(p,r)`       | replace all in `L`, return `L`        | `{gsub(/p/,"r")} 1`      |
| `gsub(p,r,test)`  | same, only where `test` is true       | `/t/{gsub(/p/,"r")} 1`   |
| `sub(p,r)`        | replace first in `L`, return `L`      | `{sub(/p/,"r")} 1`       |
| `new(x)`          | true the first time `x` is seen       | `!a[x]++`                |
| `rng(p,q)`        | range, for when you need two of them  | `/p/,/q/`                |
| `n0(x)`           | `x` as a number, or 0                 | `x+0`                    |
| `mean(xs)`        | mean of a list of fields              |                          |

```bash
pawk 'gsub("foo","bar")'          data.txt   # sed s/foo/bar/g
pawk 'gsub("foo","bar",/baz/)'    data.txt   # ... only on baz lines
pawk 'gsub("foo","bar",!/baz/)'   data.txt   # ... except on baz lines
pawk 'new(L)'                     data.txt   # dedupe, keeps order
pawk 'L!=prev'                    data.txt   # uniq (adjacent dupes)
pawk 'prev ~ /dave/'              data.txt   # the line after each match
```

### 7. Python when you need it

`re`, `json`, and `math` are imported. String methods do a lot of awk's
work in fewer chars:

```bash
pawk 'L.strip()'                  data.txt   # trim both ends
pawk 'L.upper()'                  data.txt
pawk 'f"{L:>79}"'                 data.txt   # right-align
pawk '"%5d : %s"%(NR,L)'          data.txt   # printf
pawk 'tuple(map(abs,F[1:]))'      data.txt   # abs of every field
pawk 'sum(F[1:])'                 data.txt   # sum of each line
pawk 'json.loads(L)["id"]'        log.jsonl  # JSON logs
pawk -B'" "*513'                             # 513 spaces
```

### Where awk is still shorter

Two of the 101 tests:

- Number only non-blank lines. awk `NF{$0=++a " :" $0};1` (20) vs pawk
  `NF and f"{(n:=n+1)} :{L}" or L` (30). Python has no `++`.
- Print only lines where `gsub` changed something. awk `gsub(/foo/,"X")`
  (15) vs pawk `/foo/ and gsub("foo","X")` (25). pawk's `gsub` returns the
  line, not a count, so that the common case (`{gsub(...)}1`) is short.

### Differences from awk

- Ranges: one `p,q` range per program. Use `rng(p,q)` for more.
- No `getline`, `next`, `exit`, or output redirection. Use `prev`, `and`,
  and the shell.
- `1` prints `1`. Use `L` to print every line.
- Regex is Python's `re`, not POSIX ERE. Mostly the same.

## The 101 tests

`python3 test.py` runs each pair through awk and pawk on `data.txt` and
compares the outputs. `python3 test.py --md` prints this table.

| task | awk | chars | pawk | chars |
|---|---|--:|---|--:|
| print col 2 | `{print $2}` | 10 | `$2` | 2 |
| print last col | `{print $NF}` | 11 | `$NF` | 3 |
| 2nd last col | `NF>1{print $(NF-1)}` | 19 | `NF>1 and $(NF-1)` | 16 |
| cols 3 and 1 | `{print $3, $1}` | 14 | `$3,$1` | 5 |
| cols 1,3 no space | `{print $1 $3}` | 13 | `f"{$1}{$3}"` | 11 |
| cols with label | `{print "user:", $1}` | 19 | `"user:",$1` | 10 |
| cols 2..3 | `NF==4{print $2, $3}` | 19 | `NF==4 and F[2:4]` | 16 |
| csv cols 1,3 | `-F, {print $1, $3}` | 18 | `$1,$3 -F,` | 9 |
| colon col 1 | `-F: {print $1}` | 14 | `$1 -F:` | 6 |
| field count | `{print NF}` | 10 | `+NF` | 3 |
| NF:line | `{print NF ":" $0}` | 17 | `f"{NF}:{L}"` | 11 |
| line (NF) | `{print $0 " (" NF ")"}` | 22 | `f"{L} ({NF})"` | 13 |
| last field of last | `{f=$NF} END{print f}` | 20 | ` -E$NF` | 6 |
| collapse spaces | `{$1=$1}1` | 8 | `$1=$1;L` | 7 |
| delete 2nd field | `{$2=""}1` | 8 | `$2="";L` | 7 |
| swap cols 1,2 | `{print $2, $1}` | 14 | `$2,$1` | 5 |
| reverse fields | `{for(i=NF;i;i--) printf "%s%s",$i,(i>1?OFS:ORS)}` | 48 | `NF and F[:0:-1]` | 15 |
| square + 1 | `{print ($3^2)+1}` | 16 | `$3**2+1` | 7 |
| print all | `1` | 1 | `L` | 1 |
| grep | `/error/` | 7 | `/error/` | 7 |
| grep -v | `!/error/` | 8 | `!/error/` | 8 |
| grep float | `/[0-9]+\.[0-9]*/` | 16 | `/[0-9]+\.[0-9]*/` | 16 |
| grep, any order | `/AAA/ && /BBB/ && /CCC/` | 23 | `/AAA/ && /BBB/ && /CCC/` | 23 |
| grep, in order | `/AAA.*BBB.*CCC/` | 15 | `/AAA.*BBB.*CCC/` | 15 |
| grep or | `/Beth/ \|\| /dave/` | 16 | `/Beth/ \|\| /dave/` | 16 |
| field matches | `$2 ~ /^s/` | 9 | `$2 ~ /^s/` | 9 |
| field !matches | `$2 !~ /^s/` | 10 | `$2 !~ /^s/` | 10 |
| field match, print | `$1 ~ /^a/ {print $3}` | 20 | `$1 ~ /^a/ and $3` | 16 |
| col > 100 | `$3 > 100` | 8 | `$3>100` | 6 |
| last col > 4 | `$NF > 4` | 7 | `$NF>4` | 5 |
| col == value | `$2 == "eng"` | 11 | `$2=="eng"` | 9 |
| col != value | `$4 != "abc123"` | 14 | `$4!="abc123"` | 12 |
| !(col == value) | `!($4 == "abc123")` | 17 | `!($4=="abc123")` | 15 |
| two col test | `($2=="eng") && ($3>400)` | 23 | `($2=="eng") && ($3>400)` | 23 |
| col test, print | `$1=="bob" {print $3}` | 20 | `$1=="bob" and $3` | 16 |
| long lines | `length > 22` | 11 | `length>22` | 9 |
| short lines | `length < 10` | 11 | `length<10` | 9 |
| more than 4 fields | `NF > 4` | 6 | `NF>4` | 4 |
| exactly 4 fields | `NF==4` | 5 | `NF==4` | 5 |
| non-blank | `NF` | 2 | `NF` | 2 |
| non-blank, /./ | `/./` | 3 | `/./` | 3 |
| blank lines | `!NF` | 3 | `!NF` | 3 |
| NR outside 3..15 | `NR<3 \|\| NR>15` | 13 | `NR<3 \|\| NR>15` | 13 |
| number lines | `{print NR, $0}` | 14 | `NR,L` | 4 |
| number, tab | `{print NR "\t" $0}` | 18 | `f"{NR}\t{L}"` | 12 |
| number, printf | `{printf("%5d : %s\n", NR,$0)}` | 29 | `"%5d : %s"%(NR,L)` | 17 |
| number non-blank | `NF{$0=++a " :" $0};1` | 20 | `NF and f"{(n:=n+1)} :{L}" or L` | 30 |
| lines 3..5, py | `NR==3,NR==5` | 11 | `3<=NR<=5` | 8 |
| first 3 lines | `NR<=3` | 5 | `NR<=3` | 5 |
| head | `NR < 11` | 7 | `NR<11` | 5 |
| line 5 | `NR==5` | 5 | `NR==5` | 5 |
| lines 3..5 | `NR==3,NR==5` | 11 | `NR==3,NR==5` | 11 |
| even lines | `NR%2==0` | 7 | `NR%2==0` | 7 |
| every 3rd | `NR%3==1` | 7 | `NR%3==1` | 7 |
| last line | `END{print}` | 10 | ` -EL` | 4 |
| last 2 lines | `{y=x "\n" $0; x=$0};END{print y}` | 32 | `d+=[L] -Ed[-2:]` | 15 |
| line count | `END{print NR}` | 13 | ` -ENR` | 5 |
| word count | `{w+=NF} END{print w}` | 20 | `s+=NF` | 5 |
| count matches | `/foo/{n++}; END{print n+0}` | 26 | `s+=R('foo')` | 11 |
| count blank | `/^$/{x++} END{print x+0}` | 24 | `s+=!NF` | 6 |
| sum col 3 | `{s+=$3} END{print s}` | 20 | `s+=$3` | 5 |
| max col 3 | `$3>m{m=$3} END{print m}` | 23 | `s=max(s,$3)` | 11 |
| max + its line | `$3>m{m=$3; l=$0} END{print m, l}` | 32 | `if $3>s: s,a=$3,L -Es,a` | 23 |
| mean col 3 | `NF{s+=$3;n++} END{print s/n}` | 28 | `if NF:d+=[$3] -Emean(d)` | 23 |
| sum each line | `{s=0; for(i=1;i<=NF;i++) s+=$i; print s}` | 40 | `sum(F[1:])` | 10 |
| sum all fields | `{for(i=1;i<=NF;i++) s+=$i} END{print s}` | 39 | `s+=sum(F[1:])` | 13 |
| abs every field | `{for(i=1;i<=NF;i++) if($i<0) $i=-$i} 1` | 38 | `tuple(map(abs,F[1:]))` | 21 |
| count by col 2 | `NF{c[$2]++} END{for(k in c) print k, c[k]}` | 42 | `NF and c.update([$2])` | 21 |
| sum by col 2 | `NF{t[$2]+=$3} END{for(k in t) print k, t[k]}` | 44 | `NF and c.update({$2:n0($3)})` | 28 |
| uniq -c col 1 | `{c[$1]++} END{for(k in c) print c[k], k}` | 40 | `c[$1]+=1` | 8 |
| calculator | `BEGIN{print 2*21}` | 17 | `-B2*21` | 6 |
| calculator log | `BEGIN{print 8*log(4)}` | 21 | `-B8*math.log(4)` | 15 |
| 513 spaces | `BEGIN{while(a++<513) s=s " "; print s}` | 38 | `-B" "*513` | 9 |
| dedupe | `!a[$0]++` | 8 | `new(L)` | 6 |
| dedupe, in | `!($0 in a){a[$0];print}` | 23 | `new(L)` | 6 |
| dedupe on col 1 | `!a[$1]++` | 8 | `new($1)` | 7 |
| uniq (consecutive) | `a != $0; {a=$0}` | 15 | `L!=prev` | 7 |
| range /re/,/re/ | `/BEGIN/,/END/` | 13 | `/BEGIN/,/END/` | 13 |
| range to EOF | `/Beth/,0` | 8 | `/Beth/,0` | 8 |
| line before match | `/dave/{print x};{x=$0}` | 22 | `/dave/ and prev` | 15 |
| line after match | `/dave/{getline;print}` | 21 | `prev ~ /dave/` | 13 |
| gsub | `{gsub(/foo/,"bar")} 1` | 21 | `gsub("foo","bar")` | 17 |
| sub first | `{sub(/foo/,"bar")} 1` | 20 | `sub("foo","bar")` | 16 |
| gsub on /re/ lines | `/baz/{gsub(/foo/,"bar")} 1` | 26 | `gsub("foo","bar",/baz/)` | 23 |
| gsub on !/re/ lines | `!/baz/{gsub(/foo/,"bar")} 1` | 27 | `gsub("foo","bar",!/baz/)` | 24 |
| gsub alternatives | `{gsub(/scarlet\|ruby\|puce/,"red")} 1` | 35 | `gsub("scarlet\|ruby\|puce","red")` | 31 |
| gsub, print matched | `gsub(/foo/,"X")` | 15 | `/foo/ and gsub("foo","X")` | 25 |
| strip lead space | `{sub(/^[ \t]+/,"")} 1` | 21 | `L.lstrip()` | 10 |
| strip trail space | `{sub(/[ \t]+$/,"")} 1` | 21 | `L.rstrip()` | 10 |
| strip both | `{gsub(/^[ \t]+\|[ \t]+$/,"")} 1` | 30 | `L.strip()` | 9 |
| indent 1 space | `{sub(/^/," ")} 1` | 16 | `" "+L` | 5 |
| right align | `{printf "%79s\n", $0}` | 21 | `f"{L:>79}"` | 10 |
| upper case | `{print toupper($0)}` | 19 | `L.upper()` | 9 |
| upper if match | `/foo/{print toupper($0)}` | 24 | `/foo/ and L.upper()` | 19 |
| unix to dos | `{sub(/$/,"\r")} 1` | 17 | `L+"\r"` | 6 |
| double space | `1; {print ""}` | 13 | `L+"\n"` | 6 |
| double space, ORS | `BEGIN{ORS="\n\n"} 1` | 19 | `L+"\n"` | 6 |
| triple space | `1; {print "\n"}` | 15 | `L+"\n\n"` | 8 |
| blank per line | `{print ""}` | 10 | `""` | 2 |
| tac | `{a[i++]=$0} END{for(j=i-1;j>=0;) print a[j--]}` | 46 | `d+=[L] -Ed[::-1]` | 16 |
| sort col 1 | `{print $1 \| "sort"}` | 19 | `d+=[$1] -Esorted(d)` | 19 |

## How it works

About 160 lines, in five parts:

1. **`V`**, a `str` subclass for fields. Its operators coerce to numbers by
   awk's rules. That is why `$3>100` needs no `float()`.
2. **`Fs`**, a `list` subclass for `F`. Missing fields are `""`, slices are
   tuples, and setting a field rebuilds the line.
3. **`awkish()`**, a 20-line scanner that rewrites `$n`, `/re/`, `~`, `!~`,
   `&&`, `||`, and `!`. It skips strings, except inside f-string braces. A
   `/` is a regex only after `(`, `,`, `=`, `~`, `!`, `&&`, `and`, `not`, or
   at the start; else it divides.
4. **`compiled()`** parses the code with `ast`. If the last statement is an
   expression, it is split off, so it can be printed.
5. **`emit()`**, the print rule from section 2, plus ranges and auto-END.

Simple ain't stupid.

## License

MIT
