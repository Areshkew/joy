# Sort and summarize

Standard input holds 1 to 100000 integers, one per line; each line ends with `\n`. Every number fits in a signed 64-bit integer.

Write four lines:

1. all the numbers in increasing order, separated by one space,
2. `min <smallest number>`,
3. `max <largest number>`,
4. `median <m>`: with the numbers in increasing order and counted from 1, m is the number at place (count + 1) / 2, rounded down. So for 4 numbers it is the second one.

Example input:

```
5
-2
9
5
```

Output:

```
-2 5 5 9
min -2
max 9
median 5
```
