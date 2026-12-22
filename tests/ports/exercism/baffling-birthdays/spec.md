# baffling-birthdays

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/baffling-birthdays` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 17

## Behavior

A `Birthdate` holds `year`, `month` (0 to 11) and a 0-based `day` within that month. `shared_birthday(birthdates: []Birthdate) -> bool` says whether two birthdates have the same month and day, whatever their years. `random_birthdates(count: s64) -> []Birthdate` gives `count` random birthdates from a fixed-seed xorshift64 generator, so that the results are repeatable and the same at compile time and at run time; each year is a non-leap year, and each date picks a day of that year from 0 to 364 uniformly, then turns it into its real 0-based month (0 to 11) and day within the month with the non-leap month lengths 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31. `estimated_probability_of_shared_birthday(people: s64) -> f64` estimates, as a percentage from 0 to 100, the probability that at least two of `people` share a birthday under the 365 equally likely birthdays and no leap years assumption: starting again from the fixed seed, it makes 2000 random groups with `random_birthdates(people)`, checks each with `shared_birthday`, and gives the percentage of groups with a shared birthday. `exact_probability_of_shared_birthday(people: s64) -> f64` is the exact value `100 * (1 - product of (365 - k) / 365 for k = 0 to people - 1)` for comparison in the showcase.

## Cases

The exercise's 17 test cases. `shared_birthday`: one birthdate (2000, 0, 0) gives false; two same (2000, 0, 0) give true; (2012, 4, 8) and (2012, 4, 16) give false; (1999, 9, 22) and (1988, 9, 22) give true; (2007, 11, 18) and (2007, 3, 26) give false; (1997, 7, 3) and (1963, 10, 22) give false; four dates (1966, 6, 28), (1977, 1, 11), (2001, 11, 24), (1980, 10, 9) give false; replacing (2001, 11, 24) with (2001, 6, 28) gives true; five dates (1966, 6, 28), (1977, 1, 11), (2001, 11, 24), (1980, 6, 28), (2019, 1, 11) give true. `random_birthdates`: for each count from 1 to 10 the result has that count; 50 generated years are not leap years; 100 generated dates cover all 12 months; 300 generated dates cover all 31 days. `estimated_probability_of_shared_birthday`, with the fixed seed and 2000 trials, gives 0.0 for 1 person, 12.5 for 10 people, 51.2 for 23 people and 99.95 for 70 people, which are checked to be within 1.0 of 0.0, 11.694818, 50.729723 and 99.915958.

## Output

`main` runs every case, prints the estimates and exact values for 1, 10, 23 and 70 people, one random birthdate, a shared-birthday result, then `baffling-birthdays: 17 tests passed`.