# space-age

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/space-age` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 8

## Behavior

`age(planet: Planet, seconds: s64) -> f64` gives a person's age on `planet` in Earth years, rounded to two decimal places, from an age of `seconds` seconds on Earth. One Earth year is 31,557,600 seconds (365.25 days). The planets and their orbital periods in Earth years are Mercury 0.2408467, Venus 0.61519726, Earth 1.0, Mars 1.8808158, Jupiter 11.862615, Saturn 29.447498, Uranus 84.016846 and Neptune 164.79132.

## Cases

The exercise's 8 test cases, each a planet, seconds and expected age: Earth 1000000000 -> 31.69; Mercury 2134835688 -> 280.88; Venus 189839836 -> 9.78; Mars 2129871239 -> 35.88; Jupiter 901876382 -> 2.41; Saturn 2000000000 -> 2.15; Uranus 1210123456 -> 0.46; Neptune 1821023456 -> 0.35.

## Output

`main` runs every case, prints each planet with its seconds and age, then `space-age: 8 tests passed`.