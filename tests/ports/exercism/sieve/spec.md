# sieve

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/sieve` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 5

## Behavior

`primes_from_sieve(limit: s64) -> []s64` applies the Sieve of Eratosthenes and gives every prime number less than or equal to `limit`, in ascending order. A prime is a number greater than 1 divisible only by 1 and itself; a `limit` below 2 gives an empty list.

## Cases

The exercise's 5 test cases, each a limit and its primes: 1 -> []; 2 -> [2]; 10 -> [2, 3, 5, 7]; 13 -> [2, 3, 5, 7, 11, 13]; 1000 -> the 168 primes from 2 to 997, starting 2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31 and ending 991, 997.

## Output

`main` runs every case, prints the primes for 1, 2, 10, 13 and 1000, then `sieve: 5 tests passed`.