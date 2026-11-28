#!/usr/bin/env python3
"""Run each awk one-liner and its pawk twin on data.txt; outputs must match.
usage: python3 test.py   (needs some awk on $PATH: gawk, mawk, ...)"""
import subprocess as sp, shutil, sys

AWK = shutil.which("gawk") or shutil.which("awk")
DATA = "data.txt"

# (task, awk args, pawk args, [compare mode: True=sorted, "ws", "swap"])
T = [
 # --- fields
 ("print col 2",          ["{print $2}"],                    ["$2"]),
 ("print last col",       ["{print $NF}"],                   ["$NF"]),
 ("2nd last col",         ["NF>1{print $(NF-1)}"],          ["NF>1 and $(NF-1)"]),
 ("cols 3 and 1",         ["{print $3, $1}"],                ["$3,$1"]),
 ("cols 1,3 no space",    ["{print $1 $3}"],                 ['f"{$1}{$3}"']),
 ("cols with label",      ['{print "user:", $1}'],           ['"user:",$1']),
 ("cols 2..3",            ["NF==4{print $2, $3}"],           ["NF==4 and F[2:4]"]),
 ("csv cols 1,3",         ["-F,", "{print $1, $3}"],         ["$1,$3", "-F,"]),
 ("colon col 1",          ["-F:", "{print $1}"],             ["$1", "-F:"]),
 ("field count",          ["{print NF}"],                    ["+NF"]),
 ("NF:line",              ['{print NF ":" $0}'],             ['f"{NF}:{L}"']),
 ("line (NF)",            ['{print $0 " (" NF ")"}'],        ['f"{L} ({NF})"']),
 ("last field of last",   ["{f=$NF} END{print f}"],          ["", "-E$NF"]),
 ("collapse spaces",      ["{$1=$1}1"],                      ["$1=$1;L"]),
 ("delete 2nd field",     ['{$2=""}1'],                      ['$2="";L']),
 ("swap cols 1,2",        ["{print $2, $1}"],                ["$2,$1"]),
 ("reverse fields",       ['{for(i=NF;i;i--) printf "%s%s",$i,(i>1?OFS:ORS)}'],
                          ["NF and F[:0:-1]"]),
 ("square + 1",           ["{print ($3^2)+1}"],              ["$3**2+1"]),
 # --- filters
 ("print all",            ["1"],                             ["L"]),
 ("grep",                 ["/error/"],                       ["/error/"]),
 ("grep -v",              ["!/error/"],                      ["!/error/"]),
 ("grep float",           ["/[0-9]+\\.[0-9]*/"],             ["/[0-9]+\\.[0-9]*/"]),
 ("grep, any order",      ["/AAA/ && /BBB/ && /CCC/"],       ["/AAA/ && /BBB/ && /CCC/"]),
 ("grep, in order",       ["/AAA.*BBB.*CCC/"],               ["/AAA.*BBB.*CCC/"]),
 ("grep or",              ["/Beth/ || /dave/"],              ["/Beth/ || /dave/"]),
 ("field matches",        ["$2 ~ /^s/"],                     ["$2 ~ /^s/"]),
 ("field !matches",       ["$2 !~ /^s/"],                    ["$2 !~ /^s/"]),
 ("field match, print",   ["$1 ~ /^a/ {print $3}"],          ["$1 ~ /^a/ and $3"]),
 ("col > 100",            ["$3 > 100"],                      ["$3>100"]),
 ("last col > 4",         ["$NF > 4"],                       ["$NF>4"]),
 ("col == value",         ['$2 == "eng"'],                   ['$2=="eng"']),
 ("col != value",         ['$4 != "abc123"'],                ['$4!="abc123"']),
 ("!(col == value)",      ['!($4 == "abc123")'],             ['!($4=="abc123")']),
 ("two col test",         ['($2=="eng") && ($3>400)'],       ['($2=="eng") && ($3>400)']),
 ("col test, print",      ['$1=="bob" {print $3}'],          ['$1=="bob" and $3']),
 ("long lines",           ["length > 22"],                   ["length>22"]),
 ("short lines",          ["length < 10"],                   ["length<10"]),
 ("more than 4 fields",   ["NF > 4"],                        ["NF>4"]),
 ("exactly 4 fields",     ["NF==4"],                         ["NF==4"]),
 ("non-blank",            ["NF"],                            ["NF"]),
 ("non-blank, /./",       ["/./"],                           ["/./"]),
 ("blank lines",          ["!NF"],                           ["!NF"]),
 ("NR outside 3..15",     ["NR<3 || NR>15"],                 ["NR<3 || NR>15"]),
 # --- line numbers
 ("number lines",         ["{print NR, $0}"],                ["NR,L"]),
 ("number, tab",          ['{print NR "\\t" $0}'],           ['f"{NR}\\t{L}"']),
 ("number, printf",       ['{printf("%5d : %s\\n", NR,$0)}'],['"%5d : %s"%(NR,L)']),
 ("number non-blank",     ['NF{$0=++a " :" $0};1'],          ['NF and f"{(n:=n+1)} :{L}" or L']),
 ("lines 3..5, py",       ["NR==3,NR==5"],                   ["3<=NR<=5"]),
 ("first 3 lines",        ["NR<=3"],                         ["NR<=3"]),
 ("head",                 ["NR < 11"],                       ["NR<11"]),
 ("line 5",               ["NR==5"],                         ["NR==5"]),
 ("lines 3..5",           ["NR==3,NR==5"],                   ["NR==3,NR==5"]),
 ("even lines",           ["NR%2==0"],                       ["NR%2==0"]),
 ("every 3rd",            ["NR%3==1"],                       ["NR%3==1"]),
 ("last line",            ["END{print}"],                    ["", "-EL"]),
 ("last 2 lines",         ['{y=x "\\n" $0; x=$0};END{print y}'], ["d+=[L]", "-Ed[-2:]"]),
 # --- counting and math
 ("line count",           ["END{print NR}"],                 ["", "-ENR"]),
 ("word count",           ["{w+=NF} END{print w}"],          ["s+=NF"]),
 ("count matches",        ["/foo/{n++}; END{print n+0}"],    ["s+=R('foo')"]),
 ("count blank",          ["/^$/{x++} END{print x+0}"],      ["s+=!NF"]),
 ("sum col 3",            ["{s+=$3} END{print s}"],          ["s+=$3"]),
 ("max col 3",            ["$3>m{m=$3} END{print m}"],       ["s=max(s,$3)"]),
 ("max + its line",       ["$3>m{m=$3; l=$0} END{print m, l}"],
                          ["if $3>s: s,a=$3,L", "-Es,a"]),
 ("mean col 3",           ["NF{s+=$3;n++} END{print s/n}"],  ["if NF:d+=[$3]", "-Emean(d)"]),
 ("sum each line",        ["{s=0; for(i=1;i<=NF;i++) s+=$i; print s}"], ["sum(F[1:])"]),
 ("sum all fields",       ["{for(i=1;i<=NF;i++) s+=$i} END{print s}"],   ["s+=sum(F[1:])"]),
 ("abs every field",      ["{for(i=1;i<=NF;i++) if($i<0) $i=-$i} 1"],
                          ["tuple(map(abs,F[1:]))"], "ws"),
 ("count by col 2",       ["NF{c[$2]++} END{for(k in c) print k, c[k]}"], ["NF and c.update([$2])"], True),
 ("sum by col 2",         ["NF{t[$2]+=$3} END{for(k in t) print k, t[k]}"],
                          ["NF and c.update({$2:n0($3)})"], True),
 ("uniq -c col 1",        ["{c[$1]++} END{for(k in c) print c[k], k}"],    ["c[$1]+=1"], "swap"),
 ("calculator",           ["BEGIN{print 2*21}"],             ["-B2*21"]),
 ("calculator log",       ["BEGIN{print 8*log(4)}"],         ["-B8*math.log(4)"]),
 ("513 spaces",           ['BEGIN{while(a++<513) s=s " "; print s}'], ['-B" "*513']),
 # --- dedupe, ranges, context
 ("dedupe",               ["!a[$0]++"],                      ["new(L)"]),
 ("dedupe, in",           ["!($0 in a){a[$0];print}"],       ["new(L)"]),
 ("dedupe on col 1",      ["!a[$1]++"],                      ["new($1)"]),
 ("uniq (consecutive)",   ["a != $0; {a=$0}"],               ["L!=prev"]),
 ("range /re/,/re/",      ["/BEGIN/,/END/"],                 ["/BEGIN/,/END/"]),
 ("range to EOF",         ["/Beth/,0"],                      ["/Beth/,0"]),
 ("line before match",    ["/dave/{print x};{x=$0}"],        ["/dave/ and prev"]),
 ("line after match",     ["/dave/{getline;print}"],         ["prev ~ /dave/"]),
 # --- substitution
 ("gsub",                 ['{gsub(/foo/,"bar")} 1'],         ['gsub("foo","bar")']),
 ("sub first",            ['{sub(/foo/,"bar")} 1'],          ['sub("foo","bar")']),
 ("gsub on /re/ lines",   ['/baz/{gsub(/foo/,"bar")} 1'],    ['gsub("foo","bar",/baz/)']),
 ("gsub on !/re/ lines",  ['!/baz/{gsub(/foo/,"bar")} 1'],   ['gsub("foo","bar",!/baz/)']),
 ("gsub alternatives",    ['{gsub(/scarlet|ruby|puce/,"red")} 1'], ['gsub("scarlet|ruby|puce","red")']),
 ("gsub, print matched",  ['gsub(/foo/,"X")'],               ['/foo/ and gsub("foo","X")']),
 ("strip lead space",     ['{sub(/^[ \\t]+/,"")} 1'],        ["L.lstrip()"]),
 ("strip trail space",    ['{sub(/[ \\t]+$/,"")} 1'],        ["L.rstrip()"]),
 ("strip both",           ['{gsub(/^[ \\t]+|[ \\t]+$/,"")} 1'], ["L.strip()"]),
 ("indent 1 space",       ['{sub(/^/," ")} 1'],              ['" "+L']),
 ("right align",          ['{printf "%79s\\n", $0}'],        ['f"{L:>79}"']),
 ("upper case",           ["{print toupper($0)}"],           ["L.upper()"]),
 ("upper if match",       ["/foo/{print toupper($0)}"],      ["/foo/ and L.upper()"]),
 ("unix to dos",          ['{sub(/$/,"\\r")} 1'],            ['L+"\\r"']),
 # --- spacing, order
 ("double space",         ['1; {print ""}'],                 ['L+"\\n"']),
 ("double space, ORS",    ['BEGIN{ORS="\\n\\n"} 1'],         ['L+"\\n"']),
 ("triple space",         ['1; {print "\\n"}'],              ['L+"\\n\\n"']),
 ("blank per line",       ['{print ""}'],                    ['""']),
 ("tac",                  ["{a[i++]=$0} END{for(j=i-1;j>=0;) print a[j--]}"],
                          ["d+=[L]", "-Ed[::-1]"]),
 ("sort col 1",           ['{print $1 | "sort"}'],           ["d+=[$1]", "-Esorted(d)"]),
]

def run(cmd):
  import re
  if re.fullmatch(r"BEGIN\s*\{[^}]*\}\s*", cmd[1]) or cmd[1][:2] == "-B":
    cmd = cmd[:-1]                       # BEGIN-only: no input file
  try: return sp.run(cmd, capture_output=True, text=True, timeout=5, stdin=sp.DEVNULL).stdout
  except sp.TimeoutExpired: return "TIMEOUT"


if "--md" in sys.argv:  # print the README table
  q = lambda xs: " ".join(x if i == len(xs) - 1 or not x.startswith("-") else x
                          for i, x in enumerate(xs)).replace("|", "\\|")
  print("| task | awk | chars | pawk | chars |\n|---|---|--:|---|--:|")
  for task, aw, pw, *_ in T:
    print(f"| {task} | `{q(aw)}` | {len(' '.join(aw))} | `{q(pw)}` | {len(' '.join(pw))} |")
  sys.exit()

bad = 0
for task, aw, pw, *srt in T:
  x, y = run([AWK, *aw, DATA]), run(["./pawk", *pw, DATA])
  if srt == ["ws"]: x, y = [" ".join(l.split()) for l in x.splitlines()], [" ".join(l.split()) for l in y.splitlines()]
  if srt == ["swap"]: x, y = ["".join(sorted(l.split())) for l in x.splitlines()], ["".join(sorted(l.split())) for l in y.splitlines()]
  if srt and isinstance(x, str): x, y = x.splitlines(), y.splitlines()
  if srt: x, y = sorted(x), sorted(y)
  ok = x == y; bad += not ok
  na, np = len(" ".join(aw)), len(" ".join(pw))
  print(f"{'ok ' if ok else 'BAD'} {task:22} awk {na:3}  pawk {np:3}", "LONGER" * (np > na))
  if not ok: print("  awk :", repr(x)[:200], "\n  pawk:", repr(y)[:200])
print(f"{len(T)-bad}/{len(T)} passed"); sys.exit(bad > 0)
